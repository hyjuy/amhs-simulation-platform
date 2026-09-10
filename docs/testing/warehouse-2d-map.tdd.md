# Warehouse 2D map TDD evidence

Source plan: journeys derived during this TDD run.

## User journey

As a fleet-control engineer, I load the imported warehouse layout as a deterministic 2D graph so that controller tests use the same nodes, directed segments and initial AGV positions as the map review.

## Evidence

RED:

```text
env PYTHONPATH=ros2_ws/src/amhs_simulator:ros2_ws/src/amhs_traffic_control python3 -m unittest ros2_ws/src/amhs_simulator/test/test_two_d_map.py -v
ModuleNotFoundError: No module named 'amhs_simulator.two_d_map'
```

GREEN:

```text
env PYTHONPATH=ros2_ws/src/amhs_simulator:ros2_ws/src/amhs_traffic_control python3 -m unittest ros2_ws/src/amhs_simulator/test/test_two_d_map.py -v
Ran 1 test ... OK
```

| # | Guaranteed behavior | Test | Type | Result |
