# AMHS Simulation Platform

ROS 2 기반 AMHS 디지털 트윈 플랫폼입니다. 2D AGV 검증을 2대부터 시작해
단계적으로 확장하고, MES 보드와 병목 분석 기반 제어 정책 피드백을 제공합니다.

## Workspace layout

- `ros2_ws/src`: ROS 2 interface, simulator, traffic-control packages
- `apps`: MES board and API gateway
- `config/layouts`: versioned 2D facility layouts
- `data/scenarios`: reproducible simulation scenarios
- `docs`: architecture, analytics, and test evidence
- `tests`: cross-package integration and end-to-end tests

## Delivery phases

1. ROS 2 contracts and 2-AGV 2D reservation validation
2. Fleet expansion, dispatcher, and MES telemetry
3. Bottleneck analytics in shadow mode
4. Validated policy feedback, rollout, and rollback

## Development environments

ROS control and AI workloads use separate containers so their Python and
native dependencies remain compatible.

| Service | OS and runtime | Purpose | Start command |
| --- | --- | --- | --- |
| ROS development | Ubuntu 26.04 LTS, ROS 2 Lyrical, Python 3.14.4 | Simulator, interfaces, traffic control | VS Code: `Dev Containers: Rebuild Container` |
| AI service | Debian 13, Python 3.12.14, uv 0.12.5 | Future model inference and analytics | `docker compose run --rm ai-service` |

The ROS image is defined in `infra/docker/ros2-dev.Dockerfile`; the isolated
AI image is defined in `infra/docker/ai.Dockerfile` and run through
`compose.yaml`. Keep ROS-native dependencies in the ROS image. Manage
project-owned Python dependencies for the AI service with `uv`.

## Team development standard

The supported team baseline is **Windows + WSL 2 (Ubuntu 26.04 LTS) + Docker
Desktop using the WSL 2 engine + VS Code**. Keep the repository inside the WSL
filesystem (for example, `~/projects/amhs-simulation-platform`), not under
`/mnt/c` or `/mnt/d`, to avoid slow bind mounts and file-permission issues.

Each developer should install the VS Code **WSL**, **Dev Containers**, Python,
and Docker extensions, then open the repository through WSL and select
**Dev Containers: Reopen in Container**. The Dev Container is the source of
truth for ROS development; do not depend on a host-installed ROS or Python.

### Shared settings and rules

- Use LF line endings and UTF-8 source files. Do not commit host-specific
  paths, credentials, `.env` files, or editor-local settings.
- Use `ROS_DOMAIN_ID=42` and `ROS_LOCALHOST_ONLY=1` for local simulation.
  A shared lab or real-device domain must be assigned separately and must not
  be committed as a project default.
- Install ROS-native packages through the ROS image and Ubuntu packages. Use
  `uv` only for project-owned Python packages in the AI service.
- Never commit generated ROS workspace directories:
  `ros2_ws/build`, `ros2_ws/install`, or `ros2_ws/log`.
- Before a pull request, rebuild the affected container and run the relevant
  tests. A change to ROS messages, services, or actions must include matching
  contract tests and a compatibility note.
- Pull the latest `main` before starting work, use a focused branch for each
  task, and keep commits small enough to review independently.

### First-time team setup

```bash
git clone https://github.com/hyjuy/amhs-simulation-platform.git
cd amhs-simulation-platform

# Open this WSL folder in VS Code, then run:
# Dev Containers: Reopen in Container

# In the ROS Dev Container
source /opt/ros/lyrical/setup.bash
cd ros2_ws
colcon build --symlink-install

# On the WSL host, for the separate AI environment
docker compose build ai-service
docker compose run --rm ai-service
```


### Verification

```bash
# ROS container
source /opt/ros/lyrical/setup.bash
cd ros2_ws
colcon build --symlink-install

# AI container
docker compose build ai-service
docker compose run --rm ai-service
```
