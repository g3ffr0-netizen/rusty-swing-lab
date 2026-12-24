"""Pure-Python Progressive Mental Game Coach Engine (Level 0 First-Timer -> Level 3 Tour)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Side Interpolation & Curated Progressive Library (Zero Negative / Jargon Copy)
# ---------------------------------------------------------------------------

BREATH_RESETS: List[str] = [
    "Box Breathing (4-4-4-4) — Inhale 4s · Hold 4s · Exhale 4s · Hold 4s",
    "Calm Breath (4-4-4) — Inhale 4s · Hold 4s · Exhale 4s",
    "One Big Shoulder-Drop Exhale — Deep belly breath, drop shoulders",
]

BAD_SHOT_RESETS: List[str] = [
    "Club in Bag = Shot Is Dead",
    "Glove Velcro Flush — undo glove, exhale, fresh hole",
    "10-Yard Rule — 10 paces past the shot, it's history",
    "Next Ball Has Zero Memory",
]

_START_TRIGGER_TEMPLATES: Dict[int, List[str]] = {
    0: [
        "{lead_side} Heel Stomp",
        "Soft Grip Squeeze & Release",
        "Smooth '1-2' Rhythm",
    ],
    1: [
        "Settle Feet & Smooth Takeaway",
    ],
    2: [
        "Exhale & Go (Cross the Line)",
    ],
    3: [
        "Quiet Eye Lock -> Exhale & Go",
    ],
}

_SWING_FEEL_TEMPLATES: Dict[int, List[str]] = {
    0: [
        "X-Load -> {lead_side} Heel Stomp -> Hold Balanced Finish",
        "Turn Back -> Swing Through -> Hold Finish 2s",
        "Smooth Load -> Let the Ball Get in the Way",
    ],
    1: [
        "Big Safe Target -> Smooth Tempo -> Tall Finish",
        "Brush Grass Ahead -> Belt Buckle to Target",
    ],
    2: [
        "Turn -> Drop -> Post on {lead_side} Leg",
        "Commit to Target Window -> Full Balanced Finish",
    ],
    3: [
        "Quiet Eye Lock -> Target Picture -> Free Unwind",
        "Reframe Nerves as Fuel -> Commit to Micro-Target",
    ],
}

# Positive target language only (used at Level 2-3 Think Box)
THINK_BOX_STEPS: List[str] = [
    "1. Check wind, lie & real carry distance.",
    "2. Pick one clear target window on the green or fairway.",
    "3. Commit 100% to one club & shot shape.",
]

PLAY_BOX_STEPS: List[str] = [
    "Picture your target window, feel one calm cue, and swing to a balanced finish.",
]

# Backwards-compatible aliases kept clean (zero banned phrases)
FLUSH_PROMPTS: List[str] = list(BAD_SHOT_RESETS)
TRIGGER_PRESETS: List[str] = [t.format(lead_side="Left", trail_side="Right") for lvl in range(4) for t in _START_TRIGGER_TEMPLATES[lvl]]
SWING_CUE_PRESETS: List[str] = [f.format(lead_side="Left", trail_side="Right") for lvl in range(4) for f in _SWING_FEEL_TEMPLATES[lvl]]


def get_side_labels(swing_side: str) -> Tuple[str, str]:
    """Return (lead_side, trail_side) for Right or Left swingers."""
    if str(swing_side).strip().lower() == "left":
        return "Right", "Left"
    return "Left", "Right"


def interpolate_side(text: str, swing_side: str) -> str:
    """Replace {lead_side} and {trail_side} placeholders cleanly."""
    lead, trail = get_side_labels(swing_side)
    return text.replace("{lead_side}", lead).replace("{trail_side}", trail)


def flip_side_text(text: str, new_swing_side: str) -> str:
    """Flip stored Left/Right Heel Stomp or Leg cues when the user toggles Swing Side."""
    lead, _ = get_side_labels(new_swing_side)
    other = "Right" if lead == "Left" else "Left"
    out = text
    out = out.replace(f"{other} Heel Stomp", f"{lead} Heel Stomp")
    out = out.replace(f"on {other} Leg", f"on {lead} Leg")
    return out


def get_start_triggers(level: int, swing_side: str = "Right") -> List[str]:
    """Return progressive start-down triggers unlocked up to `level`, auto-flipped for `swing_side`."""
    clamped = max(0, min(3, int(level)))
    out: List[str] = []
    for lvl in range(clamped + 1):
        for tpl in _START_TRIGGER_TEMPLATES[lvl]:
            out.append(interpolate_side(tpl, swing_side))
    return out


def get_swing_feels(level: int, swing_side: str = "Right") -> List[str]:
    """Return progressive swing/finish feels unlocked up to `level` (higher levels keep L0-L1 resets)."""
    clamped = max(0, min(3, int(level)))
    out: List[str] = []
    for lvl in range(clamped + 1):
        for tpl in _SWING_FEEL_TEMPLATES[lvl]:
            out.append(interpolate_side(tpl, swing_side))
    return out


def default_mind_selections(swing_side: str = "Right", level: int = 0) -> Dict[str, str]:
    """Sensible defaults so cross-tab cues work immediately even before opening Mind Coach."""
    return {
        "breath_reset": BREATH_RESETS[0],
        "start_trigger": get_start_triggers(level, swing_side)[0],
        "active_feel": get_swing_feels(level, swing_side)[0],
        "bad_shot_reset": BAD_SHOT_RESETS[0],
    }


def format_tab_mind_cue(
    tab_key: str,
    *,
    selections: Dict[str, str],
    swing_side: str = "Right",
    dominant_eye: str = "Left",
    level: int = 0,
) -> str:
    """Format a slim, tab-appropriate 1-line Mind Coach cue strip for any of the 5 Lab tabs."""
    defaults = default_mind_selections(swing_side, level)
    breath = (selections.get("breath_reset") or defaults["breath_reset"]).split("—")[0].strip()
    trigger = flip_side_text(selections.get("start_trigger") or defaults["start_trigger"], swing_side)
    feel = flip_side_text(selections.get("active_feel") or defaults["active_feel"], swing_side)
    lvl = max(0, min(3, int(level)))

    key = tab_key.strip().lower()
    if key == "full_swing":
        return f"🧠 **Mind Cue:** {breath} → **{trigger}** → *{feel}*"
    if key == "tricky_lies":
        return f"🧠 **Mind Cue:** {breath} → Commit 100% to your balance & hold a smooth finish (*{feel}*)"
    if key == "chipping":
        eye_note = f" · Lock **{dominant_eye} Eye** on landing spot" if lvl >= 1 else ""
        return f"🧠 **Mind Cue:** {breath} → Calm tempo, pick one soft landing spot{eye_note}"
    if key == "putting":
        eye_note = (
            f" · **{dominant_eye} Eye** Quiet Eye lock on start line"
            if lvl >= 3
            else (f" · **{dominant_eye} Eye** over start line" if lvl >= 1 else "")
        )
        return f"🧠 **Mind Cue:** {breath} → Smooth pace, picture the ball dying into the cup{eye_note}"
    return f"🧠 **Mind Cue:** {breath} → *{feel}*"


@dataclass(frozen=True)
class RoutineSummary:
    tracked_holes: int
    committed_holes: int
    skipped_holes: int
    pct: float
    current_streak: int
    grade: str


@dataclass(frozen=True)
class PreShotRoutine:
    player_name: str
    think_steps: List[str]
    crossing_trigger: str
    play_steps: List[str]
    active_cue: str
    eye_focus: str
    flush_rule: str
    breath_reset: str = BREATH_RESETS[0]


def summarize_commitment(records: Dict[int, bool]) -> RoutineSummary:
    """Summarize per-hole pre-shot commitment across logged holes (low-pressure grading)."""
    if not records:
        return RoutineSummary(
            tracked_holes=0,
            committed_holes=0,
            skipped_holes=0,
            pct=0.0,
            current_streak=0,
            grade="Start Tracking",
        )

    ordered_holes = sorted(records.keys())
    committed = sum(1 for h in ordered_holes if records[h])
    tracked = len(ordered_holes)
    skipped = tracked - committed
    pct = round((committed / tracked) * 100.0, 1)

    streak = 0
    for h in reversed(ordered_holes):
        if records[h]:
            streak += 1
        else:
            break

    if pct >= 90.0:
        grade = "Locked In (90%+)"
    elif pct >= 75.0:
        grade = "Solid (75–89%)"
    else:
        grade = "Building Habit (<75%)"

    return RoutineSummary(
        tracked_holes=tracked,
        committed_holes=committed,
        skipped_holes=skipped,
        pct=pct,
        current_streak=streak,
        grade=grade,
    )


def _clean_steps(steps: List[str], fallback: List[str]) -> List[str]:
    cleaned = [s.strip() for s in steps if str(s).strip()]
    return cleaned if cleaned else list(fallback)


def build_routine(
    player_name: str = "Player",
    think_steps: List[str] | None = None,
    crossing_trigger: str = TRIGGER_PRESETS[0],
    play_steps: List[str] | None = None,
    active_cue: str = SWING_CUE_PRESETS[0],
    eye_focus: str = "Lock dominant eye on target",
    flush_rule: str = BAD_SHOT_RESETS[0],
    breath_reset: str = BREATH_RESETS[0],
) -> PreShotRoutine:
    """Build a normalized PreShotRoutine with safe fallbacks for empty fields."""
    return PreShotRoutine(
        player_name=player_name.strip() or "Player",
        think_steps=_clean_steps(think_steps or [], THINK_BOX_STEPS),
        crossing_trigger=crossing_trigger.strip() or TRIGGER_PRESETS[0],
        play_steps=_clean_steps(play_steps or [], PLAY_BOX_STEPS),
        active_cue=active_cue.strip() or SWING_CUE_PRESETS[0],
        eye_focus=eye_focus.strip() or "Lock dominant eye on target",
        flush_rule=flush_rule.strip() or BAD_SHOT_RESETS[0],
        breath_reset=breath_reset.strip() or BREATH_RESETS[0],
    )


def format_routine_card(routine: PreShotRoutine, level: Optional[int] = None) -> str:
    """Format a printable / pocket-ready card adapted cleanly to Progression Level (0-3)."""
    if level is not None and int(level) <= 1:
        target_line = (
            "Pick the widest patch of safe green grass."
            if int(level) == 1
            else "Let the ball just get in the way."
        )
        return (
            f"SWING LAB — TEE-BOX POCKET CARD (LEVEL {int(level)})\n"
            f"==========================================\n"
            f"Player: {routine.player_name}\n\n"
            f"1. BEHIND THE BALL (BREATH)\n"
            f"  -> {routine.breath_reset}\n"
            f"  -> {target_line}\n\n"
            f"2. START-DOWN TRIGGER\n"
            f"  -> {routine.crossing_trigger}\n\n"
            f"3. SWING / FINISH FEEL (OVER THE BALL)\n"
            f"  -> {routine.active_cue}\n\n"
            f"4. PHONE-FREE BAD-SHOT RESET\n"
            f"  -> {routine.flush_rule}\n"
        )

    think_block = "\n".join(f"  - {s}" for s in routine.think_steps)
    play_block = "\n".join(f"  - {s}" for s in routine.play_steps)
    lvl_tag = f" (LEVEL {int(level)})" if level is not None else ""
    return (
        f"SWING LAB — POCKET PRE-SHOT ROUTINE{lvl_tag}\n"
        f"==========================================\n"
        f"Player: {routine.player_name}\n"
        f"Breath Reset: {routine.breath_reset}\n"
        f"Active Swing Feel: {routine.active_cue}\n"
        f"Eye Focus: {routine.eye_focus}\n\n"
        f"1. THINK BOX (Behind the Ball — Plan & Commit)\n"
        f"{think_block}\n\n"
        f"2. CROSS THE LINE TRIGGER\n"
        f"  -> {routine.crossing_trigger}\n\n"
        f"3. PLAY BOX (Over the Ball — Target & Feel Only)\n"
        f"{play_block}\n\n"
        f"4. PHONE-FREE BAD-SHOT RESET\n"
        f"  -> {routine.flush_rule}\n"
    )
