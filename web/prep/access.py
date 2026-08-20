from django.utils import timezone

PLANS = {
    "monthly": {
        "key": "monthly",
        "label": "1 month",
        "label_hi": "1 mahina",
        "amount": 69,
        "days": 31,
        "tn": "SSC-CGL-1M",
    },
    "six_month": {
        "key": "six_month",
        "label": "6 months",
        "label_hi": "6 mahine",
        "amount": 149,
        "days": 183,
        "tn": "SSC-CGL-6M",
    },
}


def user_has_access(user) -> bool:
    # Free for now. Restore subscription check when payments come back.
    return True


def active_subscription(user):
    if not getattr(user, "is_authenticated", False):
        return None
    now = timezone.now()
    return (
        user.subscriptions.filter(status="active", expires_at__gt=now)
        .order_by("-expires_at")
        .first()
    )
