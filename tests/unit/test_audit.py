"""Unit tests: week rebuild, plan tracing, proof verification."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.audit import rebuild_week, trace_plan, verify_proofs
from bookclub.channel import Channel
from bookclub.clock import VirtualClock
from bookclub.dynamics import run_dynamic_week
from bookclub.members import MemberStore
from bookclub.personas import Persona
from bookclub.store import HistoryStore

TUE = ("2026-01-06T19:30:00+00:00", "2026-01-06T20:30:00+00:00")
THU = ("2026-01-08T19:30:00+00:00", "2026-01-08T20:30:00+00:00")


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        state = Path(self.tmp.name)
        self.members = MemberStore(state)
        self.members.create_club(n=4, seed=42)
        self.store = HistoryStore(state, VirtualClock())
        self.channel = Channel(self.store, self.members)
        for seat in ("m1", "m2", "m3", "m4"):
            self.members._members[seat].busy = []

    def tearDown(self):
        self.tmp.cleanup()

    def test_rebuild_matches_live_outcome(self):
        live = run_dynamic_week(self.members, self.channel, self.store,
                                9, [TUE, THU])
        rebuilt = rebuild_week(self.store, 9)
        self.assertTrue(live["converged"], live)
        self.assertTrue(rebuilt["outcome"]["converged"])
        self.assertEqual(rebuilt["outcome"]["slot"], live["slot"])
        self.assertEqual(len(rebuilt["rounds"]), live["rounds"])
        for seat in ("m1", "m2", "m3", "m4"):
            self.assertIn(live["slot"], rebuilt["votes"][seat])

    def test_rebuild_is_deterministic(self):
        run_dynamic_week(self.members, self.channel, self.store, 9, [TUE])
        first = json.dumps(rebuild_week(self.store, 9), sort_keys=True)
        reopened = HistoryStore(Path(self.tmp.name))
        second = json.dumps(rebuild_week(reopened, 9), sort_keys=True)
        self.assertEqual(first, second)

    def test_escalated_week_rebuilds_with_undecided(self):
        personas = {f"m{i}": Persona.SILENT for i in (1, 2, 3, 4)}
        live = run_dynamic_week(self.members, self.channel, self.store,
                                9, [TUE], personas=personas, budget=2)
        rebuilt = rebuild_week(self.store, 9)
        self.assertEqual(live["reason"], "budget")
        self.assertEqual(rebuilt["outcome"]["reason"], "budget")
        self.assertEqual(rebuilt["outcome"]["escalations"],
                         [{"week": 9, "reason": "budget",
                           "undecided": ["m1", "m2", "m3", "m4"]}])

    def test_trace_links_lines_to_vote_events(self):
        live = run_dynamic_week(self.members, self.channel, self.store,
                                9, [TUE])
        trace = trace_plan(self.store, 9)
        self.assertEqual(trace["slot"], live["slot"])
        self.assertEqual(len(trace["lines"]), 4)
        seqs = sorted(line["seq"] for line in trace["lines"])
        self.assertEqual(len(set(seqs)), 4)
        for line in trace["lines"]:
            event = self.store.events()[line["seq"]]
            self.assertEqual(event["actor"], line["seat"])
            self.assertEqual(event["payload"]["value"], line["vote"])

    def test_verify_proofs_checks_hidden_calendars(self):
        live = run_dynamic_week(self.members, self.channel, self.store,
                                9, [TUE])
        report = verify_proofs(self.members, 9, live["slot"])
        self.assertTrue(all(report["proof_ok"].values()))


if __name__ == "__main__":
    unittest.main()
