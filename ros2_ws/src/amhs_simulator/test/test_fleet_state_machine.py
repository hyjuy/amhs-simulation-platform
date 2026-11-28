"""2D and ROS-facing adapters expose the same guarded state machine."""
import json
from pathlib import Path
import tempfile
import unittest

from amhs_simulator.fleet_validation import run_scenario, replay_execution
from amhs_simulator.fleet_runtime import FleetRuntime
from amhs_simulator.validation_harness import Contract
from test_fleet_validation import scenario


class FleetStateIntegrationTests(unittest.TestCase):
    def test_2d_frames_and_replay_include_state_transitions(self):
        result = run_scenario(scenario())
        self.assertEqual(result["status"], "PASS")
        execution = result["execution"]
        self.assertTrue(execution["transitions"])
        self.assertEqual(execution["state_machine_version"], 1)
        self.assertEqual(execution["frames"][0]["diagnostics"]["robots"]["one"]["state"], "MOVING")
        self.assertEqual(execution["final_diagnostics"]["robots"]["one"]["state"], "CLOSED")
        self.assertTrue(any(t["to"] == "LOADING" for t in execution["transitions"]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"run.json"
            path.write_text(json.dumps(result))
            self.assertEqual(replay_execution(path), result)
            result["execution"]["transitions"][0]["reason"] = "tampered"
            path.write_text(json.dumps(result))
            with self.assertRaises(ValueError):
                replay_execution(path)

    def test_runtime_exposes_same_states_and_incremental_transitions(self):
        raw = scenario()
        contract = run_scenario(raw)["contract"]
        contract["safety_monitors"] = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"run.json"
            runtime = FleetRuntime(raw, Contract(**contract), path)
            accepted = runtime.command(json.dumps(dict(action="submit",job_id="j1",pickup="b",dropoff="c")),1)
            self.assertTrue(accepted["accepted"])
            self.assertEqual(accepted["diagnostics"]["robots"]["one"]["state"], "MOVING")
            moves = runtime.drain_commands()
            c = next(c for c in moves if c["action"] == "move")
            transitions = runtime.drain_transitions()
            self.assertTrue(transitions)
            self.assertEqual(runtime.drain_transitions(), [])
            reply = runtime.command(json.dumps(dict(action="arrive", command_id=c["command_id"],
                vehicle_id=c["vehicle_id"], node_id=c["target"], stopped=True)),2)
            self.assertTrue(reply["accepted"])
            self.assertEqual(reply["diagnostics"]["robots"]["one"]["state"], "LOADING")
            runtime.tick(40)
            self.assertEqual(runtime.control.diagnostics()["fault"]["reason"], "TRANSFER_TIMEOUT")
            self.assertTrue(all(c["action"] == "stop" for c in runtime.drain_commands()))
            runtime.tick(60)
            saved = json.loads(path.read_text())
            self.assertTrue(saved["execution"]["transitions"])
            self.assertEqual(saved["execution"]["final_diagnostics"]["robots"]["one"]["state"], "CLOSED")

    def test_historical_execution_artifact_can_still_be_replayed(self):
        result = run_scenario(scenario())
        for key in ("transitions", "final_diagnostics", "state_machine_version"):
            result["execution"].pop(key)
        for frame in result["execution"]["frames"]:
            frame.pop("diagnostics")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"old.json"
            path.write_text(json.dumps(result))
            self.assertEqual(replay_execution(path), result)


if __name__ == "__main__":
    unittest.main()
