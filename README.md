# ⛳ Brad's Swing Lab

A standalone **Beginner → Advanced (Level 0–3)** golf training studio for Mangrove Mountain — kept cleanly separate from the Social Club & On-Course Caddy (`rusty-caddy`).

## Modules
1. **🎯 Full Swing Wheel & Clean Path (`ui/clean_path_ui.py`, `ui/motion_studio.py`, `lab/club_path_tracker.py`):**
   - **Zero confusing stick figures** — one unified Full Swing & Video unit.
   - Interactive **360° Swing Wheel Clock**, **1-Plane vs 2-Plane Slot Diagram**, and live **Overhead X-Pattern Foot Pressure Pad**.
   - **Alignable Swing Wheel + Clean Path Neon-Tape Video Tracker:** Overlay a **Face-On 360° Swing Wheel**, **DTL Single-Plane Wheel**, or **DTL Two-Plane Slot Wheel** directly onto your swing video, track the neon-taped clubhead ribbon with OpenCV, get an instant **On-Wheel / Slot Fit %**, and export MP4 + PNG + Remote Coaching Card.
2. **🧠 Mind Coach & Pre-Shot Routine Builder (`ui/mental_builder.py`):**
   - Custom **Think Box → Cross-the-Line Trigger → Play Box** builder with downloadable pocket routine card (`.txt`).
   - Live interactive routine checklist + **10-Second Bad Shot Flush** breath timer + round commitment tracker.
3. **⛳ Chipping Lab (`ui/short_game_ui.py`):**
   - Beginner → Advanced chipping progression (Bump & Run → Low-Point Toe-Down → Rule of 12 → Soft Bounce Pitch & Bunker).
   - Interactive **Rule of 12 Club Picker** (carry paces, roll paces, flat/uphill/downhill slope) + **10-Ball Up-and-Down Challenge** logger.
4. **🕳️ Putting Lab (`ui/short_game_ui.py`):**
   - Dominant eye-line setup, 3-ft start-line gate, speed ladder lag putting, and pressure closing drills.
   - Interactive **Putting Gate & Lag Practice Tracker**.

## Local Run & Tests
```powershell
pip install -r requirements.txt
streamlit run swing_lab_app.py
py -m unittest discover -s tests -v
```

## Streamlit Cloud Deployment
- **Repository:** `g3ffr0-netizen/rusty-swing-lab`
- **Branch:** `main`
- **Main file path:** `swing_lab_app.py`
