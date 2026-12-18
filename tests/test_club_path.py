"""Unit and AppTest UI tests for Unified Swing Wheel + Clean Path Tracker + Mangrove Hilly Lies Lab."""
from __future__ import annotations

from pathlib import Path
import unittest

import cv2
import numpy as np
from streamlit.testing.v1 import AppTest

from lab import club_path_tracker as CPT
from lab import hilly_lies as HL

ROOT_DIR = Path(__file__).resolve().parents[1]


class TestClubPathAndSwingWheelEngine(unittest.TestCase):
    def test_hsv_mask_and_centroid_for_neon_green_marker(self) -> None:
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        cv2.circle(frame, (185, 112), 10, (40, 245, 50), -1)

        preset = CPT.TAPE_PRESETS["Neon Green"]
        cfg = CPT.HSVConfig(
            h_min=preset.h_min,
            h_max=preset.h_max,
            s_min=preset.s_min,
            s_max=preset.s_max,
            v_min=preset.v_min,
            v_max=preset.v_max,
        )
        mask = CPT.build_hsv_mask(frame, cfg)
        pt = CPT.detect_marker_centroid(mask, cfg)
        self.assertIsNotNone(pt)
        assert pt is not None
        self.assertAlmostEqual(pt[0], 185, delta=3)
        self.assertAlmostEqual(pt[1], 112, delta=3)

    def test_swing_wheel_modes_render_and_score_cleanly(self) -> None:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        for mode in CPT.WHEEL_MODES:
            wheel = CPT.SwingWheelConfig(mode=mode, swing_side="Right")
            out = CPT.draw_swing_wheel_overlay(frame, wheel)
            self.assertEqual(out.shape, (480, 640, 3))

    def test_demo_swing_video_tracks_and_scores_high_on_face_on_wheel(self) -> None:
        demo_bytes = CPT.generate_demo_swing_video("Neon Green")
        self.assertGreater(len(demo_bytes), 2000)

        preset = CPT.TAPE_PRESETS["Neon Green"]
        cfg = CPT.HSVConfig(
            h_min=preset.h_min,
            h_max=preset.h_max,
            s_min=preset.s_min,
            s_max=preset.s_max,
            v_min=preset.v_min,
            v_max=preset.v_max,
        )
        wheel = CPT.SwingWheelConfig(mode="Face-On · 360° Swing Wheel")
        res = CPT.process_swing_video(
            video_bytes=demo_bytes,
            cfg=cfg,
            color_bgr=CPT.RIBBON_COLORS_BGR["Broadcast Yellow"],
            thickness=8,
            trail_length=0,
            taper=True,
            wheel=wheel,
        )
        self.assertEqual(res.total_frames, 66)
        self.assertGreaterEqual(res.detected_frames, 60)
        self.assertIsNotNone(res.wheel_fit_pct)
        assert res.wheel_fit_pct is not None
        self.assertGreaterEqual(res.wheel_fit_pct, 75.0)
        self.assertGreater(len(res.mp4_bytes), 1000)
        self.assertEqual(res.composite_rgb.shape, (480, 640, 3))


class TestMangroveHillyLiesEngine(unittest.TestCase):
    def test_ball_below_vs_above_aim_directions_right_and_left_handed(self) -> None:
        below_rh = HL.compute_hilly_lie_plan("Ball Below Feet", swing_side="Right")
        self.assertIn("AIM LEFT", below_rh.aim_headline)
        self.assertEqual(below_rh.curve_sign, 1)  # Curves Right

        above_rh = HL.compute_hilly_lie_plan("Ball Above Feet", swing_side="Right")
        self.assertIn("AIM RIGHT", above_rh.aim_headline)
        self.assertEqual(above_rh.curve_sign, -1)  # Hooks Left
        self.assertIn("Choke DOWN", above_rh.grip_hold)

        # Left-handed flips aim & curve cleanly
        below_lh = HL.compute_hilly_lie_plan("Ball Below Feet", swing_side="Left")
        self.assertIn("AIM RIGHT", below_lh.aim_headline)
        self.assertEqual(below_lh.curve_sign, -1)

        above_lh = HL.compute_hilly_lie_plan("Ball Above Feet", swing_side="Left")
        self.assertIn("AIM LEFT", above_lh.aim_headline)
        self.assertEqual(above_lh.curve_sign, 1)

    def test_uphill_and_downhill_club_and_ball_position(self) -> None:
        uphill = HL.compute_hilly_lie_plan("Uphill Lie", "Steep Mangrove (11°+)", swing_side="Right")
        self.assertIn("Extra Clubs", uphill.club_adjustment)
        self.assertIn("FORWARD", uphill.ball_position)

        downhill = HL.compute_hilly_lie_plan("Downhill Lie", "Steep Mangrove (11°+)", swing_side="Right")
        self.assertIn("Less Clubs", downhill.club_adjustment)
        self.assertIn("BACK", downhill.ball_position)

        card = HL.format_pocket_slope_card("Right")
        self.assertIn("BALL BELOW FEET", card)
        self.assertIn("AIM LEFT", card)


class TestUnifiedSwingWheelStreamlitApp(unittest.TestCase):
    def test_5_tab_app_loads_switches_plane_modes_and_hilly_lies(self) -> None:
        app_path = str(ROOT_DIR / "swing_lab_app.py")
        at = AppTest.from_file(app_path, default_timeout=25).run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.tabs), 5)

        # Test Hilly Lies interactive switching
        at.get_by_key("hill_lie_type").set_value("Ball Above Feet").run(timeout=20)
        self.assertFalse(at.exception)
        metric_values = [m.value for m in at.metric]
        self.assertTrue(any("AIM RIGHT" in v for v in metric_values), f"Expected AIM RIGHT in {metric_values}")

        # Flip to Left-Handed swing and confirm Ball Above Feet flips to AIM LEFT
        at.get_by_key("lab_swing_side").set_value("Left").run(timeout=20)
        self.assertFalse(at.exception)
        metric_values_lh = [m.value for m in at.metric]
        self.assertTrue(any("AIM LEFT" in v for v in metric_values_lh), f"Expected AIM LEFT in {metric_values_lh}")

        # Load demo swing and check Face-On 360 Wheel + DTL Two-Plane Slot Wheel
        at.button(key="btn_load_demo").click().run(timeout=25)
        self.assertFalse(at.exception)

        at.selectbox(key="wheel_mode").select("DTL · Two-Plane Slot Wheel").run(timeout=25)
        self.assertFalse(at.exception)
        self.assertEqual(at.slider(key="wheel_plane_deg").value, 54)
        self.assertEqual(at.slider(key="wheel_plane_gap").value, 9)


if __name__ == "__main__":
    unittest.main()
