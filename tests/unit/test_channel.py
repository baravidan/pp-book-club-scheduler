"""Unit tests: shared channel validation and reads."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.channel import Channel, ChannelRejected
from bookclub.clock import VirtualClock
from bookclub.members import MemberStore
from bookclub.store import HistoryStore


class ChannelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        state = Path(self.tmp.name)
        self.members = MemberStore(state)
        self.members.create_club(n=4, seed=42)
        self.channel = Channel(HistoryStore(state, VirtualClock()), self.members)

    def tearDown(self):
        self.tmp.cleanup()

    def test_post_and_read_round_trip(self):
        self.channel.post("m1", "outcome", 9, slot="tue-1930", value="yes")
        self.channel.post("m2", "outcome", 9, slot="tue-1930", value="no")
        posts = self.channel.read(week=9)
        self.assertEqual(len(posts), 2)
        self.assertEqual(self.channel.read(week=10), [])

    def test_unknown_seat_rejected(self):
        with self.assertRaises(ChannelRejected):
            self.channel.post("m9", "outcome", 9, value="yes")

    def test_bad_shape_rejected(self):
        with self.assertRaises(ChannelRejected):
            self.channel.post("m1", "rumor", 9)
        with self.assertRaises(ChannelRejected):
            self.channel.post("m1", "outcome", 9, value="perhaps")
        with self.assertRaises(ChannelRejected):
            self.channel.post("m1", "outcome", 0)


if __name__ == "__main__":
    unittest.main()
