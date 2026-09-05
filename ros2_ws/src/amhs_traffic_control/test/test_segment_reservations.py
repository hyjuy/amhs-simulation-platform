"""Behavioral tests for mutually exclusive 2D traffic segments."""

import unittest

from amhs_traffic_control.reservations import SegmentReservationBook


class SegmentReservationBookTests(unittest.TestCase):
    def test_first_agv_can_reserve_an_available_segment(self):
        reservations = SegmentReservationBook()

        self.assertTrue(reservations.reserve("junction-a", "agv-01"))

    def test_second_agv_cannot_enter_an_occupied_segment(self):
        reservations = SegmentReservationBook()
        reservations.reserve("junction-a", "agv-01")

        self.assertFalse(reservations.reserve("junction-a", "agv-02"))

    def test_owner_can_release_a_segment_for_the_next_agv(self):
        reservations = SegmentReservationBook()
        reservations.reserve("junction-a", "agv-01")

        self.assertTrue(reservations.release("junction-a", "agv-01"))
        self.assertTrue(reservations.reserve("junction-a", "agv-02"))

    def test_non_owner_cannot_release_an_occupied_segment(self):
        reservations = SegmentReservationBook()
        reservations.reserve("junction-a", "agv-01")

        self.assertFalse(reservations.release("junction-a", "agv-02"))


if __name__ == "__main__":
    unittest.main()
