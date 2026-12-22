"""Append-only history store. Every state change lands here with actor and time.

The store is one JSON snapshot file. Small scale by design: R0 holds rounds,
proposals, votes, approvals, dispatches, and fairness deltas for tens of clubs.
Any past state rebuilds exactly by replaying the event list.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .clock import VirtualClock

SNAPSHOT_NAME = "history.json"


class HistoryStore:
    def __init__(self, state_dir: Path, clock: VirtualClock | None = None):
        self.state_dir = state_dir
        self.path = state_dir / SNAPSHOT_NAME
        self.clock = clock or VirtualClock()
        self._events: list[dict] = []
        if self.path.exists():
            self._load()

    def append(self, event_type: str, actor: str, payload: dict | None = None) -> dict:
        event = {
            "seq": len(self._events),
            "type": event_type,
            "actor": actor,
            "at": self.clock.now().isoformat(),
            "payload": payload or {},
        }
        self._events.append(event)
        self._save()
        return event

    def events(self) -> list[dict]:
        return list(self._events)

    def replay(self, upto_seq: int | None = None) -> list[dict]:
        if upto_seq is None:
            return list(self._events)
        return [e for e in self._events if e["seq"] <= upto_seq]

    def state_hash(self) -> str:
        canonical = json.dumps(
            {"clock": self.clock.to_dict(), "events": self._events},
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode()).hexdigest()

    def reset_from(self, snapshot: Path) -> None:
        data = json.loads(snapshot.read_text())
        self.clock = VirtualClock.from_dict(data["clock"])
        self._events = data["events"]
        self._save()

    def _save(self) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(
                {"clock": self.clock.to_dict(), "events": self._events},
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )

    def _load(self) -> None:
        data = json.loads(self.path.read_text())
        self.clock = VirtualClock.from_dict(data["clock"])
        self._events = data["events"]
