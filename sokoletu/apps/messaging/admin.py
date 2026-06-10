from django.contrib import admin
from .models import Notification, ProductMessage


@admin.register(ProductMessage)
class ProductMessageAdmin(admin.ModelAdmin):
    list_display = ["product", "sender", "created_at"]
    list_filter = ["sender", "created_at"]
    search_fields = ["product__name", "body"]
    readonly_fields = ["created_at"]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "recipient", "notification_type", "is_read", "created_at"]
    list_filter = ["notification_type", "is_read", "created_at"]
    search_fields = ["title", "body", "recipient__username", "recipient__email"]
    readonly_fields = ["created_at", "read_at"]
