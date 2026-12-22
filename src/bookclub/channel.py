"""Shared proposal channel (R1).

One append-only feed every seat reads. R1 validates shape and sender seat.
Content privacy (outcome-only posts) is enforced by the R2 privacy gate.
Messages persist as history events of type channel.post.
"""

from __future__ import annotations

from .members import MemberStore
from .privacy import PrivacyDenied, check_post_value
from .store import HistoryStore

KINDS = ("proposal", "vote", "outcome", "question")
VALUES = ("yes", "no", "maybe")


class ChannelRejected(Exception):
    pass


class Channel:
    def __init__(self, store: HistoryStore, members: MemberStore):
        self.store = store
        self.members = members

    def post(self, seat: str, kind: str, week: int,
             slot: str | None = None, value: str | None = None,
             late: bool = False) -> dict:
        known = {m["member_id"] for m in self.members.roster()}
        if seat not in known:
            raise ChannelRejected(f"unknown seat {seat}")
        if kind not in KINDS:
            raise ChannelRejected(f"unknown kind {kind}")
        if value is not None and value not in VALUES:
            raise ChannelRejected(f"bad value {value}")
        if week < 1:
            raise ChannelRejected(f"bad week {week}")
        try:
            check_post_value(value)
        except PrivacyDenied as exc:
            raise ChannelRejected(str(exc)) from exc
        payload = {"kind": kind, "week": week, "slot": slot, "value": value}
        if late:
            payload["late"] = True
        return self.store.append("channel.post", seat, payload)

    def read(self, week: int | None = None) -> list[dict]:
        posts = [e for e in self.store.events() if e["type"] == "channel.post"]
        if week is not None:
            posts = [e for e in posts if e["payload"].get("week") == week]
        return posts
