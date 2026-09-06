"""Legacy import keeps source coordinates and exposes migration blockers."""
import unittest

from amhs_simulator.legacy_layout_import import build_layout, read_literal


class LegacyLayoutTests(unittest.TestCase):
    def test_swaps_ros1_coordinates_and_preserves_direction(self):
        result = build_layout({'A': {'B': 0}, 'B': {}},
                              {'A': [2, 3], 'B': [2, 4]}, {'v1': 'A'})
        self.assertEqual(result['nodes'][0]['x'], 3)
        self.assertEqual(result['nodes'][0]['y'], 2)
        self.assertEqual(result['segments'][0]['id'], 'A->B')
        self.assertEqual(result['segments'][0]['length_m'], 1)
        self.assertEqual(result['fleet'][0]['start_node'], 'A')

    def test_missing_coordinate_is_rejected(self):
        with self.assertRaises(ValueError):
            build_layout({'A': {'B': 0}}, {'A': [0, 0]}, {})


if __name__ == '__main__':
    unittest.main()
