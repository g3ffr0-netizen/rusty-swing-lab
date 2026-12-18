"""Unit and AppTest UI tests for the Clean Club Path Tracker."""
from __future__ import annotations

from pathlib import Path
import unittest

import cv2
import numpy as np
from streamlit.testing.v1 import AppTest

from lab import club_path_tracker as CPT

ROOT_DIR = Path(__file__).resolve().parents[1]


class TestClubPathTrackerEngine(unittest.TestCase):
    def test_hsv_mask_and_centroid_for_neon_green_marker(self) -> None:
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        cv2.circle(frame, (185, 112), 10, (40, 245, 50), -1)  # Bright neon green in BGR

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

    def test_demo_swing_video_tracks_high_lock_rate(self) -> None:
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
        res = CPT.process_swing_video(
            video_bytes=demo_bytes,
            cfg=cfg,
            color_bgr=CPT.RIBBON_COLORS_BGR["Broadcast Yellow"],
            thickness=8,
            trail_length=0,
            taper=True,
        )
        self.assertEqual(res.total_frames, 66)
        self.assertGreaterEqual(res.detected_frames, 60)
        self.assertGreater(len(res.mp4_bytes), 1000)
        self.assertEqual(res.composite_rgb.shape, (480, 640, 3))


class TestCleanPathStreamlitApp(unittest.TestCase):
    def test_app_loads_and_processes_demo_swing(self) -> None:
        app_path = str(ROOT_DIR / "swing_lab_app.py")
        at = AppTest.from_file(app_path, default_timeout=20).run()
        self.assertFalse(at.exception)
        self.assertTrue(at.info)

        # Click demo button and verify video tracking completes with metrics alongside the other 4 tabs
        at.button(key="btn_load_demo").click().run(timeout=25)
        self.assertFalse(at.exception)
        self.assertEqual(len(at.tabs), 5)
        metric_values = [m.value for m in at.metric]
        self.assertTrue(any("66" in v for v in metric_values), f"Expected 66 frames metric in {metric_values}")

        # Switch preset to Hot Pink and verify slider sync works cleanly
        at.selectbox(key="tape_preset").select("Hot Pink").run(timeout=20)
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["hsv_h_range"], (142, 179))


if __name__ == "__main__":
    unittest.main()
