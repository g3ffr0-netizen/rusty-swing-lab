"""Chipping Lab & Putting Lab UI Tabs (Beginner Level 0 -> Advanced Level 3)."""
from __future__ import annotations

import streamlit as st

from lab import biometrics as B
from lab import short_game as SG
from ui.mental_builder import render_active_mind_cue


def _render_lesson_cards(lessons: list[SG.ShortGameLesson]) -> None:
    for lesson in lessons:
        with st.container(border=True):
            st.markdown(f"**{lesson.title}** · `{lesson.level_label}`")
            st.markdown(f"**Feel:** `{lesson.feel_cue}`")
            st.markdown(f"- **Setup:** {lesson.setup_focus}")
            st.markdown(f"- **Drill:** {lesson.drill}")
            st.caption(f"Target: {lesson.target_benchmark}")


def render_chipping_tab(profile: B.DominanceProfile, max_level: int) -> None:
    """Render Beginner -> Advanced Chipping Lab, Rule of 12 Club Picker & 10-Ball Challenge."""
    st.subheader("⛳ Chipping Lab (Beginner → Advanced)")
    st.caption("Lock your low point first, then let loft and the Rule of 12 control the roll-out.")
    render_active_mind_cue("chipping", profile, max_level)

    with st.container(border=True):
        st.success(
            f"**Your Chipping Setup ({profile.swing_side} Swing · {profile.dominant_eye} Eye Dominant):** "
            f"Park 70% weight on your lead foot, {profile.grip_cue.lower()}, and lock your **{profile.dominant_eye} eye** 1 inch in front of the ball."
        )

    unlocked = SG.get_chipping_lessons(int(max_level))
    st.markdown(f"### 1. Chipping Progression (Level 0 → Level {int(max_level)})")
    _render_lesson_cards(unlocked)

    with st.container(border=True):
        st.markdown("### 2. Rule of 12 Bump-and-Run Club Picker")
        c1, c2, c3 = st.columns(3)
        carry_paces = c1.slider("Carry to Landing Spot (paces)", min_value=1, max_value=15, value=3, key="chip_carry")
        roll_paces = c2.slider("Roll Needed After Bounce (paces)", min_value=1, max_value=30, value=9, key="chip_roll")
        slope = c3.segmented_control("Green Slope", ["Flat", "Uphill", "Downhill"], default="Flat", key="chip_slope")
        rec = SG.rule_of_12_club(carry_paces, roll_paces, slope or "Flat")

        m1, m2, m3 = st.columns(3)
        m1.metric("Recommended Club", str(rec["club"]), f"Base Ratio {rec['base_ratio']}", delta_color="off")
        m2.metric("Landing Target", f"{rec['carry_paces']} paces", f"Slope: {rec['slope']}", delta_color="off")
        m3.metric("Expected Roll-Out", f"~{rec['expected_roll_paces']} paces", delta_color="off")
        st.info(str(rec["cue"]))

    st.session_state.setdefault("chip_challenge_results", [])
    results: list[str] = st.session_state["chip_challenge_results"]

    with st.container(border=True):
        st.markdown("### 3. 10-Ball Up-and-Down Challenge Logger")
        b1, b2, b3, b4 = st.columns(4)
        if b1.button("🎯 Inside 6 ft", type="primary", width="stretch", key="chip_log_in6"):
            results.append("Inside 6 ft")
        if b2.button("🟢 On Green", width="stretch", key="chip_log_green"):
            results.append("On Green")
        if b3.button("🔴 Missed Green", width="stretch", key="chip_log_miss"):
            results.append("Missed Green")
        if b4.button("🧹 Reset Balls", width="stretch", key="chip_log_reset"):
            results.clear()

        summary = SG.summarize_chipping_session(results)
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Balls Hit", f"{summary['balls']}/10", delta_color="off")
        s2.metric("Inside 6 ft %", f"{summary['up_down_pct']:.0f}%", f"{summary['inside_6ft']} close", delta_color="off")
        s3.metric("Green Hit %", f"{summary['green_pct']:.0f}%", f"{summary['missed_green']} missed", delta_color="off")
        s4.metric("Session Grade", str(summary["grade"]), delta_color="off")


def render_putting_tab(profile: B.DominanceProfile, max_level: int) -> None:
    """Render Beginner -> Advanced Putting Lab & Putting Gate / Lag Tracker."""
    st.subheader("🕳️ Putting Lab (Beginner → Advanced)")
    st.caption("Start the ball on line with your dominant eye, control pace from 30 ft, and close out 4-footers under pressure.")
    render_active_mind_cue("putting", profile, max_level)

    with st.container(border=True):
        st.success(
            f"**Your Putting Alignment ({profile.dominant_eye} Eye Dominant):** "
            f"{profile.putting_cue} — aim the putter face first, then settle your feet parallel."
        )

    unlocked = SG.get_putting_lessons(int(max_level))
    st.markdown(f"### 1. Putting Progression (Level 0 → Level {int(max_level)})")
    _render_lesson_cards(unlocked)

    st.session_state.setdefault("putt_tracker", {})
    tracker: dict[str, dict[str, int]] = st.session_state["putt_tracker"]

    with st.container(border=True):
        st.markdown("### 2. Putting Gate & Lag Practice Tracker")
        dist = st.segmented_control(
            "Practice Distance",
            ["3 ft Gate", "6 ft", "9 ft", "Lag 20–40 ft (3-ft circle)"],
            default="3 ft Gate",
            key="putt_dist",
        ) or "3 ft Gate"
        bucket = tracker.setdefault(dist, {"made": 0, "attempts": 0})

        p1, p2, p3 = st.columns(3)
        if p1.button("✅ Made / Inside Circle", type="primary", width="stretch", key="putt_btn_made"):
            bucket["made"] += 1
            bucket["attempts"] += 1
        if p2.button("❌ Missed / Outside", width="stretch", key="putt_btn_miss"):
            bucket["attempts"] += 1
        if p3.button("🧹 Reset Distance", width="stretch", key="putt_btn_reset"):
            bucket["made"] = 0
            bucket["attempts"] = 0

        stats = SG.summarize_putting_session(bucket["made"], bucket["attempts"])
        m1, m2, m3 = st.columns(3)
        m1.metric(f"{dist} Make / Save %", f"{stats['make_pct']:.0f}%", f"{stats['made']}/{stats['attempts']}", delta_color="off")
        m2.metric("Attempts", str(stats["attempts"]), delta_color="off")
        m3.metric("Putting Grade", str(stats["grade"]), delta_color="off")
