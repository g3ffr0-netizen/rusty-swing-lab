"""Unit and Streamlit AppTest smoke tests for Rusty's Swing Lab Plain-English AI Coach."""
from __future__ import annotations

from pathlib import Path
import os
import tempfile
import unittest

import cv2
import numpy as np

from lab import ai_coach as AC
from lab import club_path_tracker as CPT


def _make_test_mp4(frames_bgr: list[np.ndarray], fps: float = 20.0) -> bytes:
    """Encode synthetic BGR frames into an MP4 byte buffer for keyframe tests."""
    h, w = frames_bgr[0].shape[:2]
    tmp_path = ""
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            tmp_path = tf.name
        writer = cv2.VideoWriter(tmp_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        for f in frames_bgr:
            writer.write(f)
        writer.release()
        return Path(tmp_path).read_bytes()
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


SAMPLE_REVIEW_MD = """### 1. What's Actually Happening
Around mid-backswing your arms lift straight up instead of turning your back to the target, so just before impact you stand up to make room for the club, causing the push-slice.

### 2. Keep This (Don't Touch It)
Your grip and calm rhythm off the ball look genuinely solid — keep that exact pace.

### 3. Your 1 Backswing Cue
**The Feel:** Turn your back past 90° to the ball while keeping weight braced on the inside of your trail foot.
**Why it works:** Deeper shoulder turn drops the club onto an easy inside track without needing a rescue move.

### 4. Your 1 Finish Feel
**The Feel:** Pull your lead hip back toward an imaginary wall behind you and hold a balanced belt-buckle-to-target finish — let the ball just get in the way.
**Why it works:** Rotating through keeps your chest down over the strike instead of standing up early.

### 5. Your 5-Ball Test (Before Your Next Upload)
Do 3 slow pump rehearsals turning your back past 90°, then hit 5 half-speed balls holding that belt-buckle finish for 2 seconds. How did the strike feel — upload Swing #2 so we can check if your hips stayed back through impact!
"""


class TestAICoachModule(unittest.TestCase):
    def test_system_prompt_contains_core_rules_and_5_sections(self) -> None:
        self.assertIn("FIND THE FIRST DOMINO", AC.COACH_SYSTEM_PROMPT)
        self.assertIn("ZERO JARGON", AC.COACH_SYSTEM_PROMPT)
        self.assertIn("under 280 words", AC.COACH_SYSTEM_PROMPT)
        for sec in (
            "### 1. What's Actually Happening",
            "### 2. Keep This (Don't Touch It)",
            "### 3. Your 1 Backswing Cue",
            "### 4. Your 1 Finish Feel",
            "### 5. Your 5-Ball Test (Before Your Next Upload)",
        ):
            self.assertIn(sec, AC.COACH_SYSTEM_PROMPT)

    def test_build_swing_user_prompt_includes_context_and_swing2_cue(self) -> None:
        self.assertIn("Banana slice into the trees (wild curve away)", AC.TYPICAL_MISS_OPTIONS)
        self.assertIn("Chunking / hitting fat behind the ball", AC.TYPICAL_MISS_OPTIONS)
        self.assertIn("Just checking my swing (no specific miss)", AC.TYPICAL_MISS_OPTIONS)
        self.assertEqual(len(AC.TYPICAL_MISS_OPTIONS), 7)

        ctx = AC.SwingContext(
            club="Driver",
            camera_angle="Down-the-Line",
            typical_miss="Banana slice into the trees (wild curve away)",
            body_notes="stiff back, trying to turn past 90° and just commit to the finish",
            previous_cue="Backswing: Turn your back past 90°",
            swing_side="Right",
            dominant_hand="Left",
            dominant_eye="Left",
            archetype="Cross-Dominant Lead-Side",
            wheel_mode="DTL · Single-Plane Wheel",
            wheel_fit_pct=84.0,
            wheel_fit_summary="Tight on-plane arc",
            tracked_frames=42,
            total_frames=50,
        )
        prompt = AC.build_swing_user_prompt(ctx, frame_timestamps_s=[0.0, 0.4, 0.8, 1.2])
        self.assertIn("Club: Driver", prompt)
        self.assertIn("Camera Angle: Down-the-Line", prompt)
        self.assertIn("Banana slice into the trees (wild curve away)", prompt)
        self.assertIn("stiff back, trying to turn past 90°", prompt)
        self.assertIn("SWING #2 CHECK", prompt)
        self.assertIn("Backswing: Turn your back past 90°", prompt)
        self.assertIn("84%", prompt)
        self.assertIn("0.00s, 0.40s, 0.80s, 1.20s", prompt)

    def test_parse_sections_and_extract_cues_for_swing2(self) -> None:
        sections = AC.parse_coach_sections(SAMPLE_REVIEW_MD)
        self.assertEqual(len(sections), 5)
        self.assertTrue(sections[0][0].startswith("1."))
        self.assertTrue(sections[4][0].startswith("5."))

        cue_summary = AC.extract_cues_from_review(SAMPLE_REVIEW_MD)
        self.assertIn("Backswing:", cue_summary)
        self.assertIn("Finish:", cue_summary)
        self.assertIn("90°", cue_summary)

    def test_extract_keyframes_from_demo_swing_video(self) -> None:
        demo_bytes = CPT.generate_demo_swing_video("Neon Green")
        frames, ts = AC.extract_keyframes_jpeg(demo_bytes, num_frames=10)
        self.assertEqual(len(frames), 10)
        self.assertEqual(len(ts), 10)
        self.assertTrue(all(f[:2] == b"\xff\xd8" for f in frames))

    def test_motion_window_clusters_on_swing_burst_and_handles_flat_fallback(self) -> None:
        # 8-second clip at 20 fps (160 frames): 0..5.0s static dead time, 5.0..6.0s bright swing burst, 6.0..8.0s static
        fps = 20.0
        frames_burst: list[np.ndarray] = []
        base = np.full((180, 320, 3), 30, dtype=np.uint8)
        for i in range(160):
            f = base.copy()
            if 100 <= i <= 120:
                x = int(20 + (i - 100) * 14)
                cv2.rectangle(f, (x, 20), (min(319, x + 55), 160), (240, 240, 240), -1)
            frames_burst.append(f)

        burst_mp4 = _make_test_mp4(frames_burst, fps=fps)
        jpgs, ts = AC.extract_keyframes_jpeg(burst_mp4, num_frames=10)
        self.assertEqual(len(jpgs), 10)
        self.assertEqual(len(ts), 10)
        # Frames must skip the 0..4s dead setup time and cluster around the 5.0..6.0s swing burst!
        self.assertGreater(ts[0], 3.5, f"Expected motion window to skip dead setup time, got {ts}")
        self.assertLess(ts[-1], 7.5, f"Expected motion window to stay near burst, got {ts}")

        # Flat-motion fallback: completely static 4-second clip -> spans full clip evenly
        static_mp4 = _make_test_mp4([base.copy() for _ in range(80)], fps=fps)
        s_jpgs, s_ts, s_stats = AC.extract_keyframes_with_stats(static_mp4, num_frames=10)
        self.assertEqual(len(s_jpgs), 10)
        self.assertAlmostEqual(s_ts[0], 0.0, places=2)
        self.assertGreater(s_ts[-1], 3.5)
        self.assertIsNotNone(s_stats)
        assert s_stats is not None
        self.assertGreater(s_stats.clip_duration_s, 3.5)
        self.assertIsNone(s_stats.tempo_ratio)

    def test_full_swing_ui_has_no_brad_or_pro_card_references(self) -> None:
        root = Path(__file__).resolve().parent.parent
        for rel in ("README.md", "swing_lab_app.py", "ui/clean_path_ui.py", "ui/hilly_lies_ui.py", "ui/video_lab.py", "lab/mental.py", "lab/hilly_lies.py"):
            txt = (root / rel).read_text(encoding="utf-8")
            self.assertNotIn("Brad", txt, f"Leftover 'Brad' found in {rel}")
            self.assertNotIn("Share With Your Pro", txt, f"Leftover 'Share With Your Pro' found in {rel}")
            self.assertNotIn("Mangrove", txt, f"Leftover 'Mangrove' found in {rel}")

    def test_motion_stats_handles_short_shaky_clips_and_iphone_rotation(self) -> None:
        # 1. Ultra-short 2-frame clip -> no ZeroDivisionError, tempo_ratio is None
        f0 = np.full((180, 320, 3), 40, dtype=np.uint8)
        short_mp4 = _make_test_mp4([f0, f0.copy()], fps=30.0)
        jpgs_s, ts_s, stats_s = AC.extract_keyframes_with_stats(short_mp4, num_frames=10)
        self.assertGreaterEqual(len(jpgs_s), 1)
        self.assertIsNotNone(stats_s)
        assert stats_s is not None
        self.assertIsNone(stats_s.tempo_ratio)

        # 2. Uniformly shaky/noisy handheld clip -> low SNR -> tempo_ratio skipped (None)
        rng = np.random.default_rng(99)
        noisy_frames = [rng.integers(0, 255, size=(120, 160, 3), dtype=np.uint8) for _ in range(40)]
        noisy_mp4 = _make_test_mp4(noisy_frames, fps=20.0)
        _, _, stats_n = AC.extract_keyframes_with_stats(noisy_mp4, num_frames=10)
        self.assertIsNotNone(stats_n)
        assert stats_n is not None
        self.assertIsNone(stats_n.tempo_ratio)

        # 3. iPhone vertical .mov rotation metadata helper (landscape 180x320 rotated 90 -> portrait 320x180)
        rot90 = AC._apply_orientation(f0, 90)
        self.assertEqual(rot90.shape[:2], (320, 180))
        rot270 = AC._apply_orientation(f0, 270)
        self.assertEqual(rot270.shape[:2], (320, 180))
        rot180 = AC._apply_orientation(f0, 180)
        self.assertEqual(rot180.shape[:2], (180, 320))

    def test_real_tempo_ratio_detection_and_side_by_side_phase_frames(self) -> None:
        # Synthetic 5s clip at 20fps (100 frames):
        # 0..30 static, 31..48 slow backswing (0.9s), 49..51 brief top pause, 52..58 fast downswing (0.3s), 59..99 static
        fps = 20.0
        base = np.full((180, 320, 3), 25, dtype=np.uint8)
        frames: list[np.ndarray] = []
        for i in range(100):
            f = base.copy()
            if 31 <= i <= 48:
                # Slow steady backswing bar moving right -> left
                x = int(200 - (i - 31) * 5)
                cv2.rectangle(f, (x, 40), (x + 25, 140), (190, 190, 190), -1)
            elif 49 <= i <= 51:
                # Brief pause at top of backswing
                cv2.rectangle(f, (115, 40), (140, 140), (190, 190, 190), -1)
            elif 52 <= i <= 58:
                # Fast downswing burst (larger displacement + brighter club/body sweep)
                x = int(115 + (i - 52) * 30)
                cv2.rectangle(f, (x, 20), (min(319, x + 55), 165), (250, 250, 250), -1)
            frames.append(f)

        swing_mp4 = _make_test_mp4(frames, fps=fps)
        jpgs, ts, stats = AC.extract_keyframes_with_stats(swing_mp4, num_frames=10)
        self.assertEqual(len(jpgs), 10)
        self.assertIsNotNone(stats)
        assert stats is not None
        self.assertIsNotNone(stats.tempo_ratio, f"Expected real tempo ratio on 2-phase swing, got {stats}")
        assert stats.tempo_ratio is not None
        self.assertGreaterEqual(stats.tempo_ratio, 1.5)
        self.assertLessEqual(stats.tempo_ratio, 5.5)

        p_jpgs, p_ts, p_lbls = AC.select_phase_frames(jpgs, ts)
        self.assertEqual(len(p_jpgs), 4)
        self.assertEqual(p_lbls, ["Setup", "Top", "Impact", "Finish"])

        ctx = AC.SwingContext(previous_cue="Backswing: Turn past 90°")
        prompt_ba = AC.build_swing_user_prompt(ctx, frame_timestamps_s=ts, has_prev_frames=True)
        self.assertIn("SWING #1 (BEFORE: Top & Impact)", prompt_ba)
        self.assertIn("SWING #2 (AFTER)", prompt_ba)

    def test_streamlit_swing_lab_app_smoke(self) -> None:
        from streamlit.testing.v1 import AppTest

        app_path = Path(__file__).resolve().parent.parent / "swing_lab_app.py"
        prev = os.environ.pop("APP_PASSWORD", None)
        try:
            at = AppTest.from_file(str(app_path), default_timeout=25).run()
            self.assertFalse(at.exception, f"swing_lab_app.py raised: {at.exception}")
            self.assertEqual(len(at.tabs), 5)
        finally:
            if prev is not None:
                os.environ["APP_PASSWORD"] = prev

    def test_app_password_beta_gate_blocks_and_unlocks_in_session_state(self) -> None:
        from streamlit.testing.v1 import AppTest

        app_path = Path(__file__).resolve().parent.parent / "swing_lab_app.py"
        prev = os.environ.get("APP_PASSWORD")
        os.environ["APP_PASSWORD"] = "XMAS2026"
        try:
            at = AppTest.from_file(str(app_path), default_timeout=25).run()
            self.assertFalse(at.exception)
            self.assertEqual(len(at.tabs), 0, "Expected beta gate to block tabs before unlock")

            # Wrong password stays locked
            at.text_input(key="beta_code_input").set_value("WRONG")
            at.button[0].click().run(timeout=20)
            self.assertEqual(len(at.tabs), 0)
            self.assertTrue(len(at.error) >= 1)

            # Correct password unlocks and persists in session_state
            at.text_input(key="beta_code_input").set_value("XMAS2026")
            at.button[0].click().run(timeout=25)
            self.assertFalse(at.exception)
            self.assertTrue(at.session_state["beta_unlocked"])
            self.assertEqual(len(at.tabs), 5)
        finally:
            if prev is None:
                os.environ.pop("APP_PASSWORD", None)
            else:
                os.environ["APP_PASSWORD"] = prev


if __name__ == "__main__":
    unittest.main()
