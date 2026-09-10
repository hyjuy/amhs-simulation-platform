"""The 2D map must use the imported warehouse topology without copying it."""
import unittest
from pathlib import Path

from amhs_simulator.two_d_map import load


ROOT = Path(__file__).resolve().parents[4]


class TwoDMapTests(unittest.TestCase):
    def test_current_layout_becomes_a_configured_2d_map(self):
        graph, settings = load(ROOT, ROOT / "data/scenarios/legacy-warehouse-2d.json")

        self.assertEqual(graph.layout_id, "legacy-warehouse-ros1-v1")
        self.assertEqual((len(graph.nodes), len(graph.edges), len(graph.points)), (462, 723, 462))
        self.assertEqual(settings["fleet_sizes"], (2, 4, 12))
        self.assertEqual(settings["repetitions"], 10)
        self.assertEqual(settings["fleet"], {"lburger1": "LB1112", "lburger2": "LB1122"})


if __name__ == "__main__":
    unittest.main()
