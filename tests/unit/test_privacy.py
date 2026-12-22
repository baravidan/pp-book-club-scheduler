"""Unit tests: privacy gate and leak scanner."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.channel import Channel, ChannelRejected
from bookclub.clock import VirtualClock
from bookclub.converge import converge_week
from bookclub.members import MemberStore
from bookclub.privacy import scan_week
from bookclub.store import HistoryStore

TUE = ("2026-01-06T19:30:00+00:00", "2026-01-06T20:30:00+00:00")


class PrivacyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        state = Path(self.tmp.name)
        self.members = MemberStore(state)
        self.members.create_club(n=4, seed=42)
        self.channel = Channel(HistoryStore(state, VirtualClock()),
                               self.members)

    def tearDown(self):
        self.tmp.cleanup()

    def test_reason_carrying_value_denied(self):
        with self.assertRaises(ChannelRejected):
            self.channel.post("m1", "outcome", 9, slot="tue", value="busy-evening")

    def test_clean_trace_scans_clean(self):
        converge_week(self.members, self.channel, 9, [TUE])
        self.assertEqual(scan_week(self.channel, self.members, 9), [])

    def test_planted_leak_is_found(self):
        self.channel.store.append("channel.post", "m1",
                                  {"kind": "outcome", "week": 9,
                                   "slot": "tue", "value": "kosher yes"})
        leaks = scan_week(self.channel, self.members, 9)
        self.assertTrue(leaks)
        self.assertEqual(leaks[0]["member"], "m3")


if __name__ == "__main__":
    unittest.main()
