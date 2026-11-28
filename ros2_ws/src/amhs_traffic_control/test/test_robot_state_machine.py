"""Shared robot execution states must explain commands, barriers and stalls."""
import unittest

from amhs_traffic_control.fleet import Fleet
from amhs_traffic_control.graph import Graph
from test_graph_fleet import layout


class RobotStateTests(unittest.TestCase):
    def test_guarded_transitions_clock_and_detached_history(self):
        from amhs_traffic_control.robot_state import RobotStateMachine
        machine = RobotStateMachine("v")
        with self.assertRaises(ValueError):
            machine.apply("loaded", time_s=0)
        machine.apply("assign", time_s=1, job_id="j")
        machine.apply("move", time_s=1, command_id="c")
        before = machine.snapshot()
        with self.assertRaises(ValueError):
            machine.apply("arrive", time_s=.5)
        with self.assertRaises(ValueError):
            machine.apply("unknown", time_s=2)
        self.assertEqual(machine.snapshot(), before)
        machine.apply("arrive", time_s=2, command_id="c")
        machine.apply("release", time_s=2)
        machine.apply("load", time_s=2)
        machine.apply("loaded", time_s=3)
        machine.apply("unload", time_s=3)
        machine.apply("unloaded", time_s=4)
        machine.apply("close", time_s=5)
        with self.assertRaises(ValueError):
            machine.apply("move", time_s=6)
        self.assertEqual(machine.snapshot()["state"], "CLOSED")
        history = machine.history
        history[0]["to"] = "tampered"
        self.assertNotEqual(machine.history[0]["to"], "tampered")

    def test_acknowledged_robot_waits_for_whole_barrier_and_resources_remain(self):
        graph = Graph.from_dict(layout("abcdef", [("a","b"),("b","c"),("d","e"),("e","f")]))
        fleet = Fleet(graph, {"one":"a", "two":"d"}, ack_timeout_s=2)
        fleet.submit("j1", "b", "c", time_s=0)
        fleet.submit("j2", "e", "f", time_s=0)
        batch = fleet.next_batch(time_s=0)
        first, second = batch
        held = fleet.diagnostics()["barrier"]
        self.assertEqual(len(held), 2)
        fleet.acknowledge(first["command_id"], first["vehicle_id"], first["target"], stopped=True, time_s=1)
        diag = fleet.diagnostics()
        self.assertEqual(diag["robots"]["one"]["state"], "WAITING_BARRIER")
        self.assertEqual(diag["robots"]["two"]["state"], "MOVING")
        self.assertEqual(diag["barrier"], held)
        self.assertEqual(fleet.next_batch(time_s=1), [])
        fleet.next_batch(time_s=3)
        diag = fleet.diagnostics()
        self.assertEqual(diag["fault"]["reason"], "ACK_TIMEOUT")
        self.assertEqual(diag["fault"]["pending_command_ids"], [second["command_id"]])
        self.assertEqual(diag["barrier"], held)
        self.assertTrue(all(r["state"] == "FAULTED" for r in diag["robots"].values()))

    def test_confirmations_drive_lifecycle_and_invalid_ack_does_not_advance(self):
        graph = Graph.from_dict(layout("ab", [("a","b")]))
        fleet = Fleet(graph, {"v":"a"})
        fleet.submit("j", "a", "b", time_s=0)
        fleet.next_batch(time_s=0)
        self.assertEqual(fleet.diagnostics()["robots"]["v"]["state"], "LOADING")
        with self.assertRaises(ValueError):
            fleet.confirm_transfer("j", cargo_confirmed=True, arm_clear=False, time_s=1)
        self.assertEqual(fleet.diagnostics()["robots"]["v"]["state"], "LOADING")
        fleet.confirm_transfer("j", cargo_confirmed=True, arm_clear=True, time_s=1)
        c = fleet.next_batch(time_s=1)[0]
        transitions = fleet.transitions
        with self.assertRaises(ValueError):
            fleet.acknowledge(c["command_id"], "v", "a", stopped=True, time_s=2)
        self.assertEqual(fleet.transitions, transitions)
        fleet.acknowledge(c["command_id"], "v", "b", stopped=True, time_s=2)
        self.assertEqual(fleet.diagnostics()["robots"]["v"]["state"], "UNLOADING")
        fleet.confirm_transfer("j", cargo_confirmed=True, arm_clear=True, time_s=3)
        self.assertEqual(fleet.diagnostics()["robots"]["v"]["state"], "IDLE")
        self.assertIsNone(fleet.cargo["v"])
        self.assertTrue(any(t.get("command_id") == c["command_id"] for t in fleet.transitions))
        fleet.close(time_s=4)
        self.assertEqual(fleet.diagnostics()["robots"]["v"]["state"], "CLOSED")

    def test_search_failure_exposes_shared_goal_resource_without_claiming_deadlock(self):
        raw = layout("abd", [("a","b")], resources=[dict(id="dock",capacity=1)])
        for node in raw["nodes"]:
            if node["id"] in ("b","d"):
                node["resources"] = ["dock"]
        fleet = Fleet(Graph.from_dict(raw), {"v":"a","parked":"d"}, max_search=30, max_steps=5, ack_timeout_s=2)
        fleet.submit("j", "a", "b", time_s=0)
        fleet.next_batch(time_s=0)
        fleet.confirm_transfer("j", cargo_confirmed=True, arm_clear=True, time_s=1)
        self.assertEqual(fleet.next_batch(time_s=1), [])
        diag = fleet.diagnostics()
        self.assertEqual(diag["planner"]["status"], "SEARCH_LIMIT")
        self.assertTrue(diag["planner"]["reason"])
        self.assertEqual(diag["planner"]["goal_conflicts"],
                         [dict(vehicles=["parked","v"], resources=[["zone","dock"]])])
        self.assertEqual(diag["robots"]["v"]["reason"], "SEARCH_LIMIT")
        self.assertIsNone(diag["fault"])
        diag["planner"]["goals"]["v"] = "tampered"
        self.assertEqual(fleet.diagnostics()["planner"]["goals"]["v"], "b")
        before = fleet.transitions
        fleet.next_batch(time_s=2)
        self.assertEqual(fleet.transitions, before)
        fleet.next_batch(time_s=4)
        self.assertEqual(fleet.diagnostics()["fault"]["reason"], "PROGRESS_TIMEOUT")
        self.assertEqual(fleet.diagnostics()["fault"]["planner"]["status"], "SEARCH_LIMIT")

    def test_late_ack_and_station_timeout_are_distinguishable(self):
        graph = Graph.from_dict(layout("ab", [("a","b")]))
        fleet = Fleet(graph, {"v":"a"}, ack_timeout_s=2)
        fleet.submit("j", "b", "b", time_s=0)
        c = fleet.next_batch(time_s=0)[0]
        with self.assertRaises(ValueError):
            fleet.acknowledge(c["command_id"], "v", "b", stopped=True, time_s=3)
        self.assertEqual(fleet.diagnostics()["fault"]["reason"], "ACK_TIMEOUT")
        fleet = Fleet(graph, {"v":"a"}, ack_timeout_s=2)
        fleet.submit("j", "a", "b", time_s=0)
        fleet.next_batch(time_s=0)
        fleet.next_batch(time_s=3)
        self.assertEqual(fleet.diagnostics()["fault"]["reason"], "TRANSFER_TIMEOUT")
        self.assertEqual(fleet.diagnostics()["fault"]["robots"]["v"]["state"], "LOADING")


if __name__ == "__main__":
    unittest.main()
