from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core import signing
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .access import PLANS, user_has_access
from .forms import SignupForm, UtrForm
from .models import Subscription
from .payments import (
    activate_subscription,
    make_action_token,
    plan_qrs,
    read_action_token,
    send_owner_payment_mail,
    send_user_mail,
)


def signup(request):
    return redirect("home")


def login_view(request):
    return redirect("home")


def logout_view(request):
    logout(request)
    return redirect("home")


def pricing(request):
    return redirect("home")


@require_http_methods(["GET"])
def pay_action(request, token: str):
    try:
        data = read_action_token(token)
    except signing.SignatureExpired:
        return render(
            request,
            "prep/pay_action.html",
            {"ok": False, "msg": "Link expire ho gaya (48 hours).", "meta_robots": "noindex,nofollow"},
        )
    except signing.BadSignature:
        return render(request, "prep/pay_action.html", {"ok": False, "msg": "Invalid link."})

    sub_id = data.get("id")
    action = data.get("action")
    try:
        sub = Subscription.objects.select_related("user").get(pk=sub_id)
    except Subscription.DoesNotExist:
        return render(request, "prep/pay_action.html", {"ok": False, "msg": "Payment nahi mili."})

    if sub.status == Subscription.STATUS_ACTIVE:
        return render(request, "prep/pay_action.html", {"ok": True, "msg": "Pehle se active hai.", "sub": sub})
    if sub.status != Subscription.STATUS_PENDING:
        return render(request, "prep/pay_action.html", {"ok": False, "msg": f"Status: {sub.status}", "sub": sub})

    if action == "approve":
        activate_subscription(sub)
        send_user_mail(sub, "active")
        return render(request, "prep/pay_action.html", {"ok": True, "msg": "Access khul gaya.", "sub": sub})
    if action == "reject":
        sub.status = Subscription.STATUS_REJECTED
        sub.save(update_fields=["status"])
        send_user_mail(sub, "rejected")
        return render(request, "prep/pay_action.html", {"ok": True, "msg": "Reject ho gaya.", "sub": sub})
    return HttpResponse("Unknown action", status=400)
