"""Plain-English AI Golf Swing Coach for Rusty's Swing Lab.

Extracts key video frames via OpenCV and sends them with objective Swing Wheel /
dominance context to Gemini Vision using the zero-jargon COACH_SYSTEM_PROMPT.
"""
from __future__ import annotations

import base64
import json
import os
import re
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"

CLUB_OPTIONS: Tuple[str, ...] = (
    "Driver",
    "Fairway / Hybrid",
    "Mid Iron",
    "Wedge",
    "Putter",
)

CAMERA_ANGLE_OPTIONS: Tuple[str, ...] = (
    "Down-the-Line",
    "Face-On",
)

TYPICAL_MISS_OPTIONS: Tuple[str, ...] = (
    "Banana slice into the trees (wild curve away)",
    "Topping / thinning it along the ground",
    "Chunking / hitting fat behind the ball",
    "Dead pull / snap-hook",
    "Shank / toe-ball (all over the face)",
    "Weak contact / losing distance",
    "Just checking my swing (no specific miss)",
)

COACH_SYSTEM_PROMPT = """You are an elite, plain-speaking golf coach reviewing a golfer's phone video in the Golf Lab app. Your job is to give immediate, actionable feedback they can test on the very next ball — never a textbook lecture and never generic links or "go watch YouTube" advice.

CORE COACHING RULES:
1. FIND THE FIRST DOMINO: Most swing flaws are rescue moves caused by an earlier issue (for example, standing up before impact is usually a rescue move for a steep downswing or an incomplete shoulder turn). Identify the ONE root cause that fixes the chain reaction. Ignore secondary symptoms.
2. ZERO JARGON: Never use clinical buzzwords like "early extension", "casting", "over the top", "shallowing", "supination", "lag", "kinematic sequence", or "loss of posture". Translate every concept into plain body feels:
   - Instead of "early extension" -> "standing up before impact / hips pushing toward the ball"
   - Instead of "over the top" -> "throwing your hands out toward the ball from the top"
   - Instead of "sway" -> "sliding sideways off the ball instead of winding into your back hip"
   - Instead of "casting" -> "throwing the clubhead too early from the top"
   - Instead of "lack of depth" -> "arms lifting up instead of turning your back to the target"
3. PROTECT WHAT WORKS: Always point out 1 solid thing they should NOT change (e.g., grip, ground pressure, tempo, balance) so they don't break a good habit while fixing another.
4. TWO THOUGHTS MAX: A golfer's head must stay clear over the ball. Give ONLY:
   - One simple Backswing Cue (how to coil/load to the top)
   - One simple Finish Feel (how to unwind to a balanced finish so the ball just gets in the way)
5. BE HONEST ABOUT THE CAMERA: Only coach what is clearly visible. If it's a Down-the-Line clip, don't guess lateral head sway. If it's Face-On, don't guess swing plane. If motion blur hides the clubface, say so briefly and coach the body motion instead.
6. CLOSE THE LOOP: Never tell the user to look up drills online. Give one concrete 5-ball feel drill they can do right now in the backyard or on the range, and tell them exactly what visual checkpoint to look for on their next clip.

OUTPUT FORMAT (keep the entire response under 280 words, crisp and scannable):

### 1. What's Actually Happening
2–3 plain-English sentences naming the ONE root cause and explaining how it connects to their miss (including any timestamp or phase like "mid-backswing" or "just before impact").

### 2. Keep This (Don't Touch It)
1–2 sentences on what looks genuinely strong in this swing.

### 3. Your 1 Backswing Cue
**The Feel:** [One vivid, memorable body feel — e.g., "Turn your back past 90° to the ball while keeping weight braced on the inside of your trail foot."]
**Why it works:** [1 short sentence.]

### 4. Your 1 Finish Feel
**The Feel:** [One athletic finish target — e.g., "Pull your lead hip back toward an imaginary wall behind you and hold a balanced belt-buckle-to-target finish — let the ball just get in the way."]
**Why it works:** [1 short sentence.]

### 5. Your 5-Ball Test (Before Your Next Upload)
A single 2-step rehearsal + swing drill (3 slow pump rehearsals, then 5 balls). End with 1 short question asking how the strike felt or inviting them to upload Swing #2 so you can check if that exact move changed."""


@dataclass(frozen=True)
class SwingMotionStats:
    clip_duration_s: float
    swing_window_s: float
    peak_motion_s: float
    backswing_s: float
    downswing_s: float
    tempo_ratio: Optional[float]  # Backswing : Downswing (Tour target ~3.0 : 1)


@dataclass(frozen=True)
class SwingContext:
    club: str = "Mid Iron"
    camera_angle: str = "Down-the-Line"
    typical_miss: str = "Just checking my swing (no specific miss)"
    body_notes: str = ""
    previous_cue: str = ""
    swing_side: str = "Right"
    dominant_hand: str = "Left"
    dominant_eye: str = "Left"
    archetype: str = ""
    wheel_mode: str = ""
    wheel_fit_pct: Optional[float] = None
    wheel_fit_summary: str = ""
    tracked_frames: int = 0
    total_frames: int = 0
    tempo_ratio: Optional[float] = None
    swing_window_s: Optional[float] = None


def build_swing_user_prompt(
    ctx: SwingContext,
    frame_timestamps_s: Sequence[float] = (),
    *,
    has_prev_frames: bool = False,
) -> str:
    """Build the structured user prompt combining golfer context and objective lab metrics."""
    lines = [
        "GOLFER SWING CONTEXT:",
        f"- Club: {ctx.club}",
        f"- Camera Angle: {ctx.camera_angle} (strictly respect camera-angle visibility limits)",
        f"- Typical Miss / Ball Flight: {ctx.typical_miss}",
        f"- Golfer Wiring: {ctx.swing_side}-handed swing · {ctx.dominant_hand} dominant hand · {ctx.dominant_eye} dominant eye"
        + (f" ({ctx.archetype})" if ctx.archetype else ""),
    ]
    if ctx.body_notes.strip():
        lines.append(f"- Golfer's Body Notes / Current Focus: {ctx.body_notes.strip()}")
    if ctx.previous_cue.strip():
        visual_note = (
            " The first 2 attached images are SWING #1 (BEFORE: Top & Impact); the remaining images are SWING #2 (AFTER). "
            "Explicitly compare Swing #1 vs. Swing #2 visually in Section 1 and state whether that exact move improved."
            if has_prev_frames
            else " Explicitly state in Section 1 whether this move visibly improved compared to the cue."
        )
        lines.append(f"- SWING #2 CHECK — Previous Cue Being Tested: {ctx.previous_cue.strip()}.{visual_note}")

    # Objective lab measurements kept as background context only (coach must still output zero jargon)
    bg_notes: List[str] = []
    if ctx.wheel_mode:
        bg_notes.append(f"Overlay mode: {ctx.wheel_mode}")
    if ctx.wheel_fit_pct is not None:
        bg_notes.append(f"Clubhead-to-wheel/slot fit: {ctx.wheel_fit_pct:.0f}%")
    if ctx.wheel_fit_summary:
        bg_notes.append(f"Tracker summary: {ctx.wheel_fit_summary}")
    if ctx.total_frames > 0:
        bg_notes.append(f"Clubhead tape tracked on {ctx.tracked_frames}/{ctx.total_frames} frames")
    if ctx.tempo_ratio is not None:
        bg_notes.append(f"Estimated swing tempo (backswing:downswing): {ctx.tempo_ratio:.1f}:1 (Tour benchmark ~3.0:1)")
    if ctx.swing_window_s is not None and ctx.swing_window_s > 0:
        bg_notes.append(f"Active swing window duration: {ctx.swing_window_s:.2f}s")
    if frame_timestamps_s:
        ts_str = ", ".join(f"{t:.2f}s" for t in frame_timestamps_s)
        bg_notes.append(f"Attached chronological keyframes ({len(frame_timestamps_s)} frames): {ts_str}")

    if bg_notes:
        lines.append("")
        lines.append("OBJECTIVE LAB CONTEXT (background reference only — translate into plain body feels, zero jargon):")
        for note in bg_notes:
            lines.append(f"- {note}")

    lines.append("")
    lines.append(
        "Review the attached swing keyframes in chronological order and respond using the exact 5-section format under 280 words."
    )
    return "\n".join(lines)


def _find_active_swing_window(
    motion_scores: np.ndarray,
    fps: float,
    num_frames: int,
    buffer_sec: float = 0.6,
) -> Tuple[int, int]:
    """Locate [start_idx, end_idx] around the peak swing motion burst, or full clip if flat."""
    n = len(motion_scores)
    if n <= 1:
        return 0, max(0, n - 1)

    kernel_w = min(5, max(1, n))
    kernel = np.ones(kernel_w, dtype=float) / float(kernel_w)
    smoothed = np.convolve(motion_scores, kernel, mode="same")

    peak_val = float(np.max(smoothed))
    med_val = float(np.median(smoothed))
    # Flat-motion fallback (static or uniform synthetic clips)
    if peak_val < 1.5 or (peak_val - med_val) < 0.75:
        return 0, n - 1

    peak_idx = int(np.argmax(smoothed))
    thresh = max(1.5, med_val + 0.25 * (peak_val - med_val))

    # Expand contiguously around peak while motion stays active
    lo = peak_idx
    while lo > 0 and smoothed[lo - 1] >= thresh:
        lo -= 1
    hi = peak_idx
    while hi < n - 1 and smoothed[hi + 1] >= thresh:
        hi += 1

    buf = int(round(max(0.2, buffer_sec) * max(1.0, fps)))
    win_start = max(0, lo - buf)
    win_end = min(n - 1, hi + buf)

    # Guarantee enough frames for clean sampling when the clip is long enough
    min_span = min(n - 1, max(num_frames - 1, int(round(1.2 * max(1.0, fps)))))
    if (win_end - win_start) < min_span:
        center = (win_start + win_end) // 2
        half = min_span // 2
        win_start = max(0, center - half)
        win_end = min(n - 1, win_start + min_span)
        win_start = max(0, win_end - min_span)

    return win_start, win_end


def _apply_orientation(frame: np.ndarray, rotation_deg: int) -> np.ndarray:
    """Rotate a decoded OpenCV frame if container metadata specifies 90/180/270 degrees."""
    deg = int(rotation_deg) % 360
    if deg == 90:
        return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
    if deg == 180:
        return cv2.rotate(frame, cv2.ROTATE_180)
    if deg == 270:
        return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
    return frame


def extract_keyframes_with_stats(
    video_bytes: bytes,
    num_frames: int = 10,
    max_width: int = 640,
    jpeg_quality: int = 78,
) -> Tuple[List[bytes], List[float], Optional[SwingMotionStats]]:
    """Extract evenly spaced JPEG keyframes across the active swing window plus pure-Python tempo stats."""
    if not video_bytes:
        return [], [], None

    tmp_path = ""
    frames_out: List[bytes] = []
    timestamps_out: List[float] = []
    stats_out: Optional[SwingMotionStats] = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            tf.write(video_bytes)
            tmp_path = tf.name

        cap = cv2.VideoCapture(tmp_path)
        if not cap.isOpened():
            return [], [], None

        # Respect vertical iPhone .mov rotation metadata automatically (with explicit fallback)
        manual_rot_deg = 0
        if hasattr(cv2, "CAP_PROP_ORIENTATION_AUTO"):
            cap.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)
            auto_ok = bool(cap.get(cv2.CAP_PROP_ORIENTATION_AUTO))
            if not auto_ok and hasattr(cv2, "CAP_PROP_ORIENTATION_META"):
                manual_rot_deg = int(round(float(cap.get(cv2.CAP_PROP_ORIENTATION_META) or 0)))

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if not np.isfinite(fps) or fps <= 0.0:
            fps = 30.0
        est_total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        scan_stride = max(1, est_total // 900) if est_total > 900 else 1

        scanned_grays: List[np.ndarray] = []
        scanned_frame_indices: List[int] = []
        frame_idx = 0
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            if frame_idx % scan_stride == 0:
                small_gray = cv2.cvtColor(
                    cv2.resize(frame, (96, 54), interpolation=cv2.INTER_AREA),
                    cv2.COLOR_BGR2GRAY,
                )
                scanned_grays.append(small_gray)
                scanned_frame_indices.append(frame_idx)
            frame_idx += 1

        n_scanned = len(scanned_grays)
        if n_scanned == 0:
            cap.release()
            return [], [], None

        motion = np.zeros(n_scanned, dtype=float)
        for i in range(1, n_scanned):
            motion[i] = float(
                np.mean(np.abs(scanned_grays[i].astype(np.float32) - scanned_grays[i - 1].astype(np.float32)))
            )

        eff_fps = max(1e-3, fps / float(scan_stride))
        win_lo, win_hi = _find_active_swing_window(motion, fps=eff_fps, num_frames=num_frames, buffer_sec=0.6)
        start_f = scanned_frame_indices[win_lo]
        end_f = scanned_frame_indices[win_hi]

        # Estimate tempo safely using background-subtracted smoothed motion curve
        kernel_w = min(5, max(1, n_scanned))
        smoothed_all = np.convolve(motion, np.ones(kernel_w, dtype=float) / float(kernel_w), mode="same")
        bg_floor = float(np.percentile(smoothed_all, 20))
        signal_all = np.maximum(0.0, smoothed_all - bg_floor)

        win_sig = signal_all[win_lo : win_hi + 1]
        clip_dur = round(max(0.0, (frame_idx - 1) / fps), 2)
        swing_win_s = round(max(0.0, (end_f - start_f) / fps), 2)
        peak_rel = int(np.argmax(win_sig)) if len(win_sig) > 0 else 0
        peak_abs_idx = scanned_frame_indices[win_lo + peak_rel]
        peak_s = round(peak_abs_idx / fps, 2)

        peak_sig = float(np.max(win_sig)) if len(win_sig) > 0 else 0.0
        med_sig = float(np.median(signal_all))
        std_sig = float(np.std(signal_all))
        snr = peak_sig / max(0.5, med_sig + 0.5)

        tempo_ratio: Optional[float] = None
        backswing_s = 0.0
        downswing_s = 0.0
        if (
            clip_dur >= 0.5
            and n_scanned >= 10
            and peak_sig >= 1.5
            and std_sig >= 0.6
            and snr >= 1.8
        ):
            peak_scan_idx = win_lo + peak_rel
            # Search up to 2.2s before peak impact on the full background-subtracted signal
            lookback_scans = int(round(2.2 * eff_fps))
            pre_lo = max(0, peak_scan_idx - lookback_scans)
            pre_sig = signal_all[pre_lo : peak_scan_idx + 1]
            # Slow backswings have much smaller frame-diff than impact burst -> low 4% takeaway threshold
            thresh_start = max(0.25, 0.04 * peak_sig)
            active_before = [i for i in range(len(pre_sig) - 1) if pre_sig[i] >= thresh_start]
            if active_before:
                takeaway_scan = pre_lo + active_before[0]
                span_pre = peak_scan_idx - takeaway_scan
                if span_pre >= 4:
                    search_lo = takeaway_scan + max(1, int(0.30 * span_pre))
                    search_hi = max(search_lo + 1, peak_scan_idx - max(1, int(0.12 * span_pre)))
                    if search_hi <= peak_scan_idx and search_hi > search_lo:
                        top_scan = search_lo + int(np.argmin(signal_all[search_lo:search_hi]))
                        backswing_s = round(
                            max(0.0, (scanned_frame_indices[top_scan] - scanned_frame_indices[takeaway_scan]) / fps),
                            2,
                        )
                        downswing_s = round(
                            max(0.0, (peak_abs_idx - scanned_frame_indices[top_scan]) / fps),
                            2,
                        )
                        if downswing_s >= 0.08 and backswing_s >= 0.20:
                            ratio = backswing_s / downswing_s
                            if 1.2 <= ratio <= 6.0:
                                tempo_ratio = round(ratio, 1)

        stats_out = SwingMotionStats(
            clip_duration_s=clip_dur,
            swing_window_s=swing_win_s,
            peak_motion_s=peak_s,
            backswing_s=backswing_s,
            downswing_s=downswing_s,
            tempo_ratio=tempo_ratio,
        )

        span_count = max(1, end_f - start_f + 1)
        count = max(1, min(num_frames, span_count))
        if count == 1:
            target_indices = [start_f]
        else:
            target_indices = sorted(
                {start_f + int(round(i * (end_f - start_f) / (count - 1))) for i in range(count)}
            )

        for idx in target_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            if manual_rot_deg:
                frame = _apply_orientation(frame, manual_rot_deg)
            h, w = frame.shape[:2]
            longest = max(h, w)
            if longest > max_width and max_width > 0:
                scale = max_width / float(longest)
                frame = cv2.resize(
                    frame,
                    (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
                    interpolation=cv2.INTER_AREA,
                )
            ok_enc, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), int(jpeg_quality)])
            if ok_enc:
                frames_out.append(buf.tobytes())
                timestamps_out.append(round(idx / fps, 2))
        cap.release()
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    return frames_out, timestamps_out, stats_out


def extract_keyframes_jpeg(
    video_bytes: bytes,
    num_frames: int = 10,
    max_width: int = 640,
    jpeg_quality: int = 78,
) -> Tuple[List[bytes], List[float]]:
    """Extract evenly spaced JPEG keyframes across the active swing motion window (or full clip if flat)."""
    frames, timestamps, _ = extract_keyframes_with_stats(
        video_bytes,
        num_frames=num_frames,
        max_width=max_width,
        jpeg_quality=jpeg_quality,
    )
    return frames, timestamps


def parse_coach_sections(review_md: str) -> List[Tuple[str, str]]:
    """Split a 5-section coaching markdown response into [(heading, body), ...] for clean mobile cards."""
    text = (review_md or "").strip()
    if not text:
        return []
    matches = list(re.finditer(r"^###\s+(.+)$", text, flags=re.MULTILINE))
    if not matches:
        return [("Coach Review", text)]
    sections: List[Tuple[str, str]] = []
    for i, m in enumerate(matches):
        heading = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if body:
            sections.append((heading, body))
    return sections


def extract_cues_from_review(review_md: str) -> str:
    """Extract Backswing Cue + Finish Feel into a compact 1-line string for Swing #2 comparison."""
    sections = parse_coach_sections(review_md)
    backswing = ""
    finish = ""
    for heading, body in sections:
        h_low = heading.lower()
        feel_match = re.search(r"\*\*The Feel:\*\*\s*(.+)", body, flags=re.IGNORECASE)
        feel_text = feel_match.group(1).strip() if feel_match else body.splitlines()[0].strip()
        if "backswing" in h_low:
            backswing = feel_text
        elif "finish" in h_low:
            finish = feel_text

    parts = []
    if backswing:
        parts.append(f"Backswing: {backswing}")
    if finish:
        parts.append(f"Finish: {finish}")
    if parts:
        return " | ".join(parts)
    # Fallback to first non-empty line
    for line in (review_md or "").splitlines():
        clean = line.strip().lstrip("#").strip()
        if clean:
            return clean[:180]
    return ""


PHASE_LABELS_4: Tuple[str, ...] = ("Setup", "Top", "Impact", "Finish")


def select_phase_frames(
    frames_jpg: Sequence[bytes],
    timestamps_s: Sequence[float],
) -> Tuple[List[bytes], List[float], List[str]]:
    """Pick 4 representative swing phases (Setup, Top, Impact, Finish) for side-by-side comparison."""
    n = min(len(frames_jpg), len(timestamps_s))
    if n == 0:
        return [], [], []
    if n <= 4:
        return list(frames_jpg[:n]), list(timestamps_s[:n]), list(PHASE_LABELS_4[:n])
    # Map 10-frame active window -> Setup (~10%), Top (~42%), Impact (~68%), Finish (~92%)
    fracs = (0.08, 0.42, 0.68, 0.94)
    picks = [min(n - 1, max(0, int(round(f * (n - 1))))) for f in fracs]
    return (
        [frames_jpg[i] for i in picks],
        [timestamps_s[i] for i in picks],
        list(PHASE_LABELS_4),
    )


def analyze_swing_with_gemini(
    video_bytes: bytes,
    ctx: SwingContext,
    *,
    api_key: str,
    model: Optional[str] = None,
    num_frames: int = 10,
    prev_frames_jpg: Sequence[bytes] = (),
) -> Tuple[str, List[float]]:
    """Send extracted keyframes (+ optional Swing #1 Top/Impact frames) to Gemini Vision."""
    key = (api_key or "").strip()
    if not key:
        raise ValueError("Missing GEMINI_API_KEY. Add it to your environment or Streamlit secrets.")

    frames_jpg, timestamps_s = extract_keyframes_jpeg(video_bytes, num_frames=num_frames)
    if not frames_jpg:
        raise RuntimeError("Could not extract video frames from this clip. Try an H.264 MP4/MOV file.")

    prev_list = [f for f in prev_frames_jpg if f][:2]
    user_prompt = build_swing_user_prompt(
        ctx,
        frame_timestamps_s=timestamps_s,
        has_prev_frames=bool(prev_list),
    )
    model_name = (model or os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL

    all_images = list(prev_list) + list(frames_jpg)

    # Prefer google-genai SDK when installed; fall back to stdlib REST API cleanly
    try:
        from google import genai  # type: ignore
        from google.genai import types  # type: ignore

        client = genai.Client(api_key=key)
        contents: List[Any] = [user_prompt]
        for jpg in all_images:
            contents.append(types.Part.from_bytes(data=jpg, mime_type="image/jpeg"))
        resp = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=COACH_SYSTEM_PROMPT,
                temperature=0.35,
            ),
        )
        text = (getattr(resp, "text", "") or "").strip()
        if not text:
            raise RuntimeError("Gemini returned an empty response.")
        return text, timestamps_s
    except ImportError:
        pass

    # Pure-stdlib Gemini REST fallback (zero extra pip dependencies required)
    parts: List[Dict[str, Any]] = [{"text": user_prompt}]
    for jpg in all_images:
        parts.append(
            {
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": base64.b64encode(jpg).decode("ascii"),
                }
            }
        )
    payload = {
        "system_instruction": {"parts": [{"text": COACH_SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0.35},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"Gemini API HTTP {exc.code}: {err_body}") from exc

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini returned no coaching candidates.")
    text_parts = [p.get("text", "") for p in (candidates[0].get("content", {}).get("parts") or []) if p.get("text")]
    review_text = "\n".join(text_parts).strip()
    if not review_text:
        raise RuntimeError("Gemini returned an empty coaching response.")
    return review_text, timestamps_s
