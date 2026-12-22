"""E2E: 100 converged worlds rebuild exactly from history.

Each world runs dynamic rounds, then rebuilds the week from the event log
alone. Rebuilt outcomes match live outcomes, traces cover every seat, and
proofs recheck against hidden calendars.
"""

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

WORLDS = 100
SLOTS = [("2026-01-06T19:30:00+00:00", "2026-01-06T20:30:00+00:00"),
         ("2026-01-08T19:30:00+00:00", "2026-01-08T20:30:00+00:00")]


class AuditWorldsTest(unittest.TestCase):
    def test_hundred_worlds_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            for seed in range(WORLDS):
                state = Path(tmp) / f"a{seed}"
                members = MemberStore(state)
                members.create_club(n=4, seed=seed)
                store = HistoryStore(state, VirtualClock())
                channel = Channel(store, members)
                personas = {f"m{i}": Persona.PROMPT for i in (1, 2, 3, 4)}
                live = run_dynamic_week(members, channel, store, 9,
                                        SLOTS, personas=personas, seed=seed)
                rebuilt = rebuild_week(store, 9)
                self.assertEqual(rebuilt["outcome"]["converged"],
                                 live["converged"], f"seed {seed}")
                if live["converged"]:
                    self.assertEqual(rebuilt["outcome"]["slot"],
                                     live["slot"], f"seed {seed}")
                    trace = trace_plan(store, 9)
                    self.assertEqual(len(trace["lines"]), 4,
                                     f"seed {seed}")
                    report = verify_proofs(members, 9, live["slot"])
                    self.assertTrue(all(report["proof_ok"].values()),
                                    f"seed {seed}")


if __name__ == "__main__":
    unittest.main()
