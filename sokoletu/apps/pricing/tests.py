"""
Tests for PricingService
"""
from decimal import Decimal
from django.test import TestCase
from sokoletu.apps.pricing import PricingService


class PricingServiceTestCase(TestCase):
    """Test suite for PricingService"""

    def setUp(self):
        """Initialize pricing service with standard configuration"""
        self.pricing_service = PricingService(
            platform_margin_percent=Decimal("10"),
            logistics_fee=Decimal("500"),
            min_margin_percent=Decimal("5"),
        )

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
        # Total: 2000 + 500 + 200 = 2700
        self.assertEqual(result["total"], Decimal("2700"))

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
        # Total: 1800 + 500 + 180 = 2480
        self.assertEqual(result["total"], Decimal("2480"))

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
        # Seller revenue: 2000 - 200 = 1800
        self.assertEqual(result["seller_revenue"], Decimal("1800"))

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
        # Seller revenue: 1700 - 170 = 1530
        self.assertEqual(result["seller_revenue"], Decimal("1530"))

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
