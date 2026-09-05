FROM osrf/ros:lyrical-desktop

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Seoul \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        git \
        python3-colcon-common-extensions \
        ros-lyrical-ros-gz \
        python3-pip \
        python3-rosdep \
        python3-setuptools \
        python3-venv \
        python3-vcstool \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspaces/amhs-simulation-platform
