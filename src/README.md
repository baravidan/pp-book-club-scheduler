# Product code

Stdlib-only Python. Humans or Muse write this directory; it is visible to the model under test.

| Path | What it is |
| --- | --- |
| `bookclub/clock.py` | Virtual clock (R0) |
| `bookclub/store.py` | Append-only history store with replay and hashing (R0) |
| `bookclub/serve.py` | Health endpoint (R0) |
| `bookclub/__main__.py` | CLI used by `scripts/` and agent tools (R0) |
| `bookclub/members.py` | Seat-scoped member state and club generator (R1) |
| `bookclub/personas.py` | Scripted reply behavior profiles (R1) |
| `bookclub/channel.py` | Shared proposal channel with validation (R1) |
| `bookclub/converge.py` | Coordinator rounds with proofs and escalation (R2) |
| `bookclub/privacy.py` | Post gate plus channel leak scanner (R2) |
| `bookclub/dynamics.py` | Deadlines, late absorption, scoped re-runs, persisted escalation (R4) |
| `bookclub/audit.py` | Week rebuild from history, vote tracing, proof rechecks (R4) |
| `bookclub/views.py` | Channel, dashboard, and audit pages (R4) |

Run from the seed root with `PYTHONPATH=src`, e.g. `PYTHONPATH=src python3 -m bookclub hash`.
