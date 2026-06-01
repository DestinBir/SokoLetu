from django.db import models
from django.contrib.auth.models import User
from sokoletu.apps.catalog.models import Product


class Order(models.Model):
    """Customer order placed for a product."""
    # Payment methods
    PAYMENT_CASH = "cash"
    PAYMENT_AIRTEL = "airtel_money"
    PAYMENT_CHOICES = [
        (PAYMENT_CASH, "Cash a la livraison"),
        (PAYMENT_AIRTEL, "Airtel Money a la livraison"),
    ]

    # Order statuses per specification
    STATUS_PENDING = "pending"
    STATUS_VALIDATED = "validated"
    STATUS_SELLER_CONFIRMED = "seller_confirmed"
    STATUS_PREPARING = "preparing"
    STATUS_SHIPPING = "shipping"
    STATUS_DELIVERED = "delivered"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"
    STATUS_REFUNDED = "refunded"

    STATUS_CHOICES = [
        (STATUS_PENDING, "En attente"),
        (STATUS_VALIDATED, "Validee"),
        (STATUS_SELLER_CONFIRMED, "Confirmee par vendeur"),
        (STATUS_PREPARING, "En preparation"),
        (STATUS_SHIPPING, "En livraison"),
        (STATUS_DELIVERED, "Livree"),
        (STATUS_COMPLETED, "Completee"),
        (STATUS_CANCELLED, "Annulee"),
        (STATUS_REFUNDED, "Remboursee"),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="produit",
    )
    full_name = models.CharField("nom complet", max_length=160)
    phone = models.CharField("telephone", max_length=40)
    address = models.CharField("adresse de livraison", max_length=255)
    quantity = models.PositiveIntegerField("quantite", default=1)
    payment_method = models.CharField(
        "mode de paiement",
        max_length=20,
        choices=PAYMENT_CHOICES,
        default=PAYMENT_CASH,
    )
    status = models.CharField(
        "statut",
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    notes = models.TextField("notes", blank=True)
    created_at = models.DateTimeField("date de commande", auto_now_add=True)
    updated_at = models.DateTimeField("date de mise a jour", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "commande"
        verbose_name_plural = "commandes"

    def __str__(self):
        return f"{self.full_name} - {self.product.name}"


class OrderMessage(models.Model):
    """Internal messages related to an order."""
    SENDER_CLIENT = "client"
    SENDER_SYSTEM = "system"
    SENDER_SUPPORT = "support"
    SENDER_LOGISTICS = "logistics"

    SENDER_CHOICES = [
        (SENDER_CLIENT, "Client"),
        (SENDER_SYSTEM, "Systeme"),
        (SENDER_SUPPORT, "Support"),
        (SENDER_LOGISTICS, "Logistique"),
    ]

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="commande",
    )
    sender = models.CharField("expediteur", max_length=20, choices=SENDER_CHOICES)
    body = models.TextField("message")
    created_at = models.DateTimeField("date d'envoi", auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "message de commande"
        verbose_name_plural = "messages de commande"

    def __str__(self):
        return f"Message for order {self.order.id}"


class Cart(models.Model):
    """Shopping cart for users to collect products before checkout"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "panier"
        verbose_name_plural = "paniers"

    def __str__(self):
        return f"Cart for {self.user.username}"

    def get_total(self):
        """Calculate total price of all items in cart"""
        return sum(item.get_subtotal() for item in self.items.all())

    def get_item_count(self):
        """Get total number of items in cart"""
        return sum(item.quantity for item in self.items.all())


class CartItem(models.Model):
    """Individual item in a shopping cart"""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['cart', 'product']
        verbose_name = "article du panier"
        verbose_name_plural = "articles du panier"

    def __str__(self):
        return f"{self.product.name} in {self.cart.user.username}'s cart"

    def get_subtotal(self):
        """Calculate subtotal for this cart item"""
        return self.product.price * self.quantity
        return f"{self.get_sender_display()} - commande #{self.order_id}"
