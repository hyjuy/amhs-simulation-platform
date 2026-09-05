# Staged 2D AGV Scale Validation

## Principle

Functional verification begins with a deterministic 2D layout and two AGVs. Fleet scale increases only after the preceding stage passes its invariant, completion, and KPI gates. The same layout schema and telemetry contract later support 3D validation, but 3D is not a prerequisite for traffic-control logic.

## 2D model requirements

`layout.yaml` must define nodes, directed segments, intersections, zones, stations, charging resources, prohibited areas, segment length/speed limit, and reservation headway. The simulator must record every pose/state change, job assignment, reservation decision, segment entrance/exit, charge event, fault, and recovery with a fixed random seed.

Safety invariants for every stage:

- One vehicle occupies a mutually exclusive segment/reservation window at a time.
- A vehicle cannot enter an ungranted segment or prohibited area.
- Carrier ownership is unique from pickup through drop-off.
- Every active job reaches a terminal state with a reason.
- Deadlock is detected within the configured timeout and resolves by a deterministic recovery rule, or the run fails.

## Scale ladder

| Stage | Fleet | New capability under test | Mandatory workload |
|---|---:|---|---|
| S0 | 1 | Routing, movement, pickup/drop-off, charge, state events | One source-to-destination loop plus low battery case |
| S1 | 2 | Exclusive segment reservation and crossing right-of-way | Opposing traversal and simultaneous intersection arrival |
| S2 | 4 | Dispatcher assignment, queueing, reroute, multi-job execution | Shared destination and blocked segment |
| S3 | 8 | Merge congestion, priority jobs, charger contention | Mixed priority burst and constrained charging capacity |
| S4 | 16 | Bottleneck detection, clustering, candidate policy comparison | Sustained high demand across multiple zones |
| S5 | Target fleet | Long-duration resilience and policy rollout guards | Peak-load, fault/recovery, and workload-shift replay suite |

## Promotion gate

For every stage, run a deterministic smoke scenario and a seed matrix (minimum baseline/candidate replay set defined by the scenario owner). Promote only when:

- collisions, carrier loss, and unrecorded terminal jobs are zero;
- all intentional deadlock cases are detected and resolved within their configured timeout;
- snapshots reconcile with the event log at run end;
- the reference policy meets the stage-specific completion and latency target;
- results reproduce under identical seed/configuration;
- the MES board displays all active vehicles, jobs, and flagged bottlenecks from the same run.

Failure artifacts include `run_id`, layout/scenario/policy versions, seed, event-log slice, final snapshot, and a minimal reproduction command. This makes regressions actionable before adding more vehicles.

## Policy experiment sequence

At S4 and above, each candidate policy runs against the reference policy over identical scenario matrices. Analyze bottleneck clusters and KPI deltas, then allow only the safety-gated shadow/rollout process described in `analytics-feedback.md`. A candidate that wins at 16 vehicles does not automatically qualify for target fleet scale; it repeats the full gate at S5.
