# Team environment standard

## Baseline

Every developer and CI runner uses the repository Dev Container. The container
is based on `osrf/ros:lyrical-desktop` and pins the ROS distribution through
the Dockerfile rather than relying on a local ROS installation. Lyrical is the
ROS 2 LTS selected for this project.

| Area | Standard |
| --- | --- |
| Host on Windows | WSL 2 + Docker Desktop using the WSL 2 engine |
| Development OS | Linux container |
| ROS | ROS 2 Lyrical |
| Build | colcon |
| Python | container-provided Python 3 |
| Source formatting | LF line endings, UTF-8 |
| ROS domain | `42` for local development |
| Local-only ROS discovery | `ROS_LOCALHOST_ONLY=1` |

## Team setup

1. Install WSL 2, Ubuntu, Docker Desktop, VS Code, and the Dev Containers
   extension on the host.
2. Keep the repository in the WSL filesystem, for example
   `~/projects/amhs-simulation-platform`, rather than under `/mnt/d`.
3. Clone the repository, open it through the WSL extension, then choose
   **Dev Containers: Reopen in Container**.
4. In the container, run `source /opt/ros/lyrical/setup.bash` and
   `colcon build --symlink-install` from `ros2_ws`.
5. Run the package tests before pushing changes.

## Shared rules

- Never commit `ros2_ws/build`, `ros2_ws/install`, or `ros2_ws/log`.
- A pull request may change ROS messages/actions/services only with matching
  contract tests and a version-impact note.
- Use `ROS_DOMAIN_ID=42` locally. A shared lab or hardware domain must use a
  separately assigned non-conflicting ID and must not be committed in `.env`.
- Keep host-specific secrets and user paths outside the repository.
- CI builds the same Dockerfile before running `colcon build` and tests.

## Current host gap

This Windows host currently has no Docker, ROS 2, or colcon command available,
and WSL status reports an access-denied error. Host installation and WSL repair
require administrator approval before the Dev Container can be started.
