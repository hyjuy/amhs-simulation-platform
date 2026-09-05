# amhs_simulator

ROS 2 `ament_python` package metadata plus a pure-Python 2D functional-validation domain.

`FleetValidationPlan` deliberately begins at two AGVs. Its default acceptance-gated stages are 2, 4, 8, and 16 AGVs; a later stage may only be selected by calling `advance_after_pass()` after the preceding scenario passes.

The package has no ROS runtime dependency. ROS 2 nodes, Gazebo adapters, and layout loading belong in later increments so the initial traffic and fleet behavior can be tested quickly and deterministically.
