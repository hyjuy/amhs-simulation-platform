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

| Service | Runtime | Purpose | Start command |
| --- | --- | --- | --- |
| ROS development | ROS 2 Lyrical, Python 3.14.4 | Simulator, interfaces, traffic control | VS Code: `Dev Containers: Rebuild Container` |
| AI service | Python 3.12.14, uv 0.12.5 | Future model inference and analytics | `docker compose run --rm ai-service` |

The ROS image is defined in `infra/docker/ros2-dev.Dockerfile`; the isolated
AI image is defined in `infra/docker/ai.Dockerfile` and run through
`compose.yaml`. Keep ROS-native dependencies in the ROS image. Manage
project-owned Python dependencies for the AI service with `uv`.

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
