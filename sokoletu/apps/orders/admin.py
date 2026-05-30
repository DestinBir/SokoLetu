from django.contrib import admin
from .models import Order, OrderMessage


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["full_name", "product", "quantity", "status", "payment_method", "created_at"]
    list_filter = ["status", "payment_method", "created_at"]
    search_fields = ["full_name", "phone", "product__name"]
    fieldsets = (
        ("Client", {
            "fields": ("full_name", "phone", "address")
        }),
        ("Produit et Quantite", {
            "fields": ("product", "quantity")
        }),
        ("Paiement", {
            "fields": ("payment_method",)
        }),
        ("Statut et Notes", {
            "fields": ("status", "notes")
        }),
    )
    readonly_fields = ["created_at", "updated_at"]


@admin.register(OrderMessage)
class OrderMessageAdmin(admin.ModelAdmin):
    list_display = ["order", "sender", "created_at"]
    list_filter = ["sender", "created_at"]
    search_fields = ["order__full_name", "body"]
    readonly_fields = ["created_at"]
