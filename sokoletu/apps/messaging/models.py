from django.conf import settings
from django.db import models
from django.utils import timezone

from sokoletu.apps.catalog.models import Product


class ProductMessage(models.Model):
    """Messages from clients inquiring about products."""
    SENDER_CLIENT = "client"
    SENDER_SYSTEM = "system"

    SENDER_CHOICES = [
        (SENDER_CLIENT, "Client"),
        (SENDER_SYSTEM, "Systeme"),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="produit",
    )
    sender = models.CharField("expediteur", max_length=20, choices=SENDER_CHOICES)
    body = models.TextField("message")
    created_at = models.DateTimeField("date d'envoi", auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "message produit"
        verbose_name_plural = "messages produits"

    def __str__(self):
        return f"{self.get_sender_display()} - produit #{self.product_id}"


class Notification(models.Model):
    """Internal dashboard notification for staff and shop owners."""

    TYPE_PRODUCT = "product"
    TYPE_ORDER = "order"
    TYPE_MESSAGE = "message"
    TYPE_SYSTEM = "system"
    TYPE_CHOICES = [
        (TYPE_PRODUCT, "Produit"),
        (TYPE_ORDER, "Commande"),
        (TYPE_MESSAGE, "Message"),
        (TYPE_SYSTEM, "Systeme"),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="destinataire",
        null=True,
        blank=True,
        help_text="Vide pour une notification visible par toute l'equipe admin.",
    )
    notification_type = models.CharField(
        "type",
        max_length=20,
        choices=TYPE_CHOICES,
        default=TYPE_SYSTEM,
    )
    title = models.CharField("titre", max_length=160)
    body = models.TextField("message", blank=True)
    action_url = models.CharField("lien d'action", max_length=255, blank=True)
    is_read = models.BooleanField("lue", default=False)
    created_at = models.DateTimeField("date de creation", auto_now_add=True)
    read_at = models.DateTimeField("date de lecture", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "notification"
        verbose_name_plural = "notifications"
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"]),
            models.Index(fields=["is_read", "-created_at"]),
        ]

    def __str__(self):
        return self.title

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=["is_read", "read_at"])
