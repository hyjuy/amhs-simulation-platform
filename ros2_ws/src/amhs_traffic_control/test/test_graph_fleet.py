"""Graph-independent planning and acknowledged fleet execution contracts."""
import copy
import json
from pathlib import Path
import unittest

from amhs_traffic_control.graph import Graph
from amhs_traffic_control.planner import plan
from amhs_traffic_control.fleet import Fleet


def layout(nodes, pairs, **extra):
    return dict(nodes=[dict(id=n) for n in nodes],
                segments=[dict(id=str(i), **{"from": a, "to": b})
                          for i, (a, b) in enumerate(pairs)], **extra)


def bidirectional(nodes, pairs):
    return layout(nodes, [edge for a, b in pairs for edge in ((a, b), (b, a))])


def verify(test, graph, starts, goals, result):
    test.assertEqual(result.status, "PASS", result)
    positions = dict(starts)
    for tick in range(max(map(len, result.routes.values()), default=0)):
        used = set()
        for vehicle in sorted(starts):
            route = result.routes[vehicle]
            edge_id = route[tick] if tick < len(route) else None
            resources = graph.move_resources(positions[vehicle], edge_id)
            test.assertFalse(used & resources, (tick, vehicle, used & resources))
            used.update(resources)
            if edge_id is not None:
                edge = graph.edges[edge_id]
                test.assertEqual(edge.source, positions[vehicle])
                positions[vehicle] = edge.target
        test.assertEqual(len(set(positions.values())), len(positions))
    test.assertEqual(positions, goals)


class GraphTests(unittest.TestCase):
    def test_identifiers_direction_parallel_edges_and_input_detachment(self):
        raw = layout(["\ud55c:\ucd9c\ubc1c->", "\ub05d", "isolated"],
                     [("\ud55c:\ucd9c\ubc1c->", "\ub05d"), ("\ud55c:\ucd9c\ubc1c->", "\ub05d")])
        graph = Graph.from_dict(raw)
        raw["segments"].clear()
        self.assertEqual(graph.distance("\ud55c:\ucd9c\ubc1c->", "\ub05d"), 1)
        self.assertIsNone(graph.distance("\ub05d", "\ud55c:\ucd9c\ubc1c->"))
        verify(self, graph, {"v": "\ud55c:\ucd9c\ubc1c->"}, {"v": "\ub05d"},
               plan(graph, {"v": "\ud55c:\ucd9c\ubc1c->"}, {"v": "\ub05d"}))

    def test_invalid_graphs_fail_at_boundary(self):
        good = layout(["a", "b"], [("a", "b")])
        bads = [dict(nodes=[], segments=[])]
        for field, value in [("to", "missing"), ("capacity", 2),
                             ("length_m", float("nan")), ("length_m", -1),
                             ("resources", ["unknown"])]:
            bad = copy.deepcopy(good)
            bad["segments"][0][field] = value
            bads.append(bad)
        bad = copy.deepcopy(good)
        bad["nodes"].append(dict(id="a"))
        bads.append(bad)
        bad = copy.deepcopy(good)
        bad["segments"].append(copy.deepcopy(bad["segments"][0]))
        bads.append(bad)
        for raw in bads:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                Graph.from_dict(raw)

    def test_legacy_graph_loads_without_node_name_rules(self):
        root = Path(__file__).resolve().parents[4]
        raw = json.loads((root / "config/layouts/legacy-warehouse-ros1-v1.json").read_text())
        graph = Graph.from_dict(raw)
        self.assertEqual(len(graph.nodes), len(raw["nodes"]))
        self.assertEqual(len(graph.edges), len(raw["segments"]))

    def test_crossing_geometry_and_explicit_resources_are_exclusive(self):
        raw = layout(["w", "e", "s", "n"], [("w", "e"), ("s", "n")])
        for node, xy in zip(raw["nodes"], [(-1, 0), (1, 0), (0, -1), (0, 1)]):
            node.update(x=xy[0], y=xy[1])
        graph = Graph.from_dict(raw)
        self.assertTrue(graph.move_resources("w", "0") & graph.move_resources("s", "1"))
        verify(self, graph, {"v": "w", "u": "s"}, {"v": "e", "u": "n"},
               plan(graph, {"v": "w", "u": "s"}, {"v": "e", "u": "n"}))
        raw = layout(["a", "b", "c", "d"], [("a", "b"), ("c", "d")],
                     resources=[dict(id="lift", capacity=1)])
        for edge in raw["segments"]:
            edge["resources"] = ["lift"]
        graph = Graph.from_dict(raw)
        self.assertTrue(graph.move_resources("a", "0") & graph.move_resources("c", "1"))


class PlannerTests(unittest.TestCase):
    def test_swap_uses_side_pocket_without_head_on_or_vertex_collision(self):
        # Swap requires a genuine passing loop, not a dead-end pocket in a line.
        graph = Graph.from_dict(bidirectional(["a", "b", "p"], [("a", "b"), ("b", "p"), ("p", "a")]))
        starts, goals = {"v1": "a", "v2": "b"}, {"v1": "b", "v2": "a"}
        result = plan(graph, starts, goals)
        verify(self, graph, starts, goals, result)
        self.assertEqual(result, plan(graph, dict(reversed(list(starts.items()))), goals))

    def test_idle_vehicle_can_yield_but_locked_station_cannot(self):
        graph = Graph.from_dict(bidirectional(["a", "b", "c", "p"],
                                             [("a", "b"), ("b", "c"), ("b", "p")]))
        starts, goals = {"moving": "a", "idle": "b"}, {"moving": "c", "idle": "b"}
        verify(self, graph, starts, goals, plan(graph, starts, goals))
        result = plan(graph, starts, goals, locked=("idle",), max_steps=10, max_search=100)
        self.assertNotEqual(result.status, "PASS")
        self.assertEqual(result.routes, {})

    def test_unreachable_full_occupancy_and_search_budget(self):
        graph = Graph.from_dict(layout(["a", "b"], [("a", "b")]))
        self.assertEqual(plan(graph, {"v": "b"}, {"v": "a"}).status, "UNREACHABLE")
        graph = Graph.from_dict(bidirectional(["a", "b"], [("a", "b")]))
        self.assertEqual(plan(graph, {"x": "a", "y": "b"},
                              {"x": "b", "y": "a"}).status, "INFEASIBLE")
        graph = Graph.from_dict(layout(["a", "b", "c"], [("a", "b"), ("b", "c")]))
        result = plan(graph, {"x": "a"}, {"x": "c"}, max_steps=1)
        self.assertEqual(result.status, "SEARCH_LIMIT")
        self.assertFalse(result.routes)

    def test_bad_fleet_input_and_blocked_edges(self):
        graph = Graph.from_dict(bidirectional(["a", "b", "c"], [("a", "b"), ("b", "c")]))
        for starts, goals in [({"x": "a", "y": "a"}, {"x": "b", "y": "c"}),
                              ({"x": "a"}, {"y": "b"}), ({"x": "missing"}, {"x": "a"})]:
            with self.assertRaises(ValueError):
                plan(graph, starts, goals)
        result = plan(graph, {"x": "a"}, {"x": "c"}, blocked_edges={"0"})
        self.assertEqual(result.status, "UNREACHABLE")

    def test_sixteen_vehicles_on_independent_directed_corridors(self):
        nodes = [str(i) for i in range(32)]
        graph = Graph.from_dict(layout(nodes, [(str(i), str(i+16)) for i in range(16)]))
        starts = {"v"+str(i): str(i) for i in range(16)}
        goals = {"v"+str(i): str(i+16) for i in range(16)}
        verify(self, graph, starts, goals, plan(graph, starts, goals))


class FleetTests(unittest.TestCase):
    def fleet(self):
        graph = Graph.from_dict(bidirectional(["a", "b", "c", "d"],
                                             [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a")]))
        return Fleet(graph, {"v": "a", "u": "c"}, ack_timeout_s=5)

    def test_job_requires_arrival_and_both_handover_confirmations(self):
        fleet = self.fleet()
        fleet.submit("job", "a", "b", time_s=0)
        self.assertEqual(fleet.next_batch(time_s=0), [])
        with self.assertRaises(ValueError):
            fleet.confirm_transfer("job", cargo_confirmed=True, arm_clear=False, time_s=0)
        self.assertEqual(fleet.jobs["job"]["phase"], "loading")
        fleet.confirm_transfer("job", cargo_confirmed=True, arm_clear=True, time_s=1)
        batch = fleet.next_batch(time_s=1)
        command = next(c for c in batch if c["vehicle_id"] == "v")
        with self.assertRaises(ValueError):
            fleet.acknowledge(command["command_id"], "v", "a", stopped=True, time_s=2)
        fleet.acknowledge(command["command_id"], "v", "b", stopped=True, time_s=2)
        self.assertEqual(fleet.jobs["job"]["phase"], "unloading")
        self.assertIsNone(fleet.jobs["job"]["terminal_s"])
        fleet.confirm_transfer("job", cargo_confirmed=True, arm_clear=True, time_s=3)
        self.assertEqual(fleet.snapshot()["jobs"]["job"]["state"], "completed")
        self.assertIsNone(fleet.cargo["v"])

    def test_pending_batch_is_held_until_ack_and_timeout_never_frees_it(self):
        fleet = self.fleet()
        fleet.submit("job", "b", "a", time_s=0)
        batch = fleet.next_batch(time_s=0)
        self.assertTrue(batch)
        self.assertEqual(fleet.next_batch(time_s=1), [])
        self.assertEqual(fleet.positions, {"v": "a", "u": "c"})
        self.assertEqual(fleet.next_batch(time_s=6), [])
        self.assertEqual(fleet.status, "FAULTED")
        self.assertTrue(fleet.pending)
        self.assertTrue(any(e["kind"] == "deadlock" for e in fleet.events))

    def test_unreachable_job_accounted_and_unknown_duplicate_commands_rejected(self):
        graph = Graph.from_dict(layout(["a", "b"], []))
        fleet = Fleet(graph, {"v": "a"})
        fleet.submit("job", "a", "b", time_s=0)
        self.assertEqual(fleet.snapshot()["jobs"]["job"]["state"], "rejected")
        with self.assertRaises(ValueError):
            fleet.submit("job", "a", "a", time_s=1)
        with self.assertRaises(ValueError):
            fleet.acknowledge("unknown", "v", "b", stopped=True, time_s=1)
        with self.assertRaises(ValueError):
            fleet.next_batch(time_s=-1)

    def test_returned_state_cannot_mutate_controller(self):
        fleet = self.fleet()
        fleet.submit("j", "a", "b", time_s=0)
        fleet.positions["v"] = "invalid"
        fleet.jobs["j"]["phase"] = "completed"
        self.assertEqual(fleet.positions["v"], "a")
        self.assertEqual(fleet.jobs["j"]["phase"], "queued")


if __name__ == "__main__":
    unittest.main()
