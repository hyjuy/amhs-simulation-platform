# Fleet replay promotion TDD evidence

Source: the request to continue the next delivery-plan step using sub-agents.
This increment connects the existing event harness to FleetValidationPlan;
it does not complete the full scale-promotion gate.

## Journeys and guarantees

| Behavior | Test in test_validation_promotion.py | Result |
| --- | --- | --- |
| Replay passing current-fleet evidence through default and explicit 12-AGV ladders; retain terminal stage | passing_replays_follow_default_and_custom_stages | PASS |
| Keep the stage on safety/integrity failure or missing SLA/observers | failed_or_incomplete_gates_leave_fleet_unchanged | PASS |
| Reject wrong-fleet evidence and previous-stage reuse | wrong_fleet_and_reused_previous_stage_evidence_are_rejected | PASS |
| Ignore cached verdicts and evaluate source events | cached_verdicts_cannot_override_replayed_evidence | PASS |
| Keep the stage for missing, malformed or unsupported-schema artifacts | unreadable_or_invalid_artifacts_leave_fleet_unchanged | PASS |

These integration tests use real Contract/Event evaluation and temporary artifact
files. Existing unit and subprocess CLI tests are included in the combined run.
A separate sub-agent reviewed the implementation and documentation and found no
correctness issues within this single-run gate scope.

## RED and GREEN

Run from the repository root in WSL (Python 3.14.4):

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ros2_ws/src/amhs_simulator python3 -m unittest discover -s ros2_ws/src/amhs_simulator/test -p test_validation_promotion.py -v
```

RED: 5 tests, 14 subtest errors, all from the missing `advance_after_replay`
method. Fixture verdict assertions passed before the missing API was called.
Checkpoint: `53b74a3` on `feat/agv-quarter-turn`.
GREEN: the same target passed all 5 tests after the 15-line method addition.
The combined validation target passed all 29 tests, including legacy plan
behavior and harness CLI subprocess checks.

## Coverage and checks

No coverage dependency was installed; standard-library trace was used:

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ros2_ws/src/amhs_simulator python3 -m trace --count --summary --missing --coverdir artifacts/promotion-coverage --ignore-dir /usr/lib --module unittest discover -s ros2_ws/src/amhs_simulator/test -p 'test_validation*.py' -v
```

Observed: `Ran 29 tests in 0.417s`, `OK`. Line coverage: validation_plan 96.7%
(30 executable lines), validation_harness 95.4% (216 executable lines).
Branch coverage and subprocess coverage were not measured. Scoped
`git diff --check` passed. No ROS interface or container changes were made.

## Remaining work

Artifact contracts and declared observers remain caller-supplied; replay does
not authenticate their origin. The legacy advance_after_pass API remains
caller-managed. Real simulator adapters, independent snapshots, seed/scenario
reproducibility, deadlock recovery and MES visibility remain required for full
scale acceptance. Synthetic fixtures do not establish physical safety or
12-AGV capacity. See ../architecture/delivery-plan.md for the next integration.
