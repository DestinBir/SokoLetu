"""
Order Selector - Efficient order queries
"""
from django.db.models import Prefetch, Q
from .models import Order, OrderMessage


class OrderSelector:
    """Selector for order queries"""

    @staticmethod
    def get_order_with_messages(order_id: int):
        """
        Get order with all related messages.
        
        Args:
            order_id: Order ID
            
        Returns:
            Order instance with prefetched messages
        """
        return (
            Order.objects.filter(id=order_id)
            .select_related("product", "product__shop", "product__category", "delivery")
            .prefetch_related("messages")
            .first()
        )

    @staticmethod
    def get_pending_orders():
        """
        Get all pending orders (awaiting seller confirmation).
        
        Returns:
            QuerySet of pending orders
        """
        return (
            Order.objects.filter(status=Order.STATUS_PENDING)
            .select_related("product", "product__shop", "delivery")
            .order_by("-created_at")
        )

    @staticmethod
    def get_seller_orders(shop):
        """
        Get all orders for a specific shop/seller.
        
        Args:
            shop: Shop instance
            
        Returns:
            QuerySet of seller's orders
        """
        return (
            Order.objects.filter(product__shop=shop)
            .select_related("product", "product__category", "delivery")
            .prefetch_related("messages")
            .order_by("-created_at")
        )

    @staticmethod
    def get_orders_by_status(status: str):
        """
        Get all orders with specific status.
        
        Args:
            status: Status value
            
        Returns:
            QuerySet of orders with given status
        """
        return (
            Order.objects.filter(status=status)
            .select_related("product", "product__shop", "delivery")
            .order_by("-created_at")
        )

    @staticmethod
    def get_shipping_orders():
        """
        Get all orders currently in shipping.
        
        Returns:
            QuerySet of shipping orders
        """
        return OrderSelector.get_orders_by_status(Order.STATUS_SHIPPING)

    @staticmethod
    def get_completed_orders():
        """
        Get all completed orders.
        
        Returns:
            QuerySet of completed orders
        """
        return OrderSelector.get_orders_by_status(Order.STATUS_COMPLETED)
