"""Streamlit UI components for Swing Lab Pro Billing, ?checkout=success Return, Member Sign-In & Live Billing Portal."""
from __future__ import annotations

import streamlit as st

from lab import billing as BL


def _query_param_str(name: str) -> str:
    raw = st.query_params.get(name)
    if isinstance(raw, list):
        return str(raw[0] or "").strip() if raw else ""
    return str(raw or "").strip()


def _unlock_pro_via_email_or_vip(raw_input: str, cfg: BL.BillingConfig) -> tuple[bool, str]:
    """Verify VIP code or active/trialing Stripe recurring subscription by email."""
    raw = (raw_input or "").strip()
    if BL.verify_vip_code(raw, cfg.vip_codes):
        st.session_state["is_pro_member"] = True
        st.session_state["pro_member_email"] = "VIP Member"
        st.session_state["pro_customer_id"] = ""
        st.session_state["checkout_success_banner"] = False
        return True, "VIP Pass unlocked!"

    if not cfg.stripe_secret_key:
        return False, "Stripe verification key is not configured yet."

    sub_info = BL.check_active_subscription_by_email(raw, cfg.stripe_secret_key)
    if not sub_info["active"]:
        return False, "No active or trialing Swing Lab Pro subscription found for that email."

    if cfg.otp_enabled:
        code, exp = BL.generate_otp_code()
        BL.send_otp_email_resend(
            sub_info["email"],
            code,
            cfg.resend_api_key,
            cfg.resend_from_email,
        )
        st.session_state["pending_otp_code"] = code
        st.session_state["pending_otp_exp"] = exp
        st.session_state["pending_otp_email"] = sub_info["email"]
        st.session_state["pending_otp_customer_id"] = sub_info.get("customer_id", "")
        return False, "OTP_SENT"

    st.session_state["is_pro_member"] = True
    st.session_state["pro_member_email"] = sub_info["email"]
    st.session_state["pro_customer_id"] = sub_info.get("customer_id", "")
    st.session_state["checkout_success_banner"] = False
    return True, "Swing Lab Pro unlocked!"


def handle_stripe_checkout_redirect(cfg: BL.BillingConfig) -> None:
    """Handle both ?checkout=success and ?session_id=cs_... returns from Stripe Checkout."""
    if not cfg.enabled:
        return

    checkout_flag = _query_param_str("checkout").lower()
    if checkout_flag == "success":
        st.session_state["checkout_success_banner"] = True
        try:
            del st.query_params["checkout"]
        except Exception:
            pass

    session_id = _query_param_str("session_id")
    if not session_id or not cfg.stripe_secret_key:
        return
    if st.session_state.get("stripe_last_verified_sid") == session_id:
        return

    try:
        res = BL.verify_checkout_session(session_id, cfg.stripe_secret_key)
        st.session_state["stripe_last_verified_sid"] = session_id
        if res["ok"]:
            st.session_state["is_pro_member"] = True
            st.session_state["pro_member_email"] = res.get("email") or "Pro Member"
            st.session_state["pro_customer_id"] = res.get("customer_id") or ""
            st.session_state["pro_unlock_source"] = "stripe_checkout"
            st.session_state["checkout_success_banner"] = False
            st.toast("Welcome to Swing Lab Pro! Unlimited AI reviews & all 4 levels unlocked.")
            try:
                del st.query_params["session_id"]
            except Exception:
                pass
        else:
            st.warning(f"Payment check pending: {res.get('reason')}")
    except Exception as exc:
        st.error(f"Could not verify Stripe checkout right now: {exc}")


def render_checkout_welcome_banner(cfg: BL.BillingConfig, *, is_pro_member: bool) -> None:
    """Show a clean welcome banner after ?checkout=success prompting email verification to unlock Pro."""
    if not cfg.enabled or is_pro_member or not st.session_state.get("checkout_success_banner"):
        return

    with st.container(border=True):
        st.success(
            "Thanks for subscribing to **Swing Lab Pro**! Enter the email address you used at checkout below to unlock your Pro account immediately.",
            title="Welcome to Swing Lab Pro",
        )
        with st.form("checkout_welcome_unlock_form"):
            c1, c2 = st.columns([2.4, 1.2], vertical_alignment="bottom")
            welcome_email = c1.text_input(
                "Checkout email",
                placeholder="you@example.com",
                key="welcome_checkout_email",
            )
            unlock_btn = c2.form_submit_button("Unlock Swing Lab Pro", type="primary", width="stretch")

        if unlock_btn:
            try:
                ok, msg = _unlock_pro_via_email_or_vip(welcome_email, cfg)
                if ok:
                    st.toast(msg)
                    st.rerun()
                elif msg == "OTP_SENT":
                    st.info("We sent a 6-digit code to your email — enter it in the sidebar Member Sign-In box to finish unlocking.")
                else:
                    st.error(msg)
            except Exception as exc:
                st.error(f"Could not verify subscription: {exc}")


def render_upgrade_callout(cfg: BL.BillingConfig, *, reason: str = "") -> None:
    """Render a clean, zero-clutter Founding Golfer upgrade card."""
    if not cfg.enabled:
        return
    with st.container(border=True):
        badge = " (Sandbox Test Mode)" if cfg.is_sandbox else ""
        st.markdown(f"### 🏆 Unlock Swing Lab Pro{badge}")
        if reason:
            st.markdown(reason)
        st.markdown(
            "- **Unlimited AI Swing #1 → Swing #2** plain-English video reviews\n"
            "- **All 4 Progression Levels** (First-Timer → Breaking 100 → Breaking 90 → Tour)\n"
            "- **Saved Swings Locker & Full Mind Coach** Think/Play Box & Quiet Eye\n"
            "- Cancel anytime in 1 click via Stripe Billing Portal"
        )
        b1, b2 = st.columns(2)
        if cfg.monthly_link:
            b1.link_button("Start Monthly — A$8 / mo", cfg.monthly_link, type="primary", width="stretch")
        if cfg.annual_link:
            b2.link_button("Founding Annual — A$49 / yr (Save 49%)", cfg.annual_link, width="stretch")
        if not cfg.monthly_link and not cfg.annual_link:
            st.caption("Configure `STRIPE_MONTHLY_LINK` and/or `STRIPE_ANNUAL_LINK` in Secrets to activate live Checkout buttons.")


def render_sidebar_membership(cfg: BL.BillingConfig) -> bool:
    """Render sidebar Pro status, Member Sign-In, VIP bypass, and live Billing Portal session button."""
    if not cfg.enabled:
        return True

    if "is_pro_member" not in st.session_state:
        st.session_state["is_pro_member"] = bool(st.session_state.get("beta_unlocked", False))
    if "pro_member_email" not in st.session_state:
        st.session_state["pro_member_email"] = "Beta VIP" if st.session_state["is_pro_member"] else ""
    if "pro_customer_id" not in st.session_state:
        st.session_state["pro_customer_id"] = ""

    is_pro = bool(st.session_state["is_pro_member"])

    st.divider()
    with st.container(border=True):
        if is_pro:
            who = st.session_state.get("pro_member_email") or "Pro Member"
            cust_id = str(st.session_state.get("pro_customer_id") or "").strip()
            mode_tag = " · Sandbox" if cfg.is_sandbox else ""
            st.success(f"Signed in: **{who}**", title=f"Swing Lab Pro Active{mode_tag}")

            # Live Stripe Billing Portal session for authenticated Stripe customers
            if cust_id and cfg.stripe_secret_key:
                if st.button("Manage / Cancel Subscription", width="stretch", key="btn_open_billing_portal"):
                    try:
                        portal_res = BL.create_billing_portal_session(
                            customer_id=cust_id,
                            return_url=cfg.app_url,
                            secret_key=cfg.stripe_secret_key,
                        )
                        if portal_res["ok"]:
                            st.session_state["live_billing_portal_url"] = portal_res["url"]
                        else:
                            st.warning(portal_res.get("reason") or "Could not open Billing Portal.")
                    except Exception as exc:
                        st.error(f"Billing Portal unavailable: {exc}")

                if st.session_state.get("live_billing_portal_url"):
                    st.link_button(
                        "Open Stripe Billing Portal",
                        st.session_state["live_billing_portal_url"],
                        type="primary",
                        width="stretch",
                    )
            elif cfg.portal_url:
                st.link_button("Manage / Cancel Subscription", cfg.portal_url, width="stretch")

            if st.button("Sign out", width="stretch", key="btn_pro_signout"):
                st.session_state["is_pro_member"] = False
                st.session_state["pro_member_email"] = ""
                st.session_state["pro_customer_id"] = ""
                st.session_state["live_billing_portal_url"] = ""
                st.session_state["pending_otp_code"] = ""
                st.session_state["pending_otp_email"] = ""
                st.session_state["pending_otp_customer_id"] = ""
                st.rerun()
        else:
            used = int(st.session_state.get("coach_swing_count", 0))
            rem = max(0, cfg.free_ai_reviews - used)
            st.markdown("**Free Preview Plan**")
            st.caption(f"Free AI Swing Reviews left: **{rem} / {cfg.free_ai_reviews}** · Levels 0–1 unlocked")
            if cfg.monthly_link:
                st.link_button("Upgrade — A$8/mo", cfg.monthly_link, type="primary", width="stretch")
            if cfg.annual_link:
                st.link_button("Founding Pass — A$49/yr", cfg.annual_link, width="stretch")

            auto_open = bool(st.session_state.get("checkout_success_banner") or st.session_state.get("pending_otp_code"))
            with st.expander("Already a Pro Member? Sign In", expanded=auto_open):
                with st.form("member_signin_form"):
                    email_in = st.text_input(
                        "Member email (or VIP code)",
                        placeholder="you@example.com",
                        key="member_email_input",
                    )
                    submit_signin = st.form_submit_button("Verify membership", width="stretch")

                if submit_signin:
                    try:
                        ok, msg = _unlock_pro_via_email_or_vip(email_in, cfg)
                        if ok:
                            st.toast(msg)
                            st.rerun()
                        elif msg == "OTP_SENT":
                            st.info("We sent a 6-digit code to your email. Enter it below.")
                        else:
                            st.error(msg)
                    except Exception as exc:
                        st.error(f"Could not verify subscription: {exc}")

                if st.session_state.get("pending_otp_code"):
                    with st.form("otp_verify_form"):
                        otp_in = st.text_input("6-digit email code", max_chars=6, key="otp_code_input")
                        otp_go = st.form_submit_button("Confirm code", type="primary", width="stretch")
                    if otp_go:
                        ok = BL.verify_otp_code(
                            otp_in,
                            st.session_state.get("pending_otp_code", ""),
                            float(st.session_state.get("pending_otp_exp", 0.0)),
                        )
                        if ok:
                            st.session_state["is_pro_member"] = True
                            st.session_state["pro_member_email"] = st.session_state.get("pending_otp_email", "Pro Member")
                            st.session_state["pro_customer_id"] = st.session_state.get("pending_otp_customer_id", "")
                            st.session_state["pending_otp_code"] = ""
                            st.session_state["checkout_success_banner"] = False
                            st.toast("Verified! Welcome back to Swing Lab Pro.")
                            st.rerun()
                        else:
                            st.error("Code is invalid or expired. Request a fresh one above.")

    return bool(st.session_state["is_pro_member"])
