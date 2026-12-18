"""Clean Path Clubhead Ribbon Tracker (replaces Ghost video overlay), 4-Point Self-Check & Remote Coaching Card Tab."""
from __future__ import annotations

import cv2
import streamlit as st

from lab import biometrics as B
from lab import club_path_tracker as CPT

_VIDEO_CHECKLIST = [
    ("1. Grip & Athletic Balance", "Set your grip once at address; balanced athletic posture like catching a footy."),
    ("2. Eye & Low-Point Stability", "Head/dominant eye stays steady until impact — no early stand-up or peeking."),
    ("3. X-Load -> Little Rock Post", "Front-lead / back-trail load, then fire back-lead heel and post straight on lead leg."),
    ("4. Balanced Tour Finish", "Chest faces target, weight 90% on posted lead leg, effortless hold for 2 seconds."),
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


@st.cache_data(max_entries=4, show_spinner=False)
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
    )


def render_clean_path_tab(profile: B.DominanceProfile, max_level: int) -> None:
    """Render the Clean Path Clubhead Ribbon Tracker (no ghosts), 4-Point Self-Check, and Remote Coaching Card."""
    if "tape_preset" not in st.session_state:
        st.session_state["tape_preset"] = "Neon Green"
        _sync_preset_sliders()
    if "use_demo_clip" not in st.session_state:
        st.session_state["use_demo_clip"] = False

    st.subheader(":material/timeline: Clean Path Clubhead Ribbon Tracker")
    st.caption(
        "Zero ghost alignment clutter — stick a small piece of neon tape on the clubhead, upload your swing clip, and paint a smooth broadcast ribbon along your exact club path."
    )

    with st.container(border=True):
        c_up, c_demo = st.columns([3, 1], vertical_alignment="bottom")
        with c_up:
            uploaded_video = st.file_uploader(
                "Upload swing video (MP4, MOV, M4V, AVI, WEBM)",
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

        s1, s2, s3, s4 = st.columns(4)
        preset_choice = s1.selectbox(
            "Tape color preset",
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
            "1. Stick a small strip of **Neon Green, Neon Orange, or Hot Pink tape** on the clubhead.\n"
            "2. Film a Face-On or Down-the-Line phone clip and upload it above (or click **Load sample neon-tape swing** to test right now).\n"
            "3. Open **Fine-Tune Tape Color** if lighting is bright/shaded — the app draws a continuous broadcast ribbon along your swing path.",
            title="How to use with your Pro",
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
        active_bgr = CPT.RIBBON_COLORS_BGR[ribbon_color_name]

        with st.expander(":material/palette: Check Tape Color Lock (Live HSV Mask Preview)", expanded=False):
            scrub_pct = st.slider(
                "Scrub frame to inspect marker lock (%)",
                min_value=0,
                max_value=100,
                value=35,
                key="calib_scrub_pct",
            )
            preview_rgb, mask_rgb, locked_pt = CPT.extract_preview_frame(
                active_video_bytes,
                frame_ratio=scrub_pct / 100.0,
                cfg=active_cfg,
                color_bgr=active_bgr,
            )
            cal1, cal2 = st.columns(2)
            lock_caption = (
                f"Marker locked at ({locked_pt[0]}, {locked_pt[1]})"
                if locked_pt is not None
                else "No tape marker detected on this frame — widen Hue/Saturation/Brightness sliders"
            )
            cal1.image(
                preview_rgb,
                caption=lock_caption,
                alt="Calibration video frame showing detected clubhead tape target circle",
                width="stretch",
            )
            cal2.image(
                mask_rgb,
                caption="HSV Isolation Mask (only the clubhead tape should appear white)",
                alt="Binary HSV threshold mask isolating the bright clubhead tape",
                width="stretch",
            )

        with st.spinner("Painting smooth clubhead path ribbon across swing frames..."):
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
            )

        lock_rate = (result.detected_frames / max(1, result.total_frames)) * 100.0
        m1, m2, m3 = st.columns(3)
        m1.metric("Clip analyzed", active_clip_label)
        m2.metric("Frames tracked", f"{result.detected_frames} / {result.total_frames}")
        m3.metric("Marker lock rate", f"{lock_rate:.0f}%")

        if result.detected_frames < 3:
            st.warning(
                "Very few frames matched the current tape color settings. Open **Fine-Tune Tape Color** and **Check Tape Color Lock** above to widen the Hue, Saturation, or Brightness sliders.",
                title="Low marker lock detected",
                icon=":material/warning:",
            )

        vid_col, img_col = st.columns([3, 2])
        with vid_col:
            st.markdown("#### :material/movie: Tracked Swing Video")
            if result.webm_bytes:
                st.video(
                    result.webm_bytes,
                    format="video/webm",
                    alt="Golf swing video with smooth colored ribbon tracing the clubhead path",
                )
            elif result.mp4_bytes:
                st.video(
                    result.mp4_bytes,
                    format="video/mp4",
                    alt="Golf swing video with smooth colored ribbon tracing the clubhead path",
                )

        with img_col:
            st.markdown("#### :material/timeline: Full Swing Arc Snapshot")
            st.image(
                result.composite_rgb,
                caption="Complete continuous clubhead path from takeaway through finish",
                alt="Final swing frame displaying the full continuous clubhead path arc",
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
                    file_name="clean_club_path.mp4",
                    mime="video/mp4",
                    icon=":material/download:",
                    width="stretch",
                    key="dl_tracked_mp4",
                )
            if ok_png:
                dl2.download_button(
                    "Download Arc PNG",
                    data=png_buf.tobytes(),
                    file_name="clean_club_arc.png",
                    mime="image/png",
                    icon=":material/image:",
                    width="stretch",
                    key="dl_arc_png",
                )

    with st.container(border=True):
        st.markdown("### ✅ Simple 4-Point Video Self-Check")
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

        avail = B.get_lessons_by_level(int(max_level), include_beginner=True)
        chosen_titles = st.multiselect(
            "Assigned Man-in-Black Motions (Pick 1–2 Max)",
            options=[l.title for l in avail],
            default=[avail[-1].title] if avail else [],
            key="vid_chosen_motions",
        )
        chosen_objs = [l for l in avail if l.title in chosen_titles]
        coach_notes = st.text_area(
            "Simple Feel Note (No Muscle Talk)",
            value="Lock grip at address, stare 1 inch ahead of the ball on irons, Turn -> Drop -> Post.",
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
