"""Pure-Python Tour Mental Coach & Pre-Shot Routine Builder Engine."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


THINK_BOX_STEPS: List[str] = [
    "1. Check wind, lie & real carry distance.",
    "2. Pick ONE tiny target (never 'don't go left').",
    "3. Commit 100% to one club & swing shape.",
]

PLAY_BOX_STEPS: List[str] = [
    "1. Set grip — rotate & realign dead square.",
    "2. Lock dominant eye 1\" ahead (irons) / back of ball (driver).",
    "3. Zero swing thoughts — Turn -> Drop -> Post.",
]

FLUSH_PROMPTS: List[str] = [
    "The next golf ball has zero memory of your last shot.",
    "10 seconds up — park the double, stick to your routine on the next tee.",
    "Don't bring a bogey onto a fresh tee box. Fresh breath, tiny target.",
    "Commit 100% or step away and reset. Zero half-hearted swings.",
    "Bad swings happen when you skip the Play Box. Back to your checklist.",
    "Drop your shoulders on the exhale — let leverage and gravity swing it.",
]

TRIGGER_PRESETS: List[str] = [
    "Exhale + Grip Squeeze & Release (Cross the Line)",
    "One Practice Rehearsal + Step In On Purpose",
    "Glove Velcro Snap -> Play Box Only",
    "Towel Wipe -> Deep Belly Breath -> Go",
]

SWING_CUE_PRESETS: List[str] = [
    "Turn -> Drop -> Post",
    "Strong Lead · Zero Flip",
    "Load X · Fire Back-Lead Heel",
    "Blade 1\" Ahead · Smooth Finish",
    "Brush Grass · Quiet Hands",
]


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


def summarize_commitment(records: Dict[int, bool]) -> RoutineSummary:
    """Summarize per-hole pre-shot routine adherence across logged holes."""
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
        grade = "Tour Locked (90%+)"
    elif pct >= 75.0:
        grade = "Solid (75–89%)"
    else:
        grade = "Refocus (<75%)"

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
    eye_focus: str = "Lock Lead Eye 1\" ahead (irons) / back of ball (driver)",
    flush_rule: str = FLUSH_PROMPTS[0],
) -> PreShotRoutine:
    """Build a normalized PreShotRoutine with safe fallbacks for empty fields."""
    return PreShotRoutine(
        player_name=player_name.strip() or "Player",
        think_steps=_clean_steps(think_steps or [], THINK_BOX_STEPS),
        crossing_trigger=crossing_trigger.strip() or TRIGGER_PRESETS[0],
        play_steps=_clean_steps(play_steps or [], PLAY_BOX_STEPS),
        active_cue=active_cue.strip() or SWING_CUE_PRESETS[0],
        eye_focus=eye_focus.strip() or "Lock dominant eye on tiny target",
        flush_rule=flush_rule.strip() or FLUSH_PROMPTS[0],
    )


def format_routine_card(routine: PreShotRoutine) -> str:
    """Format a printable / pocket-ready Pre-Shot Routine card."""
    think_block = "\n".join(f"  - {s}" for s in routine.think_steps)
    play_block = "\n".join(f"  - {s}" for s in routine.play_steps)
    return (
        f"RUSTY'S SWING LAB — POCKET PRE-SHOT ROUTINE\n"
        f"==========================================\n"
        f"Player: {routine.player_name}\n"
        f"Active Swing Cue: {routine.active_cue}\n"
        f"Eye Focus: {routine.eye_focus}\n\n"
        f"1. THINK BOX (Behind the Ball — Decision & Commitment)\n"
        f"{think_block}\n\n"
        f"2. CROSS THE LINE TRIGGER\n"
        f"  -> {routine.crossing_trigger}\n\n"
        f"3. PLAY BOX (Over the Ball — Target & Motion Only)\n"
        f"{play_block}\n\n"
        f"4. 10-SECOND FLUSH RULE (After Any Miss)\n"
        f"  -> {routine.flush_rule}\n"
    )
