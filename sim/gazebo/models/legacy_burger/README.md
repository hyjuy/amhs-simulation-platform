# ROS1 ssabot Burger reused in Gazebo Jetty

Source: `Multi_Robot_Logistics_System/ssapang_ws/src/ssabot`.
The source xacros and four referenced meshes are byte-for-byte copies; SHA256SUMS
records their digests. This is the user's custom Burger, with doubled geometry,
0.320 m wheel separation, 0.066 m wheel radius and an articulated dumper bin.
Masses, inertia tensors, mesh scales and collision geometry remain from ROS1.

Regenerate from the repository root in the ROS/Gazebo image:

```sh
source /opt/ros/lyrical/setup.bash
python3 sim/gazebo/models/legacy_burger/generate_model.py
gz sdf -k sim/gazebo/models/legacy_burger/model.sdf
```

Gazebo Classic ROS plugins are replaced by native DiffDrive, JointStatePublisher
and JointPositionController systems. The model-level namespace template is
`/model/legacy_burger/`; instantiate with unique topics while retaining mesh URIs.
The dumping joint keeps its original 0..0.6 rad limits and 1 Nm effort limit.
The world must load Physics, Sensors (ogre2), and Imu systems.

The original IMU remains at its original frame. The original 360-ray, 5 Hz,
0.12..3.5 m lidar configuration referenced a missing `base_scan` link: it is now
a GPU lidar attached to base_footprint at (-0.064, 0, 0.40) m to place the scan
above the dumper. This explicit repair is a new mount, not an original ROS1 pose.
Both camera sensor blocks were commented out in ROS1 and remain disabled.
URDF fixed-joint reduction merges base_link into base_footprint.

The original ssabot package.xml declares `<license>TODO</license>` and no local
LICENSE file was found. No new license is asserted for the copied custom assets.
Upstream TurtleBot3 attribution: ROBOTIS, https://github.com/ROBOTIS-GIT/turtlebot3.

Native plugin references:
- https://gazebosim.org/api/sim/10/classgz_1_1sim_1_1systems_1_1DiffDrive.html
- https://gazebosim.org/api/sim/10/classgz_1_1sim_1_1systems_1_1JointPositionController.html