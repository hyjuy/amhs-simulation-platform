# Industrial arm replacement and station heights

The replacement review cell uses two KUKA KR 50 R2100 arms, one industrial AGV, a
30 kg parcel, two worktables and two anchored pedestals. The older station
launcher remains a historical OpenMANIPULATOR-X scene; use the new check below.

Model source: https://github.com/kroshu/kuka_robot_descriptions
Pinned commit: e7d54de497aede62e65ff67249f4974b19a6928d.
Upstream macro, meshes, inertia, limits and Apache-2.0 license are preserved in
sim/gazebo/models/kuka_kr50_r2100; hashes are in provenance.json.
KUKA lists 50 kg rated payload and 2101 mm reach for KR 50 R2100:
https://www.kuka.com/-/media/kuka-downloads/files/87f2706ce77c4318877932fb36f6002d/kuka_rob_product-portfolio_en_screen.pdf?hash=376BEE268B60AECB6F1F9DBF53BC9AF2&rev=164c98ab61684f4295aebc16a02ed8aa
Actual tool selection must still satisfy combined mass, center-of-gravity,
moment and inertia limits. No 30 kg grasp or transport is yet verified.

## Mounting and grasp geometry

Each pedestal is 0.8 x 0.8 x 0.6 m with collision geometry. Each arm is anchored
to the world at its pedestal top, z=0.6 m. The arms are 6 m apart in an isolated
cell. Static supports do not constitute anchor-bolt or structural verification.
Worktable top: z=0.6 m; settled parcel center: z=0.75 m; parcel top: z=0.9 m.
Generated station_geometry.json distinguishes side-grasp TCP height (0.75 m)
from top-contact height (0.9 m). The flange target must include the selected
end effector's flange-to-TCP transform and approach clearance. Base height is
not grasp height. The AGV deck is also z=0.6 m by design; its settled/loaded height must be measured.
No gripper or exact grasp trajectory has been commissioned yet.

## Run inside amhs-fleet-review at the repository root

```bash
source /opt/ros/lyrical/setup.bash
python3 sim/gazebo/check_industrial_arm.py --output artifacts/my-industrial-check
bash sim/gazebo/open_industrial_cell.sh artifacts/my-industrial-check
```

The check uses a separate Gazebo partition and ROS_DOMAIN_ID=85 and cleans up
its processes. Use a new output directory. The viewer starts paused and shows
the replacement cell, without running fleet jobs or transfer acknowledgements.
The two joint-state topics are /loading_arm/joint_states and
/unloading_arm/joint_states. Twelve command topics use
/{loading_arm,unloading_arm}/joint_{1..6}/cmd_pos (std_msgs/Float64).
Joint names differ from the old four-axis arm and finger controller.
Native Gazebo PID gains are simulation tuning, not KUKA servo behavior.

## Verification, 2026-09-12

Four tests check six axes, meshes, provenance, mass, distinct bridge topics,
pedestal-to-base alignment and grasp-target heights. Initial tests failed on
missing model files. Real ROS/Gazebo check -04 passed at
artifacts/industrial-arm-20260912-05/check.json: all twelve joints within
0.04 rad of targets, speeds below 0.02 rad/s, sustained for one simulation second.
World poses also confirm the 30 kg box remains supported by the pickup table.
This is unloaded arm control, not load-handling certification.

Earlier failures remain preserved: -01 rejected the legacy cargo link name
containing :: in an SDF 1.12 world; the scene adapter normalizes it and replaces
the unresolved legacy material. -02 exposed wrist oscillation and shoulder
error. Revised PID gains passed -03; -04 adds sustained settling.

Next: select/model a carton-compatible end effector and its physical mass/TCP,
solve collision-aware pickup and placement poses for these heights, verify
retention/release and arm clearance, then validate the loaded chassis and
integrate the six-robot controller. No synthetic attachment is used.
The AGV was replaced after size review: 1.0 x 0.7 m deck at z=0.6 m, 75 kg conceptual tare. See sim/gazebo/models/industrial_agv/README.md. Existing warehouse clearances must be recalculated before fleet integration.
