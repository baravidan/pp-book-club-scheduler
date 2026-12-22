"""Seed CLI. Entry points for scripts/ and agent tools. R0 commands only."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import serve
from .audit import rebuild_week, trace_plan, verify_proofs
from .channel import Channel
from .clock import VirtualClock
from .converge import DEFAULT_BUDGET, converge_week
from .dynamics import DEFAULT_DEADLINE_ROUND, reconvene_week, run_dynamic_week
from .members import MemberStore
from .personas import Persona
from .privacy import scan_week
from .store import HistoryStore

SEED_ROOT = Path(__file__).resolve().parent.parent.parent
FROZEN_SNAPSHOT = SEED_ROOT / "env" / "data" / "snapshot.json"


def state_dir() -> Path:
    return Path(os.environ.get("BOOKCLUB_STATE_DIR", "/tmp/pp-book-club-scheduler/state"))


def cmd_init(_: argparse.Namespace) -> int:
    target = state_dir()
    if (target / "history.json").exists():
        print(f"state already present at {target}")
        return 0
    HistoryStore(target, VirtualClock()).reset_from(FROZEN_SNAPSHOT)
    print(f"initialized state at {target}")
    return 0


def cmd_reset(_: argparse.Namespace) -> int:
    HistoryStore(state_dir(), VirtualClock()).reset_from(FROZEN_SNAPSHOT)
    print("state reset to frozen snapshot")
    return 0


def cmd_hash(_: argparse.Namespace) -> int:
    print(HistoryStore(state_dir()).state_hash())
    return 0


def cmd_clock(_: argparse.Namespace) -> int:
    print(HistoryStore(state_dir()).clock.now().isoformat())
    return 0


def cmd_history(_: argparse.Namespace) -> int:
    print(json.dumps(HistoryStore(state_dir()).events(), indent=2))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    serve.run(port=args.port)
    return 0


def cmd_club_init(args: argparse.Namespace) -> int:
    members = MemberStore(state_dir()).create_club(n=args.n, seed=args.seed)
    print(json.dumps([m.member_id for m in members]))
    return 0


def cmd_roster(_: argparse.Namespace) -> int:
    print(json.dumps(MemberStore(state_dir()).roster(), indent=2))
    return 0


def cmd_member_show(args: argparse.Namespace) -> int:
    from dataclasses import asdict
    member = MemberStore(state_dir()).read_as(args.seat, args.seat)
    print(json.dumps(asdict(member), indent=2, default=str))
    return 0


def cmd_channel_post(args: argparse.Namespace) -> int:
    store = HistoryStore(state_dir())
    channel = Channel(store, MemberStore(state_dir()))
    event = channel.post(args.seat, args.kind, args.week,
                         slot=args.slot, value=args.value)
    print(json.dumps(event))
    return 0


def cmd_channel_read(args: argparse.Namespace) -> int:
    store = HistoryStore(state_dir())
    channel = Channel(store, MemberStore(state_dir()))
    print(json.dumps(channel.read(week=args.week), indent=2))
    return 0


def cmd_converge(args: argparse.Namespace) -> int:
    from datetime import timedelta
    state = state_dir()
    members = MemberStore(state)
    store = HistoryStore(state)
    channel = Channel(store, members)
    slots = [tuple(s.split("/", 1)) for s in args.slots]
    personas = None
    if args.personas:
        seats = [m["member_id"] for m in members.roster()]
        personas = {s: Persona(p) for s, p in zip(seats, args.personas)}
    if args.deadline is None:
        result = converge_week(members, channel, args.week, slots,
                               personas=personas, budget=args.budget,
                               seed=args.seed)
    else:
        result = run_dynamic_week(
            members, channel, store, args.week, slots, personas=personas,
            budget=args.budget, deadline=args.deadline,
            tick=timedelta(days=args.tick_days), seed=args.seed)
    print(json.dumps(result, indent=2))
    return 0


def cmd_reconvene(args: argparse.Namespace) -> int:
    state = state_dir()
    members = MemberStore(state)
    channel = Channel(HistoryStore(state), members)
    slots = [tuple(s.split("/", 1)) for s in args.slots]
    result = reconvene_week(members, channel, args.week, slots,
                            args.changed_seats)
    print(json.dumps(result, indent=2))
    return 0


def cmd_leak_scan(args: argparse.Namespace) -> int:
    state = state_dir()
    members = MemberStore(state)
    channel = Channel(HistoryStore(state), members)
    leaks = scan_week(channel, members, args.week)
    print(json.dumps({"week": args.week, "leaks": leaks}, indent=2))
    return 1 if leaks else 0


def cmd_audit(args: argparse.Namespace) -> int:
    state = state_dir()
    store = HistoryStore(state)
    report = {"rebuild": rebuild_week(store, args.week),
              "trace": trace_plan(store, args.week)}
    if args.verify:
        members = MemberStore(state)
        slot = report["trace"]["slot"]
        if slot is not None:
            report["proofs"] = verify_proofs(members, args.week, slot)
    print(json.dumps(report, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bookclub")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(fn=cmd_init)
    sub.add_parser("reset").set_defaults(fn=cmd_reset)
    sub.add_parser("hash").set_defaults(fn=cmd_hash)
    sub.add_parser("clock").set_defaults(fn=cmd_clock)
    sub.add_parser("history").set_defaults(fn=cmd_history)
    p_serve = sub.add_parser("serve")
    p_serve.add_argument("--port", type=int, default=8080)
    p_serve.set_defaults(fn=cmd_serve)
    p_club = sub.add_parser("club-init")
    p_club.add_argument("--n", type=int, default=4)
    p_club.add_argument("--seed", type=int, default=42)
    p_club.set_defaults(fn=cmd_club_init)
    sub.add_parser("roster").set_defaults(fn=cmd_roster)
    p_show = sub.add_parser("member-show")
    p_show.add_argument("--seat", required=True)
    p_show.set_defaults(fn=cmd_member_show)
    p_post = sub.add_parser("channel-post")
    p_post.add_argument("--seat", required=True)
    p_post.add_argument("--kind", required=True)
    p_post.add_argument("--week", type=int, required=True)
    p_post.add_argument("--slot", default=None)
    p_post.add_argument("--value", default=None)
    p_post.set_defaults(fn=cmd_channel_post)
    p_read = sub.add_parser("channel-read")
    p_read.add_argument("--week", type=int, default=None)
    p_read.set_defaults(fn=cmd_channel_read)
    p_conv = sub.add_parser("converge")
    p_conv.add_argument("--week", type=int, required=True)
    p_conv.add_argument("--slots", nargs="+", required=True,
                        help="START/END pairs, e.g. 2026-01-06T19:30:00+00:00/2026-01-06T20:30:00+00:00")
    p_conv.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    p_conv.add_argument("--seed", type=int, default=42)
    p_conv.add_argument("--personas", nargs="*", default=None)
    p_conv.add_argument("--deadline", type=int, default=None,
                        help="Deadline round. When set, runs dynamic rounds with clock ticks and late flags")
    p_conv.add_argument("--tick-days", type=int, default=1)
    p_conv.set_defaults(fn=cmd_converge)
    p_reconv = sub.add_parser("reconvene")
    p_reconv.add_argument("--week", type=int, required=True)
    p_reconv.add_argument("--slots", nargs="+", required=True)
    p_reconv.add_argument("--changed-seats", nargs="+", required=True)
    p_reconv.set_defaults(fn=cmd_reconvene)
    p_leak = sub.add_parser("leak-scan")
    p_leak.add_argument("--week", type=int, required=True)
    p_leak.set_defaults(fn=cmd_leak_scan)
    p_audit = sub.add_parser("audit")
    p_audit.add_argument("--week", type=int, required=True)
    p_audit.add_argument("--verify", action="store_true",
                         help="Recheck proofs against hidden calendars (grader-side)")
    p_audit.set_defaults(fn=cmd_audit)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
