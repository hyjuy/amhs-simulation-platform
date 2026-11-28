# Robot-arm layout TDD evidence

## User journey

As a material-handling operator, I need a loading robot arm positioned beside
the source station so AGVs can collect carriers from a defined resource.

## Evidence

| Guarantee | Test command | RED evidence | GREEN evidence |
| --- | --- | --- | --- |
| `robot-arm-a` is at `(0, 2)` and serves `source-a` as a loading resource | `python -m unittest discover -s tests -p 'test_*.py' -v` | Failed because the `resources` entry was absent | Passed, 1 test |
| Existing interfaces, fleet gates, and segment reservations remain valid | Existing package unittest commands | Not applicable | Passed, 10 tests |

## Coverage

`python -m coverage --version` could not run because the `coverage` module is
not installed. Coverage remains a pre-merge check once the project toolchain
is available.
