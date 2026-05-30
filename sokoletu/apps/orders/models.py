from django.db import models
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
        return f"{self.get_sender_display()} - commande #{self.order_id}"
