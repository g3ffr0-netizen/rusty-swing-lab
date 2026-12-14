"""Simple Phone Video Analysis & Remote Coaching Card Tab."""
from __future__ import annotations

import streamlit as st

from lab import biometrics as B


def _video_biometrics_html() -> str:
    """Self-contained client-side HTML5 slow-mo swing video scrubber + telestrator overlay canvas."""
    return """<!DOCTYPE html>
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
</style>
</head>
<body>
<div class="lab">
  <div class="top-row">
    <div>
      <div style="font-size:14px;font-weight:800;color:#34D399;">Private Phone Video Biometrics Lab <span style="font-size:11px;background:#064E3B;color:#A7F3D0;padding:2px 7px;border-radius:999px;margin-left:6px;">v2.1 · Ready</span></div>
      <div style="font-size:11.5px;color:#94A3B8;">Pick any phone MP4/MOV clip. Step frame-by-frame, draw plane/head/leg lines, and export snapshot PNGs.</div>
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

function redraw() {
  ctx.clearRect(0, 0, cvs.width, cvs.height);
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
</script>
</body>
</html>"""



_VIDEO_CHECKLIST = [
    ("1. Grip & Athletic Balance", "Set your grip once at address; balanced athletic posture like catching a footy."),
    ("2. Eye & Low-Point Stability", "Head/dominant eye stays steady until impact — no early stand-up or peeking."),
    ("3. X-Load -> Little Rock Post", "Front-lead / back-trail load, then fire back-lead heel and post straight on lead leg."),
    ("4. Balanced Tour Finish", "Chest faces target, weight 90% on posted lead leg, effortless hold for 2 seconds."),
]


def render_video_lab_tab(profile: B.DominanceProfile, max_level: int) -> None:
    """Render private phone video analyzer, 4-point self-check, and remote coaching card builder."""
    st.subheader("🎥 Simple Phone Video Analysis")
    st.caption(
        "100% private in your browser — nothing is uploaded to a server. Load a phone clip, scrub in slow-mo, draw shaft/spine lines, and save a snapshot."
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
        st.iframe(
            _video_biometrics_html(),
            height=700,
            alt="Private phone video swing analyzer with slow-motion controls and telestrator overlay",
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
