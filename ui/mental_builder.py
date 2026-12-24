"""Progressive Mind Coach UI (Level 0 First-Timer -> Level 3 Tour), Box Breathing Pacer & Cross-Tab Cue Helper."""
from __future__ import annotations

import streamlit as st

from lab import biometrics as B
from lab import mental as M


def box_breathing_pacer_html() -> str:
    """Self-contained zero-CDN visual Box Breathing (4-4-4-4) & Calm (4-4-4) Pacer."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
  body { background: transparent; color: #F1F5F9; padding: 4px; }
  .pacer-card {
    background: linear-gradient(160deg, #0E1914 0%, #12211A 100%);
    border: 1px solid #253D32;
    border-radius: 14px;
    padding: 14px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    max-width: 100%;
  }
  .controls {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 6px;
    width: 100%;
  }
  button {
    cursor: pointer;
    background: #172720;
    color: #E2E8F0;
    border: 1px solid #2D473C;
    border-radius: 8px;
    padding: 6px 11px;
    font-size: 12px;
    font-weight: 700;
  }
  button:hover { border-color: #34D399; }
  button.active { background: #059669; border-color: #34D399; color: #FFFFFF; }
  button.primary { background: #10B981; border-color: #34D399; color: #052E16; }
  .ring-wrap {
    position: relative;
    width: 150px;
    height: 150px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 4px 0;
  }
  .ring {
    width: 84px;
    height: 84px;
    border-radius: 50%;
    border: 4px solid #34D399;
    background: radial-gradient(circle, rgba(16,185,129,0.28) 0%, rgba(16,185,129,0.04) 70%);
    transition: width 3.9s ease-in-out, height 3.9s ease-in-out, border-color 0.4s ease;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
  }
  .ring.expand { width: 142px; height: 142px; border-color: #38BDF8; }
  .ring.hold { border-color: #FACC15; }
  .ring.shrink { width: 84px; height: 84px; border-color: #34D399; }
  .phase-lbl { font-size: 13px; font-weight: 800; color: #FFFFFF; letter-spacing: 0.03em; }
  .count-lbl { font-size: 22px; font-weight: 900; color: #A7F3D0; line-height: 1.1; }
  .status-msg {
    font-size: 12.5px;
    color: #CBD5E1;
    text-align: center;
    min-height: 18px;
    font-weight: 600;
  }
  .status-msg.ready { color: #34D399; font-weight: 800; }
</style>
</head>
<body>
<div class="pacer-card">
  <div class="controls">
    <button id="modeBox" class="active" onclick="setMode('box')">Box 4-4-4-4</button>
    <button id="modeCalm" onclick="setMode('calm')">Calm 4-4-4</button>
    <button id="cyc1" class="active" onclick="setCycles(1)">1 Cycle</button>
    <button id="cyc2" onclick="setCycles(2)">2 Cycles</button>
  </div>

  <div class="ring-wrap">
    <div id="breathRing" class="ring">
      <div id="phaseLbl" class="phase-lbl">Ready</div>
      <div id="countLbl" class="count-lbl">4</div>
    </div>
  </div>

  <div id="statusMsg" class="status-msg">Calm your breathing behind the ball, then step in.</div>

  <div class="controls">
    <button id="startBtn" class="primary" onclick="startPacer()">Start Breath</button>
    <button onclick="resetPacer()">Reset</button>
  </div>
</div>

<script>
let mode = "box";
let maxCycles = 1;
let timerId = null;
let phaseIdx = 0;
let secLeft = 4;
let cycleNum = 0;

function getPhases() {
  if (mode === "calm") {
    return [
      { name: "Inhale", secs: 4, cls: "expand" },
      { name: "Hold", secs: 4, cls: "expand hold" },
      { name: "Exhale", secs: 4, cls: "shrink" }
    ];
  }
  return [
    { name: "Inhale", secs: 4, cls: "expand" },
    { name: "Hold", secs: 4, cls: "expand hold" },
    { name: "Exhale", secs: 4, cls: "shrink" },
    { name: "Hold", secs: 4, cls: "shrink hold" }
  ];
}

function setMode(m) {
  mode = m;
  document.getElementById("modeBox").className = m === "box" ? "active" : "";
  document.getElementById("modeCalm").className = m === "calm" ? "active" : "";
  resetPacer();
}

function setCycles(c) {
  maxCycles = c;
  document.getElementById("cyc1").className = c === 1 ? "active" : "";
  document.getElementById("cyc2").className = c === 2 ? "active" : "";
  resetPacer();
}

function renderPhase(p) {
  const ring = document.getElementById("breathRing");
  ring.className = "ring " + p.cls;
  document.getElementById("phaseLbl").textContent = p.name;
  document.getElementById("countLbl").textContent = String(secLeft);
  document.getElementById("statusMsg").className = "status-msg";
  document.getElementById("statusMsg").textContent =
    "Cycle " + (cycleNum + 1) + " of " + maxCycles + " · " + p.name + " slowly";
}

function startPacer() {
  resetPacer();
  const phases = getPhases();
  cycleNum = 0;
  phaseIdx = 0;
  secLeft = phases[0].secs;
  renderPhase(phases[0]);
  timerId = setInterval(() => {
    secLeft -= 1;
    if (secLeft > 0) {
      document.getElementById("countLbl").textContent = String(secLeft);
      return;
    }
    const list = getPhases();
    phaseIdx += 1;
    if (phaseIdx >= list.length) {
      phaseIdx = 0;
      cycleNum += 1;
      if (cycleNum >= maxCycles) {
        clearInterval(timerId);
        timerId = null;
        document.getElementById("breathRing").className = "ring shrink";
        document.getElementById("phaseLbl").textContent = "Go";
        document.getElementById("countLbl").textContent = "✓";
        const msg = document.getElementById("statusMsg");
        msg.className = "status-msg ready";
        msg.textContent = "Ready — step in & swing to your finish";
        return;
      }
    }
    secLeft = list[phaseIdx].secs;
    renderPhase(list[phaseIdx]);
  }, 1000);
}

function resetPacer() {
  if (timerId) {
    clearInterval(timerId);
    timerId = null;
  }
  document.getElementById("breathRing").className = "ring";
  document.getElementById("phaseLbl").textContent = "Ready";
  document.getElementById("countLbl").textContent = "4";
  const msg = document.getElementById("statusMsg");
  msg.className = "status-msg";
  msg.textContent = "Calm your breathing behind the ball, then step in.";
}
</script>
</body>
</html>"""


def _mental_reset_html(
    think_steps: list[str] | None = None,
    play_steps: list[str] | None = None,
    crossing_trigger: str = "",
    active_cue: str = "",
) -> str:
    """Backwards-compatible alias returning the clean Box Breathing Visual Pacer HTML."""
    return box_breathing_pacer_html()


def ensure_mind_state(swing_side: str, max_level: int) -> dict[str, str]:
    """Initialize and auto-flip shared Mind Coach selections in st.session_state."""
    defaults = M.default_mind_selections(swing_side, max_level)
    prev_side = st.session_state.get("mind_last_swing_side")

    for k, default_val in (
        ("mind_breath_reset", defaults["breath_reset"]),
        ("mind_start_trigger", defaults["start_trigger"]),
        ("mind_active_feel", defaults["active_feel"]),
        ("mind_bad_shot_reset", defaults["bad_shot_reset"]),
    ):
        if k not in st.session_state or not str(st.session_state[k]).strip():
            st.session_state[k] = default_val

    if prev_side and prev_side != swing_side:
        st.session_state["mind_start_trigger"] = M.flip_side_text(
            str(st.session_state["mind_start_trigger"]), swing_side
        )
        st.session_state["mind_active_feel"] = M.flip_side_text(
            str(st.session_state["mind_active_feel"]), swing_side
        )
    st.session_state["mind_last_swing_side"] = swing_side

    return {
        "breath_reset": str(st.session_state["mind_breath_reset"]),
        "start_trigger": str(st.session_state["mind_start_trigger"]),
        "active_feel": str(st.session_state["mind_active_feel"]),
        "bad_shot_reset": str(st.session_state["mind_bad_shot_reset"]),
    }


def render_active_mind_cue(tab_key: str, profile: B.DominanceProfile, max_level: int) -> None:
    """Render a slim, non-intrusive 1-line active Mind Coach cue strip on any Lab tab."""
    selections = ensure_mind_state(profile.swing_side, int(max_level))
    cue_line = M.format_tab_mind_cue(
        tab_key,
        selections=selections,
        swing_side=profile.swing_side,
        dominant_eye=profile.dominant_eye,
        level=int(max_level),
    )
    st.caption(cue_line)


def render_mental_builder_tab(profile: B.DominanceProfile, max_level: int = 0) -> None:
    """Render progressive Mind Coach (Level 0 First-Timer -> Level 3 Tour) + Box Breathing Pacer."""
    lvl = max(0, min(3, int(max_level)))
    selections = ensure_mind_state(profile.swing_side, lvl)

    level_titles = {
        0: "🧠 Mind Coach · Level 0 — Breathe, Load, Finish",
        1: "🧠 Mind Coach · Level 1 — Big Target & Tempo",
        2: "🧠 Mind Coach · Level 2 — Think Box → Cross the Line → Play Box",
        3: "🧠 Mind Coach · Level 3 — Target Lock & Pressure Proofing",
    }
    st.subheader(level_titles[lvl])

    # Level-appropriate intro
    if lvl == 0:
        st.info(
            "**Why Less Is More:** A golf swing lasts about 1.2 seconds — way too fast for checklists over the ball. "
            "Calm your breathing behind the ball, load up, then commit everything from the top to a balanced finish so the ball just gets in the way."
        )
    elif lvl == 1:
        st.info(
            "**Two Simple Steps:** Behind the ball, take one calm breath and pick the widest patch of safe green grass. "
            "Over the ball, hold just ONE finish feel — zero mechanics."
        )
    elif lvl == 2:
        st.info(
            "**Separate Planning From Swinging:** Do all club, wind, and lie math in the Think Box behind the ball, "
            "cross the line with your trigger, then step into the Play Box with only your target window and one active feel."
        )
    else:
        st.info(
            f"**Target Lock & Pressure Proofing ({profile.dominant_eye}-Eye Quiet Eye):** Lock your {profile.dominant_eye.lower()} eye "
            "onto a distal micro-target, reframe tournament nerves as fuel, and commit 100% to your routine over the ball."
        )

    # Curated selectors (auto-flipped by Swing Side, progressive by Level)
    triggers = M.get_start_triggers(lvl, profile.swing_side)
    feels = M.get_swing_feels(lvl, profile.swing_side)

    with st.container(border=True):
        st.markdown("### 1. Your Active On-Course Cues *(Synced Across All 5 Tabs)*")
        c1, c2 = st.columns(2)

        cur_breath = selections["breath_reset"]
        breath_idx = M.BREATH_RESETS.index(cur_breath) if cur_breath in M.BREATH_RESETS else 0
        breath_choice = c1.selectbox(
            "Behind-the-Ball Breath Reset",
            options=M.BREATH_RESETS,
            index=breath_idx,
            key="mc_sel_breath",
        )

        cur_trig = selections["start_trigger"]
        trig_opts = triggers + ["Custom..."]
        trig_idx = trig_opts.index(cur_trig) if cur_trig in trig_opts else 0
        trig_sel = c2.selectbox(
            "Start-Down Trigger",
            options=trig_opts,
            index=trig_idx,
            key="mc_sel_trigger",
        )
        if trig_sel == "Custom...":
            active_trigger = c2.text_input(
                "Custom Trigger (2–5 words)",
                value=cur_trig,
                key="mc_custom_trigger",
            ).strip() or triggers[0]
        else:
            active_trigger = trig_sel

        c3, c4 = st.columns(2)
        cur_feel = selections["active_feel"]
        feel_opts = feels + ["Custom..."]
        feel_idx = feel_opts.index(cur_feel) if cur_feel in feel_opts else 0
        feel_sel = c3.selectbox(
            "Swing / Finish Feel",
            options=feel_opts,
            index=feel_idx,
            key="mc_sel_feel",
        )
        if feel_sel == "Custom...":
            active_feel = c3.text_input(
                "Custom Swing / Finish Feel",
                value=cur_feel,
                key="mc_custom_feel",
            ).strip() or feels[0]
        else:
            active_feel = feel_sel

        cur_reset = selections["bad_shot_reset"]
        reset_idx = M.BAD_SHOT_RESETS.index(cur_reset) if cur_reset in M.BAD_SHOT_RESETS else 0
        bad_shot_reset = c4.selectbox(
            "Phone-Free Bad-Shot Reset",
            options=M.BAD_SHOT_RESETS,
            index=reset_idx,
            key="mc_sel_reset",
        )

        # Persist active selections in shared session state
        st.session_state["mind_breath_reset"] = breath_choice
        st.session_state["mind_start_trigger"] = active_trigger
        st.session_state["mind_active_feel"] = active_feel
        st.session_state["mind_bad_shot_reset"] = bad_shot_reset

    # Compact Tee-Box Card + Box Breathing Pacer side-by-side
    col_card, col_pacer = st.columns([1.2, 1.0])

    with col_card:
        with st.container(border=True):
            if lvl == 0:
                st.markdown("### ⛳ Your 3-Step Tee-Box Card")
                st.markdown(f"1. **Behind the Ball (Breath):** {breath_choice}")
                st.markdown(f"2. **Start-Down Trigger:** `{active_trigger}`")
                st.markdown(f"3. **Swing / Finish Feel:** *{active_feel}*")
                st.divider()
                st.caption(f"🌿 **Phone-Free Bad-Shot Reset:** {bad_shot_reset}")
            elif lvl == 1:
                st.markdown("### ⛳ Your 2-Step Big Target & Tempo Flow")
                st.markdown(
                    f"1. **Behind the Ball:** {breath_choice} · Pick the widest patch of safe green grass."
                )
                st.markdown(
                    f"2. **Over the Ball:** Trigger `{active_trigger}` → hold ONE feel: *{active_feel}*."
                )
                st.divider()
                st.caption(f"🌿 **Phone-Free Bad-Shot Reset:** {bad_shot_reset}")
            else:
                st.markdown("### ⛳ Your Think Box → Play Box Flow")
                st.markdown(
                    "**1. Think Box (Behind Ball):** Check wind, lie, carry, and pick one clear positive target window."
                )
                st.markdown(f"**2. Cross the Line:** {breath_choice} · `{active_trigger}`")
                eye_cue = (
                    f"Lock **{profile.dominant_eye} Eye** (Quiet Eye) on micro-target · "
                    if lvl == 3
                    else ""
                )
                st.markdown(
                    f"**3. Play Box (Over Ball — Target & Feel Only):** {eye_cue}*{active_feel}*"
                )
                st.caption(
                    f"🧬 **Wiring Sync:** {profile.archetype} · {profile.grip_cue} · {profile.eye_head_cue}"
                )
                st.divider()
                st.caption(f"🌿 **Phone-Free Bad-Shot Reset:** {bad_shot_reset}")

    with col_pacer:
        st.markdown("### 🌬️ Box Breathing Visual Pacer")
        st.iframe(
            box_breathing_pacer_html(),
            height=305,
            alt="Interactive Box Breathing 4-4-4-4 and Calm 4-4-4 visual breath pacer",
        )

    # Pocket Card Download (Level 1-3; Level 0 stays ultra-minimal on-screen Tee-Box Card)
    if lvl >= 1:
        player_name = "Player"
        think_steps = list(M.THINK_BOX_STEPS)
        play_steps = [f"Picture your target window and commit to one feel: {active_feel}."]

        if lvl >= 2:
            with st.container(border=True):
                st.markdown(
                    "### 2. Custom Routine Builder"
                    if lvl == 3
                    else "### 2. Think Box & Pocket Routine Card"
                )
                player_name = st.text_input("Player Name", value="Golfer", key="mc_player")
                if lvl == 3:
                    st.caption(
                        "**Arousal Reframing:** Fast heart rate on a big tee shot means you're ready, not scared — "
                        "take one Box Breath, lock Quiet Eye, and swing free."
                    )
                    b1, b2 = st.columns(2)
                    think_raw = b1.text_area(
                        "Think Box Notes (Behind Ball — 1 per line)",
                        value="\n".join(M.THINK_BOX_STEPS),
                        height=105,
                        key="mc_think_steps",
                    )
                    play_raw = b2.text_area(
                        "Play Box Focus (Over Ball — Target & Feel Only)",
                        value=f"Lock {profile.dominant_eye} eye on micro-target.\nFeel: {active_feel}.",
                        height=105,
                        key="mc_play_steps",
                    )
                    think_steps = think_raw.splitlines()
                    play_steps = play_raw.splitlines()

        routine = M.build_routine(
            player_name=player_name,
            think_steps=think_steps,
            crossing_trigger=active_trigger,
            play_steps=play_steps,
            active_cue=active_feel,
            eye_focus=f"{profile.dominant_eye} eye — {profile.eye_head_cue}",
            flush_rule=bad_shot_reset,
            breath_reset=breath_choice,
        )
        pocket_card = M.format_routine_card(routine, level=lvl)

        with st.expander("📋 Preview & Download Pocket Routine Card (.txt)", expanded=False):
            st.code(pocket_card, language="text")
            st.download_button(
                "⬇️ Download Pocket Routine Card (.txt)",
                data=pocket_card.encode("utf-8"),
                file_name=f"swing_lab_routine_level{lvl}.txt",
                mime="text/plain",
                width="stretch",
                key="mc_dl_routine",
            )

    # Low-Pressure Hole Commitment Tracker (Level 2-3 ONLY — completely hidden at Level 0-1)
    if lvl >= 2:
        st.session_state.setdefault("routine_commitment", {})
        records: dict[int, bool] = st.session_state["routine_commitment"]

        with st.container(border=True):
            st.markdown("### 3. Hole Commitment Tracker")
            st.caption("Simple process check: did you commit to your routine on each hole, or rush it?")
            c_h, b1, b2, b3 = st.columns([0.9, 1.1, 1.1, 0.8], vertical_alignment="bottom")
            hole_num = int(c_h.number_input("Hole", min_value=1, max_value=18, value=1, step=1, key="mc_hole_num"))

            if b1.button("✅ Committed", key="mc_btn_yes", type="primary", width="stretch"):
                records[hole_num] = True
            if b2.button("⚡ Rushed", key="mc_btn_no", type="secondary", width="stretch"):
                records[hole_num] = False
            if b3.button("🧹 Clear", key="mc_btn_clr", type="secondary", width="stretch"):
                records.pop(hole_num, None)

            summary = M.summarize_commitment(records)
            m1, m2, m3 = st.columns(3)
            m1.metric("Commitment %", f"{summary.pct:.0f}%", f"{summary.committed_holes}/{summary.tracked_holes} holes", delta_color="off")
            m2.metric("Active Streak", f"{summary.current_streak} holes", delta_color="off")
            m3.metric("Process Grade", summary.grade, delta_color="off")
