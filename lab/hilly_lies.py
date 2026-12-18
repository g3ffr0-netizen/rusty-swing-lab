"""Mangrove Mountain Hilly & Uneven Lies Address Engine (Ball Below/Above Feet, Uphill & Downhill)."""
from __future__ import annotations

from dataclasses import dataclass

LIE_TYPES: tuple[str, ...] = (
    "Ball Below Feet",
    "Ball Above Feet",
    "Uphill Lie",
    "Downhill Lie",
)

SLOPE_LEVELS: tuple[str, ...] = (
    "Mild (3°–5°)",
    "Moderate (6°–10°)",
    "Steep Mangrove (11°+)",
)

CLUB_GROUPS: tuple[str, ...] = (
    "Wedge / Short Iron (PW–9i)",
    "Mid Iron (8i–6i)",
    "Long Iron / Hybrid / Wood",
)


@dataclass(frozen=True)
class HillyLiePlan:
    """Complete address, aim, club, and ball-flight blueprint for an uneven lie."""

    lie_type: str
    slope_level: str
    club_group: str
    swing_side: str
    aim_headline: str
    aim_direction_word: str
    aim_offset_m: int
    aim_target_cue: str
    ball_flight: str
    curve_sign: int  # +1 = curves Right on overhead map, -1 = curves Left on overhead map
    club_adjustment: str
    grip_hold: str
    ball_position: str
    stance_and_weight: str
    shoulder_spine_tilt: str
    memory_trick: str
    swing_feel: str
    common_trap: str


def _slope_tier(slope_level: str) -> int:
    if slope_level.startswith("Mild"):
        return 0
    if slope_level.startswith("Steep"):
        return 2
    return 1


def _club_tier(club_group: str) -> int:
    if club_group.startswith("Wedge"):
        return 0
    if club_group.startswith("Long"):
        return 2
    return 1


def compute_hilly_lie_plan(
    lie_type: str,
    slope_level: str = "Moderate (6°–10°)",
    club_group: str = "Mid Iron (8i–6i)",
    swing_side: str = "Right",
) -> HillyLiePlan:
    """Compute exact aim direction, offset meters, setup & club adjustments for Right or Left swingers."""
    if swing_side not in {"Right", "Left"}:
        raise ValueError(f"swing_side must be 'Right' or 'Left', got {swing_side!r}")
    if lie_type not in LIE_TYPES:
        raise ValueError(f"Unknown lie_type: {lie_type!r}")

    is_right = swing_side == "Right"
    s_idx = _slope_tier(slope_level)
    c_idx = _club_tier(club_group)

    if lie_type == "Ball Below Feet":
        # Right-hander: slope drops away from toes -> steeper plane tilts spin axis Right (Fade/Push) -> AIM LEFT.
        # Left-hander: mirror -> curves Left -> AIM RIGHT.
        aim_dir = "LEFT" if is_right else "RIGHT"
        flight_dir = "RIGHT (Fade / Push)" if is_right else "LEFT (Fade / Push)"
        curve_sign = 1 if is_right else -1
        base_offsets = [4, 8, 14]
        club_bump = [0, 1, 2][c_idx]
        offset_m = base_offsets[s_idx] + club_bump

        club_adj = (
            "+1 Extra Club (full grip)"
            if s_idx <= 1
            else "+1 to +2 Extra Clubs (3/4 balanced swing)"
        )
        choke_str = "Grip at FULL length (right to the top cap)"
        ball_pos = "Center of stance (standard)"
        stance_wt = "Wider stance + extra knee flex ('sit into the hill'); weight 50/50 centered over arches"
        tilt_str = "More hip hinge from pelvis — keep chest down through impact"
        mem = (
            f"Gravity Rule: The hill drops off to your {('RIGHT' if is_right else 'LEFT')}, "
            f"so the ball peels {('RIGHT' if is_right else 'LEFT')} down the slope — AIM {aim_dir}!"
        )
        feel = "Sit into your knees, hold your chest down an extra half-second, smooth 80% finish."
        trap = "Standing up early out of posture -> cold top or weak push-slice down the hill."

    elif lie_type == "Ball Above Feet":
        # Right-hander: baseball-bat flatter swing tilts loft/spin axis Left (Draw/Hook) -> AIM RIGHT.
        # Note: higher lofted irons tilt D-plane start line even further toward pull/draw side!
        aim_dir = "RIGHT" if is_right else "LEFT"
        flight_dir = "LEFT (Draw / Hook)" if is_right else "RIGHT (Draw / Hook)"
        curve_sign = -1 if is_right else 1
        base_offsets = [5, 9, 15]
        # Short irons tilt start-line left immediately; long clubs hook more in the air -> strong offset across bag
        club_bump = [1, 1, 2][c_idx]
        offset_m = base_offsets[s_idx] + club_bump

        choke_in = '1 inch' if s_idx == 0 else ('1.5 inches' if s_idx == 1 else '2+ inches')
        club_adj = (
            f"Same Club (draw roll offsets {choke_in} choke-down)"
            if s_idx <= 1
            else f"+1 Club & choke down {choke_in} for control"
        )
        choke_str = f"Choke DOWN {choke_in} on the handle"
        ball_pos = "Center (or half-ball back so you don't catch hillside early)"
        stance_wt = "Stand taller; balance on BALLS of your feet (slope tries to tip you onto your heels)"
        tilt_str = "Taller spine — let the club sweep around you on a flatter baseball plane"
        mem = (
            f"Baseball Swing Rule: Flatter plane + hill tilts clubface {('LEFT' if is_right else 'RIGHT')} "
            f"(hooks down the slope behind you) — AIM {aim_dir}!"
        )
        feel = "Choke down, stand tall like a low baseball pitch, and sweep smoothly around your body."
        trap = "Forgetting to choke down -> digging the heel into the bank and snapping the face shut (big hook)."

    elif lie_type == "Uphill Lie":
        # Lead foot is higher than trail foot -> adds effective loft (launches high & short) + slight draw/pull.
        aim_dir = "SLIGHTLY RIGHT" if is_right else "SLIGHTLY LEFT"
        flight_dir = "HIGH & SHORT (slight Left draw)" if is_right else "HIGH & SHORT (slight Right draw)"
        curve_sign = -1 if is_right else 1
        base_offsets = [2, 4, 7]
        offset_m = base_offsets[s_idx]

        extra_clubs = "+1 Extra Club" if s_idx == 0 else ("+1 to +2 Extra Clubs" if s_idx == 1 else "+2 Extra Clubs (9-iron flies like a Gap Wedge!)")
        club_adj = extra_clubs
        choke_str = "Standard grip length (or choke down 0.5\" for balance)"
        ball_pos = "1 Ball FORWARD (toward your higher lead foot)"
        stance_wt = "Wider base; brace 55–60% on TRAIL (downhill) leg so you don't fall backward"
        tilt_str = "Tilt spine & shoulders WITH the hill (lead shoulder higher, trail shoulder lower)"
        mem = (
            f"Launch Ramp Rule: Slope adds loft (high & short) and turns the face slightly "
            f"{('LEFT' if is_right else 'RIGHT')} — take MORE club & aim {aim_dir}!"
        )
        feel = "Match your shoulders to the slope and swing UP the hill — let the extra club do the distance."
        trap = "Leaning into the hill instead of matching it -> jamming the leading edge straight into the bank."

    else:  # Downhill Lie
        # Lead foot is lower than trail foot -> strips loft (low & hot) + slight push/fade down the hill.
        aim_dir = "SLIGHTLY LEFT" if is_right else "SLIGHTLY RIGHT"
        flight_dir = "LOW & RUNNING HOT (slight Right fade)" if is_right else "LOW & RUNNING HOT (slight Left fade)"
        curve_sign = 1 if is_right else -1
        base_offsets = [2, 4, 7]
        offset_m = base_offsets[s_idx]

        less_club = "1 Less Club (more loft)" if s_idx <= 1 else "1–2 Less Clubs (ditch long irons — use hybrid/lofted wood!)"
        club_adj = less_club
        choke_str = "Choke down 0.5–1 inch for crisp turf control"
        ball_pos = "1 Ball BACK of center (low-point shifts upslope toward trail foot)"
        stance_wt = "Set 60–65% weight on your LOWER (lead) foot and keep it there"
        tilt_str = "Tilt shoulders DOWN the hill (lead shoulder lower — NEVER try to scoop it up!)"
        mem = (
            f"Ski-Slope Rule: Slope strips loft (flies low & runs) and leaks slightly "
            f"{('RIGHT' if is_right else 'LEFT')} — take MORE loft, aim {aim_dir}, and chase DOWN the slope!"
        )
        feel = "Shoulders parallel to the downslope — chase the clubhead low down the hill after impact."
        trap = "Trying to 'help/scoop' the ball into the air -> catching the upslope behind the ball (fat) or blading it."

    aim_headline = f"AIM {aim_dir} (~{offset_m} m)"
    side_word = "Left" if "LEFT" in aim_dir else "Right"
    aim_target_cue = f"Start ball ~{offset_m} m {side_word} of flag and let the slope curve it in"

    return HillyLiePlan(
        lie_type=lie_type,
        slope_level=slope_level,
        club_group=club_group,
        swing_side=swing_side,
        aim_headline=aim_headline,
        aim_direction_word=side_word,
        aim_offset_m=offset_m,
        aim_target_cue=aim_target_cue,
        ball_flight=flight_dir,
        curve_sign=curve_sign,
        club_adjustment=club_adj,
        grip_hold=choke_str,
        ball_position=ball_pos,
        stance_and_weight=stance_wt,
        shoulder_spine_tilt=tilt_str,
        memory_trick=mem,
        swing_feel=feel,
        common_trap=trap,
    )


def all_lies_quick_table(swing_side: str = "Right") -> list[dict[str, str]]:
    """Return a clean 4-row reference table for all Mangrove uneven lies for the player's swing side."""
    rows: list[dict[str, str]] = []
    for lt in LIE_TYPES:
        plan = compute_hilly_lie_plan(lt, "Moderate (6°–10°)", "Mid Iron (8i–6i)", swing_side=swing_side)
        rows.append(
            {
                "Hill / Lie": lt,
                "Where to Aim": plan.aim_headline,
                "Ball Flight": plan.ball_flight,
                "Club Choice": plan.club_adjustment,
                "Ball Position": plan.ball_position,
                "Grip": plan.grip_hold,
            }
        )
    return rows


def format_pocket_slope_card(swing_side: str = "Right") -> str:
    """Format a printable / phone-saveable Mangrove Mountain Hilly Lies cheat card."""
    lines = [
        f"=== MANGROVE MOUNTAIN HILLY LIES POCKET CARD ({swing_side.upper()}-HANDED) ===",
        "Gravity Rule: On sidehills, the ball ALWAYS curves toward the low side of the hill!",
        "",
    ]
    for lt in LIE_TYPES:
        p = compute_hilly_lie_plan(lt, "Moderate (6°–10°)", "Mid Iron (8i–6i)", swing_side=swing_side)
        lines.extend(
            [
                f"[{lt.upper()}] -> {p.aim_headline}",
                f"  Flight: {p.ball_flight}",
                f"  Club  : {p.club_adjustment} | Grip: {p.grip_hold}",
                f"  Setup : Ball {p.ball_position} | {p.shoulder_spine_tilt}",
                f"  Feel  : {p.swing_feel}",
                "",
            ]
        )
    return "\n".join(lines).strip() + "\n"
