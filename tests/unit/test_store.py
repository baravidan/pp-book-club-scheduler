"""Unit tests: append-only history store."""

import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.clock import VirtualClock
from bookclub.store import HistoryStore

SEED_ROOT = Path(__file__).resolve().parents[2]
FROZEN = SEED_ROOT / "env" / "data" / "snapshot.json"


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = HistoryStore(Path(self.tmp.name), VirtualClock())

    def tearDown(self):
        self.tmp.cleanup()

    def test_append_assigns_seq_and_time(self):
        first = self.store.append("round.open", "coordinator", {"round": 1})
        second = self.store.append("vote", "ari")
        self.assertEqual((first["seq"], second["seq"]), (0, 1))
        self.assertEqual(first["at"], VirtualClock().now().isoformat())

    def test_replay_rebuilds_exactly(self):
        self.store.append("a", "x")
        self.store.append("b", "y")
        reopened = HistoryStore(Path(self.tmp.name))
        self.assertEqual(reopened.events(), self.store.events())
        self.assertEqual(len(reopened.replay(upto_seq=0)), 1)

    def test_same_inputs_give_same_hash(self):
        peer_dir = tempfile.TemporaryDirectory()
        self.addCleanup(peer_dir.cleanup)
        peer = HistoryStore(Path(peer_dir.name), VirtualClock())
        for store in (self.store, peer):
            store.append("round.open", "coordinator", {"round": 1})
            store.clock.tick(timedelta(hours=1))
            store.append("vote", "ari", {"slot": "tue-1930"})
        self.assertEqual(self.store.state_hash(), peer.state_hash())

    def test_reset_restores_frozen_snapshot(self):
        self.store.append("a", "x")
        self.store.reset_from(FROZEN)
        self.assertEqual(self.store.events(), [])
        self.assertEqual(self.store.clock.now(), VirtualClock().now())


if __name__ == "__main__":
    unittest.main()
