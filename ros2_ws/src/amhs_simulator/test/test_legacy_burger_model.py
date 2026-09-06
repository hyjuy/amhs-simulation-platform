"""The reused ROS1 Burger must retain its dump body and expose real sensors."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]


class LegacyBurgerModelTests(unittest.TestCase):
    def test_articulated_original_model_and_live_sensors(self):
        path = ROOT / 'sim/gazebo/models/legacy_burger/model.sdf'
        self.assertTrue(path.is_file(), 'adapted ROS1 Burger model is missing')
        model = ET.parse(path).getroot().find('model')
        joints = {j.get('name'): j for j in model.findall('joint')}
        self.assertTrue({'wheel_left_joint', 'wheel_right_joint', 'dump_joint'} <= joints.keys())
        self.assertAlmostEqual(float(joints['dump_joint'].findtext('axis/limit/upper')), 0.6)
        self.assertIsNotNone(model.find("link[@name='dumper_bin']"))
        sensors = {s.get('type'): s for s in model.findall('.//sensor')}
        self.assertTrue({'imu', 'gpu_lidar'} <= sensors.keys())
        self.assertEqual(sensors['gpu_lidar'].findtext('lidar/scan/horizontal/samples'), '360')
        for sensor in sensors.values():
            self.assertTrue(sensor.findtext('topic').startswith('/model/legacy_burger/'))
        drive = model.find("plugin[@name='gz::sim::systems::DiffDrive']")
        self.assertAlmostEqual(float(drive.findtext('wheel_separation')), 0.32)
        self.assertAlmostEqual(float(drive.findtext('wheel_radius')), 0.066)
        self.assertNotIn('libgazebo_ros_', path.read_text())
        for uri in model.findall('.//mesh/uri'):
            self.assertTrue((ROOT / 'sim/gazebo/models' / uri.text.removeprefix('model://')).is_file())