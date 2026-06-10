from decimal import Decimal

from django.db import migrations


def backfill_orders(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    Delivery = apps.get_model("orders", "Delivery")

    for order in Order.objects.select_related("product", "product__shop").all():
        subtotal = Decimal(str(order.product.price)) * Decimal(order.quantity)
        platform_commission = subtotal * Decimal("10") / Decimal("100")
        delivery_fee = max(subtotal * Decimal("10") / Decimal("100"), Decimal("1"))
        total = subtotal + platform_commission + delivery_fee

        Order.objects.filter(pk=order.pk).update(
            subtotal_amount=subtotal,
            platform_commission=platform_commission,
            delivery_fee=delivery_fee,
            total_amount=total,
        )

        Delivery.objects.get_or_create(
            order=order,
            defaults={
                "pickup_address": order.product.shop.address if order.product.shop else "",
                "delivery_address": order.address,
                "description": order.notes,
            },
        )


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0003_order_delivery_fee_order_platform_commission_and_more"),
    ]

    operations = [
        migrations.RunPython(backfill_orders, noop_reverse),
    ]
