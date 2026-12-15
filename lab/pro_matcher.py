"""Pure-Python Tour Pro Body-Profile Matcher & Ghost Archetype Engine for Brad's Swing Lab."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class TourProProfile:
    pro_id: str
    name: str
    height_cm: int
    weight_kg: int
    flexibility: str  # "High", "Moderate", "Tight / Compact"
    dominance_fit: str  # "Cross-Dominant", "Trail-Dominant", "Any"
    lead_eye_bonus: bool
    signature_feel: str
    why_it_works: str
    ghost_style: Dict[str, float]


TOUR_PROS: List[TourProProfile] = [
    TourProProfile(
        pro_id="couples",
        name="Fred Couples",
        height_cm=180,
        weight_kg=84,
        flexibility="Moderate",
        dominance_fit="Cross-Dominant",
        lead_eye_bonus=True,
        signature_feel="Effortless 70% tempo · Strong lead-side pull · Zero tension.",
        why_it_works="Classic left-hand-strong right-handed swinger: lets gravity drop the club into the slot with zero wrist flip.",
        ghost_style={"top_height": 1.02, "backswing_len": 1.0, "address_upright": 0.0, "finish_high": 1.05},
    ),
    TourProProfile(
        pro_id="tiger",
        name="Tiger Woods",
        height_cm=185,
        weight_kg=84,
        flexibility="High",
        dominance_fit="Any",
        lead_eye_bonus=True,
        signature_feel="Lead-eye lock · Rock-steady head · Explosive Little Rock post-up.",
        why_it_works="Left-eye dominant swinging right-handed; keeps the head centered over the strike and posts hard onto the lead leg.",
        ghost_style={"top_height": 1.0, "backswing_len": 1.0, "address_upright": 0.0, "finish_high": 1.0},
    ),
    TourProProfile(
        pro_id="rory",
        name="Rory McIlroy",
        height_cm=175,
        weight_kg=73,
        flexibility="High",
        dominance_fit="Trail-Dominant",
        lead_eye_bonus=False,
        signature_feel="Deep shoulder coil · Athletic squat-and-push · High balanced finish.",
        why_it_works="Compact, athletic frame generating huge speed through ground reaction force and full upper/lower separation.",
        ghost_style={"top_height": 1.06, "backswing_len": 1.08, "address_upright": -0.02, "finish_high": 1.12},
    ),
    TourProProfile(
        pro_id="rahm",
        name="Jon Rahm",
        height_cm=188,
        weight_kg=100,
        flexibility="Tight / Compact",
        dominance_fit="Any",
        lead_eye_bonus=False,
        signature_feel="Short 3/4 backswing · Quiet wrists · Powerful chest turn through.",
        why_it_works="Proves you never need a long backswing: a compact, repeatable top position keeps the club dead on plane.",
        ghost_style={"top_height": 0.84, "backswing_len": 0.78, "address_upright": 0.01, "finish_high": 0.92},
    ),
    TourProProfile(
        pro_id="bryson",
        name="Bryson DeChambeau",
        height_cm=185,
        weight_kg=107,
        flexibility="Moderate",
        dominance_fit="Any",
        lead_eye_bonus=False,
        signature_feel="Single-plane upright hands · Minimal wrist breakdown · Full rotational drive.",
        why_it_works="Higher hands at address align the shaft with the lead arm, simplifying face control for stronger builds.",
        ghost_style={"top_height": 1.08, "backswing_len": 1.02, "address_upright": 0.06, "finish_high": 1.04},
    ),
    TourProProfile(
        pro_id="nelly",
        name="Nelly Korda",
        height_cm=178,
        weight_kg=60,
        flexibility="High",
        dominance_fit="Any",
        lead_eye_bonus=True,
        signature_feel="Textbook rhythm · Thumbs-up to thumbs-up arc · Effortless balance.",
        why_it_works="Lean, fluid lever swing with textbook L-to-L sequencing and zero wasted motion.",
        ghost_style={"top_height": 1.03, "backswing_len": 1.04, "address_upright": -0.01, "finish_high": 1.06},
    ),
]

PRO_BY_ID: Dict[str, TourProProfile] = {p.pro_id: p for p in TOUR_PROS}


def _bmi(height_cm: float, weight_kg: float) -> float:
    h_m = max(1.2, float(height_cm) / 100.0)
    return float(weight_kg) / (h_m * h_m)


def match_tour_pros(
    height_cm: float,
    weight_kg: float,
    flexibility: str = "Moderate",
    dominance_archetype: str = "Cross-Dominant Lead-Side",
    dominant_eye: str = "Left",
    swing_side: str = "Right",
) -> List[Dict[str, object]]:
    """Rank Tour Pro swing archetypes by body proportions, flexibility, and dominance wiring."""
    user_bmi = _bmi(height_cm, weight_kg)
    is_cross = dominance_archetype.startswith("Cross") or dominance_archetype.startswith("Ambidextrous")
    lead_side = "Left" if swing_side == "Right" else "Right"
    is_lead_eye = (dominant_eye == lead_side)

    ranked = []
    for pro in TOUR_PROS:
        pro_bmi = _bmi(pro.height_cm, pro.weight_kg)
        # Height similarity (max 30 pts)
        h_diff = abs(float(height_cm) - pro.height_cm)
        h_score = max(0.0, 30.0 - h_diff * 1.4)

        # Build / BMI similarity (max 30 pts)
        bmi_diff = abs(user_bmi - pro_bmi)
        bmi_score = max(0.0, 30.0 - bmi_diff * 4.0)

        # Flexibility fit (max 25 pts)
        if flexibility == pro.flexibility:
            flex_score = 25.0
        elif "Moderate" in (flexibility, pro.flexibility):
            flex_score = 15.0
        else:
            flex_score = 6.0

        # Dominance & eye wiring fit (max 15 pts)
        dom_score = 8.0
        if pro.dominance_fit == "Cross-Dominant" and is_cross:
            dom_score = 15.0
        elif pro.dominance_fit == "Trail-Dominant" and not is_cross:
            dom_score = 15.0
        elif pro.dominance_fit == "Any":
            dom_score = 12.0
        if pro.lead_eye_bonus and is_lead_eye:
            dom_score = min(15.0, dom_score + 3.0)

        total = round(min(99.0, max(45.0, h_score + bmi_score + flex_score + dom_score)), 0)
        ranked.append({
            "pro": pro,
            "match_pct": int(total),
        })

    ranked.sort(key=lambda item: item["match_pct"], reverse=True)
    return ranked


def pro_ghost_presets_dict() -> Dict[str, Dict[str, object]]:
    """Serialize Tour Pro Ghost modifiers for the HTML5 video overlay."""
    out: Dict[str, Dict[str, object]] = {
        "standard": {
            "label": "Standard Man-in-Black",
            "top_height": 1.0,
            "backswing_len": 1.0,
            "address_upright": 0.0,
            "finish_high": 1.0,
        }
    }
    for p in TOUR_PROS:
        out[p.pro_id] = {"label": p.name, **p.ghost_style}
    return out
