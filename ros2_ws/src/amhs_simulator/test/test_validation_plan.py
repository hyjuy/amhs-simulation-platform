"""Behavioral tests for staged 2D AGV functional validation."""

import unittest

from amhs_simulator.validation_plan import FleetValidationPlan, InvalidFleetSize


class FleetValidationPlanTests(unittest.TestCase):
    def test_starts_functional_validation_with_two_agvs(self):
        plan = FleetValidationPlan()

        self.assertEqual(plan.current_fleet_size, 2)

    def test_rejects_a_fleet_below_the_two_agv_baseline(self):
        with self.assertRaises(InvalidFleetSize):
            FleetValidationPlan(initial_fleet_size=1)

    def test_grows_through_explicit_stages_after_a_passing_gate(self):
        plan = FleetValidationPlan(stages=(2, 4, 8))

        self.assertEqual(plan.advance_after_pass(), 4)
        self.assertEqual(plan.advance_after_pass(), 8)
        self.assertIsNone(plan.advance_after_pass())


if __name__ == "__main__":
    unittest.main()
