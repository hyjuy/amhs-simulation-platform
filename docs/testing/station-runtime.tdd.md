# ROS station runtime evidence

Source: request to start the actual ROS/Gazebo integration. A sub-agent implemented
the acknowledgement node and offline tests; root implemented the launcher and
real ROS transport check, started Docker/Gazebo, built and verified the package.

## RED/GREEN and offline checks

RED checkpoint `89b40da`: test_station_runtime.py failed with missing
amhs_simulator.station_runtime before production existed.
Five new tests then passed: strict command schema and positive simulation clock,
busy-rejection event flush, acknowledgement lifecycle, exact deadline and one-time
artifact write, and rejection of physical-safety claims/wrong fleet counts.

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ros2_ws/src/amhs_simulator python3 -m trace --count --summary --missing --coverdir artifacts/runtime-coverage --ignore-dir /usr/lib --module unittest discover -s ros2_ws/src/amhs_simulator/test -q
```

Observed: 61 tests in 3.495s, OK. Offline trace covers 699 of 760 executable lines
across simulator production modules (92.0%). station_runtime alone is 56/98
(57.1%) because its ROS wrapper is not imported/executed by offline tests. The
wrapper is exercised by the real ROS check below, separately from trace. Branch
coverage was not measured. bash -n passed for run_station_runtime.sh.

## Actual container build and ROS check

In the ROS Lyrical container, after sourcing /opt/ros/lyrical/setup.bash:

```bash
colcon --log-base /tmp/amhs-station-log build --base-paths ros2_ws/src/amhs_simulator --build-base /tmp/amhs-station-build --install-base /tmp/amhs-station-install --packages-select amhs_simulator
source /tmp/amhs-station-install/setup.bash
ros2 pkg executables amhs_simulator
```

Build passed: 1 package in 7.23s; installed executable listed as
`amhs_simulator station_runtime`. No dependency download was needed.

The launcher started a real Gazebo scene, ros_gz_bridge clock forwarding and
amhs_station with use_sim_time=true. A second ROS process ran:

```bash
python3 sim/gazebo/check_station_runtime.py --artifact artifacts/ros-station-20260907-02/run.json --timeout 240
```

Exit 0: completed=2, received_events=13, status=NOT_EVALUATED, clock_s=45.01.
The check asserts exact equality of received ROS events and persisted ledger,
integrity PASS, safety NOT_EVALUATED and independent snapshot agreement.
The earlier 90-simulation-second run saved correctly but the 120-wall-second
client timed out under two GUI processes; it is not counted as an E2E pass.
The repeat used one GUI, a 45-second drain horizon and 240-second client timeout.

## Limits and running state

amhs-station-live was left running with Gazebo and the completed/closed smoke-run
node; it rejects new commands until a fresh run is launched. The ROS check sends
external acknowledgement fixtures, not sensor observations. Device/arm scene
markers remain static. Physical movement, physical confirmation sensors, safety
observers and scale acceptance remain unimplemented. No simulator-capacity claim
is made. See ../mes-analytics/station-runtime.md for reproducible execution.
