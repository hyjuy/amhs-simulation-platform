# Graph Report - amhs-simulation-platform  (2026-09-06)

## Corpus Check
- 44 files · ~63,695 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 251 nodes · 374 edges · 29 communities (17 shown, 10 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 6 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- SegmentReservationBook
- InterfaceContractTest
- FleetValidationPlan
- evaluate
- MES Board: Requirements and Data Model
- AGVController
- verify-environment.sh
- LegacyLayoutTests
- build_world
- AMHS Simulation Platform
- Delivery plan
- Team environment standard
- AMHS validation harness: first increment
- AMHS harness TDD evidence
- Phase 1 foundation TDD evidence
- ROS1 layout import
- amhs_interfaces
- run_map_preview.sh
- AGENTS.md
- legacy-layout-import.tdd.md
- amhs_simulator/README.md
- amhs_simulator/TDD_EVIDENCE.md
- amhs_traffic_control/README.md
- amhs_traffic_control/TDD_EVIDENCE.md
- run_layout_preview.sh
- Gazebo layout review
- layout-preview.tdd.md

## God Nodes (most connected - your core abstractions)
1. `evaluate()` - 29 edges
2. `contract()` - 23 edges
3. `HarnessTests` - 22 edges
4. `successful_events()` - 17 edges
5. `event()` - 14 edges
6. `SegmentReservationBook` - 12 edges
7. `FleetValidationPlan` - 11 edges
8. `replay()` - 10 edges
9. `AGVController` - 9 edges
10. `MotionCommand` - 8 edges

## Surprising Connections (you probably didn't know these)
- `AGVControllerTests` --uses--> `CommandRejected`  [INFERRED]
  ros2_ws/src/amhs_simulator/test/test_agv_controller.py → ros2_ws/src/amhs_simulator/amhs_simulator/agv_controller.py
- `AGVControllerTests` --uses--> `MotionCommand`  [INFERRED]
  ros2_ws/src/amhs_simulator/test/test_agv_controller.py → ros2_ws/src/amhs_simulator/amhs_simulator/agv_controller.py
- `AGVControllerTests` --uses--> `AGVController`  [INFERRED]
  ros2_ws/src/amhs_simulator/test/test_agv_controller.py → ros2_ws/src/amhs_simulator/amhs_simulator/agv_controller.py
- `FleetValidationPlanTests` --uses--> `InvalidFleetSize`  [INFERRED]
  ros2_ws/src/amhs_simulator/test/test_validation_plan.py → ros2_ws/src/amhs_simulator/amhs_simulator/validation_plan.py
- `FleetValidationPlanTests` --uses--> `FleetValidationPlan`  [INFERRED]
  ros2_ws/src/amhs_simulator/test/test_validation_plan.py → ros2_ws/src/amhs_simulator/amhs_simulator/validation_plan.py

## Import Cycles
- None detected.

## Communities (29 total, 10 thin omitted)

### Community 0 - "SegmentReservationBook"
Cohesion: 0.16
Nodes (8): Traffic-safety primitives for 2D AMHS functional validation., Exclusive rail or lane-segment reservations for AGVs., Reserve a free segment; reject a conflicting AGV reservation., Release only a segment owned by the requesting AGV., Keep exactly one AGV as the owner of an occupied 2D segment., SegmentReservationBook, Behavioral tests for mutually exclusive 2D traffic segments., SegmentReservationBookTests

### Community 2 - "FleetValidationPlan"
Cohesion: 0.15
Nodes (11): Dependency-free domain primitives for 2D AMHS functional validation., FleetValidationPlan, InvalidFleetSize, ValueError, Fleet-size gates for repeatable 2D AGV validation., Return the AGV count of the active validation stage., Move to the next stage after its acceptance gate passes, if any., Raised when a validation plan does not start at two AGVs. (+3 more)

### Community 3 - "evaluate"
Cohesion: 0.13
Nodes (24): compare_runs(), Contract, evaluate(), Event, _gate(), _identifier(), _json_safe(), main() (+16 more)

### Community 4 - "MES Board: Requirements and Data Model"
Cohesion: 0.07
Nodes (25): MES Board, 2D model requirements, Policy experiment sequence, Principle, Promotion gate, Scale ladder, Staged 2D AGV Scale Validation, Clustered-control analysis (+17 more)

### Community 5 - "AGVController"
Cohesion: 0.15
Nodes (17): AGVController, CommandRejected, MotionCommand, MotionEvent, _normalize_heading(), ValueError, Deterministic command handling for the first 2D AGV motion primitive., A quarter-turn command addressed to one simulated AGV. (+9 more)

### Community 7 - "LegacyLayoutTests"
Cohesion: 0.24
Nodes (7): build_layout(), import_workspace(), main(), Import literal ROS1 topology without executing legacy code or requiring ROS., read_literal(), LegacyLayoutTests, Legacy import keeps source coordinates and exposes migration blockers.

### Community 8 - "build_world"
Cohesion: 0.31
Nodes (6): build_world(), element(), main(), Generate a static Gazebo review world from the imported ROS1 contract., LayoutPreviewTests, The overlay preserves layout coordinates and cannot alter vehicle physics.

### Community 9 - "AMHS Simulation Platform"
Cohesion: 0.22
Nodes (8): AMHS Simulation Platform, Delivery phases, Development environments, First-time team setup, Shared settings and rules, Team development standard, Verification, Workspace layout

### Community 10 - "Delivery plan"
Cohesion: 0.33
Nodes (5): Delivery plan, Phase 1 — deterministic 2D validation, Phase 2 — operational observability, Phase 3 — analytics shadow mode, Phase 4 — controlled feedback

### Community 11 - "Team environment standard"
Cohesion: 0.33
Nodes (5): Baseline, Current host gap, Shared rules, Team environment standard, Team setup

### Community 12 - "AMHS validation harness: first increment"
Cohesion: 0.33
Nodes (5): AMHS validation harness: first increment, Baseline comparison, Input contract, Metrics and gates, Minimal use and replay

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

### Community 26 - "run_layout_preview.sh"
Cohesion: 0.40
Nodes (4): GZ_SIM_RESOURCE_PATH, PATH, PYTHONPATH, run_layout_preview.sh script

### Community 27 - "Gazebo layout review"
Cohesion: 0.50
Nodes (3): Coordinate review, Gazebo layout review, What is displayed

## Knowledge Gaps
- **68 isolated node(s):** `verify-environment.sh script`, `run_layout_preview.sh script`, `PATH`, `PYTHONPATH`, `GZ_SIM_RESOURCE_PATH` (+63 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 128 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What connects `verify-environment.sh script`, `run_layout_preview.sh script`, `PATH` to the rest of the system?**
  _68 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `evaluate` be split into smaller, more focused modules?**
  _Cohesion score 0.12854609929078015 - nodes in this community are weakly interconnected._
- **Should `MES Board: Requirements and Data Model` be split into smaller, more focused modules?**
  _Cohesion score 0.06666666666666667 - nodes in this community are weakly interconnected._
- **Should `AGVController` be split into smaller, more focused modules?**
  _Cohesion score 0.14855072463768115 - nodes in this community are weakly interconnected._