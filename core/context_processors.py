from django.conf import settings

from core.models import Profile
from messaging.models import Notification
from orders.services import CartService


def cart_summary(request):
    if request.user.is_authenticated:
        summary = CartService.get_cart_summary(request.user)
        return {"cart_summary": summary}
    return {}


def user_role(request):
    ctx = {
        "user_role": None,
        "is_admin": False,
        "is_owner": False,
        "is_customer": False,
        "can_manage_shop": False,
        "unread_notifications": 0,
    }
    if request.user.is_authenticated:
        profile = getattr(request.user, "profile", None)
        if profile:
            ctx.update({
                "user_role": profile.role,
                "is_admin": profile.is_admin(),
                "is_owner": profile.is_owner(),
                "is_customer": profile.is_customer(),
                "can_manage_shop": profile.can_manage_shop(),
            })
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        if request.user.is_staff:
            count += Notification.objects.filter(recipient__isnull=True, is_read=False).count()
        ctx["unread_notifications"] = count
    return ctx
