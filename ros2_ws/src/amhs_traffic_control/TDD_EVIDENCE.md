# TDD evidence: exclusive segment reservations

User journeys were derived from the 2D AGV traffic-safety requirement.

| Guarantee | Test | RED evidence | GREEN evidence |
| --- | --- | --- | --- |
| An AGV can reserve a free segment | `test_first_agv_can_reserve_an_available_segment` | `ModuleNotFoundError: amhs_traffic_control` | Passed via `python -m unittest discover -s test -p "test_*.py"` (4 tests) |
| A conflicting AGV is blocked | `test_second_agv_cannot_enter_an_occupied_segment` | Same missing-module failure | Passed in the same command |
| The owner can release the segment | `test_owner_can_release_a_segment_for_the_next_agv` | Same missing-module failure | Passed in the same command |
| A non-owner cannot release it | `test_non_owner_cannot_release_an_occupied_segment` | Same missing-module failure | Passed in the same command |

Coverage could not be measured: `python -m coverage --version` reports that the module is not installed. No dependencies were installed.
