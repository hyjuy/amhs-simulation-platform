"""Layout requirements for the source-side robot arm."""

from pathlib import Path
import unittest


LAYOUT = Path(__file__).parents[1] / "config" / "layouts" / "two-agv-validation.yaml"


class RobotArmLayoutTests(unittest.TestCase):
    def test_source_station_has_a_load_robot_arm(self):
        layout = LAYOUT.read_text(encoding="utf-8")

        self.assertIn(
            "resources:\n"
            "  - id: robot-arm-a\n"
            "    type: robot_arm\n"
            "    x: 0\n"
            "    y: 2\n"
            "    serves: source-a\n"
            "    operation: load_carrier",
            layout,
        )


if __name__ == "__main__":
    unittest.main()
