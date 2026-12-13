"""Pure-Python Chipping & Putting Curriculum Engine (Beginner Level 0 -> Advanced Level 3)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ShortGameLesson:
    lesson_id: str
    area: str  # "chipping" or "putting"
    level: int
    level_label: str
    title: str
    feel_cue: str
    setup_focus: str
    drill: str
    target_benchmark: str


CHIPPING_LESSONS: List[ShortGameLesson] = [
    ShortGameLesson(
        lesson_id="chip_lvl0_bump",
        area="chipping",
        level=0,
        level_label="Level 0 · First-Timer",
        title="0. Putting-Stroke Bump & Run",
        feel_cue="PUTT WITH A 9-IRON. ZERO WRIST FLIP.",
        setup_focus="Stand narrow, handle slightly ahead, stand closer like a putter, 60% weight on lead foot.",
        drill="Drop 10 balls just off the fringe. Brush the turf with your putting shoulders only — let the loft pop it onto the green.",
        target_benchmark="9/10 balls rolling onto the green cleanly (zero chunks or skulls).",
    ),
    ShortGameLesson(
        lesson_id="chip_lvl1_lowpoint",
        area="chipping",
        level=1,
        level_label="Level 1 · Foundations",
        title="1. Low-Point Toe-Down Chip",
        feel_cue="WEIGHT LEAD FOOT. STARE 1\" AHEAD.",
        setup_focus="Ball back-center, 70% weight parked on lead leg, shaft slightly upright so heel lifts a hair.",
        drill="Put a tee or coin 1 inch in front of the ball. Lock your dominant eye on the coin and clip the ball first.",
        target_benchmark="8/10 balls inside a 6-foot circle from 10 paces off the edge.",
    ),
    ShortGameLesson(
        lesson_id="chip_lvl2_rule12",
        area="chipping",
        level=2,
        level_label="Level 2 · X-Force & Whip",
        title="2. Landing-Spot & Rule of 12 Control",
        feel_cue="PICK THE SPOT. LET LOFT DO THE REST.",
        setup_focus="Same repeating swing speed; switch clubs (PW / 9i / 8i / 7i) instead of trying to swing harder or softer.",
        drill="Place a towel 3 paces onto the green. Hit 10 balls with 56°, PW, 9i, and 8i landing on the exact towel and watch the roll-out ratios.",
        target_benchmark="7/10 up-and-down conversions inside 6 ft on flat greens.",
    ),
    ShortGameLesson(
        lesson_id="chip_lvl3_pitch_bunker",
        area="chipping",
        level=3,
        level_label="Level 3 · Tour Post-Up",
        title="3. Soft Bounce Pitch & Greenside Bunker Splash",
        feel_cue="USE THE BOUNCE. SLAP THE SAND / TURF.",
        setup_focus="Open face slightly before gripping, handle neutral (no forward press), turn chest through so trail shoulder passes under.",
        drill="Draw a line in the bunker 2 inches behind the ball; splash the sand past the line with full chest turn to the finish.",
        target_benchmark="8/10 out in one & inside 10 ft from bunker or tight pitch lies.",
    ),
]


PUTTING_LESSONS: List[ShortGameLesson] = [
    ShortGameLesson(
        lesson_id="putt_lvl0_pendulum",
        area="putting",
        level=0,
        level_label="Level 0 · First-Timer",
        title="0. Quiet-Head Shoulder Pendulum",
        feel_cue="ROCK THE TRIANGLE. LISTEN FOR THE DROP.",
        setup_focus="Elbows relaxed against ribs, eyes calm, keep nose still until 1 second after impact.",
        drill="Count 'tick-tock' on 10 straight 4-footers without peeking at the hole until you hear the cup (or count to two).",
        target_benchmark="8/10 solid center-face strikes with zero head peek.",
    ),
    ShortGameLesson(
        lesson_id="putt_lvl1_eyeline",
        area="putting",
        level=1,
        level_label="Level 1 · Foundations",
        title="1. Dominant Eye-Line & 3-Foot Gate",
        feel_cue="BALL UNDER DOMINANT EYE. ROLL THROUGH GATE.",
        setup_focus="Drop a ball from your dominant eye bridge so it lands right over the ball; align face first, then feet.",
        drill="Place two tees just wider than your putter head (or ball) 10 inches ahead of a 3-foot putt. Roll 10 clean through the gate.",
        target_benchmark="9/10 cleanly through the tee gate without clipping a tee.",
    ),
    ShortGameLesson(
        lesson_id="putt_lvl2_lag",
        area="putting",
        level=2,
        level_label="Level 2 · X-Force & Whip",
        title="2. Speed Ladder & Lag Circle (20–40 ft)",
        feel_cue="LOOK AT HOLE. MATCH STROKE LENGTH TO PACE.",
        setup_focus="Take 2 practice strokes looking straight at the target cup so your brain calibrates distance naturally.",
        drill="Lay an alignment stick 2 feet behind the hole. Putt 10 balls from 25–35 ft: stop every ball past the hole and short of the stick.",
        target_benchmark="9/10 inside a 3-foot radius (zero 3-putts).",
    ),
    ShortGameLesson(
        lesson_id="putt_lvl3_pressure",
        area="putting",
        level=3,
        level_label="Level 3 · Tour Post-Up",
        title="3. Low-Side Read & Pressure Closing Routine",
        feel_cue="FIND THE LOW POINT. COMMIT TO HIGH EDGE.",
        setup_focus="Read slope from behind the hole + low side first; pick an aim spot 12 inches in front of the ball and trust speed.",
        drill="Around-the-clock 4-footers (4 angles around a sloping cup): must make 8 in a row to leave the practice green.",
        target_benchmark="8/8 consecutive pressure 4-footers before heading to the 1st tee.",
    ),
]


# Rule of 12 table: (club_name, multiplier_total_over_carry)
# Total paces = carry_paces * (12 - loft_number_factor)?
# Classic Rule of 12: roll_ratio = (12 - club_num), carry_ratio = 1 -> total = carry * (13 - club_num)?
# Standard golf Rule of 12:
#   56° / SW (11): 1 carry : 1 roll (ratio 1:1)
#   PW (10):       1 carry : 2 roll (ratio 1:2)
#   9i (9):        1 carry : 3 roll (ratio 1:3)
#   8i (8):        1 carry : 4 roll (ratio 1:4)
#   7i (7):        1 carry : 5 roll (ratio 1:5)
#   6i (6):        1 carry : 6 roll (ratio 1:6)
_RULE_OF_12_TABLE = [
    ("56° Sand Wedge", 1.0),
    ("50° Gap Wedge", 1.5),
    ("Pitching Wedge (PW)", 2.0),
    ("9 Iron", 3.0),
    ("8 Iron", 4.0),
    ("7 Iron", 5.0),
    ("6 Iron", 6.0),
]

_SLOPE_ROLL_FACTOR = {
    "Flat": 1.0,
    "Uphill": 0.75,   # uphill stops sooner -> plays like needing more roll (lower loft)
    "Downhill": 1.35, # downhill runs out further -> plays like needing less roll (higher loft)
}


def get_chipping_lessons(max_level: int = 3) -> List[ShortGameLesson]:
    """Return chipping lessons unlocked up to `max_level` (0..3)."""
    return [lesson for lesson in CHIPPING_LESSONS if lesson.level <= max_level]


def get_putting_lessons(max_level: int = 3) -> List[ShortGameLesson]:
    """Return putting lessons unlocked up to `max_level` (0..3)."""
    return [lesson for lesson in PUTTING_LESSONS if lesson.level <= max_level]


def rule_of_12_club(
    carry_paces: float,
    roll_paces: float,
    slope: str = "Flat",
) -> Dict[str, object]:
    """Recommend a bump-and-run chipping club using the Rule of 12."""
    carry = max(1.0, float(carry_paces))
    roll = max(0.0, float(roll_paces))
    slope_key = slope if slope in _SLOPE_ROLL_FACTOR else "Flat"
    # Adjust effective roll ratio for slope: downhill rolls ~1.35x farther, so pick a club with smaller base ratio.
    raw_ratio = roll / carry
    effective_target_ratio = raw_ratio / _SLOPE_ROLL_FACTOR[slope_key]

    best_club, best_ratio = min(
        _RULE_OF_12_TABLE,
        key=lambda item: abs(item[1] - effective_target_ratio),
    )
    expected_roll = round(carry * best_ratio * _SLOPE_ROLL_FACTOR[slope_key], 1)

    return {
        "club": best_club,
        "carry_paces": round(carry, 1),
        "requested_roll_paces": round(roll, 1),
        "expected_roll_paces": expected_roll,
        "slope": slope_key,
        "base_ratio": f"1 : {best_ratio:g}",
        "cue": f"Land it {carry:g} paces onto the green with {best_club}; let it release ~{expected_roll:g} paces.",
    }


def summarize_chipping_session(results: List[str]) -> Dict[str, object]:
    """Summarize chipping challenge balls ('Inside 6 ft', 'On Green', 'Missed Green')."""
    total = len(results)
    if total == 0:
        return {
            "balls": 0,
            "inside_6ft": 0,
            "on_green": 0,
            "missed_green": 0,
            "up_down_pct": 0.0,
            "green_pct": 0.0,
            "grade": "Ready to Chip",
        }

    inside = sum(1 for r in results if r == "Inside 6 ft")
    on_green = sum(1 for r in results if r == "On Green")
    missed = sum(1 for r in results if r == "Missed Green")
    up_down_pct = round((inside / total) * 100.0, 1)
    green_pct = round(((inside + on_green) / total) * 100.0, 1)

    if up_down_pct >= 70.0:
        grade = "Tour Scrambler (70%+)"
    elif green_pct >= 80.0:
        grade = "Solid Green Control"
    else:
        grade = "Focus on Low Point"

    return {
        "balls": total,
        "inside_6ft": inside,
        "on_green": on_green,
        "missed_green": missed,
        "up_down_pct": up_down_pct,
        "green_pct": green_pct,
        "grade": grade,
    }


def summarize_putting_session(made: int, attempts: int) -> Dict[str, object]:
    """Summarize putting make rate and grade."""
    safe_attempts = max(0, int(attempts))
    safe_made = max(0, min(int(made), safe_attempts))
    if safe_attempts == 0:
        return {"made": 0, "attempts": 0, "make_pct": 0.0, "grade": "Start Putting"}

    pct = round((safe_made / safe_attempts) * 100.0, 1)
    if pct >= 80.0:
        grade = "Hot Putter (80%+)"
    elif pct >= 55.0:
        grade = "Solid Roll (55–79%)"
    else:
        grade = "Check Eye Line & Pace"

    return {
        "made": safe_made,
        "attempts": safe_attempts,
        "make_pct": pct,
        "grade": grade,
    }
