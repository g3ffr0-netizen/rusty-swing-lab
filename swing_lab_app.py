"""Swing Lab — Plain-English Golf Coach (First-Timer to Tour across 5 Unified Labs)."""
from __future__ import annotations

import hmac
import os

import streamlit as st

from lab import billing as BL
from lab import biometrics as B
from ui.billing_ui import (
    handle_stripe_checkout_redirect,
    render_checkout_welcome_banner,
    render_sidebar_membership,
    render_upgrade_callout,
)
from ui.clean_path_ui import render_clean_path_tab
from ui.hilly_lies_ui import render_hilly_lies_tab
from ui.mental_builder import render_mental_builder_tab
from ui.short_game_ui import render_chipping_tab, render_putting_tab

st.set_page_config(
    page_title="Swing Lab — Plain-English Golf Coach · First-Timer to Tour",
    page_icon="⛳",
    layout="wide",
)


def _get_app_password() -> str:
    pwd = (os.environ.get("APP_PASSWORD") or "").strip()
    if not pwd:
        try:
            pwd = str(st.secrets.get("APP_PASSWORD", "")).strip()
        except Exception:
            pwd = ""
    return pwd


def _enforce_beta_password_gate() -> None:
    """Block app access with a lightweight session_state code gate when APP_PASSWORD is set."""
    expected = _get_app_password()
    if not expected:
        return
    if st.session_state.get("beta_unlocked", False):
        return

    st.title("⛳ Swing Lab — Beta Access")
    st.caption("Plain-English Golf Coach · First-Timer to Tour")
    with st.container(border=True):
        st.markdown("### 🎁 Enter Your Beta Invite Code")
        with st.form("beta_unlock_form", clear_on_submit=False):
            entered = st.text_input(
                "Beta Code",
                type="password",
                placeholder="Enter invite code (e.g. XMAS2026)",
                key="beta_code_input",
            )
            submitted = st.form_submit_button("Unlock Swing Lab", type="primary", width="stretch")
        if submitted:
            if hmac.compare_digest((entered or "").strip(), expected):
                st.session_state["beta_unlocked"] = True
                st.rerun()
            else:
                st.error("Incorrect beta code — please double-check your invite and try again.")
    st.stop()


_enforce_beta_password_gate()

try:
    billing_cfg = BL.load_billing_config(st.secrets)
except Exception:
    billing_cfg = BL.load_billing_config(None)

handle_stripe_checkout_redirect(billing_cfg)

LEVEL_LABELS = {
    0: "Level 0 · First-Timer (Noob)",
    1: "Level 1 · Breaking 100",
    2: "Level 2 · Breaking 90",
    3: "Level 3 · Tour",
}

with st.sidebar:
    st.header("⛳ Swing Lab")
    st.caption("Plain-English Golf Coach · First-Timer to Tour.")

    max_level = int(
        st.select_slider(
            "Progression Level",
            options=[0, 1, 2, 3],
            value=0,
            format_func=lambda v: LEVEL_LABELS[v],
            key="lab_level",
            help="Every tab adapts to your level: First-Timer → Breaking 100 → Breaking 90 → Tour.",
        )
    )

    st.divider()
    st.markdown("### 🧬 15-Second Dominance Wiring")
    swing_side = (
        st.segmented_control("Swing Side", ["Right", "Left"], default="Right", key="lab_swing_side")
        or "Right"
    )
    dom_hand = (
        st.segmented_control(
            "Dominant Hand",
            ["Left", "Right", "Ambidextrous"],
            default="Left",
            key="lab_dom_hand",
        )
        or "Left"
    )
    dom_eye = (
        st.segmented_control("Dominant Eye", ["Left", "Right"], default="Left", key="lab_dom_eye")
        or "Left"
    )

    profile = B.classify_dominance(swing_side, dom_hand, dom_eye)
    st.info(
        f"- Grip: {profile.grip_cue}\n- Eye: {profile.eye_head_cue}\n- Putting: {profile.putting_cue}",
        title=profile.archetype,
    )

    is_pro_member = render_sidebar_membership(billing_cfg)

effective_level = max_level
if billing_cfg.enabled and not is_pro_member and max_level >= 2:
    effective_level = 1

st.title("⛳ Swing Lab — Plain-English Golf Coach")
st.caption(
    f"Active Level: **{LEVEL_LABELS[effective_level]}** · {profile.swing_side} Swing · {profile.dominant_hand} Hand · {profile.dominant_eye} Eye"
)

render_checkout_welcome_banner(billing_cfg, is_pro_member=is_pro_member)

if billing_cfg.enabled and not is_pro_member and max_level >= 2:
    render_upgrade_callout(
        billing_cfg,
        reason=f"**{LEVEL_LABELS[max_level]}** is part of **Swing Lab Pro**. Previewing Level 1 until you upgrade or sign in.",
    )

tab_swing, tab_hills, tab_mind, tab_chip, tab_putt = st.tabs(
    [
        "🎯 Full Swing",
        "⛰️ Tricky Lies",
        "🧠 Mind Coach",
        "⛳ Chipping",
        "🕳️ Putting",
    ]
)

with tab_swing:
    render_clean_path_tab(profile, effective_level, billing_cfg=billing_cfg, is_pro_member=is_pro_member)

with tab_hills:
    render_hilly_lies_tab(profile, effective_level)

with tab_mind:
    render_mental_builder_tab(profile, effective_level)

with tab_chip:
    render_chipping_tab(profile, effective_level)

with tab_putt:
    render_putting_tab(profile, effective_level)

st.divider()
st.caption(
    "Swing Lab · Independent AI golf coaching & practice tool (general coaching guidance only). "
    "Subscriptions can be managed or cancelled anytime via the Stripe Billing Portal."
)
