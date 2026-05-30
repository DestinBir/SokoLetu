from django.contrib import admin
from .models import ProductMessage


@admin.register(ProductMessage)
class ProductMessageAdmin(admin.ModelAdmin):
    list_display = ["product", "sender", "created_at"]
    list_filter = ["sender", "created_at"]
    search_fields = ["product__name", "body"]
    readonly_fields = ["created_at"]
