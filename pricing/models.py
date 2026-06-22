from django.db import models
from decimal import Decimal


class PlatformSettings(models.Model):
    delivery_fee_percent = models.DecimalField(
        "% frais de livraison",
        max_digits=5, decimal_places=2,
        default=Decimal("10.00"),
        help_text="Pourcentage du total (sous-total + commission) applique comme frais de livraison",
    )
    delivery_fee_threshold = models.DecimalField(
        "Seuil livraison ($)",
        max_digits=12, decimal_places=2,
        default=Decimal("20.00"),
        help_text="Au-dessus de ce montant (sous-total + commission), les frais de livraison sont calcules en pourcentage",
    )
    delivery_flat_fee = models.DecimalField(
        "Frais fixes livraison ($)",
        max_digits=12, decimal_places=2,
        default=Decimal("5.00"),
        help_text="Frais de livraison fixes applicables en dessous du seuil",
    )
    platform_commission_percent = models.DecimalField(
        "% commission plateforme",
        max_digits=5, decimal_places=2,
        default=Decimal("4.00"),
        help_text="Pourcentage preleve par SokoLetu sur chaque vente",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Parametres de la plateforme"
        verbose_name_plural = "Parametres de la plateforme"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Parametres plateforme"

    def calculate_delivery_fee(self, base_amount):
        base_amount = Decimal(str(base_amount))
        if base_amount < self.delivery_fee_threshold:
            return self.delivery_flat_fee
        return base_amount * self.delivery_fee_percent / Decimal("100")
