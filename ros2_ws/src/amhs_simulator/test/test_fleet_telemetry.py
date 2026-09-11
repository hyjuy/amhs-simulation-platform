"""Collection evidence: persistence, exact transitions, censored waits and CLI."""
import csv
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
            rows = list(csv.DictReader((folder/"state_intervals.csv").open()))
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


if __name__ == "__main__":
    unittest.main()
