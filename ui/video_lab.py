"""Simple Phone Video Analysis, Tour Pro Body Matcher & Remote Coaching Card Tab."""
from __future__ import annotations

import json
import streamlit as st

from lab import biometrics as B
from lab import pro_matcher as PM


def _video_biometrics_html(pro_id: str = "standard") -> str:
    """Self-contained client-side HTML5 slow-mo swing video scrubber, Pro Ghost & telestrator canvas."""
    presets_json = json.dumps(PM.pro_ghost_presets_dict(), indent=2)
    init_pro_json = json.dumps(pro_id if pro_id in PM.pro_ghost_presets_dict() else "standard")
    html_tpl = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
  body { background: #0B1410; color: #F1F5F9; padding: 10px; }
  .lab {
    background: #111F19;
    border: 1px solid #253D32;
    border-radius: 14px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .top-row {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }
  input[type="file"] { font-size: 12px; color: #CBD5E1; max-width: 260px; }
  .toolbar { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  button {
    cursor: pointer;
    background: #172720;
    color: #E2E8F0;
    border: 1px solid #2D473C;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 700;
  }
  button:hover { border-color: #34D399; }
  button.active { background: #059669; border-color: #34D399; color: #FFFFFF; }
  button.warn { background: #78350F; border-color: #F59E0B; color: #FDE68A; }
  .stage-wrap {
    position: relative;
    width: 100%;
    max-width: 680px;
    margin: 0 auto;
    background: #060B08;
    border: 1px solid #2D473C;
    border-radius: 10px;
    overflow: hidden;
    min-height: 330px;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  video {
    width: 100%;
    max-height: 410px;
    display: block;
  }
  canvas {
    position: absolute;
    left: 0;
    top: 0;
    width: 100%;
    height: 100%;
    touch-action: none;
    cursor: crosshair;
  }
  .placeholder {
    color: #94A3B8;
    font-size: 13px;
    text-align: center;
    padding: 24px;
    pointer-events: none;
  }
  .seek-row {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .seek-row input[type="range"] {
    width: 100%;
    accent-color: #34D399;
    cursor: pointer;
  }
  .vid-status {
    font-size: 11.5px;
    color: #94A3B8;
    min-height: 16px;
  }
  .vid-status.err { color: #FBBF24; font-weight: 700; }
  .ghost-panel {
    background: #0D1914;
    border: 1px solid #243B31;
    border-radius: 10px;
    padding: 8px 10px;
    display: flex;
    flex-direction: column;
    gap: 7px;
  }
  .ghost-sliders {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
    gap: 8px;
    align-items: center;
  }
  .g-ctrl {
    display: flex;
    flex-direction: column;
    gap: 2px;
    font-size: 10.5px;
    color: #94A3B8;
    font-weight: 700;
  }
  .g-ctrl input[type="range"] {
    width: 100%;
    accent-color: #38BDF8;
    cursor: pointer;
  }
</style>
</head>
<body>
<div class="lab">
  <div class="top-row">
    <div>
      <div style="font-size:14px;font-weight:800;color:#34D399;">Private Phone Video Biometrics Lab <span style="font-size:11px;background:#064E3B;color:#A7F3D0;padding:2px 7px;border-radius:999px;margin-left:6px;">v4.0 · Pro Ghost &amp; Grid</span></div>
      <div style="font-size:11.5px;color:#94A3B8;">Pick any 1080p MP4/MOV clip. Overlay the Ghost Man-in-Black &amp; Alignment Grid, step frame-by-frame, draw lines, and export PNGs.</div>
    </div>
    <input id="vidInput" type="file" accept="video/*">
  </div>

  <div class="toolbar">
    <button id="vPlayBtn" onclick="toggleVidPlay()">Play / Pause</button>
    <button onclick="stepFrame(-1)">◀ -1f</button>
    <button onclick="stepFrame(1)">+1f ▶</button>
    <button id="vs01" onclick="setVidSpeed(0.1)">0.1x</button>
    <button id="vs025" onclick="setVidSpeed(0.25)" class="active">0.25x</button>
    <button id="vs05" onclick="setVidSpeed(0.5)">0.5x</button>
    <button id="vs10" onclick="setVidSpeed(1.0)">1.0x</button>
    <button id="ctrlBtn" onclick="toggleNativeControls()">Controls</button>
    <span id="timeReadout" style="font-size:11.5px;color:#38BDF8;font-weight:700;margin-left:auto;">0.00 s</span>
  </div>

  <div class="seek-row">
    <input id="seekBar" type="range" min="0" max="1" step="0.01" value="0" aria-label="Video timeline scrubber" oninput="scrubVideo(this.value)">
  </div>
  <div id="vidStatus" class="vid-status">Select a phone video clip above to begin.</div>

  <div class="stage-wrap" id="stageWrap">
    <div id="vidPlaceholder" class="placeholder">Tap <strong>Choose File</strong> above to load a backyard DTL or Face-On clip right from your phone.</div>
    <video id="swingVid" playsinline muted preload="auto" style="display:none;"></video>
    <canvas id="drawCanvas"></canvas>
  </div>

  <div class="ghost-panel">
    <div class="toolbar">
      <button id="ghostToggleBtn" class="active" onclick="toggleGhost()">👻 Ghost: ON</button>
      <button id="gridToggleBtn" class="active" onclick="toggleGrid()">📐 Grid: ON</button>
      <button id="viewFaceBtn" class="active" onclick="setGhostView('face')">Face-On</button>
      <button id="viewDtlBtn" onclick="setGhostView('dtl')">DTL</button>
      <button id="flipBtn" onclick="toggleGhostFlip()">Right-Handed</button>
      <span style="font-size:10.5px;color:#FDE68A;font-weight:800;" id="ghostProLbl">Model: Standard</span>
      <span style="font-size:10.5px;color:#7DD3FC;font-weight:800;margin-left:auto;" id="ghostPhaseLbl">Phase: Address</span>
    </div>
    <div class="toolbar">
      <span style="font-size:11px;font-weight:800;color:#94A3B8;">Ghost Pose:</span>
      <button id="gp-0" class="active" onclick="setGhostPhase(0.0)">Address</button>
      <button id="gp-1" onclick="setGhostPhase(0.35)">Top</button>
      <button id="gp-2" onclick="setGhostPhase(0.55)">Slot / Drop</button>
      <button id="gp-3" onclick="setGhostPhase(0.72)">Impact</button>
      <button id="gp-4" onclick="setGhostPhase(1.0)">Finish</button>
    </div>
    <div class="ghost-sliders">
      <label class="g-ctrl">Phase <input id="gPhase" type="range" min="0" max="1" step="0.01" value="0" oninput="onGhostSlider()"></label>
      <label class="g-ctrl">Scale <input id="gScale" type="range" min="0.5" max="1.6" step="0.02" value="1.0" oninput="onGhostSlider()"></label>
      <label class="g-ctrl">Move X <input id="gOffX" type="range" min="-0.35" max="0.35" step="0.01" value="0" oninput="onGhostSlider()"></label>
      <label class="g-ctrl">Move Y <input id="gOffY" type="range" min="-0.25" max="0.25" step="0.01" value="0" oninput="onGhostSlider()"></label>
      <label class="g-ctrl">Tilt ° <input id="gTilt" type="range" min="-15" max="15" step="0.5" value="0" oninput="onGhostSlider()"></label>
      <label class="g-ctrl">Opacity <input id="gAlpha" type="range" min="0.15" max="0.95" step="0.05" value="0.6" oninput="onGhostSlider()"></label>
    </div>
  </div>

  <div class="toolbar">
    <span style="font-size:11px;font-weight:800;color:#94A3B8;">Draw Overlay:</span>
    <button id="tool-plane" class="active" onclick="setTool('plane')">Swing Plane (Line)</button>
    <button id="tool-head" onclick="setTool('head')">Head Box (Rect)</button>
    <button id="tool-post" onclick="setTool('post')">Lead-Leg Post (Line)</button>
    <button onclick="undoStroke()">Undo</button>
    <button onclick="clearStrokes()">Clear</button>
    <button class="warn" onclick="exportSnapshot()" style="margin-left:auto;">Save Frame PNG</button>
  </div>

  <div class="toolbar">
    <span style="font-size:11px;font-weight:800;color:#94A3B8;">Tag Key Moments:</span>
    <button id="bm-addr" onclick="bookmark('addr','Address')">Mark Address</button>
    <button id="bm-top"  onclick="bookmark('top','Top')">Mark Top</button>
    <button id="bm-imp"  onclick="bookmark('imp','Impact')">Mark Impact</button>
    <button id="bm-ext"  onclick="bookmark('ext','Ext')">Mark Ext</button>
  </div>
</div>

<script>
const vid = document.getElementById("swingVid");
const cvs = document.getElementById("drawCanvas");
const ctx = cvs.getContext("2d");
const seekBar = document.getElementById("seekBar");
const vidStatus = document.getElementById("vidStatus");
const vidInput = document.getElementById("vidInput");

let strokes = [];
let tool = "plane";
let drawing = false;
let startPt = null;
let curPt = null;
let marks = {};
let currentObjectUrl = null;
let currentFile = null;
let usedDataUrlFallback = false;
let framePrimed = false;
let currentSpeed = 0.25;

// Ghost Man-in-Black & Alignment Grid state
let ghostOn = true;
let gridOn = true;
let ghostView = "face"; // "face" or "dtl"
let ghostFlip = false;
let ghostPhase = 0.0;
let ghostScale = 1.0;
let ghostOffX = 0.0;
let ghostOffY = 0.0;
let ghostTiltDeg = 0.0;
let ghostAlpha = 0.6;
const PRO_PRESETS = __PRO_PRESETS_JSON__;
const ACTIVE_PRO_ID = __INITIAL_PRO_ID__;
const ACTIVE_PRO = PRO_PRESETS[ACTIVE_PRO_ID] || PRO_PRESETS.standard;
document.getElementById("ghostProLbl").textContent = "Model: " + (ACTIVE_PRO.label || "Standard");

vidInput.addEventListener("change", () => loadVideoFile(vidInput));

const BM_LABELS = {
  addr: "Mark Address",
  top: "Mark Top",
  imp: "Mark Impact",
  ext: "Mark Ext"
};

function setStatus(msg, isErr) {
  vidStatus.textContent = msg;
  vidStatus.className = isErr ? "vid-status err" : "vid-status";
}

function resetBookmarks() {
  marks = {};
  Object.keys(BM_LABELS).forEach(k => {
    const btn = document.getElementById("bm-" + k);
    if (btn) {
      btn.textContent = BM_LABELS[k];
      btn.className = "";
    }
  });
}

function syncCanvasSize() {
  const rect = cvs.getBoundingClientRect();
  if (rect.width > 0 && rect.height > 0) {
    cvs.width = rect.width;
    cvs.height = rect.height;
    redraw();
  }
}

window.addEventListener("resize", syncCanvasSize);

vid.onloadedmetadata = () => {
  const dur = Number.isFinite(vid.duration) ? vid.duration : 0;
  seekBar.max = dur > 0 ? dur.toFixed(2) : "1";
  seekBar.value = "0";
  vid.playbackRate = currentSpeed;
  if (!framePrimed) {
    framePrimed = true;
    const playPromise = vid.play();
    if (playPromise && playPromise.then) {
      playPromise.then(() => {
        vid.pause();
        if (dur > 0.01) vid.currentTime = 0.001;
        syncCanvasSize();
        updateReadout();
      }).catch(() => {
        if (dur > 0.01) vid.currentTime = 0.001;
        syncCanvasSize();
        updateReadout();
      });
    } else if (dur > 0.01) {
      vid.currentTime = 0.001;
    }
  }
  syncCanvasSize();
  updateReadout();
};

vid.onloadeddata = () => {
  syncCanvasSize();
  updateReadout();
  const dur = Number.isFinite(vid.duration) ? vid.duration.toFixed(2) : "?";
  const fname = (currentFile && currentFile.name) || "clip";
  setStatus("Loaded: " + fname + " (" + dur + "s) — press Play or drag the scrubber.", false);
};

vid.ontimeupdate = updateReadout;

vid.onerror = () => {
  if (!usedDataUrlFallback && currentFile && currentFile.size <= 40 * 1024 * 1024) {
    usedDataUrlFallback = true;
    setStatus("Retrying " + currentFile.name + " via fallback reader...", false);
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        vid.src = reader.result;
        vid.style.display = "block";
        document.getElementById("vidPlaceholder").style.display = "none";
        vid.load();
      }
    };
    reader.onerror = () => {
      vid.style.display = "none";
      document.getElementById("vidPlaceholder").style.display = "block";
      setStatus(
        "Could not decode this clip inside the telestrator player. Switch to Direct Phone Player (Android/iPhone) above.",
        true
      );
    };
    reader.readAsDataURL(currentFile);
    return;
  }
  vid.style.display = "none";
  document.getElementById("vidPlaceholder").style.display = "block";
  setStatus(
    "Could not decode this video in this browser (common with HEVC .MOV/.MP4 clips). Switch to Direct Phone Player (Android/iPhone) above.",
    true
  );
};

function loadVideoFile(input) {
  try {
    if (!input.files || !input.files.length) return;
    const file = input.files[0];
    currentFile = file;
    usedDataUrlFallback = false;
    framePrimed = false;
    if (currentObjectUrl) {
      URL.revokeObjectURL(currentObjectUrl);
    }
    currentObjectUrl = URL.createObjectURL(file);
    resetBookmarks();
    setStatus("Loading " + file.name + "...", false);
    vid.pause();
    vid.src = currentObjectUrl;
    vid.style.display = "block";
    document.getElementById("vidPlaceholder").style.display = "none";
    vid.playbackRate = currentSpeed;
    vid.load();
  } catch (err) {
    setStatus("Load error: " + (err && err.message ? err.message : String(err)) + " — try Direct Phone Player above.", true);
  }
}

function toggleNativeControls() {
  vid.controls = !vid.controls;
  cvs.style.pointerEvents = vid.controls ? "none" : "auto";
  document.getElementById("ctrlBtn").className = vid.controls ? "active" : "";
}

function scrubVideo(val) {
  if (!vid.src) return;
  vid.pause();
  vid.currentTime = parseFloat(val) || 0;
  updateReadout();
}

function toggleVidPlay() {
  if (!vid.src) return;
  if (vid.paused) vid.play();
  else vid.pause();
}

function stepFrame(dir) {
  if (!vid.src) return;
  vid.pause();
  const dur = Number.isFinite(vid.duration) ? vid.duration : 60;
  vid.currentTime = Math.max(0, Math.min(dur, vid.currentTime + dir * (1 / 30)));
  updateReadout();
}

function setVidSpeed(sp) {
  currentSpeed = sp;
  vid.playbackRate = sp;
  ["vs01","vs025","vs05","vs10"].forEach(id => document.getElementById(id).className = "");
  if (sp === 0.1) document.getElementById("vs01").className = "active";
  else if (sp === 0.25) document.getElementById("vs025").className = "active";
  else if (sp === 0.5) document.getElementById("vs05").className = "active";
  else document.getElementById("vs10").className = "active";
}

function updateReadout() {
  const cur = vid.currentTime || 0;
  const dur = Number.isFinite(vid.duration) ? vid.duration : 0;
  document.getElementById("timeReadout").textContent = cur.toFixed(2) + (dur > 0 ? " / " + dur.toFixed(2) + " s" : " s");
  if (dur > 0) {
    seekBar.max = dur.toFixed(2);
    seekBar.value = cur.toFixed(2);
  }
}

function setTool(t) {
  tool = t;
  ["plane","head","post"].forEach(k => document.getElementById("tool-" + k).className = (k === t ? "active" : ""));
}

function ptFromEvt(e) {
  const r = cvs.getBoundingClientRect();
  return [((e.clientX - r.left) / r.width) * cvs.width, ((e.clientY - r.top) / r.height) * cvs.height];
}

cvs.addEventListener("pointerdown", e => {
  syncCanvasSize();
  drawing = true;
  startPt = ptFromEvt(e);
  curPt = startPt;
});

cvs.addEventListener("pointermove", e => {
  if (!drawing) return;
  curPt = ptFromEvt(e);
  redraw();
});

function finishStroke() {
  if (!drawing) return;
  drawing = false;
  if (startPt && curPt) strokes.push({ tool, a: startPt, b: curPt });
  startPt = null;
  curPt = null;
  redraw();
}

cvs.addEventListener("pointerup", finishStroke);
cvs.addEventListener("pointercancel", finishStroke);

function drawShape(targetCtx, s) {
  targetCtx.save();
  targetCtx.lineWidth = 3;
  targetCtx.lineCap = "round";
  if (s.tool === "plane") {
    targetCtx.strokeStyle = "#38BDF8";
    targetCtx.beginPath(); targetCtx.moveTo(s.a[0], s.a[1]); targetCtx.lineTo(s.b[0], s.b[1]); targetCtx.stroke();
  } else if (s.tool === "post") {
    targetCtx.strokeStyle = "#34D399";
    targetCtx.beginPath(); targetCtx.moveTo(s.a[0], s.a[1]); targetCtx.lineTo(s.b[0], s.b[1]); targetCtx.stroke();
  } else {
    targetCtx.strokeStyle = "#F59E0B";
    targetCtx.strokeRect(s.a[0], s.a[1], s.b[0] - s.a[0], s.b[1] - s.a[1]);
  }
  targetCtx.restore();
}

function lerp(a, b, t) { return a + (b - a) * t; }

function lerpPose(pA, pB, t) {
  const out = {};
  Object.keys(pA).forEach(k => {
    out[k] = [lerp(pA[k][0], pB[k][0], t), lerp(pA[k][1], pB[k][1], t)];
  });
  return out;
}

// Normalized rig coordinates around (0, 0) = center-stance ground; -y is up
const FACE_POSES = [
  { p: 0.0,  head: [0.02, -0.78], neck: [0.01, -0.66], lSh: [-0.11, -0.63], rSh: [0.11, -0.60], lElb: [-0.10, -0.44], rElb: [0.10, -0.43], hands: [-0.03, -0.32], club: [0.01, -0.02], lHip: [-0.09, -0.38], rHip: [0.09, -0.38], lKnee: [-0.12, -0.19], rKnee: [0.12, -0.19], lFoot: [-0.14, 0.0], rFoot: [0.14, 0.0] },
  { p: 0.35, head: [0.04, -0.78], neck: [0.05, -0.66], lSh: [0.02, -0.62], rSh: [0.15, -0.65], lElb: [0.13, -0.60], rElb: [0.22, -0.56], hands: [0.21, -0.73], club: [-0.08, -0.82], lHip: [-0.04, -0.38], rHip: [0.11, -0.39], lKnee: [-0.06, -0.19], rKnee: [0.13, -0.19], lFoot: [-0.14, 0.0], rFoot: [0.14, 0.0] },
  { p: 0.55, head: [0.03, -0.76], neck: [0.01, -0.64], lSh: [-0.08, -0.61], rSh: [0.12, -0.57], lElb: [0.02, -0.48], rElb: [0.12, -0.42], hands: [0.10, -0.44], club: [0.26, -0.60], lHip: [-0.11, -0.37], rHip: [0.07, -0.38], lKnee: [-0.13, -0.19], rKnee: [0.09, -0.19], lFoot: [-0.14, 0.0], rFoot: [0.14, 0.0] },
  { p: 0.72, head: [0.03, -0.78], neck: [-0.01, -0.66], lSh: [-0.12, -0.64], rSh: [0.10, -0.58], lElb: [-0.10, -0.45], rElb: [0.07, -0.42], hands: [-0.06, -0.33], club: [0.00, -0.02], lHip: [-0.13, -0.38], rHip: [0.04, -0.38], lKnee: [-0.14, -0.19], rKnee: [0.06, -0.18], lFoot: [-0.14, 0.0], rFoot: [0.12, -0.02] },
  { p: 1.0,  head: [-0.08, -0.80], neck: [-0.09, -0.68], lSh: [-0.18, -0.64], rSh: [-0.02, -0.66], lElb: [-0.23, -0.59], rElb: [-0.12, -0.60], hands: [-0.20, -0.74], club: [0.07, -0.70], lHip: [-0.13, -0.40], rHip: [-0.02, -0.40], lKnee: [-0.14, -0.20], rKnee: [0.00, -0.18], lFoot: [-0.14, 0.0], rFoot: [0.10, -0.05] }
];

const DTL_POSES = [
  { p: 0.0,  head: [0.10, -0.76], neck: [0.04, -0.65], lSh: [0.05, -0.62], rSh: [0.02, -0.60], lElb: [0.11, -0.45], rElb: [0.08, -0.44], hands: [0.16, -0.34], club: [0.34, -0.02], lHip: [-0.08, -0.39], rHip: [-0.06, -0.39], lKnee: [0.02, -0.20], rKnee: [0.01, -0.20], lFoot: [-0.03, 0.0], rFoot: [-0.01, 0.0] },
  { p: 0.35, head: [0.09, -0.76], neck: [0.03, -0.65], lSh: [0.09, -0.60], rSh: [-0.06, -0.64], lElb: [0.04, -0.63], rElb: [-0.10, -0.54], hands: [-0.06, -0.72], club: [0.12, -0.84], lHip: [-0.06, -0.39], rHip: [-0.10, -0.40], lKnee: [0.03, -0.20], rKnee: [-0.02, -0.20], lFoot: [-0.03, 0.0], rFoot: [-0.01, 0.0] },
  { p: 0.55, head: [0.09, -0.74], neck: [0.03, -0.63], lSh: [0.07, -0.60], rSh: [-0.02, -0.58], lElb: [0.08, -0.48], rElb: [0.02, -0.45], hands: [0.08, -0.44], club: [-0.10, -0.56], lHip: [-0.07, -0.38], rHip: [-0.05, -0.38], lKnee: [0.02, -0.20], rKnee: [0.01, -0.19], lFoot: [-0.03, 0.0], rFoot: [-0.01, 0.0] },
  { p: 0.72, head: [0.10, -0.76], neck: [0.04, -0.65], lSh: [0.03, -0.62], rSh: [0.05, -0.59], lElb: [0.10, -0.45], rElb: [0.08, -0.43], hands: [0.15, -0.34], club: [0.34, -0.02], lHip: [-0.09, -0.39], rHip: [-0.04, -0.38], lKnee: [-0.01, -0.20], rKnee: [0.03, -0.18], lFoot: [-0.03, 0.0], rFoot: [-0.01, -0.03] },
  { p: 1.0,  head: [0.02, -0.80], neck: [0.00, -0.68], lSh: [-0.08, -0.65], rSh: [0.08, -0.64], lElb: [-0.12, -0.60], rElb: [0.06, -0.61], hands: [-0.08, -0.74], club: [-0.26, -0.66], lHip: [-0.03, -0.40], rHip: [0.03, -0.40], lKnee: [-0.02, -0.20], rKnee: [0.03, -0.18], lFoot: [-0.03, 0.0], rFoot: [-0.01, -0.06] }
];

function sampleGhostPose(phase) {
  const list = ghostView === "dtl" ? DTL_POSES : FACE_POSES;
  let pose = list[list.length - 1];
  for (let i = 0; i < list.length - 1; i++) {
    if (phase <= list[i + 1].p) {
      const span = Math.max(0.0001, list[i + 1].p - list[i].p);
      const t = Math.max(0, Math.min(1, (phase - list[i].p) / span));
      pose = lerpPose(list[i], list[i + 1], t);
      break;
    }
  }
  // Apply subtle Tour Pro archetype modifiers (address hand height, backswing length, finish height)
  const mod = {};
  Object.keys(pose).forEach(k => { mod[k] = [pose[k][0], pose[k][1]]; });
  const up = ACTIVE_PRO.address_upright || 0.0;
  const topScale = ACTIVE_PRO.top_height || 1.0;
  const finScale = ACTIVE_PRO.finish_high || 1.0;
  if (phase < 0.2 && up !== 0) {
    mod.hands[1] -= up;
  } else if (phase >= 0.2 && phase <= 0.6) {
    const w = 1 - Math.abs(phase - 0.35) / 0.25;
    if (w > 0) {
      mod.hands[1] = mod.hands[1] * (1 + (topScale - 1) * w);
      mod.club[1] = mod.club[1] * (1 + (topScale - 1) * w);
    }
  } else if (phase > 0.8) {
    const w = (phase - 0.8) / 0.2;
    mod.hands[1] = mod.hands[1] * (1 + (finScale - 1) * w);
  }
  return mod;
}

function drawGridOverlay(targetCtx, w, h) {
  if (!gridOn) return;
  targetCtx.save();
  targetCtx.translate(w * 0.5, h * 0.5);
  targetCtx.rotate((ghostTiltDeg * Math.PI) / 180);
  targetCtx.translate(-w * 0.5, -h * 0.5);

  targetCtx.strokeStyle = "rgba(148, 163, 184, 0.24)";
  targetCtx.lineWidth = 1;
  const cols = 6;
  const rows = 5;
  for (let i = 1; i < cols; i++) {
    const x = (w / cols) * i;
    targetCtx.beginPath(); targetCtx.moveTo(x, 0); targetCtx.lineTo(x, h); targetCtx.stroke();
  }
  for (let j = 1; j < rows; j++) {
    const y = (h / rows) * j;
    targetCtx.beginPath(); targetCtx.moveTo(0, y); targetCtx.lineTo(w, y); targetCtx.stroke();
  }
  // Center plumb line & horizon guide
  targetCtx.strokeStyle = "rgba(56, 189, 248, 0.42)";
  targetCtx.setLineDash([6, 6]);
  targetCtx.beginPath(); targetCtx.moveTo(w * 0.5, 0); targetCtx.lineTo(w * 0.5, h); targetCtx.stroke();
  targetCtx.beginPath(); targetCtx.moveTo(0, h * 0.88); targetCtx.lineTo(w, h * 0.88); targetCtx.stroke();
  targetCtx.restore();
}

function drawGhostOverlay(targetCtx, w, h) {
  if (!ghostOn) return;
  const pose = sampleGhostPose(ghostPhase);
  const cx = w * (0.5 + ghostOffX);
  const cy = h * (0.88 + ghostOffY);
  const unit = Math.min(w, h) * 0.82 * ghostScale;
  const flip = ghostFlip ? -1 : 1;

  function toPx(pt) {
    return [pt[0] * flip * unit, pt[1] * unit];
  }

  targetCtx.save();
  targetCtx.globalAlpha = ghostAlpha;
  targetCtx.translate(cx, cy);
  targetCtx.rotate((ghostTiltDeg * Math.PI) / 180);
  targetCtx.lineCap = "round";
  targetCtx.lineJoin = "round";

  const pts = {};
  Object.keys(pose).forEach(k => { if (k !== "p") pts[k] = toPx(pose[k]); });

  function seg(a, b, color, width) {
    targetCtx.strokeStyle = color;
    targetCtx.lineWidth = width;
    targetCtx.beginPath();
    targetCtx.moveTo(a[0], a[1]);
    targetCtx.lineTo(b[0], b[1]);
    targetCtx.stroke();
  }

  // Pelvis & spine
  const hipMid = [(pts.lHip[0] + pts.rHip[0]) / 2, (pts.lHip[1] + pts.rHip[1]) / 2];
  seg(pts.lHip, pts.rHip, "#38BDF8", 6);
  seg(hipMid, pts.neck, "#38BDF8", 7);
  seg(pts.lSh, pts.rSh, "#38BDF8", 6);

  // Legs (highlight Lead Leg / Little Rock in emerald)
  seg(pts.lHip, pts.lKnee, "#34D399", 6);
  seg(pts.lKnee, pts.lFoot, "#34D399", 6);
  seg(pts.rHip, pts.rKnee, "#38BDF8", 5);
  seg(pts.rKnee, pts.rFoot, "#38BDF8", 5);

  // Arms
  seg(pts.lSh, pts.lElb, "#7DD3FC", 5);
  seg(pts.lElb, pts.hands, "#7DD3FC", 5);
  seg(pts.rSh, pts.rElb, "#38BDF8", 5);
  seg(pts.rElb, pts.hands, "#38BDF8", 5);

  // Golf club shaft + head
  seg(pts.hands, pts.club, "#F59E0B", 3.5);
  targetCtx.fillStyle = "#F59E0B";
  targetCtx.beginPath();
  targetCtx.arc(pts.club[0], pts.club[1], 5, 0, Math.PI * 2);
  targetCtx.fill();

  // Head circle + head stability halo
  targetCtx.strokeStyle = "#38BDF8";
  targetCtx.lineWidth = 3;
  targetCtx.beginPath();
  targetCtx.arc(pts.head[0], pts.head[1], unit * 0.065, 0, Math.PI * 2);
  targetCtx.stroke();

  // Glowing Fulcrum Points (Lead Shoulder Hub, Hands/Wrist Hinge, Lead Foot Little Rock)
  [pts.lSh, pts.hands, pts.lFoot].forEach(fp => {
    targetCtx.fillStyle = "rgba(245, 158, 11, 0.9)";
    targetCtx.beginPath();
    targetCtx.arc(fp[0], fp[1], 5.5, 0, Math.PI * 2);
    targetCtx.fill();
  });

  targetCtx.restore();
}

function toggleGhost() {
  ghostOn = !ghostOn;
  const b = document.getElementById("ghostToggleBtn");
  b.textContent = ghostOn ? "👻 Ghost: ON" : "👻 Ghost: OFF";
  b.className = ghostOn ? "active" : "";
  redraw();
}

function toggleGrid() {
  gridOn = !gridOn;
  const b = document.getElementById("gridToggleBtn");
  b.textContent = gridOn ? "📐 Grid: ON" : "📐 Grid: OFF";
  b.className = gridOn ? "active" : "";
  redraw();
}

function setGhostView(v) {
  ghostView = v;
  document.getElementById("viewFaceBtn").className = v === "face" ? "active" : "";
  document.getElementById("viewDtlBtn").className = v === "dtl" ? "active" : "";
  redraw();
}

function toggleGhostFlip() {
  ghostFlip = !ghostFlip;
  const b = document.getElementById("flipBtn");
  b.textContent = ghostFlip ? "Left-Handed" : "Right-Handed";
  b.className = ghostFlip ? "active" : "";
  redraw();
}

function updateGhostPhaseLabel(p) {
  const lbl = p < 0.15 ? "Address" : (p < 0.45 ? "Top" : (p < 0.64 ? "Slot / Drop" : (p < 0.85 ? "Impact" : "Finish")));
  document.getElementById("ghostPhaseLbl").textContent = "Phase: " + lbl + " (" + Math.round(p * 100) + "%)";
  const presets = [0.0, 0.35, 0.55, 0.72, 1.0];
  presets.forEach((pv, idx) => {
    const el = document.getElementById("gp-" + idx);
    if (el) el.className = Math.abs(p - pv) < 0.04 ? "active" : "";
  });
}

function setGhostPhase(p) {
  ghostPhase = p;
  document.getElementById("gPhase").value = String(p);
  updateGhostPhaseLabel(p);
  redraw();
}

function onGhostSlider() {
  ghostPhase = parseFloat(document.getElementById("gPhase").value) || 0;
  ghostScale = parseFloat(document.getElementById("gScale").value) || 1.0;
  ghostOffX = parseFloat(document.getElementById("gOffX").value) || 0;
  ghostOffY = parseFloat(document.getElementById("gOffY").value) || 0;
  ghostTiltDeg = parseFloat(document.getElementById("gTilt").value) || 0;
  ghostAlpha = parseFloat(document.getElementById("gAlpha").value) || 0.6;
  updateGhostPhaseLabel(ghostPhase);
  redraw();
}

function redraw() {
  ctx.clearRect(0, 0, cvs.width, cvs.height);
  drawGridOverlay(ctx, cvs.width, cvs.height);
  drawGhostOverlay(ctx, cvs.width, cvs.height);
  strokes.forEach(s => drawShape(ctx, s));
  if (drawing && startPt && curPt) drawShape(ctx, { tool, a: startPt, b: curPt });
}

function undoStroke() { strokes.pop(); redraw(); }
function clearStrokes() { strokes = []; redraw(); }

function bookmark(key, label) {
  if (!vid.src) return;
  const btn = document.getElementById("bm-" + key);
  if (marks[key] === undefined) {
    marks[key] = vid.currentTime;
    btn.textContent = label + " (" + vid.currentTime.toFixed(2) + "s)";
    btn.className = "active";
  } else {
    vid.pause();
    vid.currentTime = marks[key];
    updateReadout();
  }
}

function exportSnapshot() {
  if (!vid.src) return;
  const out = document.createElement("canvas");
  out.width = vid.videoWidth || cvs.width;
  out.height = vid.videoHeight || cvs.height;
  const octx = out.getContext("2d");
  octx.drawImage(vid, 0, 0, out.width, out.height);
  drawGridOverlay(octx, out.width, out.height);
  drawGhostOverlay(octx, out.width, out.height);
  const sx = out.width / Math.max(cvs.width, 1);
  const sy = out.height / Math.max(cvs.height, 1);
  strokes.forEach(s => {
    drawShape(octx, {
      tool: s.tool,
      a: [s.a[0] * sx, s.a[1] * sy],
      b: [s.b[0] * sx, s.b[1] * sy]
    });
  });
  const a = document.createElement("a");
  a.download = "swing_biometrics_" + (vid.currentTime || 0).toFixed(2) + "s.png";
  a.href = out.toDataURL("image/png");
  a.click();
}

syncCanvasSize();
</script>
</body>
</html>"""
    return html_tpl.replace("__PRO_PRESETS_JSON__", presets_json).replace("__INITIAL_PRO_ID__", init_pro_json)



_VIDEO_CHECKLIST = [
    ("1. Grip & Athletic Balance", "Set your grip once at address; balanced athletic posture like catching a footy."),
    ("2. Eye & Low-Point Stability", "Head/dominant eye stays steady until impact — no early stand-up or peeking."),
    ("3. X-Load -> Little Rock Post", "Front-lead / back-trail load, then fire back-lead heel and post straight on lead leg."),
    ("4. Balanced Tour Finish", "Chest faces target, weight 90% on posted lead leg, effortless hold for 2 seconds."),
]


def render_video_lab_tab(profile: B.DominanceProfile, max_level: int) -> None:
    """Render Tour Pro Body Matcher, private phone video analyzer, 4-point self-check, and remote coaching card."""
    st.subheader("🎥 Simple Phone Video Analysis & Tour Pro Ghost Matcher")
    st.caption(
        "Match your body build & dominance wiring to a Tour Pro swing archetype, then overlay their Ghost Man-in-Black directly onto your 1080p clip."
    )

    with st.container(border=True):
        st.markdown("### 🏆 Tour Pro Body-Profile Matcher")
        b1, b2, b3 = st.columns(3)
        height_cm = b1.slider("Height (cm)", min_value=150, max_value=205, value=180, key="pro_height_cm")
        weight_kg = b2.slider("Weight (kg)", min_value=50, max_value=125, value=82, key="pro_weight_kg")
        flexibility = (
            b3.segmented_control(
                "Mobility / Backswing Turn",
                ["Tight / Compact", "Moderate", "High"],
                default="Moderate",
                key="pro_flex",
            )
            or "Moderate"
        )

        matches = PM.match_tour_pros(
            height_cm=height_cm,
            weight_kg=weight_kg,
            flexibility=flexibility,
            dominance_archetype=profile.archetype,
            dominant_eye=profile.dominant_eye,
            swing_side=profile.swing_side,
        )
        top1 = matches[0]
        top_pro: PM.TourProProfile = top1["pro"]
        st.success(
            f"**#1 Swing Match: {top_pro.name} ({top1['match_pct']}% fit)** — *{top_pro.why_it_works}*  \n"
            f"**Signature Feel:** `{top_pro.signature_feel}`"
        )

        t_cols = st.columns(3)
        for col, item in zip(t_cols, matches[:3]):
            p: PM.TourProProfile = item["pro"]
            col.metric(p.name, f"{item['match_pct']}% Match", f"{p.height_cm} cm · {p.weight_kg} kg · {p.flexibility}", delta_color="off")

        pro_options = {p.pro_id: f"{p.name} ({item['match_pct']}% match)" for item in matches for p in [item["pro"]]}
        pro_options["standard"] = "Standard Man-in-Black (Neutral)"
        selected_pro_id = st.selectbox(
            "Select Ghost Pro Overlay for Video Lab",
            options=list(pro_options.keys()),
            format_func=lambda k: pro_options[k],
            key="vid_ghost_pro_id",
        )

    player_mode = (
        st.segmented_control(
            "Video Player Mode",
            ["Telestrator Slow-Mo Lab", "Direct Phone Player (Android/iPhone)"],
            default="Telestrator Slow-Mo Lab",
            key="vid_player_mode",
        )
        or "Telestrator Slow-Mo Lab"
    )

    if player_mode == "Telestrator Slow-Mo Lab":
        st.caption(
            "📷 **Square Camera Tip (avoids false angles):** Film **1080p** at **hip height** — **DTL** straight down the hand/toe line, **Face-On** at 90° straight across from your chest. Use **📐 Grid** & **Tilt °** to level uneven ground."
        )
        st.iframe(
            _video_biometrics_html(selected_pro_id),
            height=830,
            alt="Private phone video swing analyzer with Tour Pro Ghost Man-in-Black overlay, alignment grid, slow-motion controls, and telestrator",
        )
        st.caption("If your phone browser stalls on the telestrator player, switch to **Direct Phone Player (Android/iPhone)** above.")
    else:
        up_vid = st.file_uploader(
            "Choose a swing video from your phone (MP4 / MOV / WEBM)",
            type=["mp4", "mov", "m4v", "webm"],
            key="vid_direct_upload",
        )
        if up_vid is not None:
            st.video(up_vid.getvalue(), format=up_vid.type or "video/mp4")
            st.info(
                "Tip: Tap the 3-dot menu on the video player for slow-mo (0.25x / 0.5x). "
                "If you only hear audio or see a blank frame on a laptop, the phone recorded in HEVC/H.265 — "
                "set phone camera to **H.264 / Most Compatible** or open in Safari/Edge."
            )
        else:
            st.info("Select your phone video clip above to play it directly.")

    with st.container(border=True):
        st.markdown("### ✅ Simple 4-Point Video Self-Check")
        c1, c2 = st.columns(2)
        for idx, (title, detail) in enumerate(_VIDEO_CHECKLIST):
            target_col = c1 if idx % 2 == 0 else c2
            with target_col:
                st.checkbox(f"**{title}** — {detail}", key=f"vid_chk_{idx}")

    with st.container(border=True):
        st.markdown("### 📋 Remote Coaching Card (Share With a Pro or Keep for Range)")
        p1, p2, p3 = st.columns(3)
        student_name = p1.text_input("Student Name", value="Geoff", key="vid_student")
        pro_name = p2.text_input("Coach / Pro", value="Brad (Mangrove Pro)", key="vid_pro")
        club_used = p3.text_input("Club Reviewed", value="7 Iron / Driver", key="vid_club")

        avail = B.get_lessons_by_level(int(max_level), include_beginner=True)
        chosen_titles = st.multiselect(
            "Assigned Man-in-Black Motions (Pick 1–2 Max)",
            options=[l.title for l in avail],
            default=[avail[-1].title] if avail else [],
            key="vid_chosen_motions",
        )
        chosen_objs = [l for l in avail if l.title in chosen_titles]
        coach_notes = st.text_area(
            "Simple Feel Note (No Muscle Talk)",
            value="Lock grip at address, stare 1 inch ahead of the ball on irons, Turn -> Drop -> Post.",
            height=80,
            key="vid_notes",
        )
        card_text = B.format_remote_lesson_card(student_name, pro_name, profile, chosen_objs, club_used, coach_notes)
        with st.expander("Preview & Download Coaching Card"):
            st.code(card_text, language="text")
            st.download_button(
                "⬇️ Download Coaching Card (.txt)",
                data=card_text.encode("utf-8"),
                file_name=f"{student_name.strip().lower().replace(' ', '_') or 'player'}_swing_card.txt",
                mime="text/plain",
                width="stretch",
                key="vid_dl_card",
            )
