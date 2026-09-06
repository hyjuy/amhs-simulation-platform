# ROS1 layout import

The importer preserves the directed topology in `ssapang_ws/src/ssapang/src/graph.py`.
It reads Python literals with AST, never imports or executes ROS1 source.
The output is a draft layout contract, not a validated navigation map.

## Contract

- 462 graph nodes, 723 directed segments, 12 Burger vehicles (six per tower).
- 24 legacy charging station nodes from the two tower start arrays.
- Eight coordinate-only IDs are retained in `unused_coordinate_ids`, not made routable.
- Coordinates follow the actual dijkstra publisher: x = node[id][1], y = node[id][0].
- Segment ID is `from->to`; length is straight-line endpoint distance in meters.
  Original edge heading is preserved. No travel-time or speed assumption is made.
- Opposite directed edges share a `lane:A:B` candidate resource.
  Each arrival also references `node:B`. Capacities of one are provisional.
- Source SHA256 values cover graph, coordinates, both towers and world.
- World metadata inventories include URIs and pose field counts; this does not
  validate Gazebo loading or geometry.
- Fleet promotion metadata is 2, 4, 6, 8, 10, 12; this does not change the existing
  FleetValidationPlan default or activate a simulator launch configuration.

## Reproduce

From the repository root (PowerShell):

```powershell
$env:PYTHONPATH='ros2_ws/src/amhs_simulator'
python -m amhs_simulator.legacy_layout_import '<path-to-ssapang_ws>'
python -m unittest discover -s ros2_ws/src/amhs_simulator/test
```

The CLI emits JSON on stdout. The checked-in artifact is
`config/layouts/legacy-warehouse-ros1-v1.json` and needs no external ROS1 checkout
to be read by a future ROS2 adapter.

## Before driving vehicles

Confirm the graph frame against the Gazebo world and robot spawn poses.
Classify pickup/dropoff roles and Burger access restrictions in the shared graph
(which also contains Waffle topology). Validate swept-path conflicts, narrow
corridors, reservation acquisition/release semantics, vehicle footprint, speed,
and route reachability for the intended demand. Candidate resources currently
cover topological endpoints and lanes, not all geometric crossing conflicts.

This increment does not implement the central scheduler, live ROS2 adapter,
collision monitor, or a 99% completion demonstration.
