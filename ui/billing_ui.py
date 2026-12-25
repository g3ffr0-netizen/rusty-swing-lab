"""Streamlit UI components for Swing Lab Pro Billing, Member Sign-In & Upgrade Cards."""
from __future__ import annotations

import streamlit as st

from lab import billing as BL


def handle_stripe_checkout_redirect(cfg: BL.BillingConfig) -> None:
    """Detect ?session_id=cs_... after Stripe Checkout and unlock Swing Lab Pro automatically."""
    if not cfg.enabled or not cfg.stripe_secret_key:
        return
    raw_sid = st.query_params.get("session_id")
    if isinstance(raw_sid, list):
        session_id = str(raw_sid[0] or "").strip() if raw_sid else ""
    else:
        session_id = str(raw_sid or "").strip()
    if not session_id:
        return
    if st.session_state.get("stripe_last_verified_sid") == session_id:
        return

    try:
        res = BL.verify_checkout_session(session_id, cfg.stripe_secret_key)
        st.session_state["stripe_last_verified_sid"] = session_id
        if res["ok"]:
            st.session_state["is_pro_member"] = True
            st.session_state["pro_member_email"] = res.get("email") or "Pro Member"
            st.session_state["pro_unlock_source"] = "stripe_checkout"
            st.toast("Welcome to Swing Lab Pro! Unlimited AI reviews & all 4 levels unlocked.")
            try:
                del st.query_params["session_id"]
            except Exception:
                pass
        else:
            st.warning(f"Payment check pending: {res.get('reason')}")
    except Exception as exc:
        st.error(f"Could not verify Stripe checkout right now: {exc}")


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
            "- **Full Mind Coach** Think/Play Box, Quiet Eye & Round Commitment Tracker\n"
            "- Cancel anytime in 1 click via the Billing Portal"
        )
        b1, b2 = st.columns(2)
        if cfg.monthly_link:
            b1.link_button("Start Monthly — A$8 / mo", cfg.monthly_link, type="primary", width="stretch")
        if cfg.annual_link:
            b2.link_button("Founding Annual — A$49 / yr (Save 49%)", cfg.annual_link, width="stretch")
        if not cfg.monthly_link and not cfg.annual_link:
            st.caption("Configure `STRIPE_MONTHLY_LINK` and/or `STRIPE_ANNUAL_LINK` in Secrets to activate live Checkout buttons.")


def render_sidebar_membership(cfg: BL.BillingConfig) -> bool:
    """Render sidebar Pro status, Member Sign-In, VIP bypass, and Billing Portal link.

    Returns True when the current user has active Pro access (or billing is disabled).
    """
    if not cfg.enabled:
        return True

    if "is_pro_member" not in st.session_state:
        st.session_state["is_pro_member"] = bool(st.session_state.get("beta_unlocked", False))
    if "pro_member_email" not in st.session_state:
        st.session_state["pro_member_email"] = "Beta VIP" if st.session_state["is_pro_member"] else ""

    is_pro = bool(st.session_state["is_pro_member"])

    st.divider()
    with st.container(border=True):
        if is_pro:
            who = st.session_state.get("pro_member_email") or "Pro Member"
            mode_tag = " · Sandbox" if cfg.is_sandbox else ""
            st.success(f"Signed in: **{who}**", title=f"Swing Lab Pro Active{mode_tag}")
            if cfg.portal_url:
                st.link_button("Manage / Cancel Subscription", cfg.portal_url, width="stretch")
            if st.button("Sign out", width="stretch", key="btn_pro_signout"):
                st.session_state["is_pro_member"] = False
                st.session_state["pro_member_email"] = ""
                st.session_state["pending_otp_code"] = ""
                st.session_state["pending_otp_email"] = ""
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

            with st.expander("Already a Pro Member? Sign In", expanded=False):
                with st.form("member_signin_form"):
                    email_in = st.text_input(
                        "Member email (or VIP code)",
                        placeholder="you@example.com",
                        key="member_email_input",
                    )
                    submit_signin = st.form_submit_button("Verify membership", width="stretch")

                if submit_signin:
                    raw = (email_in or "").strip()
                    if BL.verify_vip_code(raw, cfg.vip_codes):
                        st.session_state["is_pro_member"] = True
                        st.session_state["pro_member_email"] = "VIP Member"
                        st.toast("VIP Pass unlocked!")
                        st.rerun()
                    elif not cfg.stripe_secret_key:
                        st.error("Stripe verification key is not configured yet.")
                    else:
                        try:
                            sub_info = BL.check_active_subscription_by_email(raw, cfg.stripe_secret_key)
                            if not sub_info["active"]:
                                st.error("No active Swing Lab Pro subscription found for that email.")
                            elif cfg.otp_enabled:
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
                                st.info("We sent a 6-digit code to your email. Enter it below.")
                            else:
                                # Direct unlock in Sandbox or when OTP email provider is not yet set
                                st.session_state["is_pro_member"] = True
                                st.session_state["pro_member_email"] = sub_info["email"]
                                st.toast("Swing Lab Pro unlocked!")
                                st.rerun()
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
                            st.session_state["pending_otp_code"] = ""
                            st.toast("Verified! Welcome back to Swing Lab Pro.")
                            st.rerun()
                        else:
                            st.error("Code is invalid or expired. Request a fresh one above.")

    return bool(st.session_state["is_pro_member"])
