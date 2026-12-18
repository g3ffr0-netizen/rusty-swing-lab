"""Interactive Swing Wheel (1-Plane vs 2-Plane Clock) & X-Pattern Ground Torque Visualizer (zero stick figures)."""
from __future__ import annotations

import json


def swing_wheel_xpattern_html(swing_side: str, dominant_eye: str, dominant_hand: str) -> str:
    """Self-contained HTML5/SVG Swing Wheel Clock + 1-Plane/2-Plane Compare + X-Pattern Foot Pressure Pad."""
    side_js = json.dumps(swing_side)
    eye_js = json.dumps(dominant_eye)
    hand_js = json.dumps(dominant_hand)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }}
  body {{ background: #0B1410; color: #F1F5F9; padding: 8px; }}
  .card {{
    background: linear-gradient(160deg, #0E1914 0%, #111F19 100%);
    border: 1px solid #243B31;
    border-radius: 14px;
    padding: 12px;
  }}
  .top-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
    margin-bottom: 10px;
  }}
  button {{
    cursor: pointer;
    background: #172720;
    color: #CBD5E1;
    border: 1px solid #2D473C;
    border-radius: 8px;
    padding: 6px 11px;
    font-size: 12px;
    font-weight: 700;
    transition: all 0.14s ease;
  }}
  button:hover {{ border-color: #34D399; color: #FFFFFF; }}
  button.active {{ background: #059669; border-color: #34D399; color: #FFFFFF; }}
  .grid {{
    display: grid;
    grid-template-columns: 1.15fr 1.15fr 1fr;
    gap: 10px;
    align-items: stretch;
  }}
  @media (max-width: 820px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  .panel {{
    background: #122019;
    border: 1px solid #253D32;
    border-radius: 12px;
    padding: 10px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .ptitle {{
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #94A3B8;
    margin-bottom: 4px;
  }}
  .caption {{
    font-size: 12px;
    font-weight: 700;
    color: #E2E8F0;
    text-align: center;
    margin-top: 4px;
  }}
  .sub {{
    font-size: 11px;
    color: #94A3B8;
    text-align: center;
    margin-top: 2px;
  }}
  .controls {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-top: 10px;
    background: #122019;
    border: 1px solid #253D32;
    border-radius: 10px;
    padding: 8px 10px;
  }}
  input[type="range"] {{ flex: 1; accent-color: #34D399; min-width: 120px; cursor: pointer; }}
</style>
</head>
<body>
<div class="card">
  <div class="top-bar">
    <span style="font-size:11px;font-weight:800;color:#94A3B8;text-transform:uppercase;">Plane Style:</span>
    <button id="mode-two" class="active" onclick="setPlaneMode('two')">2-Plane Tour Slot (Turn &amp; Drop Inside)</button>
    <button id="mode-one" onclick="setPlaneMode('one')">1-Plane Simple Rail (Up &amp; Down Same Line)</button>
    <span id="phasePill" style="margin-left:auto;font-size:12px;font-weight:800;color:#FDE047;">6:00 · Address Balance</span>
  </div>

  <div class="grid">
    <!-- Panel 1: Face-On 360 Swing Wheel Clock -->
    <div class="panel">
      <div class="ptitle">1. Face-On · 360° Swing Wheel</div>
      <svg viewBox="0 0 240 210" width="100%">
        <!-- Ground turf -->
        <line x1="18" y1="184" x2="222" y2="184" stroke="#2D473C" stroke-width="2" />
        <!-- Wheel tolerance corridor -->
        <circle cx="120" cy="98" r="82" fill="none" stroke="rgba(52,211,153,0.16)" stroke-width="16" />
        <!-- Ideal Swing Wheel -->
        <circle cx="120" cy="98" r="82" fill="none" stroke="#34D399" stroke-width="2.5" stroke-dasharray="6,4" />
        <!-- Clock ticks: 12, 3, 6, 9 -->
        <text x="120" y="12" font-size="9" font-weight="800" fill="#94A3B8" text-anchor="middle">12:00 TOP</text>
        <text x="216" y="101" font-size="9" font-weight="800" fill="#94A3B8" text-anchor="middle" id="clkRight">3:00</text>
        <text x="24" y="101" font-size="9" font-weight="800" fill="#94A3B8" text-anchor="middle" id="clkLeft">9:00</text>
        <!-- Low point marker slightly ahead of ball -->
        <circle cx="124" cy="180" r="4" fill="#F8FAFC" />
        <line id="lowPtTick" x1="112" y1="173" x2="112" y2="189" stroke="#F59E0B" stroke-width="3" />
        <!-- Center Hub (Sternum / Lead Shoulder) -->
        <circle cx="120" cy="98" r="7" fill="rgba(56,189,248,0.22)" stroke="#38BDF8" stroke-width="2" />
        <circle cx="120" cy="98" r="2.5" fill="#FFFFFF" />
        <!-- Live Ribbon Trail & Clubhead Marker -->
        <path id="wheelArcTrail" d="" fill="none" stroke="#FACC15" stroke-width="4.5" stroke-linecap="round" />
        <line id="wheelRadiusArm" x1="120" y1="98" x2="120" y2="180" stroke="#CBD5E1" stroke-width="2.5" stroke-linecap="round" />
        <circle id="wheelClubDot" cx="120" cy="180" r="6.5" fill="#4ADE80" stroke="#FFFFFF" stroke-width="1.8" />
      </svg>
      <div class="caption" id="wheelCaption">Wide Circle Around Your Hub</div>
      <div class="sub">Yellow ribbon stays on the wheel &amp; brushes turf at the orange Low-Point line.</div>
    </div>

    <!-- Panel 2: Down-the-Line 1-Plane vs 2-Plane Corridor -->
    <div class="panel">
      <div class="ptitle" id="planeTitle">2. Side / DTL · 2-Plane Tour Slot</div>
      <svg viewBox="0 0 240 210" width="100%">
        <line x1="18" y1="184" x2="222" y2="184" stroke="#2D473C" stroke-width="2" />
        <!-- Ball on target line -->
        <circle cx="182" cy="180" r="4.5" fill="#F8FAFC" />
        <!-- Upper Backswing Plane (visible in 2-plane mode) -->
        <g id="upperPlaneGroup">
          <line x1="182" y1="156" x2="54" y2="28" stroke="#38BDF8" stroke-width="2.5" stroke-dasharray="5,4" />
          <text x="98" y="34" font-size="8.5" font-weight="800" fill="#7DD3FC">1. BACKSWING PLANE</text>
          <!-- Drop Arrow -->
          <line x1="74" y1="48" x2="72" y2="74" stroke="#F59E0B" stroke-width="2.5" />
          <polygon points="72,80 67,71 77,71" fill="#F59E0B" />
          <text x="44" y="66" font-size="8" font-weight="800" fill="#FDE68A">2. DROP</text>
        </g>
        <!-- Lower / Primary Slot Plane -->
        <line x1="182" y1="180" x2="46" y2="68" stroke="rgba(52,211,153,0.18)" stroke-width="16" stroke-linecap="round" />
        <line x1="182" y1="180" x2="46" y2="68" stroke="#34D399" stroke-width="3" />
        <text x="115" y="152" font-size="8.5" font-weight="800" fill="#6EE7B7" id="slotLabel">3. DOWNSWING SLOT</text>
        <!-- Animated Clubhead moving up & down plane -->
        <path id="planeTrail" d="" fill="none" stroke="#FACC15" stroke-width="4" stroke-linecap="round" />
        <circle id="planeClubDot" cx="182" cy="180" r="6.5" fill="#4ADE80" stroke="#FFFFFF" stroke-width="1.8" />
      </svg>
      <div class="caption" id="planeCaption">Climb Blue Line → Drop Inside Green Slot</div>
      <div class="sub" id="planeSub">Never cross above the blue line on the way down (that's an over-the-top slice).</div>
    </div>

    <!-- Panel 3: Live Overhead X-Pattern Foot Pressure -->
    <div class="panel">
      <div class="ptitle">3. Overhead "X-Pattern" Foot Pressure</div>
      <svg viewBox="0 0 240 165" width="100%">
        <!-- Lead Shoe -->
        <rect x="30" y="24" width="52" height="114" rx="23" fill="#0B1410" stroke="#475569" stroke-width="2" />
        <text x="56" y="15" font-size="9.5" font-weight="800" fill="#94A3B8" text-anchor="middle" id="lblLead">LEAD FOOT</text>
        <circle id="padFL" cx="56" cy="52" r="16" fill="#38BDF8" opacity="0.45" />
        <circle id="padBL" cx="56" cy="110" r="16" fill="#34D399" opacity="0.35" />
        <text x="56" y="55" font-size="8" font-weight="800" fill="#0B1410" text-anchor="middle">TOES</text>
        <text x="56" y="113" font-size="8" font-weight="800" fill="#0B1410" text-anchor="middle">HEEL</text>

        <!-- Trail Shoe -->
        <rect x="158" y="24" width="52" height="114" rx="23" fill="#0B1410" stroke="#475569" stroke-width="2" />
        <text x="184" y="15" font-size="9.5" font-weight="800" fill="#94A3B8" text-anchor="middle" id="lblTrail">TRAIL FOOT</text>
        <circle id="padFT" cx="184" cy="52" r="16" fill="#F59E0B" opacity="0.35" />
        <circle id="padBT" cx="184" cy="110" r="16" fill="#34D399" opacity="0.45" />
        <text x="184" y="55" font-size="8" font-weight="800" fill="#0B1410" text-anchor="middle">TOES</text>
        <text x="184" y="113" font-size="8" font-weight="800" fill="#0B1410" text-anchor="middle">HEEL</text>

        <!-- X Torque Lines -->
        <line id="xCoilLine" x1="56" y1="52" x2="184" y2="110" stroke="#38BDF8" stroke-width="3" stroke-dasharray="5,3" opacity="0.3" />
        <line id="xFireLine" x1="184" y1="52" x2="56" y2="110" stroke="#34D399" stroke-width="3.5" opacity="0.3" />
      </svg>
      <div class="caption" id="xCaption">50 / 50 Balanced Setup</div>
      <div class="sub">Wiring: {swing_side} Swing · {dominant_hand} Hand · {dominant_eye} Eye</div>
    </div>
  </div>

  <div class="controls">
    <button id="playBtn" class="active" onclick="togglePlay()">Pause</button>
    <button id="spd-025" onclick="setSpeed(0.25)">0.25x</button>
    <button id="spd-05" class="active" onclick="setSpeed(0.5)">0.5x</button>
    <button id="spd-10" onclick="setSpeed(1.0)">1.0x</button>
    <span style="font-size:11px;color:#94A3B8;margin-left:4px;">Scrub Swing Wheel:</span>
    <input id="phaseSlider" type="range" min="0" max="100" value="0" oninput="scrubPhase(this.value)">
  </div>
</div>

<script>
const SWING_SIDE = {side_js};
let planeMode = "two";
let playing = true;
let speed = 0.5;
let phase = 0.0;
let lastTs = null;

if (SWING_SIDE === "Left") {{
  document.getElementById("lblLead").textContent = "RIGHT (LEAD)";
  document.getElementById("lblTrail").textContent = "LEFT (TRAIL)";
  document.getElementById("lowPtTick").setAttribute("x1", "128");
  document.getElementById("lowPtTick").setAttribute("x2", "128");
}} else {{
  document.getElementById("lblLead").textContent = "LEFT (LEAD)";
  document.getElementById("lblTrail").textContent = "RIGHT (TRAIL)";
}}

function setPlaneMode(m) {{
  planeMode = m;
  document.getElementById("mode-two").className = (m === "two") ? "active" : "";
  document.getElementById("mode-one").className = (m === "one") ? "active" : "";
  document.getElementById("upperPlaneGroup").style.display = (m === "two") ? "block" : "none";
  if (m === "two") {{
    document.getElementById("planeTitle").textContent = "2. Side / DTL · 2-Plane Tour Slot";
    document.getElementById("slotLabel").textContent = "3. DOWNSWING SLOT";
    document.getElementById("planeCaption").textContent = "Climb Blue Line → Drop Inside Green Slot";
    document.getElementById("planeSub").textContent = "Never cross above the blue line on the way down (over-the-top slice).";
  }} else {{
    document.getElementById("planeTitle").textContent = "2. Side / DTL · 1-Plane Simple Rail";
    document.getElementById("slotLabel").textContent = "SINGLE PLANE CORRIDOR";
    document.getElementById("planeCaption").textContent = "Back & Through on One Single Rail";
    document.getElementById("planeSub").textContent = "Zero drop needed — club rides straight up and straight down the green corridor.";
  }}
  render(phase);
}}

function wheelAngleAt(t) {{
  const dir = (SWING_SIDE === "Left") ? -1 : 1;
  // 6 o'clock = pi/2. Backswing rotates away from target; downswing sweeps through impact to finish.
  if (t <= 0.42) {{
    const u = t / 0.42;
    const ease = 0.5 - 0.5 * Math.cos(Math.PI * u);
    return (Math.PI * 0.5) + dir * (-1.30 * Math.PI * ease);
  }} else if (t <= 0.70) {{
    const u = (t - 0.42) / 0.28;
    const ease = u * u * (3 - 2 * u);
    return (Math.PI * 0.5) + dir * (-1.30 * Math.PI * (1 - ease));
  }} else {{
    const u = (t - 0.70) / 0.30;
    const ease = 1 - Math.pow(1 - u, 2);
    return (Math.PI * 0.5) + dir * (1.15 * Math.PI * ease);
  }}
}}

function planePointAt(t) {{
  // Ball at (182, 180); Lower Top at (46, 68); Upper Top at (54, 28)
  const bx = 182, by = 180;
  const ltx = 46, lty = 68;
  const utx = 54, uty = 28;
  const uox = 182, uoy = 156;

  if (planeMode === "one") {{
    let s = 0;
    if (t <= 0.42) s = t / 0.42;
    else if (t <= 0.70) s = 1 - ((t - 0.42) / 0.28);
    else s = ((t - 0.70) / 0.30) * 0.78;
    return [bx + (ltx - bx) * s, by + (lty - by) * s];
  }} else {{
    if (t <= 0.40) {{
      const s = t / 0.40;
      return [uox + (utx - uox) * s, uoy + (uty - uoy) * s];
    }} else if (t <= 0.50) {{
      // Smooth Drop from Upper Top into Lower Slot
      const s = (t - 0.40) / 0.10;
      const sx = ltx + (bx - ltx) * 0.16;
      const sy = lty + (by - lty) * 0.16;
      return [utx + (sx - utx) * s, uty + (sy - uty) * s];
    }} else if (t <= 0.70) {{
      const s = (t - 0.50) / 0.20;
      const sx = ltx + (bx - ltx) * 0.16;
      const sy = lty + (by - lty) * 0.16;
      return [sx + (bx - sx) * s, sy + (by - sy) * s];
    }} else {{
      const s = ((t - 0.70) / 0.30) * 0.75;
      return [bx + (ltx - bx) * s, by + (lty - by) * s];
    }}
  }}
}}

function render(t) {{
  // 1. Face-On Wheel
  const ang = wheelAngleAt(t);
  const cx = 120, cy = 98, r = 82;
  const px = cx + r * Math.cos(ang);
  const py = cy + r * Math.sin(ang);
  document.getElementById("wheelClubDot").setAttribute("cx", px.toFixed(1));
  document.getElementById("wheelClubDot").setAttribute("cy", py.toFixed(1));
  document.getElementById("wheelRadiusArm").setAttribute("x2", px.toFixed(1));
  document.getElementById("wheelRadiusArm").setAttribute("y2", py.toFixed(1));

  // Build Wheel Arc Trail up to t
  const steps = 28;
  let dWheel = "";
  for (let i = 0; i <= steps; i++) {{
    const ti = (t * i) / steps;
    const ai = wheelAngleAt(ti);
    const xi = cx + r * Math.cos(ai);
    const yi = cy + r * Math.sin(ai);
    dWheel += (i === 0 ? "M " : " L ") + xi.toFixed(1) + " " + yi.toFixed(1);
  }}
  document.getElementById("wheelArcTrail").setAttribute("d", dWheel);

  // 2. DTL Plane Point + Trail
  const pp = planePointAt(t);
  document.getElementById("planeClubDot").setAttribute("cx", pp[0].toFixed(1));
  document.getElementById("planeClubDot").setAttribute("cy", pp[1].toFixed(1));
  let dPlane = "";
  for (let i = 0; i <= steps; i++) {{
    const ti = (t * i) / steps;
    const pi = planePointAt(ti);
    dPlane += (i === 0 ? "M " : " L ") + pi[0].toFixed(1) + " " + pi[1].toFixed(1);
  }}
  document.getElementById("planeTrail").setAttribute("d", dPlane);

  // 3. X-Pattern Foot Pressure
  let fl = 0.45, bl = 0.45, ft = 0.45, bt = 0.45;
  let pill = "6:00 · Address (50/50 Balance)";
  let xTxt = "50 / 50 Balanced Setup";
  if (t > 0.05 && t <= 0.42) {{
    fl = 0.92; bt = 0.95; bl = 0.16; ft = 0.16;
    pill = t < 0.24 ? "9:00 · Wide Takeaway Coil" : "11:00 · Top of Backswing Coil";
    xTxt = "Backswing X-Load: Lead Toes + Trail Heel";
    document.getElementById("xCoilLine").setAttribute("opacity", "0.95");
    document.getElementById("xFireLine").setAttribute("opacity", "0.18");
  }} else if (t > 0.42 && t <= 0.72) {{
    fl = 0.18; bt = 0.14; bl = 1.0; ft = 0.88;
    pill = t < 0.58 ? "8:00 · Drop Into Inside Slot" : "6:00 · Impact & Lead-Heel Post!";
    xTxt = "Downswing X-Fire: Push Trail Toes → Stamp Lead Heel!";
    document.getElementById("xCoilLine").setAttribute("opacity", "0.18");
    document.getElementById("xFireLine").setAttribute("opacity", "0.98");
  }} else if (t > 0.72) {{
    fl = 0.25; bt = 0.10; bl = 0.98; ft = 0.30;
    pill = "1:00 · Full Posted Finish (90% Lead Foot)";
    xTxt = "Finish: 90% Posted Tall on Lead Heel";
    document.getElementById("xCoilLine").setAttribute("opacity", "0.18");
    document.getElementById("xFireLine").setAttribute("opacity", "0.75");
  }} else {{
    document.getElementById("xCoilLine").setAttribute("opacity", "0.28");
    document.getElementById("xFireLine").setAttribute("opacity", "0.28");
  }}
  document.getElementById("padFL").setAttribute("opacity", fl.toFixed(2));
  document.getElementById("padBL").setAttribute("opacity", bl.toFixed(2));
  document.getElementById("padFT").setAttribute("opacity", ft.toFixed(2));
  document.getElementById("padBT").setAttribute("opacity", bt.toFixed(2));
  document.getElementById("phasePill").textContent = pill;
  document.getElementById("xCaption").textContent = xTxt;
}}

function togglePlay() {{
  playing = !playing;
  const b = document.getElementById("playBtn");
  b.textContent = playing ? "Pause" : "Play";
  b.className = playing ? "active" : "";
}}

function setSpeed(s) {{
  speed = s;
  document.getElementById("spd-025").className = (s === 0.25) ? "active" : "";
  document.getElementById("spd-05").className  = (s === 0.5)  ? "active" : "";
  document.getElementById("spd-10").className  = (s === 1.0)  ? "active" : "";
}}

function scrubPhase(v) {{
  playing = false;
  document.getElementById("playBtn").textContent = "Play";
  document.getElementById("playBtn").className = "";
  phase = parseInt(v, 10) / 100.0;
  render(phase);
}}

function tick(ts) {{
  if (lastTs !== null && playing) {{
    const dt = (ts - lastTs) / 1000.0;
    phase = (phase + dt * 0.34 * speed) % 1.0;
    document.getElementById("phaseSlider").value = Math.round(phase * 100);
    render(phase);
  }}
  lastTs = ts;
  requestAnimationFrame(tick);
}}

render(0);
requestAnimationFrame(tick);
</script>
</body>
</html>"""
