# Graph Report - amhs-simulation-platform  (2026-11-28)

## Corpus Check
- 403 files · ~2,052,999 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 754 file(s) not represented in the graph (top: .cover 355, .stl 76, .xacro 54)

## Summary
- 2313 nodes · 3842 edges · 177 communities (148 shown, 29 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 112 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- SegmentReservationBook
- InterfaceContractTest
- validation_plan.py
- evaluate
- MES Board: Requirements and Data Model
- AGVController
- verify-environment.sh
- legacy_layout_import.py
- industrial_layout.py
- AMHS Simulation Platform
- Delivery plan
- Team environment standard
- .advance_after_replay
- launch_ros_actions
- Fleet
- AMHS harness TDD evidence
- Phase 1 foundation TDD evidence
- ROS1 layout import
- amhs_interfaces
- run_map_preview.sh
- AGENTS.md
- legacy-layout-import.tdd.md
- delivery-plan.md
- FleetValidationPlanTests
- main
- pathlib
- run_layout_preview.sh
- Gazebo layout review
- Layout preview verification
- GravityCompensationController
- contract
- fleet_telemetry.py
- launch_actions
- QNode
- QNode
- run_scenario
- QNode
- QNode
- MainWindow
- MainWindow
- validation_harness.py
- joint_trajectory_command_broadcaster.cpp
- JointTrajectoryCommandBroadcaster
- SelfCollisionNode
- MainWindow
- MainWindow
- SpringActuatorController
- SegmentFollower
- kuka_robot_descriptions
- memory
- graph.py
- omy_f3m/main_window.cpp
- open_manipulator_x/main_window.cpp
- omx_f/main_window.cpp
- string
- Fleet telemetry collection
- self_collision_node.cpp
- omy_3m/main_window.cpp
- OmxTrajectoryControllerNode
- gravity_compensation_controller.cpp
- Grip
- omx_f/qnode.cpp
- open_manipulator_x/qnode.cpp
- check_physical_models.py
- omx_f_teleop.py
- omy_f3m/qnode.cpp
- Handover
- .test_ros_wiring_stops_all_vehicles_when_transport_raises
- omy_3m/qnode.cpp
- layout
- layout
- layout
- spring_actuator_controller.cpp
- gravity_compensation_controller.hpp
- StationRuntime
- layout
- JointTrajectoryExecutor
- ShapeDetectorNode
- motion
- motion
- motion
- contract
- contract
- contract
- contract
- fleet-telemetry-gazebo-20260912-01/telemetry/manifest.json
- container.sh
- launch_event_handlers
- main_window
- scenario
- scenario
- scenario
- GraphPlant
- Grip.cc
- JointTrajectoryCommandBroadcaster::on_activate
- test_station_events.py
- KeyboardController
- KeyboardController
- KeyboardController
- FleetValidationPlan
- KeyboardController
- six-fleet-capture-20260912-01/telemetry/manifest.json
- six-fleet-capture-20260912-02/telemetry/manifest.json
- six-fleet-capture-20260912-03/telemetry/manifest.json
- .Configure
- main
- run_station_runtime.sh
- odometry_topics
- odometry_topics
- odometry_topics
- Fixed-station handover integration
- main
- sources
- ros2_service_run.sh
- camera_realsense.launch.py
- sources
- sources
- sources
- Industrial parcel loading and unloading
- test_handover_processes.py
- docking_envelope
- scenario
- inspect_handover.py
- docking_envelope
- docking_envelope
- docking_envelope
- Industrial arm replacement and station heights
- 산업용 AGV 노드·그래프 간격
- Fleet replay promotion TDD evidence
- Physical model replacement TDD evidence
- Robot-arm layout TDD evidence
- Station handover integration TDD evidence
- ROS station runtime evidence
- IndustrialArmTests
- world
- kuka-arm-upstream/CONTRIBUTING.md
- omy_ai.launch.py
- omy_ai_reverse.launch.py
- GravityCompensationController::update
- SpringActuatorController::update
- world
- lburger2
- lburger4
- lburger6
- world
- lburger2
- lburger4
- lburger6
- world
- lburger2
- lburger4
- lburger6
- ROS/Gazebo station acknowledgement runtime
- Warehouse 2D map TDD evidence
- test_legacy_burger_model.py
- test_open_manipulator_model.py
- open_industrial_cell.sh
- test_layout_robot_arm.py
- validation
- ros2_service_finish.sh
- SpringActuatorController::formatVector
- Parcel payload assumption — 2026-09-12
- open_gazebo.sh
- open_manipulator-upstream/README.md
- om_gravity_compensation_controller/README.md
- shelf-docking.md
- industrial_agv/README.md
- legacy_burger/README.md
- open_manipulator_x/README.md

## God Nodes (most connected - your core abstractions)
1. `GravityCompensationController` - 45 edges
2. `evaluate()` - 45 edges
3. `Fleet` - 44 edges
4. `QNode` - 39 edges
5. `QNode` - 39 edges
6. `QNode` - 37 edges
7. `run_scenario()` - 37 edges
8. `QNode` - 36 edges
9. `JointTrajectoryCommandBroadcaster` - 34 edges
10. `Contract` - 34 edges

## Surprising Connections (you probably didn't know these)
- `Minimal use and replay` --references--> `write_artifact()`  [INFERRED]
  docs/mes-analytics/validation-harness.md → ros2_ws/src/amhs_simulator/amhs_simulator/validation_harness.py
- `Fixed-station handover integration` --references--> `Handover`  [INFERRED]
  docs/mes-analytics/station-handover.md → ros2_ws/src/amhs_simulator/amhs_simulator/station_cell.py
- `Input contract` --references--> `Contract`  [INFERRED]
  docs/mes-analytics/validation-harness.md → ros2_ws/src/amhs_simulator/amhs_simulator/validation_harness.py
- `Fleet-stage integration` --references--> `replay()`  [INFERRED]
  docs/mes-analytics/validation-harness.md → ros2_ws/src/amhs_simulator/amhs_simulator/validation_harness.py
- `Execution contract` --references--> `Handover`  [INFERRED]
  docs/mes-analytics/station-handover.md → ros2_ws/src/amhs_simulator/amhs_simulator/station_cell.py

## Import Cycles
- None detected.

## Communities (177 total, 29 thin omitted)

### Community 0 - "SegmentReservationBook"
Cohesion: 0.13
Nodes (10): Traffic-safety primitives for 2D AMHS functional validation., Exclusive rail or lane-segment reservations for AGVs., Reserve a free segment; reject a conflicting AGV reservation., Release only a segment owned by the requesting AGV., Keep exactly one AGV as the owner of an occupied 2D segment., SegmentReservationBook, amhs_traffic_control, TDD evidence: exclusive segment reservations (+2 more)

### Community 2 - "validation_plan.py"
Cohesion: 0.24
Nodes (6): Dependency-free domain primitives for 2D AMHS functional validation., InvalidFleetSize, ValueError, Fleet-size gates for repeatable 2D AGV validation., Raised when a validation plan does not start at two AGVs., Behavioral tests for staged 2D AGV functional validation.

### Community 3 - "evaluate"
Cohesion: 0.12
Nodes (21): compare_runs(), evaluate(), _gate(), _identifier(), _number(), Evaluate ordered events; invalid telemetry fails closed, never a KPI pass.…, Return candidate-minus-reference deltas only for comparable valid runs. PASS…, Return candidate-minus-reference deltas only for comparable valid runs. PASS… (+13 more)

### Community 4 - "MES Board: Requirements and Data Model"
Cohesion: 0.07
Nodes (25): MES Board, 2D model requirements, Policy experiment sequence, Principle, Promotion gate, Scale ladder, Staged 2D AGV Scale Validation, Clustered-control analysis (+17 more)

### Community 5 - "AGVController"
Cohesion: 0.15
Nodes (17): AGVController, CommandRejected, MotionCommand, MotionEvent, _normalize_heading(), ValueError, Deterministic command handling for the first 2D AGV motion primitive., A quarter-turn command addressed to one simulated AGV. (+9 more)

### Community 7 - "legacy_layout_import.py"
Cohesion: 0.17
Nodes (11): ast, contextlib, io, re, build_layout(), import_workspace(), main(), Import literal ROS1 topology without executing legacy code or requiring ROS. (+3 more)

### Community 8 - "industrial_layout.py"
Cohesion: 0.09
Nodes (27): copy, itertools, add_clearances(), build_layout(), clearance_failures(), main(), point_distance(), Re-space the legacy topology for the 1.0 x 0.7 m industrial AGV. Geometry and… (+19 more)

### Community 9 - "AMHS Simulation Platform"
Cohesion: 0.22
Nodes (8): AMHS Simulation Platform, Delivery phases, Development environments, First-time team setup, Shared settings and rules, Team development standard, Verification, Workspace layout

### Community 10 - "Delivery plan"
Cohesion: 0.40
Nodes (5): Delivery plan, Phase 1 — deterministic 2D validation, Phase 2 — operational observability, Phase 3 — analytics shadow mode, Phase 4 — controlled feedback

### Community 11 - "Team environment standard"
Cohesion: 0.33
Nodes (5): Baseline, Current host gap, Shared rules, Team environment standard, Team setup

### Community 12 - ".advance_after_replay"
Cohesion: 0.15
Nodes (11): AMHS validation harness: first increment, Baseline comparison, Fleet-stage integration, Input contract, Metrics and gates, Minimal use and replay, RED and GREEN, Return the AGV count of the active validation stage. (+3 more)

### Community 13 - "launch_ros_actions"
Cohesion: 0.09
Nodes (7): ament_index_python_packages, glob, launch_launch_description_sources, launch_ros_actions, os, setuptools, xacro

### Community 14 - "Fleet"
Cohesion: 0.05
Nodes (26): Graph-independent fleet control, Harness and reproducibility, Input contract, Planning and execution, ROS adapter, Run and retain harness verification, repair(), load() (+18 more)

### Community 15 - "AMHS harness TDD evidence"
Cohesion: 0.33
Nodes (5): AMHS harness TDD evidence, Coverage, Journeys and evidence, Limits and next integration, RED and GREEN

### Community 16 - "Phase 1 foundation TDD evidence"
Cohesion: 0.33
Nodes (5): Coverage and gaps, Evidence, Phase 1 foundation TDD evidence, Source and user journeys, TDD cycle

### Community 17 - "ROS1 layout import"
Cohesion: 0.40
Nodes (4): Before driving vehicles, Contract, Reproduce, ROS1 layout import

### Community 18 - "amhs_interfaces"
Cohesion: 0.40
Nodes (4): amhs_interfaces, Build, Contracts, Lightweight contract validation

### Community 22 - "delivery-plan.md"
Cohesion: 0.31
Nodes (4): Physical Burger and OpenMANIPULATOR-X cell, ROS control and feedback, Sources and adaptations, Verified physical smoke check

### Community 24 - "main"
Cohesion: 0.07
Nodes (28): evaluate(), fixture(), HandoverValidationTests, main(), prepare(), box(), put(), main() (+20 more)

### Community 25 - "pathlib"
Cohesion: 0.08
Nodes (27): argparse, hashlib, json, math, numpy, pathlib, random, Run the real fleet controller against an independent discrete graph plant. This… (+19 more)

### Community 26 - "run_layout_preview.sh"
Cohesion: 0.33
Nodes (5): GZ_SIM_RESOURCE_PATH, PATH, PYTHONPATH, QT_QPA_PLATFORM, run_layout_preview.sh script

### Community 27 - "Gazebo layout review"
Cohesion: 0.50
Nodes (3): Coordinate review, Gazebo layout review, What is displayed

### Community 29 - "GravityCompensationController"
Cohesion: 0.05
Nodes (44): GravityCompensationController, collision_flag_buffer_, collision_flag_sub_, command_interface_types_, command_joint_names_, controller_interface, dither_switch_, f_ext_ (+36 more)

### Community 30 - "contract"
Cohesion: 0.05
Nodes (42): collector_sha256, contract, completion_target, demand_version, drain_end_s, expected_job_ids, fleet_size, layout_version (+34 more)

### Community 31 - "fleet_telemetry.py"
Cohesion: 0.08
Nodes (20): csv, datetime, _csv(), export_execution(), Journal, main(), Passive fleet/Gazebo telemetry and reproducible offline collection (stdlib…, One new directory per run; flush each record, never overwrite raw evidence. (+12 more)

### Community 32 - "launch_actions"
Cohesion: 0.11
Nodes (5): launch_actions, launch_conditions, launch_ros_substitutions, launch_substitutions, moveit_configs_utils

### Community 33 - "QNode"
Cohesion: 0.05
Nodes (39): atomic, MoveGroupInterface, MultiThreadedExecutor, Q_OBJECT, QThread, shared_ptr, SharedPtr, string (+31 more)

### Community 34 - "QNode"
Cohesion: 0.05
Nodes (37): atomic, MoveGroupInterface, MultiThreadedExecutor, Q_OBJECT, QThread, shared_ptr, SharedPtr, string (+29 more)

### Community 35 - "run_scenario"
Cohesion: 0.12
Nodes (14): FleetRuntime, main(), Re-run stored demand and compare controller trajectory, ledger and final state., replay_execution(), run_scenario(), ROS-facing command contract tested without pretending ROS transport was…, RuntimeTests, FleetStateIntegrationTests (+6 more)

### Community 36 - "QNode"
Cohesion: 0.06
Nodes (36): MoveGroupInterface, MultiThreadedExecutor, Q_OBJECT, shared_ptr, SharedPtr, string, vector, QNode (+28 more)

### Community 37 - "QNode"
Cohesion: 0.06
Nodes (36): atomic, MoveGroupInterface, MultiThreadedExecutor, Q_OBJECT, QThread, shared_ptr, SharedPtr, string (+28 more)

### Community 38 - "MainWindow"
Cohesion: 0.06
Nodes (32): MainWindowDesign, Q_OBJECT, QMainWindow, QNode, QTableWidget, QTimer, string, MainWindow (+24 more)

### Community 39 - "MainWindow"
Cohesion: 0.06
Nodes (32): MainWindowDesign, Q_OBJECT, QMainWindow, QNode, QTableWidget, QTimer, string, MainWindow (+24 more)

### Community 40 - "validation_harness.py"
Cohesion: 0.11
Nodes (17): dataclasses, Contract checks for the AMHS ROS 2 interface package. Run with: python -m…, Timed fixed-station handover model; acknowledgements come from its caller. This…, ROS acknowledgement adapter; messages do not constitute physical safety sensing., Contract, Event, main(), _p95() (+9 more)

### Community 41 - "joint_trajectory_command_broadcaster.cpp"
Cohesion: 0.09
Nodes (26): Model, unordered_map, Duration, return_type, SharedPtr, string, Time, unordered_map (+18 more)

### Community 42 - "JointTrajectoryCommandBroadcaster"
Cohesion: 0.07
Nodes (30): ControllerInterface, override, ParamListener, Params, Publisher, shared_ptr, SharedPtr, string (+22 more)

### Community 43 - "SelfCollisionNode"
Cohesion: 0.08
Nodes (28): shared_ptr, SharedPtr, Transform3d, Tree, SelfCollisionNode, base_link_, collision_geometries_, collision_offsets_ (+20 more)

### Community 44 - "MainWindow"
Cohesion: 0.07
Nodes (29): MainWindowDesign, Q_OBJECT, QMainWindow, QNode, QTableWidget, QTimer, string, MainWindow (+21 more)

### Community 45 - "MainWindow"
Cohesion: 0.07
Nodes (28): MainWindowDesign, Q_OBJECT, string, MainWindow, csv_file_path_, on_btn_gripper_close_clicked, on_btn_gripper_open_clicked, on_btn_home_pose_clicked (+20 more)

### Community 46 - "SpringActuatorController"
Cohesion: 0.07
Nodes (28): ControllerInterface, InterfaceReferences, LoanedCommandInterface, LoanedStateInterface, override, ParamListener, Params, shared_ptr (+20 more)

### Community 47 - "SegmentFollower"
Cohesion: 0.11
Nodes (6): main(), SegmentFollower, command(), SegmentFollowerTests, spin(), twist()

### Community 48 - "kuka_robot_descriptions"
Cohesion: 0.08
Nodes (25): 1. After-Build Hook Phase, 2. Testing Phase, Collision geometry, Custom mock hardware, Extending the models, External axis support, Frame conventions, Gazebo-Supported Robot Testing in CI Pipeline (+17 more)

### Community 49 - "memory"
Cohesion: 0.23
Nodes (13): vector, QThread, thread, chrono, memory, move_group_interface, omy_3m_hello_moveit, omy_f3m_hello_moveit (+5 more)

### Community 50 - "graph.py"
Cohesion: 0.13
Nodes (16): collections, heapq, ROS topic adapter for graph fleet commands and external confirmations., Static shelf clearance and exclusive docking regression checks., FIFO job dispatch and acknowledgement-gated execution on an arbitrary Graph., identifier(), _intersect(), number() (+8 more)

### Community 51 - "omy_f3m/main_window.cpp"
Cohesion: 0.09
Nodes (5): QString, QWidget, MainWindow::MainWindow(), MainWindow::writeLog(), qobject

### Community 52 - "open_manipulator_x/main_window.cpp"
Cohesion: 0.09
Nodes (5): QString, QWidget, MainWindow::MainWindow(), MainWindow::writeLog(), qstringlist

### Community 53 - "omx_f/main_window.cpp"
Cohesion: 0.10
Nodes (4): QString, QWidget, MainWindow::MainWindow(), MainWindow::writeLog()

### Community 54 - "string"
Cohesion: 0.26
Nodes (17): string, QMainWindow, QNode, QTableWidget, QTimer, cstdio, cstring, eigen (+9 more)

### Community 55 - "Fleet telemetry collection"
Cohesion: 0.10
Nodes (18): Existing installed environment (verified 2026-09-12), Files, Fleet telemetry collection, Passive ROS/Gazebo collection, Run now without ROS (Linux/WSL, repository root), Six physical robot capture, Verification, What remains unobserved (+10 more)

### Community 56 - "self_collision_node.cpp"
Cohesion: 0.12
Nodes (18): create_capsule_markers, create_text_marker, load_model, process_collision_from_URDF, Model, SharedPtr, string, Transform3d (+10 more)

### Community 57 - "omy_3m/main_window.cpp"
Cohesion: 0.11
Nodes (5): QString, QWidget, MainWindow::MainWindow(), MainWindow::writeLog(), qmessagebox

### Community 58 - "OmxTrajectoryControllerNode"
Cohesion: 0.15
Nodes (4): main(), OmxTrajectoryControllerNode, Node, Unified Controller & Bridge.

### Community 59 - "gravity_compensation_controller.cpp"
Cohesion: 0.15
Nodes (17): CallbackReturn, InterfaceConfiguration, string, vector, GravityCompensationController::command_interface_configuration(), GravityCompensationController::formatVector(), GravityCompensationController::on_activate(), GravityCompensationController::on_cleanup() (+9 more)

### Community 60 - "Grip"
Cohesion: 0.11
Nodes (17): Empty, atomic, Node, Publisher, string, Grip, childLink, childModel (+9 more)

### Community 61 - "omx_f/qnode.cpp"
Cohesion: 0.14
Nodes (8): string, vector, QNode::getCSVPath(), QNode::getPresentJointAngle(), QNode::getPresentKinematicsPosition(), QNode::setJointSpacePath(), QNode::setTaskSpacePath(), QNode::setToolControl()

### Community 62 - "open_manipulator_x/qnode.cpp"
Cohesion: 0.14
Nodes (8): string, vector, QNode::getCSVPath(), QNode::getPresentJointAngle(), QNode::getPresentKinematicsPosition(), QNode::setJointSpacePath(), QNode::setTaskSpacePath(), QNode::setToolControl()

### Community 63 - "check_physical_models.py"
Cohesion: 0.14
Nodes (14): main(), cv2, geometry_msgs_msg, nav_msgs_msg, rcl_interfaces_msg, rclpy_parameter, rclpy_qos, robotis_interfaces_msg (+6 more)

### Community 64 - "omx_f_teleop.py"
Cohesion: 0.39
Nodes (12): control_msgs_action, rclpy, rclpy_action, rclpy_node, select, sensor_msgs_msg, sys, termios (+4 more)

### Community 65 - "omy_f3m/qnode.cpp"
Cohesion: 0.15
Nodes (8): string, vector, QNode::getCSVPath(), QNode::getPresentJointAngle(), QNode::getPresentKinematicsPosition(), QNode::setJointSpacePath(), QNode::setTaskSpacePath(), QNode::setToolControl()

### Community 66 - "Handover"
Cohesion: 0.25
Nodes (4): Execution contract, Handover, Keep loading/unloading exclusive until cargo and arm-clear acknowledgements., StationCellTests

### Community 67 - ".test_ros_wiring_stops_all_vehicles_when_transport_raises"
Cohesion: 0.16
Nodes (6): main(), flush(), now(), publish(), receive(), timer()

### Community 68 - "omy_3m/qnode.cpp"
Cohesion: 0.15
Nodes (7): string, vector, QNode::getCSVPath(), QNode::getPresentJointAngle(), QNode::getPresentKinematicsPosition(), QNode::setJointSpacePath(), QNode::setTaskSpacePath()

### Community 69 - "layout"
Cohesion: 0.12
Nodes (16): coordinate_system, coordinate_transform, fleet, geometry_revision, layout_id, nodes, resources, review_required (+8 more)

### Community 70 - "layout"
Cohesion: 0.12
Nodes (16): coordinate_system, coordinate_transform, fleet, geometry_revision, layout_id, nodes, resources, review_required (+8 more)

### Community 71 - "layout"
Cohesion: 0.12
Nodes (16): coordinate_system, coordinate_transform, fleet, geometry_revision, layout_id, nodes, resources, review_required (+8 more)

### Community 72 - "spring_actuator_controller.cpp"
Cohesion: 0.25
Nodes (13): State, CallbackReturn, InterfaceConfiguration, SpringActuatorController::command_interface_configuration(), SpringActuatorController::on_activate(), SpringActuatorController::on_cleanup(), SpringActuatorController::on_configure(), SpringActuatorController::on_deactivate() (+5 more)

### Community 73 - "gravity_compensation_controller.hpp"
Cohesion: 0.19
Nodes (12): controller_interface, float64_multi_array, frames, gravity_compensation_controller_parameters, hardware_interface_type_values, JntArray, map, realtime_buffer (+4 more)

### Community 74 - "StationRuntime"
Cohesion: 0.23
Nodes (3): StationRuntime, contract(), StationRuntimeTests

### Community 75 - "layout"
Cohesion: 0.15
Nodes (13): coordinate_system, coordinate_transform, fleet, geometry_revision, layout_id, nodes, resources, review_required (+5 more)

### Community 76 - "JointTrajectoryExecutor"
Cohesion: 0.22
Nodes (4): JointTrajectoryExecutor, main(), Node, Node to execute a joint trajectory.

### Community 77 - "ShapeDetectorNode"
Cohesion: 0.23
Nodes (3): Node, [V3] Adaptive Smoothing Engine., ShapeDetectorNode

### Community 78 - "motion"
Cohesion: 0.15
Nodes (13): max_speed, model, spawn_yaw, max_speed, model, spawn_yaw, max_speed, model (+5 more)

### Community 79 - "motion"
Cohesion: 0.15
Nodes (13): max_speed, model, spawn_yaw, max_speed, model, spawn_yaw, max_speed, model (+5 more)

### Community 80 - "motion"
Cohesion: 0.15
Nodes (13): max_speed, model, spawn_yaw, max_speed, model, spawn_yaw, max_speed, model (+5 more)

### Community 81 - "contract"
Cohesion: 0.17
Nodes (12): contract, demand_version, drain_end_s, expected_job_ids, fleet_size, layout_version, measurement_end_s, measurement_start_s (+4 more)

### Community 82 - "contract"
Cohesion: 0.17
Nodes (12): contract, demand_version, drain_end_s, expected_job_ids, fleet_size, layout_version, measurement_end_s, measurement_start_s (+4 more)

### Community 83 - "contract"
Cohesion: 0.17
Nodes (12): contract, demand_version, drain_end_s, expected_job_ids, fleet_size, layout_version, measurement_end_s, measurement_start_s (+4 more)

### Community 84 - "contract"
Cohesion: 0.17
Nodes (12): contract, demand_version, drain_end_s, expected_job_ids, fleet_size, layout_version, measurement_end_s, measurement_start_s (+4 more)

### Community 85 - "fleet-telemetry-gazebo-20260912-01/telemetry/manifest.json"
Cohesion: 0.18
Nodes (10): collector_sha256, created_at, expected_topics, odometry_topics, /burger_1/odom, /burger_2/odom, run_id, schema_version (+2 more)

### Community 86 - "container.sh"
Cohesion: 0.44
Nodes (10): enter_container(), get_current_version(), get_latest_version(), print_rmw_zenoh_notice(), print_update_notice(), container.sh script, show_help(), start_container() (+2 more)

### Community 87 - "launch_event_handlers"
Cohesion: 0.18
Nodes (4): generate_launch_description(), Launch file for AI teleoperation of OMX L for leader, OMX F for follower., Generate launch description for AI teleoperation., launch_event_handlers

### Community 88 - "main_window"
Cohesion: 0.29
Nodes (3): main_window, qapplication, qtgui

### Community 89 - "scenario"
Cohesion: 0.18
Nodes (11): lburger1, lburger2, lburger3, lburger4, lburger5, lburger6, scenario, ack_timeout_s (+3 more)

### Community 90 - "scenario"
Cohesion: 0.18
Nodes (11): lburger1, lburger2, lburger3, lburger4, lburger5, lburger6, scenario, ack_timeout_s (+3 more)

### Community 91 - "scenario"
Cohesion: 0.18
Nodes (11): lburger1, lburger2, lburger3, lburger4, lburger5, lburger6, scenario, ack_timeout_s (+3 more)

### Community 92 - "GraphPlant"
Cohesion: 0.18
Nodes (5): GraphPlant, Observe simulated occupancy/cargo separately from controller and event ledger., cases(), FleetMatrixTests, generated()

### Community 93 - "Grip.cc"
Cohesion: 0.20
Nodes (9): Node, atomic, detachablejoint, link, name, parententity, register, stringmsg (+1 more)

### Community 94 - "JointTrajectoryCommandBroadcaster::on_activate"
Cohesion: 0.22
Nodes (10): init_joint_data, use_all_available_interfaces, CallbackReturn, InterfaceConfiguration, JointTrajectoryCommandBroadcaster::command_interface_configuration(), JointTrajectoryCommandBroadcaster::on_activate(), JointTrajectoryCommandBroadcaster::on_configure(), JointTrajectoryCommandBroadcaster::on_deactivate() (+2 more)

### Community 95 - "test_station_events.py"
Cohesion: 0.33
Nodes (4): configuration(), finish_station(), Station state transitions supply timed harness evidence., StationEventTests

### Community 96 - "KeyboardController"
Cohesion: 0.31
Nodes (3): KeyboardController, main(), Node

### Community 97 - "KeyboardController"
Cohesion: 0.31
Nodes (3): KeyboardController, main(), Node

### Community 98 - "KeyboardController"
Cohesion: 0.31
Nodes (3): KeyboardController, main(), Node

### Community 99 - "FleetValidationPlan"
Cohesion: 0.50
Nodes (3): FleetValidationPlan, Advance a functional-validation fleet only after a successful gate., ValidationPromotionTests

### Community 100 - "KeyboardController"
Cohesion: 0.32
Nodes (3): KeyboardController, main(), Node

### Community 101 - "six-fleet-capture-20260912-01/telemetry/manifest.json"
Cohesion: 0.25
Nodes (7): collector_sha256, created_at, expected_topics, run_id, schema_version, scope, timing

### Community 102 - "six-fleet-capture-20260912-02/telemetry/manifest.json"
Cohesion: 0.25
Nodes (7): collector_sha256, created_at, expected_topics, run_id, schema_version, scope, timing

### Community 103 - "six-fleet-capture-20260912-03/telemetry/manifest.json"
Cohesion: 0.25
Nodes (7): collector_sha256, created_at, expected_topics, run_id, schema_version, scope, timing

### Community 104 - ".Configure"
Cohesion: 0.25
Nodes (6): Element, Entity, EntityComponentManager, EventManager, shared_ptr, UpdateInfo

### Community 105 - "main"
Cohesion: 0.29
Nodes (5): main(), at_target(), joints(), subscribe(), wait_for()

### Community 106 - "run_station_runtime.sh"
Cohesion: 0.25
Nodes (6): GZ_PARTITION, GZ_SIM_RESOURCE_PATH, PYTHONPATH, ROS_DOMAIN_ID, ROS_LOCALHOST_ONLY, run_station_runtime.sh script

### Community 107 - "odometry_topics"
Cohesion: 0.29
Nodes (7): odometry_topics, /burger_1/odom, /burger_2/odom, /burger_3/odom, /burger_4/odom, /burger_5/odom, /burger_6/odom

### Community 108 - "odometry_topics"
Cohesion: 0.29
Nodes (7): odometry_topics, /burger_1/odom, /burger_2/odom, /burger_3/odom, /burger_4/odom, /burger_5/odom, /burger_6/odom

### Community 109 - "odometry_topics"
Cohesion: 0.29
Nodes (7): odometry_topics, /burger_1/odom, /burger_2/odom, /burger_3/odom, /burger_4/odom, /burger_5/odom, /burger_6/odom

### Community 110 - "Fixed-station handover integration"
Cohesion: 0.29
Nodes (5): Fixed-station handover integration, Independent snapshot and replay, Verified smoke run and scene limits, Copy domain state independently of the event ledger., Score recorded handovers without claiming unimplemented safety observers.

### Community 111 - "main"
Cohesion: 0.57
Nodes (6): main(), deadline(), flush(), now(), publish(), receive()

### Community 112 - "sources"
Cohesion: 0.33
Nodes (6): sources, src/ssapang_map/worlds/ssapang_center.world, src/ssapang/src/graph.py, src/ssapang/src/left_burger_control_tower.cpp, src/ssapang/src/node.py, src/ssapang/src/right_burger_control_tower.cpp

### Community 113 - "ros2_service_run.sh"
Cohesion: 0.33
Nodes (5): COLCON_WS, ROS_DISTRO, ROS_DOMAIN_ID, S6_VERBOSITY, ros2_service_run.sh script

### Community 114 - "camera_realsense.launch.py"
Cohesion: 0.47
Nodes (5): duplicate_params(), generate_launch_description(), Launch realsense2_camera node., set_configurable_parameters(), rs_launch

### Community 115 - "sources"
Cohesion: 0.33
Nodes (6): sources, src/ssapang_map/worlds/ssapang_center.world, src/ssapang/src/graph.py, src/ssapang/src/left_burger_control_tower.cpp, src/ssapang/src/node.py, src/ssapang/src/right_burger_control_tower.cpp

### Community 116 - "sources"
Cohesion: 0.33
Nodes (6): sources, src/ssapang_map/worlds/ssapang_center.world, src/ssapang/src/graph.py, src/ssapang/src/left_burger_control_tower.cpp, src/ssapang/src/node.py, src/ssapang/src/right_burger_control_tower.cpp

### Community 117 - "sources"
Cohesion: 0.33
Nodes (6): sources, src/ssapang_map/worlds/ssapang_center.world, src/ssapang/src/graph.py, src/ssapang/src/left_burger_control_tower.cpp, src/ssapang/src/node.py, src/ssapang/src/right_burger_control_tower.cpp

### Community 118 - "Industrial parcel loading and unloading"
Cohesion: 0.33
Nodes (5): 3D 동작을 다시 보는 방법, Industrial parcel loading and unloading, Model limits and checks, Reproduce, Sequence and evidence

### Community 119 - "test_handover_processes.py"
Cohesion: 0.40
Nodes (4): Only use with children started in their own session., stop_process(), ProcessCleanupTests, Regression: unresponsive GUI cleanup must terminate without losing results.

### Community 120 - "docking_envelope"
Cohesion: 0.40
Nodes (5): approach_offset_m, scope, shelf_margin_m, stowed_robot_radius_m, docking_envelope

### Community 121 - "scenario"
Cohesion: 0.40
Nodes (5): lburger1, lburger2, scenario, fleet, jobs

### Community 123 - "docking_envelope"
Cohesion: 0.40
Nodes (5): approach_offset_m, scope, shelf_margin_m, stowed_robot_radius_m, docking_envelope

### Community 124 - "docking_envelope"
Cohesion: 0.40
Nodes (5): approach_offset_m, scope, shelf_margin_m, stowed_robot_radius_m, docking_envelope

### Community 125 - "docking_envelope"
Cohesion: 0.40
Nodes (5): approach_offset_m, scope, shelf_margin_m, stowed_robot_radius_m, docking_envelope

### Community 126 - "Industrial arm replacement and station heights"
Cohesion: 0.40
Nodes (4): Industrial arm replacement and station heights, Mounting and grasp geometry, Run inside amhs-fleet-review at the repository root, Verification, 2026-09-12

### Community 127 - "산업용 AGV 노드·그래프 간격"
Cohesion: 0.40
Nodes (4): 검증 결과와 범위, 배치 기준, 산업용 AGV 노드·그래프 간격, 재생성 및 3D 확인

### Community 128 - "Fleet replay promotion TDD evidence"
Cohesion: 0.40
Nodes (4): Coverage and checks, Fleet replay promotion TDD evidence, Journeys and guarantees, Remaining work

### Community 129 - "Physical model replacement TDD evidence"
Cohesion: 0.40
Nodes (4): GREEN, Live integration, Physical model replacement TDD evidence, RED

### Community 130 - "Robot-arm layout TDD evidence"
Cohesion: 0.40
Nodes (4): Coverage, Evidence, Robot-arm layout TDD evidence, User journey

### Community 131 - "Station handover integration TDD evidence"
Cohesion: 0.40
Nodes (4): Guarantees, Limits, RED and GREEN, Station handover integration TDD evidence

### Community 132 - "ROS station runtime evidence"
Cohesion: 0.40
Nodes (4): Actual container build and ROS check, Limits and running state, RED/GREEN and offline checks, ROS station runtime evidence

### Community 134 - "world"
Cohesion: 0.50
Nodes (4): world, file, invalid_pose_count, model_uris

### Community 135 - "kuka-arm-upstream/CONTRIBUTING.md"
Cohesion: 0.50
Nodes (3): Contributing, Issue tracking, Licensing

### Community 136 - "omy_ai.launch.py"
Cohesion: 0.50
Nodes (3): generate_launch_description(), Launch file for AI teleoperation of OMY L100 for leader, OMY F3M for follower., Generate launch description for AI teleoperation.

### Community 137 - "omy_ai_reverse.launch.py"
Cohesion: 0.50
Nodes (3): generate_launch_description(), Launch file for AI teleoperation of OMY F3M for leader, OMY L100 for follower., Generate launch description for AI teleoperation.

### Community 138 - "GravityCompensationController::update"
Cohesion: 0.50
Nodes (4): Duration, return_type, Time, GravityCompensationController::update()

### Community 139 - "SpringActuatorController::update"
Cohesion: 0.50
Nodes (4): Duration, return_type, Time, SpringActuatorController::update()

### Community 140 - "world"
Cohesion: 0.50
Nodes (4): world, file, invalid_pose_count, model_uris

### Community 141 - "lburger2"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger2

### Community 142 - "lburger4"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger4

### Community 143 - "lburger6"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger6

### Community 144 - "world"
Cohesion: 0.50
Nodes (4): world, file, invalid_pose_count, model_uris

### Community 145 - "lburger2"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger2

### Community 146 - "lburger4"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger4

### Community 147 - "lburger6"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger6

### Community 148 - "world"
Cohesion: 0.50
Nodes (4): world, file, invalid_pose_count, model_uris

### Community 149 - "lburger2"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger2

### Community 150 - "lburger4"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger4

### Community 151 - "lburger6"
Cohesion: 0.50
Nodes (4): max_speed, model, spawn_yaw, lburger6

### Community 152 - "ROS/Gazebo station acknowledgement runtime"
Cohesion: 0.50
Nodes (4): Node and topic contract, ROS/Gazebo station acknowledgement runtime, Run in the ROS development container, Verified execution

### Community 153 - "Warehouse 2D map TDD evidence"
Cohesion: 0.50
Nodes (3): Evidence, User journey, Warehouse 2D map TDD evidence

### Community 156 - "open_industrial_cell.sh"
Cohesion: 0.50
Nodes (3): GZ_PARTITION, GZ_SIM_RESOURCE_PATH, open_industrial_cell.sh script

### Community 158 - "validation"
Cohesion: 0.67
Nodes (3): validation, initial_vehicle_count, promotion_vehicle_counts

### Community 160 - "SpringActuatorController::formatVector"
Cohesion: 0.67
Nodes (3): string, vector, SpringActuatorController::formatVector()

## Knowledge Gaps
- **753 isolated node(s):** `collector_sha256`, `demand_version`, `drain_end_s`, `expected_job_ids`, `fleet_size` (+748 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1347 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Handover` connect `Handover` to `validation_harness.py`, `StationRuntime`, `Fixed-station handover integration`, `main`, `test_station_events.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Why does `JointTrajectoryCommandBroadcaster` connect `JointTrajectoryCommandBroadcaster` to `joint_trajectory_command_broadcaster.cpp`, `JointTrajectoryCommandBroadcaster::on_activate`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Why does `run_scenario()` connect `run_scenario` to `evaluate`, `.test_ros_wiring_stops_all_vehicles_when_transport_raises`, `validation_harness.py`, `industrial_layout.py`, `Fleet`, `graph.py`, `pathlib`, `GraphPlant`, `fleet_telemetry.py`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `Fleet` (e.g. with `FleetRuntime` and `run_scenario()`) actually correct?**
  _`Fleet` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `collector_sha256`, `demand_version`, `drain_end_s` to the rest of the system?**
  _753 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SegmentReservationBook` be split into smaller, more focused modules?**
  _Cohesion score 0.1341991341991342 - nodes in this community are weakly interconnected._
- **Should `evaluate` be split into smaller, more focused modules?**
  _Cohesion score 0.1246376811594203 - nodes in this community are weakly interconnected._