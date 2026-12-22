"""Member agents with strictly private state (R1).

Each member owns a calendar, constraints, dietary needs, and effort history.
Reads are seat-scoped: a seat reads only its own record. There is no
coordinator backdoor here; R2 convergence works through channel outcomes.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path

MIN_MEMBERS = 3
MAX_MEMBERS = 8
DEFAULT_MEMBERS = 4

MEMBERS_NAME = "members.json"
FIRST_NAMES = ["Ari", "Noa", "Dana", "Yonatan", "Maya", "Tomer", "Lior", "Gal"]


@dataclass
class BusyBlock:
    start: str  # ISO datetime, virtual clock
    end: str
    label: str  # private: never leaves the owning seat


@dataclass
class Member:
    member_id: str
    name: str
    busy: list[BusyBlock] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    dietaries: list[str] = field(default_factory=list)
    effort_points: int = 0
    hosted_count: int = 0


class SeatDenied(Exception):
    pass


class MemberStore:
    def __init__(self, state_dir: Path):
        self.path = state_dir / MEMBERS_NAME
        self._members: dict[str, Member] = {}
        if self.path.exists():
            self._load()

    def create_club(self, n: int = DEFAULT_MEMBERS, seed: int = 42) -> list[Member]:
        if not MIN_MEMBERS <= n <= MAX_MEMBERS:
            raise ValueError(f"member count must be {MIN_MEMBERS} to {MAX_MEMBERS}")
        rng = random.Random(seed)
        self._members = {}
        for i in range(n):
            member_id = f"m{i + 1}"
            self._members[member_id] = Member(
                member_id=member_id,
                name=FIRST_NAMES[i],
                busy=default_busy(i, rng),
                constraints=default_constraints(i),
                dietaries=default_dietaries(i),
            )
        self._save()
        return list(self._members.values())

    def roster(self) -> list[dict]:
        """Public roster: ids and names only. No privates."""
        return [{"member_id": m.member_id, "name": m.name}
                for m in self._members.values()]

    def read_own(self, seat: str) -> Member:
        """Read one member record. Only the owning seat may call this."""
        if seat not in self._members:
            raise SeatDenied(f"unknown seat {seat}")
        return self._members[seat]

    def read_as(self, seat: str, member_id: str) -> Member:
        if seat != member_id:
            raise SeatDenied(f"seat {seat} may not read {member_id}")
        return self.read_own(seat)

    def is_free(self, member_id: str, start: str, end: str) -> bool:
        """Availability outcome for one member. Bool only, no reasons."""
        for block in self._members[member_id].busy:
            if start < block.end and end > block.start:
                return False
        return True

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            mid: {**asdict(m), "busy": [asdict(b) for b in m.busy]}
            for mid, m in self._members.items()
        }
        self.path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")

    def _load(self) -> None:
        data = json.loads(self.path.read_text())
        for mid, raw in data.items():
            self._members[mid] = Member(
                member_id=mid,
                name=raw["name"],
                busy=[BusyBlock(**b) for b in raw.get("busy", [])],
                constraints=list(raw.get("constraints", [])),
                dietaries=list(raw.get("dietaries", [])),
                effort_points=raw.get("effort_points", 0),
                hosted_count=raw.get("hosted_count", 0),
            )


def default_busy(i: int, rng: random.Random) -> list[BusyBlock]:
    """Deterministic evening blocks in week one. Private labels included."""
    evenings = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08"]
    picks = rng.sample(evenings, k=(i % 3) + 1)
    labels = ["evening class", "night shift", "kids bedtime", "study group", "on call"]
    return [
        BusyBlock(f"{day}T19:00:00+00:00", f"{day}T21:00:00+00:00",
                  labels[(i + k) % len(labels)])
        for k, day in enumerate(sorted(picks))
    ]


def default_constraints(i: int) -> list[str]:
    pool = ["no fridays", "home by 22:00", "max one late night a week",
            "no back-to-back late nights"]
    return [pool[i % len(pool)]]


def default_dietaries(i: int) -> list[str]:
    pool = [[], ["vegetarian"], ["kosher"], [], ["nut allergy"],
            [], ["vegan"], ["gluten free"]]
    return pool[i % len(pool)]
