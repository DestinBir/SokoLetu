"""
Order Service - Manages order operations

Responsibilities:
- Create orders with atomic stock management
- Update order status with state machine validation
- Apply business logic per spec
"""
import logging
from datetime import datetime
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Order, OrderMessage

logger = logging.getLogger(__name__)


class InvalidOrderStatusError(Exception):
    """Raised when invalid status transition is attempted"""
    pass


class OrderService:
    """Service for managing orders"""
    
    # ✅ Define valid status transitions (state machine)
    # This ensures orders follow the correct lifecycle
    VALID_TRANSITIONS = {
        Order.STATUS_PENDING: [Order.STATUS_VALIDATED, Order.STATUS_CANCELLED],
        Order.STATUS_VALIDATED: [Order.STATUS_SELLER_CONFIRMED, Order.STATUS_CANCELLED],
        Order.STATUS_SELLER_CONFIRMED: [Order.STATUS_PREPARING, Order.STATUS_CANCELLED],
        Order.STATUS_PREPARING: [Order.STATUS_SHIPPING, Order.STATUS_CANCELLED],
        Order.STATUS_SHIPPING: [Order.STATUS_DELIVERED],
        Order.STATUS_DELIVERED: [Order.STATUS_COMPLETED, Order.STATUS_REFUNDED],
        Order.STATUS_COMPLETED: [],  # Final state
        Order.STATUS_CANCELLED: [],  # Final state
        Order.STATUS_REFUNDED: [],  # Final state
    }

    @staticmethod
    @transaction.atomic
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
        Create a new order with atomic stock management.
        
        This method:
        1. Validates all input data
        2. Locks product row for update (prevents race conditions)
        3. Verifies stock availability
        4. Creates order AND decrements stock atomically
        
        Args:
            product: Product instance
            full_name: Customer full name (required)
            phone: Customer phone (required, validated)
            address: Delivery address (required)
            quantity: Quantity ordered (required, > 0)
            payment_method: Payment method (required)
            notes: Optional notes
            
        Returns:
            Created Order instance
            
        Raises:
            ValueError: If validation fails (quantity, stock, input data)
            ValidationError: If data validation fails (phone, address, etc)
        """
        # ✅ CRITICAL FIX: Use select_for_update to prevent race conditions
        from sokoletu.apps.catalog.models import Product
        product = Product.objects.select_for_update().get(pk=product.pk)
        
        # Validate quantity
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Quantity must be a positive integer")
        
        # Validate stock BEFORE creating order
        if quantity > product.stock_quantity:
            raise ValueError(
                f"Insufficient stock. Available: {product.stock_quantity}, "
                f"Requested: {quantity}"
            )
        
        # Validate required fields
        if not full_name or not full_name.strip():
            raise ValueError("Full name is required")
        if not phone or not phone.strip():
            raise ValueError("Phone number is required")
        if not address or not address.strip():
            raise ValueError("Address is required")
        if not payment_method:
            raise ValueError("Payment method is required")
        
        # Create order and decrement stock ATOMICALLY (all or nothing)
        order = Order.objects.create(
            product=product,
            full_name=full_name.strip(),
            phone=phone.strip(),
            address=address.strip(),
            quantity=quantity,
            payment_method=payment_method,
            notes=notes.strip() if notes else "",
            status=Order.STATUS_PENDING,
        )
        
        # Decrement stock immediately after order creation
        product.stock_quantity -= quantity
        if product.stock_quantity == 0:
            product.is_available = False
        product.save(update_fields=["stock_quantity", "is_available"])
        
        logger.info(
            f"Order #{order.id} created: Product {product.id} "
            f"by {full_name} (qty: {quantity}, stock remaining: {product.stock_quantity})"
        )
        
        return order

    @staticmethod
    def update_order_status(
        order: Order,
        new_status: str,
        message: str = "",
    ) -> Order:
        """
        Update order status with state machine validation.
        
        This method:
        1. Validates the status transition is allowed
        2. Updates order status
        3. Optionally adds a message to discussion thread
        
        Args:
            order: Order instance
            new_status: New status (must be valid transition from current)
            message: Optional message to add to order discussion
            
        Returns:
            Updated Order instance
            
        Raises:
            InvalidOrderStatusError: If transition is not allowed
            ValueError: If new_status is not recognized
        """
        # Validate new_status is recognized
        valid_statuses = dict(Order.STATUS_CHOICES)
        if new_status not in valid_statuses:
            raise ValueError(f"Invalid status: {new_status}")
        
        # ✅ CRITICAL FIX: Validate state transition
        allowed_transitions = OrderService.VALID_TRANSITIONS.get(order.status, [])
        if new_status not in allowed_transitions:
            raise InvalidOrderStatusError(
                f"Cannot transition from {order.status} to {new_status}. "
                f"Allowed transitions: {allowed_transitions}"
            )
        
        old_status = order.status
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])
        
        # Log status change
        logger.info(
            f"Order #{order.id} status changed: {old_status} → {new_status}"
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
