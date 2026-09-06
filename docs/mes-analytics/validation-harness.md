# AMHS validation harness: first increment

The pure-Python module `amhs_simulator.validation_harness` evaluates a recorded
run against an explicit contract. It supports the target of 12 AGVs and a job
completion ratio of at least 0.99. Throughput and latency SLAs remain configurable;
an unset SLA produces `NOT_EVALUATED`, never an implicit pass.

`FleetValidationPlan.advance_after_replay(path)` connects a recorded run to the
fleet ladder by recalculating its harness result before advancing. The default
2/4/8/16 ladder remains unchanged; the 2/4/6/8/10/12 experiment matrix can be
configured explicitly. Connecting that matrix to real simulator events remains
follow-up work. A passing synthetic event fixture is not evidence that 12
physical or simulated vehicles meet the target.

## Input contract

`Contract` requires scenario, layout, demand and policy version identifiers,
integer seed, fleet size, three times in simulation seconds, and the authoritative
`expected_job_ids` for requests scheduled inside the measurement window. Maintain
these identifiers as immutable references to the actual scenario/configuration.
The manifest must come from the demand generator, not be reconstructed from the
observed request log: otherwise a lost request can disappear from the denominator.

The window is `[measurement_start_s, measurement_end_s)`. Follow this cohort
through `drain_end_s`, inclusive. Warmup requests and requests exactly at the
measurement end are outside the completion cohort. They may remain in the event
ledger, and successful warmup-job completions inside the measurement window count
towards transport throughput.

`Event(event_id, time_s, kind, job_id=None, resource_id=None)` supports:

- `requested`: emit before any acceptance/rejection decision, including jobs
  subsequently rejected or cancelled.
- `completed`, `failed`, `cancelled`, `rejected`: mutually exclusive terminal
  outcomes after a request. Only `completed` is successful.
- `wait_started`, `wait_ended`: paired per live job and resource. End all open
  waits before recording a job terminal event.
- `collision`, `carrier_loss`, `deadlock`: observed safety incidents.
- `run_closed`: exactly one final event at `drain_end_s`.

Events must be in nondecreasing simulation-time order, with unique event IDs.
For equal times, causal order in the list is authoritative. Negative/nonfinite
times, terminal-before-request, duplicate requests/terminals, broken wait pairs,
unexpected cohort membership and missing/incorrect closure fail integrity.
All times, IDs and numeric contract fields are validated before KPI acceptance.

Declare active safety observers using
`safety_monitors=('collision', 'carrier_loss', 'deadlock')`. An omitted observer
prevents a safety pass; an observed incident fails even when its monitor was not
declared. These declarations are supplied by the adapter. The harness itself
does not detect physical collisions, lost carriers or deadlocks.

## Metrics and gates

| Metric | Definition and acceptance |
|---|---|
| Completion rate | Successful cohort completions by drain horizon / all cohort requests. Failed, cancelled, rejected and unfinished jobs stay in the denominator. Empty cohort is not evaluated. Default target is 0.99. |
| Transport throughput | All successful completions in the measurement window / measurement hours. Drain completions do not increase throughput. Configured minimum is inclusive. |
| Completed-job mean/P95 | Successful cohort completion time minus request time. P95 uses nearest rank. Configured maximum is inclusive. |
| Bottleneck P95 | Calculate wait P95 separately for each resource, then take the largest. A busy fast resource cannot dilute a rare slow resource. Per-resource counts, mean and P95 are also retained. |
| Safety | Zero collision, carrier-loss and deadlock events, with all required observers declared. |
| Integrity | Event accounting and request-manifest reconciliation must succeed. Invalid input is never scored as a successful KPI run. |

Completed-job latency is descriptive when any cohort job does not complete.
The job-P95 gate then returns `NOT_EVALUATED`; the bottleneck gate also refuses
censored cohort data or open waits. Missing wait samples do not imply zero wait.
This is deliberately conservative: a 99/100 completion result can pass the
completion gate while still lacking evidence for the overall latency acceptance.
Deadline compliance for all requests, including unsuccessful requests, is not
implemented in this increment.

Overall status is `FAIL` when any gate fails; otherwise `NOT_EVALUATED` when any
gate is not evaluated; only all passing gates produce `PASS`. All three
performance SLAs are required for an overall pass. No throughput, job-P95 or
bottleneck-P95 acceptance number has been chosen on the user's behalf.

## Minimal use and replay

Set `PYTHONPATH=ros2_ws/src/amhs_simulator` from the repository root. For example,
the following small synthetic fixture exercises accounting, not fleet capacity:

```python
from amhs_simulator.validation_harness import Contract, Event, evaluate, write_artifact

configuration = Contract(
    scenario_id='accounting-example', layout_version='example-layout-v1',
    demand_version='example-demand-v1', policy_version='reference-v1',
    seed=7, fleet_size=12, measurement_start_s=0,
    measurement_end_s=60, drain_end_s=90, expected_job_ids=('job-1',),
    safety_monitors=('collision', 'carrier_loss', 'deadlock'),
)
events = [
    Event('1', 0, 'requested', 'job-1'),
    Event('2', 1, 'wait_started', 'job-1', 'crossing-1'),
    Event('3', 3, 'wait_ended', 'job-1', 'crossing-1'),
    Event('4', 20, 'completed', 'job-1'),
    Event('5', 90, 'run_closed'),
]
result = evaluate(configuration, events)
write_artifact('example-run.json', result)
```

```text
python -m amhs_simulator.validation_harness example-run.json
```

The CLI writes the recalculated result as JSON to stdout. Exit codes are `0` for
`PASS`, `1` for `FAIL` or an invalid/unreadable artifact, and `2` for
`NOT_EVALUATED`. The example returns `2` because performance SLAs are unset.

`write_artifact` stores the complete contract, input event ledger, derived final
job/wait snapshot, errors, metrics and gates using deterministic JSON. Rewriting
identical content is harmless; different existing content raises
`FileExistsError`. Nonfinite timestamps from invalid telemetry are preserved as
explicit JSON markers so the failure can be replayed. `replay(path)` recalculates
from contract/events and ignores stored KPI verdicts.

This is event-ledger replay, not a rerun of the simulator. The final snapshot is
derived from those same events. An optional `simulator_snapshot` argument captures
adapter state independently and fails integrity on disagreement; artifacts retain
it for replay. The [station handover adapter](station-handover.md) supplies this
domain-state snapshot. Physical simulator snapshots, scenario payload capture, real run invocation,
multi-seed orchestration, peak/fault load generation and ROS/Gazebo connections
remain follow-up work.

## Fleet-stage integration

After recording a run for the current fleet with all performance SLAs configured,
use its artifact to request the next stage:

```python
from amhs_simulator.validation_plan import FleetValidationPlan

plan = FleetValidationPlan()  # Default stages: (2, 4, 8, 16)
next_fleet_size = plan.advance_after_replay('two-agv-run.json')

# Optional experiment matrix; starts at two AGVs as well.
experiment = FleetValidationPlan(stages=(2, 4, 6, 8, 10, 12))
```

`advance_after_replay` calls `replay`, ignoring cached verdicts and recalculating
from the artifact's contract and event ledger. It raises `ValueError` if the
artifact fleet differs from `current_fleet_size` or the recalculated status is
`FAIL` or `NOT_EVALUATED`. File, parsing and other replay exceptions propagate.
Every rejected or unreadable artifact leaves the current stage unchanged. A
matching `PASS` advances once and returns the next fleet size; at the final
stage it returns `None` and leaves the fleet unchanged. An artifact used to
advance cannot be reused at the next stage because its fleet no longer matches.

The existing `advance_after_pass()` remains caller-managed: it advances without
reading evidence, and the caller is responsible for checking acceptance first.

This integration enforces the harness accounting, declared safety and KPI gates
for one recorded run. Full [scale promotion](2d-scale-validation.md#promotion-gate)
still requires real simulator adapters, independent snapshot reconciliation,
reproducibility across the required seed/scenario matrix, deadlock recovery
checks and MES visibility. The API does not establish those conditions or certify
fleet capacity.

## Baseline comparison

`compare_runs(reference, candidate)` requires identical contracts except policy
version: fleet, seed, layout, demand, measurement/drain windows, manifest, observers
and thresholds must match. Integrity, safety and completion must pass in both
runs, and latency data must be uncensored. Otherwise comparison is not evaluated.

It returns candidate-minus-reference deltas for available metrics. Comparison
`PASS` means the pair is comparable, not that the policy improved or is approved.
Lower latency deltas are better; higher throughput deltas are better. No
cross-fleet improvement claim or automatic policy promotion is made.
