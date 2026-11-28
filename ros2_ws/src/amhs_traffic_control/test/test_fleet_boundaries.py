"""Execution boundaries and contention regressions."""
import unittest
from test_graph_fleet import bidirectional, layout, verify
from amhs_traffic_control.graph import Graph
from amhs_traffic_control.fleet import Fleet
from amhs_traffic_control.planner import plan


class BoundaryTests(unittest.TestCase):
    def test_late_ack_cannot_beat_the_watchdog_timer(self):
        graph = Graph.from_dict(layout(["a", "b", "c"], [("a", "b"), ("b", "c")]))
        fleet = Fleet(graph, {"v": "a"}, ack_timeout_s=2)
        fleet.submit("j", "b", "c", time_s=0)
        command = fleet.next_batch(time_s=0)[0]
        with self.assertRaises(ValueError):
            fleet.acknowledge(command["command_id"], "v", "b", stopped=True, time_s=3)
        self.assertEqual(fleet.positions["v"], "a")
        self.assertTrue(fleet.pending)
        self.assertEqual(fleet.status, "FAULTED")

    def test_demand_after_fault_is_rejected_but_still_accounted(self):
        graph = Graph.from_dict(layout(["a"], []))
        fleet = Fleet(graph, {"v": "a"})
        fleet.incident("carrier_loss", time_s=0)
        fleet.submit("late", "a", "a", time_s=1)
        self.assertEqual(fleet.snapshot()["jobs"]["late"]["state"], "rejected")
        self.assertEqual([e["kind"] for e in fleet.events],
                         ["carrier_loss", "requested", "rejected"])

    def test_sixteen_vehicles_share_one_hub_with_bounded_search(self):
        nodes = ["hub"]+[p+str(i) for i in range(16) for p in ("s", "g")]
        graph = Graph.from_dict(bidirectional(nodes, [(n, "hub") for n in nodes[1:]]))
        starts = {str(i): "s"+str(i) for i in range(16)}
        goals = {str(i): "g"+str(i) for i in range(16)}
        verify(self, graph, starts, goals, plan(graph, starts, goals, max_search=20000))

    def test_map_changes_wait_for_arrival_and_then_reroute(self):
        graph = Graph.from_dict(bidirectional(["a", "b", "c", "d"],
                                             [("a", "b"), ("b", "c"), ("a", "d"), ("d", "c")]))
        fleet = Fleet(graph, {"v": "a"})
        fleet.submit("j", "c", "a", time_s=0)
        fleet.block_edges({"0"}, time_s=0)
        command = fleet.next_batch(time_s=0)[0]
        self.assertEqual(command["target"], "d")
        with self.assertRaises(ValueError):
            fleet.block_edges(set(), time_s=0)
        fleet.acknowledge(command["command_id"], "v", "d", stopped=True, time_s=1)
        fleet.block_edges(set(), time_s=1)
        with self.assertRaises(ValueError):
            fleet.acknowledge(command["command_id"], "v", "d", stopped=True, time_s=1)


    def test_distinct_node_ids_cannot_hide_coincident_physical_starts(self):
        raw = layout(["a", "b"], [])
        for node in raw["nodes"]:
            node.update(x=0, y=0)
        with self.assertRaises(ValueError):
            Graph.from_dict(raw)


if __name__ == "__main__":
    unittest.main()
