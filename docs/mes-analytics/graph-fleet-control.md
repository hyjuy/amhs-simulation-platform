# Graph-independent fleet control

The same controller accepts the legacy warehouse layout and new directed node/segment graphs. Vehicle names, node names, station locations and fleet size come from input. No legacy station naming or fixed two-vehicle assumption is used.

## Run and retain harness verification

From the repository root in Linux/WSL:

```bash
export PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator
mkdir -p artifacts/my-fleet-run
python3 -m amhs_simulator.fleet_validation data/scenarios/fleet-generic-smoke.json --output artifacts/my-fleet-run/run.json
python3 -m amhs_simulator.fleet_validation artifacts/my-fleet-run/run.json --replay --output artifacts/my-fleet-run/run.json
python3 -m amhs_simulator.validation_harness artifacts/my-fleet-run/run.json
```

The first command runs the production fleet controller against a separate discrete plant. The second recomputes the whole scenario and compares trajectories, events, metrics and independent final state. The third uses the existing event-ledger harness replay. Files are not overwritten with different evidence. Exit codes are 0 PASS, 1 FAIL/error and 2 NOT_EVALUATED.

The sample is an editable input, not a special controller mode. Replace its `layout`, `fleet` and `jobs` to use a different topology. The original `config/layouts/legacy-warehouse-ros1-v1.json` object can be used as `layout`; when `fleet` is omitted its embedded fleet entries are used.

## Input contract

| Field | Meaning |
| --- | --- |
| layout.nodes | Nonempty list of objects with distinct nonempty string `id`. IDs may contain spaces, Unicode, colons and arrows. |
| layout.segments | Directed objects with distinct `id`, `from`, `to`; add the reverse segment for bidirectional travel. Parallel edges are supported. |
| node x, y | Optional finite 2D coordinates; provide all nodes or none. Coincident coordinates must be one exclusive node. |
| segment length_m | Optional finite positive metric length. Planning counts logical move barriers, not metric distance or seconds. |
| capacity | Only exclusive capacity 1 is supported for nodes, segments and resources. Other values fail validation. |
| layout.resources | Optional distinct objects with `id` and capacity 1. Segment `resources` references these IDs for shared crossings, corridors, lifts or clearance zones. |
| fleet | Mapping from vehicle ID to distinct start node. |
| jobs | Distinct `id`, `pickup`, `dropoff`, integer `at_s` within the measurement window. Nodes need no hardcoded station role. |
| seed | Integer controlling plant acknowledgement order; the same input and seed must reproduce the same evidence. |
| measurement_end_s, drain_end_s | Integer horizons with 0 < measurement <= drain <= 10000. |
| service_s | Positive integer plant handover duration, default 1. |
| ack_timeout_s | Positive no-progress/acknowledgement timeout, default 30. Configure above expected movement and service duration. |
| max_steps, max_search | Positive search limits, defaults 128 logical barriers and 100000 expanded search states. |
| completion_target | Harness completion target, default 1. |
| min_throughput_per_hour | Harness minimum, default 0: functionality threshold, not a capacity claim. |
| max_job_p95_s, max_bottleneck_p95_s | Harness upper bounds, default drain horizon. Set operational SLAs explicitly for capacity studies. |

Undefined endpoints, duplicate IDs, self-loops, invalid numeric values and unsupported capacities fail before execution. Disconnected graphs are allowed; impossible jobs are recorded as requested/rejected so demand accounting is retained.

For coordinates, straight-line intersections and nodes lying on a segment become exclusive resources automatically. Vehicle footprints, curved swept paths, different floors and real obstacle clearance need explicit conflict-zone modelling or an appropriate robot adapter. Missing coordinates mean topology/resource safety only.

## Planning and execution

A move reserves its source, destination, undirected lane and declared conflict zones for the entire acknowledgement barrier. Other vehicles keep their occupied nodes. The next batch is not issued until every move in the current batch is acknowledged. This remains conservative when vehicles take different amounts of real time.

Fast prioritized reservations clear occupied high-degree junctions first. Conflict-based search handles priority failures, including an idle vehicle yielding into a side branch. Search is bounded. It optimizes logical route steps heuristically and does not promise global optimality.

| Planner status | Action |
| --- | --- |
| PASS | A complete resource-conflict-free plan is available. |
| UNREACHABLE | A directed goal cannot be reached with current closures/locks. |
| INFEASIBLE | A proven exclusive-node constraint is impossible, such as duplicate terminal goals or a completely occupied graph requiring movement. |
| SEARCH_LIMIT | No plan found within configured bounds; this is not proof of impossibility. |

Non-PASS returns no partial routes. A graph with every node occupied cannot rotate vehicles under the conservative source-and-destination barrier model. Additional empty nodes or a different explicitly verified motion model are required. Arbitrary graph input does not imply every requested traffic problem has a feasible solution or that bounded search will find every feasible solution.

Dispatch chooses a reachable idle vehicle by hop distance, then vehicle ID, while considering queued jobs in submission order. Loading/unloading vehicles are locked. Shared stations wait, and parked idle vehicles yield when needed. Edge closures can be changed at an acknowledgement boundary. Map changes in flight are rejected.

Arrival requires the matching command ID, vehicle, destination and exact `stopped=true`. Duplicate, wrong and late acknowledgements are rejected. Lost or late responses fault the controller and retain in-flight reservations. Handover requires exact cargo confirmation and arm clearance; elapsed time alone never completes a live job. A faulted fleet rejects subsequent demand with ledger events instead of losing requests. Fault recovery requires reconciling actual positions and cargo before starting a fresh controller/run; reservations are not silently released.

## Harness and reproducibility

`Fleet.snapshot()` is built from job state and waits independently of its event ledger. The existing harness reconciles this snapshot with requests, waits, completions and closure at the exact drain horizon. Its implementation and existing promotion API are unchanged.

The separate graph plant observes occupancy, movement-resource conflicts and simulated cargo ownership. The controller's no-progress watchdog supplies deadlock/stall incidents. Fault injection keys `drop_move_ack`, `lose_cargo` and `collision` must produce failing evidence. All graph-plant results explicitly carry `execution.scope=discrete_graph_simulation`.

Run the repeatability matrix:

```bash
PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator python3 -m unittest discover -s ros2_ws/src/amhs_simulator/test -p test_fleet_matrix.py
```

It covers ring/grid/hub x 2/4/8/16 vehicles x seeds 0/7/42, legacy 2/4/8/12 fleets, and a six-job shared station queue. Node names and arrival times vary by seed. Matrix results validate these workloads, not unrestricted warehouse capacity.

## ROS adapter

The adapter uses the same graph and fleet engine:

```bash
python3 -m amhs_simulator.fleet_runtime --scenario data/scenarios/fleet-generic-smoke.json --contract artifacts/my-fleet-run/live-contract.json --artifact artifacts/my-fleet-run/live-run.json --ros-args -p use_sim_time:=true
```

Create `live-contract.json` from the saved run's `contract` object, setting `safety_monitors` to an empty list. The layout hash, fleet size and demand IDs must match. Supply an existing positive simulation clock. The adapter requires `rclpy` and `std_msgs`; its output directory must already exist.

All topics use `std_msgs/String` JSON:

| Topic | Content |
| --- | --- |
| /amhs/fleet/input | `submit(job_id,pickup,dropoff)`, `arrive(command_id,vehicle_id,node_id,stopped)`, `transfer(job_id,cargo_confirmed,arm_clear)`, `block_edges(edge_ids)`; each includes `action`. |
| /amhs/fleet/commands | `action=move` plus command ID, vehicle, segment, source, target and issue time; or `action=stop` plus vehicle and reason. |
| /amhs/fleet/events | Harness ledger events. |
| /amhs/fleet/state | Positions, jobs, cargo, pending movement commands, controller status and closure. |
| /amhs/fleet/result | Accepted/rejected input and current independent job snapshot. |

The node emits stop commands on fault, closure and shutdown, including executor exceptions. A robot-specific segment follower must consume move/stop commands, enforce its local stop/watchdog, and publish measured arrival and transfer confirmations. This change provides the generic fleet command boundary; it does not implement that robot motion/perception adapter or commission physical docking/grasping.

External confirmations are marked `execution.scope=external_acknowledgements`. They cannot declare unimplemented physical safety monitors or produce a physical-safety PASS. Actual ROS/Gazebo transport and physical fleet execution need a running ROS environment; offline ROS wiring tests use a test double.

See [TDD evidence](../testing/generic-fleet.tdd.md).
