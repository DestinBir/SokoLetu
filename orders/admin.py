from django.contrib import admin
from .models import Delivery, Order, OrderMessage


class DeliveryInline(admin.StackedInline):
    model = Delivery
    extra = 0
    fields = ["status", "pickup_address", "delivery_address", "description", "assigned_to"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "full_name",
        "product",
        "quantity",
        "status",
        "payment_method",
        "delivery_fee",
        "total_amount",
        "created_at",
    ]
    list_filter = ["status", "payment_method", "created_at"]
    search_fields = ["full_name", "phone", "product__name"]
    inlines = [DeliveryInline]
    fieldsets = (
        ("Client", {
            "fields": ("full_name", "phone", "address")
        }),
        ("Produit et Quantite", {
            "fields": ("product", "quantity")
        }),
        ("Paiement", {
            "fields": ("payment_method", "subtotal_amount", "delivery_fee", "platform_commission", "total_amount")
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


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = ["order", "status", "delivery_address", "assigned_to", "updated_at"]
    list_filter = ["status", "created_at", "updated_at"]
    search_fields = ["order__full_name", "order__phone", "pickup_address", "delivery_address", "description", "assigned_to"]
    readonly_fields = ["created_at", "updated_at"]
