from django.contrib import admin

from .models import Category, Order, OrderMessage, Product, ProductMessage, Shop


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "shop",
        "category",
        "model",
        "status",
        "price",
        "currency",
        "stock_quantity",
        "is_available",
    )
    list_filter = ("shop", "category", "currency", "status", "is_available")
    search_fields = ("name", "model", "description", "shop__name", "submitted_by_name", "submitted_phone")


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "phone", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "owner__username", "phone", "address")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "product",
        "quantity",
        "phone",
        "payment_method",
        "status",
        "created_at",
    )
    list_filter = ("status", "payment_method", "product__shop", "created_at")
    search_fields = ("full_name", "phone", "address", "product__name", "product__shop__name")


@admin.register(OrderMessage)
class OrderMessageAdmin(admin.ModelAdmin):
    list_display = ("order", "sender", "created_at")
    list_filter = ("sender", "created_at")
    search_fields = ("body", "order__full_name", "order__product__name")


@admin.register(ProductMessage)
class ProductMessageAdmin(admin.ModelAdmin):
    list_display = ("product", "sender", "created_at")
    list_filter = ("sender", "created_at")
    search_fields = ("body", "product__name", "product__shop__name")
