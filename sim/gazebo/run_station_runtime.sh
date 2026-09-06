#!/usr/bin/env bash
# Run physical robot models, ROS sensor/control bridges and station acknowledgements.
set -euo pipefail
project_root=$(cd "$(dirname "$0")/../.." && pwd)
if [ "$#" -lt 2 ]; then echo "Usage: $0 CONTRACT_JSON ARTIFACT_JSON [--headless]" >&2; exit 2; fi
contract=$1
artifact=$2
mode=${3:-}
if [ -n "$mode" ] && [ "$mode" != --headless ]; then echo "Unknown option: $mode" >&2; exit 2; fi
set +u
source /opt/ros/lyrical/setup.bash
set -u
export PYTHONPATH="$project_root/ros2_ws/src/amhs_simulator:${PYTHONPATH:-}"
export GZ_SIM_RESOURCE_PATH="$project_root/sim/gazebo/models:${GZ_SIM_RESOURCE_PATH:-}"
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-42}
export ROS_LOCALHOST_ONLY=1
export GZ_PARTITION=${GZ_PARTITION:-amhs_station_runtime}
mkdir -p "$(dirname "$artifact")"
world="$(dirname "$artifact")/station-world.sdf"
python3 - "$project_root" "$world" <<'PY'
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from amhs_simulator.layout_preview import build_world
from amhs_simulator.station_scene import add_cell
root, output = map(Path, sys.argv[1:])
layout = json.loads((root/'config/layouts/legacy-warehouse-ros1-v1.json').read_text())
sdf = build_world(layout, root/'sim/gazebo/worlds/legacy_warehouse.sdf')
add_cell(sdf, layout)
ET.indent(sdf)
ET.ElementTree(sdf).write(output, encoding='utf-8', xml_declaration=True)
entries = []
def bridge(topic, ros_type, gz_type, direction='GZ_TO_ROS', gz_topic=None):
    entries.append(dict(ros_topic_name=topic, gz_topic_name=gz_topic or topic,
                        ros_type_name=ros_type, gz_type_name=gz_type, direction=direction))
bridge('/clock', 'rosgraph_msgs/msg/Clock', 'gz.msgs.Clock',
       gz_topic='/world/amhs_layout_review/clock')
for name in ('burger_1', 'burger_2'):
    prefix = '/' + name + '/'
    for topic, ros_type, gz_type in [('scan', 'sensor_msgs/msg/LaserScan', 'gz.msgs.LaserScan'),
                                    ('imu', 'sensor_msgs/msg/Imu', 'gz.msgs.IMU'),
                                    ('odom', 'nav_msgs/msg/Odometry', 'gz.msgs.Odometry'),
                                    ('joint_state', 'sensor_msgs/msg/JointState', 'gz.msgs.Model'),
                                    ('tf', 'tf2_msgs/msg/TFMessage', 'gz.msgs.Pose_V')]:
        bridge(prefix+topic, ros_type, gz_type)
    bridge(prefix+'cmd_vel', 'geometry_msgs/msg/Twist', 'gz.msgs.Twist', 'ROS_TO_GZ')
    bridge(prefix+'dump_joint/cmd_pos', 'std_msgs/msg/Float64', 'gz.msgs.Double', 'ROS_TO_GZ')
for name in ('loading_arm', 'unloading_arm'):
    bridge('/'+name+'/joint_states', 'sensor_msgs/msg/JointState', 'gz.msgs.Model')
    for joint in ('joint1', 'joint2', 'joint3', 'joint4', 'gripper_left_joint'):
        bridge('/'+name+'/'+joint+'/cmd_pos', 'std_msgs/msg/Float64', 'gz.msgs.Double', 'ROS_TO_GZ')
output.with_name('bridge.json').write_text(json.dumps(entries, indent=2)+'\n')
PY
pids=()
cleanup() { for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done; wait || true; }
trap cleanup EXIT
trap 'exit 0' TERM INT
gz_args=(-r --gui-config "$project_root/sim/gazebo/station_review.config" "$world")
if [ "$mode" = --headless ]; then gz_args+=(-s); fi
gz sim "${gz_args[@]}" &
pids+=("$!")
ros2 run ros_gz_bridge parameter_bridge --ros-args -p config_file:="$(dirname "$artifact")/bridge.json" &
pids+=("$!")
python3 -m amhs_simulator.station_runtime --contract "$contract" --artifact "$artifact" --ros-args -p use_sim_time:=true &
pids+=("$!")
wait -n "${pids[@]}"
