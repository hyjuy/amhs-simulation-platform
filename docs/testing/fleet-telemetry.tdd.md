# Fleet telemetry TDD evidence (2026-09-12)

## Scope and guarantees

Add a passive recorder and an offline exporter without changing Fleet routing,
dispatch, reservation or safety behavior. New data is written into unique run
directories; existing unrelated workspace changes are preserved.

| Guarantee | Test / evidence | RED | GREEN |
| --- | --- | --- | --- |
| Raw events flush and existing runs are protected | test_journal_is_flushed_and_never_overwrites_a_run | ModuleNotFoundError | PASS |
| Exact barrier durations and censored final states | test_exact_transitions_keep_barrier_wait_and_censor_open_state | ModuleNotFoundError | PASS |
| Clock reset, sequence gaps and absent sensors are explicit | test_clock_reset_and_missing_transition_are_not_silent | ModuleNotFoundError | PASS |
| Failed runs retain unfinished jobs | test_export_retains_failed_run_and_unfinished_jobs | ModuleNotFoundError | PASS |
| Six-vehicle command-line collection produces artifacts | test_six_robot_cli_generates_reviewable_data | ModuleNotFoundError | PASS |
| ROS wiring, source timestamps and malformed inputs | test_ros_subscriptions_preserve_clock_sensor_stamp_and_bad_input | Added during integration | PASS, ROS doubles |
| Export, re-summary and truncated journal recovery | test_cli_export_summary_and_truncated_journal_recovery | Added during integration | PASS |

RED checkpoint on active feat/agv-quarter-turn: 0de5bdd.
RED command: unittest discovery for test_fleet_telemetry.py, failed because
amhs_simulator.fleet_telemetry did not exist. The last two integration tests
were added after the initial implementation, not claimed as prior RED tests.

## Commands and results

Run from the repository root in WSL:

```bash
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator
python3 -m unittest discover -s ros2_ws/src/amhs_simulator/test -p 'test_fleet*.py'
python3 -m trace --count --missing --summary --coverdir artifacts/fleet-telemetry-validation-20260912/coverage --module unittest discover -s ros2_ws/src/amhs_simulator/test -p test_fleet_telemetry.py
```

- Fleet regression suite: 23 tests PASS, including the existing topology/seed matrix.
- Collector suite: 7 tests PASS.
- stdlib trace with --missing: fleet_telemetry 274 / 290 executable lines,
  94.5% line coverage. This is not branch coverage. The earlier trace invocation
  without --missing printed 100%; that is not used as coverage evidence.
- CLI six-robot hub run: 6/6 completed, harness PASS, 24 commands,
  120 transitions, 120 sampled states, no reported data-quality issues.
- State intervals: 114 rows; WAITING_ROUTE=54 robot-seconds. These are graph
  ticks, not measured physical travel times. Barrier time is zero in this
  scenario because all acknowledgements in a batch occur at the same tick.
- End-of-run idle intervals remain explicitly censored.

Artifacts:
- artifacts/fleet-telemetry-six-20260912-01/{manifest.json,events.jsonl,execution.json,state_intervals.csv,wait_samples.csv,summary.json}
- artifacts/fleet-telemetry-validation-20260912/coverage/

## Actual ROS/Gazebo transport

ROS 2 Lyrical is installed inside the existing amhs-fleet-review Docker
container at /opt/ros/lyrical. The initial host-only check was incomplete:
the Ubuntu host has no /opt/ros, and Docker Desktop had been stopped.
Docker Desktop and the existing review container were started; no ROS
reinstallation was needed.

With the container's existing two-AGV review world running:

```bash
source /opt/ros/lyrical/setup.bash
export PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator
python3 sim/gazebo/check_fleet_telemetry.py --output artifacts/my-gazebo-collection-check
```

The check starts only its own bridge and passive collector, resumes world
physics, then stops those child processes. It publishes no robot motion
commands. The existing Gazebo world remains running.

Observed in artifacts/fleet-telemetry-gazebo-20260912-01/check.json:
- PASS for actual sensor transport.
- /clock: 145 messages.
- /burger_1/odom and /burger_2/odom: 5 messages each.
- All six fleet-controller topics correctly listed as missing in this
  sensor-only run.
- physical_fleet_execution_verified=false; physical_safety_verified=false.

This proves real Gazebo-to-ROS-to-JSONL collection for two sensors, not a
six-robot physical fleet execution, collision monitor, or transport adapter.
A six-robot Gazebo rollout still requires that physical scene and measured
segment-follower/transfer integration. The full control collection was
verified in the six-robot graph run and ROS wiring tests.
