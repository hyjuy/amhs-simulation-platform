#!/usr/bin/env bash
set -eo pipefail

source /opt/ros/lyrical/setup.bash

# ROS setup scripts access optional trace variables that may be unset.
set -u
ros2 --help >/dev/null
python3 -c 'import sys; assert sys.version_info[:2] == (3, 14), sys.version'
colcon --help >/dev/null
python3 --version
git --version
