from django.db import models
from decimal import Decimal


class PlatformSettings(models.Model):
    usd_to_cdf_rate = models.DecimalField(
        "Taux USD → CDF",
        max_digits=12, decimal_places=2,
        default=2900.00,
        help_text="Taux de conversion du dollar americain en franc congolais",
    )
    delivery_fee_percent = models.DecimalField(
        "% frais de livraison",
        max_digits=5, decimal_places=2,
        default=Decimal("10.00"),
        help_text="Pourcentage du sous-total applique comme frais de livraison",
    )
    delivery_fee_threshold = models.DecimalField(
        "Seuil livraison",
        max_digits=12, decimal_places=2,
        default=Decimal("2000.00"),
        help_text="Au-dessus de ce montant, les frais de livraison sont calcules en pourcentage",
    )
    delivery_flat_fee = models.DecimalField(
        "Frais fixes livraison",
        max_digits=12, decimal_places=2,
        default=Decimal("500.00"),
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

    def convert_to_cdf(self, amount, currency):
        amount = Decimal(str(amount))
        if currency == "USD":
            return amount * self.usd_to_cdf_rate
        return amount

    def calculate_delivery_fee(self, subtotal_cdf):
        subtotal_cdf = Decimal(str(subtotal_cdf))
        if subtotal_cdf < self.delivery_fee_threshold:
            return self.delivery_flat_fee
        return subtotal_cdf * self.delivery_fee_percent / Decimal("100")
