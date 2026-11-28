# Industrial parcel loading and unloading

This isolated Gazebo cell exercises one 30 kg, 0.30 m cubic parcel, two KUKA KR50 R2100 arms, and one industrial AGV. The AGV deck and tables are 0.60 m high; each arm stands on a 0.60 m pedestal. The parcel dimensions remain a simulation assumption.

**Latest end-to-end status: PASS**, recorded in `artifacts/industrial-handover-20260913-02/check.json`, with `failures: []` and `cleanup_errors: []`. The final implementation completed the load-drive-unload cycle in **113.491 simulation seconds** from the baseline at 1.802 s to completion at 115.293 s. The parcel remained on the unloading table at (7.4802, -1.0006, 0.7500) m. This run verifies the distinct SDF entity names, persistent ROS executor, measured feedback, and corrected evidence-saving/process-cleanup flow together.

The earlier completed run `artifacts/industrial-handover-20260912-04/check.json` also passed at simulation time 114.584 s (113.452 s after its baseline). Its detailed measurements are retained below for comparison:

| Measured checkpoint | Simulation time (s) | Parcel observation |
| --- | ---: | --- |
| Loading lift | 21.971 | Center height 1.1847 m; loading arm attached |
| Released on AGV | 35.064 | Center height 0.7500 m; both arms detached |
| Loaded transport arrival | 80.487 | X = 7.4823 m; AGV moved 5.9853 m toward its 6 m target |
| Unloading lift | 101.355 | Center height 1.1852 m; unloading arm attached |
| Released on table | 111.705 | Position (7.4793, -0.9998, 0.7500) m |
| Retraction complete | 114.584 | Parcel remains on table; both arms detached |

The independent log review found 1,136 trajectory rows, including 451 loaded transport observations. During transport, the largest parcel-center displacement from the AGV deck's expected center was 8.38 mm; no sampled state had both arms attached. This establishes the simulated cycle under the stated model, not a real vacuum gripper or fleet certification.


A subsequent SDF naming fix gives the tool collision and visual distinct entity names. Its regression test first failed on the duplicate name and then passed with all four core checks. The regenerated `artifacts/industrial-handover-20260912-06/world.sdf` returned `Valid.` from `gz sdf -k`. Run 06 is **schema validation only**, not another physical cycle. The name-only fix preserves geometry and dynamics; run 04 is retained as the first completed runtime evidence.

Run 05 completed the GUI motion sequence at simulation time 115.725 s, but process cleanup then timed out before the final check and trajectory artifacts were saved. It is not recorded as a second completed PASS run. Run 04 is retained as the first completed evidence; prior artifacts were not rewritten.

The cleanup regression now passes: a child process that ignores SIGINT and SIGTERM is stopped with bounded SIGKILL escalation, and repeated cleanup is supported. The runner saves measurement evidence before process-group cleanup, then records any cleanup errors.

GUI run 07 ended with FAIL during loaded transport at simulation time 64.369 s. The recorded error was `TimeoutError: Handover runtime stopped or exceeded 900 seconds`. The interval between the world and final-check file modification times was 914.860 s, consistent with the 900 s wall-time limit plus startup/cleanup overhead; because that error combined process exit and timeout, it does not conclusively distinguish the two causes. The cargo remained on the AGV at the last measurement. Its `cleanup_errors` list was empty and no run-07 processes remained, confirming successful cleanup. The user confirmed seeing motion in the GUI; this is not a completed GUI-cycle acceptance result.

The headless repeat `artifacts/industrial-handover-20260913-01` also reached its 900 s wall-time limit after reaching the unloading-lift checkpoint at simulation time 101.525 s; it did not complete.

The runner now registers its ROS node with one persistent `SingleThreadedExecutor` instead of repeatedly adding and removing it through the convenience `rclpy.spin_once(node)` call. This avoids that repeated registration; no performance improvement has yet been measured. The repeat in `artifacts/industrial-handover-20260913-02` with a 3600 s wall-time limit passed and saved its complete measurement artifacts without cleanup errors. This completed headless run does not change the GUI-specific limitations recorded above.

## Reproduce

Run from the repository root in the existing ROS container. The installed ROS Lyrical / Gazebo Sim 10 vendor development packages and NumPy are sufficient; no new dependencies were installed.

```sh
docker exec amhs-fleet-review bash -lc "source /opt/ros/lyrical/setup.bash && cmake -S sim/gazebo/plugins/grip -B artifacts/grip-plugin-build && cmake --build artifacts/grip-plugin-build -j2"
docker exec amhs-fleet-review bash -lc "source /opt/ros/lyrical/setup.bash && python3 sim/gazebo/check_industrial_handover.py --wall-timeout 3600 --output artifacts/industrial-handover-new-run"
```

Use a **fresh output directory** for each run. Add `--gui` to the Python command to observe the cycle in 3D. `--wall-timeout SECONDS` overrides the wall-clock deadline; defaults are 3600 s for GUI runs and 900 s for headless runs. Simulation timestamps and wall-clock duration are different. The runner uses an isolated Gazebo partition and ROS domain 86, and stops its own processes on exit. Do not run two handover runners simultaneously on the same ROS domain.

## Sequence and evidence

The generated `plan.json` contains 17 stages: loading approach, contact, grasp, lift, move over AGV, lower, release, retract; loaded AGV drive; unloading approach, contact, grasp, lift, move over table, lower, release, retract. The vehicle drives 6 m through velocity commands. Its cargo is supported by deck contact during transport, without an attachment to the AGV.

The runner checks measured joint positions and velocities, TCP target convergence, measured parcel and vehicle poses, attachment state changes, support positions after release, and cargo retention during driving. Completion is assessed from observations rather than issued commands.

Each output directory contains:

- `world.sdf`, `bridge.json`, `plan.json`, `review.config`: reproducible scene, interfaces and motion targets.
- `progress.json`: completed measurement checkpoints while the run is active.
- `samples.json` and `trace.json`: checkpoint and trajectory observations, simulation times, parcel/vehicle poses, measured joints, TCP estimates and attachment states.
- `check.json`: final status, failures and verification scope; `gazebo.log` and `bridge.log`: runtime diagnostics.

Required acceptance checkpoints are `baseline`, `loaded_lift`, `loaded_on_agv`, `transported`, `unloaded_lift`, `unloaded_on_table`, and `complete`, with intermediate transport samples.

The runner publishes commands at 20 Hz of simulation time. Its settling feedback integrates measured joint error into a bounded position-command bias (maximum +/-0.08 rad), with joint-limit clamping in the settling loop. The original native PID gains, effort limits and 1 ms physics step are retained. Gazebo's unspecified integral-output limits default to +/-1; that clamp is a likely contributor to the observed gravity-dependent steady-state error before the outer correction was added. The correction changes commanded positions through feedback; it does not set measured joint or parcel poses. See the [Gazebo joint controller parameters](https://gazebosim.org/api/sim/10/classgz_1_1sim_1_1systems_1_1JointPositionController.html).


## Model limits and checks

The 3 kg tool is an **ideal vacuum attachment surrogate**. Its fixed mount places the contact TCP 0.12 m along the tool's local Z axis. `Grip.cc` starts detached and creates/removes Gazebo's native detachable fixed-joint component on command. The runner gates attachment on TCP proximity and existing ownership. This does not simulate vacuum pressure, cup seal, leakage, cardboard deformation, friction gripping, or a certified end-effector payload limit. No runtime parcel teleportation is used.

`arm_clear` is a **TCP clearance proxy** based on measured arm configuration; it is not a whole-arm swept-volume or collision certification. The arm meshes retain their collision geometry. This cell does not yet integrate six-AGV scheduling or the enlarged warehouse graph.

The following checks passed separately:

| Check | Result and scope |
| --- | --- |
| Existing station tests | 14 passed; station/state-machine contracts |
| Existing industrial arm tests | 4 passed; arm/AGV geometry and scene wiring |
| Handover acceptance validator | 4 passed; synthetic observation acceptance and rejection |
| Handover core tests | 4 passed; all planned IK targets and limits, tool geometry/inertia, observation wiring and transfer order |
| Process cleanup regression | 1 passed; bounded process termination with SIGINT/SIGTERM ignored, and repeated cleanup |

Run the core checks with `docker exec amhs-fleet-review python3 sim/gazebo/test_industrial_handover_core.py`. These tests supplement the separately measured Gazebo end-to-end result. During a moving-arm inspection, independently observed Gazebo tool poses and joint-based FK agreed within approximately 1.8 mm; the streams were not synchronized.

Gazebo's built-in detachable-joint system starts attached, which is unsuitable for two initially empty grippers sharing one parcel. The small local plugin retains the native constraint mechanism while starting detached. See the [Gazebo Sim 10 reference](https://gazebosim.org/api/sim/10/classgz_1_1sim_1_1systems_1_1DetachableJoint.html).

## 3D 동작을 다시 보는 방법

Gazebo만 실행하거나 노드·그래프 미리보기에서 재생 버튼을 누르는 것으로는 적재·하역 제어기가 실행되지 않는다. 현재 테스트가 종료된 후 PowerShell에서 다음 명령을 실행한다.

```powershell
docker exec amhs-fleet-review bash -lc "source /opt/ros/lyrical/setup.bash && python3 sim/gazebo/check_industrial_handover.py --gui --output artifacts/watch-handover-01"
```

매 실행마다 출력 경로의 `01`을 `02`처럼 변경한다. 열린 창에는 `loading_arm`, `unloading_arm`, `agv_1`, `parcel_30kg`가 있으며 적재·이동·하역이 자동 시작된다. 완료 후 결과를 저장하고 이 테스트의 창과 프로세스를 종료한다. 기존 미리보기 창과 혼동되면 개체 목록과 그리퍼가 있는지 확인한다.
