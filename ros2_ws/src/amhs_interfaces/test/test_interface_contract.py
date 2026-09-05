"""Contract checks for the AMHS ROS 2 interface package.

Run with: python -m unittest test/test_interface_contract.py
"""

from pathlib import Path
import unittest


PACKAGE_ROOT = Path(__file__).resolve().parents[1]


class InterfaceContractTest(unittest.TestCase):
    def test_required_ros2_interface_files_exist(self):
        required = {
            "msg/TransportJob.msg",
            "msg/VehicleState.msg",
            "msg/RailSegmentState.msg",
            "msg/TelemetryEvent.msg",
            "msg/BottleneckFeedback.msg",
            "action/Transport.action",
            "srv/ReserveRoute.srv",
            "CMakeLists.txt",
            "package.xml",
        }
        actual = {
            path.relative_to(PACKAGE_ROOT).as_posix()
            for path in PACKAGE_ROOT.rglob("*")
            if path.is_file()
        }
        self.assertTrue(required <= actual, required - actual)

    def test_transport_action_has_goal_result_and_feedback_sections(self):
        action = (PACKAGE_ROOT / "action" / "Transport.action").read_text(encoding="utf-8")
        self.assertEqual(action.count("---"), 2)
        self.assertIn("amhs_interfaces/TransportJob job", action)
        self.assertIn("string failure_reason", action)
        self.assertIn("float32 progress", action)

    def test_telemetry_is_traceable_and_feedback_is_safe_to_apply(self):
        telemetry = (PACKAGE_ROOT / "msg" / "TelemetryEvent.msg").read_text(encoding="utf-8")
        feedback = (PACKAGE_ROOT / "msg" / "BottleneckFeedback.msg").read_text(encoding="utf-8")
        self.assertIn("unique_identifier_msgs/UUID event_id", telemetry)
        self.assertIn("builtin_interfaces/Time stamp", telemetry)
        self.assertIn("float32 confidence", feedback)
        self.assertIn("bool requires_human_approval", feedback)


if __name__ == "__main__":
    unittest.main()
