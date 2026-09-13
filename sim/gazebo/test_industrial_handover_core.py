"""Geometry / IK checks; execute in the ROS container (NumPy is preinstalled)."""
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as E
import numpy as np
from industrial_handover import Kinematics, prepare

ROOT=Path(__file__).resolve().parents[2]

class IndustrialHandoverCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.output=Path(cls.temp.name)
        cls.plan=prepare(ROOT,cls.output)
        cls.world=E.parse(cls.output/"world.sdf").getroot().find("world")
        cls.ik=Kinematics(ROOT)
    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()
    def test_all_waypoints_reach_with_upright_parcel_and_joint_limits(self):
        for phase in self.plan["phases"]:
            if phase["kind"]!="arm":
                continue
            with self.subTest(phase=phase["name"]):
                q=np.array(phase["joints"])
                self.assertTrue(np.all(q>=self.ik.lower) and np.all(q<=self.ik.upper))
                tcp=self.ik.forward(q)
                target=np.array(phase["tcp_target"])-np.array(self.plan["base_poses"][phase["arm"]][:3])
                self.assertLess(np.linalg.norm(tcp[:3,3]-target),.0003)
                self.assertLess(np.linalg.norm(tcp[:3,:3]-np.diag([1.,-1.,-1.])),.001)
    def test_tool_mount_mass_inertia_and_observation_plugins(self):
        for arm in ("loading_arm","unloading_arm"):
            model=self.world.find(f"model[@name='{arm}']")
            tool=model.find("link[@name='suction_tool']")
            self.assertEqual(float(tool.findtext("inertial/mass")),3)
            self.assertEqual(model.findtext("joint[@name='suction_mount']/parent"),"link_6")
            diagonal=[float(tool.findtext("inertial/inertia/"+tag)) for tag in ("ixx","iyy","izz")]
            self.assertGreater(min(diagonal),0)
            self.assertLess(max(diagonal),sum(diagonal)-max(diagonal))
            grip=model.find("plugin[@name='amhs::Grip']")
            self.assertEqual(grip.findtext("child_model"),"parcel_30kg")
            self.assertEqual(grip.findtext("parent_link"),"suction_tool")
        for name in ("loading_arm","unloading_arm","agv_1","parcel_30kg"):
            plugin=self.world.find(f"model[@name='{name}']/plugin[@name='gz::sim::systems::PosePublisher']")
            self.assertEqual(plugin.findtext("publish_model_pose"),"true")
            self.assertEqual(plugin.findtext("use_pose_vector_msg"),"true")
    def test_link_child_entity_names_are_unique(self):
        for link in self.world.findall("model/link"):
            names=[child.get("name") for child in link if child.get("name") is not None]
            self.assertEqual(len(names),len(set(names)),link.get("name"))

    def test_transfer_order_and_no_payload_attachment_to_vehicle(self):
        ownership=[]
        for phase in self.plan["phases"]:
            if phase["kind"] in ("attach","detach"):
                ownership.append((phase["arm"],phase["kind"]))
        self.assertEqual(ownership,[("loading_arm","attach"),("loading_arm","detach"),("unloading_arm","attach"),("unloading_arm","detach")])
        self.assertIsNone(self.world.find("model[@name='agv_1']/plugin[@name='amhs::Grip']"))
        self.assertEqual(self.world.findtext("model[@name='parcel_30kg']/link/inertial/mass"),"30")
        drive=next(p for p in self.plan["phases"] if p["kind"]=="drive")
        self.assertEqual(drive["target_xy"],[7.5,1])

if __name__=="__main__":
    unittest.main()
