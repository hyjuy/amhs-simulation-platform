"""Behavioral tests for AGV quarter-turn commands."""

import math
import unittest

from amhs_simulator.agv_controller import AGVController, CommandRejected, MotionCommand


class AGVControllerTests(unittest.TestCase):
    def test_first_agv_completes_an_exact_clockwise_quarter_turn(self):
        controller = AGVController(vehicle_id="agv-01", x_m=3.0, y_m=7.0, heading_rad=0.0)

        result = controller.execute(MotionCommand(command_id="turn-001", vehicle_id="agv-01", turn_degrees=90))

        self.assertAlmostEqual(result.heading_rad, math.pi / 2, delta=0.001)
        self.assertEqual((result.x_m, result.y_m), (3.0, 7.0))
        self.assertEqual(result.command_id, "turn-001")
        self.assertEqual("motion.command_received", result.events[0].event_type)
        self.assertEqual("vehicle.turn_completed", result.events[1].event_type)

    def test_rejects_a_command_for_another_agv(self):
        controller = AGVController(vehicle_id="agv-01")

        with self.assertRaises(CommandRejected):
            controller.execute(MotionCommand(command_id="turn-002", vehicle_id="agv-02", turn_degrees=90))

    def test_rejects_a_non_quarter_turn_command(self):
        controller = AGVController(vehicle_id="agv-01")

        with self.assertRaises(CommandRejected):
            controller.execute(MotionCommand(command_id="turn-003", vehicle_id="agv-01", turn_degrees=45))


if __name__ == "__main__":
    unittest.main()
