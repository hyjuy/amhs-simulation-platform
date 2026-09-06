"""Legacy import keeps source coordinates and exposes migration blockers."""
import unittest
import contextlib
import io
import json
from pathlib import Path
import tempfile

from amhs_simulator.legacy_layout_import import build_layout, read_literal, import_workspace, main


class LegacyLayoutTests(unittest.TestCase):
    def test_swaps_ros1_coordinates_and_preserves_direction(self):
        result = build_layout({'A': {'B': 0}, 'B': {}},
                              {'A': [2, 3], 'B': [2, 4]}, {'v1': 'A'})
        self.assertEqual(result['nodes'][0]['x'], 3)
        self.assertEqual(result['nodes'][0]['y'], 2)
        self.assertEqual(result['segments'][0]['id'], 'A->B')
        self.assertEqual(result['segments'][0]['length_m'], 1)
        self.assertEqual(result['fleet'][0]['start_node'], 'A')

    def test_missing_coordinate_is_rejected(self):
        with self.assertRaises(ValueError):
            build_layout({'A': {'B': 0}}, {'A': [0, 0]}, {})



    def test_invalid_topology_and_coordinates_fail_closed(self):
        cases = [
            ({}, {}, {}),
            ({'A': {'B': 0}}, {'A': [0, 0], 'B': [1, 0]}, {}),
            ({'bad:id': {}}, {'bad:id': [0, 0]}, {}),
            ({'A': {}}, {'A': [0, 0]}, {'v': 'missing'}),
            ({'A': {}}, {'A': [0, 0]}, {'v': 'A', 'w': 'A'}),
            ({'A': {}}, {'A': [float('nan'), 0]}, {}),
            ({'A': {'A': 0}}, {'A': [0, 0]}, {}),
            ({'A': {'B': True}, 'B': {}}, {'A': [0, 0], 'B': [1, 0]}, {}),
            ({'A': {'B': 0}, 'B': {}}, {'A': [0, 0], 'B': [0, 0]}, {}),
        ]
        for graph, coordinates, fleet in cases:
            with self.subTest(graph=graph), self.assertRaises(ValueError):
                build_layout(graph, coordinates, fleet)

    def test_literal_reader_rejects_duplicate_keys_and_executable_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'graph.py'
            for source in ("graph = {'A': {}, 'A': {}}", "other = {}",
                           "graph = dict()", "graph = {}\ngraph = {}"):
                path.write_text(source, encoding='utf-8')
                with self.subTest(source=source), self.assertRaises(ValueError):
                    read_literal(path, 'graph')

    def test_opposite_directions_share_lane_resource(self):
        layout = build_layout({'A': {'B': 0}, 'B': {'A': 180}},
                              {'A': [0, 0], 'B': [0, 1]}, {})
        self.assertEqual(layout['segments'][0]['resources'][0],
                         layout['segments'][1]['resources'][0])

    def test_cli_imports_complete_workspace_deterministically(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / 'src/ssapang/src'
            folder.mkdir(parents=True)
            starts = [side + str(i) for side in ('L', 'R') for i in range(6)]
            (folder / 'graph.py').write_text('graph = ' + repr({n: {} for n in starts}))
            (folder / 'node.py').write_text('node = ' + repr({n: [i, 0] for i, n in enumerate(starts)}))
            for side, names in (('left', starts[:6]), ('right', starts[6:])):
                array = ','.join(json.dumps(n) for n in [''] + names)
                (folder / (side + '_burger_control_tower.cpp')).write_text(
                    'int robotCnt = 6; std::string startNode[7] = {' + array + '};')
            world = root / 'src/ssapang_map/worlds/ssapang_center.world'
            world.parent.mkdir(parents=True)
            world.write_text('<sdf><world><include><uri>model://shelf</uri>'
                             '<pose>0 0</pose></include></world></sdf>')
            result = import_workspace(root)
            self.assertEqual(len(result['fleet']), 12)
            self.assertEqual(result['world']['invalid_pose_count'], 1)
            self.assertEqual(len(result['sources']), 5)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                main([str(root)])
            self.assertEqual(json.loads(out.getvalue()), result)
            tower = folder / 'left_burger_control_tower.cpp'
            tower.write_text(tower.read_text().replace('robotCnt = 6', 'robotCnt = 5'))
            with self.assertRaises(ValueError):
                import_workspace(root)

    def test_checked_in_contract_has_resolvable_resources_and_twelve_starts(self):
        root = Path(__file__).resolve().parents[4]
        layout = json.loads((root / 'config/layouts/legacy-warehouse-ros1-v1.json').read_text())
        nodes = {n['id'] for n in layout['nodes']}
        resources = {r['id'] for r in layout['resources']}
        self.assertEqual(len(nodes), 462)
        self.assertEqual(len(layout['segments']), 723)
        self.assertEqual(len(layout['fleet']), 12)
        self.assertEqual(len({v['start_node'] for v in layout['fleet']}), 12)
        for vehicle in layout['fleet']:
            self.assertIn(vehicle['start_node'], nodes)
        for segment in layout['segments']:
            self.assertIn(segment['from'], nodes)
            self.assertIn(segment['to'], nodes)
            self.assertGreater(segment['length_m'], 0)
            self.assertTrue(set(segment['resources']) <= resources)
        self.assertEqual(layout['status'], 'DRAFT_REQUIRES_GEOMETRY_REVIEW')


if __name__ == '__main__':
    unittest.main()
