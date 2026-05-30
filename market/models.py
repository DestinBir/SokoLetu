# Re-export models from new domain apps for backwards compatibility
from sokoletu.apps.catalog.models import Category, Shop, Product
from sokoletu.apps.orders.models import Order, OrderMessage
from sokoletu.apps.messaging.models import ProductMessage

__all__ = [
    "Category",
    "Shop",
    "Product",
    "Order",
    "OrderMessage",
    "ProductMessage",
]
