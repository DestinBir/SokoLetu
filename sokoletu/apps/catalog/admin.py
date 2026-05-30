from django.contrib import admin
from .models import Category, Shop, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ["name"]


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "is_active", "created_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "owner__username"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "shop", "category", "price", "status", "stock_quantity", "created_at"]
    list_filter = ["status", "currency", "category", "is_available", "created_at"]
    search_fields = ["name", "description", "shop__name"]
    fieldsets = (
        ("Information Produit", {
            "fields": ("name", "model", "description", "category", "shop")
        }),
        ("Prix et Stock", {
            "fields": ("price", "currency", "stock_quantity", "is_available")
        }),
        ("Images", {
            "fields": ("image", "image_2", "image_3", "image_4", "image_5", "image_6")
        }),
        ("Soumission Client", {
            "fields": ("submitted_by_name", "submitted_phone", "submitted_message", "submitted_at"),
            "classes": ("collapse",)
        }),
        ("Statut", {
            "fields": ("status",)
        }),
    )
    readonly_fields = ["created_at", "submitted_at"]
