"""Instant Plain-English AI Golf Swing Coach + Optional Neon-Tape Clean Path & Swing Wheel Tracker."""
from __future__ import annotations

import os

import cv2
import streamlit as st

from lab import ai_coach as AC
from lab import billing as BL
from lab import biometrics as B
from lab import club_path_tracker as CPT
from lab import swing_locker as SL
from ui.billing_ui import render_upgrade_callout
from ui.mental_builder import render_active_mind_cue
from ui.motion_studio import swing_wheel_xpattern_html

_VIDEO_CHECKLIST = [
    ("1. Grip & 50/50 Setup", "Set your grip once at address; balanced 50/50 athletic posture."),
    ("2. Full Shoulder Turn", "Turn your back to the target instead of lifting your arms straight up."),
    ("3. Smooth Transition", "Shift pressure to your lead foot before unwinding — let the club drop naturally."),
    ("4. Tall Balanced Finish", "Brush turf just ahead of the ball and hold 90% posted on your lead foot."),
]


def _sync_preset_sliders() -> None:
    """Copy the chosen tape preset's HSV thresholds into the calibration sliders."""
    preset_name = st.session_state.get("tape_preset", "Neon Green")
    preset = CPT.TAPE_PRESETS.get(preset_name, CPT.TAPE_PRESETS["Neon Green"])
    st.session_state["hsv_h_range"] = (preset.h_min, preset.h_max)
    st.session_state["hsv_s_range"] = (preset.s_min, preset.s_max)
    st.session_state["hsv_v_range"] = (preset.v_min, preset.v_max)


@st.cache_data(max_entries=4, show_spinner=False)
def _cached_demo_clip(preset_name: str) -> bytes:
    return CPT.generate_demo_swing_video(preset_name)


@st.cache_data(max_entries=6, show_spinner=False)
def _cached_keyframes_and_stats(
    video_bytes: bytes,
) -> tuple[list[bytes], list[float], AC.SwingMotionStats | None]:
    return AC.extract_keyframes_with_stats(video_bytes, num_frames=10)


@st.cache_data(max_entries=6, show_spinner=False)
def _cached_track_video(
    video_bytes: bytes,
    h_range: tuple[int, int],
    s_range: tuple[int, int],
    v_range: tuple[int, int],
    min_area: int,
    wrap_red_tail: bool,
    ribbon_color_name: str,
    thickness: int,
    trail_length: int,
    taper: bool,
    wheel_mode: str,
    hub_x_pct: float,
    hub_y_pct: float,
    radius_pct: float,
    plane_angle_deg: float,
    plane_gap_deg: float,
    swing_side: str,
) -> CPT.TrackingResult:
    cfg = CPT.HSVConfig(
        h_min=h_range[0],
        h_max=h_range[1],
        s_min=s_range[0],
        s_max=s_range[1],
        v_min=v_range[0],
        v_max=v_range[1],
        min_area=min_area,
        wrap_red_tail=wrap_red_tail,
    )
    wheel_cfg = CPT.SwingWheelConfig(
        mode=wheel_mode,
        hub_x_pct=hub_x_pct,
        hub_y_pct=hub_y_pct,
        radius_pct=radius_pct,
        plane_angle_deg=plane_angle_deg,
        plane_gap_deg=plane_gap_deg,
        swing_side=swing_side,
    )
    color_bgr = CPT.RIBBON_COLORS_BGR.get(
        ribbon_color_name, CPT.RIBBON_COLORS_BGR["Broadcast Yellow"]
    )
    return CPT.process_swing_video(
        video_bytes=video_bytes,
        cfg=cfg,
        color_bgr=color_bgr,
        thickness=thickness,
        trail_length=trail_length,
        taper=taper,
        wheel=wheel_cfg,
    )


def render_clean_path_tab(
    profile: B.DominanceProfile,
    max_level: int,
    *,
    billing_cfg: BL.BillingConfig | None = None,
    is_pro_member: bool = True,
) -> None:
    """Render the Instant Plain-English AI Swing Coach hero + optional Neon-Tape Swing Wheel tracker."""
    if "tape_preset" not in st.session_state:
        st.session_state["tape_preset"] = "Neon Green"
        _sync_preset_sliders()
    if "use_demo_clip" not in st.session_state:
        st.session_state["use_demo_clip"] = False
    if "coach_previous_cue" not in st.session_state:
        st.session_state["coach_previous_cue"] = ""
    if "coach_last_review" not in st.session_state:
        st.session_state["coach_last_review"] = ""
    if "coach_last_timestamps" not in st.session_state:
        st.session_state["coach_last_timestamps"] = []
    if "coach_swing_count" not in st.session_state:
        st.session_state["coach_swing_count"] = 0
    if "coach_swing1_frames" not in st.session_state:
        st.session_state["coach_swing1_frames"] = []
    if "coach_swing1_timestamps" not in st.session_state:
        st.session_state["coach_swing1_timestamps"] = []
    if "coach_swing1_labels" not in st.session_state:
        st.session_state["coach_swing1_labels"] = []
    if "coach_swing1_tempo" not in st.session_state:
        st.session_state["coach_swing1_tempo"] = None
    if "coach_swing1_clip" not in st.session_state:
        st.session_state["coach_swing1_clip"] = ""
    if "saved_swings_locker" not in st.session_state:
        st.session_state["saved_swings_locker"] = []

    st.subheader(":material/sports_golf: Instant AI Swing Coach")
    st.caption(
        "Escape the YouTube swing-tip wormhole. Upload one 5-second clip, get 1 plain-English fix + 1 finish feel, "
        "hit 5 balls, and upload Swing #2 to see if it worked. Zero textbook jargon. Zero generic video links."
    )
    render_active_mind_cue("full_swing", profile, max_level)

    # --- HERO SECTION 1: Upload Any Phone Clip + Instant AI Coach ---
    with st.container(border=True):
        q1, q2, q3 = st.columns(3)
        coach_club = q1.selectbox(
            "Club",
            options=list(AC.CLUB_OPTIONS),
            index=2,
            key="coach_club",
            help="Club hit in this clip so the AI coach matches expected swing shape and ball flight.",
        )
        coach_camera = (
            q2.segmented_control(
                "Camera Angle",
                options=list(AC.CAMERA_ANGLE_OPTIONS),
                default="Down-the-Line",
                key="coach_camera",
                help="Down-the-Line checks path & posture; Face-On checks coil, weight shift & low point.",
            )
            or "Down-the-Line"
        )
        coach_miss = q3.selectbox(
            "What's your usual miss?",
            options=list(AC.TYPICAL_MISS_OPTIONS),
            index=len(AC.TYPICAL_MISS_OPTIONS) - 1,
            key="coach_miss",
            help="Pick the miss that ruins your scorecard so the AI coach connects the root cause straight to your ball flight.",
        )

        n1, n2 = st.columns(2)
        coach_body_notes = n1.text_input(
            "Body Notes / Current Focus (optional)",
            placeholder="e.g., stiff back, trying to turn past 90° and just commit to the finish",
            key="coach_body_notes",
            help="Any stiffness or feel you're working on right now.",
        )
        coach_prev_cue = n2.text_input(
            "Compare vs. Previous Cue (Swing #2 Loop)",
            key="coach_previous_cue",
            placeholder="Auto-fills after Swing #1 when you click 'Use this cue for Swing #2'",
            help="Paste or auto-fill your cue from Swing #1 so the AI coach checks if that exact move changed on Swing #2.",
        )

        with st.expander("📱 5-Second Phone Filming Tip", expanded=False):
            st.markdown(
                "- **Camera spot:** Waist height straight behind your hands (**Down-the-Line**) or facing your chest (**Face-On**).\n"
                "- **Clip length:** 5–8 seconds covering one single swing (our motion detector automatically locks onto your swing — no neon tape needed).\n"
                "- **Framing:** Keep your full body, feet, and clubhead inside the frame from address to finish."
            )

        c_up, c_demo = st.columns([3, 1], vertical_alignment="bottom")
        with c_up:
            uploaded_video = st.file_uploader(
                "Upload any 5-second phone swing clip (MP4, MOV, M4V, AVI, WEBM — no tape required)",
                type=["mp4", "mov", "m4v", "avi", "webm"],
                key="swing_video_upload",
            )
        with c_demo:
            if st.button(
                "Load sample swing",
                icon=":material/play_circle:",
                width="stretch",
                key="btn_load_demo",
            ):
                st.session_state["use_demo_clip"] = True

    preset_choice = st.session_state.get("tape_preset", "Neon Green")
    if uploaded_video is not None:
        active_video_bytes: bytes | None = uploaded_video.getvalue()
        active_clip_label = uploaded_video.name
    elif st.session_state["use_demo_clip"]:
        active_video_bytes = _cached_demo_clip(preset_choice)
        active_clip_label = "Sample Swing Clip"
    else:
        active_video_bytes = None
        active_clip_label = ""

    # --- Optional Neon-Tape Clubhead Tracker & Swing Wheel Controls (collapsed by default) ---
    wheel_fit_pct: float | None = None
    wheel_fit_summary = ""
    tracked_frames = 0
    total_frames = 0
    wheel_mode = CPT.WHEEL_MODES[0]
    track_result: CPT.TrackingResult | None = None

    with st.expander("🎯 Optional: Neon-Tape Clubhead Path & Swing Wheel Overlay", expanded=False):
        st.caption(
            "Only needed if you put bright neon tape on your clubhead and want a painted clubhead ribbon + Swing Wheel fit score."
        )
        run_tape_tracker = st.toggle(
            "Enable Neon-Tape Clubhead Ribbon Tracker on this clip",
            value=False,
            key="enable_tape_tracker",
        )
        w1, w2, w3, w4 = st.columns([1.6, 1, 1, 1])
        wheel_mode = (
            w1.selectbox(
                "Swing Wheel Overlay Mode",
                options=list(CPT.WHEEL_MODES),
                index=0,
                key="wheel_mode",
                help="Pick Face-On 360° Wheel for front views, or DTL Single-Plane / Two-Plane Wheel for down-the-line views.",
            )
            or CPT.WHEEL_MODES[0]
        )
        hub_x_pct = float(w2.slider("Wheel Center X (%)", min_value=15, max_value=85, value=48, key="wheel_hub_x"))
        hub_y_pct = float(w3.slider("Wheel Center Y (%)", min_value=15, max_value=75, value=41, key="wheel_hub_y"))
        radius_pct = float(w4.slider("Wheel Size (%)", min_value=20, max_value=65, value=44, key="wheel_radius"))

        plane_angle_deg = 54.0
        plane_gap_deg = 9.0
        if wheel_mode.startswith("DTL"):
            p_col1, p_col2 = st.columns(2)
            plane_angle_deg = float(
                p_col1.slider(
                    "Primary Shaft / Slot Plane Angle (°)",
                    min_value=35,
                    max_value=72,
                    value=54,
                    key="wheel_plane_deg",
                )
            )
            if wheel_mode == "DTL · Two-Plane Slot Wheel":
                plane_gap_deg = float(
                    p_col2.slider(
                        "2-Plane Separation (Upper Backswing vs Lower Slot °)",
                        min_value=4,
                        max_value=18,
                        value=9,
                        key="wheel_plane_gap",
                    )
                )

        s1, s2, s3, s4 = st.columns(4)
        preset_choice = s1.selectbox(
            "Clubhead tape color",
            options=list(CPT.TAPE_PRESETS.keys()),
            key="tape_preset",
            on_change=_sync_preset_sliders,
        )
        active_preset = CPT.TAPE_PRESETS[preset_choice]
        ribbon_color_name = (
            s2.selectbox("Ribbon color", options=list(CPT.RIBBON_COLORS_BGR.keys()), index=0, key="ribbon_color")
            or "Broadcast Yellow"
        )
        ribbon_thickness = s3.slider("Ribbon thickness", min_value=3, max_value=16, value=8, key="ribbon_thickness")
        trail_mode = (
            s4.segmented_control("Trail mode", options=["Full arc", "Comet tail"], default="Full arc", key="trail_mode")
            or "Full arc"
        )

        f1, f2, f3 = st.columns(3)
        h_range: tuple[int, int] = f1.slider("Hue range", min_value=0, max_value=179, key="hsv_h_range")
        s_range: tuple[int, int] = f2.slider("Saturation range", min_value=0, max_value=255, key="hsv_s_range")
        v_range: tuple[int, int] = f3.slider("Brightness range", min_value=0, max_value=255, key="hsv_v_range")
        min_area = st.slider("Minimum marker size (px)", min_value=10, max_value=400, value=25, step=5, key="min_marker_area")
        trail_frames = 28 if trail_mode == "Comet tail" else 0
        taper_ribbon = True

        if run_tape_tracker and active_video_bytes is not None:
            with st.spinner("Aligning Swing Wheel & painting clubhead ribbon..."):
                track_result = _cached_track_video(
                    video_bytes=active_video_bytes,
                    h_range=h_range,
                    s_range=s_range,
                    v_range=v_range,
                    min_area=min_area,
                    wrap_red_tail=active_preset.wrap_red_tail,
                    ribbon_color_name=ribbon_color_name,
                    thickness=ribbon_thickness,
                    trail_length=trail_frames,
                    taper=taper_ribbon,
                    wheel_mode=wheel_mode,
                    hub_x_pct=hub_x_pct,
                    hub_y_pct=hub_y_pct,
                    radius_pct=radius_pct,
                    plane_angle_deg=plane_angle_deg,
                    plane_gap_deg=plane_gap_deg,
                    swing_side=profile.swing_side,
                )
            wheel_fit_pct = track_result.wheel_fit_pct
            wheel_fit_summary = track_result.wheel_fit_summary
            tracked_frames = track_result.detected_frames
            total_frames = track_result.total_frames

            tm1, tm2, tm3 = st.columns(3)
            tm1.metric("Frames Tracked", f"{tracked_frames} / {total_frames}")
            tm2.metric("Tape Lock Rate", f"{(tracked_frames / max(1, total_frames)) * 100.0:.0f}%")
            tm3.metric("On-Wheel / Slot Fit", f"{wheel_fit_pct:.0f}%" if wheel_fit_pct is not None else "Off")
            if track_result.webm_bytes:
                st.video(track_result.webm_bytes, format="video/webm")
            elif track_result.mp4_bytes:
                st.video(track_result.mp4_bytes, format="video/mp4")
            ok_png, png_buf = cv2.imencode(".png", cv2.cvtColor(track_result.composite_rgb, cv2.COLOR_RGB2BGR))
            if ok_png:
                st.download_button(
                    "Download Wheel Arc PNG",
                    data=png_buf.tobytes(),
                    file_name="swing_wheel_arc.png",
                    mime="image/png",
                    key="dl_arc_png",
                )

    # --- HERO SECTION 2: Instant Keyframe Filmstrip, Tempo Stats & AI Coach Review ---
    if active_video_bytes is None:
        st.info(
            "1. Pick your **Club**, **Camera Angle**, and **Usual Miss** above.\n"
            "2. Upload any **5-second phone swing clip** (or click **Load sample swing** to test).\n"
            "3. Tap **Analyze My Swing** for instant plain-English feedback, 1 backswing cue, 1 finish feel, and a 5-ball backyard drill.",
            title="Instant AI Coach — No Waiting, No Neon Tape Needed",
            icon=":material/tips_and_updates:",
        )
    else:
        kf_jpgs, kf_ts, motion_stats = _cached_keyframes_and_stats(active_video_bytes)

        with st.container(border=True):
            st.markdown(f"### 🏌️ Instant AI Coach Review — `{active_clip_label}`")

            # Pure-Python instant motion & tempo readout
            if motion_stats is not None:
                st1, st2, st3, st4 = st.columns(4)
                st1.metric("Clip Length", f"{motion_stats.clip_duration_s:.1f}s")
                st2.metric("Active Swing Window", f"{motion_stats.swing_window_s:.2f}s")
                st3.metric("Peak Motion", f"{motion_stats.peak_motion_s:.2f}s")
                st4.metric(
                    "Est. Tempo (Back:Down)",
                    f"{motion_stats.tempo_ratio:.1f} : 1" if motion_stats.tempo_ratio is not None else "Auto",
                    help="Tour average full-swing tempo is ~3.0 : 1 (smooth backswing, crisp unwind).",
                )

            # 4-phase keyframe strip (or Side-by-Side Swing #1 vs Swing #2 comparison!)
            cur_phase_jpgs, cur_phase_ts, cur_phase_lbls = AC.select_phase_frames(kf_jpgs, kf_ts)
            s1_jpgs: list[bytes] = st.session_state.get("coach_swing1_frames") or []
            s1_ts: list[float] = st.session_state.get("coach_swing1_timestamps") or []
            s1_lbls: list[str] = st.session_state.get("coach_swing1_labels") or []

            if s1_jpgs and cur_phase_jpgs:
                hdr_c1, hdr_c2 = st.columns([3, 1], vertical_alignment="center")
                s1_tempo = st.session_state.get("coach_swing1_tempo")
                s1_tempo_str = f" · Tempo {s1_tempo:.1f}:1" if s1_tempo is not None else ""
                hdr_c1.markdown(
                    f"#### 🆚 Side-by-Side: Swing #1 (`{st.session_state.get('coach_swing1_clip') or 'Before'}`{s1_tempo_str}) vs. Swing #2 (`{active_clip_label}`)"
                )
                if hdr_c2.button("🧹 Clear Swing #1", width="stretch", key="btn_clear_swing1"):
                    st.session_state["coach_swing1_frames"] = []
                    st.session_state["coach_swing1_timestamps"] = []
                    st.session_state["coach_swing1_labels"] = []
                    st.session_state["coach_swing1_tempo"] = None
                    st.session_state["coach_swing1_clip"] = ""
                    st.rerun()

                st.caption("**Swing #1 (Before)**")
                r1_cols = st.columns(len(s1_jpgs))
                for col, img_b, ts_v, lbl in zip(r1_cols, s1_jpgs, s1_ts, s1_lbls):
                    col.image(img_b, caption=f"{lbl} ({ts_v:.2f}s)", width="stretch")

                st.caption("**Swing #2 (Current Clip)**")
                r2_cols = st.columns(len(cur_phase_jpgs))
                for col, img_b, ts_v, lbl in zip(r2_cols, cur_phase_jpgs, cur_phase_ts, cur_phase_lbls):
                    col.image(img_b, caption=f"{lbl} ({ts_v:.2f}s)", width="stretch")
            elif cur_phase_jpgs:
                strip_cols = st.columns(len(cur_phase_jpgs))
                for col, img_b, ts_v, lbl in zip(strip_cols, cur_phase_jpgs, cur_phase_ts, cur_phase_lbls):
                    col.image(img_b, caption=f"{lbl} ({ts_v:.2f}s)", width="stretch")

            coach_ctx = AC.SwingContext(
                club=coach_club,
                camera_angle=coach_camera,
                typical_miss=coach_miss,
                body_notes=coach_body_notes,
                previous_cue=coach_prev_cue,
                swing_side=profile.swing_side,
                dominant_hand=profile.dominant_hand,
                dominant_eye=profile.dominant_eye,
                archetype=profile.archetype,
                wheel_mode=wheel_mode if track_result is not None else "",
                wheel_fit_pct=wheel_fit_pct,
                wheel_fit_summary=wheel_fit_summary,
                tracked_frames=tracked_frames,
                total_frames=total_frames,
                tempo_ratio=motion_stats.tempo_ratio if motion_stats is not None else None,
                swing_window_s=motion_stats.swing_window_s if motion_stats is not None else None,
            )

            api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
            if not api_key:
                try:
                    api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
                except Exception:
                    api_key = ""

            a1, a2 = st.columns([2.2, 1.3], vertical_alignment="center")
            primary_btn_label = (
                "⚡ Check Swing #2 Against This Cue"
                if coach_prev_cue.strip()
                else "⚡ Analyze My Swing"
            )
            run_coach_btn = a1.button(
                primary_btn_label,
                type="primary",
                width="stretch",
                key="btn_run_ai_coach",
            )
            if st.session_state["coach_last_review"]:
                extracted_cue = AC.extract_cues_from_review(st.session_state["coach_last_review"])
                if a2.button(
                    "🔁 Use this cue for Swing #2",
                    width="stretch",
                    key="btn_use_cue_swing2",
                    help="Saves Swing #1's key frames + cue so you can hit 5 balls, upload Swing #2, and compare side-by-side.",
                ):
                    st.session_state["coach_previous_cue"] = extracted_cue
                    st.session_state["coach_swing1_frames"] = cur_phase_jpgs
                    st.session_state["coach_swing1_timestamps"] = cur_phase_ts
                    st.session_state["coach_swing1_labels"] = cur_phase_lbls
                    st.session_state["coach_swing1_tempo"] = (
                        motion_stats.tempo_ratio if motion_stats is not None else None
                    )
                    st.session_state["coach_swing1_clip"] = active_clip_label
                    st.rerun()

            if run_coach_btn:
                allowed, block_msg = BL.can_run_ai_review(
                    billing_enabled=bool(billing_cfg and billing_cfg.enabled),
                    is_pro=is_pro_member,
                    reviews_used=int(st.session_state.get("coach_swing_count", 0)),
                    free_limit=billing_cfg.free_ai_reviews if billing_cfg else BL.DEFAULT_FREE_AI_REVIEWS,
                    pro_cap=billing_cfg.pro_session_cap if billing_cfg else BL.DEFAULT_PRO_SESSION_CAP,
                )
                if not allowed:
                    if billing_cfg and billing_cfg.enabled and not is_pro_member:
                        render_upgrade_callout(billing_cfg, reason=block_msg)
                    else:
                        st.warning(block_msg)
                elif not api_key:
                    st.warning(
                        "Set `GEMINI_API_KEY` in your environment (`$env:GEMINI_API_KEY='...'`) "
                        "or `.streamlit/secrets.toml` to run live AI video coaching."
                    )
                else:
                    # Pass Swing #1 Top & Impact frames when comparing Swing #2 visually
                    prev_compare_imgs = [s1_jpgs[1], s1_jpgs[2]] if len(s1_jpgs) >= 3 else []
                    with st.spinner("Locking onto your active swing frames & building your 5-ball fix..."):
                        try:
                            review_md, ts_list = AC.analyze_swing_with_gemini(
                                active_video_bytes,
                                coach_ctx,
                                api_key=api_key,
                                prev_frames_jpg=prev_compare_imgs,
                            )
                            st.session_state["coach_last_review"] = review_md
                            st.session_state["coach_last_timestamps"] = ts_list
                            st.session_state["coach_swing_count"] = int(st.session_state["coach_swing_count"]) + 1
                            auto_entry = SL.build_swing_entry(
                                clip_name=active_clip_label,
                                club=coach_club,
                                camera_angle=coach_camera,
                                typical_miss=coach_miss,
                                review_md=review_md,
                                cue_summary=AC.extract_cues_from_review(review_md),
                                tempo_ratio=motion_stats.tempo_ratio if motion_stats is not None else None,
                                swing_window_s=motion_stats.swing_window_s if motion_stats is not None else None,
                                phase_jpgs=cur_phase_jpgs,
                                phase_timestamps=cur_phase_ts,
                                phase_labels=cur_phase_lbls,
                            )
                            st.session_state["saved_swings_locker"] = SL.append_saved_swing(
                                st.session_state["saved_swings_locker"],
                                auto_entry,
                            )
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Coach review failed: {exc}")

            if st.session_state["coach_last_review"]:
                swing_num = max(1, int(st.session_state["coach_swing_count"]))
                ts_vals = st.session_state.get("coach_last_timestamps") or []
                ts_note = f" · Frames: {', '.join(f'{t:.2f}s' for t in ts_vals)}" if ts_vals else ""
                st.caption(
                    f"**Swing #{swing_num}** · {coach_club} · {coach_camera} · Miss: {coach_miss}{ts_note}"
                )
                sections = AC.parse_coach_sections(st.session_state["coach_last_review"])
                for idx_s, (heading, body) in enumerate(sections):
                    if idx_s == 1:
                        st.success(f"**{heading}**\n\n{body}")
                    elif idx_s in (2, 3):
                        st.info(f"**{heading}**\n\n{body}")
                    else:
                        with st.container(border=True):
                            st.markdown(f"**{heading}**")
                            st.markdown(body)

                dl_c1, dl_c2 = st.columns(2)
                dl_c1.download_button(
                    "📥 Download Range Practice Card (.txt)",
                    data=st.session_state["coach_last_review"].encode("utf-8"),
                    file_name=f"swing_lab_review_swing{swing_num}.txt",
                    mime="text/plain",
                    width="stretch",
                    key="dl_ai_practice_card",
                )
                dl_c2.download_button(
                    "💾 Save Swing Journal (.json)",
                    data=SL.export_journal_json(st.session_state["saved_swings_locker"]).encode("utf-8"),
                    file_name="swing_lab_saved_swings.json",
                    mime="application/json",
                    width="stretch",
                    key="dl_saved_swings_inline",
                )
            else:
                st.caption(
                    "Tap **Analyze My Swing** above for 1 root cause, 1 backswing cue, 1 finish feel, and a 5-ball drill (under 280 words, zero jargon)."
                )

    # --- SECTION 2B: My Saved Swings Locker (History + Portable iPhone Files Backup/Restore) ---
    locker_items: list[dict] = st.session_state.get("saved_swings_locker") or []
    with st.expander(f"🗂️ My Saved Swings Locker ({len(locker_items)} saved)", expanded=False):
        st.caption(
            "Every AI swing review saves automatically here with your 4-phase keyframe strip and tempo. "
            "Export your `.json` journal to iPhone Files / Downloads anytime and restore it on your next range session to track progress."
        )
        lk_c1, lk_c2 = st.columns([1.2, 1.8], vertical_alignment="bottom")
        with lk_c1:
            if locker_items:
                st.download_button(
                    "📥 Export All Saved Swings (.json)",
                    data=SL.export_journal_json(locker_items).encode("utf-8"),
                    file_name="swing_lab_saved_swings.json",
                    mime="application/json",
                    width="stretch",
                    key="dl_locker_export",
                )
            else:
                st.info("Analyze a swing above or restore a `.json` journal to fill your locker.")
        with lk_c2:
            up_journal = st.file_uploader(
                "Restore Saved Swings Journal (.json)",
                type=["json"],
                key="upload_swing_journal",
            )
            if up_journal is not None:
                try:
                    restored = SL.import_journal_json(up_journal.getvalue().decode("utf-8"))
                    if st.button(
                        f"Load {len(restored)} saved swing(s) into Locker",
                        type="primary",
                        width="stretch",
                        key="btn_apply_journal",
                    ):
                        merged = list(locker_items)
                        for item in reversed(restored):
                            merged = SL.append_saved_swing(merged, item)
                        st.session_state["saved_swings_locker"] = merged
                        st.toast(f"Restored {len(restored)} saved swing(s)!")
                        st.rerun()
                except Exception as exc:
                    st.error(f"Could not read Swing Lab journal: {exc}")

        for idx_l, item in enumerate(locker_items):
            tempo_lbl = f" · Tempo {item['tempo_ratio']:.1f}:1" if item.get("tempo_ratio") is not None else ""
            with st.container(border=True):
                h1, h2 = st.columns([2.6, 1.4], vertical_alignment="center")
                h1.markdown(
                    f"**{item['club']}** ({item['camera_angle']}{tempo_lbl}) — `{item['clip_name']}`  \n"
                    f"*{item['saved_at']}*"
                )
                if h2.button(
                    "🆚 Compare as Swing #1",
                    width="stretch",
                    key=f"btn_cmp_saved_{idx_l}",
                    help="Loads this saved swing's 4-phase strip & cue as Swing #1 (Before) so you can compare your next clip against it.",
                ):
                    p_jpgs, p_ts, p_lbls = SL.entry_phase_bytes(item)
                    st.session_state["coach_swing1_frames"] = p_jpgs
                    st.session_state["coach_swing1_timestamps"] = p_ts
                    st.session_state["coach_swing1_labels"] = p_lbls
                    st.session_state["coach_swing1_tempo"] = item.get("tempo_ratio")
                    st.session_state["coach_swing1_clip"] = f"{item['club']} ({item['saved_at']})"
                    if item.get("cue_summary"):
                        st.session_state["coach_previous_cue"] = item["cue_summary"]
                    st.toast("Loaded saved swing as Swing #1 (Before)!")
                    st.rerun()

                p_jpgs, p_ts, p_lbls = SL.entry_phase_bytes(item)
                if p_jpgs:
                    t_cols = st.columns(len(p_jpgs))
                    for tc, jb, tv, lb in zip(t_cols, p_jpgs, p_ts, p_lbls):
                        tc.image(jb, caption=f"{lb} ({tv:.2f}s)", width="stretch")
                if item.get("cue_summary"):
                    st.caption(f"**Saved Cue:** {item['cue_summary']}")
                if item.get("review_md"):
                    with st.expander("View saved AI coaching notes", expanded=False):
                        st.markdown(item["review_md"])

    # --- SECTION 3: Visual Swing Wheel Reference, Feel Cues & 4-Point Self-Check ---
    unlocked = B.get_lessons_by_level(max_level=int(max_level), include_beginner=True)
    with st.expander(f"📚 Unlocked Feel Cues & Dominance Wiring (Level 0 → Level {int(max_level)})", expanded=False):
        st.success(
            f"*{profile.pro_summary}*  \n"
            f"**Grip:** {profile.grip_cue} · **Eye:** {profile.eye_head_cue} · **Ground:** {profile.footwork_cue}",
            title=f"Your Wiring Match: {profile.archetype}",
        )
        for lesson in unlocked:
            st.markdown(f"- **{lesson.title}** (`{lesson.level_label}`) — *{lesson.feel_overlay}*: {lesson.key_motion}")

        st.markdown("#### :material/adjust: Interactive Swing Wheel & X-Pattern Foot Pressure Reference")
        st.iframe(
            swing_wheel_xpattern_html(profile.swing_side, profile.dominant_eye, profile.dominant_hand),
            height=385,
            alt="Interactive 360-degree Swing Wheel, 1-Plane vs 2-Plane slot diagram, and live overhead X-Pattern foot pressure visualizer",
        )

    with st.expander("✅ Quick 4-Point Backyard Self-Check", expanded=False):
        c1, c2 = st.columns(2)
        for idx, (title, detail) in enumerate(_VIDEO_CHECKLIST):
            target_col = c1 if idx % 2 == 0 else c2
            with target_col:
                st.checkbox(f"**{title}** — {detail}", key=f"vid_chk_{idx}")
