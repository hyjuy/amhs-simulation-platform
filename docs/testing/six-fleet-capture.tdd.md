# Six-robot physical pickup capture (2026-09-12)

## Scope and result

Six physical Burger models in the legacy warehouse, graph FleetRuntime,
measured odometry segment follower, and passive telemetry are connected.
The pickup-only run passed: artifacts/six-fleet-capture-20260912-03/check.json.
All six robots reached their pickup and stopped by simulation time 15.39 s
(first request published at 1.01 s). Independent Gazebo world-pose errors
were 0.0251130963141712–0.02799103880926552 m, below the 0.05 m check.

This is NOT a complete transport or bottleneck-reduction benchmark.
The jobs intentionally remain loading, with no fabricated cargo/arm confirmation.
execution.json therefore fails the complete-job contract; collection summary
reports NOT_EVALUATED for full validation. Physical safety is not verified.

## Repeat inside the installed ROS container

```bash
source /opt/ros/lyrical/setup.bash
export PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator
python3 sim/gazebo/run_six_fleet_capture.py --output artifacts/my-six-physical-capture
```

Run from /workspaces/amhs-simulation-platform inside amhs-fleet-review.
Use a new output directory. The script creates a separate Gazebo partition and
ROS_DOMAIN_ID=84; reserve that domain for this experiment. It starts Gazebo paused,
waits for ROS connections, then resumes physics. The existing review world stays
separate. Startup and execution have a 300-second wall deadline.

The generated world retains the warehouse and wheel physics, uses a 0.005 s
physics step, and omits LiDAR/IMU sensors and rendering systems. Six parallel
0.5 m pickup legs use 0.08–0.13 m/s speed limits. The existing batch controller
dispatches the first request immediately and the other five after its arrival;
this is six-robot execution, not a simultaneous six-command launch.

## Evidence collected

- 42 exact state transitions, 302 state snapshots, 12 input/results, 12 commands.
- 18 follower observations: six movement starts, six stopped arrivals, six run-closure stops.
- Each odometry stream has 888 or 889 messages; clock has 11284.
- No expected topic missing and no detected sequence/clock/transition quality issue.
- MOVING: 36.875 robot-seconds; WAITING_BARRIER: 3.51 robot-seconds.
- LOADING: 94.225 robot-seconds, censored at closure; this is intentional external
  confirmation waiting, not evidence of avoidable congestion.
- Dispatch waits remain in raw controller events; they are not included in the
  robot WAITING_ROUTE total. Topic counts do not prove loss-free delivery.

Follower observations retain vehicle_id, command_id, segment_id and source time
inside payload. Odometry is calibrated against the known stationary spawn;
the separate world-pose check protects against accepting wheel odometry alone.
Arrival requires fresh odometry, <=0.025 m target error, measured linear speed
<=0.01 m/s, angular speed <=0.03 rad/s, and >=0.2 s of settled source timestamps.
Stale odometry, clock regression, invalid commands and cross-track error latch stop.
Normal run_closed/shutdown stop observations currently also use kind=motion_fault;
exclude these reasons when counting actual faults.

## Tests and failures retained

- RED: test_segment_follower.py failed on missing module; checkpoint bd87dff.
- GREEN: 6 follower tests, 23 existing fleet tests, 3 station-cell tests passed.
- stdlib trace --count --missing: follower 170/187 executable lines (90.9%);
  station_scene 47/54 (87.0%). ROS wiring mocks are unit tests, not transport evidence.
- Real ROS/Gazebo transport and final world pose are checked in capture -03.
- capture -01 failed on stale odometry with the default 0.001 s physics step.
  It also exposed invalid-context publication during SIGINT cleanup.
- capture -02 failed because startup consumed the measurement window.
- The follower and FleetRuntime now retain the ROS context until stop publication
  finishes; Gazebo starts paused until ROS endpoints are connected.
- Failed runs remain preserved; no failed result was converted into a pass.

## Remaining work

Connect measured cargo pickup/dropoff and arm-clear confirmation, then implement
intersection/merge/shared-station scenarios and compare policies under matched
demand, seed, physics and observation settings. This milestone supplies the
movement/arrival/barrier data needed for that work, without claiming an optimization.
