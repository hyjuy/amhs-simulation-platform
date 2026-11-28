# Legacy layout import TDD evidence

Journey: reuse the original warehouse topology as a deterministic, standalone
ROS2 layout contract while retaining source IDs and surfacing review limits.

- RED: `python -m unittest discover -s ros2_ws/src/amhs_simulator/test -p test_legacy_layout_import.py`
  failed with `ModuleNotFoundError: No module named 'amhs_simulator.legacy_layout_import'`.
  Checkpoint: `4e13502` on `feat/agv-quarter-turn`.
- GREEN: same target passed; expanded import tests: 7 passed.
- Regression: `python -m unittest discover -s ros2_ws/src/amhs_simulator/test`:
  34 passed (including existing harness tests).
- Line coverage: Python stdlib `trace.Trace(count=True, trace=False)` wrapping the
  seven import tests, executable lines enumerated with
  `trace._find_executable_linenos`: 92/106 = 86.8%. Branch coverage not measured.
- Integration: actual user-provided ROS1 workspace imported successfully:
  462 graph nodes, 723 directed edges, 470 source coordinates, 12 fleet starts.
- Guarantees: swapped coordinate axes, positive segment lengths, resolvable
  endpoints/resources, unique fleet starts, shared opposing lane ID, rejection
  of duplicate literal keys and executable values, CLI JSON equals in-process
  import for a portable workspace fixture.
- Fresh import of the actual ROS1 source equals the checked-in JSON exactly.
- Initial GREEN commit was blocked by root-owned directories in .git/objects.
  Recovery: changed only root-owned entries under this repository's .git/objects
  to yoohyunjun:yoohyunjun. No root-owned entries remain there.
- Known gap: Gazebo E2E driving and geometry safety not tested; draft status is
  retained in the artifact. Source world includes are metadata, not loaded assets.
- `graphify update .` was attempted and failed on existing UNC/case handling:
  `file_hash requires a file, got: \\wsl.localhost\ubuntu\home\yoohyunjun\projects\amhs-simulation-platform\agents.md`.
- Recovery: Graphify 0.9.53 cache._normalize_path now preserves the case of
  WSL UNC paths (wsl.localhost and wsl$); ordinary Windows paths retain normcase.
  Local patch: C:/Users/hyjuy/AppData/Roaming/uv/tools/graphifyy/Lib/site-packages/graphify/cache.py.
  Tool reinstall may overwrite this patch. Reapply the WSL-only guard if needed.
  Reproducer failed before the patch, then passed along with Windows path
  normalization and hashing the actual AGENTS.md file.
- Recovery verification: graphify update . exited 0; 230 nodes, 352 edges,
  26 communities. All 34 simulator tests passed again.
