"""Virtual clock: the only time source. Advances on explicit ticks, never on its own."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

# Frozen starting world: Monday 2026-01-05, 09:00 UTC.
GENESIS_TIME = datetime(2026, 1, 5, 9, 0, 0, tzinfo=timezone.utc)


@dataclass
class VirtualClock:
    now_time: datetime = GENESIS_TIME

    def now(self) -> datetime:
        return self.now_time

    def tick(self, step: timedelta) -> datetime:
        if step.total_seconds() < 0:
            raise ValueError("clock never moves backwards")
        self.now_time = self.now_time + step
        return self.now_time

    def to_dict(self) -> dict:
        return {"now": self.now_time.isoformat()}

    @classmethod
    def from_dict(cls, data: dict) -> "VirtualClock":
        return cls(now_time=datetime.fromisoformat(data["now"]))
