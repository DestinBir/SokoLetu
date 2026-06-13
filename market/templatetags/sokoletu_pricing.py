from django import template
from django.template.defaultfilters import floatformat
from pricing.services import get_platform_settings

register = template.Library()


@register.filter
def cdf_price(product):
    if not product:
        return "0"
    settings = get_platform_settings()
    cdf_amount = settings.convert_to_cdf(product.price, product.currency)
    return f"{floatformat(cdf_amount, 0)} FC"


@register.filter
def cdf_amount(amount, currency):
    if not amount:
        amount = 0
    settings = get_platform_settings()
    cdf_amount = settings.convert_to_cdf(amount, currency)
    return f"{floatformat(cdf_amount, 0)} FC"


@register.filter
def cdf_number(amount):
    if not amount:
        amount = 0
    return floatformat(amount, 0)


@register.simple_tag
def platform_settings():
    return get_platform_settings()
