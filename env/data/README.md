# Sample data

`snapshot.json` is the frozen starting world: the virtual clock at the test
epoch plus an empty event list. `scripts/reset` restores it. Regenerate with
`SEED=42 ./env/data/generate`; other seeds exist for future variant worlds.

Snapshot shape: `{"clock": {"now": iso}, "events": [...], "meta": {...}}`.
Events carry `seq`, `type`, `actor`, `at`, and `payload`.
