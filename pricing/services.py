from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional


def get_platform_settings():
    from .models import PlatformSettings
    return PlatformSettings.get_settings()


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _discount(subtotal: Decimal, discount_amount: Optional[Decimal]) -> Decimal:
    discount = Decimal(str(discount_amount)) if discount_amount is not None else Decimal("0")
    if discount < 0:
        raise ValueError("Discount cannot be negative")
    return _money(min(discount, subtotal))


class PricingService:

    def __init__(self):
        settings = get_platform_settings()
        self.settings = settings
        self.platform_margin_percent = settings.platform_commission_percent
        self.delivery_fee_percent = settings.delivery_fee_percent
        self.delivery_fee_threshold = settings.delivery_fee_threshold
        self.delivery_flat_fee = settings.delivery_flat_fee

    def calculate_delivery_fee(self, base_amount: Decimal) -> Decimal:
        base_amount = Decimal(str(base_amount))
        if base_amount < self.delivery_fee_threshold:
            return _money(self.delivery_flat_fee)
        percentage_fee = base_amount * self.delivery_fee_percent / Decimal("100")
        return _money(percentage_fee)

    def calculate_product_total(
        self,
        product_price: Decimal,
        quantity: int,
        discount_amount: Optional[Decimal] = None,
    ) -> Dict[str, Decimal]:
        product_price = Decimal(str(product_price))
        subtotal = _money(product_price * Decimal(quantity))

        discount = _discount(subtotal, discount_amount)

        subtotal_after_discount = subtotal - discount

        platform_commission = _money(
            subtotal_after_discount * self.platform_margin_percent / 100
        )

        delivery_base = subtotal_after_discount + platform_commission
        delivery_fee = self.calculate_delivery_fee(delivery_base)

        total = subtotal_after_discount + delivery_fee + platform_commission

        return {
            "subtotal": subtotal,
            "discount": discount,
            "subtotal_after_discount": subtotal_after_discount,
            "logistics_fee": delivery_fee,
            "delivery_fee": delivery_fee,
            "platform_commission": platform_commission,
            "total": total,
        }

    def calculate_seller_revenue(
        self,
        product_price: Decimal,
        quantity: int,
        discount_amount: Optional[Decimal] = None,
    ) -> Dict[str, Decimal]:
        product_price = Decimal(str(product_price))
        subtotal = _money(product_price * Decimal(quantity))

        discount = _discount(subtotal, discount_amount)

        subtotal_after_discount = subtotal - discount

        platform_commission = _money(
            subtotal_after_discount * self.platform_margin_percent / 100
        )

        seller_revenue = subtotal_after_discount

        return {
            "subtotal": subtotal,
            "discount": discount,
            "subtotal_after_discount": subtotal_after_discount,
            "platform_commission": platform_commission,
            "seller_revenue": seller_revenue,
        }

    def is_profitable(
        self,
        product_cost: Decimal,
        seller_revenue: Decimal,
    ) -> bool:
        if product_cost <= 0:
            return True
        margin_percent = ((seller_revenue - product_cost) / product_cost) * 100
        return margin_percent >= Decimal("5")

    def validate_price_range(
        self,
        base_price: Decimal,
        min_acceptable: Decimal,
        max_acceptable: Decimal,
        quantity: int,
    ) -> tuple[bool, Optional[str]]:
        base_price = Decimal(str(base_price))
        min_acceptable = Decimal(str(min_acceptable))
        max_acceptable = Decimal(str(max_acceptable))

        if min_acceptable < 0:
            return False, "Minimum price cannot be negative"
        if max_acceptable < min_acceptable:
            return False, "Maximum price must be >= minimum price"
        if max_acceptable > base_price * Decimal("2"):
            return False, "Maximum price cannot exceed 2x base price"
        return True, None
