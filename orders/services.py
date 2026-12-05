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
from django.urls import reverse
from messaging.models import Notification
from .models import Delivery, Order, OrderMessage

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
        Order.STATUS_VALIDATED: [Order.STATUS_PREPARING, Order.STATUS_CANCELLED],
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
        from catalog.models import Product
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

        from pricing import PricingService

        pricing = PricingService().calculate_product_total(product.price, quantity)
        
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
            subtotal_amount=pricing["subtotal"],
            delivery_fee=pricing["delivery_fee"],
            platform_commission=pricing["platform_commission"],
            total_amount=pricing["total"],
        )

        Delivery.objects.create(
            order=order,
            pickup_address=product.shop.address if product.shop else "",
            delivery_address=address.strip(),
            description=notes.strip() if notes else "",
        )
        
        # Decrement stock immediately after order creation
        product.stock_quantity -= quantity
        if product.stock_quantity == 0:
            product.is_available = False
            if product.shop and product.shop.owner:
                Notification.objects.create(
                    recipient=product.shop.owner,
                    title=f"Stock epuise : {product.name}",
                    body=f"Le produit « {product.name} » est en rupture de stock dans la boutique « {product.shop.name} ». Pensez a le reapprovisionner.",
                    notification_type=Notification.TYPE_SYSTEM,
                    action_url=reverse("shop_dashboard", kwargs={"slug": product.shop.slug}),
                )
        product.save(update_fields=["stock_quantity", "is_available"])
        
        logger.info(
            f"Order #{order.id} created: Product {product.id} "
            f"by {full_name} (qty: {quantity}, stock remaining: {product.stock_quantity})"
        )
        
        return order

    @staticmethod
    @transaction.atomic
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
        
        locked_order = Order.objects.select_for_update().get(pk=order.pk)
        allowed_transitions = OrderService.VALID_TRANSITIONS.get(locked_order.status, [])
        if new_status not in allowed_transitions:
            raise InvalidOrderStatusError(
                f"Cannot transition from {locked_order.status} to {new_status}. "
                f"Allowed transitions: {allowed_transitions}"
            )

        old_status = locked_order.status
        if new_status == Order.STATUS_CANCELLED:
            from catalog.models import Product
            product = Product.objects.select_for_update().get(pk=locked_order.product_id)
            if product.stock_quantity == 0:
                product.is_available = True
            product.stock_quantity += locked_order.quantity
            product.save(update_fields=["stock_quantity", "is_available"])

        order.status = new_status
        order.save(update_fields=["status", "updated_at"])

        if hasattr(order, "delivery"):
            delivery_status = None
            if new_status == Order.STATUS_PREPARING:
                delivery_status = Delivery.STATUS_SCHEDULED
            elif new_status == Order.STATUS_SHIPPING:
                delivery_status = Delivery.STATUS_IN_PROGRESS
            elif new_status in [Order.STATUS_DELIVERED, Order.STATUS_COMPLETED]:
                delivery_status = Delivery.STATUS_DELIVERED
            elif new_status == Order.STATUS_CANCELLED:
                delivery_status = Delivery.STATUS_FAILED

            if delivery_status:
                order.delivery.status = delivery_status
                order.delivery.save(update_fields=["status", "updated_at"])
        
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
        from pricing import PricingService
        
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


class CartService:
    """Service for managing user shopping carts"""

    @staticmethod
    def get_or_create_cart(user):
        """Get or create a cart for the given user"""
        from .models import Cart
        cart, created = Cart.objects.get_or_create(user=user)
        return cart

    @staticmethod
    @transaction.atomic
    def add_to_cart(user, product, quantity: int = 1):
        """Add a product to user's cart"""
        from .models import CartItem
        
        if quantity < 1:
            raise ValueError("Quantity must be at least 1")

        if not product.is_available or product.stock_quantity < quantity:
            raise ValueError(f"Product not available in requested quantity")

        cart = CartService.get_or_create_cart(user)

        # Update existing cart item or create new one
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={"quantity": quantity}
        )

        if not created:
            # Update quantity if item already exists
            cart_item.quantity += quantity
            if cart_item.quantity > product.stock_quantity:
                cart_item.quantity = product.stock_quantity
            cart_item.save()

        return cart_item

    @staticmethod
    @transaction.atomic
    def update_cart_item_quantity(user, product_id: int, quantity: int):
        """Update quantity of a product in cart"""
        from .models import CartItem
        
        if quantity < 0:
            raise ValueError("Quantity cannot be negative")

        cart = CartService.get_or_create_cart(user)
        cart_item = CartItem.objects.get(cart=cart, product_id=product_id)

        if quantity == 0:
            cart_item.delete()
            return None

        product = cart_item.product
        if quantity > product.stock_quantity:
            quantity = product.stock_quantity

        cart_item.quantity = quantity
        cart_item.save()

        return cart_item

    @staticmethod
    @transaction.atomic
    def remove_from_cart(user, product_id: int) -> bool:
        """Remove a product from user's cart"""
        from .models import CartItem
        
        cart = CartService.get_or_create_cart(user)
        cart_item = CartItem.objects.get(cart=cart, product_id=product_id)
        cart_item.delete()
        return True

    @staticmethod
    @transaction.atomic
    def clear_cart(user) -> int:
        """Clear all items from user's cart"""
        cart = CartService.get_or_create_cart(user)
        count = cart.items.count()
        cart.items.all().delete()
        return count

    @staticmethod
    def get_cart_summary(user) -> dict:
        """Get cart summary with totals"""
        from .models import Cart
        
        try:
            cart = Cart.objects.prefetch_related('items__product').get(user=user)
        except Cart.DoesNotExist:
            return {
                'items': [],
                'item_count': 0,
                'total': 0,
                'empty': True
            }

        items = [
            {
                'id': item.id,
                'product': item.product,
                'quantity': item.quantity,
                'subtotal': item.get_subtotal(),
            }
            for item in cart.items.all()
        ]

        return {
            'items': items,
            'item_count': cart.get_item_count(),
            'total': cart.get_total(),
            'empty': len(items) == 0
        }
