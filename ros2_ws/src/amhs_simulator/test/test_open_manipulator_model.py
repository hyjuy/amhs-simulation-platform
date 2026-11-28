"""Contract for the vendored physical OpenMANIPULATOR-X Gazebo model."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

MODEL_DIR = Path(__file__).resolve().parents[4] / 'sim/gazebo/models/open_manipulator_x'

class OpenManipulatorModelTests(unittest.TestCase):
    def test_physical_joints_meshes_and_feedback(self):
        self.assertTrue((MODEL_DIR / 'model.sdf').is_file(), 'Official articulated model missing')
        model = ET.parse(MODEL_DIR / 'model.sdf').getroot().find('model')
        self.assertNotEqual(model.findtext('static'), 'true')
        joints = {j.get('name'): j for j in model.findall('joint')}
        for name in ['joint1', 'joint2', 'joint3', 'joint4', 'gripper_left_joint', 'gripper_right_joint']:
            self.assertIn(name, joints)
            self.assertIsNotNone(joints[name].find('axis/limit'))
        self.assertTrue(any(j.findtext('parent') == 'world' and j.get('type') == 'fixed' for j in joints.values()))
        mimic = joints['gripper_right_joint'].find('axis/mimic')
        self.assertIsNone(mimic, 'DART does not implement mimic constraints')
        plugins = model.findall('plugin')
        self.assertTrue(any('JointStatePublisher' in p.get('name', '') for p in plugins))
        controlled = {p.findtext('joint_name') for p in plugins if 'JointPositionController' in p.get('name', '')}
        self.assertEqual(controlled, {'joint1', 'joint2', 'joint3', 'joint4', 'gripper_left_joint', 'gripper_right_joint'})
        palm_topics = [p.findtext('topic') for p in plugins if p.findtext('joint_name') in {'gripper_left_joint', 'gripper_right_joint'}]
        self.assertEqual(palm_topics, ['/open_manipulator_x/gripper_left_joint/cmd_pos'] * 2)
        for uri in model.findall('.//mesh/uri'):
            self.assertTrue((MODEL_DIR.parent / uri.text.removeprefix('model://')).is_file(), uri.text)
        self.assertTrue((MODEL_DIR / 'LICENSE').is_file())

if __name__ == '__main__':
    unittest.main()