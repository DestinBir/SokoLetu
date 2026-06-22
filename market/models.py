# Re-export models from new domain apps for backwards compatibility
from catalog.models import Category, Review, Shop, Product
from orders.models import Delivery, Order, OrderMessage
from messaging.models import ProductMessage

__all__ = [
    "Category",
    "Shop",
    "Product",
    "Order",
    "OrderMessage",
    "Delivery",
    "ProductMessage",
]
