#!/usr/bin/env bash
set -euo pipefail
project_root=$(cd "$(dirname "$0")/../.." && pwd)
gz_vendor_bin=/opt/ros/lyrical/opt/gz_tools_vendor/bin
if ! command -v gz >/dev/null 2>&1 && [ -x "$gz_vendor_bin/gz" ]; then
  export PATH="$gz_vendor_bin:$PATH"
fi
if ! command -v gz >/dev/null 2>&1; then
  echo "Gazebo Jetty is not installed in this container. Rebuild the Dev Container." >&2
  exit 127
fi
export GZ_SIM_RESOURCE_PATH="$project_root/sim/gazebo/models:${GZ_SIM_RESOURCE_PATH:-}"
exec gz sim "$project_root/sim/gazebo/worlds/map_preview.sdf"
