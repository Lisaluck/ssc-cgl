import base64
import io
from datetime import timedelta
from urllib.parse import quote

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone

from .access import PLANS

TOKEN_MAX_AGE = 48 * 3600


def upi_pay_uri(amount: int, tn: str) -> str:
    pa = quote(settings.UPI_ID, safe="@")
    pn = quote(settings.UPI_PAYEE_NAME)
    return f"upi://pay?pa={pa}&pn={pn}&am={amount}&cu=INR&tn={quote(tn)}"


def qr_data_uri(payload: str) -> str:
    import qrcode

    img = qrcode.make(payload)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def plan_qrs() -> dict:
    if not settings.UPI_ID:
        return {}
    out = {}
    for key, plan in PLANS.items():
        uri = upi_pay_uri(plan["amount"], plan["tn"])
        out[key] = {"uri": uri, "qr": qr_data_uri(uri), **plan}
    return out


def make_action_token(subscription_id: int, action: str) -> str:
    return signing.dumps({"id": subscription_id, "action": action})


def read_action_token(token: str) -> dict:
    return signing.loads(token, max_age=TOKEN_MAX_AGE)


def absolute_url(request, name, **kwargs) -> str:
    path = reverse(name, kwargs=kwargs)
    return request.build_absolute_uri(path)


def activate_subscription(sub):
    plan = PLANS[sub.plan]
    now = timezone.now()
    sub.status = "active"
    sub.starts_at = now
    sub.expires_at = now + timedelta(days=plan["days"])
    sub.save(update_fields=["status", "starts_at", "expires_at"])
    return sub


def send_owner_payment_mail(request, sub) -> str | None:
    """Email owner Approve/Reject links. Returns approve URL for DEBUG fallback."""
    approve = absolute_url(request, "pay_action", token=make_action_token(sub.id, "approve"))
    reject = absolute_url(request, "pay_action", token=make_action_token(sub.id, "reject"))
    plan = PLANS[sub.plan]
    user = sub.user
    subject = f"Check karo: ₹{plan['amount']} UPI — {user.username}"
    body = (
        f"User ne UTR submit kiya. GPay/PhonePe pe ₹{plan['amount']} check karo, phir Approve dabao.\n\n"
        f"User: {user.username} ({user.email or 'no email'})\n"
        f"Plan: {plan['label']} — ₹{plan['amount']}\n"
        f"UTR: {sub.utr}\n"
        f"Note: {sub.note or '—'}\n\n"
        f"APPROVE (unlock):\n{approve}\n\n"
        f"REJECT:\n{reject}\n"
    )
    html = (
        f"<p><b>Check karo</b> — GPay mein ₹{plan['amount']} aaya ya nahi.</p>"
        f"<p>User: <b>{user.username}</b> ({user.email or 'no email'})<br>"
        f"Plan: {plan['label']} — ₹{plan['amount']}<br>"
        f"UTR: <b>{sub.utr}</b></p>"
        f'<p><a href="{approve}" style="background:#15803d;color:#fff;padding:12px 18px;'
        f'text-decoration:none;border-radius:8px;display:inline-block">Approve</a> '
        f'&nbsp; <a href="{reject}" style="background:#b91c1c;color:#fff;padding:12px 18px;'
        f'text-decoration:none;border-radius:8px;display:inline-block">Reject</a></p>'
    )
    to = [settings.ADMIN_EMAIL] if settings.ADMIN_EMAIL else []
    if to:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, to, html_message=html, fail_silently=True)
    return approve


def send_user_mail(sub, kind: str):
    email = (sub.user.email or "").strip()
    if not email:
        return
    plan = PLANS[sub.plan]
    if kind == "pending":
        subject = "SSC CGL Prep — payment check ho raha hai"
        body = (
            f"Namaste {sub.user.username},\n\n"
            f"₹{plan['amount']} ({plan['label']}) ka UTR mil gaya: {sub.utr}.\n"
            f"Owner check karke Approve karegi — uske baad PYQ/practice khul jayega.\n"
        )
    elif kind == "active":
        until = sub.expires_at.strftime("%d %b %Y") if sub.expires_at else ""
        subject = "SSC CGL Prep — access mil gaya"
        body = (
            f"Namaste {sub.user.username},\n\n"
            f"Payment confirm ho gaya. {plan['label']} access {until} tak hai.\n"
            f"Practice aur chapterwise PYQ ab open hain.\n"
        )
    else:
        subject = "SSC CGL Prep — payment reject"
        body = (
            f"Namaste {sub.user.username},\n\n"
            f"UTR match nahi hua. Sahi UTR ke saath pricing page se dubara try karo, "
            f"ya UPI ₹{plan['amount']} check karo.\n"
        )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
