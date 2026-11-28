#!/usr/bin/env bash
set -euo pipefail
project_root=$(cd "$(dirname "$0")/../.." && pwd)
if [ "$#" -ne 1 ]; then echo "Usage: $0 CHECK_DIRECTORY" >&2; exit 2; fi
review=$(realpath "$1")
test -f "$review/world.sdf"
test -f "$review/review.config"
set +u
source /opt/ros/lyrical/setup.bash
set -u
export GZ_SIM_RESOURCE_PATH="$project_root/sim/gazebo/models:${GZ_SIM_RESOURCE_PATH:-}"
export GZ_PARTITION=amhs_industrial_review_$$
exec gz sim --gui-config "$review/review.config" "$review/world.sdf"