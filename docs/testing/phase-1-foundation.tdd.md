# Phase 1 foundation TDD evidence

## Source and user journeys

Derived from the project architecture decisions in this task.

- As an operator, I need an AGV validation run to begin at two vehicles and
  increase only after a stage passes.
- As an operator, I need a rail segment to prevent a second AGV entering while
  the first owns its reservation.
- As an integrator, I need ROS 2 interfaces for traceable telemetry and safe
  policy feedback.

## Evidence

| Guarantee | Test command | Test type | Result |
| --- | --- | --- | --- |
| Required ROS 2 interfaces and safe telemetry fields exist | `python -m unittest discover -s ros2_ws/src/amhs_interfaces/test -p 'test_*.py' -v` | contract | PASS, 3 tests |
| Fleet validation starts with 2 AGVs and promotes only through approved stages | `Push-Location ros2_ws/src/amhs_simulator; python -m unittest discover -s test -p 'test_*.py' -v` | unit | PASS, 3 tests |
| A segment admits one AGV, rejects a second, and only its owner releases it | `Push-Location ros2_ws/src/amhs_traffic_control; python -m unittest discover -s test -p 'test_*.py' -v` | unit | PASS, 4 tests |
| ROS 2 package manifests are well-formed XML | PowerShell XML parse of all `package.xml` files | configuration | PASS, 3 manifests |

## TDD cycle

Each implemented package added tests before implementation. The intended RED
state was a missing module or interface; the same tests were rerun GREEN after
the minimal implementation.

## Coverage and gaps

The local Python environment does not provide the `coverage` package, and ROS
2/colcon is not installed. Therefore 80% coverage and `colcon build` remain
required pre-merge checks. End-to-end MES streaming, replay analytics, and
policy rollout tests belong to the next phases.
