"""Week audit: rebuild from history, trace lines to votes (R4).

Any past week rebuilds exactly from the event log alone: rounds, votes,
outcome, and escalations. Every plan line traces to the vote events behind
it with sequence numbers. Proofs recheck against hidden calendars, which
only graders hold. Dispatch to approval tracing activates in R5.
"""

from __future__ import annotations

from .converge import check_convergence, clash_set
from .members import MemberStore
from .store import HistoryStore


def rebuild_week(store: HistoryStore, week: int) -> dict:
    events = store.events()
    rounds = [e for e in events
              if e["type"] == "round.open" and e["payload"].get("week") == week]
    escalations = [e for e in events
                   if e["type"] == "round.escalated"
                   and e["payload"].get("week") == week]
    votes: dict[str, dict[str, str]] = {}
    for post in events:
        if post["type"] != "channel.post":
            continue
        payload = post.get("payload", {})
        if payload.get("week") != week or payload.get("kind") != "outcome":
            continue
        votes.setdefault(post["actor"], {})[payload["slot"]] = payload["value"]
    seats = sorted(votes)
    if rounds:
        seats = sorted(rounds[0]["payload"].get("seats", seats))
    for seat in seats:
        votes.setdefault(seat, {})
    slots = _slots_in_order(events, week)
    outcome: dict
    done = check_convergence(seats, slots, votes) if seats else None
    if done is not None:
        outcome = {"converged": True, "slot": done}
    elif seats and all(votes[s] for s in seats):
        outcome = {"converged": False, "reason": "infeasible",
                   "clash": clash_set(seats, slots, votes)}
    else:
        outcome = {"converged": False, "reason": "budget",
                   "escalations": [e["payload"] for e in escalations]}
    return {"week": week,
            "rounds": [{"round": e["payload"]["round"],
                        "at": e["at"]} for e in rounds],
            "votes": votes, "outcome": outcome}


def trace_plan(store: HistoryStore, week: int) -> dict:
    """Trace every plan line to its vote events with sequence numbers."""
    rebuilt = rebuild_week(store, week)
    outcome = rebuilt["outcome"]
    slot = outcome.get("slot") or outcome.get("clash", {}).get("slot")
    lines = []
    for post in store.events():
        if post["type"] != "channel.post":
            continue
        payload = post.get("payload", {})
        if payload.get("week") != week or payload.get("slot") != slot:
            continue
        lines.append({"seat": post["actor"], "vote": payload["value"],
                      "seq": post["seq"],
                      "late": bool(payload.get("late"))})
    return {"week": week, "slot": slot, "lines": lines}


def verify_proofs(members: MemberStore, week: int, slot: str) -> dict:
    """Recheck a converged slot against hidden calendars. Grader-side."""
    start, end = slot.split("/", 1)
    return {"week": week, "slot": slot,
            "proof_ok": {m["member_id"]: members.is_free(m["member_id"],
                                                         start, end)
                         for m in members.roster()}}


def _slots_in_order(events: list[dict], week: int) -> list[tuple[str, str]]:
    seen: list[str] = []
    for post in events:
        if post["type"] != "channel.post":
            continue
        payload = post.get("payload", {})
        if payload.get("week") != week or payload.get("kind") != "outcome":
            continue
        if payload["slot"] not in seen:
            seen.append(payload["slot"])
    return [tuple(s.split("/", 1)) for s in seen]
