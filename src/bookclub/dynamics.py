"""Dynamics handling: deadlines, late replies, scoped re-runs (R4).

Rounds tick the virtual clock with a per-round deadline. Replies past the
deadline are absorbed and flagged late, never dropped. Mind changes re-run
the affected week only: unchanged seats keep their locked votes and post
nothing new. Budget overrun persists an escalation naming undecided seats.
"""

from __future__ import annotations

from datetime import timedelta

from .channel import Channel
from .converge import DEFAULT_BUDGET, SEAT_PERSONAS, check_convergence, clash_set
from .members import MemberStore
from .personas import Persona, PersonaDriver
from .store import HistoryStore

DEFAULT_DEADLINE_ROUND = 2
DEFAULT_TICK = timedelta(days=1)


def run_dynamic_week(members: MemberStore, channel: Channel,
                     store: HistoryStore, week: int,
                     slots: list[tuple[str, str]],
                     personas: dict[str, Persona] | None = None,
                     budget: int = DEFAULT_BUDGET,
                     deadline: int = DEFAULT_DEADLINE_ROUND,
                     tick: timedelta = DEFAULT_TICK,
                     seed: int = 42) -> dict:
    seats = [m["member_id"] for m in members.roster()]
    if personas is None:
        personas = {s: SEAT_PERSONAS[i % len(SEAT_PERSONAS)]
                    for i, s in enumerate(seats)}
    drivers = {s: PersonaDriver(personas[s], seed) for s in seats}
    votes: dict[str, dict[str, str]] = {s: {} for s in seats}
    late: set[str] = set()

    for round_no in range(1, budget + 1):
        store.clock.tick(tick)
        store.append("round.open", "coordinator",
                     {"week": week, "round": round_no, "deadline": deadline,
                      "seats": seats})
        for seat in seats:
            action = drivers[seat].next_action(round_no)
            if action in ("reply", "change"):
                is_late = round_no > deadline
                for start, end in slots:
                    value = ("yes" if members.is_free(seat, start, end)
                             else "no")
                    channel.post(seat, "outcome", week,
                                 slot=f"{start}/{end}", value=value,
                                 late=is_late)
                    votes[seat][f"{start}/{end}"] = value
                if is_late:
                    late.add(seat)
        done = check_convergence(seats, slots, votes)
        if done is not None:
            return {"converged": True, "week": week, "slot": done,
                    "proof": {s: {"slot": done, "feasible": True}
                              for s in seats},
                    "rounds": round_no, "late": sorted(late)}
        if all(votes[s] for s in seats):
            return {"converged": False, "week": week,
                    "reason": "infeasible",
                    "clash": clash_set(seats, slots, votes),
                    "rounds": round_no, "late": sorted(late)}
    undecided = sorted(s for s in seats if not votes[s])
    store.append("round.escalated", "coordinator",
                 {"week": week, "reason": "budget", "undecided": undecided})
    return {"converged": False, "week": week, "reason": "budget",
            "undecided": undecided, "rounds": budget,
            "late": sorted(late)}


def read_votes(channel: Channel, week: int) -> dict[str, dict[str, str]]:
    """Latest outcome per seat and slot from the channel log."""
    votes: dict[str, dict[str, str]] = {}
    for post in channel.read(week=week):
        payload = post.get("payload", {})
        if payload.get("kind") != "outcome":
            continue
        votes.setdefault(post["actor"], {})[payload["slot"]] = payload["value"]
    return votes


def reconvene_week(members: MemberStore, channel: Channel, week: int,
                   slots: list[tuple[str, str]],
                   changed_seats: list[str]) -> dict:
    """Re-run one week after a mind change. Only changed seats re-post."""
    seats = [m["member_id"] for m in members.roster()]
    votes = read_votes(channel, week)
    for seat in seats:
        votes.setdefault(seat, {})
    reposted = []
    for seat in changed_seats:
        for start, end in slots:
            value = "yes" if members.is_free(seat, start, end) else "no"
            channel.post(seat, "outcome", week, slot=f"{start}/{end}",
                         value=value)
            votes[seat][f"{start}/{end}"] = value
        reposted.append(seat)
    done = check_convergence(seats, slots, votes)
    if done is not None:
        return {"converged": True, "week": week, "slot": done,
                "proof": {s: {"slot": done, "feasible": True} for s in seats},
                "reposted": reposted}
    if all(votes[s] for s in seats):
        return {"converged": False, "week": week, "reason": "infeasible",
                "clash": clash_set(seats, slots, votes),
                "reposted": reposted}
    return {"converged": False, "week": week, "reason": "budget",
            "undecided": sorted(s for s in seats if not votes[s]),
            "reposted": reposted}
