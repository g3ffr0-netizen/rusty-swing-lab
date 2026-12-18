"""OpenCV HSV clubhead tape tracker, smooth ribbon renderer, and demo clip generator."""
from __future__ import annotations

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
class TrackingResult:
    """Processed video outputs and diagnostics."""

    webm_bytes: bytes
    mp4_bytes: bytes
    composite_rgb: np.ndarray
    total_frames: int
    detected_frames: int
    fps: float
    width: int
    height: int
    points: list[tuple[int, int] | None]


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


def _catmull_rom_chain(pts: Sequence[tuple[int, int]], samples_per_seg: int = 5) -> np.ndarray:
    """Subdivide 2D points into a smooth Catmull-Rom polyline for broadcast ribbon rendering."""
    n = len(pts)
    if n < 2:
        return np.array(pts, dtype=np.int32)
    if n == 2:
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
) -> np.ndarray:
    """Draw a smooth glowing broadcast ribbon over the frame."""
    out = frame_bgr.copy()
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

    # Blend soft outer halo + crisp inner ribbon
    out = cv2.addWeighted(glow_overlay, 0.32, out, 0.68, 0)
    out = cv2.addWeighted(core_overlay, 0.92, out, 0.08, 0)

    # Highlight current clubhead marker position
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
) -> tuple[np.ndarray, np.ndarray, tuple[int, int] | None]:
    """Decode a single calibration frame and return (annotated_rgb, mask_rgb, centroid)."""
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

        preview_bgr = frame_bgr.copy()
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
        # Ensure even dimensions for video encoders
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
    max_dim: int = 960,
    max_frames: int = 450,
) -> TrackingResult:
    """Track clubhead tape across a swing video and render WebM (for browser playback) + MP4 (for download)."""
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
                    # Light EMA keeps high-speed clubhead motion responsive while removing pixel jitter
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
        )
        composite_rgb = cv2.cvtColor(full_arc_bgr, cv2.COLOR_BGR2RGB)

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
        )
    finally:
        for p in (in_path, webm_path, mp4_path):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


def generate_demo_swing_video(tape_preset_name: str = "Neon Green") -> bytes:
    """Synthesize a clean 2.2-second golf swing clip with a glowing neon tape marker on the clubhead."""
    width, height = 640, 480
    fps = 30.0
    n_frames = 66

    # Pick BGR marker color matching the chosen tape preset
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
        shoulder = (310, 195)
        hip = (305, 285)
        ball_pos = (335, 408)

        for i in range(n_frames):
            t = i / float(n_frames - 1)
            img = np.full((height, width, 3), (28, 38, 32), dtype=np.uint8)
            # Turf & range mat
            cv2.rectangle(img, (0, 395), (width, height), (34, 68, 44), -1)
            cv2.line(img, (0, 395), (width, 395), (65, 105, 76), 2)

            # Golf ball (flies off after impact at t=0.68)
            if t < 0.68:
                cv2.circle(img, ball_pos, 6, (240, 245, 245), -1, lineType=cv2.LINE_AA)

            # Swing arc angle: Address (pi/2) -> Top (-0.78*pi) -> Impact (pi/2) -> Finish (-0.35*pi)
            if t <= 0.42:
                # Backswing
                u = t / 0.42
                ease = 0.5 - 0.5 * np.cos(np.pi * u)
                angle = (0.52 * np.pi) - ease * (1.28 * np.pi)
                radius = 212.0 - 24.0 * np.sin(np.pi * u)
            elif t <= 0.70:
                # Downswing (shallower inside slot)
                u = (t - 0.42) / 0.28
                ease = u * u * (3.0 - 2.0 * u)
                angle = (-0.76 * np.pi) + ease * (1.28 * np.pi)
                radius = 192.0 + 22.0 * ease
            else:
                # Follow-through
                u = (t - 0.70) / 0.30
                ease = 1.0 - (1.0 - u) ** 2
                angle = (0.52 * np.pi) + ease * (1.15 * np.pi)
                radius = 214.0 - 28.0 * ease

            cx = int(round(shoulder[0] + radius * np.cos(angle)))
            cy = int(round(shoulder[1] + radius * np.sin(angle)))
            hx = int(round(shoulder[0] + 0.42 * radius * np.cos(angle)))
            hy = int(round(shoulder[1] + 0.42 * radius * np.sin(angle)))

            # Golfer silhouette (neutral slate so only the clubhead tape pops)
            cv2.circle(img, (312, 148), 22, (125, 138, 132), -1, lineType=cv2.LINE_AA)
            cv2.line(img, shoulder, hip, (125, 138, 132), 14, lineType=cv2.LINE_AA)
            cv2.line(img, hip, (280, 405), (110, 122, 118), 11, lineType=cv2.LINE_AA)
            cv2.line(img, hip, (332, 405), (110, 122, 118), 11, lineType=cv2.LINE_AA)
            cv2.line(img, shoulder, (hx, hy), (145, 158, 152), 8, lineType=cv2.LINE_AA)

            # Club shaft + taped clubhead
            cv2.line(img, (hx, hy), (cx, cy), (195, 202, 205), 3, lineType=cv2.LINE_AA)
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
