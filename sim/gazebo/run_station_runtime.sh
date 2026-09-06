#!/usr/bin/env bash
# Run a static station scene, Gazebo clock bridge and external-acknowledgement node.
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
PY
pids=()
cleanup() { for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done; wait || true; }
trap cleanup EXIT
trap 'exit 0' TERM INT
gz_args=(-r --gui-config "$project_root/sim/gazebo/layout_review.config" "$world")
if [ "$mode" = --headless ]; then gz_args+=(-s); fi
gz sim "${gz_args[@]}" &
pids+=("$!")
ros2 run ros_gz_bridge parameter_bridge '/world/amhs_layout_review/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock' --ros-args -r /world/amhs_layout_review/clock:=/clock &
pids+=("$!")
python3 -m amhs_simulator.station_runtime --contract "$contract" --artifact "$artifact" --ros-args -p use_sim_time:=true &
pids+=("$!")
wait -n "${pids[@]}"
