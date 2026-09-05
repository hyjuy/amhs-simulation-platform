# TDD evidence: staged fleet validation

User journeys were derived from the AMHS 2D validation requirement.

| Guarantee | Test | RED evidence | GREEN evidence |
| --- | --- | --- | --- |
| Functional validation begins at two AGVs | `test_starts_functional_validation_with_two_agvs` | `ModuleNotFoundError: amhs_simulator` | Passed via `python -m unittest discover -s test -p "test_*.py"` (3 tests) |
| A smaller starting fleet is rejected | `test_rejects_a_fleet_below_the_two_agv_baseline` | Same missing-module failure | Passed in the same command |
| The fleet only advances after a passing gate | `test_grows_through_explicit_stages_after_a_passing_gate` | Same missing-module failure | Passed in the same command |

Coverage could not be measured: `python -m coverage --version` reports that the module is not installed. No dependencies were installed.
