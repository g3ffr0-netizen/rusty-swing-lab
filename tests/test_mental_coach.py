"""Unit and Streamlit AppTest suite for the Progressive Mind Coach (Level 0 -> Level 3)."""
from __future__ import annotations

import os
from pathlib import Path
import unittest

from lab import mental as M
from ui.mental_builder import box_breathing_pacer_html

ROOT_DIR = Path(__file__).resolve().parent.parent


class TestProgressiveMindCoach(unittest.TestCase):
    def test_swing_side_auto_flips_heel_stomp_and_feels(self) -> None:
        rh_triggers = M.get_start_triggers(0, "Right")
        lh_triggers = M.get_start_triggers(0, "Left")
        self.assertEqual(rh_triggers[0], "Left Heel Stomp")
        self.assertEqual(lh_triggers[0], "Right Heel Stomp")

        rh_feels = M.get_swing_feels(0, "Right")
        lh_feels = M.get_swing_feels(0, "Left")
        self.assertIn("Left Heel Stomp", rh_feels[0])
        self.assertIn("Right Heel Stomp", lh_feels[0])

        self.assertEqual(M.flip_side_text("Left Heel Stomp", "Left"), "Right Heel Stomp")
        self.assertEqual(M.flip_side_text("Right Heel Stomp", "Right"), "Left Heel Stomp")

    def test_banned_counterproductive_strings_removed(self) -> None:
        banned = (
            "ZERO DOUBT",
            "don't go left",
            "10-Second Bad Shot Flush",
            "Tour pros hit 90%+",
        )
        for rel in ("lab/mental.py", "ui/mental_builder.py"):
            content = (ROOT_DIR / rel).read_text(encoding="utf-8")
            for phrase in banned:
                self.assertNotIn(phrase.lower(), content.lower(), f"Banned phrase {phrase!r} found in {rel}")

        pacer_html = box_breathing_pacer_html()
        self.assertIn("Box 4-4-4-4", pacer_html)
        self.assertIn("Calm 4-4-4", pacer_html)
        self.assertIn("Ready — step in & swing to your finish", pacer_html)
        self.assertNotIn("http://", pacer_html)
        self.assertNotIn("https://", pacer_html)

    def test_pocket_routine_card_adapts_l0_vs_l3(self) -> None:
        routine = M.build_routine(
            player_name="Geoff",
            crossing_trigger="Left Heel Stomp",
            active_cue="X-Load -> Left Heel Stomp -> Hold Balanced Finish",
            eye_focus="Left eye over target",
            flush_rule="Club in Bag = Shot Is Dead",
            breath_reset=M.BREATH_RESETS[0],
        )
        card_l0 = M.format_routine_card(routine, level=0)
        self.assertIn("TEE-BOX POCKET CARD (LEVEL 0)", card_l0)
        self.assertIn("Left Heel Stomp", card_l0)
        self.assertIn("Club in Bag = Shot Is Dead", card_l0)
        self.assertNotIn("THINK BOX", card_l0)
        self.assertNotIn("Check wind", card_l0)

        card_l3 = M.format_routine_card(routine, level=3)
        self.assertIn("POCKET PRE-SHOT ROUTINE (LEVEL 3)", card_l3)
        self.assertIn("THINK BOX", card_l3)
        self.assertIn("PLAY BOX", card_l3)
        self.assertNotIn("ZERO DOUBT", card_l3)

    def test_cross_tab_active_cue_helper_fits_each_tab(self) -> None:
        sels = M.default_mind_selections("Right", level=2)
        c_full = M.format_tab_mind_cue("full_swing", selections=sels, swing_side="Right", dominant_eye="Left", level=2)
        c_lies = M.format_tab_mind_cue("tricky_lies", selections=sels, swing_side="Right", dominant_eye="Left", level=2)
        c_chip = M.format_tab_mind_cue("chipping", selections=sels, swing_side="Right", dominant_eye="Left", level=2)
        c_putt = M.format_tab_mind_cue("putting", selections=sels, swing_side="Right", dominant_eye="Left", level=3)

        self.assertIn("Left Heel Stomp", c_full)
        self.assertIn("Box Breathing", c_full)
        self.assertIn("balance", c_lies.lower())
        self.assertIn("Left Eye", c_chip)
        self.assertNotIn("Heel Stomp", c_chip)
        self.assertIn("Quiet Eye", c_putt)
        self.assertNotIn("Heel Stomp", c_putt)

    def test_progressive_gating_l0_vs_l3_in_streamlit_apptest(self) -> None:
        from streamlit.testing.v1 import AppTest

        app_path = str(ROOT_DIR / "swing_lab_app.py")
        prev_pwd = os.environ.pop("APP_PASSWORD", None)
        try:
            # Level 0 (default): no Think/Play textareas, no Commitment Tracker buttons
            at = AppTest.from_file(app_path, default_timeout=25).run()
            self.assertFalse(at.exception, f"L0 raised: {at.exception}")
            button_keys = {b.key for b in at.button if b.key}
            ta_keys = {t.key for t in at.text_area if t.key}
            self.assertNotIn("mc_btn_yes", button_keys, "Commitment tracker must be hidden at Level 0")
            self.assertNotIn("mc_think_steps", ta_keys, "Think Box textarea must be hidden at Level 0")
            self.assertNotIn("mc_play_steps", ta_keys, "Play Box textarea must be hidden at Level 0")

            # Level 3: unlocks Commitment Tracker + custom Think/Play textareas cleanly
            at.select_slider(key="lab_level").set_value(3).run(timeout=25)
            self.assertFalse(at.exception, f"L3 raised: {at.exception}")
            button_keys_l3 = {b.key for b in at.button if b.key}
            ta_keys_l3 = {t.key for t in at.text_area if t.key}
            self.assertIn("mc_btn_yes", button_keys_l3)
            self.assertIn("mc_think_steps", ta_keys_l3)
            self.assertIn("mc_play_steps", ta_keys_l3)
        finally:
            if prev_pwd is not None:
                os.environ["APP_PASSWORD"] = prev_pwd


if __name__ == "__main__":
    unittest.main()
