# Physical model replacement TDD evidence

Date: 2026-09-07

## RED

Commit b129af0 introduced contracts for the original ROS1 Burger assets,
OpenMANIPULATOR-X articulated joints, and physical station scene instances.
The contracts failed before the physical model replacement was implemented.

## GREEN

- Full simulator unittest discovery: 63 tests passed in 2.653 seconds.
- Python trace: station_scene.py 51 executable lines, 94.1% coverage.
  This is scene coverage, not coverage of ROS/Gazebo or the asset converters.
- Both generated SDF models passed gz sdf -k validation.
- Seven original Burger source/mesh files verified by SHA256.
- Official OpenMANIPULATOR-X source pinned to
  1b741c0839d99a7c53cc6abf7f5a6c3990ecae3a.
- Scoped git diff --check passed.

## Live integration

Command inside amhs-physical-cell, with the ROS environment sourced:

```bash
python3 sim/gazebo/check_physical_models.py --output artifacts/physical-cell-20260907-01/physical-check-02.json --timeout 240
```

Exit status 0, result PASS. Both Burger IMU and LiDAR messages contained finite
readings. Wheel feedback and odometry changed, and named Gazebo world poses
confirmed translations of 0.04135969218581305 m and 0.040879705875301015 m.
Both arm joint1 positions and both gripper finger positions reached the smoke
check tolerances. Both Burger velocity commands were stopped in cleanup.

The original mimic constraint was unsupported by the current DART engine.
The adapted model uses separate finger PID controllers sharing a command topic;
the original source retains the mimic definition. Standalone feedback confirmed
both fingers move. The first integrated check sampled the slower finger too early;
the revised check waits for both fingers and passed on the second run.

This validates physical motion and simulated sensor/control feedback. It does
not validate grasping, payload retention, contact sensing or automatic handover.
The pre-existing untracked test_station_cell.py remains untracked; its static-arm
assertion was updated to check the world-fixed base of the articulated arm.
