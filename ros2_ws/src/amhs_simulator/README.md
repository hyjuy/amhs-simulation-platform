# amhs_simulator

ROS 2 `ament_python` package metadata plus a pure-Python 2D functional-validation domain.

`FleetValidationPlan` deliberately begins at two AGVs, with default stages of 2, 4, 8, and 16. `advance_after_replay(path)` recalculates a recorded harness artifact and advances only for a matching-fleet `PASS`; rejected evidence leaves the stage unchanged. An explicit `(2, 4, 6, 8, 10, 12)` matrix is also supported. The existing `advance_after_pass()` remains caller-managed and relies on the caller to check acceptance.

Replay gates cover one recorded run's accounting, declared safety and configured KPIs. Full scale acceptance still requires real simulator adapters, independent snapshots, reproducibility across the seed/scenario matrix and MES visibility. See the [harness integration guide](../../../docs/mes-analytics/validation-harness.md#fleet-stage-integration).

The package has no ROS runtime dependency. ROS 2 nodes, Gazebo adapters, and layout loading belong in later increments so the initial traffic and fleet behavior can be tested quickly and deterministically.
