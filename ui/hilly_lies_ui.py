"""Tricky & Sloped Lies Interactive Tab (Ball Below/Above Feet, Uphill & Downhill)."""
from __future__ import annotations

import streamlit as st

from lab import biometrics as B
from lab import hilly_lies as HL
from ui.mental_builder import render_active_mind_cue


def _hilly_lie_svg_html(plan: HL.HillyLiePlan) -> str:
    """Render a stick-figure-free 2-panel SVG blueprint: Overhead Aim/Curve Map + Slope/Stance/Grip Gauge."""
    # 1. Overhead Aim & Curve geometry (viewBox 0 0 300 225)
    # Pin at (150, 38), Tee/Fairway Ball at (150, 194)
    # If curve_sign == +1 (ball curves Right), we AIM LEFT (x < 150) and curve Right back to pin (150, 38).
    px_per_m = 4.2
    aim_shift = max(14.0, min(78.0, plan.aim_offset_m * px_per_m))
    aim_x = 150.0 - (plan.curve_sign * aim_shift)
    aim_y = 42.0
    # Quadratic Bezier control point pulls toward the aim line so the yellow shot tracer starts down the aim line
    ctrl_x = 150.0 - (plan.curve_sign * aim_shift * 1.12)
    ctrl_y = 104.0

    aim_lbl_x = max(58.0, min(242.0, aim_x))
    slope_arrow = "LOW SIDE OF HILL ->" if plan.curve_sign > 0 else "<- LOW SIDE OF HILL"

    # 2. Slope Cross-Section & Stance / Grip Gauge (viewBox 0 0 320 225)
    is_right = plan.swing_side == "Right"
    lead_lbl = "LEFT (LEAD)" if is_right else "RIGHT (LEAD)"
    trail_lbl = "RIGHT (TRAIL)" if is_right else "LEFT (TRAIL)"

    # Stance shoes: Lead shoe at x=104, Trail shoe at x=184 (center=144)
    if "FORWARD" in plan.ball_position.upper():
        ball_stance_x = 124 if is_right else 164
        ball_pos_short = "1 BALL FORWARD"
        lead_wt_op, trail_wt_op = ("0.38", "0.88")
        wt_badge = "WEIGHT: 60% TRAIL FOOT"
    elif "BACK" in plan.ball_position.upper() and plan.lie_type == "Downhill Lie":
        ball_stance_x = 164 if is_right else 124
        ball_pos_short = "1 BALL BACK"
        lead_wt_op, trail_wt_op = ("0.92", "0.32")
        wt_badge = "WEIGHT: 65% LEAD FOOT"
    else:
        ball_stance_x = 144
        ball_pos_short = "CENTER STANCE"
        lead_wt_op, trail_wt_op = ("0.65", "0.65")
        wt_badge = "BALLS OF FEET" if plan.lie_type == "Ball Above Feet" else "SIT INTO KNEES (50/50)"

    if not is_right:
        # Mirror shoe labels cleanly when Left-handed: put Right (Lead) on right side or keep target-left consistent
        # Keep target to the LEFT of stance gauge (<- TARGET), so Lead foot is always left shoe (x=104)!
        ball_stance_x = 124 if "FORWARD" in plan.ball_position.upper() else (
            164 if ("BACK" in plan.ball_position.upper() and plan.lie_type == "Downhill Lie") else 144
        )

    # Slope profile polygon (top half of panel 2: y from 20..102, x from 16..228)
    if plan.lie_type == "Ball Below Feet":
        turf_poly = "18,46 115,48 224,92 224,104 18,104"
        turf_top = "18,46 115,48 224,92"
        slope_ball_cx, slope_ball_cy = (192, 74)
        stance_mark_x, stance_mark_y = (68, 43)
        slope_caption = "FEET HIGH · BALL DROPS BELOW"
        grip_marker_y = 36  # Top of grip
        grip_tag = "FULL LENGTH"
    elif plan.lie_type == "Ball Above Feet":
        turf_poly = "18,90 118,86 224,40 224,104 18,104"
        turf_top = "18,90 118,86 224,40"
        slope_ball_cx, slope_ball_cy = (190, 50)
        stance_mark_x, stance_mark_y = (68, 84)
        slope_caption = "FEET LOW · BALL HIGH ON BANK"
        grip_marker_y = 64  # Choked down 1.5-2"
        grip_tag = "CHOKE DOWN"
    elif plan.lie_type == "Uphill Lie":
        # Target is <- LEFT, so uphill rises toward left!
        turf_poly = "18,42 224,92 224,104 18,104"
        turf_top = "18,42 224,92"
        slope_ball_cx, slope_ball_cy = (96, 56)
        stance_mark_x, stance_mark_y = (145, 70)
        slope_caption = "UPHILL RAMP (<- TARGET UP SLOPE)"
        grip_marker_y = 42
        grip_tag = "STD GRIP"
    else:  # Downhill Lie
        # Target is <- LEFT, so downhill drops toward left!
        turf_poly = "18,92 224,42 224,104 18,104"
        turf_top = "18,92 224,42"
        slope_ball_cx, slope_ball_cy = (146, 55)
        stance_mark_x, stance_mark_y = (120, 64)
        slope_caption = "DOWNHILL SKI-SLOPE (<- TARGET DOWN)"
        grip_marker_y = 50
        grip_tag = "CHOKE 0.5-1\""

    return f"""
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:12px;background:#0D1813;border:1px solid #243B31;border-radius:14px;padding:12px;color:#F1F5F9;font-family:system-ui,-apple-system,sans-serif;">
  <div style="background:#122019;border:1px solid #253D32;border-radius:11px;padding:10px;">
    <div style="font-size:11px;font-weight:800;letter-spacing:0.06em;color:#94A3B8;text-transform:uppercase;margin-bottom:4px;">
      1. Overhead Aim &amp; Ball-Curve Map ({plan.swing_side} Swing)
    </div>
    <svg viewBox="0 0 300 225" width="100%" style="display:block;max-height:235px;">
      <!-- Fairway & Putting Green -->
      <rect x="8" y="6" width="284" height="212" rx="10" fill="#0B1611" stroke="#1E352A" stroke-width="1" />
      <ellipse cx="150" cy="44" rx="54" ry="26" fill="#14532D" stroke="#34D399" stroke-width="1.5" />
      <!-- Direct Pin Line (reference) -->
      <line x1="150" y1="194" x2="150" y2="42" stroke="rgba(148,163,184,0.28)" stroke-width="1.5" stroke-dasharray="3,4" />
      <!-- Flagstick -->
      <line x1="150" y1="42" x2="150" y2="16" stroke="#F8FAFC" stroke-width="2" />
      <polygon points="150,16 168,22 150,28" fill="#EF4444" />
      <circle cx="150" cy="42" r="3.5" fill="#F8FAFC" />

      <!-- Dashed Cyan AIM LINE -->
      <line x1="150" y1="194" x2="{aim_x:.1f}" y2="{aim_y:.1f}" stroke="#38BDF8" stroke-width="2.5" stroke-dasharray="6,4" />
      <circle cx="{aim_x:.1f}" cy="{aim_y:.1f}" r="6" fill="none" stroke="#38BDF8" stroke-width="2" />
      <rect x="{aim_lbl_x - 54:.1f}" y="52" width="108" height="17" rx="4" fill="#0B1410" stroke="#38BDF8" stroke-width="1" />
      <text x="{aim_lbl_x:.1f}" y="64" font-size="9" font-weight="800" fill="#7DD3FC" text-anchor="middle">{plan.aim_headline}</text>

      <!-- Glowing Yellow Shot-Tracer Curve back to Flag -->
      <path d="M 150 194 Q {ctrl_x:.1f} {ctrl_y:.1f} 150 42" fill="none" stroke="rgba(250,204,21,0.28)" stroke-width="8" stroke-linecap="round" />
      <path d="M 150 194 Q {ctrl_x:.1f} {ctrl_y:.1f} 150 42" fill="none" stroke="#FACC15" stroke-width="3.5" stroke-linecap="round" />

      <!-- Gravity / Slope Direction Badge -->
      <text x="150" y="138" font-size="9.5" font-weight="800" fill="#FDE68A" text-anchor="middle">{slope_arrow}</text>

      <!-- Golf Ball at Address -->
      <circle cx="150" cy="194" r="6" fill="#FFFFFF" stroke="#34D399" stroke-width="2" />
      <text x="150" y="212" font-size="9.5" font-weight="800" fill="#CBD5E1" text-anchor="middle">YOUR BALL ON SLOPE</text>
    </svg>
  </div>

  <div style="background:#122019;border:1px solid #253D32;border-radius:11px;padding:10px;">
    <div style="font-size:11px;font-weight:800;letter-spacing:0.06em;color:#94A3B8;text-transform:uppercase;margin-bottom:4px;">
      2. Slope Profile, Ball Position &amp; Grip Choke
    </div>
    <svg viewBox="0 0 320 225" width="100%" style="display:block;max-height:235px;">
      <!-- Left Box: Hillside Cross-Section -->
      <rect x="10" y="8" width="224" height="102" rx="8" fill="#0B1611" stroke="#1E352A" stroke-width="1" />
      <text x="122" y="22" font-size="8.5" font-weight="800" fill="#94A3B8" text-anchor="middle">{slope_caption}</text>
      <polygon points="{turf_poly}" fill="rgba(20,83,45,0.65)" />
      <polyline points="{turf_top}" fill="none" stroke="#34D399" stroke-width="3" stroke-linecap="round" />
      <!-- Foot platform badge & ball on slope -->
      <rect x="{stance_mark_x - 22}" y="{stance_mark_y - 12}" width="44" height="14" rx="4" fill="#0F172A" stroke="#38BDF8" stroke-width="1.2" />
      <text x="{stance_mark_x}" y="{stance_mark_y - 2}" font-size="8" font-weight="800" fill="#7DD3FC" text-anchor="middle">FEET</text>
      <circle cx="{slope_ball_cx}" cy="{slope_ball_cy}" r="5.5" fill="#FFFFFF" stroke="#FACC15" stroke-width="2" />

      <!-- Right Box: Grip Choke Meter -->
      <rect x="242" y="8" width="68" height="102" rx="8" fill="#0B1611" stroke="#1E352A" stroke-width="1" />
      <text x="276" y="21" font-size="8" font-weight="800" fill="#94A3B8" text-anchor="middle">GRIP HOLD</text>
      <!-- Club Grip Handle + Steel Shaft -->
      <rect x="271" y="28" width="10" height="52" rx="3" fill="#334155" stroke="#94A3B8" stroke-width="1" />
      <line x1="276" y1="80" x2="276" y2="96" stroke="#CBD5E1" stroke-width="3" />
      <!-- Active Hand Hold Ring -->
      <rect x="265" y="{grip_marker_y}" width="22" height="14" rx="4" fill="rgba(245,158,11,0.28)" stroke="#F59E0B" stroke-width="2" />
      <text x="276" y="105" font-size="7.5" font-weight="800" fill="#FDE68A" text-anchor="middle">{grip_tag}</text>

      <!-- Bottom Box: Overhead Foot Stance & Ball Position -->
      <rect x="10" y="118" width="300" height="100" rx="8" fill="#0B1611" stroke="#1E352A" stroke-width="1" />
      <text x="52" y="133" font-size="8.5" font-weight="800" fill="#34D399">&lt;- TARGET</text>
      <text x="242" y="133" font-size="8.5" font-weight="800" fill="#FDE68A" text-anchor="middle">{wt_badge}</text>

      <!-- Center Stance Reference Line & Active Ball Line -->
      <line x1="144" y1="140" x2="144" y2="206" stroke="rgba(148,163,184,0.28)" stroke-width="1.5" stroke-dasharray="3,3" />
      <line x1="{ball_stance_x}" y1="140" x2="{ball_stance_x}" y2="196" stroke="#FACC15" stroke-width="2" stroke-dasharray="4,3" />
      <circle cx="{ball_stance_x}" cy="146" r="5.5" fill="#FFFFFF" stroke="#FACC15" stroke-width="2" />

      <!-- Lead Shoe (x=104) & Trail Shoe (x=184) -->
      <rect x="90" y="160" width="28" height="44" rx="12" fill="#1E293B" stroke="#38BDF8" stroke-width="2" opacity="{lead_wt_op}" />
      <rect x="170" y="160" width="28" height="44" rx="12" fill="#1E293B" stroke="#34D399" stroke-width="2" opacity="{trail_wt_op}" />
      <text x="104" y="214" font-size="7.5" font-weight="800" fill="#94A3B8" text-anchor="middle">{lead_lbl}</text>
      <text x="184" y="214" font-size="7.5" font-weight="800" fill="#94A3B8" text-anchor="middle">{trail_lbl}</text>
      <text x="256" y="182" font-size="9" font-weight="800" fill="#FACC15" text-anchor="middle">{ball_pos_short}</text>
    </svg>
  </div>
</div>
"""


_LIE_LEVEL_GUIDES = {
    0: (
        "Level 0 · First-Timer Survival Rule",
        "Choke down 1 inch, take a smooth 3/4 swing, and just advance the ball back onto flat fairway — zero hero shots from steep slopes.",
    ),
    1: (
        "Level 1 · Breaking 100 Slope Rule",
        "Tilt your shoulders to match the hill, take 1 extra club uphill (1 less downhill), and aim 10m away from the low side of the slope.",
    ),
    2: (
        "Level 2 · Breaking 90 Curve & Low-Point Control",
        "Pick an exact start line on the Aim Map below and commit to swinging with the slope so gravity brings the ball back toward the target.",
    ),
    3: (
        "Level 3 · Tour Trajectory & Spin Control",
        "Control flight on downhill lies with 3/4 tempo and a lower finish; hold posture on steep sidehill lies to shape predictable approach curves.",
    ),
}


def render_hilly_lies_tab(profile: B.DominanceProfile, max_level: int = 0) -> None:
    """Render the interactive Tricky & Sloped Lies Aim & Setup Lab."""
    st.subheader("⛰️ Tricky & Sloped Lies Lab")
    st.caption(
        f"Zero guesswork on uneven fairways — tailored automatically for your **{profile.swing_side}-Handed** swing."
    )
    render_active_mind_cue("tricky_lies", profile, max_level)
    lvl_title, lvl_tip = _LIE_LEVEL_GUIDES.get(int(max_level), _LIE_LEVEL_GUIDES[0])
    st.info(f"**{lvl_title}:** {lvl_tip}")

    with st.container(border=True):
        lie_choice = (
            st.segmented_control(
                "1. Pick Your Hill / Lie",
                options=list(HL.LIE_TYPES),
                default="Ball Below Feet",
                key="hill_lie_type",
            )
            or "Ball Below Feet"
        )
        c1, c2 = st.columns(2)
        slope_choice = (
            c1.segmented_control(
                "2. Slope Steepness",
                options=list(HL.SLOPE_LEVELS),
                default="Moderate (6°–10°)",
                key="hill_slope_level",
            )
            or "Moderate (6°–10°)"
        )
        club_choice = (
            c2.segmented_control(
                "3. Club in Hand",
                options=list(HL.CLUB_GROUPS),
                default="Mid Iron (8i–6i)",
                key="hill_club_group",
            )
            or "Mid Iron (8i–6i)"
        )

    plan = HL.compute_hilly_lie_plan(
        lie_type=lie_choice,
        slope_level=slope_choice,
        club_group=club_choice,
        swing_side=profile.swing_side,
    )

    st.success(
        f"**{plan.aim_target_cue}.**  \n🧠 *{plan.memory_trick}*",
        title=f"{plan.lie_type} ({profile.swing_side} Swing) → {plan.aim_headline}",
        icon=":material/explore:",
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Where to Aim", plan.aim_headline)
    m2.metric("Expected Curve", plan.ball_flight)
    m3.metric("Club Adjustment", plan.club_adjustment)
    m4.metric("Grip Hold", plan.grip_hold)

    st.html(_hilly_lie_svg_html(plan))

    with st.container(border=True):
        st.markdown(f"### :material/checklist: 4-Step Address Checklist — {plan.lie_type}")
        s1, s2 = st.columns(2)
        with s1:
            st.markdown(f"- **Ball Position:** {plan.ball_position}")
            st.markdown(f"- **Stance & Weight:** {plan.stance_and_weight}")
            st.markdown(f"- **Shoulders & Spine:** {plan.shoulder_spine_tilt}")
        with s2:
            st.markdown(f"- **One Swing Thought:** *{plan.swing_feel}*")
            st.warning(
                plan.common_trap,
                title="#1 Trap to Avoid on This Slope",
                icon=":material/warning:",
            )

    with st.container(border=True):
        st.markdown(f"### :material/table_chart: All 4 Sloped Lies at a Glance ({profile.swing_side}-Handed)")
        rows = HL.all_lies_quick_table(profile.swing_side)
        col_table = {k: [r[k] for r in rows] for k in rows[0]}
        st.table(
            col_table,
            border="horizontal",
            alt=f"Quick reference table of aim direction, ball flight, club choice, and ball position for all four uneven golf lies ({profile.swing_side}-handed)",
        )

        pocket_txt = HL.format_pocket_slope_card(profile.swing_side)
        st.download_button(
            "Download Tricky Lies Pocket Card (.txt)",
            data=pocket_txt.encode("utf-8"),
            file_name=f"tricky_lies_{profile.swing_side.lower()}_handed.txt",
            mime="text/plain",
            icon=":material/download:",
            width="stretch",
            key="dl_hilly_pocket_card",
        )
