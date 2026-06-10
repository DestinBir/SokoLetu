"""
Pricing Service - Manages all pricing calculations

All price calculations MUST go through this service.
This ensures compliance with pricing rules and enables
configuration management from a single source.
"""
from decimal import Decimal
from typing import Dict, Optional


class PricingService:
    """
    Central service for pricing calculations.
    
    Responsibilities:
    - Calculate total order price
    - Apply discounts
    - Calculate platform commission
    - Calculate logistics fees
    - Validate profitability
    - Ensure all pricing logic is centralized
    """

    def __init__(
        self,
        platform_margin_percent: Decimal = Decimal("10"),
        logistics_fee: Decimal | None = None,
        delivery_fee_percent: Decimal = Decimal("10"),
        min_delivery_fee: Decimal = Decimal("1"),
        min_margin_percent: Decimal = Decimal("5"),
    ):
        """
        Initialize pricing engine with configuration.
        
        Args:
            platform_margin_percent: Platform commission percentage (0-100)
            logistics_fee: Optional fixed legacy logistics fee per order
            delivery_fee_percent: Delivery percentage applied to order subtotal
            min_delivery_fee: Minimum delivery fee when the percentage is below it
            min_margin_percent: Minimum acceptable margin percentage
        """
        self.platform_margin_percent = Decimal(str(platform_margin_percent))
        self.logistics_fee = Decimal(str(logistics_fee)) if logistics_fee is not None else None
        self.delivery_fee_percent = Decimal(str(delivery_fee_percent))
        self.min_delivery_fee = Decimal(str(min_delivery_fee))
        self.min_margin_percent = Decimal(str(min_margin_percent))

    def calculate_delivery_fee(self, subtotal: Decimal) -> Decimal:
        """Calculate delivery fee as 10% of subtotal with a minimum of 1."""
        subtotal = Decimal(str(subtotal))
        percentage_fee = subtotal * self.delivery_fee_percent / Decimal("100")
        return max(percentage_fee, self.min_delivery_fee)

    def calculate_product_total(
        self,
        product_price: Decimal,
        quantity: int,
        discount_amount: Optional[Decimal] = None,
    ) -> Dict[str, Decimal]:
        """
        Calculate total for a product order including all fees.
        
        Args:
            product_price: Unit price of product
            quantity: Order quantity
            discount_amount: Optional discount amount
            
        Returns:
            Dict with breakdown:
                - subtotal: product_price * quantity
                - discount: discount amount applied
                - subtotal_after_discount: subtotal - discount
                - logistics_fee: calculated logistics fee
                - platform_commission: calculated platform commission
                - total: final amount customer pays
        """
        product_price = Decimal(str(product_price))
        subtotal = product_price * Decimal(quantity)
        
        discount = discount_amount or Decimal("0")
        discount = Decimal(str(discount))
        
        subtotal_after_discount = subtotal - discount
        
        # Calculate platform commission (on discounted price)
        platform_commission = (
            subtotal_after_discount * self.platform_margin_percent / 100
        )
        
        delivery_fee = self.logistics_fee
        if delivery_fee is None:
            delivery_fee = self.calculate_delivery_fee(subtotal_after_discount)

        # Total customer pays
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
        """
        Calculate what seller receives for an order.
        
        Seller receives: (product_price * quantity) - discount - platform_commission
        
        Args:
            product_price: Unit price of product
            quantity: Order quantity
            discount_amount: Optional discount amount
            
        Returns:
            Dict with breakdown of seller revenue
        """
        product_price = Decimal(str(product_price))
        subtotal = product_price * Decimal(quantity)
        
        discount = discount_amount or Decimal("0")
        discount = Decimal(str(discount))
        
        subtotal_after_discount = subtotal - discount
        
        # Platform takes commission
        platform_commission = (
            subtotal_after_discount * self.platform_margin_percent / 100
        )
        
        seller_revenue = subtotal_after_discount - platform_commission
        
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
        """
        Check if order meets minimum profitability requirements.
        
        Args:
            product_cost: Cost of product to seller
            seller_revenue: Revenue seller receives
            
        Returns:
            True if margin meets minimum requirement
        """
        if product_cost <= 0:
            return True
            
        margin_percent = ((seller_revenue - product_cost) / product_cost) * 100
        return margin_percent >= self.min_margin_percent

    def validate_price_range(
        self,
        base_price: Decimal,
        min_acceptable: Decimal,
        max_acceptable: Decimal,
        quantity: int,
    ) -> tuple[bool, Optional[str]]:
        """
        Validate if negotiated price is acceptable.
        
        Args:
            base_price: Original product price
            min_acceptable: Minimum acceptable price per unit
            max_acceptable: Maximum acceptable price per unit
            quantity: Order quantity
            
        Returns:
            Tuple (is_valid, error_message)
        """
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
