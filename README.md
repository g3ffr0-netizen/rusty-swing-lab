# ⛳ Brad's Swing Lab

A standalone **Beginner → Advanced (Level 0–3)** golf training studio for Mangrove Mountain — kept cleanly separate from the Social Club & On-Course Caddy (`rusty-caddy`).

## Modules
1. **🕶️ Full Swing & Man in Black (`ui/motion_studio.py`):**
   - 15-second **Hand & Eye Dominance Screener** + 10-second Thumb Eye-Dominance test.
   - Interactive **Man-in-Black** visual motion studio with **Level 0 → Level 3** lessons, glowing **Fulcrum Points**, and **X-Pattern** ground torque.
2. **🧠 Mind Coach & Pre-Shot Routine Builder (`ui/mental_builder.py`):**
   - Custom **Think Box → Cross-the-Line Trigger → Play Box** builder with downloadable pocket routine card (`.txt`).
   - Live interactive routine checklist + **10-Second Bad Shot Flush** breath timer + round commitment tracker.
3. **⛳ Chipping Lab (`ui/short_game_ui.py`):**
   - Beginner → Advanced chipping progression (Bump & Run → Low-Point Toe-Down → Rule of 12 → Soft Bounce Pitch & Bunker).
   - Interactive **Rule of 12 Club Picker** (carry paces, roll paces, flat/uphill/downhill slope) + **10-Ball Up-and-Down Challenge** logger.
4. **🕳️ Putting Lab (`ui/short_game_ui.py`):**
   - Dominant eye-line setup, 3-ft start-line gate, speed ladder lag putting, and pressure closing drills.
   - Interactive **Putting Gate & Lag Practice Tracker**.
5. **🎥 Clean Path Video Tracker (`ui/clean_path_ui.py` & `lab/club_path_tracker.py`):**
   - OpenCV **Clean Path Clubhead Ribbon Tracker** (replaces Ghost alignment clutter): stick Neon Green / Orange / Pink / Yellow tape on the clubhead and paint a smooth continuous broadcast ribbon along your swing arc, with MP4 & Arc PNG export, 4-Point Self-Check, and downloadable Remote Coaching Card.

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
