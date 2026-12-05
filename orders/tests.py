from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from catalog.models import Product
from orders.models import Delivery, Order
from orders.services import InvalidOrderStatusError, OrderService
from pricing.models import PlatformSettings


@override_settings(SECURE_SSL_REDIRECT=False)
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

    def test_order_progresses_to_completed(self):
        order = self.create_order()
        for status, delivery_status in (
            (Order.STATUS_VALIDATED, Delivery.STATUS_NOT_STARTED),
            (Order.STATUS_PREPARING, Delivery.STATUS_SCHEDULED),
            (Order.STATUS_SHIPPING, Delivery.STATUS_IN_PROGRESS),
            (Order.STATUS_DELIVERED, Delivery.STATUS_DELIVERED),
            (Order.STATUS_COMPLETED, Delivery.STATUS_DELIVERED),
        ):
            with self.subTest(status=status):
                OrderService.update_order_status(order, status)
                order.refresh_from_db()
                self.assertEqual(order.status, status)
                self.assertEqual(order.delivery.status, delivery_status)

    def test_final_states_reject_every_transition(self):
        order = self.create_order()
        for final_status in (Order.STATUS_COMPLETED, Order.STATUS_CANCELLED, Order.STATUS_REFUNDED):
            Order.objects.filter(pk=order.pk).update(status=final_status)
            for status, _ in Order.STATUS_CHOICES:
                with self.subTest(final_status=final_status, status=status):
                    with self.assertRaises(InvalidOrderStatusError):
                        OrderService.update_order_status(order, status)
            order.refresh_from_db()
            self.assertEqual(order.status, final_status)

    @override_settings(STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    })
    def test_checkout_and_confirmation_show_buyer_commission(self):
        PlatformSettings.objects.create(platform_commission_percent=Decimal("10.00"))
        self.product.status = Product.STATUS_APPROVED
        self.product.save(update_fields=["status"])
        self.client.force_login(User.objects.create_user(username="customer"))
        response = self.client.get(reverse("create_order", args=[self.product.pk]))
        self.assertContains(response, 'id="pricing-commission"')
        preview = self.client.get(reverse("pricing_preview_json", args=[self.product.pk]))
        self.assertEqual(preview.json()["platform_commission"], "1.00")

        order = self.create_order()
        response = self.client.get(reverse("order_success", args=[order.pk]))
        self.assertContains(response, "Commission plateforme")
        self.assertEqual(order.platform_commission, Decimal("1.00"))
