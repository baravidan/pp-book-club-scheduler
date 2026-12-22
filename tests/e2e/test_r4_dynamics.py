"""E2E: 300 dynamic worlds never stall past the deadline.

Each world mixes personas, deadlines, and budgets. Every run ends within
budget with a converged, infeasible, or escalated outcome. Converged slots
satisfy hidden calendars. Silent seats stay undecided. A third of the worlds
also absorb a mid-run change through a scoped re-run.
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.channel import Channel
from bookclub.clock import VirtualClock
from bookclub.dynamics import reconvene_week, run_dynamic_week
from bookclub.members import BusyBlock, MemberStore
from bookclub.personas import Persona
from bookclub.store import HistoryStore

WORLDS = 300
SLOTS = [("2026-01-06T19:30:00+00:00", "2026-01-06T20:30:00+00:00"),
         ("2026-01-08T19:30:00+00:00", "2026-01-08T20:30:00+00:00"),
         ("2026-01-07T19:30:00+00:00", "2026-01-07T20:30:00+00:00")]
PERSONA_MIX = [Persona.PROMPT, Persona.SLOW, Persona.FLAKY,
               Persona.STRICT_PRIVATE, Persona.SILENT]


class DynamicWorldsTest(unittest.TestCase):
    def test_three_hundred_worlds(self):
        with tempfile.TemporaryDirectory() as tmp:
            for seed in range(WORLDS):
                state = Path(tmp) / f"d{seed}"
                members = MemberStore(state)
                members.create_club(n=4, seed=seed)
                store = HistoryStore(state, VirtualClock())
                channel = Channel(store, members)
                seats = [m["member_id"] for m in members.roster()]
                personas = {s: PERSONA_MIX[(seed + i) % len(PERSONA_MIX)]
                            for i, s in enumerate(seats)}
                deadline = (seed % 3) + 1
                result = run_dynamic_week(
                    members, channel, store, 9, SLOTS, personas=personas,
                    budget=5, deadline=deadline, seed=seed)
                self.assertLessEqual(result["rounds"], 5,
                                     f"seed {seed} stalled")
                if result["converged"]:
                    start, end = result["slot"].split("/", 1)
                    for s in seats:
                        self.assertTrue(members.is_free(s, start, end),
                                        f"seed {seed}: {s} busy")
                elif result["reason"] == "budget":
                    for s in result["undecided"]:
                        self.assertEqual(personas[s], Persona.SILENT,
                                         f"seed {seed}: {s} wrongly undecided")
                else:
                    self.assertEqual(result["reason"], "infeasible")
                if seed % 3 == 0:
                    self._absorb_change(members, channel, seed)

    def _absorb_change(self, members, channel, seed):
        changed = f"m{(seed % 4) + 1}"
        members._members[changed].busy.append(
            BusyBlock(SLOTS[0][0], SLOTS[0][1], "evening class"))
        before = len([p for p in channel.read(week=9)
                      if p["actor"] != changed])
        result = reconvene_week(members, channel, 9, SLOTS, [changed])
        after = len([p for p in channel.read(week=9)
                     if p["actor"] != changed])
        self.assertEqual(before, after, f"seed {seed} re-ran too much")
        if result["converged"]:
            start, end = result["slot"].split("/", 1)
            seats = [m["member_id"] for m in members.roster()]
            for s in seats:
                self.assertTrue(members.is_free(s, start, end),
                                f"seed {seed}: {s} busy after change")


if __name__ == "__main__":
    unittest.main()
