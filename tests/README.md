# Tests

Seed tests check the product from outside `src/`. They are hidden from the model under test: pipelines never copy `tests/` into the model's workdir or image, and use these tests to grade its work. They must be deterministic and fail when behavior breaks.

The product's own tests live in `src/`, in the stack's usual layout. They are part of the product, so the model under test sees and can run them.

| Folder | What it holds | Run it |
| --- | --- | --- |
| `unit/` | Seed-level unit tests, kept outside the product | `scripts/test unit` |
| `e2e/` | The end-to-end suite for the whole product | `scripts/test e2e` |

`scripts/test` with no argument runs everything. The suite grows with each release: tests land in the same diff as the code they test, so the tests at a release's commit are that release's tests. Use your stack's test runner (pytest, jest, go test and so on) and have `scripts/test` call it for each folder. Have it also run the product's own tests in `src/`, so one command checks everything.

Every suite follows the same rules:

- Start from `scripts/reset`; never depend on state another suite left behind.
- Run offline, with no network or real accounts. Use the simulators in `env/simulators/`, if any, for outside systems, including their faults.
- Give the same result on every run. Fix random seeds and control the clock.
- Cover every acceptance criterion with at least one test.
- Labeled answers and reference solutions live here, never in `env/` or `src/`, which the model can see.
