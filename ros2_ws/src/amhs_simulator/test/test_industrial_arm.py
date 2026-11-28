"""Industrial replacement model contract; dynamics require the Gazebo smoke."""
import unittest
from pathlib import Path
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parents[4]
MODEL = ROOT/"sim/gazebo/models/kuka_kr50_r2100"

class IndustrialArmTests(unittest.TestCase):
    def test_arm_keeps_six_axes_limits_and_resolvable_geometry(self):
        model = E.parse(MODEL/"model.sdf").getroot().find("model")
        self.assertIsNotNone(model.find("joint[parent='world']"))
        axes = model.findall("joint[@type='revolute']")
        self.assertEqual(len(axes), 6)
        for joint in axes:
            self.assertGreater(float(joint.findtext("axis/limit/effort")), 0)
            self.assertLess(float(joint.findtext("axis/limit/lower")), float(joint.findtext("axis/limit/upper")))
        self.assertEqual(len(model.findall("plugin[@name='gz::sim::systems::JointPositionController']")), 6)
        for uri in model.findall(".//mesh/uri"):
            self.assertTrue(uri.text.startswith("model://kuka_kr50_r2100/"))
            self.assertTrue((MODEL/uri.text.split("model://kuka_kr50_r2100/")[1]).is_file())

    def test_provenance_and_payload_are_explicit(self):
        import json
        data = json.loads((MODEL/"provenance.json").read_text())
        self.assertEqual(data["rated_payload_kg"], 50)
        self.assertEqual(len(data["upstream_commit"]), 40)
        self.assertFalse(data["grasp_verified"])
        self.assertTrue((MODEL/"LICENSE").is_file())
        cargo = E.parse(ROOT/"sim/gazebo/models/cargo_box/model.sdf")
        self.assertEqual(float(cargo.findtext(".//mass")), 30)


    def test_station_supports_meet_mounts_and_grasp_targets_use_box_height(self):
        import importlib.util
        import json
        import tempfile
        spec = importlib.util.spec_from_file_location("industrial_check", ROOT/"sim/gazebo/check_industrial_arm.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            module.prepare(ROOT, output)
            world = E.parse(output/"world.sdf").getroot().find("world")
            heights = json.loads((output/"station_geometry.json").read_text())
            for name, pedestal in (("loading_arm", "loading_pedestal"), ("unloading_arm", "unloading_pedestal")):
                arm = world.find("model[@name='"+name+"']")
                support = world.find("model[@name='"+pedestal+"']")
                arm_xyz = list(map(float, arm.findtext("pose").split()))[:3]
                support_xyz = list(map(float, support.findtext("pose").split()))[:3]
                support_size = list(map(float, support.findtext(".//collision/geometry/box/size").split()))
                self.assertEqual(arm_xyz[:2], support_xyz[:2])
                self.assertAlmostEqual(arm_xyz[2], support_xyz[2]+support_size[2]/2)
                self.assertEqual(support.findtext("static"), "true")
            self.assertIsNotNone(world.find("model[@name='agv_1']"))
            self.assertIsNone(world.find("model[@name='burger_1']"))
            self.assertEqual(heights["agv_deck_top_z_m"], heights["table_top_z_m"])
            cargo = world.find("model[@name='parcel_30kg']")
            self.assertNotIn("::", cargo.find("link").get("name"))
            self.assertEqual(heights["side_grasp_tcp_z_m"], .75)
            self.assertEqual(heights["top_grasp_contact_z_m"], .9)
            self.assertNotEqual(heights["arm_base_z_m"], heights["side_grasp_tcp_z_m"])
            bridges = json.loads((output/"bridge.json").read_text())
            self.assertEqual(len({b["ros_topic_name"] for b in bridges}), 15)


    def test_industrial_agv_deck_size_height_and_drive_geometry(self):
        model = E.parse(ROOT/"sim/gazebo/models/industrial_agv/model.sdf").getroot().find("model")
        deck = model.find(".//collision[@name='deck']/geometry/box/size")
        self.assertEqual(list(map(float, deck.text.split())), [1.0, .7, .04])
        pose = list(map(float, model.findtext(".//collision[@name='deck']/pose").split()))
        self.assertAlmostEqual(pose[2]+.04/2, .6)
        drive = model.find("plugin[@name='gz::sim::systems::DiffDrive']")
        self.assertAlmostEqual(float(drive.findtext("wheel_radius")), .125)
        self.assertAlmostEqual(float(drive.findtext("wheel_separation")), .62)
        self.assertEqual(len(model.findall("joint[@type='revolute']")), 2)
        self.assertAlmostEqual(sum(float(n.text) for n in model.findall("link/inertial/mass")), 75)

if __name__ == "__main__":
    unittest.main()
