"""Product HTTP server: health, channel view, dashboard, audit (R4)."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import views
from .audit import rebuild_week, trace_plan
from .channel import Channel, ChannelRejected
from .dynamics import run_dynamic_week
from .members import MemberStore
from .store import HistoryStore

VERSION = "r4"

DEFAULT_SLOTS = ("2026-01-06T19:30:00+00:00/2026-01-06T20:30:00+00:00\n"
                 "2026-01-08T19:30:00+00:00/2026-01-08T20:30:00+00:00")


def state_dir() -> Path:
    return Path(os.environ.get("BOOKCLUB_STATE_DIR",
                               "/tmp/pp-book-club-scheduler/state"))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - stdlib name
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/healthz":
            self._send_json({"status": "ok", "version": VERSION})
        elif url.path == "/":
            self._send_html(views.index())
        elif url.path == "/channel":
            week = _opt_int(query, "week")
            store = HistoryStore(state_dir())
            members = MemberStore(state_dir())
            channel = Channel(store, members)
            posts = channel.read(week=week)
            seats = [m["member_id"] for m in members.roster()]
            self._send_html(views.channel_view(posts, week, seats))
        elif url.path == "/dashboard":
            week = _req_int(query, "week", 9)
            members = MemberStore(state_dir())
            outcome = _latest_outcome(week)
            self._send_html(views.dashboard(members.roster(), week,
                                            outcome, DEFAULT_SLOTS))
        elif url.path == "/audit":
            week = _req_int(query, "week", 9)
            store = HistoryStore(state_dir())
            self._send_html(views.audit_view(rebuild_week(store, week),
                                             trace_plan(store, week)))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self) -> None:  # noqa: N802 - stdlib name
        url = urlparse(self.path)
        query = parse_qs(url.query)
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode())
        if url.path == "/channel":
            week = int(_first(form, "week", "9"))
            store = HistoryStore(state_dir())
            members = MemberStore(state_dir())
            channel = Channel(store, members)
            try:
                channel.post(_first(form, "seat", ""), _first(form, "kind",
                             "outcome"), week,
                             slot=_first(form, "slot") or None,
                             value=_first(form, "value") or None)
            except ChannelRejected as exc:
                posts = channel.read(week=week)
                seats = [m["member_id"] for m in members.roster()]
                self._send_html(views.channel_view(posts, week, seats,
                                                   error=str(exc)),
                                status=400)
                return
            self._redirect(f"/channel?week={week}")
        elif url.path == "/dashboard/run":
            week = _req_int(query, "week", 9)
            members = MemberStore(state_dir())
            store = HistoryStore(state_dir())
            channel = Channel(store, members)
            try:
                slots = [tuple(line.split("/", 1))
                         for line in _first(form, "slots", "").split()
                         if "/" in line]
                if not slots:
                    raise ValueError("at least one START/END slot is required")
                run_dynamic_week(
                    members, channel, store, week, slots,
                    budget=int(_first(form, "budget", "5")),
                    deadline=int(_first(form, "deadline", "2")))
            except ValueError as exc:
                self._send_html(views.dashboard(
                    members.roster(), week, _latest_outcome(week),
                    _first(form, "slots", DEFAULT_SLOTS), error=str(exc)),
                    status=400)
                return
            self._redirect(f"/dashboard?week={week}")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args: object) -> None:
        pass

    def _send_html(self, body: str, status: int = 200) -> None:
        raw = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_json(self, body: dict) -> None:
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _redirect(self, where: str) -> None:
        self.send_response(303)
        self.send_header("Location", where)
        self.end_headers()


def _first(form: dict, key: str, default: str = "") -> str:
    values = form.get(key, [default])
    return values[0] if values else default


def _opt_int(query: dict, key: str) -> int | None:
    return int(query[key][0]) if key in query else None


def _req_int(query: dict, key: str, default: int) -> int:
    try:
        return int(query.get(key, [default])[0])
    except ValueError:
        return default


def _latest_outcome(week: int) -> dict | None:
    rebuilt = rebuild_week(HistoryStore(state_dir()), week)
    if not rebuilt["rounds"] and not rebuilt["votes"]:
        return None
    return rebuilt["outcome"]


def make_server(host: str = "127.0.0.1", port: int = 8080) -> HTTPServer:
    return HTTPServer((host, port), Handler)


def run(host: str = "127.0.0.1", port: int = 8080) -> None:
    make_server(host, port).serve_forever()
