# Fleet telemetry collection

Use the controller for decisions, reservations and wait reasons; use Gazebo/ROS
for physical observations. Gazebo alone cannot explain a dispatch or barrier wait.

## Run now without ROS (Linux/WSL, repository root)

```bash
export PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator
python3 -m amhs_simulator.fleet_telemetry simulate data/scenarios/fleet-telemetry-six.json --output artifacts/my-six-robot-data
```

Use a NEW output directory for each run. The supplied six-robot shared-hub
scenario has six independent pickup/dropoff requests, seed 7 and two-tick
station service. It tests collection with the production Fleet controller.
Its graph has no physical coordinates: it is NOT a commissioned Gazebo map,
nor a replay of the historical six-robot warehouse start configuration.

For an existing versioned graph execution artifact:

```bash
python3 -m amhs_simulator.fleet_telemetry export artifacts/my-fleet-run/run.json --output artifacts/my-fleet-export
python3 -m amhs_simulator.fleet_telemetry summarize artifacts/my-fleet-export
```

simulate/export returns 1 for a failed validation run while preserving its data.
summarize rebuilds only derived files; it can recover complete JSONL records
before a truncated final line. Inspect data_quality_issues, missing_topics,
validation_status and censoring before using any numbers. A successful
collection command is not a safety or optimization approval.

## Files

| File | Contents |
| --- | --- |
| manifest.json | Run UUID, collector hash, capture scope, scenario/layout/demand, policy contract, expected topics, sensor mapping |
| events.jsonl | Flushed raw messages, global sequence, simulation receipt time, source time when provided, UTC receipt time, monotonic elapsed receipt time, clock epoch |
| state_intervals.csv | Exact transition-to-transition state durations with robot, job, command, reason and right-censoring flag |
| wait_samples.csv | Sampled waiting robots, pending command IDs, held resources, outgoing options and observed blockers |
| summary.json | State robot-seconds, topic counts, missing topics, sequence/reset issues and available harness results |
| execution.json | Offline only: original execution evidence, demand, metrics, final snapshot and replay data |

The controller publishes exact transition events but diagnostic snapshots are
sampled (currently 10 Hz in FleetRuntime, once per graph tick offline).
Intermediate occupancy between samples is not reconstructed. Raw transition,
command and job IDs remain available for joining. An outgoing blocker is an
occupancy observation, not proof of the chosen route or cause of a deadlock.
Barrier pending IDs identify the controller's synchronization dependency; this
does not prove that a dependent robot physically conflicts with every pending
robot.

State totals are robot-seconds, not total elapsed fleet time. LOADING/UNLOADING
include legitimate processing and confirmation time: do not count all of them
as avoidable congestion. Initial idle time before the first transition is
excluded. An active interval at recording stop or controller CLOSED is censored.
A missing transition causes the intervening unknown duration to be excluded.
Clock resets start separate epochs; cross-reset elapsed times are not combined.
Collector epochs follow received /clock messages, so queued messages around a
reset need review. Topic counts do not prove loss-free sensor delivery.

JSONL is flushed per message (process-crash recovery), not fsynced per message
(power-loss durability is not guaranteed). No database or model service is
required. Do not run two collectors against one directory.

## Passive ROS/Gazebo collection

Prerequisites: a sourced ROS installation with rclpy, std_msgs, nav_msgs,
rosgraph_msgs and rosidl_runtime_py; a Gazebo-to-ROS bridge for /clock and
odometry; and a running FleetRuntime with its robot-specific segment follower.
The existing station scene/bridge has burger_1 and burger_2 only; this collector
does not spawn or drive six physical robots.

Start the collector BEFORE submitting work, in the same ROS_DOMAIN_ID as
the controller/bridge. Pass the actual runtime scenario and contract files.
Keep safety_monitors empty in a FleetRuntime contract unless real monitors are
implemented (the runtime currently requires them empty).

Example for a physical scenario whose fleet IDs are one and two:

```bash
export PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator
export ROS_DOMAIN_ID=42
python3 -m amhs_simulator.fleet_telemetry record \
  --scenario artifacts/my-physical-run/scenario.json \
  --contract artifacts/my-physical-run/live-contract.json \
  --output artifacts/my-physical-run/telemetry \
  --odom one=/burger_1/odom --odom two=/burger_2/odom \
  --ros-args -p use_sim_time:=true
```

For six physical robots, provide six explicit fleet-ID-to-odometry-topic
mappings matching that scenario and the actual bridges. A mapping is supplied
by the operator; the collector cannot prove it refers to the same physical
vehicle. Omitting --odom records controller data only. Press Ctrl-C after
the controller closes and publishes its final state to close and summarize.

Subscriptions (the collector has NO command publisher):
- /amhs/fleet/input, commands, events, transitions, state, result: String JSON,
  reliable queue depth 1000 (matches the runtime default reliable publishers).
- /clock and explicitly mapped nav_msgs/Odometry: sensor-data QoS.
- No positive clock observed: simulation receipt time remains null.
- Odometry header stamp is preserved separately from clock-at-receipt.
- Malformed JSON is retained as raw plus decode_error, not silently discarded.

For complete typed sensor replay alongside the analysis journal, the native
ROS bag recorder can also be used. Enumerate the actual bridged topics:

```bash
ros2 bag record --use-sim-time -o artifacts/my-physical-run/bag \
  /clock /amhs/fleet/input /amhs/fleet/commands /amhs/fleet/events \
  /amhs/fleet/transitions /amhs/fleet/state /amhs/fleet/result \
  /burger_1/odom /burger_2/odom
```

Official references:
- [Gazebo ROS integration](https://gazebosim.org/docs/rotary/ros2_integration/)
- [rosbag2 simulation-time recording](https://github.com/ros2/rosbag2)
- [ROS recording QoS](https://docs.ros.org/en/ros2_documentation/lyrical/How-To-Guides/Overriding-QoS-Policies-For-Recording-And-Playback.html)

## What remains unobserved

This increment records existing production evidence, not invented signals.
No physical move-start/arrival event is inferred from an odometry sample.
Command issue, accepted/rejected arrival input, and physical pose/twist are
different observations. Input confirmations are claims until a measured
robot adapter supplies them.

Current producers do not expose all route candidates/dispatch scores,
planner wall time, explicit per-resource request/deny events, or separate
cargo-confirmed and arm-clear timestamps. Existing job events, joint transfer
inputs and resource snapshots are captured; finer instrumentation belongs in
those producers. Contacts, true world pose, battery and manipulator signals
can be bagged when actual bridges/monitors exist; this journal currently
adds typed physical subscriptions only for odometry.

Raw ROS captures always remain scope=ros_observation and
physical_safety_verified=false. Offline captures explicitly remain
scope=discrete_graph_simulation. Neither is silently promoted to physical
validation. Changing dispatch or motion control is outside this collection
increment.

## Verification

See [collection test evidence](../testing/fleet-telemetry.tdd.md).

## Existing installed environment (verified 2026-09-12)

This workspace uses ROS 2 Lyrical inside the Docker container
`amhs-fleet-review`, mounted at `/workspaces/amhs-simulation-platform`.
The host Ubuntu `/opt/ros` path alone is not an installation check.

After Docker Desktop is running, use `docker start amhs-fleet-review` if the
container is stopped, then enter it with `docker exec -it amhs-fleet-review bash`.
Inside the container:

```bash
cd /workspaces/amhs-simulation-platform
source /opt/ros/lyrical/setup.bash
export PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator
python3 sim/gazebo/check_fleet_telemetry.py --output artifacts/my-gazebo-sensor-check
```

This existing world contains two physical robots. The check bridges their
odometry and the world clock, starts the recorder, resumes world physics,
and verifies at least five messages from each stream. It does not send
motion commands or pretend fleet-controller topics are present.
See `artifacts/fleet-telemetry-gazebo-20260912-01/check.json` for the verified
run. A new output directory is required on every invocation.

## Six physical robot capture

The isolated pickup capture now connects FleetRuntime commands to six measured
odometry followers and records /amhs/fleet/observations alongside controller topics.
The passive collector itself still does not drive robots.

Inside the installed container, from the repository root:

```bash
source /opt/ros/lyrical/setup.bash
export PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator
python3 sim/gazebo/run_six_fleet_capture.py --output artifacts/my-six-physical-capture
```

See [six-robot capture evidence](../testing/six-fleet-capture.tdd.md) for measured
arrival errors, state durations, repeat instructions and limitations. Six pickup
legs passed; cargo transfer, full transport and bottleneck reduction remain unverified.