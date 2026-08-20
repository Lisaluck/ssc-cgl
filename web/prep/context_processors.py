from django.conf import settings

from .access import PLANS, active_subscription, user_has_access


def access(request):
    user = getattr(request, "user", None)
    return {
        "has_access": user_has_access(user) if user else False,
        "active_sub": active_subscription(user) if user else None,
        "plans": PLANS,
        "site_url": settings.SITE_URL,
        "upi_id": settings.UPI_ID,
    }
