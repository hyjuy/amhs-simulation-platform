"""Industrial layout spacing, shelf clearance and finite-footprint reservations."""
import copy
import json
import math
from itertools import combinations
from pathlib import Path
import unittest
from amhs_simulator.industrial_layout import build_layout, clearance_failures, add_clearances
from amhs_simulator.layout_preview import build_world
from amhs_traffic_control.graph import Graph

ROOT = Path(__file__).resolve().parents[4]
class IndustrialLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads((ROOT/"config/layouts/legacy-warehouse-ros1-v1.json").read_text())
        cls.layout = build_layout(cls.source, ROOT)
    def test_spacing_topology_and_source_preserved(self):
        before = copy.deepcopy(self.source)
        layout = self.layout
        self.assertEqual(layout["layout_id"], "industrial-warehouse-v1")
        self.assertEqual(len(layout["nodes"]), 462)
        self.assertEqual([(e["id"], e["from"], e["to"]) for e in layout["segments"]],
                         [(e["id"], e["from"], e["to"]) for e in self.source["segments"]])
        points = [n for n in layout["nodes"] if n["type"] != "shelf_dock"]
        nearest = min(math.hypot(a["x"]-b["x"], a["y"]-b["y"]) for a,b in combinations(points,2))
        self.assertGreaterEqual(nearest, 1.5-1e-9)
        self.assertEqual(layout["shelf_center_scale"], 3)
        self.assertEqual(len(layout["fleet"]), 6)
        self.assertEqual(before, self.source)
        with self.assertRaises(ValueError):
            build_layout(layout, ROOT)
    def test_geometry_clears_obstacles_for_entire_segment(self):
        path = ROOT/"sim/gazebo/worlds/legacy_warehouse.sdf"
        radius = self.layout["docking_envelope"]["clearance_radius_m"]
        self.assertGreater(len(clearance_failures(self.source, build_world(self.source, path), radius)), 0)
        self.assertEqual(clearance_failures(self.layout, build_world(self.layout, path), radius), [])
        nodes = {n["id"]:n for n in self.layout["nodes"]}
        for edge in self.layout["segments"]:
            a,b = nodes[edge["from"]],nodes[edge["to"]]
            self.assertAlmostEqual(edge["length_m"], math.hypot(a["x"]-b["x"],a["y"]-b["y"]), places=5)
    def test_parallel_lanes_and_nearby_waits_share_resources(self):
        layout = dict(nodes=[dict(id=k,x=x,y=y) for k,x,y in (("a",0,0),("b",2,0),("c",0,1),("d",2,1))],
                      segments=[dict(id="ab", **{"from":"a","to":"b"}),dict(id="cd", **{"from":"c","to":"d"})],
                      resources=[])
        add_clearances(layout, .71)
        graph = Graph.from_dict(layout)
        self.assertTrue(graph.move_resources("a","ab") & graph.move_resources("c","cd"))
        self.assertTrue(graph.move_resources("a",None) & graph.move_resources("c","cd"))
        self.assertTrue(graph.move_resources("a",None) & graph.move_resources("c",None))
if __name__ == "__main__":
    unittest.main()
