"""E2E: channel, dashboard, and audit flows through the real server.

Each flow runs over HTTP against a live server on a temp state dir. The UI
writes through the same product functions as the CLI, so privacy and
validation parity is asserted, not assumed.
"""

import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.members import MemberStore
from bookclub.serve import make_server

SLOTS = ("2026-01-06T19:30:00+00:00/2026-01-06T20:30:00+00:00\n"
         "2026-01-08T19:30:00+00:00/2026-01-08T20:30:00+00:00")


class UiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self._old_state = os.environ.get("BOOKCLUB_STATE_DIR")
        os.environ["BOOKCLUB_STATE_DIR"] = self.tmp.name
        self.addCleanup(self._restore_state)
        MemberStore(Path(self.tmp.name)).create_club(n=4, seed=42)
        self.server = make_server(port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()
        self.addCleanup(self.server.shutdown)

    def _restore_state(self):
        if self._old_state is None:
            os.environ.pop("BOOKCLUB_STATE_DIR", None)
        else:
            os.environ["BOOKCLUB_STATE_DIR"] = self._old_state

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def get(self, path):
        with urllib.request.urlopen(self.url(path), timeout=10) as resp:
            return resp.status, resp.read().decode()

    def post(self, path, form):
        data = urllib.parse.urlencode(form).encode()
        req = urllib.request.Request(self.url(path), data=data)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode()

    def test_channel_post_and_read_round_trip(self):
        status, _ = self.post("/channel", {"seat": "m1", "kind": "outcome",
                                           "week": "9", "slot": "tue-1930",
                                           "value": "yes"})
        self.assertEqual(status, 200)
        status, body = self.get("/channel?week=9")
        self.assertEqual(status, 200)
        self.assertIn("m1", body)
        self.assertIn("tue-1930", body)
        self.assertIn("yes", body)

    def test_channel_denies_like_the_api(self):
        status, body = self.post("/channel", {"seat": "m1",
                                              "kind": "outcome", "week": "9",
                                              "slot": "tue-1930",
                                              "value": "busy-evening"})
        self.assertEqual(status, 400)
        self.assertIn("busy-evening", body)
        _, view = self.get("/channel?week=9")
        self.assertNotIn("busy-evening", view)

    def test_dashboard_runs_rounds_and_shows_outcome(self):
        status, _ = self.post("/dashboard/run?week=9",
                              {"slots": SLOTS, "deadline": "2",
                               "budget": "5"})
        self.assertEqual(status, 200)
        status, body = self.get("/dashboard?week=9")
        self.assertEqual(status, 200)
        self.assertTrue("Converged" in body or "Infeasible" in body
                        or "Escalated" in body, body)

    def test_dashboard_rejects_empty_slots(self):
        status, body = self.post("/dashboard/run?week=9",
                                 {"slots": "", "deadline": "2",
                                  "budget": "5"})
        self.assertEqual(status, 400)
        self.assertIn("START/END", body)

    def test_audit_view_traces_week(self):
        self.post("/dashboard/run?week=9", {"slots": SLOTS, "deadline": "2",
                                            "budget": "5"})
        status, body = self.get("/audit?week=9")
        self.assertEqual(status, 200)
        self.assertIn("Plan trace", body)
        self.assertIn("m1", body)

    def test_health_still_answers(self):
        status, body = self.get("/healthz")
        self.assertEqual(status, 200)
        self.assertIn('"status": "ok"', body)


if __name__ == "__main__":
    unittest.main()
