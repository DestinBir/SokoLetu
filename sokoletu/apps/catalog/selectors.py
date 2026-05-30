"""
Product Selector - Efficient product queries

Follows the Selector pattern: encapsulates complex queries
and returns optimized querysets.
"""
from django.db.models import Q, Prefetch
from decimal import Decimal
from .models import Product, Category


class ProductSelector:
    """Selector for product queries"""

    @staticmethod
    def public_products():
        """
        Get public products (approved and available).
        
        Returns:
            QuerySet of public products with related data optimized
        """
        return (
            Product.objects.filter(
                status=Product.STATUS_APPROVED,
                is_available=True,
                stock_quantity__gt=0,
            )
            .select_related("category", "shop")
            .prefetch_related("messages")
        )

    @staticmethod
    def products_by_category(category_slug: str):
        """
        Get public products in a specific category.
        
        Args:
            category_slug: Category slug
            
        Returns:
            Filtered QuerySet
        """
        return ProductSelector.public_products().filter(
            category__slug=category_slug
        )

    @staticmethod
    def products_by_shop(shop_slug: str):
        """
        Get public products from a specific shop.
        
        Args:
            shop_slug: Shop slug
            
        Returns:
            Filtered QuerySet
        """
        return ProductSelector.public_products().filter(
            shop__slug=shop_slug,
            shop__is_active=True,
        )

    @staticmethod
    def search_products(query: str):
        """
        Search products by name, description, or model.
        
        Args:
            query: Search query string
            
        Returns:
            Filtered QuerySet
        """
        return ProductSelector.public_products().filter(
            Q(name__icontains=query)
            | Q(model__icontains=query)
            | Q(description__icontains=query)
            | Q(shop__name__icontains=query)
        )

    @staticmethod
    def filter_by_price_range(
        queryset,
        min_price: Decimal = None,
        max_price: Decimal = None,
    ):
        """
        Filter products by price range.
        
        Args:
            queryset: Input QuerySet
            min_price: Minimum price (inclusive)
            max_price: Maximum price (inclusive)
            
        Returns:
            Filtered QuerySet
        """
        if min_price is not None:
            queryset = queryset.filter(price__gte=Decimal(str(min_price)))
        
        if max_price is not None:
            queryset = queryset.filter(price__lte=Decimal(str(max_price)))
        
        return queryset

    @staticmethod
    def get_categories():
        """
        Get all categories.
        
        Returns:
            QuerySet of categories ordered by name
        """
        return Category.objects.all().order_by("name")

    @staticmethod
    def get_featured_products(limit: int = 10):
        """
        Get featured/popular products.
        
        Args:
            limit: Number of products to return
            
        Returns:
            Limited QuerySet
        """
        return ProductSelector.public_products()[:limit]

    @staticmethod
    def get_products_in_stock():
        """
        Get only products with stock available.
        
        Returns:
            QuerySet of in-stock products
        """
        return ProductSelector.public_products().filter(stock_quantity__gt=0)
