"""Recorded graph motion must map exactly to Gazebo poses without claiming dynamics."""
import copy
import unittest

from amhs_simulator.fleet_gazebo_replay import poses_at, pose_request


class ReplayTests(unittest.TestCase):
    def recording(self):
        return {"execution": {"scenario": {"layout": {"nodes": [
            {"id":"a","x":0,"y":0}, {"id":"b","x":2,"y":0}]}},
            "frames": [
                {"time_s":0,"positions":{"vehicle":"a"}},
                {"time_s":1,"positions":{"vehicle":"b"}},
                {"time_s":2,"positions":{"vehicle":"b"}}]}}

    def test_interpolates_recorded_motion_and_does_not_mutate_evidence(self):
        result = self.recording()
        original = copy.deepcopy(result)
        poses = poses_at(result, .5, {"vehicle":"burger_1"})
        self.assertEqual(poses["burger_1"][:2], (1, 0))
        self.assertEqual(poses["burger_1"][2], 0)
        self.assertEqual(result, original)
        self.assertEqual(poses_at(result, 9, {"vehicle":"burger_1"})["burger_1"][:2], (2, 0))
        request = pose_request(poses)
        self.assertIn('name: "burger_1"', request)
        self.assertIn('x: 1.0', request)

    def test_requires_real_coordinates_and_exact_model_mapping(self):
        result = self.recording()
        with self.assertRaises(ValueError):
            poses_at(result, 0, {})
        with self.assertRaises(ValueError):
            poses_at(result, -1, {"vehicle":"burger_1"})
        del result["execution"]["scenario"]["layout"]["nodes"][0]["x"]
        with self.assertRaises(ValueError):
            poses_at(result, 0, {"vehicle":"burger_1"})


if __name__ == "__main__":
    unittest.main()
