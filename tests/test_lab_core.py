"""Unit tests for Rusty's Swing Lab pure-Python engines."""
from __future__ import annotations

import unittest

from lab import biometrics as B
from lab import mental as M
from lab import short_game as SG


class TestBiometrics(unittest.TestCase):
    def test_cross_dominant_right_swing_left_hand_left_eye(self) -> None:
        prof = B.classify_dominance("Right", "Left", "Left")
        self.assertEqual(prof.archetype, "Cross-Dominant Lead-Side")
        self.assertIn("Left Eye", prof.putting_cue)

    def test_invalid_dominance_raises(self) -> None:
        with self.assertRaises(ValueError):
            B.classify_dominance("Center", "Left", "Left")

    def test_lesson_progression_levels(self) -> None:
        lvl0 = B.get_lessons_by_level(0, include_beginner=True)
        lvl3 = B.get_lessons_by_level(3, include_beginner=True)
        self.assertEqual(len(lvl0), 1)
        self.assertGreater(len(lvl3), len(lvl0))


class TestMentalRoutineBuilder(unittest.TestCase):
    def test_empty_commitment_records(self) -> None:
        s = M.summarize_commitment({})
        self.assertEqual(s.tracked_holes, 0)
        self.assertEqual(s.pct, 0.0)
        self.assertEqual(s.grade, "Start Tracking")

    def test_commitment_streak_and_grade(self) -> None:
        s = M.summarize_commitment({1: True, 2: False, 3: True, 4: True, 5: True})
        self.assertEqual(s.tracked_holes, 5)
        self.assertEqual(s.committed_holes, 4)
        self.assertEqual(s.current_streak, 3)
        self.assertEqual(s.pct, 80.0)
        self.assertEqual(s.grade, "Solid (75–89%)")

    def test_build_routine_and_pocket_card(self) -> None:
        r = M.build_routine(
            player_name="Geoff",
            think_steps=["1. Pick tiny target", ""],
            crossing_trigger="Exhale & step in",
            play_steps=["1. Grip", "2. Turn Drop Post"],
            active_cue="Turn -> Drop -> Post",
            eye_focus="Left eye 1 inch ahead",
            flush_rule="Fresh hole, zero memory.",
        )
        self.assertEqual(r.think_steps, ["1. Pick tiny target"])
        card = M.format_routine_card(r)
        self.assertIn("Geoff", card)
        self.assertIn("Exhale & step in", card)
        self.assertIn("Turn -> Drop -> Post", card)


class TestShortGameEngine(unittest.TestCase):
    def test_level_filtering(self) -> None:
        self.assertEqual(len(SG.get_chipping_lessons(0)), 1)
        self.assertEqual(len(SG.get_chipping_lessons(3)), 4)
        self.assertEqual(len(SG.get_putting_lessons(0)), 1)
        self.assertEqual(len(SG.get_putting_lessons(3)), 4)

    def test_rule_of_12_flat_and_slopes(self) -> None:
        flat_9i = SG.rule_of_12_club(carry_paces=3, roll_paces=9, slope="Flat")
        self.assertEqual(flat_9i["club"], "9 Iron")

        flat_sw = SG.rule_of_12_club(carry_paces=4, roll_paces=4, slope="Flat")
        self.assertEqual(flat_sw["club"], "56° Sand Wedge")

        # Downhill needs higher loft (less roll ratio) than flat for the same carry/roll
        downhill = SG.rule_of_12_club(carry_paces=3, roll_paces=9, slope="Downhill")
        self.assertIn(downhill["club"], {"Pitching Wedge (PW)", "50° Gap Wedge"})

        uphill = SG.rule_of_12_club(carry_paces=3, roll_paces=9, slope="Uphill")
        self.assertEqual(uphill["club"], "8 Iron")

    def test_chipping_and_putting_summaries(self) -> None:
        c_empty = SG.summarize_chipping_session([])
        self.assertEqual(c_empty["balls"], 0)
        c_good = SG.summarize_chipping_session(["Inside 6 ft"] * 7 + ["On Green"] * 2 + ["Missed Green"])
        self.assertEqual(c_good["up_down_pct"], 70.0)
        self.assertEqual(c_good["green_pct"], 90.0)
        self.assertEqual(c_good["grade"], "Tour Scrambler (70%+)")

        p_stats = SG.summarize_putting_session(made=8, attempts=10)
        self.assertEqual(p_stats["make_pct"], 80.0)
        self.assertEqual(p_stats["grade"], "Hot Putter (80%+)")


if __name__ == "__main__":
    unittest.main()
