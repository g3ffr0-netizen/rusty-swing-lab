"""Unified Full Swing Wheel (1-Plane & 2-Plane), X-Pattern Ground Pressure & Clean Path Clubhead Ribbon Tracker."""
from __future__ import annotations

import os

import cv2
import streamlit as st

from lab import ai_coach as AC
from lab import biometrics as B
from lab import club_path_tracker as CPT
from ui.motion_studio import swing_wheel_xpattern_html

_VIDEO_CHECKLIST = [
    ("1. Grip & 50/50 Setup", "Set your grip once at address; balanced 50/50 athletic posture."),
    ("2. Wide Wheel Takeaway", "Keep the yellow clubhead ribbon riding wide along the Swing Wheel rim."),
    ("3. On-Plane Slot & X-Fire", "Stay on your 1-Plane rail or drop clean into the 2-Plane green slot as you stamp your lead heel."),
    ("4. Low-Point Ahead & Tall Finish", "Brush turf just ahead of the ball and hold 90% posted on your lead foot."),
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


def render_clean_path_tab(profile: B.DominanceProfile, max_level: int) -> None:
    """Render the unified Full Swing Wheel, X-Pattern Ground Pressure, and Clean Path Video Tracker."""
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

    st.subheader(":material/sports_golf: Plain-English Swing Coach & Clean Path Tracker")
    st.caption(
        "Escape the YouTube swing-tip wormhole. Upload one 5-second clip, get 1 plain-English fix + 1 finish feel, "
        "hit 5 balls, and upload Swing #2 to see if it worked. Zero textbook jargon. Zero generic video links."
    )

    # --- SECTION 1: Dominance Wiring + Visual Swing Wheel & X-Pattern Guide ---
    with st.container(border=True):
        st.success(
            f"*{profile.pro_summary}*  \n"
            f"**Grip:** {profile.grip_cue} · **Eye:** {profile.eye_head_cue} · **Ground:** {profile.footwork_cue}",
            title=f"Your Wiring Match: {profile.archetype}",
        )
        with st.expander("👁️ 10-Second Thumb Eye-Dominance Test"):
            st.markdown(
                "1. Hold your thumb up over a distant sign or tree with **both eyes open**.\n"
                "2. Close one eye at a time.\n"
                "3. Whichever eye keeps your thumb **dead still on the target** is your **Dominant Eye** "
                "(Jack Nicklaus & Tiger Woods are both Left-Eye dominant swinging Right-handed!)."
            )

        st.markdown("#### :material/adjust: Interactive Swing Wheel (1-Plane vs 2-Plane) & X-Pattern Foot Pressure")
        st.iframe(
            swing_wheel_xpattern_html(profile.swing_side, profile.dominant_eye, profile.dominant_hand),
            height=385,
            alt="Interactive 360-degree Swing Wheel, 1-Plane vs 2-Plane slot diagram, and live overhead X-Pattern foot pressure visualizer",
        )

    # --- SECTION 2: Unified Clean Path Video Tracker + Alignable Swing Wheel Overlay ---
    st.markdown("### :material/videocam: Align Swing Wheel to Your Swing Video & Plain-English AI Coach")
    with st.container(border=True):
        # 4 Quick Context Inputs right above the video uploader
        st.markdown("#### 🎯 Quick Swing Context (Feeds Your Plain-English AI Coach)")
        q1, q2, q3 = st.columns(3)
        coach_club = q1.selectbox(
            "Club",
            options=list(AC.CLUB_OPTIONS),
            index=2,
            key="coach_club",
            help="Club hit in this clip so the coach matches expected swing shape and ball flight.",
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
            help="Pick the miss that ruins your scorecard so the coach connects the root cause straight to your ball flight.",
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
            help="Paste or auto-fill your cue from Swing #1 so the coach checks if that exact move changed on Swing #2.",
        )

        with st.expander("📱 5-Second Phone Filming Tip", expanded=False):
            st.markdown(
                "- **Camera spot:** Waist height straight behind your hands (**Down-the-Line**) or facing your chest (**Face-On**).\n"
                "- **Clip length:** 5–8 seconds covering one single swing (our motion detector automatically locks onto your swing).\n"
                "- **Framing:** Keep your full body, feet, and clubhead inside the frame from address to finish."
            )

        st.divider()
        c_up, c_demo = st.columns([3, 1], vertical_alignment="bottom")
        with c_up:
            uploaded_video = st.file_uploader(
                "Upload swing video with Neon Tape on clubhead (MP4, MOV, M4V, AVI, WEBM)",
                type=["mp4", "mov", "m4v", "avi", "webm"],
                key="swing_video_upload",
            )
        with c_demo:
            if st.button(
                "Load sample neon-tape swing",
                icon=":material/play_circle:",
                width="stretch",
                key="btn_load_demo",
            ):
                st.session_state["use_demo_clip"] = True

        # Row 1: Wheel Overlay Mode & Alignment Controls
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
        hub_x_pct = float(
            w2.slider("Wheel Center X (%)", min_value=15, max_value=85, value=48, key="wheel_hub_x")
        )
        hub_y_pct = float(
            w3.slider("Wheel Center Y (%)", min_value=15, max_value=75, value=41, key="wheel_hub_y")
        )
        radius_pct = float(
            w4.slider("Wheel Size (%)", min_value=20, max_value=65, value=44, key="wheel_radius")
        )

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
                    help="Tilt the green plane rail until it matches your clubshaft angle at address.",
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
                        help="Angle gap between your blue Shoulder Backswing Plane and green Downswing Slot.",
                    )
                )

        # Row 2: Tape Preset & Ribbon Style
        s1, s2, s3, s4 = st.columns(4)
        preset_choice = s1.selectbox(
            "Clubhead tape color",
            options=list(CPT.TAPE_PRESETS.keys()),
            key="tape_preset",
            on_change=_sync_preset_sliders,
        )
        active_preset = CPT.TAPE_PRESETS[preset_choice]

        ribbon_color_name = (
            s2.selectbox(
                "Ribbon color",
                options=list(CPT.RIBBON_COLORS_BGR.keys()),
                index=0,
                key="ribbon_color",
            )
            or "Broadcast Yellow"
        )
        ribbon_thickness = s3.slider(
            "Ribbon thickness",
            min_value=3,
            max_value=16,
            value=8,
            key="ribbon_thickness",
        )
        trail_mode = (
            s4.segmented_control(
                "Trail mode",
                options=["Full arc", "Comet tail"],
                default="Full arc",
                key="trail_mode",
            )
            or "Full arc"
        )

        with st.expander(":material/tune: Fine-Tune Tape Color (HSV Sliders & Style)", expanded=False):
            f1, f2, f3 = st.columns(3)
            h_range: tuple[int, int] = f1.slider(
                "Hue range (color)",
                min_value=0,
                max_value=179,
                key="hsv_h_range",
            )
            s_range: tuple[int, int] = f2.slider(
                "Saturation range (vividness)",
                min_value=0,
                max_value=255,
                key="hsv_s_range",
            )
            v_range: tuple[int, int] = f3.slider(
                "Brightness range (value)",
                min_value=0,
                max_value=255,
                key="hsv_v_range",
            )
            f4, f5, f6 = st.columns(3)
            min_area = f4.slider(
                "Minimum marker size (px)",
                min_value=10,
                max_value=400,
                value=25,
                step=5,
                key="min_marker_area",
            )
            trail_frames = 0
            if trail_mode == "Comet tail":
                trail_frames = f5.slider(
                    "Comet tail length (frames)",
                    min_value=8,
                    max_value=90,
                    value=28,
                    key="comet_tail_frames",
                )
            taper_ribbon = f6.toggle("Taper ribbon tail", value=True, key="taper_ribbon")

    if uploaded_video is not None:
        active_video_bytes: bytes | None = uploaded_video.getvalue()
        active_clip_label = uploaded_video.name
    elif st.session_state["use_demo_clip"]:
        active_video_bytes = _cached_demo_clip(preset_choice)
        active_clip_label = f"Sample Swing ({preset_choice} Tape)"
    else:
        active_video_bytes = None
        active_clip_label = ""

    if active_video_bytes is None:
        st.info(
            "1. Stick a small piece of **Neon Green, Neon Orange, or Hot Pink tape** on the clubhead.\n"
            "2. Upload a **Face-On** clip (use **360° Swing Wheel**) or **Down-the-Line** clip (use **Single-Plane** or **Two-Plane Slot Wheel**), or click **Load sample neon-tape swing**.\n"
            "3. Move the **Wheel Center X / Y & Size** sliders so the green Swing Wheel sits right on your swing hub and ball — your yellow ribbon shows instantly if you're on-plane!",
            title="How to align the Swing Wheel with your Pro",
            icon=":material/tips_and_updates:",
        )
    else:
        active_cfg = CPT.HSVConfig(
            h_min=h_range[0],
            h_max=h_range[1],
            s_min=s_range[0],
            s_max=s_range[1],
            v_min=v_range[0],
            v_max=v_range[1],
            min_area=min_area,
            wrap_red_tail=active_preset.wrap_red_tail,
        )
        active_wheel = CPT.SwingWheelConfig(
            mode=wheel_mode,
            hub_x_pct=hub_x_pct,
            hub_y_pct=hub_y_pct,
            radius_pct=radius_pct,
            plane_angle_deg=plane_angle_deg,
            plane_gap_deg=plane_gap_deg,
            swing_side=profile.swing_side,
        )
        active_bgr = CPT.RIBBON_COLORS_BGR[ribbon_color_name]

        with st.expander(":material/palette: Fast Wheel Alignment & Tape Color Mask Preview", expanded=False):
            scrub_pct = st.slider(
                "Scrub frame to line up Swing Wheel & check tape lock (%)",
                min_value=0,
                max_value=100,
                value=0,
                key="calib_scrub_pct",
            )
            preview_rgb, mask_rgb, locked_pt = CPT.extract_preview_frame(
                active_video_bytes,
                frame_ratio=scrub_pct / 100.0,
                cfg=active_cfg,
                color_bgr=active_bgr,
                wheel=active_wheel,
            )
            cal1, cal2 = st.columns(2)
            lock_caption = (
                f"Wheel Preview · Tape locked at ({locked_pt[0]}, {locked_pt[1]})"
                if locked_pt is not None
                else "No tape marker detected on this frame — widen Hue/Saturation/Brightness sliders"
            )
            cal1.image(
                preview_rgb,
                caption=lock_caption,
                alt="Calibration video frame with aligned Swing Wheel and detected clubhead tape circle",
                width="stretch",
            )
            cal2.image(
                mask_rgb,
                caption="HSV Isolation Mask (only the clubhead tape should appear white)",
                alt="Binary HSV threshold mask isolating the bright clubhead tape",
                width="stretch",
            )

        with st.spinner("Aligning Swing Wheel & painting smooth clubhead path ribbon..."):
            result = _cached_track_video(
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

        lock_rate = (result.detected_frames / max(1, result.total_frames)) * 100.0
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Clip analyzed", active_clip_label)
        m2.metric("Frames tracked", f"{result.detected_frames} / {result.total_frames}")
        m3.metric("Tape lock rate", f"{lock_rate:.0f}%")
        m4.metric(
            "On-Wheel / Slot Fit",
            f"{result.wheel_fit_pct:.0f}%" if result.wheel_fit_pct is not None else "Off",
        )
        if result.wheel_fit_summary:
            st.caption(f"🎯 **Wheel Feedback:** {result.wheel_fit_summary}")

        if result.detected_frames < 3:
            st.warning(
                "Very few frames matched the current tape color settings. Open **Fine-Tune Tape Color** and **Fast Wheel Alignment & Tape Color Mask Preview** above to widen the Hue, Saturation, or Brightness sliders.",
                title="Low marker lock detected",
                icon=":material/warning:",
            )

        vid_col, img_col = st.columns([3, 2])
        with vid_col:
            st.markdown("#### :material/movie: Swing Wheel + Clean Path Video")
            if result.webm_bytes:
                st.video(
                    result.webm_bytes,
                    format="video/webm",
                    alt="Golf swing video with aligned Swing Wheel and colored ribbon tracing the clubhead path",
                )
            elif result.mp4_bytes:
                st.video(
                    result.mp4_bytes,
                    format="video/mp4",
                    alt="Golf swing video with aligned Swing Wheel and colored ribbon tracing the clubhead path",
                )

        with img_col:
            st.markdown("#### :material/timeline: Full Wheel & Swing Arc Snapshot")
            st.image(
                result.composite_rgb,
                caption="Complete clubhead ribbon overlaid against your aligned Swing Wheel / Plane Slot",
                alt="Final swing frame displaying the Swing Wheel guide and full continuous clubhead path arc",
                width="stretch",
            )
            ok_png, png_buf = cv2.imencode(
                ".png", cv2.cvtColor(result.composite_rgb, cv2.COLOR_RGB2BGR)
            )
            dl1, dl2 = st.columns(2)
            if result.mp4_bytes:
                dl1.download_button(
                    "Download MP4 video",
                    data=result.mp4_bytes,
                    file_name="swing_wheel_clean_path.mp4",
                    mime="video/mp4",
                    icon=":material/download:",
                    width="stretch",
                    key="dl_tracked_mp4",
                )
            if ok_png:
                dl2.download_button(
                    "Download Wheel PNG",
                    data=png_buf.tobytes(),
                    file_name="swing_wheel_arc.png",
                    mime="image/png",
                    icon=":material/image:",
                    width="stretch",
                    key="dl_arc_png",
                )

        # --- Plain-English AI Golf Coach Review Card (Mobile-Ready 5 Sections + Swing #2 Loop) ---
        st.markdown("### 🏌️ Plain-English AI Coach Review")
        with st.container(border=True):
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
                wheel_mode=wheel_mode,
                wheel_fit_pct=result.wheel_fit_pct,
                wheel_fit_summary=result.wheel_fit_summary,
                tracked_frames=result.detected_frames,
                total_frames=result.total_frames,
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
                    help="Pre-fills 'Compare vs. Previous Cue' above so you can hit 5 balls and upload Swing #2.",
                ):
                    st.session_state["coach_previous_cue"] = extracted_cue
                    st.rerun()

            if run_coach_btn:
                if not api_key:
                    st.warning(
                        "Set `GEMINI_API_KEY` in your PowerShell environment (`$env:GEMINI_API_KEY='...'`) "
                        "or `.streamlit/secrets.toml` to run live AI video coaching."
                    )
                else:
                    with st.spinner("Extracting key swing frames & reviewing your move (zero jargon)..."):
                        try:
                            review_md, ts_list = AC.analyze_swing_with_gemini(
                                active_video_bytes,
                                coach_ctx,
                                api_key=api_key,
                            )
                            st.session_state["coach_last_review"] = review_md
                            st.session_state["coach_last_timestamps"] = ts_list
                            st.session_state["coach_swing_count"] = int(st.session_state["coach_swing_count"]) + 1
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
            else:
                st.caption(
                    "Set your **Club, Camera Angle & Typical Miss** above, then tap **Get Plain-English Coach Review** "
                    "for 1 root cause, 1 backswing cue, 1 finish feel, and a 5-ball test (under 280 words, zero jargon)."
                )

    # --- SECTION 3: Progression Cues, 4-Point Check & Remote Coaching Card ---
    unlocked = B.get_lessons_by_level(max_level=int(max_level), include_beginner=True)
    with st.expander(f"📚 Unlocked Full-Swing Feel Cues (Level 0 → Level {int(max_level)})", expanded=False):
        for lesson in unlocked:
            st.markdown(f"- **{lesson.title}** (`{lesson.level_label}`) — *{lesson.feel_overlay}*: {lesson.key_motion}")

    with st.container(border=True):
        st.markdown("### ✅ Simple 4-Point Swing Wheel Self-Check")
        c1, c2 = st.columns(2)
        for idx, (title, detail) in enumerate(_VIDEO_CHECKLIST):
            target_col = c1 if idx % 2 == 0 else c2
            with target_col:
                st.checkbox(f"**{title}** — {detail}", key=f"vid_chk_{idx}")

    with st.container(border=True):
        st.markdown("### 📋 Remote Coaching Card (Share With Your Pro or Keep for Range)")
        p1, p2, p3 = st.columns(3)
        student_name = p1.text_input("Student Name", value="Geoff", key="vid_student")
        pro_name = p2.text_input("Coach / Pro", value="Brad (Mangrove Pro)", key="vid_pro")
        club_used = p3.text_input("Club Reviewed", value="7 Iron / Driver", key="vid_club")

        chosen_titles = st.multiselect(
            "Assigned Focus Cues (Pick 1–2 Max)",
            options=[l.title for l in unlocked],
            default=[unlocked[-1].title] if unlocked else [],
            key="vid_chosen_motions",
        )
        chosen_objs = [l for l in unlocked if l.title in chosen_titles]
        coach_notes = st.text_area(
            "Simple Feel Note (No Muscle Talk)",
            value="Keep the yellow ribbon wide on the Swing Wheel, drop inside the green slot, stamp lead heel!",
            height=80,
            key="vid_notes",
        )
        card_text = B.format_remote_lesson_card(student_name, pro_name, profile, chosen_objs, club_used, coach_notes)
        with st.expander("Preview & Download Coaching Card"):
            st.code(card_text, language="text")
            st.download_button(
                "⬇️ Download Coaching Card (.txt)",
                data=card_text.encode("utf-8"),
                file_name=f"{student_name.strip().lower().replace(' ', '_') or 'player'}_swing_card.txt",
                mime="text/plain",
                width="stretch",
                key="vid_dl_card",
            )
