"""Unit tests: virtual clock behavior."""

import sys
import unittest
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.clock import GENESIS_TIME, VirtualClock


class ClockTest(unittest.TestCase):
    def test_starts_at_frozen_epoch(self):
        self.assertEqual(VirtualClock().now(), GENESIS_TIME)

    def test_tick_advances_only_forward(self):
        clock = VirtualClock()
        clock.tick(timedelta(hours=1))
        self.assertEqual(clock.now(), GENESIS_TIME + timedelta(hours=1))
        with self.assertRaises(ValueError):
            clock.tick(timedelta(seconds=-1))

    def test_round_trip_through_dict(self):
        clock = VirtualClock()
        clock.tick(timedelta(days=2))
        restored = VirtualClock.from_dict(clock.to_dict())
        self.assertEqual(restored.now(), clock.now())


if __name__ == "__main__":
    unittest.main()
