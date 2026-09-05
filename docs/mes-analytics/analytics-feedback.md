# Telemetry, Bottleneck Analysis, and Safe Policy Feedback

## Telemetry event envelope

All producers emit immutable events. The bridge validates them, adds ingestion metadata, persists the raw event, then builds dashboard projections and analytics features.

```json
{
  "event_id": "uuid",
  "event_type": "vehicle.segment_entered",
  "schema_version": 1,
  "run_id": "run-2026-09-03-001",
  "sequence": 1042,
  "occurred_at": "2026-09-03T10:15:04.123Z",
  "simulation_time_s": 183.4,
  "producer": "amhs_traffic_control",
  "correlation_id": "job-184",
  "causation_id": "reservation-908",
  "entity": {"type": "vehicle", "id": "agv-02"},
  "payload": {},
  "ingested_at": "2026-09-03T10:15:04.200Z"
}
```

Required event types:

| Family | Examples | Minimum payload |
|---|---|---|
| Vehicle | `vehicle.state_changed`, `vehicle.pose_updated`, `vehicle.segment_entered`, `vehicle.battery_changed`, `vehicle.faulted` | vehicle ID, old/new state or pose, battery, load/job when applicable |
| Job | `job.created`, `job.assigned`, `job.delayed`, `job.completed`, `job.failed` | job ID, carrier, source/destination, priority, assigned vehicle, reason |
| Traffic | `reservation.requested`, `reservation.granted`, `reservation.denied`, `segment.entered`, `segment.exited`, `deadlock.detected` | segment/route ID, vehicle ID, requested/granted time window, denial reason |
| Resource | `resource.queue_changed`, `resource.state_changed`, `charger.session_started` | resource ID, state, queue/WIP/capacity |
| Policy | `policy.candidate_generated`, `policy.validation_completed`, `policy.shadow_evaluated`, `policy.deployed`, `policy.rolled_back` | version, scope, KPI comparison, gate outcome, actor |

The raw store is append-only and partitioned by `run_id` and event date. Derived state is rebuildable from it. Events must not contain credentials or uncontrolled free-text personal data.

## Feature windows and bottleneck score

Compute features per segment, zone, vehicle cohort, resource, and 1/5/15-minute simulation windows. Required features are occupancy ratio, reservation queue depth, reservation denial rate, mean/P95 wait, traversal duration, blocked/starved time, reroute count, utilization, job lateness, and throughput.

For each candidate resource `r`, calculate a normalized bottleneck score:

```text
score(r) = 0.30 * occupancy(r)
         + 0.25 * normalized_P95_wait(r)
         + 0.20 * normalized_queue(r)
         + 0.15 * reservation_denial_rate(r)
         + 0.10 * downstream_lateness_contribution(r)
```

Weights are configuration, versioned with the analysis run, and must be calibrated against scenario outcomes. A resource is flagged when its score exceeds the threshold for three consecutive windows or contributes materially to a missed job due time.

## Clustered-control analysis

The goal is to identify recurrent congestion patterns, not to issue autonomous motion commands.

1. Build a feature vector for each time-window and zone: demand, queue, occupancy, wait distribution, vehicle density, route overlap, charger pressure, job-priority mix, and active policy version.
2. Standardize per layout and use HDBSCAN/DBSCAN for initially unknown cluster counts. Label clusters from evidence: merge contention, saturated corridor, destination starvation, charge contention, priority inversion, or anomalous behavior.
3. Compare cluster incidence and KPIs across baseline and candidate policy versions, controlling for layout, fleet size, workload, and random seed.
4. Generate constrained candidate parameter changes only: dispatcher weights, urgency thresholds, congestion edge penalties, reservation headway, zone admission limit, and charging threshold.
5. Record the recommendation with affected scope, expected KPI delta, confidence interval where available, evidence windows, and a policy version.

Do not train or deploy a policy from a single scenario. Use deterministic replay sets across every fleet-size stage plus held-out workload seeds.

## Feedback loop and safety gates

```text
Telemetry → raw event store → feature windows → bottleneck/cluster analysis
          → constrained candidate policy → replay validation → shadow mode
          → approved progressive rollout → live monitoring → retain or rollback
```

| Gate | Required evidence | Reject / rollback condition |
|---|---|---|
| Schema and bounds | Valid version; parameters within configured safe bounds | Missing fields, out-of-bound headway/priority/limit |
| Deterministic replay | Same seeds reproduce baseline and candidate results | Non-deterministic result beyond tolerance |
| 2D validation suite | All mandatory fleet stages pass collision, loss, completion, and deadlock criteria | Any safety invariant failure |
| KPI comparison | Candidate meets predeclared improvement target without unacceptable P95 regression | Throughput/CT improvement is not statistically or practically meaningful |
| Shadow mode | Candidate decision is computed but not applied; divergence is explained | Unsafe route/reservation decision, excessive divergence, stale data |
| Progressive rollout | Scope starts with a bounded zone/fleet subset and a named owner | Alert threshold or safety/KPI guardrail breached |

Only the policy engine can activate a version, and activation requires an approval record. Traffic collision avoidance, segment exclusivity, emergency stop, and physical/operational limits remain hard rules outside the learned policy.

### Rollback protocol

1. Automatically mark deployment `PAUSED` on hard-safety alert, stale critical telemetry, collision/near-collision signal, unresolvable deadlock, or guardrail breach.
2. Restore the last approved policy version and retain current reservations unless the traffic controller’s own safety action supersedes them.
3. Emit `policy.rolled_back` with the triggering evidence, notify the MES board, and open an investigation alert.
4. Freeze promotion of that candidate until replay and root-cause review are complete.

## KPIs and decision guardrails

The baseline compares equal layout, workload, fleet size, duration, and seed set. Required KPIs are completed transports/hour, mean/P95 cycle time, on-time completion, P95 reservation wait, vehicle utilization, energy/charge interruptions, reroute rate, and bottleneck-score area-under-curve.

Initial guardrails: zero collisions, zero carrier loss, zero unresolved deadlocks; no increase in P95 cycle time or missed due-date rate; and a predeclared positive threshold for the KPI being optimized. Exact threshold values are scenario configuration, not hard-coded model assumptions.
