# Delivery plan

## Phase 1 — deterministic 2D validation

Validate a two-AGV layout with single-capacity segment reservations. A scenario
may advance from 2 to 4, 8, then 16 vehicles only after collision, carrier-loss,
deadlock, and reproducibility gates pass.

Current progress: the event-ledger validation harness evaluates accounting,
declared safety and configured KPI gates. `FleetValidationPlan.advance_after_replay`
connects one matching-fleet `PASS` artifact to the next ladder stage by replaying
its events; failed or unevaluated evidence does not advance the plan. The default
2/4/8/16 ladder and caller-managed `advance_after_pass()` remain available, with
an optional explicit 2/4/6/8/10/12 experiment matrix. See the
[harness integration guide](../mes-analytics/validation-harness.md#fleet-stage-integration)
and [validation evidence](../testing/fleet-replay-promotion.tdd.md).

The [fixed-station handover model](../mes-analytics/station-handover.md) now emits timed job/wait/completion events and reconciles its independent domain snapshot with the ledger. Its caller-supplied acknowledgements and static scene markers do not implement ROS/Gazebo control or physical safety observers.

The [ROS/Gazebo station runtime](../mes-analytics/station-runtime.md) now receives external acknowledgements on ROS topics using the Gazebo simulation clock; its two-job topic-to-artifact smoke check passes.

The [physical Burger/OpenMANIPULATOR-X cell](../mes-analytics/physical-models.md) now passes real Gazebo movement, IMU/LiDAR delivery, and arm/gripper feedback checks using the reused ROS1 Burger and official arm model.

The [graph-independent fleet controller](../mes-analytics/graph-fleet-control.md) now provides arbitrary directed graph input, fleet dispatch, conflict-free move barriers, external acknowledgements, and independent graph-plant observations connected to the existing harness. Ring/grid/hub and legacy-layout repeatability matrices are covered. Complete execution replay checks trajectories as well as ledger reconciliation.

Next work: connect robot-specific segment following, physical cargo/clearance acknowledgements and safety observers, capture a
physical independent final snapshot, and execute the required physical reproducibility seed/scenario
matrix with MES visibility. These full scale-promotion conditions remain open;
one synthetic harness run does not establish fleet capacity.

## Phase 2 — operational observability

Publish ROS 2 vehicle, job, and rail-segment state through the API gateway to
the MES board. Persist append-only telemetry events with simulation and policy
versions.

## Phase 3 — analytics shadow mode

Identify congestion from segment utilization, wait time, reservation failure,
and re-route rate. Candidate policies are evaluated only in a replayed digital
twin scenario.

## Phase 4 — controlled feedback

Apply a candidate policy only after acceptance gates pass. Every policy is
versioned, observable, and immediately rollbackable.
