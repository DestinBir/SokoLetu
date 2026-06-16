from django import template
from django.template.defaultfilters import floatformat

register = template.Library()


@register.filter
def cdf_price(product):
    if not product:
        return "$0"
    return f"${floatformat(product.price, 2)}"


@register.filter
def cdf_amount(amount, currency=None):
    if not amount:
        amount = 0
    return f"${floatformat(amount, 2)}"


@register.filter
def cdf_number(amount):
    if not amount:
        amount = 0
    return floatformat(amount, 0)
