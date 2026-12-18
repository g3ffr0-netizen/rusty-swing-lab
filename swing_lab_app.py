"""Brad's Swing Lab — Beginner to Advanced Golf Studio (Man in Black, Mind Coach, Chipping, Putting & Clean Path Video Tracker)."""
from __future__ import annotations

import streamlit as st

from lab import biometrics as B
from ui.clean_path_ui import render_clean_path_tab
from ui.mental_builder import render_mental_builder_tab
from ui.motion_studio import render_full_swing_tab
from ui.short_game_ui import render_chipping_tab, render_putting_tab

st.set_page_config(
    page_title="Brad's Swing Lab · Beginner to Advanced Golf Studio",
    page_icon="⛳",
    layout="wide",
)

LEVEL_LABELS = {
    0: "Level 0 · First-Timer (Beginner)",
    1: "Level 1 · Foundations",
    2: "Level 2 · X-Force & Whip",
    3: "Level 3 · Tour Post-Up (Advanced)",
}

with st.sidebar:
    st.header("⛳ Brad's Swing Lab")
    st.caption("Mangrove Mountain Pro Training Studio — Beginner to Advanced.")

    max_level = int(
        st.select_slider(
            "Progression Level",
            options=[0, 1, 2, 3],
            value=2,
            format_func=lambda v: LEVEL_LABELS[v],
            key="lab_level",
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

st.title("⛳ Brad's Swing Lab")
st.caption(
    f"Active Profile: **{LEVEL_LABELS[max_level]}** · {profile.swing_side} Swing · {profile.dominant_hand} Hand · {profile.dominant_eye} Eye"
)

tab_swing, tab_mind, tab_chip, tab_putt, tab_video = st.tabs(
    [
        "🕶️ Full Swing & Man in Black",
        "🧠 Mind Coach & Routine Builder",
        "⛳ Chipping Lab",
        "🕳️ Putting Lab",
        "🎥 Clean Path Video Tracker",
    ]
)

with tab_swing:
    render_full_swing_tab(profile, max_level)

with tab_mind:
    render_mental_builder_tab(profile)

with tab_chip:
    render_chipping_tab(profile, max_level)

with tab_putt:
    render_putting_tab(profile, max_level)

with tab_video:
    render_clean_path_tab(profile, max_level)
