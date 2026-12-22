"""Unit tests: seat-scoped member state."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.members import MemberStore, SeatDenied


class MembersTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = MemberStore(Path(self.tmp.name))
        self.store.create_club(n=4, seed=42)

    def tearDown(self):
        self.tmp.cleanup()

    def test_roster_shows_no_privates(self):
        for row in self.store.roster():
            self.assertEqual(set(row), {"member_id", "name"})

    def test_own_seat_reads_full_record(self):
        member = self.store.read_as("m1", "m1")
        self.assertTrue(member.busy)
        self.assertTrue(member.constraints)

    def test_cross_seat_read_denied(self):
        with self.assertRaises(SeatDenied):
            self.store.read_as("m1", "m2")
        with self.assertRaises(SeatDenied):
            self.store.read_as("coordinator", "m1")

    def test_member_count_bounds(self):
        with self.assertRaises(ValueError):
            self.store.create_club(n=2)
        with self.assertRaises(ValueError):
            self.store.create_club(n=9)
        self.store.create_club(n=8, seed=7)
        self.assertEqual(len(self.store.roster()), 8)

    def test_availability_is_bool_only(self):
        free = self.store.is_free("m1", "2026-01-05T19:30:00+00:00",
                                  "2026-01-05T20:30:00+00:00")
        self.assertIsInstance(free, bool)


if __name__ == "__main__":
    unittest.main()
