from django.conf import settings

from orders.services import CartService


def cart_summary(request):
    if request.user.is_authenticated:
        summary = CartService.get_cart_summary(request.user)
        return {"cart_summary": summary}
    return {}
