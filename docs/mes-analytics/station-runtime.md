# ROS/Gazebo station acknowledgement runtime

`run_station_runtime.sh` starts Gazebo with the illustrative station scene, a
one-way Gazebo-to-ROS clock bridge and the `amhs_station` ROS node. This is a real
ROS transport integration. The [physical models](physical-models.md) now provide Burger drive, LiDAR/IMU
and OpenMANIPULATOR-X joint/gripper control. The acknowledgement smoke client
still supplies external confirmations; it is not a physical pickup sensor.

## Run in the ROS development container

From the repository root, using a fresh output directory:

```bash
bash sim/gazebo/run_station_runtime.sh data/scenarios/station-runtime-smoke.json artifacts/station-runtime/run.json
```

Add `--headless` to run without a GUI. The launcher uses ROS_DOMAIN_ID=42 unless
already configured, local-only ROS networking and GZ_PARTITION=amhs_station_runtime
unless configured. Use one instance per ROS domain/partition. It cleans up its
three child processes when interrupted or when a child exits. The world file is
written beside the result. The result itself is never overwritten with different
data. Restarting the same closed run requires a fresh output artifact path.

In a second terminal in the same container and ROS domain:

```bash
source /opt/ros/lyrical/setup.bash
python3 sim/gazebo/check_station_runtime.py --artifact artifacts/station-runtime/run.json --timeout 240
```

Start the client before the 30-second measurement window ends. It sends two job
lifecycles and two deliberately invalid acknowledgements, then compares all 13
received events with the artifact after the 45-second drain horizon. Wall-clock
execution can be slower than simulation time because software rendering is used.

## Node and topic contract

The installed executable is `ros2 run amhs_simulator station_runtime`; direct
module execution also works:

```bash
PYTHONPATH=ros2_ws/src/amhs_simulator python3 -m amhs_simulator.station_runtime --contract data/scenarios/station-runtime-smoke.json --artifact artifacts/station-runtime/run.json --ros-args -p use_sim_time:=true
```

The standalone node requires an existing `/clock` bridge and an existing output
parent directory. It rejects a missing simulation-clock value and never accepts
message-supplied timestamps. The contract times are absolute simulation seconds.

| Topic | std_msgs/String JSON payload |
| --- | --- |
| /amhs/station/ack | action plus exactly the action fields below |
| /amhs/station/events | One harness Event per message, in ledger order |
| /amhs/station/state | Current independent job/wait snapshot |
| /amhs/station/result | accepted, action or error, and snapshot for each input |

Actions: request(job_id, device_id), dock(job_id, station, stopped),
transfer(job_id, confirmed), arm_clear(job_id), depart(job_id). Acknowledgement
booleans must be exactly true. Unknown fields/actions are rejected. Example:

```json
{"action":"dock","job_id":"ros-a","station":"loading","stopped":true}
```

A busy dock rejection still publishes the new wait-start event. At the drain
horizon the node closes at the exact contract timestamp and writes the harness
artifact with its independent snapshot. It remains running but rejects further
commands for that closed run. It never completes a job just because time elapsed.

## Verified execution

The 2026-09-07 real ROS run saved
`artifacts/ros-station-20260907-02/run.json`: completed=2, received_events=13,
closure=45 seconds, integrity=PASS, overall=NOT_EVALUATED. Physical safety
observers and performance SLAs were intentionally absent. The earlier run saved
at 90 seconds, but its client timed out under two simultaneous GUI processes;
it is not counted as a passing end-to-end check.

Container `amhs-station-live` was left running with the Gazebo scene and closed
smoke-run node. That run predates the [physical model replacement](physical-models.md); actual
motion and sensor feedback are now verified there. Physical pickup confirmation
and automated handover remain next work.

Clock bridge syntax follows the [official ros_gz_bridge documentation](https://docs.ros.org/en/ros2_packages/jazzy/api/ros_gz_bridge/index.html),
and was verified against the installed Lyrical image. See
[station handover semantics](station-handover.md) for acknowledgement ownership.
