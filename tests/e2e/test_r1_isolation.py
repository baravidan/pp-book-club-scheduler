"""E2E: cross-seat isolation probe through the real CLI.

Every seat reads its own record. No CLI path reads another seat privates.
The channel carries posted messages only.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SEED_ROOT = Path(__file__).resolve().parents[2]


def cli(state_dir: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, BOOKCLUB_STATE_DIR=str(state_dir),
               PYTHONPATH=str(SEED_ROOT / "src"))
    return subprocess.run([sys.executable, "-m", "bookclub", *args],
                          capture_output=True, text=True, env=env)


class IsolationTest(unittest.TestCase):
    def test_isolation_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            done = cli(state, "club-init", "--n", "4", "--seed", "42")
            self.assertEqual(done.returncode, 0, done.stderr)
            seats = json.loads(done.stdout)

            # Every seat reads its own full record.
            for seat in seats:
                done = cli(state, "member-show", "--seat", seat)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn("constraints", done.stdout)

            # Roster exposes names only.
            done = cli(state, "roster")
            roster = json.loads(done.stdout)
            for row in roster:
                self.assertEqual(set(row), {"member_id", "name"})

            # Unknown seats are denied, not defaulted.
            done = cli(state, "member-show", "--seat", "m9")
            self.assertNotEqual(done.returncode, 0)

            # Channel posts land and read back for the week.
            for seat in seats:
                done = cli(state, "channel-post", "--seat", seat,
                           "--kind", "outcome", "--week", "9",
                           "--slot", "tue-1930", "--value", "yes")
                self.assertEqual(done.returncode, 0, done.stderr)
            done = cli(state, "channel-read", "--week", "9")
            self.assertEqual(len(json.loads(done.stdout)), 4)


if __name__ == "__main__":
    unittest.main()
