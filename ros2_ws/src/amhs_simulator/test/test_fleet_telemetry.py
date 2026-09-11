"""Collection evidence: persistence, exact transitions, censored waits and CLI."""
import csv
import io
from contextlib import redirect_stdout, redirect_stderr
from types import SimpleNamespace
from unittest.mock import patch
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from amhs_simulator.fleet_telemetry import Journal, summarize, export_execution


class TelemetryTests(unittest.TestCase):
    def test_journal_is_flushed_and_never_overwrites_a_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"run"
            with Journal(folder, {"scope": "ros_observation"}) as log:
                log.record("/amhs/fleet/input", {"action": "arrive"}, 2)
                rows = [json.loads(s) for s in (folder/"events.jsonl").read_text().splitlines()]
                self.assertEqual(rows[0]["sequence"], 1)
                self.assertEqual(rows[0]["simulation_time_s"], 2)
                self.assertGreaterEqual(rows[0]["received_monotonic_s"], 0)
                with self.assertRaises(ValueError):
                    log.record("bad", {}, float("nan"))
            with self.assertRaises(FileExistsError):
                Journal(folder, {})
            self.assertEqual(len(rows), 1)

    def test_exact_transitions_keep_barrier_wait_and_censor_open_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"run"
            with Journal(folder, {"scope": "ros_observation"}) as log:
                for sequence, t, source, target in (
                        (1, 1, "IDLE", "WAITING_ROUTE"),
                        (2, 2, "WAITING_ROUTE", "MOVING"),
                        (3, 3, "MOVING", "WAITING_BARRIER"),
                        (4, 7, "WAITING_BARRIER", "WAITING_ROUTE")):
                    log.record("/amhs/fleet/transitions",
                               dict(vehicle_id="r1", sequence=sequence, time_s=t,
                                    **{"from": source, "to": target},
                                    reason="TEST", job_id="j1", command_id="c1"), t)
                log.record("/clock", {}, 9)
            report = summarize(folder)
            self.assertEqual(report["state_robot_seconds"]["WAITING_BARRIER"], 4)
            self.assertEqual(report["state_robot_seconds"]["WAITING_ROUTE"], 3)
            rows = list(csv.DictReader(io.StringIO((folder/"state_intervals.csv").read_text())))
            self.assertEqual(rows[-1]["censored"], "True")
            self.assertEqual(rows[-1]["duration_s"], "2")
            self.assertFalse(report["physical_safety_verified"])

    def test_clock_reset_and_missing_transition_are_not_silent(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"run"
            with Journal(folder, {"scope": "ros_observation",
                                  "expected_topics": ["/r1/odom"]}) as log:
                log.record("/clock", {}, 5)
                log.record("/clock", {}, 1)
                log.record("/amhs/fleet/transitions",
                           dict(vehicle_id="r1", sequence=8, time_s=1,
                                **{"from": "MOVING", "to": "WAITING_BARRIER"},
                                reason="ACK", job_id="j", command_id="c"), 1)
            report = summarize(folder)
            self.assertIn("/r1/odom", report["missing_topics"])
            self.assertTrue(report["data_quality_issues"])
            self.assertFalse(report["intervals_complete"])

    def test_export_retains_failed_run_and_unfinished_jobs(self):
        from amhs_simulator.fleet_validation import run_scenario
        from test_fleet_validation import scenario
        raw = scenario()
        raw["faults"] = {"drop_move_ack": True}
        result = run_scenario(raw)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"run"
            export_execution(result, folder)
            report = summarize(folder)
            self.assertEqual(report["scope"], "discrete_graph_simulation")
            self.assertEqual(report["validation_status"], "FAIL")
            self.assertGreater(report["metrics"]["unfinished"], 0)
            records = [json.loads(s) for s in (folder/"events.jsonl").read_text().splitlines()]
            self.assertTrue(any(r["topic"] == "/amhs/fleet/state" for r in records))
            self.assertEqual(report["metrics"], result["metrics"])
            self.assertFalse(report["physical_safety_verified"])

    def test_six_robot_cli_generates_reviewable_data(self):
        root = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"run"
            result = subprocess.run(
                [sys.executable, "-m", "amhs_simulator.fleet_telemetry", "simulate",
                 str(root/"data/scenarios/fleet-telemetry-six.json"), "--output", str(folder)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads((folder/"summary.json").read_text())
            self.assertEqual(report["metrics"]["completed"], 6)
            self.assertEqual(report["validation_status"], "PASS")
            self.assertEqual(report["fleet_size"], 6)
            self.assertTrue((folder/"wait_samples.csv").exists())
            self.assertTrue((folder/"execution.json").exists())


    def test_ros_subscriptions_preserve_clock_sensor_stamp_and_bad_input(self):
        from amhs_simulator.fleet_telemetry import record_ros, TOPICS
        from amhs_simulator.fleet_validation import run_scenario
        from test_fleet_validation import scenario
        subscriptions = {}
        class Node:
            def __init__(self, name):
                pass
            def get_parameter(self, name):
                return SimpleNamespace(value=True)
            def create_subscription(self, kind, topic, callback, qos):
                subscriptions[topic] = callback
            def get_clock(self):
                return SimpleNamespace(now=lambda: SimpleNamespace(nanoseconds=5_000_000_000))
            def get_logger(self):
                return SimpleNamespace(info=lambda text: None)
            def destroy_node(self):
                pass
        def convert(value):
            if isinstance(value, SimpleNamespace):
                return {k: convert(v) for k, v in vars(value).items()}
            return value
        def spin(node):
            subscriptions["/amhs/fleet/input"](SimpleNamespace(data="{"))
            subscriptions["/clock"](SimpleNamespace(clock=SimpleNamespace(sec=5, nanosec=0)))
            subscriptions["/one/odom"](SimpleNamespace(
                header=SimpleNamespace(stamp=SimpleNamespace(sec=4, nanosec=500_000_000)),
                pose=SimpleNamespace(x=1.2)))
            subscriptions["/amhs/fleet/state"](SimpleNamespace(data=json.dumps(
                {"jobs": {"j1": {"phase": "queued"}}, "diagnostics": {}})))
            subscriptions["/amhs/fleet/transitions"](SimpleNamespace(data="{}"))
            subscriptions["/amhs/fleet/commands"](SimpleNamespace(data='{"issued_s":"bad"}'))
            raise KeyboardInterrupt
        modules = {
            "rclpy": SimpleNamespace(init=lambda args: None, shutdown=lambda: None, spin=spin),
            "rclpy.node": SimpleNamespace(Node=Node),
            "rclpy.qos": SimpleNamespace(qos_profile_sensor_data=object()),
            "nav_msgs": SimpleNamespace(), "nav_msgs.msg": SimpleNamespace(Odometry=object),
            "rosgraph_msgs": SimpleNamespace(), "rosgraph_msgs.msg": SimpleNamespace(Clock=object),
            "std_msgs": SimpleNamespace(), "std_msgs.msg": SimpleNamespace(String=object),
            "rosidl_runtime_py": SimpleNamespace(),
            "rosidl_runtime_py.convert": SimpleNamespace(message_to_ordereddict=convert)}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = scenario()
            spec = run_scenario(raw)["contract"]
            config, contract, output = root/"scenario.json", root/"contract.json", root/"run"
            config.write_text(json.dumps(raw))
            contract.write_text(json.dumps(spec))
            with patch.dict(sys.modules, modules):
                record_ros(output, config, contract, ["one=/one/odom"], [])
                original = (output/"summary.json").read_bytes()
                with self.assertRaises(FileExistsError):
                    record_ros(output, config, contract, ["one=/one/odom"], [])
                self.assertEqual((output/"summary.json").read_bytes(), original)
                with self.assertRaises(ValueError):
                    record_ros(root/"invalid", config, contract, ["absent=/odom"], [])
            records = [json.loads(line) for line in (output/"events.jsonl").read_text().splitlines()]
            sensor = next(r for r in records if r["topic"] == "/one/odom")
            self.assertEqual(sensor["source_time_s"], 4.5)
            self.assertEqual(sensor["simulation_time_s"], 5)
            self.assertEqual(sensor["vehicle_id"], "one")
            self.assertIsNone(records[0]["simulation_time_s"])
            self.assertTrue(set(TOPICS) <= set(subscriptions))
            report = json.loads((output/"summary.json").read_text())
            self.assertGreaterEqual(len(report["data_quality_issues"]), 2)
            self.assertEqual(report["final_jobs"]["j1"]["phase"], "queued")

    def test_cli_export_summary_and_truncated_journal_recovery(self):
        from amhs_simulator.fleet_telemetry import main
        root = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            run = Path(tmp)/"run"
            self.assertEqual(main(["simulate", str(root/"data/scenarios/fleet-telemetry-six.json"),
                                   "--output", str(run)]), 0)
            exported = Path(tmp)/"exported"
            self.assertEqual(main(["export", str(run/"execution.json"), "--output", str(exported)]), 0)
            with (exported/"events.jsonl").open("a") as stream:
                stream.write('{"partial"')
            self.assertEqual(main(["summarize", str(exported)]), 0)
            report = json.loads((exported/"summary.json").read_text())
            self.assertFalse(report["intervals_complete"])
            self.assertEqual(report["metrics"]["completed"], 6)
            with self.assertRaises(SystemExit):
                main(["export", str(run/"execution.json"), "--output", str(run)])
            with self.assertRaises(SystemExit):
                main(["summarize", str(run), "--unknown"])


if __name__ == "__main__":
    unittest.main()
