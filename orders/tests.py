from decimal import Decimal

from django.test import TestCase

from catalog.models import Product
from orders.models import Order
from orders.services import InvalidOrderStatusError, OrderService


class OrderStatusTestCase(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Product", description="Test product", price=Decimal("10.00"),
            stock_quantity=3,
        )

    def create_order(self, quantity=1):
        return OrderService.create_order(
            self.product, "Customer", "123", "Address", quantity, Order.PAYMENT_CASH,
        )

    def test_cancel_restores_stock_only_once_even_with_stale_order(self):
        order = self.create_order(quantity=2)
        stale_order = Order.objects.get(pk=order.pk)
        OrderService.update_order_status(order, Order.STATUS_CANCELLED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        with self.assertRaises(InvalidOrderStatusError):
            OrderService.update_order_status(stale_order, Order.STATUS_CANCELLED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)

    def test_cancelling_last_unit_makes_product_available(self):
        order = self.create_order(quantity=3)
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_available)
        OrderService.update_order_status(order, Order.STATUS_CANCELLED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertTrue(self.product.is_available)

    def test_invalid_transition_does_not_change_stock(self):
        order = self.create_order()
        with self.assertRaises(InvalidOrderStatusError):
            OrderService.update_order_status(order, Order.STATUS_COMPLETED)
        self.product.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 2)
        self.assertEqual(order.status, Order.STATUS_PENDING)
