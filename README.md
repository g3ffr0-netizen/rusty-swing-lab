# ⛳ Swing Lab — Plain-English Golf Coach

A standalone **First-Timer to Tour (Level 0–3)** golf training studio with an **Instant AI Video Swing Coach** and 5 unified progression labs — zero textbook jargon, zero waiting on a pro.

## Modules
1. **🎯 Full Swing (`ui/clean_path_ui.py`, `lab/ai_coach.py`, `lab/club_path_tracker.py`):**
   - **Instant Plain-English AI Coach:** Upload any 5-second phone swing clip (no neon tape needed), auto-lock onto the active swing burst with 10 motion-window keyframes, get 1 root cause, 1 backswing cue, 1 finish feel, a 5-ball backyard drill, and 1-click **Swing #2** comparison.
   - **Optional Neon-Tape Clubhead Path & Swing Wheel Tracker:** Collapsed optional tool for neon-tape clubhead ribbon tracking and Face-On / DTL Swing Wheel fit %.
2. **⛰️ Tricky Lies (`ui/hilly_lies_ui.py`, `lab/hilly_lies.py`):**
   - Instant setup & aim guide for **Ball Below Feet**, **Ball Above Feet**, **Uphill Lie**, and **Downhill Lie** across Mild, Moderate, and Steep slopes (auto-flips for Right- vs Left-handed swingers, scaled to your Level 0–3 progression).
3. **🧠 Mind Coach (`ui/mental_builder.py`, `lab/mental.py`):**
   - Level-scaled mental cues (from Level 0 5-second bad-shot flush to Level 3 90%+ pressure commitment), Think Box → Cross-the-Line → Play Box builder, and downloadable pocket routine card.
4. **⛳ Chipping (`ui/short_game_ui.py`, `lab/short_game.py`):**
   - First-Timer → Tour chipping progression + interactive **Rule of 12 Club Picker** + **10-Ball Up-and-Down Challenge** logger.
5. **🕳️ Putting (`ui/short_game_ui.py`, `lab/short_game.py`):**
   - Dominant eye-line setup, 3-ft start-line gate, speed ladder lag putting, and pressure closing drills.

## Local Run & Tests
```powershell
pip install -r requirements.txt
$env:GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
py -3.15 -m streamlit run swing_lab_app.py
py -3.15 -m unittest discover -s tests -v
```

## Cloud Run / Stripe Pro Deployment
- **Repository:** `g3ffr0-netizen/rusty-swing-lab` (`main`, `/Dockerfile`)
- **Core env vars:** `GEMINI_API_KEY` (live `gemini-3.5-flash-lite` AI video coaching) and optional `APP_PASSWORD` (beta invite gate; disabled when unset).
- **Optional Stripe Billing env vars (`lab/billing.py` — disabled when unset):**
  - `STRIPE_SECRET_KEY`: Stripe Sandbox (`sk_test_...`) or Live (`sk_live_...`) secret key for verifying active/trialing recurring subscriptions and generating live Stripe Billing Portal sessions.
  - `STRIPE_MONTHLY_LINK` & `STRIPE_ANNUAL_LINK`: Hosted Stripe recurring Payment Links (generate a clean Card+Apple Pay/Link monthly link via `py -3.15 scripts/create_stripe_payment_link.py`).
  - `STRIPE_PORTAL_URL`: Optional static fallback Billing Portal link (live customer-specific Billing Portal sessions are created automatically when `STRIPE_SECRET_KEY` is set).
  - `PRO_VIP_CODES`: Optional comma-separated complimentary VIP/tester codes.
  - `RESEND_API_KEY` & `RESEND_FROM_EMAIL`: Optional 6-digit email OTP verification for returning Pro members.
- **Saved Swings Locker (`lab/swing_locker.py`):** Every AI review saves automatically with its 4-phase keyframe strip and tempo, can be loaded back as Swing #1 for side-by-side comparison, and exports/restores via portable `.json` journal files.
