from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import OrderForm, ProductMessageForm, ProductSubmissionForm
from .models import Category, Order, OrderMessage, Product, ProductMessage, Shop


def product_list(request):
    products = (
        Product.objects.select_related("category", "shop")
        .filter(status=Product.STATUS_APPROVED, is_available=True, stock_quantity__gt=0)
    )
    categories = Category.objects.all()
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
        products = products.filter(
            Q(name__icontains=query)
            | Q(model__icontains=query)
            | Q(description__icontains=query)
            | Q(shop__name__icontains=query)
        )
    if category:
        products = products.filter(category__slug=category)
    if shop:
        products = products.filter(shop__slug=shop)
    if model:
        products = products.filter(model=model)
    if currency:
        products = products.filter(currency=currency)
    if min_price:
        try:
            products = products.filter(price__gte=Decimal(min_price))
        except InvalidOperation:
            min_price = ""
    if max_price:
        try:
            products = products.filter(price__lte=Decimal(max_price))
        except InvalidOperation:
            max_price = ""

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
    product = get_object_or_404(
        Product.objects.select_related("category", "shop").prefetch_related("messages"),
        pk=pk,
        status=Product.STATUS_APPROVED,
        is_available=True,
        stock_quantity__gt=0,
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

    related_products = (
        Product.objects.filter(
            category=product.category,
            status=Product.STATUS_APPROVED,
            is_available=True,
            stock_quantity__gt=0,
        )
        .exclude(pk=product.pk)
        .select_related("category", "shop")[:3]
    )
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
                if quantity > product.stock_quantity:
                    form.add_error("quantity", f"Stock disponible: {product.stock_quantity}.")
                    return render(request, "market/order_form.html", {"form": form, "product": product})

                order = form.save(commit=False)
                order.product = product
                order.save()
                product.stock_quantity -= quantity
                if product.stock_quantity == 0:
                    product.is_available = False
                product.save(update_fields=["stock_quantity", "is_available"])

                if order.notes:
                    OrderMessage.objects.create(
                        order=order,
                        sender=OrderMessage.SENDER_CLIENT,
                        body=order.notes,
                    )

            messages.success(request, "Commande envoyee. La boutique peut maintenant discuter avec le client.")
            return redirect("order_success", pk=order.pk)
    else:
        form = OrderForm()

    return render(request, "market/order_form.html", {"form": form, "product": product})


def order_success(request, pk):
    order = get_object_or_404(
        Order.objects.select_related("product", "product__shop").prefetch_related("messages"),
        pk=pk,
    )
    return render(request, "market/order_success.html", {"order": order})


@login_required
def shop_dashboard(request, slug):
    shop = get_object_or_404(Shop.objects.select_related("owner"), slug=slug)
    if not request.user.is_staff and request.user != shop.owner:
        raise PermissionDenied
    products = shop.products.select_related("category").order_by("-submitted_at", "-created_at")
    pending_products = products.filter(status=Product.STATUS_PENDING)
    orders = (
        Order.objects.select_related("product")
        .filter(product__shop=shop)
        .prefetch_related("messages")
        .order_by("-created_at")[:12]
    )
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
    recent_orders = Order.objects.select_related("product", "product__shop").order_by("-created_at")[:10]
    return render(
        request,
        "market/central_dashboard.html",
        {
            "shops": shops,
            "pending_products": pending_products,
            "recent_orders": recent_orders,
        },
    )
