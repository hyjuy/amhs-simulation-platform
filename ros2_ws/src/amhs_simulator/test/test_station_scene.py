"""Review scene retains warehouse and uses layout coordinates for the cell."""
import unittest
import xml.etree.ElementTree as ET

from amhs_simulator.station_scene import add_cell


class StationSceneTests(unittest.TestCase):
    def test_cell_replaces_fleet_markers_with_two_transporters_and_fixed_arms(self):
        root = ET.fromstring('<sdf><world><model name="shelves"/><model name="fleet_starts"/></world></sdf>')
        layout = {'nodes': [{'id': 'a', 'x': 2, 'y': 3}, {'id': 'b', 'x': 5, 'y': 6}],
                  'fleet': [{'start_node': 'a'}, {'start_node': 'b'}]}
        add_cell(root, layout)
        world = root.find('world')
        self.assertEqual([m.get('name') for m in world.findall('model')],
                         ['shelves', 'burger_1', 'burger_2', 'loading_arm', 'unloading_arm'])
        for name, coordinates in [('burger_1', [2, 3]), ('burger_2', [5, 6])]:
            model = world.find(f"model[@name='{name}']")
            self.assertEqual(list(map(float, model.findtext('pose').split()))[:2], coordinates)
            self.assertIsNotNone(model.find('link/visual/geometry'))
        for name in ('loading_arm', 'unloading_arm'):
            model = world.find(f"model[@name='{name}']")
            self.assertEqual(model.findtext('static'), 'true')
            self.assertIsNotNone(model.find('link/visual/geometry'))

    def test_missing_start_node_fails_before_changing_world(self):
        root = ET.fromstring('<sdf><world><model name="fleet_starts"/></world></sdf>')
        before = ET.tostring(root)
        with self.assertRaises(ValueError):
            add_cell(root, {'nodes': [], 'fleet': [{'start_node': 'absent'}]})
        self.assertEqual(ET.tostring(root), before)


if __name__ == '__main__':
    unittest.main()
