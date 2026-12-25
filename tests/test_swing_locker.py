"""Unit tests for the Saved Swings Locker and portable JSON journal."""
from __future__ import annotations

import unittest

from lab import swing_locker as SL


class TestSwingLocker(unittest.TestCase):
    def test_build_export_import_round_trip_with_thumbnails(self) -> None:
        fake_thumbs = [b"\xff\xd8\xff\xe0frame1", b"\xff\xd8\xff\xe0frame2", b"\xff\xd8\xff\xe0frame3"]
        entry = SL.build_swing_entry(
            clip_name="backyard_7i.mp4",
            club="Mid Iron (6-8i)",
            camera_angle="Down-the-Line",
            typical_miss="Banana slice",
            review_md="### 1. What's Actually Happening\nSmooth swing.",
            cue_summary="Turn your back past 90 degrees",
            tempo_ratio=2.9,
            swing_window_s=1.15,
            phase_jpgs=fake_thumbs,
            phase_timestamps=[0.1, 0.7, 1.0],
            phase_labels=["Address", "Top", "Impact"],
            saved_at="2026-12-25 10:15 UTC",
        )
        locker = SL.append_saved_swing([], entry)
        self.assertEqual(len(locker), 1)

        raw_json = SL.export_journal_json(locker)
        restored = SL.import_journal_json(raw_json)
        self.assertEqual(len(restored), 1)
        self.assertEqual(restored[0]["club"], "Mid Iron (6-8i)")
        self.assertAlmostEqual(restored[0]["tempo_ratio"], 2.9, places=2)

        jpgs, ts, lbls = SL.entry_phase_bytes(restored[0])
        self.assertEqual(jpgs, fake_thumbs)
        self.assertEqual(lbls, ["Address", "Top", "Impact"])
        self.assertEqual(ts, [0.1, 0.7, 1.0])

    def test_invalid_journal_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            SL.import_journal_json('{"wrong": 123}')


if __name__ == "__main__":
    unittest.main()
