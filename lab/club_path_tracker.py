"""OpenCV HSV clubhead tape tracker, Swing Wheel (1-Plane & 2-Plane) guide overlay, and demo clip generator."""
from __future__ import annotations

import math
import os
import tempfile
from dataclasses import dataclass
from typing import Sequence

import cv2
import numpy as np


@dataclass(frozen=True)
class TapePreset:
    """HSV calibration preset for high-visibility clubhead tape (OpenCV H: 0-179, S/V: 0-255)."""

    label: str
    h_min: int
    h_max: int
    s_min: int
    s_max: int
    v_min: int
    v_max: int
    wrap_red_tail: bool = False


TAPE_PRESETS: dict[str, TapePreset] = {
    "Neon Green": TapePreset("Neon Green", h_min=34, h_max=86, s_min=110, s_max=255, v_min=110, v_max=255),
    "Neon Orange": TapePreset("Neon Orange", h_min=5, h_max=24, s_min=135, s_max=255, v_min=140, v_max=255),
    "Hot Pink": TapePreset(
        "Hot Pink", h_min=142, h_max=179, s_min=110, s_max=255, v_min=130, v_max=255, wrap_red_tail=True
    ),
    "Bright Yellow": TapePreset("Bright Yellow", h_min=20, h_max=36, s_min=125, s_max=255, v_min=145, v_max=255),
}

RIBBON_COLORS_BGR: dict[str, tuple[int, int, int]] = {
    "Broadcast Yellow": (0, 232, 255),
    "Electric Cyan": (255, 224, 32),
    "Neon Lime": (72, 255, 72),
    "Hot Magenta": (180, 48, 255),
    "Clean White": (250, 250, 250),
}

WHEEL_MODES: tuple[str, ...] = (
    "Face-On · 360° Swing Wheel",
    "DTL · Single-Plane Wheel",
    "DTL · Two-Plane Slot Wheel",
    "Off (Clean Ribbon Only)",
)


@dataclass(frozen=True)
class HSVConfig:
    """Active HSV threshold and contour area limits."""

    h_min: int
    h_max: int
    s_min: int
    s_max: int
    v_min: int
    v_max: int
    min_area: int = 25
    max_area: int = 12000
    max_jump_ratio: float = 0.32
    wrap_red_tail: bool = False


@dataclass(frozen=True)
class SwingWheelConfig:
    """Alignable Swing Wheel & Single-Plane / Two-Plane guide parameters."""

    mode: str = "Face-On · 360° Swing Wheel"
    hub_x_pct: float = 48.0       # Center/anchor X (% of frame width)
    hub_y_pct: float = 41.0       # Center/anchor Y (% of frame height)
    radius_pct: float = 44.0      # Wheel radius (% of frame height)
    plane_angle_deg: float = 54.0 # DTL primary shaft/plane inclination (deg from horizontal)
    plane_gap_deg: float = 9.0    # DTL Two-Plane separation between upper shoulder plane & lower slot
    swing_side: str = "Right"     # "Right" or "Left"


@dataclass(frozen=True)
class TrackingResult:
    """Processed video outputs, Swing Wheel fit score, and diagnostics."""

    webm_bytes: bytes
    mp4_bytes: bytes
    composite_rgb: np.ndarray
    total_frames: int
    detected_frames: int
    fps: float
    width: int
    height: int
    points: list[tuple[int, int] | None]
    wheel_fit_pct: float | None = None
    wheel_fit_summary: str = ""


def build_hsv_mask(frame_bgr: np.ndarray, cfg: HSVConfig) -> np.ndarray:
    """Return a noise-cleaned binary mask matching the tape HSV range."""
    blurred = cv2.GaussianBlur(frame_bgr, (5, 5), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    lower = np.array([cfg.h_min, cfg.s_min, cfg.v_min], dtype=np.uint8)
    upper = np.array([cfg.h_max, cfg.s_max, cfg.v_max], dtype=np.uint8)
    mask = cv2.inRange(hsv, lower, upper)

    if cfg.wrap_red_tail and cfg.h_max >= 170:
        lower_red = np.array([0, cfg.s_min, cfg.v_min], dtype=np.uint8)
        upper_red = np.array([6, cfg.s_max, cfg.v_max], dtype=np.uint8)
        mask = cv2.bitwise_or(mask, cv2.inRange(hsv, lower_red, upper_red))

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    return mask


def detect_marker_centroid(
    mask: np.ndarray,
    cfg: HSVConfig,
    prev_pt: tuple[int, int] | None = None,
    missed_streak: int = 0,
) -> tuple[int, int] | None:
    """Locate the best tape marker centroid from a binary mask."""
    contours_info = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = contours_info[0] if len(contours_info) == 2 else contours_info[1]
    if not contours:
        return None

    h, w = mask.shape[:2]
    diag = float(np.hypot(w, h))
    max_jump = diag * cfg.max_jump_ratio * (1.0 + 0.45 * min(missed_streak, 5))

    best_pt: tuple[int, int] | None = None
    best_score = -1.0

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < cfg.min_area or area > cfg.max_area:
            continue
        moments = cv2.moments(cnt)
        if moments["m00"] <= 0:
            continue
        cx = int(moments["m10"] / moments["m00"])
        cy = int(moments["m01"] / moments["m00"])

        if prev_pt is not None and missed_streak <= 6:
            dist = float(np.hypot(cx - prev_pt[0], cy - prev_pt[1]))
            if dist > max_jump:
                continue
            score = float(area) / (1.0 + 0.015 * dist)
        else:
            score = float(area)

        if score > best_score:
            best_score = score
            best_pt = (cx, cy)

    return best_pt


def _draw_label_pill(
    img: np.ndarray,
    text: str,
    pos: tuple[int, int],
    border_bgr: tuple[int, int, int],
    text_bgr: tuple[int, int, int] = (245, 250, 252),
) -> None:
    """Draw a clean dark broadcast pill label with high legibility over any turf/sky background."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.44
    thick = 1
    (tw, th), _ = cv2.getTextSize(text, font, scale, thick)
    x, y = pos
    h, w = img.shape[:2]
    x = max(6, min(w - tw - 16, x))
    y = max(th + 10, min(h - 8, y))
    p1 = (x - 6, y - th - 6)
    p2 = (x + tw + 6, y + 5)
    cv2.rectangle(img, p1, p2, (14, 24, 19), -1, lineType=cv2.LINE_AA)
    cv2.rectangle(img, p1, p2, border_bgr, 1, lineType=cv2.LINE_AA)
    cv2.putText(img, text, (x, y - 1), font, scale, text_bgr, thick, lineType=cv2.LINE_AA)


def draw_swing_wheel_overlay(frame_bgr: np.ndarray, wheel: SwingWheelConfig | None) -> np.ndarray:
    """Render an alignable Face-On 360° Swing Wheel or DTL 1-Plane / 2-Plane Wheel over the frame."""
    if wheel is None or wheel.mode == "Off (Clean Ribbon Only)":
        return frame_bgr

    h, w = frame_bgr.shape[:2]
    overlay = frame_bgr.copy()
    cx = int(round((wheel.hub_x_pct / 100.0) * w))
    cy = int(round((wheel.hub_y_pct / 100.0) * h))
    radius = max(30, int(round((wheel.radius_pct / 100.0) * h)))
    is_left = wheel.swing_side == "Left"

    cyan_bgr = (248, 189, 56)     # #38BDF8 in BGR
    emerald_bgr = (153, 211, 52)  # #34D399 in BGR
    amber_bgr = (11, 158, 245)    # #F59E0B in BGR

    if wheel.mode == "Face-On · 360° Swing Wheel":
        band_tol = max(12, int(round(radius * 0.11)))
        # Outer & inner tolerance corridor rings
        cv2.circle(overlay, (cx, cy), radius + band_tol, emerald_bgr, 1, lineType=cv2.LINE_AA)
        cv2.circle(overlay, (cx, cy), max(10, radius - band_tol), emerald_bgr, 1, lineType=cv2.LINE_AA)
        # Ideal Swing Wheel Rim
        cv2.circle(overlay, (cx, cy), radius, emerald_bgr, 3, lineType=cv2.LINE_AA)

        # Subtle clock spokes (12, 3, 6, 9 o'clock)
        for deg in (0, 90, 180, 270):
            rad = math.radians(deg)
            sx = int(round(cx + radius * math.cos(rad)))
            sy = int(round(cy + radius * math.sin(rad)))
            cv2.line(overlay, (cx, cy), (sx, sy), (130, 160, 145), 1, lineType=cv2.LINE_AA)

        # Center Swing Hub crosshair (Sternum / Lead Shoulder Hub)
        cv2.circle(overlay, (cx, cy), 8, cyan_bgr, 2, lineType=cv2.LINE_AA)
        cv2.circle(overlay, (cx, cy), 3, (255, 255, 255), -1, lineType=cv2.LINE_AA)

        # Low-Point Target Marker (slightly toward target / lead side of bottom-dead-center)
        lead_sign = 1 if is_left else -1
        lp_x = int(round(cx + lead_sign * radius * 0.06))
        lp_y = cy + radius
        cv2.line(overlay, (lp_x, lp_y - 14), (lp_x, lp_y + 14), amber_bgr, 3, lineType=cv2.LINE_AA)
        cv2.circle(overlay, (lp_x, lp_y), 7, amber_bgr, 2, lineType=cv2.LINE_AA)

        out = cv2.addWeighted(overlay, 0.55, frame_bgr, 0.45, 0)
        _draw_label_pill(out, "SWING HUB", (cx + 12, cy - 8), cyan_bgr)
        _draw_label_pill(out, "360 SWING WHEEL (WIDE ARC)", (cx - 95, max(24, cy - radius - 10)), emerald_bgr)
        _draw_label_pill(out, "LOW POINT (BRUSH TURF)", (lp_x - 82, min(h - 10, lp_y + 26)), amber_bgr)
        return out

    # Down-the-Line (DTL) Single-Plane & Two-Plane inclined hoop + plane rails
    # Ball sits near the bottom-right (for Right-hander filmed DTL from behind hands/ball; mirrored if Left)
    dir_x = 1.0 if is_left else -1.0  # Direction from ball up toward golfer's shoulders/top of swing
    ball_x = int(round(cx - dir_x * radius * 0.42))
    ball_y = min(h - 22, int(round(cy + radius * 0.85)))

    def _draw_plane_hoop_and_rail(
        canvas: np.ndarray,
        origin: tuple[int, int],
        angle_deg: float,
        hoop_len: float,
        color: tuple[int, int, int],
        thick: int,
    ) -> tuple[int, int]:
        rad = math.radians(angle_deg)
        ux = dir_x * math.cos(rad)
        uy = -math.sin(rad)
        top_pt = (
            int(round(origin[0] + ux * hoop_len)),
            int(round(origin[1] + uy * hoop_len)),
        )
        mid_pt = (
            int(round((origin[0] + top_pt[0]) * 0.5)),
            int(round((origin[1] + top_pt[1]) * 0.5)),
        )
        # Main inclined plane rail
        cv2.line(canvas, origin, top_pt, color, thick, lineType=cv2.LINE_AA)
        # 3D foreshortened Swing Wheel hoop tilted along this plane
        major = max(20, int(round(hoop_len * 0.52)))
        minor = max(12, int(round(major * 0.30)))
        rot_deg = math.degrees(math.atan2(top_pt[1] - origin[1], top_pt[0] - origin[0]))
        cv2.ellipse(canvas, mid_pt, (major, minor), rot_deg, 0, 360, color, max(1, thick - 1), lineType=cv2.LINE_AA)
        return top_pt

    hoop_span = radius * 1.85
    cv2.circle(overlay, (ball_x, ball_y), 7, (250, 250, 250), 2, lineType=cv2.LINE_AA)

    if wheel.mode == "DTL · Single-Plane Wheel":
        # Single-Plane: One unified inclined wheel & corridor (backswing & downswing share one rail)
        top_main = _draw_plane_hoop_and_rail(
            overlay, (ball_x, ball_y), wheel.plane_angle_deg, hoop_span, emerald_bgr, 3
        )
        # Corridor tolerance rails (+/- 3.5 deg)
        _draw_plane_hoop_and_rail(
            overlay, (ball_x, ball_y), wheel.plane_angle_deg + 3.5, hoop_span, emerald_bgr, 1
        )
        _draw_plane_hoop_and_rail(
            overlay, (ball_x, ball_y), max(20.0, wheel.plane_angle_deg - 3.5), hoop_span, emerald_bgr, 1
        )
        out = cv2.addWeighted(overlay, 0.58, frame_bgr, 0.42, 0)
        _draw_label_pill(
            out,
            f"1-PLANE WHEEL ({wheel.plane_angle_deg:.0f} deg) - UP & DOWN ON ONE RAIL",
            (top_main[0] - 40, top_main[1] - 10),
            emerald_bgr,
        )
        _draw_label_pill(out, "BALL / TARGET LINE", (ball_x - 65, ball_y + 22), (220, 230, 225))
        return out

    # DTL · Two-Plane Slot Wheel: Upper Backswing Plane (Cyan) + Lower Downswing Slot Plane (Emerald) + Drop Arrow
    lower_deg = wheel.plane_angle_deg
    upper_deg = min(78.0, wheel.plane_angle_deg + wheel.plane_gap_deg)
    shoulder_origin = (ball_x, max(30, int(round(ball_y - radius * 0.14))))

    top_upper = _draw_plane_hoop_and_rail(overlay, shoulder_origin, upper_deg, hoop_span * 0.96, cyan_bgr, 2)
    top_lower = _draw_plane_hoop_and_rail(overlay, (ball_x, ball_y), lower_deg, hoop_span, emerald_bgr, 3)

    # Draw "DROP INTO THE SLOT" curved/straight guide arrow connecting Upper Top -> Lower Slot
    drop_from = (
        int(round(shoulder_origin[0] + (top_upper[0] - shoulder_origin[0]) * 0.80)),
        int(round(shoulder_origin[1] + (top_upper[1] - shoulder_origin[1]) * 0.80)),
    )
    drop_to = (
        int(round(ball_x + (top_lower[0] - ball_x) * 0.72)),
        int(round(ball_y + (top_lower[1] - ball_y) * 0.72)),
    )
    cv2.arrowedLine(overlay, drop_from, drop_to, amber_bgr, 3, cv2.LINE_AA, 0, 0.28)

    out = cv2.addWeighted(overlay, 0.60, frame_bgr, 0.40, 0)
    _draw_label_pill(out, f"1. BACKSWING PLANE ({upper_deg:.0f} deg)", (top_upper[0] - 30, top_upper[1] - 12), cyan_bgr)
    _draw_label_pill(out, "2. DROP INSIDE", (min(drop_from[0], drop_to[0]) - 55, (drop_from[1] + drop_to[1]) // 2), amber_bgr)
    _draw_label_pill(out, f"3. DOWNSWING SLOT ({lower_deg:.0f} deg)", (top_lower[0] - 30, top_lower[1] + 22), emerald_bgr)
    return out


def compute_wheel_alignment_score(
    points: Sequence[tuple[int, int] | None],
    width: int,
    height: int,
    wheel: SwingWheelConfig | None,
) -> tuple[float | None, str]:
    """Compute how consistently the tracked clubhead ribbon stayed on the Swing Wheel or Plane Corridor."""
    if wheel is None or wheel.mode == "Off (Clean Ribbon Only)":
        return None, "Turn on a Swing Wheel mode to score your arc or plane fit."

    valid = [p for p in points if p is not None]
    if len(valid) < 5:
        return None, "Need at least 5 tracked marker frames to score Swing Wheel alignment."

    cx = (wheel.hub_x_pct / 100.0) * width
    cy = (wheel.hub_y_pct / 100.0) * height
    radius = max(30.0, (wheel.radius_pct / 100.0) * height)

    if wheel.mode == "Face-On · 360° Swing Wheel":
        # Measure radial consistency around the aligned Swing Wheel rim (tolerance +/- 16% of radius)
        tol = radius * 0.16
        on_rim = sum(1 for (px, py) in valid if abs(math.hypot(px - cx, py - cy) - radius) <= tol)
        pct = round((on_rim / len(valid)) * 100.0, 1)
        if pct >= 75.0:
            msg = "Wide Tour Wheel Arc — keeping constant width around your hub!"
        elif pct >= 50.0:
            msg = "Solid arc — fine-tune Hub X/Y & Wheel Size or check for arm collapse near the top."
        else:
            msg = "Adjust Wheel Hub X/Y & Size sliders to match your shoulder hub, or check for narrow V-scoop."
        return pct, msg

    # DTL Single-Plane or Two-Plane corridor check (perpendicular distance to inclined rail(s))
    is_left = wheel.swing_side == "Left"
    dir_x = 1.0 if is_left else -1.0
    ball_x = cx - dir_x * radius * 0.42
    ball_y = min(height - 22.0, cy + radius * 0.85)

    def _perp_dist(pt: tuple[int, int], origin: tuple[float, float], angle_deg: float) -> float:
        rad = math.radians(angle_deg)
        ux = dir_x * math.cos(rad)
        uy = -math.sin(rad)
        dx = pt[0] - origin[0]
        dy = pt[1] - origin[1]
        return abs(dx * (-uy) + dy * ux)

    corridor_tol = max(18.0, radius * 0.16)
    if wheel.mode == "DTL · Single-Plane Wheel":
        in_lane = sum(1 for p in valid if _perp_dist(p, (ball_x, ball_y), wheel.plane_angle_deg) <= corridor_tol)
        pct = round((in_lane / len(valid)) * 100.0, 1)
        msg = (
            "Pure Single-Plane Corridor — club riding up and down on one rail!"
            if pct >= 70.0
            else "Adjust Plane Angle slider to match your address shaft, or watch for over-the-top drift."
        )
        return pct, msg

    # Two-Plane: point counts as in-corridor if it sits on either the Upper Backswing rail or Lower Slot rail (or between them)
    upper_deg = min(78.0, wheel.plane_angle_deg + wheel.plane_gap_deg)
    sh_origin = (ball_x, max(30.0, ball_y - radius * 0.14))
    in_two_plane = 0
    for p in valid:
        d_low = _perp_dist(p, (ball_x, ball_y), wheel.plane_angle_deg)
        d_high = _perp_dist(p, sh_origin, upper_deg)
        if min(d_low, d_high) <= corridor_tol * 1.1:
            in_two_plane += 1
    pct = round((in_two_plane / len(valid)) * 100.0, 1)
    msg = (
        "Classic 2-Plane Tour Slot — climbing the upper rail and dropping clean inside!"
        if pct >= 70.0
        else "Line up the Lower Slot rail with your address shaft; keep the yellow ribbon below the blue line on the way down."
    )
    return pct, msg


def _catmull_rom_chain(pts: Sequence[tuple[int, int]], samples_per_seg: int = 5) -> np.ndarray:
    """Subdivide 2D points into a smooth Catmull-Rom polyline for broadcast ribbon rendering."""
    n = len(pts)
    if n < 3:
        return np.array(pts, dtype=np.int32)

    arr = np.array(pts, dtype=np.float32)
    padded = np.vstack([arr[0], arr, arr[-1]])
    out: list[np.ndarray] = []

    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(pt)
    out.append(arr[-1])
    return np.round(np.array(out)).astype(np.int32)


def draw_ribbon_overlay(
    frame_bgr: np.ndarray,
    history: Sequence[tuple[int, int] | None],
    color_bgr: tuple[int, int, int],
    thickness: int = 7,
    trail_length: int = 0,
    taper: bool = True,
    wheel: SwingWheelConfig | None = None,
) -> np.ndarray:
    """Draw the optional Swing Wheel / Plane Guide underneath the glowing clubhead ribbon."""
    out = draw_swing_wheel_overlay(frame_bgr, wheel)
    sliced = history[-trail_length:] if trail_length > 0 else history

    # Split history into contiguous runs (bridge tiny 1-2 frame motion-blur dropouts)
    runs: list[list[tuple[int, int]]] = []
    current_run: list[tuple[int, int]] = []
    gap = 0
    for pt in sliced:
        if pt is not None:
            current_run.append(pt)
            gap = 0
        else:
            gap += 1
            if gap > 3 and current_run:
                runs.append(current_run)
                current_run = []
    if current_run:
        runs.append(current_run)

    if not runs:
        return out

    glow_overlay = out.copy()
    core_overlay = out.copy()

    total_pts = sum(len(r) for r in runs)
    seen = 0

    for run in runs:
        smooth_pts = _catmull_rom_chain(run, samples_per_seg=4)
        m = len(smooth_pts)
        if m == 1:
            p = (int(smooth_pts[0][0]), int(smooth_pts[0][1]))
            cv2.circle(glow_overlay, p, thickness + 4, color_bgr, -1, lineType=cv2.LINE_AA)
            cv2.circle(core_overlay, p, max(2, thickness // 2), (255, 255, 255), -1, lineType=cv2.LINE_AA)
            seen += 1
            continue

        for idx in range(m - 1):
            frac = (seen + (idx / max(1, m - 1)) * len(run)) / max(1, total_pts)
            scale = (0.35 + 0.65 * frac) if taper else 1.0
            seg_thick = max(2, int(round(thickness * scale)))
            glow_thick = seg_thick + 6
            p1 = (int(smooth_pts[idx][0]), int(smooth_pts[idx][1]))
            p2 = (int(smooth_pts[idx + 1][0]), int(smooth_pts[idx + 1][1]))
            cv2.line(glow_overlay, p1, p2, color_bgr, glow_thick, lineType=cv2.LINE_AA)
            cv2.line(core_overlay, p1, p2, color_bgr, seg_thick, lineType=cv2.LINE_AA)
        seen += len(run)

    out = cv2.addWeighted(glow_overlay, 0.32, out, 0.68, 0)
    out = cv2.addWeighted(core_overlay, 0.92, out, 0.08, 0)

    last_pt = next((p for p in reversed(sliced) if p is not None), None)
    if last_pt is not None:
        cv2.circle(out, last_pt, max(5, thickness), color_bgr, 2, lineType=cv2.LINE_AA)
        cv2.circle(out, last_pt, 3, (255, 255, 255), -1, lineType=cv2.LINE_AA)

    return out


def extract_preview_frame(
    video_bytes: bytes,
    frame_ratio: float,
    cfg: HSVConfig,
    color_bgr: tuple[int, int, int],
    wheel: SwingWheelConfig | None = None,
) -> tuple[np.ndarray, np.ndarray, tuple[int, int] | None]:
    """Decode a single calibration frame (with Swing Wheel preview) and return (annotated_rgb, mask_rgb, centroid)."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
        tmp.write(video_bytes)
        in_path = tmp.name

    try:
        cap = cv2.VideoCapture(in_path)
        total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
        target_idx = min(total - 1, max(0, int(round(frame_ratio * (total - 1)))))
        cap.set(cv2.CAP_PROP_POS_FRAMES, target_idx)
        ok, frame_bgr = cap.read()
        if not ok or frame_bgr is None:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame_bgr = cap.read()
        cap.release()

        if not ok or frame_bgr is None:
            raise ValueError("Could not decode frames from the uploaded video clip.")

        frame_bgr = _resize_max_dim(frame_bgr, max_dim=960)
        mask = build_hsv_mask(frame_bgr, cfg)
        centroid = detect_marker_centroid(mask, cfg)

        preview_bgr = draw_swing_wheel_overlay(frame_bgr, wheel)
        if centroid is not None:
            cv2.circle(preview_bgr, centroid, 14, color_bgr, 3, lineType=cv2.LINE_AA)
            cv2.circle(preview_bgr, centroid, 4, (255, 255, 255), -1, lineType=cv2.LINE_AA)

        mask_vis = cv2.cvtColor(mask, cv2.COLOR_GRAY2RGB)
        if centroid is not None:
            cv2.circle(mask_vis, centroid, 14, (52, 211, 153), 2, lineType=cv2.LINE_AA)

        return cv2.cvtColor(preview_bgr, cv2.COLOR_BGR2RGB), mask_vis, centroid
    finally:
        if os.path.exists(in_path):
            os.remove(in_path)


def _resize_max_dim(frame_bgr: np.ndarray, max_dim: int = 960) -> np.ndarray:
    """Cap video frame resolution so Streamlit Cloud stays snappy and under memory limits."""
    h, w = frame_bgr.shape[:2]
    longest = max(w, h)
    if longest <= max_dim:
        ew = w - (w % 2)
        eh = h - (h % 2)
        return frame_bgr[:eh, :ew]
    scale = max_dim / float(longest)
    nw = max(2, int(round(w * scale)))
    nh = max(2, int(round(h * scale)))
    nw -= nw % 2
    nh -= nh % 2
    return cv2.resize(frame_bgr, (nw, nh), interpolation=cv2.INTER_AREA)


def process_swing_video(
    video_bytes: bytes,
    cfg: HSVConfig,
    color_bgr: tuple[int, int, int],
    thickness: int = 7,
    trail_length: int = 0,
    taper: bool = True,
    wheel: SwingWheelConfig | None = None,
    max_dim: int = 960,
    max_frames: int = 450,
) -> TrackingResult:
    """Track clubhead tape across a swing video, draw Swing Wheel + Ribbon, and export WebM + MP4."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp_in:
        tmp_in.write(video_bytes)
        in_path = tmp_in.name

    webm_fd, webm_path = tempfile.mkstemp(suffix=".webm")
    os.close(webm_fd)
    mp4_fd, mp4_path = tempfile.mkstemp(suffix=".mp4")
    os.close(mp4_fd)

    try:
        cap = cv2.VideoCapture(in_path)
        if not cap.isOpened():
            raise ValueError("Unable to open video file.")

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if not np.isfinite(fps) or fps < 5.0 or fps > 240.0:
            fps = 30.0

        ok, first_bgr = cap.read()
        if not ok or first_bgr is None:
            cap.release()
            raise ValueError("Video file contains no readable frames.")

        first_resized = _resize_max_dim(first_bgr, max_dim=max_dim)
        height, width = first_resized.shape[:2]

        out_fps = min(fps, 60.0)
        webm_writer = cv2.VideoWriter(
            webm_path, cv2.VideoWriter_fourcc(*"VP80"), out_fps, (width, height)
        )
        mp4_writer = cv2.VideoWriter(
            mp4_path, cv2.VideoWriter_fourcc(*"mp4v"), out_fps, (width, height)
        )

        points: list[tuple[int, int] | None] = []
        prev_pt: tuple[int, int] | None = None
        smoothed_pt: tuple[float, float] | None = None
        missed = 0
        detected_count = 0
        last_raw_bgr = first_resized
        frame_idx = 0

        current_bgr: np.ndarray | None = first_resized
        while current_bgr is not None and frame_idx < max_frames:
            frame_resized = (
                current_bgr
                if current_bgr.shape[:2] == (height, width)
                else cv2.resize(current_bgr, (width, height), interpolation=cv2.INTER_AREA)
            )
            last_raw_bgr = frame_resized

            mask = build_hsv_mask(frame_resized, cfg)
            raw_pt = detect_marker_centroid(mask, cfg, prev_pt=prev_pt, missed_streak=missed)

            if raw_pt is not None:
                detected_count += 1
                missed = 0
                if smoothed_pt is None or missed > 2:
                    smoothed_pt = (float(raw_pt[0]), float(raw_pt[1]))
                else:
                    alpha = 0.78
                    smoothed_pt = (
                        alpha * raw_pt[0] + (1.0 - alpha) * smoothed_pt[0],
                        alpha * raw_pt[1] + (1.0 - alpha) * smoothed_pt[1],
                    )
                clean_pt = (int(round(smoothed_pt[0])), int(round(smoothed_pt[1])))
                prev_pt = clean_pt
                points.append(clean_pt)
            else:
                missed += 1
                if missed > 4:
                    smoothed_pt = None
                points.append(None)

            annotated = draw_ribbon_overlay(
                frame_resized,
                points,
                color_bgr=color_bgr,
                thickness=thickness,
                trail_length=trail_length,
                taper=taper,
                wheel=wheel,
            )
            if webm_writer.isOpened():
                webm_writer.write(annotated)
            if mp4_writer.isOpened():
                mp4_writer.write(annotated)

            frame_idx += 1
            ok_next, next_bgr = cap.read()
            current_bgr = next_bgr if ok_next else None

        cap.release()
        webm_writer.release()
        mp4_writer.release()

        full_arc_bgr = draw_ribbon_overlay(
            last_raw_bgr,
            points,
            color_bgr=color_bgr,
            thickness=thickness,
            trail_length=0,
            taper=taper,
            wheel=wheel,
        )
        composite_rgb = cv2.cvtColor(full_arc_bgr, cv2.COLOR_BGR2RGB)

        fit_pct, fit_msg = compute_wheel_alignment_score(points, width, height, wheel)

        webm_bytes = b""
        if os.path.exists(webm_path):
            with open(webm_path, "rb") as wf:
                webm_bytes = wf.read()
        mp4_bytes = b""
        if os.path.exists(mp4_path):
            with open(mp4_path, "rb") as mf:
                mp4_bytes = mf.read()

        return TrackingResult(
            webm_bytes=webm_bytes,
            mp4_bytes=mp4_bytes,
            composite_rgb=composite_rgb,
            total_frames=frame_idx,
            detected_frames=detected_count,
            fps=out_fps,
            width=width,
            height=height,
            points=points,
            wheel_fit_pct=fit_pct,
            wheel_fit_summary=fit_msg,
        )
    finally:
        for p in (in_path, webm_path, mp4_path):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


def generate_demo_swing_video(tape_preset_name: str = "Neon Green") -> bytes:
    """Synthesize a clean 2.2-second golf swing clip with a neon tape marker on the clubhead (no stick-man)."""
    width, height = 640, 480
    fps = 30.0
    n_frames = 66

    marker_bgr_map = {
        "Neon Green": (45, 245, 55),
        "Neon Orange": (15, 130, 250),
        "Hot Pink": (175, 45, 250),
        "Bright Yellow": (20, 235, 250),
    }
    marker_bgr = marker_bgr_map.get(tape_preset_name, (45, 245, 55))

    fd, tmp_path = tempfile.mkstemp(suffix=".mp4")
    os.close(fd)
    try:
        writer = cv2.VideoWriter(tmp_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
        # Hub sits right at (48.4% W, 40.6% H) with radius ~44% H (211px) so default Wheel aligns cleanly
        hub = (310, 195)
        ball_pos = (300, 406)

        for i in range(n_frames):
            t = i / float(n_frames - 1)
            img = np.full((height, width, 3), (24, 34, 28), dtype=np.uint8)
            # Range turf & tee mat
            cv2.rectangle(img, (0, 400), (width, height), (32, 64, 42), -1)
            cv2.line(img, (0, 400), (width, 400), (65, 108, 78), 2)

            if t < 0.68:
                cv2.circle(img, ball_pos, 6, (242, 246, 246), -1, lineType=cv2.LINE_AA)

            if t <= 0.42:
                u = t / 0.42
                ease = 0.5 - 0.5 * np.cos(np.pi * u)
                angle = (0.52 * np.pi) - ease * (1.28 * np.pi)
                radius = 211.0 - 12.0 * np.sin(np.pi * u)
            elif t <= 0.70:
                u = (t - 0.42) / 0.28
                ease = u * u * (3.0 - 2.0 * u)
                angle = (-0.76 * np.pi) + ease * (1.28 * np.pi)
                radius = 200.0 + 12.0 * ease
            else:
                u = (t - 0.70) / 0.30
                ease = 1.0 - (1.0 - u) ** 2
                angle = (0.52 * np.pi) + ease * (1.15 * np.pi)
                radius = 212.0 - 18.0 * ease

            cx = int(round(hub[0] + radius * np.cos(angle)))
            cy = int(round(hub[1] + radius * np.sin(angle)))
            hx = int(round(hub[0] + 0.36 * radius * np.cos(angle)))
            hy = int(round(hub[1] + 0.36 * radius * np.sin(angle)))

            # Clean subtle hub dot + tapered golf shaft + bright neon-taped clubhead (zero goofy stick figure!)
            cv2.circle(img, hub, 5, (90, 115, 102), -1, lineType=cv2.LINE_AA)
            cv2.line(img, hub, (hx, hy), (120, 136, 128), 4, lineType=cv2.LINE_AA)
            cv2.line(img, (hx, hy), (cx, cy), (205, 212, 216), 3, lineType=cv2.LINE_AA)
            cv2.circle(img, (cx, cy), 9, marker_bgr, -1, lineType=cv2.LINE_AA)

            writer.write(img)

        writer.release()
        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
