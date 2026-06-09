from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import OrderForm, ProductMessageForm, ProductSubmissionForm, UserRegistrationForm
from .models import Category, Order, OrderMessage, Product, ProductMessage, Shop

# Import new domain services and selectors
from sokoletu.apps.catalog.selectors import ProductSelector
from sokoletu.apps.orders.selectors import OrderSelector
from sokoletu.apps.orders.services import OrderService
from sokoletu.apps.pricing import PricingService


def register(request):
    """User registration/account creation"""
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"Bienvenue {user.first_name}! Votre compte a été créé. Vous pouvez maintenant vous connecter.")
            return redirect('login')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'registration/register.html', {'form': form})


def product_list(request):
    """List public products with filtering and search"""
    products = ProductSelector.public_products()
    categories = ProductSelector.get_categories()
    shops = Shop.objects.filter(is_active=True)
    models = (
        Product.objects.filter(status=Product.STATUS_APPROVED, is_available=True, stock_quantity__gt=0)
        .exclude(model="")
        .order_by("model")
        .values_list("model", flat=True)
        .distinct()
    )

    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    shop = request.GET.get("shop", "").strip()
    model = request.GET.get("model", "").strip()
    currency = request.GET.get("currency", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()

    if query:
        products = ProductSelector.search_products(query)
    if category:
        products = products.filter(category__slug=category)
    if shop:
        products = products.filter(shop__slug=shop)
    if model:
        products = products.filter(model=model)
    if currency:
        products = products.filter(currency=currency)
    
    # Use selector for price filtering
    if min_price or max_price:
        min_p = None
        max_p = None
        try:
            if min_price:
                min_p = Decimal(min_price)
        except InvalidOperation:
            min_price = ""
        
        try:
            if max_price:
                max_p = Decimal(max_price)
        except InvalidOperation:
            max_price = ""
        
        products = ProductSelector.filter_by_price_range(products, min_p, max_p)

    context = {
        "products": products,
        "categories": categories,
        "shops": shops,
        "models": models,
        "currencies": Product.CURRENCY_CHOICES,
        "filters": {
            "q": query,
            "category": category,
            "shop": shop,
            "model": model,
            "currency": currency,
            "min_price": min_price,
            "max_price": max_price,
        },
    }
    return render(request, "market/product_list.html", context)


def product_detail(request, pk):
    """Product detail page with messaging"""
    product = get_object_or_404(
        ProductSelector.public_products(),
        pk=pk,
    )
    
    if request.method == "POST":
        form = ProductMessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.product = product
            message.sender = ProductMessage.SENDER_CLIENT
            message.save()
            messages.success(request, "Votre message a ete envoye a la boutique.")
            return redirect("product_detail", pk=product.pk)
    else:
        form = ProductMessageForm()

    # Get related products in same category
    related_products = ProductSelector.public_products().filter(
        category=product.category,
    ).exclude(pk=product.pk)[:3]
    
    return render(
        request,
        "market/product_detail.html",
        {
            "product": product,
            "related_products": related_products,
            "product_messages": product.messages.all(),
            "message_form": form,
        },
    )


@login_required
def submit_product(request):
    if request.method == "POST":
        form = ProductSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.status = Product.STATUS_PENDING
            product.is_available = False
            product.save()
            messages.success(request, "Votre produit a ete recu. La boutique va le verifier avant publication.")
            return redirect("submission_success", pk=product.pk)
    else:
        form = ProductSubmissionForm()

    return render(request, "market/product_submit.html", {"form": form})


def submission_success(request, pk):
    product = get_object_or_404(Product.objects.select_related("category", "shop"), pk=pk)
    return render(request, "market/submission_success.html", {"product": product})


@login_required
def create_order(request, pk):
    """Create a new order for a product"""
    product = get_object_or_404(
        Product.objects.select_related("category", "shop"),
        pk=pk,
        status=Product.STATUS_APPROVED,
        is_available=True,
        stock_quantity__gt=0,
    )
    if request.method == "POST":
        form = OrderForm(request.POST)
        if form.is_valid():
            try:
                # ✅ FIXED: OrderService now handles stock management atomically
                # All data validation and stock updates happen together
                order = OrderService.create_order(
                    product=product,
                    full_name=form.cleaned_data["full_name"],
                    phone=form.cleaned_data["phone"],
                    address=form.cleaned_data["address"],
                    quantity=form.cleaned_data["quantity"],
                    payment_method=form.cleaned_data["payment_method"],
                    notes=form.cleaned_data.get("notes", ""),
                )
                
                messages.success(request, "Commande envoyée. La boutique peut maintenant discuter avec le client.")
                return redirect("order_success", pk=order.pk)
                
            except ValueError as e:
                form.add_error(None, str(e))
                return render(request, "market/order_form.html", {"form": form, "product": product})
    else:
        form = OrderForm()

    return render(request, "market/order_form.html", {"form": form, "product": product})


def order_success(request, pk):
    """Order confirmation page"""
    order = OrderSelector.get_order_with_messages(pk)
    if not order:
        raise get_object_or_404(Order, pk=pk)
    return render(request, "market/order_success.html", {"order": order})


@login_required
def shop_dashboard(request, slug):
    """Shop owner dashboard"""
    shop = get_object_or_404(Shop.objects.select_related("owner"), slug=slug)
    if not request.user.is_staff and request.user != shop.owner:
        raise PermissionDenied
    
    products = shop.products.select_related("category").order_by("-submitted_at", "-created_at")
    pending_products = products.filter(status=Product.STATUS_PENDING)
    
    # Use OrderSelector for efficient queries
    orders = OrderSelector.get_seller_orders(shop)[:12]
    
    conversations = (
        ProductMessage.objects.select_related("product", "product__category")
        .filter(product__shop=shop)
        .order_by("-created_at")[:12]
    )
    return render(
        request,
        "market/shop_dashboard.html",
        {
            "shop": shop,
            "products": products,
            "pending_products": pending_products,
            "orders": orders,
            "conversations": conversations,
        },
    )


@login_required
@user_passes_test(lambda user: user.is_staff)
def central_dashboard(request):
    """Central admin dashboard"""
    shops = (
        Shop.objects.select_related("owner")
        .annotate(product_count=Count("products", filter=Q(products__status=Product.STATUS_APPROVED)))
        .annotate(pending_count=Count("products", filter=Q(products__status=Product.STATUS_PENDING)))
        .order_by("name")
    )
    pending_products = (
        Product.objects.select_related("shop", "category")
        .filter(status=Product.STATUS_PENDING)
        .order_by("-submitted_at", "-created_at")
    )
    
    # Use OrderSelector for recent orders
    recent_orders = OrderSelector.get_orders_by_status(Order.STATUS_PENDING)[:10]
    
    total_validated_products = Product.objects.filter(status=Product.STATUS_APPROVED).count()
    
    return render(
        request,
        "market/central_dashboard.html",
        {
            "shops": shops,
            "pending_products": pending_products,
            "recent_orders": recent_orders,
            "total_validated_products": total_validated_products,
        },
    )


@login_required
def view_cart(request):
    """View user's shopping cart"""
    from sokoletu.apps.orders.services import CartService
    
    cart_summary = CartService.get_cart_summary(request.user)
    return render(request, 'market/cart.html', {'cart_summary': cart_summary})


@login_required
def add_to_cart(request, product_id):
    """Add product to cart"""
    from sokoletu.apps.orders.services import CartService
    
    try:
        product = get_object_or_404(
            Product.objects.select_related("category", "shop"),
            pk=product_id,
            status=Product.STATUS_APPROVED,
            is_available=True,
        )
        quantity = int(request.POST.get('quantity', 1))
        CartService.add_to_cart(request.user, product, quantity)
        messages.success(request, f"'{product.name}' ajouté au panier!")
        return redirect('view_cart')
    except ValueError as e:
        messages.error(request, str(e))
        return redirect('product_detail', pk=product_id)


@login_required
def remove_from_cart(request, product_id):
    """Remove product from cart"""
    from sokoletu.apps.orders.services import CartService
    
    try:
        product = Product.objects.get(pk=product_id)
        CartService.remove_from_cart(request.user, product_id)
        messages.success(request, f"'{product.name}' retiré du panier.")
    except Exception:
        messages.error(request, "Erreur lors de la suppression.")
    
    return redirect('view_cart')


@login_required
def update_cart_quantity(request, product_id):
    """Update quantity of product in cart"""
    from sokoletu.apps.orders.services import CartService
    
    try:
        quantity = int(request.POST.get('quantity', 1))
        CartService.update_cart_item_quantity(request.user, product_id, quantity)
        messages.success(request, "Quantité mise à jour.")
    except Exception:
        messages.error(request, "Erreur lors de la mise à jour.")
    
    return redirect('view_cart')
