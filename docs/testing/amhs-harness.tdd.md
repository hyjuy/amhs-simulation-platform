# AMHS harness TDD evidence

Source: the user requested Astra implementation of the first harness increment
from the conversation design. No external plan file or embedded commands were
used. The `tdd-workflow` skill supplied the RED/GREEN and coverage procedure.

## Journeys and evidence

As a PM, I need complete job accounting and explicit unset-SLA results so that a
12-AGV experiment cannot be approved from a misleading completion ratio. As a
developer, I need deterministic event replay and invalid-telemetry diagnostics.
As a reviewer, I need paired policy comparisons under identical conditions.

| Guarantee | Test coverage in `test_validation_harness.py` | Type | Result |
|---|---|---|---|
| Failures, cancellation, rejection and unfinished jobs remain in the denominator; 99% boundary and empty cohort are explicit | unsuccessful jobs, exact 99%, empty cohort | Unit | PASS |
| Cohort, drain and throughput use the documented distinct windows | half-open cohort test | Unit | PASS |
| Unset SLAs and censored latency cannot implicitly pass | success metrics, open wait, unsuccessful jobs | Unit | PASS |
| Missing requests and malformed/reordered/duplicate events fail integrity | manifest, invalid telemetry, bad transitions | Unit | PASS |
| Slow low-volume resources are not diluted by pooled wait percentiles | rare slow resource | Unit | PASS |
| Safety incidents fail and missing observer declarations remain unevaluated | safety incidents and missing monitors | Unit | PASS |
| Policy comparisons reject different conditions, invalid and censored data | both comparison tests | Integration | PASS |
| Artifacts replay identically, preserve failures and refuse different existing contents | artifact, nonfinite telemetry, schema/cache tests | Integration | PASS |
| Real CLI process returns JSON and exit codes 0/1/2; invalid file returns 1 | CLI tests | CLI E2E | PASS |

## RED and GREEN

Runner detection: this is an existing pure-Python `unittest` package, not a Node
project. No package-manager installation or ROS process was needed.

PowerShell environment and RED command:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPATH='ros2_ws/src/amhs_simulator'
python -m unittest discover -s ros2_ws/src/amhs_simulator/test -p test_validation_harness.py -v
```

Before the production module existed, the new test imported its intended public
API and failed with `ModuleNotFoundError: No module named
'amhs_simulator.validation_harness'`. This was the intended missing-feature RED
signal, not a missing third-party dependency. The tests were checkpointed in
commit `d711325` on `feat/agv-quarter-turn`.

After implementation, the same command ran 14 tests in 0.528 seconds: `OK`.
Additional review cases expanded harness coverage to 21 tests without production
changes. Combined with the six existing simulator tests, all 27 tests passed.

The GREEN checkpoint commit was attempted using both Windows and WSL Git but
failed with `error: insufficient permission for adding an object to repository
database .git/objects` and `error: Error building trees`. Production changes remain
in the worktree/index. No repository permission repair, destructive reset or
unrelated file commit was performed. The RED/GREEN evidence is preserved here.

## Coverage

Neither available Python interpreter had `coverage` installed. The Python
standard-library `trace` runner measured line coverage without adding a dependency:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPATH='ros2_ws/src/amhs_simulator'
python -m trace --count --summary --missing --coverdir artifacts/harness-coverage --ignore-dir 'C:/Users/hyjuy/AppData/Local/Programs/Python/Python312' --module unittest discover -s ros2_ws/src/amhs_simulator/test -v
```

Observed: `Ran 27 tests in 2.613s`, `OK`;
`216  95%  amhs_simulator.validation_harness` in the line coverage summary.
Reports were generated under `artifacts/harness-coverage/`. The host-specific
`--ignore-dir` excludes its Python standard library; adjust it on other machines.
Branch coverage was not measured. Child-process CLI internals are not counted by
the parent trace, although the CLI tests check their observable output and status.

## Limits and next integration

The passing tests verify synthetic event accounting, not actual 12-AGV capacity,
physical safety, production output, or simulator determinism. Safety coverage
depends on truthful adapter declarations; the snapshot is derived from the same
ledger. Existing fleet-stage promotion, real simulator adapters, production
metrics, multi-seed orchestration and all-request deadline compliance remain
outside this increment. See `docs/mes-analytics/validation-harness.md` for the
contract, conservative censoring rules and runnable example.
