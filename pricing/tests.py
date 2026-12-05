"""
Tests for PricingService
"""
from decimal import Decimal
from django.test import TestCase
from pricing import PricingService
from pricing.models import PlatformSettings


class PricingServiceTestCase(TestCase):
    """Test suite for PricingService"""

    def setUp(self):
        PlatformSettings.objects.create(
            delivery_fee_percent=Decimal("10.00"),
            delivery_fee_threshold=Decimal("20.00"),
            delivery_flat_fee=Decimal("500.00"),
            platform_commission_percent=Decimal("10.00"),
        )
        self.pricing_service = PricingService()

    def test_calculate_product_total_basic(self):
        """Test basic product total calculation"""
        result = self.pricing_service.calculate_product_total(
            product_price=Decimal("1000"),
            quantity=2,
            discount_amount=None,
        )

        self.assertEqual(result["subtotal"], Decimal("2000"))
        self.assertEqual(result["discount"], Decimal("0"))
        self.assertEqual(result["subtotal_after_discount"], Decimal("2000"))
        # Commission: 2000 * 10% = 200
        self.assertEqual(result["platform_commission"], Decimal("200"))
        # Delivery base: 2000 + 200 = 2200, fee: 2200 * 10% = 220
        self.assertEqual(result["delivery_fee"], Decimal("220"))
        # Total: 2000 + 220 + 200 = 2420
        self.assertEqual(result["total"], Decimal("2420"))

    def test_calculate_product_total_with_discount(self):
        """Test product total with discount applied"""
        result = self.pricing_service.calculate_product_total(
            product_price=Decimal("1000"),
            quantity=2,
            discount_amount=Decimal("200"),
        )

        self.assertEqual(result["subtotal"], Decimal("2000"))
        self.assertEqual(result["discount"], Decimal("200"))
        self.assertEqual(result["subtotal_after_discount"], Decimal("1800"))
        # Commission: 1800 * 10% = 180
        self.assertEqual(result["platform_commission"], Decimal("180"))
        # Delivery base: 1800 + 180 = 1980, fee: 1980 * 10% = 198
        self.assertEqual(result["delivery_fee"], Decimal("198"))
        # Total: 1800 + 198 + 180 = 2178
        self.assertEqual(result["total"], Decimal("2178"))

    def test_calculate_product_total_below_threshold(self):
        """Test product total when subtotal + commission is below delivery threshold"""
        result = self.pricing_service.calculate_product_total(
            product_price=Decimal("10"),
            quantity=1,
        )
        self.assertEqual(result["subtotal"], Decimal("10"))
        self.assertEqual(result["subtotal_after_discount"], Decimal("10"))
        # Commission: 10 * 10% = 1
        self.assertEqual(result["platform_commission"], Decimal("1"))
        # Delivery base: 10 + 1 = 11, which is < 20, flat fee 500 applies
        self.assertEqual(result["delivery_fee"], Decimal("500"))
        # Total: 10 + 500 + 1 = 511
        self.assertEqual(result["total"], Decimal("511"))

    def test_calculate_seller_revenue_basic(self):
        """Test seller revenue calculation"""
        result = self.pricing_service.calculate_seller_revenue(
            product_price=Decimal("1000"),
            quantity=2,
            discount_amount=None,
        )

        self.assertEqual(result["subtotal"], Decimal("2000"))
        self.assertEqual(result["discount"], Decimal("0"))
        self.assertEqual(result["subtotal_after_discount"], Decimal("2000"))
        # Commission: 2000 * 10% = 200
        self.assertEqual(result["platform_commission"], Decimal("200"))
        # Commission is paid by the buyer, not deducted from seller revenue.
        self.assertEqual(result["seller_revenue"], Decimal("2000"))

    def test_calculate_seller_revenue_with_discount(self):
        """Test seller revenue calculation with discount"""
        result = self.pricing_service.calculate_seller_revenue(
            product_price=Decimal("1000"),
            quantity=2,
            discount_amount=Decimal("300"),
        )

        self.assertEqual(result["subtotal"], Decimal("2000"))
        self.assertEqual(result["discount"], Decimal("300"))
        self.assertEqual(result["subtotal_after_discount"], Decimal("1700"))
        # Commission: 1700 * 10% = 170
        self.assertEqual(result["platform_commission"], Decimal("170"))
        self.assertEqual(result["seller_revenue"], Decimal("1700"))

    def test_buyer_total_equals_seller_revenue_commission_and_delivery(self):
        buyer = self.pricing_service.calculate_product_total(Decimal("1000"), 2, Decimal("200"))
        seller = self.pricing_service.calculate_seller_revenue(Decimal("1000"), 2, Decimal("200"))
        self.assertEqual(buyer["platform_commission"], seller["platform_commission"])
        self.assertEqual(
            buyer["total"],
            seller["seller_revenue"] + buyer["platform_commission"] + buyer["delivery_fee"],
        )

    def test_negative_discount_is_rejected(self):
        for calculate in (self.pricing_service.calculate_product_total,
                          self.pricing_service.calculate_seller_revenue):
            with self.subTest(method=calculate.__name__):
                with self.assertRaises(ValueError):
                    calculate(Decimal("100"), 1, Decimal("-1"))

    def test_discount_is_capped_at_subtotal(self):
        for calculate in (self.pricing_service.calculate_product_total,
                          self.pricing_service.calculate_seller_revenue):
            for discount in (Decimal("100"), Decimal("150")):
                with self.subTest(method=calculate.__name__, discount=discount):
                    result = calculate(Decimal("100"), 1, discount)
                    self.assertEqual(result["discount"], Decimal("100"))
                    self.assertEqual(result["subtotal_after_discount"], Decimal("0"))
                    self.assertEqual(result["platform_commission"], Decimal("0"))
                    if "seller_revenue" in result:
                        self.assertEqual(result["seller_revenue"], Decimal("0"))
                    else:
                        self.assertEqual(result["total"], result["delivery_fee"])

    def test_money_components_are_rounded_before_total(self):
        buyer = self.pricing_service.calculate_product_total(Decimal("333.33"), 1)
        seller = self.pricing_service.calculate_seller_revenue(Decimal("333.33"), 1)
        self.assertEqual(buyer["platform_commission"], Decimal("33.33"))
        self.assertEqual(buyer["delivery_fee"], Decimal("36.67"))
        self.assertEqual(buyer["total"], Decimal("403.33"))
        self.assertEqual(
            buyer["total"],
            seller["seller_revenue"] + buyer["platform_commission"] + buyer["delivery_fee"],
        )
        for result in (buyer, seller):
            for value in result.values():
                self.assertEqual(value.as_tuple().exponent, -2)

    def test_rounding_uses_half_up(self):
        result = self.pricing_service.calculate_product_total(
            Decimal("10.05"), 1, Decimal("0.005"),
        )
        self.assertEqual(result["discount"], Decimal("0.01"))
        self.assertEqual(result["subtotal_after_discount"], Decimal("10.04"))
        self.assertEqual(self.pricing_service.calculate_delivery_fee(Decimal("20.05")), Decimal("2.01"))

    def test_is_profitable_valid(self):
        """Test profitability check with valid margin"""
        is_profitable = self.pricing_service.is_profitable(
            product_cost=Decimal("1000"),
            seller_revenue=Decimal("1500"),
        )
        # Margin: (1500 - 1000) / 1000 * 100 = 50% >= 5%
        self.assertTrue(is_profitable)

    def test_is_profitable_invalid(self):
        """Test profitability check with insufficient margin"""
        is_profitable = self.pricing_service.is_profitable(
            product_cost=Decimal("1000"),
            seller_revenue=Decimal("1030"),
        )
        # Margin: (1030 - 1000) / 1000 * 100 = 3% < 5%
        self.assertFalse(is_profitable)

    def test_validate_price_range_valid(self):
        """Test price range validation with valid range"""
        is_valid, error = self.pricing_service.validate_price_range(
            base_price=Decimal("1000"),
            min_acceptable=Decimal("800"),
            max_acceptable=Decimal("1200"),
            quantity=1,
        )
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_validate_price_range_negative_min(self):
        """Test price range validation with negative minimum"""
        is_valid, error = self.pricing_service.validate_price_range(
            base_price=Decimal("1000"),
            min_acceptable=Decimal("-100"),
            max_acceptable=Decimal("1200"),
            quantity=1,
        )
        self.assertFalse(is_valid)
        self.assertIn("negative", error.lower())

    def test_validate_price_range_max_less_than_min(self):
        """Test price range validation with max < min"""
        is_valid, error = self.pricing_service.validate_price_range(
            base_price=Decimal("1000"),
            min_acceptable=Decimal("1200"),
            max_acceptable=Decimal("800"),
            quantity=1,
        )
        self.assertFalse(is_valid)
        self.assertIn("must be", error.lower())

    def test_validate_price_range_exceeds_2x_base(self):
        """Test price range validation with max > 2x base price"""
        is_valid, error = self.pricing_service.validate_price_range(
            base_price=Decimal("1000"),
            min_acceptable=Decimal("800"),
            max_acceptable=Decimal("2500"),
            quantity=1,
        )
        self.assertFalse(is_valid)
        self.assertIn("2x", error.lower())
