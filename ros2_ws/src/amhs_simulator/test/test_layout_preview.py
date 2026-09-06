"""The overlay preserves layout coordinates and cannot alter vehicle physics."""
import json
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
        root = build_world(layout, ROOT / 'sim/gazebo/worlds/legacy_warehouse.sdf')
        self.assertEqual(len(root.findall(".//model[@name='qr_nodes']/link/visual")), 462)
        self.assertEqual(len(root.findall(".//model[@name='directed_routes']/link/visual")), 723 * 3)
        self.assertEqual(len(root.findall(".//model[@name='charging_stations']/link/visual")), 24)
        starts = root.findall(".//model[@name='fleet_starts']/link/visual")
        self.assertEqual(len(starts), 12)
        left = next(v for v in starts if v.get('name') == 'lburger1')
        self.assertEqual(left.findtext('pose').split()[:2], ['-11.5', '-1.5'])
        self.assertEqual(root.findall('.//collision'), [])
        self.assertTrue(all(m.findtext('static') == 'true' for m in root.findall('.//model')))
        self.assertGreater(len(root.findall(".//model[@name='legacy_shelves']/link/visual")), 0)
        ET.fromstring(ET.tostring(root))

    def test_missing_endpoint_rejected(self):
        with self.assertRaises(ValueError):
            build_world(dict(nodes=[], segments=[{'from':'missing','to':'missing'}],
                             fleet=[]), ROOT / 'sim/gazebo/worlds/legacy_warehouse.sdf')

    def test_cli_creates_parseable_reproducible_world_in_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'preview/world.sdf'
            with contextlib.redirect_stdout(io.StringIO()):
                main(['--root', str(ROOT), '--output', str(output)])
                first = output.read_bytes()
                main(['--root', str(ROOT), '--output', str(output)])
            self.assertEqual(first, output.read_bytes())
            self.assertEqual(ET.parse(output).find('world').get('name'), 'amhs_layout_review')


if __name__ == '__main__':
    unittest.main()
