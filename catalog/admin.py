from django.contrib import admin
from .models import Category, Shop, Product, ProductImage, Review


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


class ProductImageInline(admin.TabularInline):
    """
    Inline admin for managing product images.
    
    ✅ IMPROVEMENT: Manage images directly from Product admin page
    instead of editing product itself.
    """
    model = ProductImage
    extra = 1
    fields = ["image", "display_order", "is_primary"]
    ordering = ["display_order"]
    verbose_name = "Image"
    verbose_name_plural = "Images"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "shop", "category", "price", "status", "stock_quantity", "created_at"]
    list_filter = ["status", "currency", "category", "is_available", "created_at"]
    search_fields = ["name", "description", "shop__name"]
    inlines = [ProductImageInline]  # ✅ NEW: Manage images inline
    fieldsets = (
        ("Information Produit", {
            "fields": ("name", "model", "description", "category", "shop")
        }),
        ("Prix et Stock", {
            "fields": ("price", "currency", "stock_quantity", "is_available")
        }),
        ("Images Légacy", {
            "fields": ("image", "image_2", "image_3", "image_4", "image_5", "image_6"),
            "description": "⚠️ DEPRECATED: Utilisez la galerie ci-dessous. Ces champs sont conservés pour compatibilité.",
            "classes": ("collapse",)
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


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    """
    Admin for managing individual product images.
    
    ✅ NEW: Separate admin interface for advanced image management
    """
    list_display = ["get_product_name", "display_order", "is_primary", "uploaded_at"]
    list_filter = ["is_primary", "uploaded_at", "product__shop"]
    search_fields = ["product__name"]
    ordering = ["product", "display_order"]
    readonly_fields = ["uploaded_at"]
    
    fieldsets = (
        ("Produit", {
            "fields": ("product",)
        }),
        ("Image", {
            "fields": ("image",)
        }),
        ("Affichage", {
            "fields": ("display_order", "is_primary"),
            "description": "display_order: plus bas = première (0 = principale). is_primary: cochez pour utiliser comme miniature."
        }),
        ("Métadonnées", {
            "fields": ("uploaded_at",),
            "classes": ("collapse",)
        }),
    )
    
    def get_product_name(self, obj):
        return obj.product.name
    get_product_name.short_description = "Produit"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["product", "user", "rating", "created_at"]
    list_filter = ["rating", "created_at"]
    search_fields = ["product__name", "user__username", "comment"]
    readonly_fields = ["created_at"]
