"""
Order Policies - Authorization and business rules for orders

Follows the Policies pattern: checks if an action is allowed.
"""
from .models import Order


class OrderPolicy:
    """Policy class for order operations authorization"""

    @staticmethod
    def can_cancel_order(order: Order, user) -> tuple[bool, str]:
        """
        Check if an order can be cancelled.
        
        Args:
            order: Order instance
            user: User attempting the action
            
        Returns:
            Tuple (is_allowed, reason)
        """
        # Cannot cancel if already delivered/completed/refunded
        if order.status in [
            Order.STATUS_DELIVERED,
            Order.STATUS_COMPLETED,
            Order.STATUS_REFUNDED,
        ]:
            return False, f"Cannot cancel order in {order.get_status_display()} status"
        
        return True, ""

    @staticmethod
    def can_confirm_delivery(order: Order, user) -> tuple[bool, str]:
        """
        Check if order delivery can be confirmed.
        
        Args:
            order: Order instance
            user: User attempting the action
            
        Returns:
            Tuple (is_allowed, reason)
        """
        if order.status != Order.STATUS_SHIPPING:
            return False, f"Order must be in shipping status (current: {order.get_status_display()})"
        
        return True, ""

    @staticmethod
    def can_proceed_to_shipping(order: Order) -> tuple[bool, str]:
        """
        Check if order can proceed to shipping.
        
        Args:
            order: Order instance
            
        Returns:
            Tuple (is_allowed, reason)
        """
        if order.status != Order.STATUS_SELLER_CONFIRMED:
            return False, f"Order must be seller confirmed (current: {order.get_status_display()})"
        
        return True, ""

    @staticmethod
    def can_mark_as_ready(order: Order) -> tuple[bool, str]:
        """
        Check if order can be marked as ready for pickup/shipping.
        
        Args:
            order: Order instance
            
        Returns:
            Tuple (is_allowed, reason)
        """
        if order.status != Order.STATUS_PREPARING:
            return False, f"Order must be in preparation (current: {order.get_status_display()})"
        
        return True, ""
