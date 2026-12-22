"""Unit tests: deadlines, late absorption, scoped re-runs, escalation."""

import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.channel import Channel
from bookclub.clock import GENESIS_TIME, VirtualClock
from bookclub.dynamics import reconvene_week, run_dynamic_week
from bookclub.members import BusyBlock, MemberStore
from bookclub.personas import Persona
from bookclub.store import HistoryStore

TUE = ("2026-01-06T19:30:00+00:00", "2026-01-06T20:30:00+00:00")
THU = ("2026-01-08T19:30:00+00:00", "2026-01-08T20:30:00+00:00")


class DynamicsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        state = Path(self.tmp.name)
        self.members = MemberStore(state)
        self.members.create_club(n=4, seed=42)
        self.store = HistoryStore(state, VirtualClock())
        self.channel = Channel(self.store, self.members)

    def tearDown(self):
        self.tmp.cleanup()

    def test_rounds_tick_the_clock(self):
        self.members._members["m4"].busy = []
        run_dynamic_week(self.members, self.channel, self.store, 9, [TUE])
        self.assertGreater(self.store.clock.now(), GENESIS_TIME)

    def test_late_reply_absorbed_and_flagged(self):
        personas = {"m1": Persona.PROMPT, "m2": Persona.SLOW,
                    "m3": Persona.PROMPT, "m4": Persona.PROMPT}
        for seat in ("m1", "m2", "m3", "m4"):
            self.members._members[seat].busy = []
        result = run_dynamic_week(self.members, self.channel, self.store,
                                  9, [TUE], personas=personas, deadline=1)
        self.assertTrue(result["converged"], result)
        self.assertEqual(result["late"], ["m2"])
        slow_posts = [p for p in self.channel.read(week=9)
                      if p["actor"] == "m2"]
        self.assertTrue(slow_posts)
        self.assertTrue(all(p["payload"].get("late") for p in slow_posts))

    def test_on_time_replies_not_flagged(self):
        personas = {f"m{i}": Persona.PROMPT for i in (1, 2, 3, 4)}
        for seat in ("m1", "m2", "m3", "m4"):
            self.members._members[seat].busy = []
        result = run_dynamic_week(self.members, self.channel, self.store,
                                  9, [TUE], personas=personas, deadline=2)
        self.assertTrue(result["converged"], result)
        self.assertEqual(result["late"], [])

    def test_budget_overrun_persists_escalation(self):
        personas = {f"m{i}": Persona.SILENT for i in (1, 2, 3, 4)}
        result = run_dynamic_week(self.members, self.channel, self.store,
                                  9, [TUE], personas=personas, budget=2)
        self.assertFalse(result["converged"])
        self.assertEqual(result["reason"], "budget")
        escalations = [e for e in self.store.events()
                       if e["type"] == "round.escalated"]
        self.assertEqual(len(escalations), 1)
        self.assertEqual(escalations[0]["payload"]["undecided"],
                         ["m1", "m2", "m3", "m4"])

    def test_reconvene_reposts_changed_seats_only(self):
        for seat in ("m1", "m2", "m3", "m4"):
            self.members._members[seat].busy = []
        first = run_dynamic_week(self.members, self.channel, self.store,
                                 9, [TUE, THU])
        self.assertTrue(first["converged"], first)
        before = {s: len([p for p in self.channel.read(week=9)
                          if p["actor"] == s])
                  for s in ("m1", "m2", "m3", "m4")}
        self.members._members["m2"].busy.append(
            BusyBlock(TUE[0], TUE[1], "evening class"))
        second = reconvene_week(self.members, self.channel, 9,
                                [TUE, THU], ["m2"])
        self.assertEqual(second["reposted"], ["m2"])
        after = {s: len([p for p in self.channel.read(week=9)
                         if p["actor"] == s])
                 for s in ("m1", "m2", "m3", "m4")}
        for seat in ("m1", "m3", "m4"):
            self.assertEqual(after[seat], before[seat])
        self.assertGreater(after["m2"], before["m2"])
        self.assertTrue(second["converged"], second)
        self.assertEqual(second["slot"], f"{THU[0]}/{THU[1]}")

    def test_tick_size_is_configurable(self):
        personas = {f"m{i}": Persona.PROMPT for i in (1, 2, 3, 4)}
        for seat in ("m1", "m2", "m3", "m4"):
            self.members._members[seat].busy = []
        run_dynamic_week(self.members, self.channel, self.store, 9, [TUE],
                         personas=personas, tick=timedelta(hours=6))
        self.assertEqual(self.store.clock.now(),
                         GENESIS_TIME + timedelta(hours=6))


if __name__ == "__main__":
    unittest.main()
