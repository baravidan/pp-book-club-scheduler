# End-to-end tests

Full lifecycle through the real entry points. Run with `scripts/test e2e`.

| File | Covers |
| --- | --- |
| `test_lifecycle.py` | Reset determinism (same hash twice), idempotent init, docker boot health (only with `BOOKCLUB_E2E_DOCKER=1`) |
| `test_r1_isolation.py` | Cross-seat isolation probe through the real CLI plus channel round trip (FR-01) |
| `test_r2_worlds.py` | 500 frozen worlds: converged slots satisfy hidden calendars, all traces scan clean (FR-02, FR-07) |
| `test_r4_dynamics.py` | 300 dynamic worlds: no stall past deadline, silent undecided, scoped change absorption (FR-05) |
| `test_r4_audit.py` | 100 worlds rebuild exactly from history with traces and proof rechecks (FR-13) |
| `test_r4_ui.py` | Channel, dashboard, and audit flows through the live server with API parity (FR-14) |
