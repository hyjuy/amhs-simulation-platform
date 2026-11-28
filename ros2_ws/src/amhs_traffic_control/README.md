# amhs_traffic_control

Graph-independent fleet control with no third-party runtime dependency.

- `Graph.from_dict(layout)`: validates arbitrary string identifiers, directed segments, optional coordinates and shared exclusive resources.
- `plan(graph, starts, goals)`: reservation planning followed by conflict-based search when priorities cannot resolve contention. Idle vehicles may yield; station vehicles can be locked.
- `Fleet(graph, starts)`: FIFO queue with nearest reachable idle-vehicle assignment, pickup/dropoff stages, acknowledged move batches and explicit cargo/arm-clear confirmation.
- `SegmentReservationBook`: the original segment reservation API remains available.

See the [graph fleet guide](../../../docs/mes-analytics/graph-fleet-control.md) for input, execution, ROS topics, harness verification and limits.

From the repository root in Linux/WSL:

```bash
PYTHONPATH=ros2_ws/src/amhs_traffic_control:ros2_ws/src/amhs_simulator python3 -m unittest discover -s ros2_ws/src/amhs_traffic_control/test
```

Keep one controller owner per fleet. The mutable execution engine is intended for a single event loop, including the default ROS executor.
