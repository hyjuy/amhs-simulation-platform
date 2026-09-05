# amhs_interfaces

ROS 2 interface-only package shared by the 2D AGV simulator, fleet/traffic controllers, MES bridge, and analytics feedback pipeline.

## Contracts

- `TransportJob`: carrier movement request and its lifecycle constants.
- `VehicleState`: full AGV/OHT state snapshot for MES and telemetry consumers.
- `RailSegmentState`: directed-path occupancy, queue, and reservation state.
- `TelemetryEvent`: append-only trace record consumed by bottleneck analysis.
- `BottleneckFeedback`: simulation-validated policy proposal; consumers must honour `requires_human_approval`.
- `Transport`: action used to dispatch and monitor one transport job.
- `ReserveRoute`: service used by traffic control to reserve an ordered route safely.

## Build

From `ros2_ws` in a ROS 2 environment:

```bash
colcon build --packages-select amhs_interfaces
source install/setup.bash
```

## Lightweight contract validation

This does not require ROS 2 and verifies that required files and safety fields exist:

```bash
python -m unittest discover -s src/amhs_interfaces/test
```

ROS 2 build prerequisites: `ament_cmake`, `rosidl_default_generators`, `builtin_interfaces`, and `unique_identifier_msgs`.
