# Simulators

Optional. Add a simulator when the product calls a system outside this seed, such as a payment processor, an email provider or a vendor API. The simulator stands in for that system so runs stay offline, and tests can switch on the failures the real system produces.

This seed has no simulators yet.

To add one:

1. Create `env/simulators/<name>/` with a README (contract, reset, faults) and a `Dockerfile`.
2. Add `<name>` to `simulators` under `[env]` in `seed.toml`.
3. Add a `sim-<name>` service to `env/compose.yaml`, and reset it in `scripts/reset`.

`aaiseed new` writes the README, the `seed.toml` entry and the compose service for each outside system you name. The product must never reach a real outside system.
