"""End-to-end fleet execution must retain existing harness reconciliation."""
import copy
import unittest

from amhs_simulator.fleet_validation import run_scenario
from amhs_simulator.validation_harness import Contract, Event, evaluate


def scenario():
    return {
        "layout": {
            "layout_id": "arbitrary-cycle",
            "nodes": [{"id": x} for x in ["a", "b", "c", "d", "e", "f"]],
            "segments": [{"id": str(i), "from": x, "to": y}
                         for i, (x, y) in enumerate(zip("abcdef", "bcdefa"))]},
        "fleet": {"one": "a", "two": "d"},
        "jobs": [{"id": "j1", "pickup": "b", "dropoff": "c", "at_s": 0},
                 {"id": "j2", "pickup": "e", "dropoff": "f", "at_s": 0}],
        "seed": 7, "measurement_end_s": 50, "drain_end_s": 60
    }


class FleetValidationTests(unittest.TestCase):
    def test_real_controller_events_reconcile_and_repeat(self):
        first = run_scenario(scenario())
        self.assertEqual(first, run_scenario(scenario()))
        self.assertEqual(first["status"], "PASS", first["errors"])
        self.assertEqual(first["metrics"]["completed"], 2)
        self.assertEqual(first["final_snapshot"], first["simulator_snapshot"])
        self.assertEqual(first["metrics"]["safety_incidents"],
                         {"collision": 0, "carrier_loss": 0, "deadlock": 0})
        self.assertTrue(first["execution"]["frames"])
        self.assertEqual(first["execution"]["scope"], "discrete_graph_simulation")

    def test_missing_ack_fails_harness_and_preserves_unfinished_work(self):
        raw = scenario()
        raw["faults"] = {"drop_move_ack": True}
        result = run_scenario(raw)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["metrics"]["completed"], 0)
        self.assertGreater(result["metrics"]["safety_incidents"]["deadlock"], 0)

    def test_cargo_loss_is_observed_and_snapshot_tampering_is_detected(self):
        raw = scenario()
        raw["faults"] = {"lose_cargo": True}
        result = run_scenario(raw)
        self.assertEqual(result["gates"]["safety"]["status"], "FAIL")
        self.assertGreater(result["metrics"]["safety_incidents"]["carrier_loss"], 0)
        result = run_scenario(scenario())
        snapshot = copy.deepcopy(result["simulator_snapshot"])
        snapshot["jobs"]["j1"]["state"] = "unfinished"
        replayed = evaluate(Contract(**result["contract"]),
                            [Event(**event) for event in result["events"]], snapshot)
        self.assertEqual(replayed["gates"]["integrity"]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
