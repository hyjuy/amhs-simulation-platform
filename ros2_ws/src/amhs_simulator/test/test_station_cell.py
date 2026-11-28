"""Two shared fixed stations; no departure before cargo and arm-clear ack."""
import json
from pathlib import Path
import unittest
from amhs_simulator.station_cell import add_cell, Handover

ROOT = Path(__file__).resolve().parents[4]


class StationCellTests(unittest.TestCase):
    def test_two_vehicle_two_fixed_arm_placement(self):
        from amhs_simulator.layout_preview import build_world
        layout = json.loads((ROOT/'config/layouts/legacy-warehouse-ros1-v1.json').read_text())
        root = build_world(layout, ROOT/'sim/gazebo/worlds/legacy_warehouse.sdf')
        add_cell(root, layout)
        world = root.find('world')
        names = {m.get('name') for m in world.findall('model')}
        self.assertNotIn('fleet_starts', names)
        self.assertEqual({n for n in names if n.startswith('burger_')}, {'burger_1','burger_2'})
        self.assertEqual({n for n in names if n.endswith('_arm')}, {'loading_arm','unloading_arm'})
        for name in ('loading_arm','unloading_arm'):
            self.assertIsNotNone(world.find(f"model[@name='{name}']/joint[parent='world']"))

    def test_two_vehicles_share_station_and_complete_only_after_unload_clear(self):
        control = Handover()
        control.request('a', 'burger_1')
        control.request('b', 'burger_2')
        control.dock('a', 'loading', stopped=True)
        with self.assertRaises(ValueError):
            control.dock('b', 'loading', stopped=True)
        with self.assertRaises(ValueError):
            control.depart('a')
        control.transfer('a', confirmed=True)
        self.assertFalse(control.completed('a'))
        with self.assertRaises(ValueError):
            control.depart('a')
        control.arm_clear('a')
        control.depart('a')
        control.dock('b', 'loading', stopped=True)
        control.dock('a', 'unloading', stopped=True)
        control.transfer('a', confirmed=True)
        self.assertFalse(control.completed('a'))
        control.arm_clear('a')
        self.assertTrue(control.completed('a'))
        control.depart('a')

    def test_invalid_or_failed_handover_cannot_advance(self):
        control = Handover()
        control.request('a', 'burger_1')
        with self.assertRaises(ValueError):
            control.request('duplicate-vehicle', 'burger_1')
        with self.assertRaises(ValueError):
            control.dock('a', 'unloading', stopped=True)
        with self.assertRaises(ValueError):
            control.dock('a', 'loading', stopped=False)
        control.dock('a', 'loading', stopped=True)
        with self.assertRaises(ValueError):
            control.arm_clear('a')
        with self.assertRaises(ValueError):
            control.transfer('a', confirmed=False)
        self.assertFalse(control.completed('a'))


if __name__ == '__main__':
    unittest.main()
