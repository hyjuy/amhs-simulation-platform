# Layout preview verification

- RED: test_layout_preview.py failed with ModuleNotFoundError for
  amhs_simulator.layout_preview; checkpoint 6cd0c64.
- GREEN: python -m unittest discover -s ros2_ws/src/amhs_simulator/test:
  37 tests passed after adding CLI output/reproducibility coverage.
- Stdlib trace line coverage for layout_preview.py: 85/97 = 87.6%.
  Three overlay tests passed. Branch coverage was not measured.
- Contract test checks 462 nodes, 723 segments with arrow arms, 24 charging
  markers, 12 start markers, exact lburger1 coordinates and no collision elements.
- Container generation: bash sim/gazebo/run_layout_preview.sh --generate-only.
- Gazebo Jetty validation: gz sdf -k artifacts/layout-preview/world.sdf returned
  Valid. with exit 0.
- Live preview: amhs-layout-preview container running with WSLg; GUI loaded
  MinimalScene, GzSceneManager and EntityTree. World scene/state services visible
  under /world/amhs_layout_review.
- Screen pixels were not inspected by the agent; user visual confirmation pending.
  Qt/EGL warnings appeared, but no fatal error was observed.
- Graphify update succeeded: 251 nodes, 374 edges, 29 communities.
