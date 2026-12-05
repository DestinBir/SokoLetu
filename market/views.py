from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_POST


def _get404(request, qs, message, redirect_to, *args, **kwargs):
    try:
        return get_object_or_404(qs, *args, **kwargs)
    except Http404:
        messages.error(request, message)
        return None

from .forms import AdminProductForm, CategoryForm, OrderForm, PlatformSettingsForm, ProductMessageForm, ReviewForm, ShopForm, ShopProductForm, UserRegistrationForm
from .models import Category, Delivery, Order, OrderMessage, Product, ProductMessage, Review, Shop
from core.models import Profile
from pricing.models import PlatformSettings
from messaging.models import Notification

# Import new domain services and selectors
from catalog.selectors import ProductSelector
from orders.selectors import OrderSelector

from orders.services import OrderService

def _notify_staff(title, body="", notification_type=Notification.TYPE_SYSTEM, action_url=""):
    Notification.objects.create(
        title=title,
        body=body,
        notification_type=notification_type,
        action_url=action_url,
    )


def _notify_user(user, title, body="", notification_type=Notification.TYPE_SYSTEM, action_url=""):
    if user:
        Notification.objects.create(
            recipient=user,
            title=title,
            body=body,
            notification_type=notification_type,
            action_url=action_url,
        )


def _notifications_for_user(user):
    if user.is_staff:
        return Notification.objects.filter(Q(recipient=user) | Q(recipient__isnull=True))
    return Notification.objects.filter(recipient=user)


@login_required
def dashboard_home(request):
    """Unified dashboard landing page. Staff users see the central admin dashboard;
    regular users see their personal shop dashboard."""
    if request.user.is_staff:
        return central_dashboard(request)
    user_shops = Shop.objects.filter(owner=request.user).order_by("name")
    notifications = _notifications_for_user(request.user)[:6]
    unread_notifications = _notifications_for_user(request.user).filter(is_read=False).count()

    context = {
        "user_shops": user_shops,
        "notifications": notifications,
        "unread_notifications": unread_notifications,
        "stats": {
            "shops": user_shops.count(),
            "products": Product.objects.filter(shop__in=user_shops).count(),
            "orders": Order.objects.filter(product__shop__in=user_shops).count(),
            "pending_products": Product.objects.filter(shop__in=user_shops, status=Product.STATUS_PENDING).count(),
        },
    }
    return render(request, "market/dashboard.html", context)


def register(request):
    """User registration/account creation"""
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            _notify_staff(
                f"Nouvel utilisateur : {user.username}",
                f"{user.get_full_name() or user.username} vient de creer un compte.",
                Notification.TYPE_SYSTEM,
                reverse("dashboard_user_list"),
            )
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
        "filters": {
            "q": query,
            "category": category,
            "shop": shop,
            "model": model,
            "min_price": min_price,
            "max_price": max_price,
        },
    }
    return render(request, "market/product_list.html", context)


def product_detail(request, pk):
    """Product detail page with messaging and reviews"""
    product = _get404(request, ProductSelector.public_products(), "Produit introuvable.", "product_list", pk=pk)
    if product is None:
        return redirect("product_list")
    
    if request.method == "POST":
        form = ProductMessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.product = product
            message.sender = ProductMessage.SENDER_CLIENT
            message.save()
            action_url = reverse("product_detail", kwargs={"pk": product.pk})
            if product.shop:
                _notify_user(
                    product.shop.owner,
                    f"Nouveau message sur {product.name}",
                    message.body[:180],
                    Notification.TYPE_MESSAGE,
                    action_url,
                )
            _notify_staff(
                f"Nouveau message client: {product.name}",
                message.body[:180],
                Notification.TYPE_MESSAGE,
                action_url,
            )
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
            "reviews": product.reviews.select_related("user").all(),
            "review_form": ReviewForm(),
            "user_review": product.reviews.filter(user=request.user).first() if request.user.is_authenticated else None,
        },
    )


@require_POST
@login_required
def add_review(request, pk):
    product = _get404(request, Product, "Produit introuvable.", "product_list", pk=pk, status=Product.STATUS_APPROVED)
    if product is None:
        return redirect("product_list")
    existing = Review.objects.filter(product=product, user=request.user).first()
    if existing:
        messages.error(request, "Vous avez deja donne un avis sur ce produit.")
        return redirect("product_detail", pk=product.pk)

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user
        review.save()
        messages.success(request, "Votre avis a ete enregistre. Merci !")
    else:
        messages.error(request, "Erreur : la note doit etre comprise entre 1 et 5.")
    return redirect("product_detail", pk=product.pk)


@login_required
@user_passes_test(lambda user: user.is_staff)
def admin_add_product(request):
    if request.method == "POST":
        form = AdminProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.status = Product.STATUS_APPROVED
            product.is_available = product.stock_quantity > 0
            product.submitted_by_name = request.user.get_full_name() or request.user.username
            product.submitted_phone = request.user.email
            product.save()
            _notify_staff(
                f"Produit publie par {request.user.username}: {product.name}",
                f"${product.price} - {'Aucune boutique' if not product.shop else product.shop.name}",
                Notification.TYPE_PRODUCT,
                reverse("product_detail", kwargs={"pk": product.pk}),
            )
            messages.success(request, f'Produit "{product.name}" publie avec succes dans le catalogue.')
            return redirect(request.POST.get("next") or "central_dashboard")
    else:
        form = AdminProductForm()

    return render(request, "market/admin_product_form.html", {"form": form})


def submission_success(request, pk):
    product = _get404(request, Product.objects.select_related("category", "shop"), "Produit introuvable.", "product_list", pk=pk)
    if product is None:
        return redirect("product_list")
    return render(request, "market/submission_success.html", {"product": product})


def pricing_preview_json(request, pk):
    from django.http import JsonResponse, HttpResponseNotFound
    from pricing import PricingService

    product = _get404(request, Product, "Produit introuvable.", None, pk=pk, status=Product.STATUS_APPROVED)
    if product is None:
        return HttpResponseNotFound("Produit introuvable")
    try:
        quantity = int(request.GET.get("quantity", 1))
    except (ValueError, TypeError):
        quantity = 1
    quantity = max(1, min(quantity, product.stock_quantity))
    pricing = PricingService().calculate_product_total(product.price, quantity)
    return JsonResponse({
        "subtotal": str(pricing["subtotal"]),
        "platform_commission": str(pricing["platform_commission"]),
        "delivery_fee": str(pricing["delivery_fee"]),
        "total": str(pricing["total"]),
    })


@login_required
def create_order(request, pk):
    """Create a new order for a product"""
    product = _get404(
        request, Product.objects.select_related("category", "shop"),
        "Produit introuvable ou indisponible.", "product_list",
        pk=pk, status=Product.STATUS_APPROVED, is_available=True, stock_quantity__gt=0,
    )
    if product is None:
        return redirect("product_list")
    from pricing import PricingService

    pricing_preview = PricingService().calculate_product_total(product.price, 1)
    form = OrderForm()

    if request.method == "POST":
        form = OrderForm(request.POST)
        qty = form.data.get("quantity", 1)
        try:
            qty = int(qty)
        except (ValueError, TypeError):
            qty = 1
        pricing_preview = PricingService().calculate_product_total(product.price, qty)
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
                action_url = reverse("central_dashboard")
                if order.product.shop:
                    action_url = reverse("shop_dashboard", kwargs={"slug": order.product.shop.slug})
                    _notify_user(
                        order.product.shop.owner,
                        f"Nouvelle commande #{order.pk}",
                        f"{order.full_name} a commande {order.quantity} x {order.product.name}.",
                        Notification.TYPE_ORDER,
                        action_url,
                    )
                _notify_staff(
                    f"Nouvelle commande #{order.pk}",
                    f"{order.full_name} - {order.product.name} ({order.quantity}). Total: ${order.total_amount}.",
                    Notification.TYPE_ORDER,
                    reverse("central_dashboard"),
                )
                
                messages.success(request, "Commande envoyée. La boutique peut maintenant discuter avec le client.")
                return redirect("order_success", pk=order.pk)
                
            except ValueError as e:
                form.add_error(None, str(e))
                return render(
                    request,
                    "market/order_form.html",
                    {"form": form, "product": product, "pricing_preview": pricing_preview},
                )
        else:
            pricing_preview = PricingService().calculate_product_total(product.price, qty)

    return render(
        request,
        "market/order_form.html",
        {"form": form, "product": product, "pricing_preview": pricing_preview},
    )


def order_success(request, pk):
    """Order confirmation page"""
    order = OrderSelector.get_order_with_messages(pk)
    if not order:
        order = _get404(request, Order, "Commande introuvable.", "product_list", pk=pk)
        if order is None:
            return redirect("product_list")
    return render(request, "market/order_success.html", {"order": order})


@login_required
def shop_dashboard(request, slug):
    """Shop owner dashboard"""
    shop = _get404(request, Shop.objects.select_related("owner"), "Boutique introuvable.", "dashboard", slug=slug)
    if shop is None:
        return redirect("dashboard")
    if not request.user.is_staff and request.user != shop.owner:
        messages.error(request, "Vous n'avez pas les droits pour acceder a cette boutique.")
        return redirect("dashboard")
    
    products = shop.products.select_related("category").order_by("-submitted_at", "-created_at")
    pending_products = products.filter(status=Product.STATUS_PENDING)
    approved_products = products.filter(status=Product.STATUS_APPROVED)
    low_stock_products = products.filter(stock_quantity__lte=5)
    
    # Use OrderSelector for efficient queries
    orders_qs = OrderSelector.get_seller_orders(shop)
    orders = orders_qs[:12]
    order_status_counts = orders_qs.values("status").annotate(total=Count("id"))
    revenue_total = (
        orders_qs.exclude(status__in=[Order.STATUS_CANCELLED, Order.STATUS_REFUNDED])
        .annotate(line_total=ExpressionWrapper(F("quantity") * F("product__price"), output_field=DecimalField(max_digits=14, decimal_places=2)))
        .aggregate(total=Sum("line_total"))["total"]
        or 0
    )
    
    conversations = (
        ProductMessage.objects.select_related("product", "product__category")
        .filter(product__shop=shop)
        .order_by("-created_at")[:12]
    )
    notifications = _notifications_for_user(request.user)[:8]
    unread_notifications = _notifications_for_user(request.user).filter(is_read=False).count()
    return render(
        request,
        "market/shop_dashboard.html",
        {
            "shop": shop,
            "products": products,
            "pending_products": pending_products,
            "approved_products": approved_products,
            "low_stock_products": low_stock_products,
            "orders": orders,
            "order_status_counts": order_status_counts,
            "order_status_choices": Order.STATUS_CHOICES,
            "revenue_total": revenue_total,
            "conversations": conversations,
            "notifications": notifications,
            "unread_notifications": unread_notifications,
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
    recent_orders = (
        Order.objects.select_related("product", "product__shop", "delivery")
        .prefetch_related("messages")
        .order_by("-created_at")[:12]
    )
    pending_orders_count = Order.objects.filter(status=Order.STATUS_PENDING).count()
    total_orders = Order.objects.count()
    low_stock_products = (
        Product.objects.select_related("shop", "category")
        .filter(status=Product.STATUS_APPROVED, stock_quantity__lte=5)
        .order_by("stock_quantity", "name")[:8]
    )
    recent_messages = (
        ProductMessage.objects.select_related("product", "product__shop")
        .order_by("-created_at")[:8]
    )
    deliveries = (
        Delivery.objects.select_related("order", "order__product", "order__product__shop")
        .exclude(status=Delivery.STATUS_DELIVERED)
        .order_by("-updated_at")[:10]
    )
    
    total_validated_products = Product.objects.filter(status=Product.STATUS_APPROVED).count()
    total_products = Product.objects.count()
    total_revenue = (
        Order.objects.exclude(status__in=[Order.STATUS_CANCELLED, Order.STATUS_REFUNDED])
        .annotate(line_total=ExpressionWrapper(F("quantity") * F("product__price"), output_field=DecimalField(max_digits=14, decimal_places=2)))
        .aggregate(total=Sum("line_total"))["total"]
        or 0
    )
    notifications = _notifications_for_user(request.user)[:10]
    unread_notifications = _notifications_for_user(request.user).filter(is_read=False).count()
    
    return render(
        request,
        "market/central_dashboard.html",
        {
            "shops": shops,
            "pending_products": pending_products,
            "recent_orders": recent_orders,
            "order_status_choices": Order.STATUS_CHOICES,
            "pending_orders_count": pending_orders_count,
            "total_orders": total_orders,
            "total_products": total_products,
            "total_revenue": total_revenue,
            "low_stock_products": low_stock_products,
            "recent_messages": recent_messages,
            "deliveries": deliveries,
            "delivery_status_choices": Delivery.STATUS_CHOICES,
            "total_validated_products": total_validated_products,
            "notifications": notifications,
            "unread_notifications": unread_notifications,
        },
    )


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def moderate_product(request, pk):
    product = _get404(request, Product.objects.select_related("shop", "shop__owner"), "Produit introuvable.", "central_dashboard", pk=pk)
    if product is None:
        return redirect("central_dashboard")
    action = request.POST.get("action")

    if action == "approve":
        product.status = Product.STATUS_APPROVED
        product.is_available = product.stock_quantity > 0
        message = f"{product.name} est maintenant publie dans le catalogue."
    elif action == "reject":
        product.status = Product.STATUS_REJECTED
        product.is_available = False
        message = f"{product.name} a ete rejete et ne sera pas publie."
    else:
        messages.error(request, "Action de moderation inconnue.")
        return redirect("central_dashboard")

    product.save(update_fields=["status", "is_available"])
    if product.shop:
        _notify_user(
            product.shop.owner,
            f"Moderation produit: {product.name}",
            message,
            Notification.TYPE_PRODUCT,
            reverse("shop_dashboard", kwargs={"slug": product.shop.slug}),
        )
    messages.success(request, message)
    return redirect(request.POST.get("next") or "central_dashboard")


@login_required
@require_POST
def update_order_status(request, pk):
    order = _get404(request, Order.objects.select_related("product", "product__shop", "product__shop__owner"), "Commande introuvable.", "central_dashboard", pk=pk)
    if order is None:
        return redirect("central_dashboard")
    if not request.user.is_staff:
        messages.error(request, "Vous n'avez pas les droits pour modifier cette commande.")
        return redirect("central_dashboard")

    new_status = request.POST.get("status")
    dashboard_url = "central_dashboard"

    try:
        new_status_label = dict(Order.STATUS_CHOICES).get(new_status, new_status)
        OrderService.update_order_status(
            order,
            new_status,
            f"Statut mis a jour: {new_status_label}",
        )
    except Exception as exc:
        messages.error(request, str(exc))
        return redirect(request.POST.get("next") or dashboard_url)

    if order.product.shop:
        _notify_user(
            order.product.shop.owner,
            f"Commande #{order.pk} mise a jour",
            f"Nouveau statut: {order.get_status_display()}",
            Notification.TYPE_ORDER,
            reverse("shop_dashboard", kwargs={"slug": order.product.shop.slug}),
        )
    _notify_staff(
        f"Commande #{order.pk} mise a jour",
        f"{order.product.name}: {order.get_status_display()}",
        Notification.TYPE_ORDER,
        reverse("central_dashboard"),
    )
    messages.success(request, f"Commande #{order.pk} mise a jour.")
    return redirect(request.POST.get("next") or dashboard_url)


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def update_delivery(request, pk):
    delivery = _get404(
        request, Delivery.objects.select_related("order", "order__product", "order__product__shop"),
        "Livraison introuvable.", "central_dashboard", pk=pk,
    )
    if delivery is None:
        return redirect("central_dashboard")
    status = request.POST.get("status", delivery.status)
    if status not in dict(Delivery.STATUS_CHOICES):
        messages.error(request, "Statut de livraison inconnu.")
        return redirect(request.POST.get("next") or "central_dashboard")

    delivery.status = status
    delivery.pickup_address = request.POST.get("pickup_address", "").strip()
    delivery.delivery_address = request.POST.get("delivery_address", "").strip()
    delivery.description = request.POST.get("description", "").strip()
    delivery.assigned_to = request.POST.get("assigned_to", "").strip()
    delivery.save()

    OrderMessage.objects.create(
        order=delivery.order,
        sender=OrderMessage.SENDER_LOGISTICS,
        body=f"Livraison mise a jour: {delivery.get_status_display()}. {delivery.description}".strip(),
    )
    _notify_staff(
        f"Livraison commande #{delivery.order_id}",
        f"{delivery.get_status_display()} - {delivery.delivery_address}",
        Notification.TYPE_ORDER,
        reverse("central_dashboard"),
    )
    messages.success(request, f"Livraison de la commande #{delivery.order_id} mise a jour.")
    return redirect(request.POST.get("next") or "central_dashboard")


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def add_order_message(request, pk):
    order = _get404(request, Order.objects.select_related("product"), "Commande introuvable.", "central_dashboard", pk=pk)
    if order is None:
        return redirect("central_dashboard")
    body = request.POST.get("body", "").strip()
    if not body:
        messages.error(request, "Le message interne ne peut pas etre vide.")
        return redirect(request.POST.get("next") or "central_dashboard")

    OrderMessage.objects.create(
        order=order,
        sender=OrderMessage.SENDER_SUPPORT,
        body=body,
    )
    _notify_staff(
        f"Message interne commande #{order.pk}",
        body[:180],
        Notification.TYPE_MESSAGE,
        reverse("central_dashboard"),
    )
    messages.success(request, f"Message ajoute a la commande #{order.pk}.")
    return redirect(request.POST.get("next") or "central_dashboard")


@login_required
@require_POST
def mark_notification_read(request, pk):
    notification = _get404(request, _notifications_for_user(request.user), "Notification introuvable.", "central_dashboard", pk=pk)
    if notification is None:
        return redirect("central_dashboard")
    notification.mark_read()
    return redirect(request.POST.get("next") or "central_dashboard")


@login_required
@require_POST
def mark_all_notifications_read(request):
    _notifications_for_user(request.user).filter(is_read=False).update(
        is_read=True,
        read_at=timezone.now(),
    )
    return redirect(request.POST.get("next") or "central_dashboard")


@login_required
def view_cart(request):
    """View user's shopping cart"""
    from orders.services import CartService
    
    cart_summary = CartService.get_cart_summary(request.user)
    return render(request, 'market/cart.html', {'cart_summary': cart_summary})


@login_required
def add_to_cart(request, product_id):
    """Add product to cart"""
    from orders.services import CartService

    product = _get404(
        request, Product.objects.select_related("category", "shop"),
        "Produit introuvable ou indisponible.", "product_list",
        pk=product_id, status=Product.STATUS_APPROVED, is_available=True,
    )
    if product is None:
        return redirect("product_list")
    try:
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
    from orders.services import CartService
    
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
    from orders.services import CartService
    
    try:
        quantity = int(request.POST.get('quantity', 1))
        CartService.update_cart_item_quantity(request.user, product_id, quantity)
        messages.success(request, "Quantité mise à jour.")
    except Exception:
        messages.error(request, "Erreur lors de la mise à jour.")
    
    return redirect('view_cart')


def logout_view(request):
    """Custom logout view that handles GET and POST requests, compatible with Django 5.x+"""
    from django.contrib.auth import logout as auth_logout
    auth_logout(request)
    messages.success(request, "Vous avez été déconnecté avec succès.")
    return redirect("product_list")


@login_required
def user_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        address = request.POST.get("address", "").strip()
        bio = request.POST.get("bio", "").strip()
        avatar = request.FILES.get("avatar")

        if first_name:
            request.user.first_name = first_name
        if last_name:
            request.user.last_name = last_name
        if email:
            request.user.email = email

        if phone:
            profile.phone = phone
        if address:
            profile.address = address
        if bio:
            profile.bio = bio
        if avatar:
            profile.avatar = avatar

        request.user.save()
        profile.save()
        messages.success(request, "Profil mis a jour avec succes.")
        return redirect("user_profile")

    user_shops = Shop.objects.filter(owner=request.user).order_by("name")
    notifications = _notifications_for_user(request.user)[:6]
    unread_notifications = _notifications_for_user(request.user).filter(is_read=False).count()
    return render(request, "market/profile.html", {
        "profile": profile,
        "user_shops": user_shops,
        "notifications": notifications,
        "unread_notifications": unread_notifications,
    })


# ─── Custom dashboard management views (replacing Django admin) ───────────────

@login_required
@user_passes_test(lambda user: user.is_staff)
def dashboard_product_list(request):
    q = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "")
    products = Product.objects.select_related("shop", "category").order_by("-created_at")
    if q:
        products = products.filter(Q(name__icontains=q) | Q(shop__name__icontains=q))
    if status_filter:
        products = products.filter(status=status_filter)
    return render(request, "market/dashboard_product_list.html", {
        "products": products,
        "status_choices": Product.STATUS_CHOICES,
        "q": q,
        "current_status": status_filter,
    })


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def product_validate(request, pk):
    product = _get404(request, Product, "Produit introuvable.", "dashboard_product_list", pk=pk)
    if product is None:
        return redirect("dashboard_product_list")
    new_status = request.POST.get("status", "")
    if new_status not in (Product.STATUS_APPROVED, Product.STATUS_REJECTED):
        messages.error(request, "Statut invalide.")
        return redirect("dashboard_product_list")
    old_status = product.status
    product.status = new_status
    if new_status == Product.STATUS_APPROVED:
        product.is_available = product.stock_quantity > 0
        product.save(update_fields=["status", "is_available"])
        messages.success(request, f"Produit « {product.name} » approuve.")
        if product.shop and product.shop.owner:
            _notify_user(
                product.shop.owner,
                f"Produit approuve : {product.name}",
                f"Votre produit « {product.name} » a ete approuve et est visible sur le catalogue.",
                Notification.TYPE_PRODUCT,
                reverse("product_detail", kwargs={"pk": product.pk}),
            )
    else:
        product.save(update_fields=["status"])
        messages.success(request, f"Produit « {product.name} » rejete.")
        if product.shop and product.shop.owner:
            _notify_user(
                product.shop.owner,
                f"Produit rejete : {product.name}",
                f"Votre produit « {product.name} » a ete rejete. Contactez l'equipe pour plus d'informations.",
                Notification.TYPE_PRODUCT,
                reverse("dashboard_product_list"),
            )
    return redirect("dashboard_product_list")


@login_required
@user_passes_test(lambda user: user.is_staff)
def dashboard_product_edit(request, pk):
    product = _get404(request, Product.objects.select_related("shop", "category"), "Produit introuvable.", "dashboard_product_list", pk=pk)
    if product is None:
        return redirect("dashboard_product_list")
    if request.method == "POST":
        from .forms import AdminProductForm
        form = AdminProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            p = form.save(commit=False)
            p.is_available = p.stock_quantity > 0
            p.save()
            messages.success(request, f'Produit "{p.name}" mis a jour.')
            return redirect(request.POST.get("next") or "dashboard_product_list")
    else:
        from .forms import AdminProductForm
        form = AdminProductForm(instance=product)
    return render(request, "market/dashboard_product_form.html", {
        "form": form,
        "product": product,
    })


@login_required
@user_passes_test(lambda user: user.is_staff)
def dashboard_product_delete(request, pk):
    product = _get404(request, Product.objects.prefetch_related("orders"), "Produit introuvable.", "dashboard_product_list", pk=pk)
    if product is None:
        return redirect("dashboard_product_list")
    order_count = product.orders.count()
    if request.method == "POST":
        name = product.name
        if order_count > 0:
            messages.error(
                request,
                f'Impossible de supprimer "{name}" car {order_count} commande(s) y sont liees. '
                f'Rendez-le plutot indisponible (stock = 0).'
            )
            return redirect("dashboard_product_list")
        product.delete()
        messages.success(request, f'Produit "{name}" supprime.')
        return redirect("dashboard_product_list")
    return render(request, "market/dashboard_product_confirm_delete.html", {
        "product": product,
        "order_count": order_count,
    })


@login_required
@user_passes_test(lambda user: user.is_staff or user.profile.is_owner())
def dashboard_category_list(request):
    categories = Category.objects.annotate(
        product_count=Count("products", filter=Q(products__status=Product.STATUS_APPROVED)),
    ).order_by("name")
    return render(request, "market/dashboard_category_list.html", {"categories": categories})


@login_required
@user_passes_test(lambda user: user.is_staff or user.profile.is_owner())
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            _notify_staff(
                f"Categorie creee : {category.name}",
                f"« {category.name} » a ete ajoutee aux categories.",
                Notification.TYPE_SYSTEM,
                reverse("dashboard_category_list"),
            )
            messages.success(request, f"Categorie « {category.name} » creee avec succes !")
            return redirect("dashboard_category_list")
    else:
        form = CategoryForm()
    return render(request, "market/dashboard_category_form.html", {"form": form, "creating": True})


@login_required
@user_passes_test(lambda user: user.is_staff or user.profile.is_owner())
def category_edit(request, slug):
    category = _get404(request, Category, "Categorie introuvable.", "dashboard_category_list", slug=slug)
    if category is None:
        return redirect("dashboard_category_list")
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f"Categorie « {category.name} » modifiee avec succes !")
            return redirect("dashboard_category_list")
    else:
        form = CategoryForm(instance=category)
    return render(request, "market/dashboard_category_form.html", {"form": form, "category": category, "creating": False})


@login_required
@user_passes_test(lambda user: user.is_staff or user.profile.is_owner())
def category_delete(request, slug):
    category = _get404(request, Category, "Categorie introuvable.", "dashboard_category_list", slug=slug)
    if category is None:
        return redirect("dashboard_category_list")
    if request.method == "POST":
        name = category.name
        category.delete()
        messages.success(request, f"Categorie « {name} » supprimee.")
        return redirect("dashboard_category_list")
    return render(request, "market/dashboard_category_confirm_delete.html", {"category": category})


@login_required
def shop_create(request):
    if not request.user.profile.can_manage_shop():
        messages.error(request, "Vous n'avez pas les droits pour creer une boutique.")
        return redirect("dashboard")
    if request.method == "POST":
        form = ShopForm(request.POST, user=request.user)
        if form.is_valid():
            shop = form.save(commit=False)
            if request.user.profile.is_admin():
                shop.owner = form.cleaned_data["owner"]
            else:
                shop.owner = request.user
            shop.slug = slugify(shop.name)
            count = 1
            base_slug = shop.slug
            while Shop.objects.filter(slug=shop.slug).exists():
                shop.slug = f"{base_slug}-{count}"
                count += 1
            shop.save()
            _notify_staff(
                f"Nouvelle boutique : {shop.name}",
                f"La boutique « {shop.name} » a ete creee par {request.user.username}.",
                Notification.TYPE_SYSTEM,
                reverse("dashboard_shop_list"),
            )
            messages.success(request, f"Boutique « {shop.name} » creee avec succes !")
            return redirect("shop_dashboard", slug=shop.slug)
    else:
        form = ShopForm(user=request.user)
    return render(request, "market/dashboard_shop_form.html", {"form": form, "creating": True})


@login_required
def shop_edit(request, slug):
    shop = _get404(request, Shop, "Boutique introuvable.", "dashboard", slug=slug)
    if shop is None:
        return redirect("dashboard")
    if not request.user.is_staff and request.user != shop.owner:
        messages.error(request, "Vous n'avez pas les droits pour modifier cette boutique.")
        return redirect("dashboard")
    if request.method == "POST":
        form = ShopForm(request.POST, instance=shop, user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            if request.user.is_staff:
                updated.owner = form.cleaned_data["owner"]
            if updated.name != shop.name:
                updated.slug = slugify(updated.name)
                count = 1
                base_slug = updated.slug
                while Shop.objects.filter(slug=updated.slug).exclude(pk=shop.pk).exists():
                    updated.slug = f"{base_slug}-{count}"
                    count += 1
            updated.save()
            messages.success(request, f"Boutique « {updated.name} » modifiee avec succes !")
            return redirect("shop_dashboard", slug=updated.slug)
    else:
        form = ShopForm(instance=shop, user=request.user)
    return render(request, "market/dashboard_shop_form.html", {"form": form, "shop": shop, "creating": False})


@login_required
def shop_delete(request, slug):
    shop = _get404(request, Shop, "Boutique introuvable.", "dashboard", slug=slug)
    if shop is None:
        return redirect("dashboard")
    if not request.user.is_staff and request.user != shop.owner:
        messages.error(request, "Vous n'avez pas les droits pour supprimer cette boutique.")
        return redirect("dashboard")
    if request.method == "POST":
        name = shop.name
        shop.products.update(is_available=False, stock_quantity=0)
        shop.delete()
        messages.success(request, f"Boutique « {name} » supprimee.")
        return redirect("dashboard")
    return render(request, "market/dashboard_shop_confirm_delete.html", {"shop": shop})


@login_required
def shop_product_create(request, slug):
    shop = _get404(request, Shop, "Boutique introuvable.", "dashboard", slug=slug)
    if shop is None:
        return redirect("dashboard")
    if not request.user.profile.can_manage_shop() and request.user != shop.owner:
        messages.error(request, "Vous n'avez pas les droits pour ajouter un produit a cette boutique.")
        return redirect("dashboard")
    if request.method == "POST":
        form = ShopProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.shop = shop
            product.status = Product.STATUS_APPROVED
            product.is_available = product.stock_quantity > 0
            product.save()
            messages.success(request, f'Produit "{product.name}" publie dans {shop.name}.')
            return redirect("shop_dashboard", slug=shop.slug)
    else:
        form = ShopProductForm()
    return render(request, "market/dashboard_product_form.html", {
        "form": form,
        "shop": shop,
        "creating": True,
    })


@login_required
def shop_product_edit(request, slug, pk):
    shop = _get404(request, Shop, "Boutique introuvable.", "dashboard", slug=slug)
    if shop is None:
        return redirect("dashboard")
    if not request.user.is_staff and request.user != shop.owner:
        messages.error(request, "Vous n'avez pas les droits pour modifier ce produit.")
        return redirect("shop_dashboard", slug=slug)
    product = _get404(request, Product, "Produit introuvable dans cette boutique.", "shop_dashboard", pk=pk, shop=shop)
    if product is None:
        return redirect("shop_dashboard", slug=shop.slug)
    if request.method == "POST":
        form = ShopProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            p = form.save(commit=False)
            p.is_available = p.stock_quantity > 0
            p.status = Product.STATUS_APPROVED
            p.save()
            messages.success(request, f'Produit "{p.name}" mis a jour.')
            return redirect("shop_dashboard", slug=shop.slug)
    else:
        form = ShopProductForm(instance=product)
    return render(request, "market/shop_product_form.html", {
        "form": form,
        "shop": shop,
        "product": product,
        "creating": False,
    })


@login_required
def shop_product_delete(request, slug, pk):
    shop = _get404(request, Shop, "Boutique introuvable.", "dashboard", slug=slug)
    if shop is None:
        return redirect("dashboard")
    if not request.user.is_staff and request.user != shop.owner:
        messages.error(request, "Vous n'avez pas les droits pour supprimer ce produit.")
        return redirect("shop_dashboard", slug=slug)
    product = _get404(request, Product.objects.prefetch_related("orders"), "Produit introuvable.", "shop_dashboard", pk=pk, shop=shop)
    if product is None:
        return redirect("shop_dashboard", slug=shop.slug)
    order_count = product.orders.count()
    if request.method == "POST":
        name = product.name
        if order_count > 0:
            messages.error(
                request,
                f'Impossible de supprimer "{name}" car {order_count} commande(s) y sont liees. '
                f'Rendez-le plutot indisponible (stock = 0).'
            )
            return redirect("shop_dashboard", slug=shop.slug)
        product.delete()
        messages.success(request, f'Produit "{name}" supprime de {shop.name}.')
        return redirect("shop_dashboard", slug=shop.slug)
    return render(request, "market/shop_product_confirm_delete.html", {
        "shop": shop,
        "product": product,
        "order_count": order_count,
    })


def shop_detail(request, slug):
    shop = _get404(
        request, Shop.objects.prefetch_related("products__category"),
        "Boutique introuvable.", "product_list", slug=slug, is_active=True,
    )
    if shop is None:
        return redirect("product_list")
    products = shop.products.filter(
        status=Product.STATUS_APPROVED, is_available=True
    ).select_related("category").order_by("-created_at")
    return render(request, "market/shop_detail.html", {"shop": shop, "products": products})


@login_required
@user_passes_test(lambda user: user.is_staff)
def dashboard_shop_list(request):
    shops = (
        Shop.objects.select_related("owner")
        .annotate(product_count=Count("products", filter=Q(products__status=Product.STATUS_APPROVED)))
        .annotate(pending_count=Count("products", filter=Q(products__status=Product.STATUS_PENDING)))
        .order_by("name")
    )
    return render(request, "market/dashboard_shop_list.html", {"shops": shops})


@login_required
@user_passes_test(lambda user: user.is_staff)
def dashboard_order_list(request):
    q = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "")
    orders = Order.objects.select_related("product", "product__shop", "delivery").order_by("-created_at")
    if q:
        orders = orders.filter(Q(full_name__icontains=q) | Q(product__name__icontains=q) | Q(phone__icontains=q))
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(request, "market/dashboard_order_list.html", {
        "orders": orders,
        "order_status_choices": Order.STATUS_CHOICES,
        "q": q,
        "current_status": status_filter,
    })


@login_required
@user_passes_test(lambda user: user.is_staff)
def dashboard_delivery_list(request):
    status_filter = request.GET.get("status", "")
    deliveries = Delivery.objects.select_related("order", "order__product", "order__product__shop").order_by("-updated_at")
    if status_filter:
        deliveries = deliveries.filter(status=status_filter)
    return render(request, "market/dashboard_delivery_list.html", {
        "deliveries": deliveries,
        "delivery_status_choices": Delivery.STATUS_CHOICES,
        "current_status": status_filter,
    })


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def send_notification(request):
    target = request.POST.get("target", "")
    title = request.POST.get("title", "").strip()
    body = request.POST.get("body", "").strip()
    user_id = request.POST.get("user_id", "")

    if not title:
        messages.error(request, "Le titre est obligatoire.")
        return redirect("dashboard_notification_list")

    recipients = []
    if target == "all":
        recipients = User.objects.filter(is_active=True)
    elif target == "customers":
        recipients = User.objects.filter(is_active=True, profile__role=Profile.ROLE_CUSTOMER)
    elif target == "owners":
        recipients = User.objects.filter(is_active=True, profile__role=Profile.ROLE_OWNER)
    elif target == "admins":
        recipients = User.objects.filter(is_active=True, is_staff=True)
    elif target == "user" and user_id:
        user = _get404(request, User, "Utilisateur introuvable.", "dashboard_notification_list", pk=user_id)
        if user is None:
            return redirect("dashboard_notification_list")
        recipients = [user]
    else:
        messages.error(request, "Cible invalide.")
        return redirect("dashboard_notification_list")

    for user in recipients:
        Notification.objects.create(
            recipient=user,
            title=title,
            body=body,
            notification_type=Notification.TYPE_SYSTEM,
        )

    messages.success(request, f"Notification envoyee a {len(recipients)} utilisateur(s).")
    return redirect("dashboard_notification_list")


@login_required
@user_passes_test(lambda user: user.is_staff or user.profile.is_owner())
def dashboard_notification_list(request):
    notifications = _notifications_for_user(request.user).order_by("-created_at")
    users = User.objects.filter(is_active=True).select_related("profile").order_by("username")
    return render(request, "market/dashboard_notification_list.html", {
        "notifications": notifications,
        "users": users,
    })


@login_required
@user_passes_test(lambda user: user.is_staff)
def dashboard_user_list(request):
    q = request.GET.get("q", "").strip()
    role = request.GET.get("role", "").strip()
    users = User.objects.select_related("profile").order_by("-date_joined")
    if q:
        users = users.filter(Q(username__icontains=q) | Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    if role == "admin":
        users = users.filter(is_staff=True)
    elif role == "owner":
        users = users.filter(profile__role=Profile.ROLE_OWNER)
    elif role == "active":
        users = users.filter(is_active=True)
    elif role == "inactive":
        users = users.filter(is_active=False)
    return render(request, "market/dashboard_user_list.html", {
        "users": users,
        "q": q,
        "current_role": role,
    })


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def user_toggle_active(request, pk):
    target = _get404(request, User, "Utilisateur introuvable.", "dashboard_user_list", pk=pk)
    if target is None:
        return redirect("dashboard_user_list")
    if target == request.user:
        messages.error(request, "Vous ne pouvez pas desactiver votre propre compte.")
        return redirect("dashboard_user_list")
    target.is_active = not target.is_active
    target.save()
    status = "active" if target.is_active else "inactive"
    messages.success(request, f"Utilisateur « {target.username} » est maintenant {status}.")
    return redirect("dashboard_user_list")


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def user_toggle_staff(request, pk):
    target = _get404(request, User, "Utilisateur introuvable.", "dashboard_user_list", pk=pk)
    if target is None:
        return redirect("dashboard_user_list")
    if target == request.user:
        messages.error(request, "Vous ne pouvez pas modifier vos propres privileges.")
        return redirect("dashboard_user_list")
    target.is_staff = not target.is_staff
    target.save()
    profile = target.profile
    profile.role = Profile.ROLE_ADMIN if target.is_staff else Profile.ROLE_CUSTOMER
    profile.save()
    role = "administrateur" if target.is_staff else "utilisateur standard"
    messages.success(request, f"« {target.username} » est maintenant {role}.")
    return redirect("dashboard_user_list")


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def user_toggle_owner(request, pk):
    target = _get404(request, User, "Utilisateur introuvable.", "dashboard_user_list", pk=pk)
    if target is None:
        return redirect("dashboard_user_list")
    if target == request.user:
        messages.error(request, "Vous ne pouvez pas modifier vos propres privileges.")
        return redirect("dashboard_user_list")
    profile = target.profile
    if profile.is_owner():
        profile.role = Profile.ROLE_CUSTOMER
        profile.save()
        messages.success(request, f"« {target.username} » n'est plus proprietaire.")
    else:
        profile.role = Profile.ROLE_OWNER
        profile.save()
        messages.success(request, f"« {target.username} » est maintenant proprietaire.")
    return redirect("dashboard_user_list")


def faq(request):
    return render(request, "market/faq.html")


@login_required
@user_passes_test(lambda u: u.is_staff)
def dashboard_settings(request):
    settings = PlatformSettings.get_settings()
    if request.method == "POST":
        form = PlatformSettingsForm(request.POST, instance=settings)
        if form.is_valid():
            form.save()
            messages.success(request, "Parametres mis a jour avec succes.")
            return redirect("dashboard_settings")
    else:
        form = PlatformSettingsForm(instance=settings)
    return render(request, "market/dashboard_settings.html", {
        "form": form,
    })


from django.http import JsonResponse
def manifest_json(request):
    manifest = {
        "name": "SokoLetu: Marché Local",
        "short_name": "SokoLetu",
        "description": "La marketplace locale pour découvrir et commander les meilleurs produits de vos boutiques préférées.",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0f172a",
        "theme_color": "#f97316",
        "orientation": "portrait-primary",
        "icons": [
            {
                "src": "/static/images/logo_black.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": "/static/images/logo_black.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable",
            },
        ],
    }
    return JsonResponse(manifest)


from django.http import HttpResponse
from django.templatetags.static import static
def service_worker(request):
    sw_script = f"""
const CACHE = 'sokoletu-v1';
const STATIC_CACHE = 'sokoletu-static-v1';
const PAGE_CACHE = 'sokoletu-pages-v1';

const PRECACHE_STATIC = [
  '{static("css/sokoletu.css")}',
  '{static("images/logo_black.png")}',
  '{static("images/logo_white.png")}',
];

const PRECACHE_PAGES = [
  '/',
  '/faq/',
  '/connexion/',
  '/inscription/',
];

self.addEventListener('install', (event) => {{
  event.waitUntil(
    Promise.all([
      caches.open(CACHE).then((cache) => cache.addAll(PRECACHE_STATIC)),
      caches.open(PAGE_CACHE).then((cache) => cache.addAll(PRECACHE_PAGES)),
    ]).then(() => self.skipWaiting())
  );
}});

self.addEventListener('activate', (event) => {{
  const keep = [CACHE, STATIC_CACHE, PAGE_CACHE];
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((k) => !keep.includes(k)).map((k) => caches.delete(k))
    )).then(() => self.clients.claim())
  );
}});

self.addEventListener('fetch', (event) => {{
  const {{ request }} = event;
  const url = new URL(request.url);

  // Only handle same-origin requests
  if (url.origin !== location.origin) return;

  // Static assets: cache-first
  if (url.pathname.startsWith('/static/')) {{
    event.respondWith(
      caches.match(request).then((cached) => cached || fetch(request).then((res) => {{
        const clone = res.clone();
        caches.open(STATIC_CACHE).then((cache) => cache.put(request, clone));
        return res;
      }}))
    );
    return;
  }}

  // Pages: network-first, fallback to cache
  if (request.mode === 'navigate') {{
    event.respondWith(
      fetch(request).then((res) => {{
        const clone = res.clone();
        caches.open(PAGE_CACHE).then((cache) => cache.put(request, clone));
        return res;
      }}).catch(() => caches.match(request).then((cached) => cached || caches.match('/faq/')))
    );
    return;
  }}

  // Everything else: network-first
  event.respondWith(
    fetch(request).then((res) => {{
      const clone = res.clone();
      caches.open(CACHE).then((cache) => cache.put(request, clone));
      return res;
    }}).catch(() => caches.match(request))
  );
}});
"""
    return HttpResponse(sw_script, content_type="application/javascript")
