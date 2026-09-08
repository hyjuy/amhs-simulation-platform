"""The overlay preserves layout coordinates and cannot alter vehicle physics."""
import json
import math
import contextlib
import io
import tempfile
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from amhs_simulator.layout_preview import build_world, main

ROOT = Path(__file__).resolve().parents[4]


class LayoutPreviewTests(unittest.TestCase):
    def test_full_overlay_counts_coordinates_and_no_collisions(self):
        layout = json.loads((ROOT / 'config/layouts/legacy-warehouse-ros1-v1.json').read_text())
        root = build_world(layout, ROOT / 'sim/gazebo/worlds/legacy_warehouse.sdf', overlay=True)
        self.assertEqual(len(root.findall(".//model[@name='qr_nodes']/link/visual")), 462)
        self.assertEqual(len(root.findall(".//model[@name='directed_routes']/link/visual")), 723 * 3)
        self.assertEqual(len(root.findall(".//model[@name='charging_stations']/link/visual")), 24)
        starts = root.findall(".//model[@name='fleet_starts']/link/visual")
        self.assertEqual(len(starts), 12)
        left = next(v for v in starts if v.get('name') == 'lburger1')
        self.assertEqual(left.findtext('pose').split()[:2], ['-11.5', '-1.5'])
        self.assertEqual(root.findall(".//model[@name='fleet_starts']//collision"), [])
        self.assertTrue(all(m.findtext('static') == 'true' for m in root.findall('.//model')))
        self.assertGreater(len(root.findall(".//model[@name='legacy_shelves']/link/visual")), 0)
        ET.fromstring(ET.tostring(root))

    def test_missing_endpoint_rejected(self):
        with self.assertRaises(ValueError):
            build_world(dict(nodes=[], segments=[{'from':'missing','to':'missing'}],
                             fleet=[]), ROOT / 'sim/gazebo/worlds/legacy_warehouse.sdf')

    def test_default_world_contains_only_pickup_shelves_and_vehicle_markers(self):
        layout = json.loads((ROOT / 'config/layouts/legacy-warehouse-ros1-v1.json').read_text())
        root = build_world(layout, ROOT / 'sim/gazebo/worlds/legacy_warehouse.sdf')
        self.assertEqual(len(root.findall('.//visual')), 76)
        self.assertEqual(len(root.findall(".//model[@name='legacy_shelves']/link/visual")), 64)
        self.assertEqual(len(root.findall('.//collision')), 65)
        for link in root.findall('.//link'):
            names = [child.get('name') for child in link if child.get('name')]
            self.assertEqual(len(names), len(set(names)))
        self.assertEqual(root.findall('.//mesh'), [])
        self.assertEqual(root.findall(".//model[@name='directed_routes']"), [])
        self.assertEqual({m.get('name') for m in root.findall('.//model')},
                         {'review_floor', 'legacy_shelves', 'fleet_starts'})

    def test_cli_creates_parseable_reproducible_world_in_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'preview/world.sdf'
            with contextlib.redirect_stdout(io.StringIO()):
                main(['--root', str(ROOT), '--output', str(output)])
                first = output.read_bytes()
                main(['--root', str(ROOT), '--output', str(output)])
            self.assertEqual(first, output.read_bytes())
            self.assertEqual(ET.parse(output).find('world').get('name'), 'amhs_layout_review')


    def test_agv_map_review_has_two_aligned_robots_and_graph_without_arms(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/"agv-map.sdf"
            with contextlib.redirect_stdout(io.StringIO()):
                main(["--root", str(ROOT), "--output", str(output), "--overlay", "--agvs"])
            root = ET.parse(output)
            self.assertEqual(len(root.findall(".//model[@name='qr_nodes']/link/visual")), 462)
            self.assertEqual(len(root.findall(".//model[@name='directed_routes']/link/visual")), 723*3)
            self.assertEqual(root.findall(".//model[@name='fleet_starts']"), [])
            self.assertEqual(root.findall(".//model[@name='loading_arm']"), [])
            self.assertEqual(root.findall(".//model[@name='unloading_arm']"), [])
            for number, y in ((1, -1.5), (2, -2.5)):
                robot = root.find(".//model[@name='burger_"+str(number)+"']")
                self.assertIsNotNone(robot)
                pose = list(map(float, robot.findtext("pose").split()))
                self.assertEqual(pose[:2], [-11.5, y])
                self.assertAlmostEqual(abs(pose[5]), math.pi)
                self.assertNotEqual(robot.findtext("static"), "true")


if __name__ == '__main__':
    unittest.main()
