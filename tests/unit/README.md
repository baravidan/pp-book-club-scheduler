# Unit tests

Fast, hermetic, stdlib `unittest`. Run with `scripts/test unit`.

| File | Covers |
| --- | --- |
| `test_clock.py` | Virtual clock epoch, forward-only ticks, dict round trip (NFR-05) |
| `test_store.py` | Append sequencing, replay exactness, hash determinism, frozen reset (FR-13, NFR-05) |
| `test_members.py` | Roster privacy, own-seat reads, cross-seat denial, count bounds (FR-01) |
| `test_personas.py` | Reply timing per profile plus determinism (FR-12) |
| `test_channel.py` | Post validation, week filtering, bad-shape rejection (FR-01) |
| `test_converge.py` | Feasible convergence with proof, infeasible clash sets, silent and budget escalation (FR-02) |
| `test_privacy.py` | Reason denial at post time, clean traces, planted-leak detection (FR-07) |
| `test_dynamics.py` | Clock ticks, late absorption and flags, persisted escalation, changed-only re-posts (FR-05) |
| `test_audit.py` | Rebuild exactness, escalation rebuild, trace seq links, proof verification (FR-13) |
