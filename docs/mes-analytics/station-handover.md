# Fixed-station handover integration

The timed `Handover` domain model records requested jobs, station waits and
completion events directly from its state transitions. It is the first job
lifecycle source connected to the validation harness. It does not subscribe to
ROS, command Gazebo motion or control physical robot arms.

## Execution contract

Import `Handover` from `amhs_simulator.station_cell`. The default transport device
identifiers are `burger_1` and `burger_2`; pass a tuple/list of distinct IDs to
configure another set. Register each job with `request(job_id, device_id,
time_s=...)`. The demand manifest in the harness Contract remains independently
supplied by the scenario owner, not reconstructed from these events.

For each job, execute the following sequence at loading, then unloading:

```python
control.dock(job_id, 'loading', stopped=True, time_s=1)
control.transfer(job_id, confirmed=True, time_s=2)
control.arm_clear(job_id, time_s=3)
control.depart(job_id, time_s=4)
```

Use explicit simulation seconds. Omitted times reuse the last time (initially
zero), rather than inventing elapsed motion time. Times must be finite,
nonnegative and nondecreasing. Calls at a later time advance the model clock even
when their requested transition is rejected. A docked device must have exact
boolean stopped/transfer confirmations. The caller is responsible for truthful
acknowledgements; calling `arm_clear` is the clearance acknowledgement.

A busy station raises ValueError but starts a wait on the first attempt. Retry
when the station is released; retries do not duplicate wait starts. Successful
docking closes the wait, including an observed zero wait for an immediately
available station. A device has one active job and each station one owner.
Transfer plus arm clearance are required before departure. Completion occurs at
unloading arm clearance, while device/station ownership remains until departure.

Call `close(time_s=contract.drain_end_s)`, then `control.evaluate(contract)` and
`write_artifact(path, result)`. Closure freezes mutations. The adapter verifies
the configured device count and rejects safety-monitor declarations because it
has no physical safety observers. The output therefore cannot qualify for fleet
promotion. Performance thresholds remain scenario-owner choices.

## Independent snapshot and replay

`Handover.snapshot()` copies the domain job/wait state without reading its event
ledger. `evaluate(contract, events, simulator_snapshot=...)` compares that captured
state against its derived final snapshot. A mismatch fails integrity; replay
preserves and rechecks the captured snapshot rather than trusting cached gates.
Older artifacts without a supplied snapshot keep their original behavior.
This is a domain-state reconciliation check, not authenticated evidence from
an independent physical sensor. Scene, pose and carrier ownership are not yet
part of this snapshot schema.

## Verified smoke run and scene limits

`artifacts/station-handover-20260907/run.json` records a run of two jobs:
completion 2/2, loading wait P95 5 seconds, integrity PASS. Overall result is
NOT_EVALUATED: safety observers and performance SLAs are absent. Reproduce the
ledger evaluation from the repository root:

```bash
env PYTHONPATH=ros2_ws/src/amhs_simulator python3 -m amhs_simulator.validation_harness artifacts/station-handover-20260907/run.json
```

The expected CLI exit code is 2. A state-machine test run is not simulator
physics validation.

`add_cell(root, layout)` replaces fleet markers in a generated SDF with two
static transport-device markers and two fixed arm markers. The legacy layout
has no loading/unloading mapping, so these are provisional positions beside the
first two starts, not operational station coordinates. The existing preview
command and world are unchanged. ROS/Gazebo acknowledgements, actual station
mapping, motion, physical safety observers and seed/scenario validation remain
next integration work.
