# amhs_simulator

ROS 2 `ament_python` package metadata plus a pure-Python 2D functional-validation domain.

`FleetValidationPlan` deliberately begins at two AGVs, with default stages of 2, 4, 8, and 16. `advance_after_replay(path)` recalculates a recorded harness artifact and advances only for a matching-fleet `PASS`; rejected evidence leaves the stage unchanged. An explicit `(2, 4, 6, 8, 10, 12)` matrix is also supported. The existing `advance_after_pass()` remains caller-managed and relies on the caller to check acceptance.

Replay gates cover one recorded run's accounting, declared safety and configured KPIs. Full scale acceptance still requires real simulator adapters, independent snapshots, reproducibility across the seed/scenario matrix and MES visibility. See the [harness integration guide](../../../docs/mes-analytics/validation-harness.md#fleet-stage-integration).

The pure domain modules remain testable without ROS. The station_runtime executable requires rclpy and std_msgs and accepts external handover acknowledgements using simulation time. See the [ROS/Gazebo runtime guide](../../../docs/mes-analytics/station-runtime.md). Physical motion and sensor acknowledgements remain follow-up work.

The graph-independent fleet controller now runs arbitrary directed layouts through a separate discrete plant and the existing harness, with full execution replay. See the [graph fleet guide](../../../docs/mes-analytics/graph-fleet-control.md). Include both `ros2_ws/src/amhs_traffic_control` and `ros2_ws/src/amhs_simulator` in `PYTHONPATH` for source-tree tests. The `fleet_runtime` and `fleet_validation` executables are installed alongside `station_runtime`.
