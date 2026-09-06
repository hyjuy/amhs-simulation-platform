"""The cell uses physical legacy Burger and fixed-base articulated arms."""
import unittest
import xml.etree.ElementTree as ET
from amhs_simulator.station_scene import add_cell


class StationSceneTests(unittest.TestCase):
    def test_cell_has_physical_models_and_isolated_topics(self):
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
            self.assertNotEqual(model.findtext('static'), 'true')
            self.assertGreaterEqual(len(model.findall('joint')), 3)
            self.assertEqual({s.get('type') for s in model.findall('.//sensor')}, {'imu', 'gpu_lidar'})
            self.assertTrue(any('DiffDrive' in p.get('name', '') for p in model.findall('plugin')))
        for name in ('loading_arm', 'unloading_arm'):
            model = world.find(f"model[@name='{name}']")
            self.assertNotEqual(model.findtext('static'), 'true')
            self.assertIsNotNone(model.find("joint[parent='world']"))
            self.assertGreaterEqual(len(model.findall("joint[@type='revolute']")), 4)
        for model in world.findall('model')[1:]:
            for topic in model.findall('.//topic') + model.findall('.//odom_topic') + model.findall('.//tf_topic'):
                self.assertTrue(topic.text.startswith('/' + model.get('name') + '/'), topic.text)
        plugins = {p.get('name') for p in world.findall('plugin')}
        for plugin in ('Physics', 'Sensors', 'Imu', 'UserCommands'):
            self.assertIn('gz::sim::systems::' + plugin, plugins)

    def test_missing_start_node_fails_before_changing_world(self):
        root = ET.fromstring('<sdf><world><model name="fleet_starts"/></world></sdf>')
        before = ET.tostring(root)
        with self.assertRaises(ValueError):
            add_cell(root, {'nodes': [], 'fleet': [{'start_node': 'absent'}]})
        self.assertEqual(ET.tostring(root), before)


if __name__ == '__main__':
    unittest.main()
