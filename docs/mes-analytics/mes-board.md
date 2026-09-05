# MES Board: Requirements and Data Model

## Purpose and boundaries

The MES board is the operational source of truth for fleet visibility, transport execution, congestion, and policy status. It must visualize every AGV/OHT and relevant facility resource, but it does not dispatch a vehicle itself. Commands go through the fleet and traffic-control services, which enforce safety independently of the board.

The board receives a read model over REST for initial state and WebSocket for incremental updates. ROS 2 messages are normalized by `amhs_mes_bridge`; browsers never consume DDS directly.

## Primary views

| View | Operator questions answered | Required display |
|---|---|---|
| Fleet map | Where is each robot and what is it doing? | 2D layout, live pose, direction, state, loaded carrier, assigned job, battery, current/next segment |
| Fleet table | Which robots require attention? | Filterable robot rows, stale telemetry indicator, fault, route ETA, utilization, last event time |
| Transport jobs | Which lots are late or blocked? | Queue/active/completed/cancelled jobs, source/destination, priority, due time, assignee, delay reason |
| Traffic heatmap | Where is flow constrained? | Segment occupancy, reservation queue, wait time, utilization, bottleneck score and trend |
| Resources | Are stations, ports, stockers, and chargers limiting throughput? | WIP, queue depth, service state, blocked/starved time, charger capacity |
| Policy control | Which control policy is active and why? | Policy version, scope, validation evidence, shadow comparison, rollout percentage, rollback action/audit |
| Event timeline | What caused an issue? | Correlated, time-ordered telemetry, reservations, assignments, faults, and policy decisions |

## Interaction requirements

- Selecting a vehicle, job, segment, or resource opens a correlation panel for its related events and current dependencies.
- The map supports filters by fleet, state, job priority, fault severity, zone, and data freshness.
- Operators can acknowledge alerts, pause/resume an authorized simulation run, and request a policy rollback. Direct motion, reservation override, and manual position mutation are excluded from the initial scope.
- Every displayed timestamp carries the simulation/run clock and its ingestion time. A display becomes **stale** when no heartbeat arrives within the configured freshness threshold.
- Historical run replay must use the same read-model schema as the live dashboard.

## Operational states

`VehicleState`: `IDLE`, `DISPATCHED`, `ROUTING`, `WAITING_RESERVATION`, `MOVING`, `LOADING`, `UNLOADING`, `CHARGING`, `FAULTED`, `OFFLINE`, `EMERGENCY_STOP`.

`TransportJobState`: `QUEUED`, `ASSIGNED`, `PICKUP_IN_PROGRESS`, `IN_TRANSIT`, `DROPOFF_IN_PROGRESS`, `COMPLETED`, `CANCELLED`, `FAILED`.

`SegmentState`: `AVAILABLE`, `RESERVED`, `OCCUPIED`, `BLOCKED`, `MAINTENANCE`.

## Canonical read model

Identifiers are immutable strings and all records include `run_id`, making simulation and later live-fleet data separable.

| Entity | Essential fields |
|---|---|
| `simulation_run` | `run_id`, `layout_id`, `scenario_id`, `seed`, `clock`, `status`, `policy_version`, `started_at`, `ended_at` |
| `vehicle` | `vehicle_id`, `fleet_id`, `kind`, `state`, `pose`, `battery_pct`, `load_id`, `job_id`, `route_id`, `current_segment_id`, `next_segment_id`, `fault_code`, `last_telemetry_at` |
| `transport_job` | `job_id`, `carrier_id`, `source_resource_id`, `destination_resource_id`, `priority`, `due_at`, `state`, `assigned_vehicle_id`, `created_at`, `completed_at`, `delay_reason` |
| `rail_segment` | `segment_id`, `from_node_id`, `to_node_id`, `zone_id`, `length_m`, `speed_limit_mps`, `state`, `occupied_vehicle_id`, `reservation_queue_depth`, `utilization_5m`, `mean_wait_s_5m` |
| `resource` | `resource_id`, `kind`, `zone_id`, `state`, `capacity`, `wip_count`, `queue_depth`, `blocked_seconds`, `starved_seconds` |
| `policy_deployment` | `deployment_id`, `policy_version`, `scope`, `mode`, `status`, `baseline_version`, `rollout_pct`, `decision_reason`, `approved_by`, `created_at` |
| `alert` | `alert_id`, `severity`, `type`, `entity_type`, `entity_id`, `correlation_id`, `opened_at`, `acknowledged_at`, `resolved_at`, `summary` |

`pose` is `{x_m, y_m, heading_rad}` for the 2D baseline. The schema can add `z_m` later without altering consumers that use x/y.

## API and stream contract

Initial APIs: `GET /runs/{runId}/fleet`, `GET /runs/{runId}/jobs`, `GET /runs/{runId}/segments`, `GET /runs/{runId}/resources`, `GET /runs/{runId}/alerts`, and `GET /runs/{runId}/timeline?correlation_id=`.

WebSocket topic shape: `runs.{run_id}.{entity_type}`. Messages carry an event envelope (defined in `analytics-feedback.md`); consumers apply strictly increasing `sequence` values per run. On a sequence gap or reconnect, the board fetches a snapshot before resuming incremental events.

## Acceptance criteria for the first board

- A 2D run with two AGVs shows positions and state transitions within one simulated event or one second of wall-clock streaming latency.
- Every vehicle and active job is represented exactly once in a current snapshot.
- Selecting a delayed job reveals its assigned vehicle, route/segment waits, and related correlation events.
- Segment heatmap values reconcile with telemetry-derived occupancy and queue metrics.
- Policy version and rollout state are visible for every run; rollback requests are auditable.
