# OpenMANIPULATOR-X physical Gazebo model

Source: https://github.com/ROBOTIS-GIT/open_manipulator/tree/1b741c0839d99a7c53cc6abf7f5a6c3990ecae3a/open_manipulator_description

Pinned commit: `1b741c0839d99a7c53cc6abf7f5a6c3990ecae3a` (`jazzy`, downloaded 2026-09-07). The upstream Apache-2.0 license is preserved in `LICENSE`; the original arm xacro is in `source/`. Meshes are copied unchanged. This is the actual ROBOTIS four-axis arm with two prismatic gripper palms, with its original geometry, joint limits, damping, mass and inertia.

Adaptations for Gazebo Jetty (gz-sim 10 / sdformat 16):

- Expand the official macro using the local wrapper; convert URDF with `gz sdf -p`.
- Rewrite mesh resource URLs to the vendored model directory.
- Fix `link1` to `world` with a joint, keeping the articulated model dynamic.
- Add native JointPositionController plugins and a JointStatePublisher. Defaults are PID tuning for simulation, not measured actuator characteristics.
- DART does not support SDFormat mimic constraints. The original xacro preserves the right palm's mimic relationship; the adapted SDF replaces it with two independent palm PID controllers sharing the same left-palm position topic. Both positions are reported and independently checked. This approximates coupled motion; it is not a mechanical mimic constraint under contact loads.

Default Gazebo topics (station scene changes the model prefix per instance):

- `/open_manipulator_x/joint1/cmd_pos` through `/open_manipulator_x/joint4/cmd_pos`: `gz.msgs.Double`, radians.
- `/open_manipulator_x/gripper_left_joint/cmd_pos`: `gz.msgs.Double`, meters, both palms, range -0.011 to 0.02.
- `/open_manipulator_x/joint_states`: `gz.msgs.Model`, measured simulated joint positions.

Regenerate from project root inside the ROS container:

```sh
source /opt/ros/lyrical/setup.bash
xacro sim/gazebo/models/open_manipulator_x/source/gazebo.urdf.xacro > artifacts/open_manipulator_x.urdf
gz sdf -p artifacts/open_manipulator_x.urdf > artifacts/open_manipulator_x.sdf
python3 sim/gazebo/models/open_manipulator_x/source/adapt_sdf.py
gz sdf -k sim/gazebo/models/open_manipulator_x/model.sdf
```

Validation on 2026-09-07: model contract passes and SDF validates. A headless Gazebo run commanded joint1 to 0.4 rad and both palms to 0.01 m. Measured positions after 5 seconds: 0.40058184 rad, left 0.01000054 m, right 0.01002259 m. Evidence: `artifacts/omx-check.json`, `artifacts/omx-check.log`. No grasp, contact-force sensing or safe handover is claimed by this model motion check.