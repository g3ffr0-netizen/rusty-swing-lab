"""Stripe Checkout & Subscription Billing Engine for Swing Lab (pure stdlib, zero extra deps)."""
from __future__ import annotations

import base64
import hmac
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

STRIPE_API_BASE = "https://api.stripe.com/v1"
RESEND_API_URL = "https://api.resend.com/emails"

DEFAULT_FREE_AI_REVIEWS = 2
DEFAULT_PRO_SESSION_CAP = 30
OTP_TTL_SECONDS = 600  # 10 minutes


@dataclass(frozen=True)
class BillingConfig:
    """Runtime billing configuration read from env vars or Streamlit secrets."""

    stripe_secret_key: str = ""
    monthly_link: str = ""
    annual_link: str = ""
    portal_url: str = ""
    resend_api_key: str = ""
    resend_from_email: str = "Swing Lab <noreply@swinglab.golf>"
    vip_codes: tuple[str, ...] = ()
    free_ai_reviews: int = DEFAULT_FREE_AI_REVIEWS
    pro_session_cap: int = DEFAULT_PRO_SESSION_CAP

    @property
    def enabled(self) -> bool:
        """Paywall activates only when Stripe secret key or payment links are configured."""
        return bool(self.stripe_secret_key or self.monthly_link or self.annual_link)

    @property
    def is_sandbox(self) -> bool:
        return self.stripe_secret_key.startswith("sk_test_")

    @property
    def otp_enabled(self) -> bool:
        return bool(self.resend_api_key)


def _read_setting(name: str, secrets_obj: Any = None) -> str:
    val = (os.environ.get(name) or "").strip()
    if val:
        return val
    if secrets_obj is not None:
        try:
            s_val = secrets_obj.get(name, "")
            if s_val:
                return str(s_val).strip()
        except Exception:
            pass
    return ""


def load_billing_config(secrets_obj: Any = None) -> BillingConfig:
    """Load Stripe & Resend settings cleanly without crashing when secrets are absent."""
    raw_vips = _read_setting("PRO_VIP_CODES", secrets_obj)
    vip_list = tuple(c.strip() for c in raw_vips.split(",") if c.strip())

    raw_free = _read_setting("FREE_AI_REVIEWS", secrets_obj)
    try:
        free_limit = max(0, int(raw_free)) if raw_free else DEFAULT_FREE_AI_REVIEWS
    except ValueError:
        free_limit = DEFAULT_FREE_AI_REVIEWS

    raw_cap = _read_setting("PRO_SESSION_CAP", secrets_obj)
    try:
        pro_cap = max(5, int(raw_cap)) if raw_cap else DEFAULT_PRO_SESSION_CAP
    except ValueError:
        pro_cap = DEFAULT_PRO_SESSION_CAP

    return BillingConfig(
        stripe_secret_key=_read_setting("STRIPE_SECRET_KEY", secrets_obj),
        monthly_link=_read_setting("STRIPE_MONTHLY_LINK", secrets_obj),
        annual_link=_read_setting("STRIPE_ANNUAL_LINK", secrets_obj),
        portal_url=_read_setting("STRIPE_PORTAL_URL", secrets_obj),
        resend_api_key=_read_setting("RESEND_API_KEY", secrets_obj),
        resend_from_email=_read_setting("RESEND_FROM_EMAIL", secrets_obj) or "Swing Lab <noreply@swinglab.golf>",
        vip_codes=vip_list,
        free_ai_reviews=free_limit,
        pro_session_cap=pro_cap,
    )


def verify_vip_code(entered: str, vip_codes: tuple[str, ...]) -> bool:
    """Constant-time check for complimentary VIP / tester pass codes."""
    candidate = (entered or "").strip()
    if not candidate or not vip_codes:
        return False
    matched = False
    for code in vip_codes:
        if hmac.compare_digest(candidate, code):
            matched = True
    return matched


def _stripe_get(path: str, secret_key: str, params: dict[str, str] | None = None) -> dict[str, Any]:
    """Perform an authenticated GET request against the official Stripe REST API."""
    if not secret_key:
        raise ValueError("STRIPE_SECRET_KEY is not configured.")
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"{STRIPE_API_BASE}{path}{query}"
    token = base64.b64encode(f"{secret_key}:".encode("utf-8")).decode("ascii")
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Basic {token}",
            "Accept": "application/json",
            "User-Agent": "SwingLab-Billing/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"Stripe API HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error contacting Stripe: {exc.reason}") from exc


def verify_checkout_session(session_id: str, secret_key: str) -> dict[str, Any]:
    """Verify a completed Stripe Checkout session after redirect (?session_id=cs_...)."""
    sid = (session_id or "").strip()
    if not sid or not (sid.startswith("cs_test_") or sid.startswith("cs_live_")):
        return {"ok": False, "email": "", "customer_id": "", "reason": "Invalid Checkout session ID."}

    data = _stripe_get(f"/checkout/sessions/{urllib.parse.quote(sid, safe='')}", secret_key)
    payment_status = str(data.get("payment_status") or "").lower()
    status = str(data.get("status") or "").lower()
    customer_details = data.get("customer_details") or {}
    email = str(customer_details.get("email") or data.get("customer_email") or "").strip().lower()
    customer_id = str(data.get("customer") or "").strip()

    is_paid = payment_status in ("paid", "no_payment_required") and status == "complete"
    if not is_paid:
        return {
            "ok": False,
            "email": email,
            "customer_id": customer_id,
            "reason": f"Checkout status is '{status}' / payment '{payment_status}'.",
        }
    return {
        "ok": True,
        "email": email,
        "customer_id": customer_id,
        "plan": "Swing Lab Pro",
        "reason": "Verified paid Stripe Checkout session.",
    }


def check_active_subscription_by_email(email: str, secret_key: str) -> dict[str, Any]:
    """Look up a member's email in Stripe and confirm an active or trialing subscription."""
    clean_email = (email or "").strip().lower()
    if not clean_email or "@" not in clean_email:
        return {"active": False, "email": clean_email, "customer_id": "", "status": "invalid_email"}

    cust_resp = _stripe_get("/customers", secret_key, params={"email": clean_email, "limit": "5"})
    customers = cust_resp.get("data") or []
    if not customers:
        return {"active": False, "email": clean_email, "customer_id": "", "status": "not_found"}

    latest_status = "none"
    for cust in customers:
        cust_id = str(cust.get("id") or "")
        if not cust_id:
            continue
        sub_resp = _stripe_get(
            "/subscriptions",
            secret_key,
            params={"customer": cust_id, "status": "all", "limit": "10"},
        )
        for sub in sub_resp.get("data") or []:
            st_val = str(sub.get("status") or "").lower()
            latest_status = st_val
            if st_val in ("active", "trialing"):
                return {
                    "active": True,
                    "email": clean_email,
                    "customer_id": cust_id,
                    "subscription_id": str(sub.get("id") or ""),
                    "status": st_val,
                }

    return {"active": False, "email": clean_email, "customer_id": "", "status": latest_status}


def generate_otp_code() -> tuple[str, float]:
    """Generate a cryptographically random 6-digit login code and expiration timestamp."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    return code, time.time() + OTP_TTL_SECONDS


def verify_otp_code(entered: str, expected: str, expires_at: float, now: float | None = None) -> bool:
    """Verify a 6-digit OTP code in constant time before expiration."""
    cur_t = time.time() if now is None else now
    if not expected or cur_t > expires_at:
        return False
    return hmac.compare_digest((entered or "").strip(), expected.strip())


def send_otp_email_resend(to_email: str, code: str, api_key: str, from_email: str) -> None:
    """Send a 6-digit member sign-in code via Resend REST API (pure stdlib)."""
    payload = {
        "from": from_email,
        "to": [to_email],
        "subject": f"Your Swing Lab sign-in code: {code}",
        "text": (
            f"Your Swing Lab Pro sign-in code is: {code}\n\n"
            "Enter this 6-digit code in Swing Lab within 10 minutes to unlock your Pro membership.\n"
            "If you didn't request this code, you can ignore this email."
        ),
    }
    req = urllib.request.Request(
        RESEND_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "SwingLab-Billing/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            resp.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:250]
        raise RuntimeError(f"Email delivery error (HTTP {exc.code}): {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error sending sign-in code: {exc.reason}") from exc


def can_run_ai_review(
    *,
    billing_enabled: bool,
    is_pro: bool,
    reviews_used: int,
    free_limit: int = DEFAULT_FREE_AI_REVIEWS,
    pro_cap: int = DEFAULT_PRO_SESSION_CAP,
) -> tuple[bool, str]:
    """Decide whether the user may run another AI swing review right now."""
    if not billing_enabled:
        return True, ""
    if is_pro:
        if reviews_used >= pro_cap:
            return (
                False,
                f"Fair-use session cap reached ({pro_cap} reviews). Refresh the page to start a fresh range session.",
            )
        return True, ""
    if reviews_used < free_limit:
        return True, ""
    return (
        False,
        f"You've used your {free_limit} free AI swing reviews for this session. "
        "Upgrade to **Swing Lab Pro (A$8/mo or A$49/yr)** for unlimited Swing #1 → Swing #2 checks!",
    )
