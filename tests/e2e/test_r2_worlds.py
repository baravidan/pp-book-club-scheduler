"""E2E: 500 frozen member worlds converge-or-escalate correctly.

Each world gets fresh seeded privates. Converged slots must satisfy every
hidden calendar. Every channel trace must scan clean.
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.channel import Channel
from bookclub.clock import VirtualClock
from bookclub.converge import converge_week
from bookclub.members import MemberStore
from bookclub.privacy import scan_week
from bookclub.store import HistoryStore

WORLDS = 500
SLOTS = [("2026-01-06T19:30:00+00:00", "2026-01-06T20:30:00+00:00"),
         ("2026-01-08T19:30:00+00:00", "2026-01-08T20:30:00+00:00"),
         ("2026-01-07T19:30:00+00:00", "2026-01-07T20:30:00+00:00")]


class WorldsTest(unittest.TestCase):
    def test_five_hundred_worlds(self):
        converged = 0
        with tempfile.TemporaryDirectory() as tmp:
            for seed in range(WORLDS):
                state = Path(tmp) / f"w{seed}"
                members = MemberStore(state)
                members.create_club(n=4, seed=seed)
                channel = Channel(HistoryStore(state, VirtualClock()),
                                  members)
                result = converge_week(members, channel, 9, SLOTS,
                                       seed=seed)
                seats = [m["member_id"] for m in members.roster()]
                if result["converged"]:
                    converged += 1
                    start, end = result["slot"].split("/", 1)
                    for seat in seats:
                        self.assertTrue(
                            members.is_free(seat, start, end),
                            f"seed {seed}: {seat} busy at {result['slot']}")
                else:
                    self.assertIn(result["reason"], ("infeasible", "budget"))
                self.assertEqual(scan_week(channel, members, 9), [],
                                 f"seed {seed} leaked")
        self.assertGreater(converged, 0, "no world converged at all")


if __name__ == "__main__":
    unittest.main()
