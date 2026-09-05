# Delivery plan

## Phase 1 — deterministic 2D validation

Validate a two-AGV layout with single-capacity segment reservations. A scenario
may advance from 2 to 4, 8, then 16 vehicles only after collision, carrier-loss,
deadlock, and reproducibility gates pass.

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
