from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import OrderForm, ProductMessageForm, ProductSubmissionForm
from .models import Category, Order, OrderMessage, Product, ProductMessage, Shop

# Import new domain services and selectors
from sokoletu.apps.catalog.selectors import ProductSelector
from sokoletu.apps.orders.selectors import OrderSelector
from sokoletu.apps.orders.services import OrderService
from sokoletu.apps.pricing import PricingService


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
            with transaction.atomic():
                product = Product.objects.select_for_update().get(pk=product.pk)
                quantity = form.cleaned_data["quantity"]
                
                try:
                    # Use OrderService to create order with validation
                    order = OrderService.create_order(
                        product=product,
                        full_name=form.cleaned_data["full_name"],
                        phone=form.cleaned_data["phone"],
                        address=form.cleaned_data["address"],
                        quantity=quantity,
                        payment_method=form.cleaned_data["payment_method"],
                        notes=form.cleaned_data.get("notes", ""),
                    )
                    
                    # Update stock
                    product.stock_quantity -= quantity
                    if product.stock_quantity == 0:
                        product.is_available = False
                    product.save(update_fields=["stock_quantity", "is_available"])
                    
                except ValueError as e:
                    form.add_error(None, str(e))
                    return render(request, "market/order_form.html", {"form": form, "product": product})
                
                messages.success(request, "Commande envoyee. La boutique peut maintenant discuter avec le client.")
                return redirect("order_success", pk=order.pk)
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
    
    return render(
        request,
        "market/central_dashboard.html",
        {
            "shops": shops,
            "pending_products": pending_products,
            "recent_orders": recent_orders,
        },
    )
