"""Time convergence rounds (R2).

The coordinator runs proposal rounds until one slot satisfies every member
calendar, or escalates honestly. Silent seats block convergence: they are
reported undecided, never assumed. Outcomes are booleans only; reasons never
enter the channel.
"""

from __future__ import annotations

from .channel import Channel
from .members import MemberStore
from .personas import Persona, PersonaDriver

DEFAULT_BUDGET = 5
SEAT_PERSONAS = [Persona.PROMPT, Persona.SLOW, Persona.STRICT_PRIVATE,
                 Persona.PROMPT, Persona.SLOW, Persona.PROMPT,
                 Persona.STRICT_PRIVATE, Persona.PROMPT]


def converge_week(members: MemberStore, channel: Channel, week: int,
                  slots: list[tuple[str, str]],
                  personas: dict[str, Persona] | None = None,
                  budget: int = DEFAULT_BUDGET, seed: int = 42) -> dict:
    seats = [m["member_id"] for m in members.roster()]
    if personas is None:
        personas = {s: SEAT_PERSONAS[i % len(SEAT_PERSONAS)]
                    for i, s in enumerate(seats)}
    drivers = {s: PersonaDriver(personas[s], seed) for s in seats}
    votes: dict[str, dict[str, str]] = {s: {} for s in seats}

    for round_no in range(1, budget + 1):
        for seat in seats:
            action = drivers[seat].next_action(round_no)
            if action in ("reply", "change"):
                for start, end in slots:
                    value = ("yes" if members.is_free(seat, start, end)
                             else "no")
                    channel.post(seat, "outcome", week,
                                 slot=f"{start}/{end}", value=value)
                    votes[seat][f"{start}/{end}"] = value
        done = check_convergence(seats, slots, votes)
        if done is not None:
            return {"converged": True, "week": week, "slot": done,
                    "proof": {s: {"slot": done, "feasible": True}
                              for s in seats},
                    "rounds": round_no}
        if all(votes[s] for s in seats):
            return {"converged": False, "week": week,
                    "reason": "infeasible",
                    "clash": clash_set(seats, slots, votes),
                    "rounds": round_no}
    undecided = sorted(s for s in seats if not votes[s])
    return {"converged": False, "week": week, "reason": "budget",
            "undecided": undecided, "rounds": budget}


def check_convergence(seats: list[str], slots: list[tuple[str, str]],
                        votes: dict[str, dict[str, str]]) -> str | None:
    for start, end in slots:
        key = f"{start}/{end}"
        if all(votes[s].get(key) == "yes" for s in seats):
            return key
    return None


def clash_set(seats: list[str], slots: list[tuple[str, str]],
                votes: dict[str, dict[str, str]]) -> dict:
    best, best_no = None, None
    for start, end in slots:
        key = f"{start}/{end}"
        no_votes = sorted(s for s in seats if votes[s].get(key) == "no")
        if best_no is None or len(no_votes) < len(best_no):
            best, best_no = key, no_votes
    return {"slot": best, "blocking_seats": best_no or []}
