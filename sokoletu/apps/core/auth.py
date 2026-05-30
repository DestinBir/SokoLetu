"""
Core user roles and permissions

Per SokoLetu specification, the system has these roles:
- Super Admin: Global control
- Central Operator: Operational management
- Seller: Shop/vendor management
- Delivery Agent: Delivery/logistics management
- Customer: Purchase and order tracking
"""
from django.contrib.auth.models import User


class UserRoles:
    """User role constants and utilities"""
    
    SUPER_ADMIN = "super_admin"
    CENTRAL_OPERATOR = "central_operator"
    SELLER = "seller"
    DELIVERY_AGENT = "delivery_agent"
    CUSTOMER = "customer"
    
    ROLE_CHOICES = [
        (SUPER_ADMIN, "Super Admin"),
        (CENTRAL_OPERATOR, "Central Operator"),
        (SELLER, "Seller"),
        (DELIVERY_AGENT, "Delivery Agent"),
        (CUSTOMER, "Customer"),
    ]
    
    @staticmethod
    def get_user_role(user: User) -> str:
        """
        Determine user role based on permissions.
        
        Args:
            user: User instance
            
        Returns:
            User role constant
        """
        if not user.is_active:
            return None
        
        if user.is_superuser:
            return UserRoles.SUPER_ADMIN
        
        if user.is_staff:
            return UserRoles.CENTRAL_OPERATOR
        
        # Check if seller (has shop)
        if hasattr(user, 'shops') and user.shops.exists():
            return UserRoles.SELLER
        
        # Default to customer
        return UserRoles.CUSTOMER


class PermissionChecks:
    """Permission validation utilities"""
    
    @staticmethod
    def is_super_admin(user: User) -> bool:
        """Check if user is super admin"""
        return user.is_superuser
    
    @staticmethod
    def is_operator(user: User) -> bool:
        """Check if user is central operator"""
        return user.is_staff and not user.is_superuser
    
    @staticmethod
    def is_seller(user: User) -> bool:
        """Check if user is a seller"""
        return hasattr(user, 'shops') and user.shops.exists()
    
    @staticmethod
    def can_manage_order(user: User, order) -> bool:
        """
        Check if user can manage an order.
        
        Only super admin, operators, or the seller can manage orders.
        """
        if PermissionChecks.is_super_admin(user) or PermissionChecks.is_operator(user):
            return True
        
        if PermissionChecks.is_seller(user):
            return order.product.shop in user.shops.all()
        
        return False
