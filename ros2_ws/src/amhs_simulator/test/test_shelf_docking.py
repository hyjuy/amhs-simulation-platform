"""Static shelf clearance and exclusive docking regression checks."""
import json
import math
from pathlib import Path
import unittest

from amhs_simulator.layout_preview import build_world
from amhs_simulator.shelf_docking import repair
from amhs_traffic_control.graph import Graph, _intersect
from amhs_traffic_control.planner import plan

ROOT = Path(__file__).resolve().parents[4]


class ShelfDockingTests(unittest.TestCase):
    def setUp(self):
        self.original = json.loads((ROOT/'config/layouts/legacy-warehouse-ros1-v1.json').read_text())
        self.layout = repair(self.original)

    def test_repair_is_idempotent_and_preserves_connectivity(self):
        self.assertEqual(repair(self.layout), self.layout)
        self.assertEqual([(e['id'], e['from'], e['to']) for e in self.original['segments']],
                         [(e['id'], e['from'], e['to']) for e in self.layout['segments']])
        docks = [n for n in self.layout['nodes'] if n['type'] == 'shelf_dock']
        self.assertEqual(len(docks), 72)
        node = next(n for n in docks if n['id'] == 'WBP0103')
        self.assertEqual(node['shelf_center'], dict(x=-5.3, y=-2.5))
        self.assertEqual((node['x'], node['y']), (-5.96, -2.5))

    def test_all_nodes_and_edges_clear_inflated_review_shelves(self):
        world = build_world(self.layout, ROOT/'sim/gazebo/worlds/legacy_warehouse.sdf')
        shelves = world.findall(".//model[@name='legacy_shelves']/link/collision")
        self.assertEqual(len(shelves), 64)
        nodes = {n['id']: n for n in self.layout['nodes']}
        for shelf in shelves:
            x, y, _, _, _, yaw = map(float, shelf.findtext('pose').split())
            sx, sy, _ = map(float, shelf.findtext('geometry/box/size').split())
            # Expanded rectangle conservatively contains the 0.40 m robot disk
            # plus 0.05 m clearance, including arbitrary robot yaw at a stop.
            hx, hy = sx/2+.45, sy/2+.45
            corners = [(-hx,-hy), (hx,-hy), (hx,hy), (-hx,hy)]
            def local(node):
                dx, dy = node['x']-x, node['y']-y
                return dx*math.cos(yaw)+dy*math.sin(yaw), -dx*math.sin(yaw)+dy*math.cos(yaw)
            points = {name: local(node) for name, node in nodes.items()}
            for name, (px, py) in points.items():
                self.assertFalse(abs(px) <= hx and abs(py) <= hy, (shelf.get('name'), name))
            for edge in self.layout['segments']:
                a, b = points[edge['from']], points[edge['to']]
                self.assertFalse(any(_intersect(a,b,corners[i],corners[(i+1)%4]) for i in range(4)),
                                 (shelf.get('name'), edge['id']))

    def test_docked_robot_blocks_approach_and_overlapping_starts(self):
        graph = Graph.from_dict(self.layout)
        self.assertTrue(graph.move_resources('WBP0103', None) &
                        graph.move_resources('BP0103', None))
        self.assertTrue(graph.move_resources('WBP0103', None) &
                        graph.move_resources('B0204', 'B0204->BP0103'))
        with self.assertRaisesRegex(ValueError, 'overlap'):
            plan(graph, {'a':'WBP0103', 'b':'BP0103'}, {'a':'WBP0103', 'b':'BP0103'})
        with self.assertRaisesRegex(ValueError, 'node resources'):
            bad = repair(self.layout)
            bad['nodes'][0]['resources'] = ['undeclared']
            Graph.from_dict(bad)


if __name__ == '__main__':
    unittest.main()
