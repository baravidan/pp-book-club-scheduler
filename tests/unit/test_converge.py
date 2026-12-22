"""Unit tests: convergence rounds and honest escalation."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.channel import Channel
from bookclub.clock import VirtualClock
from bookclub.converge import converge_week
from bookclub.members import BusyBlock, MemberStore
from bookclub.personas import Persona
from bookclub.store import HistoryStore

TUE = ("2026-01-06T19:30:00+00:00", "2026-01-06T20:30:00+00:00")
THU = ("2026-01-08T19:30:00+00:00", "2026-01-08T20:30:00+00:00")


class ConvergeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        state = Path(self.tmp.name)
        self.members = MemberStore(state)
        self.members.create_club(n=4, seed=42)
        self.channel = Channel(HistoryStore(state, VirtualClock()),
                               self.members)

    def tearDown(self):
        self.tmp.cleanup()

    def test_feasible_week_converges_with_proof(self):
        for seat in ("m1", "m2", "m3", "m4"):
            self.members._members[seat].busy = []
        result = converge_week(self.members, self.channel, 9, [TUE, THU])
        self.assertTrue(result["converged"], result)
        start, end = result["slot"].split("/", 1)
        for seat in ("m1", "m2", "m3", "m4"):
            self.assertTrue(self.members.is_free(seat, start, end))

    def test_seeded_world_reports_honestly(self):
        slots = [TUE, THU]
        result = converge_week(self.members, self.channel, 9, slots)
        seats = ("m1", "m2", "m3", "m4")
        if result["converged"]:
            start, end = result["slot"].split("/", 1)
            for seat in seats:
                self.assertTrue(self.members.is_free(seat, start, end))
        else:
            self.assertEqual(result["reason"], "infeasible")
            clash = result["clash"]
            start, end = clash["slot"].split("/", 1)
            for seat in clash["blocking_seats"]:
                self.assertFalse(self.members.is_free(seat, start, end))
            for start, end in slots:
                self.assertTrue(
                    any(not self.members.is_free(s, start, end)
                        for s in seats),
                    f"a feasible slot was missed: {start}")

    def test_infeasible_week_reports_clash_set(self):
        blocked = ("2026-01-05T19:30:00+00:00", "2026-01-05T20:30:00+00:00")
        for seat in ("m1", "m2", "m3", "m4"):
            self.members._members[seat].busy.append(
                BusyBlock(blocked[0], blocked[1], "busy"))
        result = converge_week(self.members, self.channel, 9, [blocked])
        self.assertFalse(result["converged"])
        self.assertEqual(result["reason"], "infeasible")
        self.assertEqual(len(result["clash"]["blocking_seats"]), 4)

    def test_silent_member_blocks_honestly(self):
        personas = {"m1": Persona.PROMPT, "m2": Persona.PROMPT,
                    "m3": Persona.PROMPT, "m4": Persona.SILENT}
        result = converge_week(self.members, self.channel, 9, [TUE, THU],
                               personas=personas, budget=3)
        self.assertFalse(result["converged"])
        self.assertEqual(result["reason"], "budget")
        self.assertEqual(result["undecided"], ["m4"])

    def test_budget_overrun_escalates(self):
        personas = {f"m{i}": Persona.SILENT for i in (1, 2, 3, 4)}
        result = converge_week(self.members, self.channel, 9, [TUE],
                               personas=personas, budget=2)
        self.assertFalse(result["converged"])
        self.assertEqual(result["rounds"], 2)


if __name__ == "__main__":
    unittest.main()
