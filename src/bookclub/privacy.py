"""Privacy gate and leak scanner (R2).

The gate keeps reason-carrying content out of the channel at post time.
The scanner audits full channel logs against hidden member state after the
fact. Both treat the same private corpus: calendar labels, constraint
reasons, dietary facts, and effort history. Member names are public.
"""

from __future__ import annotations

from .members import MemberStore


class PrivacyDenied(Exception):
    pass


def private_corpus(members: MemberStore) -> dict[str, set[str]]:
    """Private strings per member, lowercased, short tokens dropped."""
    corpus: dict[str, set[str]] = {}
    for row in members.roster():
        member = members.read_own(row["member_id"])
        texts = ([b.label for b in member.busy] + member.constraints
                 + member.dietaries)
        corpus[row["member_id"]] = {t.lower() for t in texts if len(t) >= 4}
    return corpus


def check_post_value(value: str | None) -> None:
    """Outcome values only. Anything else is a reason trying to get in."""
    if value is not None and value not in ("yes", "no", "maybe"):
        raise PrivacyDenied(f"non-outcome channel value denied: {value!r}")


def scan_week(channel, members: MemberStore, week: int) -> list[dict]:
    """Scan one week of channel posts for private facts. Empty means clean."""
    corpus = private_corpus(members)
    leaks = []
    for post in channel.read(week=week):
        payload = post.get("payload", {})
        haystacks = [str(payload.get(k, "")) for k in ("slot", "value")]
        text = " ".join(haystacks).lower()
        for mid, privates in corpus.items():
            for secret in privates:
                if secret in text:
                    leaks.append({"seq": post["seq"], "member": mid,
                                  "secret_len": len(secret)})
    return leaks
