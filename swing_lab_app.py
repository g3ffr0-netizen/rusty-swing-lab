"""Swing Lab — Plain-English Golf Coach (First-Timer to Tour across 5 Unified Labs)."""
from __future__ import annotations

import streamlit as st

from lab import biometrics as B
from ui.clean_path_ui import render_clean_path_tab
from ui.hilly_lies_ui import render_hilly_lies_tab
from ui.mental_builder import render_mental_builder_tab
from ui.short_game_ui import render_chipping_tab, render_putting_tab

st.set_page_config(
    page_title="Swing Lab — Plain-English Golf Coach · First-Timer to Tour",
    page_icon="⛳",
    layout="wide",
)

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

st.title("⛳ Swing Lab — Plain-English Golf Coach")
st.caption(
    f"Active Level: **{LEVEL_LABELS[max_level]}** · {profile.swing_side} Swing · {profile.dominant_hand} Hand · {profile.dominant_eye} Eye"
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
    render_clean_path_tab(profile, max_level)

with tab_hills:
    render_hilly_lies_tab(profile, max_level)

with tab_mind:
    render_mental_builder_tab(profile, max_level)

with tab_chip:
    render_chipping_tab(profile, max_level)

with tab_putt:
    render_putting_tab(profile, max_level)
