"""Saved Swings Locker: in-session swing history + portable .json backup/restore (with 4-phase thumbnails)."""
from __future__ import annotations

import base64
import json
from datetime import datetime, timezone
from typing import Any

LOCKER_SCHEMA = "swing-lab-journal"
LOCKER_VERSION = "1.0"
MAX_STORED_SWINGS = 25


def encode_thumb_b64(jpg_bytes: bytes) -> str:
    return base64.b64encode(jpg_bytes).decode("ascii")


def decode_thumb_b64(b64_str: str) -> bytes:
    return base64.b64decode(b64_str.encode("ascii"))


def build_swing_entry(
    *,
    clip_name: str,
    club: str,
    camera_angle: str,
    typical_miss: str,
    review_md: str,
    cue_summary: str,
    tempo_ratio: float | None,
    swing_window_s: float | None,
    phase_jpgs: list[bytes],
    phase_timestamps: list[float],
    phase_labels: list[str],
    saved_at: str | None = None,
) -> dict[str, Any]:
    """Build a compact, JSON-serializable saved swing record."""
    stamp = saved_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    thumbs = [encode_thumb_b64(b) for b in (phase_jpgs or [])[:4] if b]
    return {
        "id": f"sw_{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "saved_at": stamp,
        "clip_name": str(clip_name or "Swing Clip"),
        "club": str(club or "Mid Iron"),
        "camera_angle": str(camera_angle or "Down-the-Line"),
        "typical_miss": str(typical_miss or ""),
        "tempo_ratio": round(float(tempo_ratio), 2) if tempo_ratio is not None else None,
        "swing_window_s": round(float(swing_window_s), 2) if swing_window_s is not None else None,
        "cue_summary": str(cue_summary or ""),
        "review_md": str(review_md or ""),
        "phase_thumbs_b64": thumbs,
        "phase_timestamps": [round(float(t), 2) for t in (phase_timestamps or [])[: len(thumbs)]],
        "phase_labels": [str(lb) for lb in (phase_labels or [])[: len(thumbs)]],
    }


def append_saved_swing(locker: list[dict[str, Any]], entry: dict[str, Any]) -> list[dict[str, Any]]:
    """Prepend newest saved swing and cap locker length to keep session memory light."""
    updated = [entry] + [item for item in locker if item.get("id") != entry.get("id")]
    return updated[:MAX_STORED_SWINGS]


def export_journal_json(locker: list[dict[str, Any]]) -> str:
    """Serialize the golfer's Saved Swings Locker into a portable .json journal."""
    payload = {
        "schema": LOCKER_SCHEMA,
        "version": LOCKER_VERSION,
        "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "swings": locker[:MAX_STORED_SWINGS],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def import_journal_json(raw_text: str) -> list[dict[str, Any]]:
    """Parse and sanitize an uploaded Swing Lab .json journal safely."""
    data = json.loads(raw_text)
    if not isinstance(data, dict) or not isinstance(data.get("swings"), list):
        raise ValueError("Invalid Swing Lab journal file (expected a JSON object with a 'swings' list).")

    cleaned: list[dict[str, Any]] = []
    for raw in data["swings"][:MAX_STORED_SWINGS]:
        if not isinstance(raw, dict):
            continue
        thumbs_raw = raw.get("phase_thumbs_b64") or []
        valid_thumbs: list[str] = []
        for t in thumbs_raw[:4]:
            if isinstance(t, str) and t:
                # Validate base64 integrity
                decode_thumb_b64(t)
                valid_thumbs.append(t)
        cleaned.append(
            {
                "id": str(raw.get("id") or f"sw_{len(cleaned) + 1}"),
                "saved_at": str(raw.get("saved_at") or "Saved Swing"),
                "clip_name": str(raw.get("clip_name") or "Swing Clip"),
                "club": str(raw.get("club") or "Mid Iron"),
                "camera_angle": str(raw.get("camera_angle") or "Down-the-Line"),
                "typical_miss": str(raw.get("typical_miss") or ""),
                "tempo_ratio": float(raw["tempo_ratio"]) if raw.get("tempo_ratio") is not None else None,
                "swing_window_s": float(raw["swing_window_s"]) if raw.get("swing_window_s") is not None else None,
                "cue_summary": str(raw.get("cue_summary") or ""),
                "review_md": str(raw.get("review_md") or ""),
                "phase_thumbs_b64": valid_thumbs,
                "phase_timestamps": [float(x) for x in (raw.get("phase_timestamps") or [])[: len(valid_thumbs)]],
                "phase_labels": [str(x) for x in (raw.get("phase_labels") or [])[: len(valid_thumbs)]],
            }
        )
    return cleaned


def entry_phase_bytes(entry: dict[str, Any]) -> tuple[list[bytes], list[float], list[str]]:
    """Decode stored base64 phase thumbnails back into JPEG bytes for side-by-side comparison."""
    jpgs = [decode_thumb_b64(b) for b in (entry.get("phase_thumbs_b64") or []) if b]
    ts = [float(t) for t in (entry.get("phase_timestamps") or [])[: len(jpgs)]]
    lbls = [str(lb) for lb in (entry.get("phase_labels") or [])[: len(jpgs)]]
    while len(ts) < len(jpgs):
        ts.append(0.0)
    while len(lbls) < len(jpgs):
        lbls.append(f"Phase {len(lbls) + 1}")
    return jpgs, ts, lbls
