#!/usr/bin/env bash
set -euo pipefail
project_root=$(cd "$(dirname "$0")/../.." && pwd)
if [ -f /opt/ros/lyrical/setup.bash ]; then
  set +u
  source /opt/ros/lyrical/setup.bash
  set -u
fi
export PATH="/opt/ros/lyrical/opt/gz_tools_vendor/bin:$PATH"
export PYTHONPATH="$project_root/ros2_ws/src/amhs_simulator:${PYTHONPATH:-}"
export GZ_SIM_RESOURCE_PATH="$project_root/sim/gazebo/models:${GZ_SIM_RESOURCE_PATH:-}"
output="$project_root/artifacts/layout-preview/world.sdf"
generator_args=()
if [ "${1:-}" = "--overlay" ]; then generator_args+=(--overlay); shift; fi
python3 -m amhs_simulator.layout_preview --root "$project_root" --output "$output" "${generator_args[@]}"
if [ "${1:-}" = "--generate-only" ]; then exit 0; fi
exec gz sim --gui-config "$project_root/sim/gazebo/layout_review.config" "$output" "$@"
