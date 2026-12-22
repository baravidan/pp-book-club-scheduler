"""E2E: reset determinism and the start/reset/test lifecycle.

Runs against a temp state dir. The docker boot case only runs when
BOOKCLUB_E2E_DOCKER=1, since CI sandboxes may lack a docker daemon.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SEED_ROOT = Path(__file__).resolve().parents[2]


def run_bookclub(state_dir: Path, *args: str) -> str:
    env = dict(os.environ, BOOKCLUB_STATE_DIR=str(state_dir),
               PYTHONPATH=str(SEED_ROOT / "src"))
    done = subprocess.run(
        [sys.executable, "-m", "bookclub", *args],
        capture_output=True, text=True, env=env, check=True)
    return done.stdout.strip()


class LifecycleTest(unittest.TestCase):
    def test_reset_twice_gives_same_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            run_bookclub(state, "reset")
            first = run_bookclub(state, "hash")
            run_bookclub(state, "reset")
            second = run_bookclub(state, "hash")
        self.assertEqual(first, second)

    def test_init_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            run_bookclub(state, "init")
            before = run_bookclub(state, "hash")
            run_bookclub(state, "init")
            after = run_bookclub(state, "hash")
        self.assertEqual(before, after)

    @unittest.skipUnless(os.environ.get("BOOKCLUB_E2E_DOCKER") == "1",
                         "needs a docker daemon")
    def test_start_boots_healthy(self):
        env = dict(os.environ)
        subprocess.run(["./scripts/start"], cwd=SEED_ROOT, env=env, check=True,
                       capture_output=True, text=True, timeout=180)
        self.addCleanup(subprocess.run,
                        ["docker", "compose", "-f", "env/compose.yaml", "down"],
                        cwd=SEED_ROOT, capture_output=True, timeout=120)
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:18080/healthz",
                                   timeout=10) as resp:
            self.assertIn(b'"status": "ok"', resp.read())


if __name__ == "__main__":
    unittest.main()
