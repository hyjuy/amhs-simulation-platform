# Station handover integration TDD evidence

Source: continuing the next delivery-plan step. Inspection found no transport
job lifecycle implementation, but an existing untracked test_station_cell.py
specified shared loading/unloading stations and cargo/arm-clear acknowledgements.
That pre-existing test was read and run, not edited or added to these commits.
Sub-agents implemented scene markers and independent snapshot comparison; the
root implemented timed handover events and ran integrated verification.

## Guarantees

| Behavior | Test target | Result |
| --- | --- | --- |
| Exclusive station/device ownership and cargo plus arm-clear interlocks | test_station_events.py; existing test_station_cell.py | PASS |
| Busy retries yield one measured wait; unload-clear creates completion | test_station_events.py | PASS |
| Independent domain state reconciles, incomplete jobs remain unfinished | test_station_events.py | PASS |
| Missing physical safety monitors never become an adapter PASS | test_station_events.py | PASS |
| Supplied snapshot disagreement fails integrity, including replay with tampered cached PASS | test_validation_snapshot.py | PASS |
| Two provisional static transport markers and two fixed arm markers preserve warehouse geometry | test_station_scene.py | PASS |

## RED and GREEN

Checkpoint `5368934` captured new tests on feat/agv-quarter-turn before production
changes. Station-event and scene tests failed with missing station_cell and
station_scene modules. The four snapshot tests reported failures=1/errors=4:
the evaluate keyword was unsupported and replay ignored captured state.

GREEN: all nine test_station*.py tests passed, including the three pre-existing
tests. All 33 test_validation*.py tests passed. The complete simulator package
then passed 56 tests in 0.965 seconds.

From the repository root in WSL, Python 3.14.4:

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ros2_ws/src/amhs_simulator python3 -m trace --count --summary --missing --coverdir artifacts/station-coverage --ignore-dir /usr/lib --module unittest discover -s ros2_ws/src/amhs_simulator/test -v
```

Standard-library trace line coverage: station_cell 98.0% (102 lines),
station_scene 94.3% (35 lines), validation_harness 95.5% (221 lines).
Branch and child-process coverage were not measured. Existing CLI subprocess
regressions ran in the full suite. Scoped git diff --check passed.

A separate state-machine smoke run wrote
artifacts/station-handover-20260907/run.json and replayed it identically:
completed=2, completion_rate=1, loading_wait_p95_s=5, integrity=PASS,
status=NOT_EVALUATED. SLAs and physical safety observers were not declared.

## Limits

This is timed domain execution with caller-supplied acknowledgements, not live
ROS/Gazebo actuation. The captured snapshot covers jobs and waits, not physical
poses or carrier identity. Scene geometry is illustrative and static, with
provisional station positions. No physical safety or fleet capacity claim is
made. See ../mes-analytics/station-handover.md and the delivery plan for remaining
ROS/Gazebo, station-mapping, safety-observer and seed/scenario integration.
