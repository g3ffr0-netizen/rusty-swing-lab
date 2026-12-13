"""Full Swing & Man-in-Black Visual Motion Studio Tab."""
from __future__ import annotations

import json
import streamlit as st

from lab import biometrics as B


def _man_in_black_html(swing_side: str, dominant_eye: str, dominant_hand: str) -> str:
    """Self-contained interactive HTML5/SVG Man-in-Black visual motion studio (zero external URLs)."""
    lessons_json = json.dumps(B.lesson_dict_list())
    side_js = json.dumps(swing_side)
    eye_js = json.dumps(dominant_eye)
    hand_js = json.dumps(dominant_hand)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }}
  body {{ background: #0B1410; color: #F1F5F9; padding: 10px; }}
  .studio {{
    background: linear-gradient(160deg, #0E1914 0%, #111F19 100%);
    border: 1px solid #243B31;
    border-radius: 14px;
    padding: 12px;
  }}
  .lvl-bar {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; align-items: center; }}
  .tab-bar {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }}
  button {{
    cursor: pointer;
    background: #172720;
    color: #CBD5E1;
    border: 1px solid #2D473C;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 700;
    transition: all 0.14s ease;
  }}
  button:hover {{ border-color: #34D399; color: #FFFFFF; }}
  button.active {{ background: #059669; border-color: #34D399; color: #FFFFFF; }}
  button.lvl-active {{ background: #0EA5E9; border-color: #7DD3FC; color: #0B1410; }}
  button.fulcrum-on {{ background: #92400E; border-color: #F59E0B; color: #FEF3C7; }}
  .stage {{
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 12px;
    align-items: stretch;
  }}
  @media (max-width: 720px) {{ .stage {{ grid-template-columns: 1fr; }} }}
  .canvas-card {{
    background: radial-gradient(circle at 50% 30%, #1C2E26 0%, #09110D 85%);
    border: 1px solid #253D32;
    border-radius: 12px;
    padding: 10px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .feel-pill {{
    text-align: center;
    font-size: 18px;
    font-weight: 900;
    letter-spacing: 0.04em;
    color: #34D399;
    margin-bottom: 4px;
  }}
  .phase-sub {{
    text-align: center;
    font-size: 12px;
    color: #94A3B8;
    min-height: 18px;
  }}
  .side-col {{
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  .panel {{
    background: #13201A;
    border: 1px solid #253D32;
    border-radius: 12px;
    padding: 10px;
  }}
  .panel-title {{
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #94A3B8;
    margin-bottom: 6px;
  }}
  .controls {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-top: 10px;
    background: #13201A;
    border: 1px solid #253D32;
    border-radius: 10px;
    padding: 8px 10px;
  }}
  input[type="range"] {{ flex: 1; accent-color: #34D399; min-width: 120px; cursor: pointer; }}
</style>
</head>
<body>
<div class="studio">
  <div class="lvl-bar">
    <span style="font-size:11px;font-weight:800;color:#94A3B8;text-transform:uppercase;">Progression:</span>
    <button id="lvl-0" onclick="setMaxLevel(0)">Level 0 · First-Timer</button>
    <button id="lvl-1" onclick="setMaxLevel(1)">Level 1 · Foundations</button>
    <button id="lvl-2" class="lvl-active" onclick="setMaxLevel(2)">Level 2 · X-Force &amp; Whip</button>
    <button id="lvl-3" onclick="setMaxLevel(3)">Level 3 · Tour Post-Up</button>
    <button id="fulcrumBtn" class="fulcrum-on" style="margin-left:auto;" onclick="toggleFulcrums()">🔥 Fulcrum Points: ON</button>
  </div>

  <div id="lessonTabs" class="tab-bar"></div>

  <div class="stage">
    <div class="canvas-card">
      <div id="feelOverlay" class="feel-pill">SET ONCE. ZERO FLIP.</div>
      <div id="motionCaption" class="phase-sub">Set grip at address. Turn chest back. Pull straight back through.</div>
      <svg id="mibSvg" viewBox="0 0 380 280" width="100%" style="max-height:290px;">
        <!-- Ground line -->
        <line x1="25" y1="248" x2="355" y2="248" stroke="#2D473C" stroke-width="2" />
        <ellipse cx="190" cy="250" rx="85" ry="6" fill="rgba(52,211,153,0.08)" />
        <!-- Ball & target line -->
        <circle id="ballDot" cx="198" cy="244" r="4.5" fill="#F8FAFC" />
        <!-- Swing plane ghost guide -->
        <line id="planeLine" x1="115" y1="78" x2="225" y2="246" stroke="rgba(56,189,248,0.22)" stroke-width="2" stroke-dasharray="5,4" />
        <!-- Man in Black group (mirrors via scaleX if Left swing) -->
        <g id="golferRig">
          <!-- X-Pattern / Ground Force cue arrows -->
          <line id="grfArrow" x1="168" y1="246" x2="168" y2="195" stroke="#34D399" stroke-width="3" stroke-dasharray="4,3" opacity="0" />
          <!-- Back leg (trail) -->
          <polyline id="trailLeg" points="212,155 216,200 218,246" fill="none" stroke="#050806" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" />
          <polyline id="trailLegTrim" points="212,155 216,200 218,246" fill="none" stroke="#334155" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
          <!-- Front leg (lead) -->
          <polyline id="leadLeg" points="172,155 170,200 166,246" fill="none" stroke="#050806" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" />
          <polyline id="leadLegTrim" points="172,155 170,200 166,246" fill="none" stroke="#34D399" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />
          <!-- Fulcrum 0: Little Rock (Posted Lead Leg anchor + brace highlight) -->
          <g id="fulcrumLittleRock">
            <polyline id="rockBrace" points="166,246 170,200 174,156" fill="none" stroke="#34D399" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" opacity="0.35" />
            <circle id="rockOuter" cx="170" cy="200" r="14" fill="rgba(52,211,153,0.16)" stroke="#34D399" stroke-width="2" />
            <circle id="rockInner" cx="170" cy="200" r="5" fill="#34D399" />
          </g>
          <!-- Torso (Man in Black) -->
          <polygon id="torsoPoly" points="168,94 216,94 212,158 172,158" fill="#050806" stroke="#475569" stroke-width="1.6" />
          <!-- Fulcrum shoulder glow -->
          <circle id="hubGlow" cx="172" cy="96" r="8" fill="none" stroke="#38BDF8" stroke-width="2.5" opacity="0" />
          <!-- Fulcrum #1: Lead Shoulder Hub -->
          <g id="fulcrumHub">
            <circle id="hubOuter" cx="172" cy="96" r="13" fill="rgba(56,189,248,0.18)" stroke="#38BDF8" stroke-width="2" />
            <circle id="hubInner" cx="172" cy="96" r="4.5" fill="#38BDF8" />
          </g>
          <!-- Head + Hat brim -->
          <circle id="headCircle" cx="192" cy="68" r="15" fill="#050806" stroke="#64748B" stroke-width="1.6" />
          <line id="chinIndicator" x1="184" y1="73" x2="196" y2="73" stroke="#38BDF8" stroke-width="2.5" opacity="0.9" />
          <!-- Trail Arm -->
          <polyline id="trailArm" points="212,98 206,128 190,145" fill="none" stroke="#111827" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" />
          <!-- Lead Arm (dominant fulcrum lever) -->
          <polyline id="leadArm" points="172,98 180,126 190,145" fill="none" stroke="#050806" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" />
          <polyline id="leadArmTrim" points="172,98 180,126 190,145" fill="none" stroke="#38BDF8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
          <!-- Fulcrum #2: Crowbar Wrist Whip + Golden Lever Trace -->
          <g id="fulcrumCrowbar">
            <polyline id="crowbarLever" points="172,96 190,145 198,242" fill="none" stroke="#F59E0B" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round" opacity="0.22" />
            <circle id="crowbarOuter" cx="190" cy="145" r="13" fill="rgba(245,158,11,0.18)" stroke="#F59E0B" stroke-width="2" />
            <circle id="crowbarInner" cx="190" cy="145" r="4.5" fill="#F59E0B" />
          </g>
          <!-- Hands & Club -->
          <circle id="handsDot" cx="190" cy="145" r="6" fill="#0F172A" stroke="#F59E0B" stroke-width="2" />
          <line id="clubShaft" x1="190" y1="145" x2="198" y2="242" stroke="#E2E8F0" stroke-width="3" stroke-linecap="round" />
          <ellipse id="clubHead" cx="198" cy="242" rx="7" ry="4" fill="#34D399" />
        </g>
        <!-- Unmirrored Crisp Fulcrum Tags (so Left swingers never see backwards text) -->
        <g id="fulcrumTags" font-family="system-ui, -apple-system, sans-serif" font-weight="800" font-size="8.5">
          <g id="tagRock">
            <rect x="82" y="191" width="70" height="16" rx="4" fill="rgba(6,11,8,0.88)" stroke="#34D399" stroke-width="1" />
            <text x="117" y="202" fill="#6EE7B7" text-anchor="middle">LITTLE ROCK</text>
          </g>
          <g id="tagHub">
            <rect x="92" y="84" width="54" height="16" rx="4" fill="rgba(6,11,8,0.88)" stroke="#38BDF8" stroke-width="1" />
            <text x="119" y="95" fill="#7DD3FC" text-anchor="middle">HUB #1</text>
          </g>
          <g id="tagCrowbar">
            <rect x="208" y="137" width="76" height="16" rx="4" fill="rgba(6,11,8,0.88)" stroke="#F59E0B" stroke-width="1" />
            <text x="246" y="148" fill="#FDE68A" text-anchor="middle">CROWBAR #2</text>
          </g>
        </g>
      </svg>
    </div>

    <div class="side-col">
      <div class="panel">
        <div class="panel-title">Live Overhead "X-Pattern" Foot Pressure</div>
        <svg viewBox="0 0 240 138" width="100%">
          <!-- Left Shoe (Lead for Right-hander) -->
          <rect x="26" y="18" width="52" height="102" rx="22" fill="#0B1410" stroke="#475569" stroke-width="2" />
          <text x="52" y="12" font-size="10" font-weight="700" fill="#94A3B8" text-anchor="middle" id="lblLeadFoot">LEAD FOOT</text>
          <circle id="padFrontLead" cx="52" cy="44" r="15" fill="#38BDF8" opacity="0.45" />
          <circle id="padBackLead"  cx="52" cy="96" r="15" fill="#34D399" opacity="0.2" />
          <!-- Right Shoe (Trail for Right-hander) -->
          <rect x="162" y="18" width="52" height="102" rx="22" fill="#0B1410" stroke="#475569" stroke-width="2" />
          <text x="188" y="12" font-size="10" font-weight="700" fill="#94A3B8" text-anchor="middle" id="lblTrailFoot">TRAIL FOOT</text>
          <circle id="padFrontTrail" cx="188" cy="44" r="15" fill="#F59E0B" opacity="0.2" />
          <circle id="padBackTrail"  cx="188" cy="96" r="15" fill="#34D399" opacity="0.45" />
          <!-- Diagonal X torque guides -->
          <line id="xBackLine" x1="52" y1="44" x2="188" y2="96" stroke="#38BDF8" stroke-width="2.5" stroke-dasharray="4,3" opacity="0.3" />
          <line id="xDownLine" x1="188" y1="44" x2="52" y2="96" stroke="#34D399" stroke-width="3" opacity="0.3" />
        </svg>
        <div id="xStatus" style="text-align:center;font-size:12px;font-weight:700;color:#E2E8F0;margin-top:2px;">Address: 50 / 50 Thin-Ice Balance</div>
      </div>

      <div class="panel">
        <div class="panel-title">Your Wiring &amp; Fulcrum Match ({swing_side} Swing)</div>
        <div style="font-size:12px;color:#CBD5E1;line-height:1.45;">
          <div><strong>Hand:</strong> {dominant_hand} · <strong>Eye:</strong> {dominant_eye}</div>
          <div id="phaseBadge" style="margin-top:5px;font-weight:800;color:#F59E0B;">Phase: P1 Address</div>
          <div id="legState" style="margin-top:2px;font-size:11.5px;color:#34D399;">Lead Leg: Soft Athletic Flex</div>
          <div id="fulcrumReadout" style="margin-top:5px;padding:5px 7px;border-radius:7px;background:#0D1712;border:1px solid #253D32;font-size:11.5px;font-weight:700;color:#FDE68A;">
            Coil -> Drop Crowbar #2 -> Post Little Rock &amp; Whip!
          </div>
          <div style="margin-top:5px;font-size:10.5px;color:#94A3B8;">
            <span style="color:#6EE7B7;">● Little Rock (Leg)</span> · <span style="color:#7DD3FC;">● Hub #1 (Shoulder)</span> · <span style="color:#FDE68A;">● Crowbar #2 (Hands)</span>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="controls">
    <button id="playBtn" onclick="togglePlay()" class="active">Pause</button>
    <button id="spd-025" onclick="setSpeed(0.25)">0.25x</button>
    <button id="spd-05" onclick="setSpeed(0.5)" class="active">0.5x</button>
    <button id="spd-10" onclick="setSpeed(1.0)">1.0x</button>
    <span style="font-size:11px;color:#94A3B8;margin-left:4px;">Phase:</span>
    <input id="phaseSlider" type="range" min="0" max="100" value="0" oninput="scrubPhase(this.value)">
  </div>
</div>

<script>
const LESSONS = {lessons_json};
const SWING_SIDE = {side_js};
const DOM_EYE = {eye_js};
const DOM_HAND = {hand_js};

let maxLevel = 2;
let showFulcrums = true;
let activeId = LESSONS[0].id;
let playing = true;
let speed = 0.5;
let phase = 0.0; // 0..1 cycle
let lastTs = null;

// Keyframes across 0..1:
// 0.00 P1 Address, 0.25 P3 Backswing, 0.42 P4 Top, 0.56 P5/6 Slot, 0.68 P7 Impact, 0.80 P8 Extension, 0.94 P9 Finish
const KEYFRAMES = [
  {{ t: 0.00, label: "P1 Address",       shL:[172,96], shR:[212,96], hipL:[174,156], hipR:[210,156], lKnee:[170,200], rKnee:[216,200], lFoot:[166,246], rFoot:[218,246], hands:[190,145], clubEnd:[198,242], chinX:188, fl:0.55, bl:0.35, ft:0.35, bt:0.55, straight:false }},
  {{ t: 0.24, label: "P3 Half Back",     shL:[182,95], shR:[216,92], hipL:[182,155], hipR:[214,154], lKnee:[178,200], rKnee:[218,198], lFoot:[166,246], rFoot:[218,246], hands:[230,126], clubEnd:[298,88],  chinX:196, fl:0.85, bl:0.15, ft:0.20, bt:0.90, straight:false }},
  {{ t: 0.42, label: "P4 Top of Coil",   shL:[196,96], shR:[218,90], hipL:[188,155], hipR:[216,154], lKnee:[182,200], rKnee:[218,197], lFoot:[166,246], rFoot:[218,246], hands:[222,74],  clubEnd:[156,50],  chinX:200, fl:0.90, bl:0.15, ft:0.15, bt:0.95, straight:false }},
  {{ t: 0.56, label: "P6 Delivery Slot", shL:[176,97], shR:[212,96], hipL:[172,155], hipR:[206,156], lKnee:[168,198], rKnee:[208,200], lFoot:[166,246], rFoot:[218,246], hands:[206,130], clubEnd:[278,108], chinX:192, fl:0.20, bl:0.95, ft:0.85, bt:0.15, straight:false }},
  {{ t: 0.68, label: "P7 Impact",        shL:[166,94], shR:[208,100],hipL:[164,152], hipR:[202,156], lKnee:[164,196], rKnee:[200,202], lFoot:[166,246], rFoot:[214,244], hands:[178,142], clubEnd:[196,242], chinX:190, fl:0.15, bl:1.00, ft:0.85, bt:0.10, straight:true  }},
  {{ t: 0.80, label: "P8 Extension",     shL:[164,92], shR:[204,96], hipL:[164,150], hipR:[198,155], lKnee:[165,195], rKnee:[192,204], lFoot:[166,246], rFoot:[210,238], hands:[150,126], clubEnd:[86,86],   chinX:184, fl:0.15, bl:0.98, ft:0.70, bt:0.10, straight:true  }},
  {{ t: 0.94, label: "P9 Balanced Finish",shL:[168,92], shR:[198,95], hipL:[166,151], hipR:[194,154], lKnee:[166,196], rKnee:[188,204], lFoot:[166,246], rFoot:[208,236], hands:[188,68],  clubEnd:[258,86],  chinX:178, fl:0.15, bl:0.95, ft:0.35, bt:0.08, straight:true  }},
  {{ t: 1.00, label: "P1 Reset",         shL:[172,96], shR:[212,96], hipL:[174,156], hipR:[210,156], lKnee:[170,200], rKnee:[216,200], lFoot:[166,246], rFoot:[218,246], hands:[190,145], clubEnd:[198,242], chinX:188, fl:0.55, bl:0.35, ft:0.35, bt:0.55, straight:false }}
];

function lerp(a, b, f) {{ return a + (b - a) * f; }}
function lerpPt(p1, p2, f) {{ return [lerp(p1[0], p2[0], f), lerp(p1[1], p2[1], f)]; }}

function sampleFrame(t) {{
  for (let i = 0; i < KEYFRAMES.length - 1; i++) {{
    const a = KEYFRAMES[i], b = KEYFRAMES[i+1];
    if (t >= a.t && t <= b.t) {{
      const f = (t - a.t) / Math.max(b.t - a.t, 1e-6);
      return {{
        label: f < 0.5 ? a.label : b.label,
        shL: lerpPt(a.shL, b.shL, f),
        shR: lerpPt(a.shR, b.shR, f),
        hipL: lerpPt(a.hipL, b.hipL, f),
        hipR: lerpPt(a.hipR, b.hipR, f),
        lKnee: lerpPt(a.lKnee, b.lKnee, f),
        rKnee: lerpPt(a.rKnee, b.rKnee, f),
        lFoot: lerpPt(a.lFoot, b.lFoot, f),
        rFoot: lerpPt(a.rFoot, b.rFoot, f),
        hands: lerpPt(a.hands, b.hands, f),
        clubEnd: lerpPt(a.clubEnd, b.clubEnd, f),
        chinX: lerp(a.chinX, b.chinX, f),
        fl: lerp(a.fl, b.fl, f),
        bl: lerp(a.bl, b.bl, f),
        ft: lerp(a.ft, b.ft, f),
        bt: lerp(a.bt, b.bt, f),
        straight: f < 0.5 ? a.straight : b.straight
      }};
    }}
  }}
  return KEYFRAMES[0];
}}

function renderRig(t) {{
  const s = sampleFrame(t);
  const rig = document.getElementById("golferRig");
  rig.setAttribute("transform", SWING_SIDE === "Left" ? "translate(380,0) scale(-1,1)" : "");

  document.getElementById("torsoPoly").setAttribute("points",
    `${{s.shL[0]}},${{s.shL[1]}} ${{s.shR[0]}},${{s.shR[1]}} ${{s.hipR[0]}},${{s.hipR[1]}} ${{s.hipL[0]}},${{s.hipL[1]}}`);

  const leadPts = `${{s.hipL[0]}},${{s.hipL[1]}} ${{s.lKnee[0]}},${{s.lKnee[1]}} ${{s.lFoot[0]}},${{s.lFoot[1]}}`;
  const trailPts = `${{s.hipR[0]}},${{s.hipR[1]}} ${{s.rKnee[0]}},${{s.rKnee[1]}} ${{s.rFoot[0]}},${{s.rFoot[1]}}`;
  document.getElementById("leadLeg").setAttribute("points", leadPts);
  document.getElementById("leadLegTrim").setAttribute("points", leadPts);
  document.getElementById("trailLeg").setAttribute("points", trailPts);
  document.getElementById("trailLegTrim").setAttribute("points", trailPts);

  const lMid = lerpPt(s.shL, s.hands, 0.5);
  const rMid = lerpPt(s.shR, s.hands, 0.5);
  const lArmPts = `${{s.shL[0]}},${{s.shL[1]}} ${{lMid[0]}},${{lMid[1]}} ${{s.hands[0]}},${{s.hands[1]}}`;
  document.getElementById("leadArm").setAttribute("points", lArmPts);
  document.getElementById("leadArmTrim").setAttribute("points", lArmPts);
  document.getElementById("trailArm").setAttribute("points",
    `${{s.shR[0]}},${{s.shR[1]}} ${{rMid[0]+8}},${{rMid[1]+4}} ${{s.hands[0]}},${{s.hands[1]}}`);

  document.getElementById("handsDot").setAttribute("cx", s.hands[0]);
  document.getElementById("handsDot").setAttribute("cy", s.hands[1]);
  const shaft = document.getElementById("clubShaft");
  shaft.setAttribute("x1", s.hands[0]); shaft.setAttribute("y1", s.hands[1]);
  shaft.setAttribute("x2", s.clubEnd[0]); shaft.setAttribute("y2", s.clubEnd[1]);
  document.getElementById("clubHead").setAttribute("cx", s.clubEnd[0]);
  document.getElementById("clubHead").setAttribute("cy", s.clubEnd[1]);

  // Chin indicator for eye dominance lesson
  const chin = document.getElementById("chinIndicator");
  chin.setAttribute("x1", s.chinX - 5); chin.setAttribute("x2", s.chinX + 5);
  chin.setAttribute("opacity", activeId === "chin_swivel" ? "1" : "0.45");

  // Motion-specific glow highlights
  const hub = document.getElementById("hubGlow");
  hub.setAttribute("cx", s.shL[0]); hub.setAttribute("cy", s.shL[1]);
  hub.setAttribute("opacity", activeId === "fulcrum_whip" ? "0.95" : "0");

  const grf = document.getElementById("grfArrow");
  grf.setAttribute("opacity", (activeId === "lead_leg_brake" && s.straight) ? "0.95" : "0");

  // Fulcrum Points (Little Rock + Hub #1 + Crowbar #2)
  const fVis = showFulcrums ? "1" : "0";
  document.getElementById("fulcrumLittleRock").setAttribute("opacity", fVis);
  document.getElementById("fulcrumHub").setAttribute("opacity", fVis);
  document.getElementById("fulcrumCrowbar").setAttribute("opacity", fVis);
  document.getElementById("fulcrumTags").setAttribute("opacity", fVis);

  const rockPts = `${{s.lFoot[0]}},${{s.lFoot[1]}} ${{s.lKnee[0]}},${{s.lKnee[1]}} ${{s.hipL[0]}},${{s.hipL[1]}}`;
  document.getElementById("rockBrace").setAttribute("points", rockPts);
  document.getElementById("rockBrace").setAttribute("stroke", s.straight ? "#FDE047" : "#34D399");
  document.getElementById("rockBrace").setAttribute("opacity", s.straight ? "0.85" : "0.28");
  document.getElementById("rockOuter").setAttribute("cx", s.lKnee[0]);
  document.getElementById("rockOuter").setAttribute("cy", s.lKnee[1]);
  document.getElementById("rockOuter").setAttribute("r", s.straight ? "17" : "12");
  document.getElementById("rockInner").setAttribute("cx", s.lKnee[0]);
  document.getElementById("rockInner").setAttribute("cy", s.lKnee[1]);

  document.getElementById("hubOuter").setAttribute("cx", s.shL[0]);
  document.getElementById("hubOuter").setAttribute("cy", s.shL[1]);
  document.getElementById("hubInner").setAttribute("cx", s.shL[0]);
  document.getElementById("hubInner").setAttribute("cy", s.shL[1]);

  const whipActive = (t >= 0.48 && t <= 0.80);
  const leverPts = `${{s.shL[0]}},${{s.shL[1]}} ${{s.hands[0]}},${{s.hands[1]}} ${{s.clubEnd[0]}},${{s.clubEnd[1]}}`;
  document.getElementById("crowbarLever").setAttribute("points", leverPts);
  document.getElementById("crowbarLever").setAttribute("opacity", whipActive ? "0.85" : "0.20");
  document.getElementById("crowbarOuter").setAttribute("cx", s.hands[0]);
  document.getElementById("crowbarOuter").setAttribute("cy", s.hands[1]);
  document.getElementById("crowbarOuter").setAttribute("r", whipActive ? "16" : "12");
  document.getElementById("crowbarInner").setAttribute("cx", s.hands[0]);
  document.getElementById("crowbarInner").setAttribute("cy", s.hands[1]);

  // Position unmirrored text labels cleanly next to each fulcrum
  const tx = (x) => (SWING_SIDE === "Left" ? 380 - x : x);
  const placeTag = (gId, rectX, rectY, w, textOffset) => {{
    const g = document.getElementById(gId);
    const rect = g.querySelector("rect");
    const txt = g.querySelector("text");
    rect.setAttribute("x", rectX);
    rect.setAttribute("y", rectY);
    txt.setAttribute("x", rectX + textOffset);
    txt.setAttribute("y", rectY + 11);
  }};
  const rkX = tx(s.lKnee[0]);
  const hbX = tx(s.shL[0]);
  const cbX = tx(s.hands[0]);
  placeTag("tagRock", SWING_SIDE === "Left" ? rkX + 16 : rkX - 84, s.lKnee[1] - 9, 70, 35);
  placeTag("tagHub", SWING_SIDE === "Left" ? hbX + 14 : hbX - 70, s.shL[1] - 12, 54, 27);
  placeTag("tagCrowbar", SWING_SIDE === "Left" ? cbX - 92 : cbX + 16, s.hands[1] - 8, 76, 38);

  const fReadout = document.getElementById("fulcrumReadout");
  if (t <= 0.06 || t >= 0.94) {{
    fReadout.textContent = "Address: Crowbar & Little Rock balanced — Turn, Drop, Post!";
  }} else if (t <= 0.45) {{
    fReadout.textContent = "Backswing Coil: Hub #1 coils smoothly back on the 45° rail.";
  }} else if (t < 0.62) {{
    fReadout.textContent = "Vertical Drop: Drop straight down — Crowbar #2 stays loaded!";
  }} else if (t <= 0.82) {{
    fReadout.textContent = "BOOM! Post Little Rock (Lead Leg) -> Crowbar #2 whips square!";
  }} else {{
    fReadout.textContent = "Balanced Finish: Energy transferred clean to target.";
  }}

  // X-Pattern Pressure Pads
  document.getElementById("padFrontLead").setAttribute("opacity", s.fl.toFixed(2));
  document.getElementById("padBackLead").setAttribute("opacity", s.bl.toFixed(2));
  document.getElementById("padFrontTrail").setAttribute("opacity", s.ft.toFixed(2));
  document.getElementById("padBackTrail").setAttribute("opacity", s.bt.toFixed(2));
  document.getElementById("xBackLine").setAttribute("opacity", t <= 0.45 && t > 0.05 ? "0.95" : "0.18");
  document.getElementById("xDownLine").setAttribute("opacity", (t > 0.45 && t < 0.90) ? "0.95" : "0.18");

  const xStat = document.getElementById("xStatus");
  if (t <= 0.06 || t >= 0.95) xStat.textContent = "Address: 50 / 50 Thin-Ice Balance";
  else if (t <= 0.45) xStat.textContent = "Backswing: Front-Lead + Back-Trail Load (X)";
  else xStat.textContent = "Downswing: Fire Back-Lead Heel + Post Up!";

  document.getElementById("phaseBadge").textContent = "Phase: " + s.label;
  const legEl = document.getElementById("legState");
  if (s.straight) {{
    legEl.textContent = "Lead Leg: POSTED STRAIGHT (GRF Brake Active)";
    legEl.style.color = "#34D399";
  }} else {{
    legEl.textContent = "Lead Leg: Coiled / Athletic Flex";
    legEl.style.color = "#38BDF8";
  }}
}}

function renderLessonButtons() {{
  const bar = document.getElementById("lessonTabs");
  bar.innerHTML = "";
  const unlocked = LESSONS.filter(l => l.level <= maxLevel);
  if (!unlocked.some(l => l.id === activeId)) activeId = unlocked[0].id;
  unlocked.forEach(l => {{
    const b = document.createElement("button");
    b.textContent = l.title;
    if (l.id === activeId) b.className = "active";
    b.onclick = () => {{ activeId = l.id; updateLessonText(); renderLessonButtons(); }};
    bar.appendChild(b);
  }});
}}

function updateLessonText() {{
  const cur = LESSONS.find(l => l.id === activeId) || LESSONS[0];
  document.getElementById("feelOverlay").textContent = cur.feel;
  document.getElementById("motionCaption").textContent = cur.motion;
}}

function setMaxLevel(lvl) {{
  maxLevel = lvl;
  [0, 1, 2, 3].forEach(i => {{
    document.getElementById("lvl-" + i).className = (i === lvl) ? "lvl-active" : "";
  }});
  renderLessonButtons();
  updateLessonText();
}}

function toggleFulcrums() {{
  showFulcrums = !showFulcrums;
  const btn = document.getElementById("fulcrumBtn");
  btn.textContent = showFulcrums ? "🔥 Fulcrum Points: ON" : "Fulcrum Points: OFF";
  btn.className = showFulcrums ? "fulcrum-on" : "";
  renderRig(phase);
}}

function togglePlay() {{
  playing = !playing;
  const btn = document.getElementById("playBtn");
  btn.textContent = playing ? "Pause" : "Play";
  btn.className = playing ? "active" : "";
}}

function setSpeed(sp) {{
  speed = sp;
  document.getElementById("spd-025").className = (sp === 0.25) ? "active" : "";
  document.getElementById("spd-05").className  = (sp === 0.5)  ? "active" : "";
  document.getElementById("spd-10").className  = (sp === 1.0)  ? "active" : "";
}}

function scrubPhase(val) {{
  playing = false;
  document.getElementById("playBtn").textContent = "Play";
  document.getElementById("playBtn").className = "";
  phase = parseInt(val, 10) / 100.0;
  renderRig(phase);
}}

function tick(ts) {{
  if (lastTs !== null && playing) {{
    const dt = (ts - lastTs) / 1000.0;
    phase = (phase + dt * 0.34 * speed) % 1.0;
    document.getElementById("phaseSlider").value = Math.round(phase * 100);
    renderRig(phase);
  }}
  lastTs = ts;
  requestAnimationFrame(tick);
}}

renderLessonButtons();
updateLessonText();
renderRig(0);
requestAnimationFrame(tick);
</script>
</body>
</html>"""



def render_full_swing_tab(profile: B.DominanceProfile, max_level: int) -> None:
    """Render dominance wiring summary, Man-in-Black interactive studio, and Level 0-3 progression."""
    st.subheader("🕶️ Full Swing Lab & \"The Man in Black\"")
    st.caption(
        "Watch the exact motion, glowing Fulcrum Points, and X-pattern ground torque before cluttering your head with technical talk."
    )

    with st.container(border=True):
        st.success(f"**Wiring Match:** {profile.archetype} — *{profile.pro_summary}*")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Grip Setup", "Strong/Weak" if profile.archetype.startswith("Cross") else "Matched", profile.grip_cue, delta_color="off")
        m2.metric("Head & Eye", f"{profile.dominant_eye} Eye", profile.eye_head_cue, delta_color="off")
        m3.metric("Ground Torque", "X-Pattern", profile.footwork_cue, delta_color="off")
        m4.metric("Release Cue", f"{profile.swing_side} Swing", profile.release_cue, delta_color="off")

        with st.expander("👁️ 10-Second Thumb Eye-Dominance Test"):
            st.markdown(
                "1. Hold your thumb up over a distant sign or doorframe with **both eyes open**.\n"
                "2. Close one eye at a time.\n"
                "3. Whichever eye keeps your thumb **dead still on the target** is your **Dominant Eye** "
                "(Jack Nicklaus & Tiger Woods are both Left-Eye dominant swinging Right-handed!)."
            )

    st.markdown("### 1. \"The Man in Black\" — Interactive Motion Studio")
    st.caption("Use the Level 0 → Level 3 pills inside the studio, toggle Fulcrum Glow / Ground X-Force, and scrub phase by phase.")
    st.iframe(
        _man_in_black_html(profile.swing_side, profile.dominant_eye, profile.dominant_hand),
        height=625,
        alt="Interactive Man-in-Black golf swing studio with Level 0 to Level 3 lessons and fulcrum points",
    )

    st.markdown("### 2. Glowing Fulcrum Points (The 3 Simple Levers)")
    f_cols = st.columns(len(B.FULCRUM_POINTS))
    for col, fp in zip(f_cols, B.FULCRUM_POINTS):
        with col:
            with st.container(border=True):
                st.markdown(f"**{fp.title}**")
                st.caption(fp.lever_role)
                st.write(fp.plain_cue)

    unlocked = B.get_lessons_by_level(max_level=int(max_level), include_beginner=True)
    st.markdown(f"### 3. Unlocked Full-Swing Progression (Level 0 → Level {int(max_level)})")
    for lesson in unlocked:
        with st.container(border=True):
            st.markdown(f"**{lesson.title}** · `{lesson.level_label}`")
            st.markdown(f"**Feel:** `{lesson.feel_overlay}` — {lesson.key_motion}")
            st.caption(f"Coach focus: {lesson.pro_focus}")
