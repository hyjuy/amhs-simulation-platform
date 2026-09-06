# Physical Burger and OpenMANIPULATOR-X cell

The station scene now loads two copies of the user's ROS1 ssabot Burger and two
fixed-base, articulated OpenMANIPULATOR-X arms. All four are physical Gazebo
models with original meshes, inertia and joints, replacing the static boxes.

## Sources and adaptations

- Burger: original Multi_Robot_Logistics_System/ssapang_ws/src/ssabot xacros and
  meshes, preserved with SHA256 checksums under sim/gazebo/models/legacy_burger.
  This custom model has 2x geometry, 0.320 m wheel spacing, 0.066 m wheel radius
  and a hinged dumper. Gazebo Classic plugins were replaced with native Jetty
  drive, IMU, GPU LiDAR and joint controller/publisher systems. The original
  orphan base_scan reference was repaired with a documented mount above the bin.
  Original camera blocks were commented out and remain disabled.
- OpenMANIPULATOR-X: official ROBOTIS jazzy commit
  1b741c0839d99a7c53cc6abf7f5a6c3990ecae3a. Original four arm joints, two gripper
  joints, meshes, inertias and Apache-2.0 license are retained. A world joint
  anchors each base; the model is not static. Current DART lacks the original
  mimic constraint, so two independent finger PID controllers receive the same
  target. Both measured positions are checked; this does not recreate a rigid
  mechanical coupling under contact forces.

Per-model README files contain regeneration commands, provenance and limitations.
The scene prefixes control/sensor topics per instance without altering resource
URIs. The default poses reuse the first two legacy start nodes, with the arms
beside them facing the transporters. Station mapping and reach/grasp planning
remain to be commissioned against the actual intended pickup and drop-off cells.

## ROS control and feedback

| Prefix | Topics |
| --- | --- |
| /burger_1 and /burger_2 | cmd_vel (Twist), odom, imu, scan, joint_state, tf, dump_joint/cmd_pos (Float64 radians) |
| /loading_arm and /unloading_arm | joint_states; joint1/cmd_pos through joint4/cmd_pos (Float64 radians); gripper_left_joint/cmd_pos (Float64 meters, both fingers) |

Use sim/gazebo/run_station_runtime.sh as described in station-runtime.md. It now
loads physical assets and creates all one-way ROS/Gazebo sensor/control bridges.
The custom station_review.config camera shows this cell up close. Sensor readings
are simulated, and station acknowledgement input remains externally supplied.
Joint feedback alone does not establish cargo possession or safe arm clearance.

## Verified physical smoke check

From a ROS container with this cell running and no other motion controller:

```bash
source /opt/ros/lyrical/setup.bash
python3 sim/gazebo/check_physical_models.py --output artifacts/physical-check.json --timeout 240
```

The check receives both IMUs and LiDARs, drives each Burger briefly at 0.04 m/s,
then stops both even on failure. It checks wheel feedback and odometry against
Gazebo world poses, excluding a wheel-slip-only result. It commands each arm's
joint1 and gripper and waits for both fingers to converge. It does not test pickup,
contact-force sensing, payload retention or automated handover.

2026-09-07 integration PASS:

- Burger 1: measured world translation 0.041359692 m; 268 finite LiDAR returns.
- Burger 2: measured world translation 0.040879706 m; 283 finite LiDAR returns.
- Both IMUs finite; both wheel joints moved; both arms and grippers responded.
- Recorded result: artifacts/physical-cell-20260907-01/physical-check-02.json.

The first attempt passed both Burger checks but sampled the slower right finger
before convergence. The check now waits for both fingers before acceptance.
Container amhs-physical-cell is left running, with the close-up Gazebo GUI open
and both Burger velocity commands returned to zero.
