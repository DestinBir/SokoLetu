"""
Order Service - Manages order operations

Responsibilities:
- Create orders
- Update order status
- Apply business logic per spec
"""
import logging
from datetime import datetime
from django.db import transaction
from .models import Order, OrderMessage

logger = logging.getLogger(__name__)


class OrderService:
    """Service for managing orders"""

    @staticmethod
    def create_order(
        product,
        full_name: str,
        phone: str,
        address: str,
        quantity: int,
        payment_method: str,
        notes: str = "",
    ) -> Order:
        """
        Create a new order.
        
        Args:
            product: Product instance
            full_name: Customer full name
            phone: Customer phone
            address: Delivery address
            quantity: Quantity ordered
            payment_method: Payment method
            notes: Optional notes
            
        Returns:
            Created Order instance
            
        Raises:
            ValueError: If validation fails
        """
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        
        if quantity > product.stock_quantity:
            raise ValueError("Insufficient stock")
        
        order = Order.objects.create(
            product=product,
            full_name=full_name,
            phone=phone,
            address=address,
            quantity=quantity,
            payment_method=payment_method,
            notes=notes,
            status=Order.STATUS_PENDING,
        )
        
        logger.info(
            f"Order created: {order.id} for product {product.id} "
            f"by {full_name} (qty: {quantity})"
        )
        
        return order

    @staticmethod
    def update_order_status(
        order: Order,
        new_status: str,
        message: str = "",
    ) -> Order:
        """
        Update order status with validation.
        
        Args:
            order: Order instance
            new_status: New status value
            message: Optional system message to add
            
        Returns:
            Updated Order instance
            
        Raises:
            ValueError: If status transition is invalid
        """
        valid_statuses = dict(Order.STATUS_CHOICES)
        if new_status not in valid_statuses:
            raise ValueError(f"Invalid status: {new_status}")
        
        old_status = order.status
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])
        
        # Log status change
        logger.info(
            f"Order {order.id} status changed: {old_status} -> {new_status}"
        )
        
        # Add system message if provided
        if message:
            OrderMessage.objects.create(
                order=order,
                sender=OrderMessage.SENDER_SYSTEM,
                body=message,
            )
        
        return order

    @staticmethod
    def add_message(
        order: Order,
        sender: str,
        body: str,
    ) -> OrderMessage:
        """
        Add a message to an order.
        
        Args:
            order: Order instance
            sender: Sender type (must be valid choice)
            body: Message body
            
        Returns:
            Created OrderMessage instance
            
        Raises:
            ValueError: If sender is invalid
        """
        valid_senders = dict(OrderMessage.SENDER_CHOICES)
        if sender not in valid_senders:
            raise ValueError(f"Invalid sender: {sender}")
        
        message = OrderMessage.objects.create(
            order=order,
            sender=sender,
            body=body,
        )
        
        logger.info(
            f"Message added to order {order.id} from {sender}: {body[:50]}"
        )
        
        return message

    @staticmethod
    def get_order_summary(order: Order) -> dict:
        """
        Get complete order summary with all details.
        
        Args:
            order: Order instance
            
        Returns:
            Dictionary with complete order information
        """
        from sokoletu.apps.pricing import PricingService
        
        pricing = PricingService()
        pricing_breakdown = pricing.calculate_product_total(
            order.product.price,
            order.quantity,
        )
        
        return {
            "id": order.id,
            "customer": {
                "name": order.full_name,
                "phone": order.phone,
                "address": order.address,
            },
            "product": {
                "id": order.product.id,
                "name": order.product.name,
                "price": str(order.product.price),
                "currency": order.product.currency,
            },
            "quantity": order.quantity,
            "payment_method": order.get_payment_method_display(),
            "status": order.get_status_display(),
            "pricing": {
                "subtotal": str(pricing_breakdown["subtotal"]),
                "logistics_fee": str(pricing_breakdown["logistics_fee"]),
                "platform_commission": str(pricing_breakdown["platform_commission"]),
                "total": str(pricing_breakdown["total"]),
            },
            "created_at": order.created_at.isoformat(),
            "updated_at": order.updated_at.isoformat(),
            "notes": order.notes,
        }
