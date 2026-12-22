"""Web UI pages: channel view plus organizer dashboard (R4).

Plain HTML forms, no scripts, fully deterministic. Every write path calls
the same product functions as the CLI, so the privacy gate and validation
apply equally. Host, food, and approval screens arrive with their releases.
"""

from __future__ import annotations

import html

STYLE = ("<style>body{font-family:sans-serif;max-width:60em;margin:2em auto}"
         "table{border-collapse:collapse}td,th{border:1px solid #999;"
         "padding:.3em .6em;text-align:left}.late{color:#955}.err{color:#a00}"
         "</style>")


def page(title: str, body: str) -> str:
    return (f"<!doctype html><html><head><meta charset=utf-8><title>{title}"
            f"</title>{STYLE}</head><body><h1>{title}</h1>{body}"
            f"<hr><p><a href=/>home</a> | <a href=/channel>channel</a> | "
            f"<a href=/dashboard>dashboard</a></p></body></html>")


def index() -> str:
    return page("Book Club Scheduler", "<ul><li><a href=/channel>Channel</a>"
                ": read and post proposals, votes, and outcomes</li>"
                "<li><a href=/dashboard>Organizer dashboard</a>: run rounds, "
                "see the plan or escalation, open audits</li></ul>")


def channel_view(posts: list[dict], week: int | None,
                 seats: list[str], error: str | None = None) -> str:
    rows = "".join(
        f"<tr><td>{p['seq']}</td><td>{html.escape(p['actor'])}</td>"
        f"<td>{html.escape(str(p['payload'].get('kind')))}</td>"
        f"<td>{html.escape(str(p['payload'].get('slot')))}</td>"
        f"<td>{html.escape(str(p['payload'].get('value')))}</td>"
        f"<td>{'late' if p['payload'].get('late') else ''}</td></tr>"
        for p in posts)
    err = f"<p class=err>{html.escape(error)}</p>" if error else ""
    week_q = f"?week={week}" if week is not None else ""
    seat_opts = "".join(f"<option>{s}</option>" for s in seats)
    return page(f"Channel{f' week {week}' if week else ''}",
                f"{err}<table><tr><th>seq</th><th>seat</th><th>kind</th>"
                f"<th>slot</th><th>value</th><th></th></tr>{rows}</table>"
                f"<h2>Post</h2><form method=post action=/channel{week_q}>"
                f"<p>seat <select name=seat>{seat_opts}</select> "
                f"kind <select name=kind><option>outcome</option>"
                f"<option>proposal</option><option>vote</option>"
                f"<option>question</option></select></p>"
                f"<p>week <input name=week size=4 "
                f"value={week or 9}> "
                f"slot <input name=slot size=40></p>"
                f"<p>value <select name=value><option value=>--</option>"
                f"<option>yes</option><option>no</option>"
                f"<option>maybe</option></select> "
                f"<input type=submit value=Post></p></form>")


def dashboard(roster: list[dict], week: int, outcome: dict | None,
              slots_text: str, error: str | None = None) -> str:
    names = ", ".join(f"{m['member_id']} ({html.escape(m['name'])})"
                      for m in roster)
    err = f"<p class=err>{html.escape(error)}</p>" if error else ""
    if outcome is None:
        result = "<p>No rounds run for this week yet.</p>"
    elif outcome.get("converged"):
        result = (f"<p>Converged: <b>{html.escape(outcome['slot'])}</b> "
                  f"in {outcome['rounds']} rounds.</p>")
    elif outcome.get("reason") == "infeasible":
        clash = outcome["clash"]
        result = (f"<p>Infeasible. Closest slot "
                  f"{html.escape(str(clash['slot']))} blocked by "
                  f"{html.escape(', '.join(clash['blocking_seats']))}.</p>")
    else:
        undecided = ", ".join(outcome.get("undecided", []))
        result = (f"<p>Escalated after {outcome['rounds']} rounds. "
                  f"Undecided: <b>{html.escape(undecided)}</b>.</p>")
    return page(f"Dashboard week {week}",
                f"{err}<p>Members: {names}</p>{result}"
                f"<h2>Run rounds</h2><form method=post "
                f"action=/dashboard/run?week={week}>"
                f"<p>slots, one START/END per line<br><textarea name=slots "
                f"rows=3 cols=80>{html.escape(slots_text)}</textarea></p>"
                f"<p>deadline round <input name=deadline size=3 value=2> "
                f"budget <input name=budget size=3 value=5> "
                f"<input type=submit value='Run rounds'></p></form>"
                f"<p><a href=/audit?week={week}>Audit week {week}</a> | "
                f"<a href=/channel?week={week}>Channel week {week}</a></p>")


def audit_view(rebuilt: dict, trace: dict) -> str:
    week = rebuilt["week"]
    vote_rows = "".join(
        f"<tr><td>{html.escape(seat)}</td>"
        f"<td>{html.escape(str(votes))}</td></tr>"
        for seat, votes in sorted(rebuilt["votes"].items()))
    line_rows = "".join(
        f"<tr><td>{html.escape(line['seat'])}</td>"
        f"<td>{html.escape(str(line['vote']))}</td>"
        f"<td>{line['seq']}</td>"
        f"<td>{'late' if line.get('late') else ''}</td></tr>"
        for line in trace["lines"])
    outcome = html.escape(str(rebuilt["outcome"]))
    return page(f"Audit week {week}",
                f"<h2>Outcome</h2><p>{outcome}</p>"
                f"<h2>Rounds</h2><p>{len(rebuilt['rounds'])} rounds run.</p>"
                f"<h2>Votes</h2><table><tr><th>seat</th><th>votes</th></tr>"
                f"{vote_rows}</table><h2>Plan trace</h2>"
                f"<p>slot {html.escape(str(trace['slot']))}</p>"
                f"<table><tr><th>seat</th><th>vote</th><th>seq</th>"
                f"<th></th></tr>{line_rows}</table>")
