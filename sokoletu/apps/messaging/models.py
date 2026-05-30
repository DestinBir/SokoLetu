from django.db import models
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
