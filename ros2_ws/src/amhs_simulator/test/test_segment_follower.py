"""Measured segment execution: no timer-based arrival or fabricated handover."""
import math
import unittest
from pathlib import Path
import json

from amhs_simulator.segment_follower import SegmentFollower


LAYOUT = {"layout_id": "line", "nodes": [
    {"id": "a", "x": 10, "y": 5}, {"id": "b", "x": 9.5, "y": 5}],
    "segments": [{"id": "ab", "from": "a", "to": "b"}]}


def command():
    return dict(action="move", command_id="1", vehicle_id="r1",
                segment_id="ab", source="a", target="b", issued_s=1)


class SegmentFollowerTests(unittest.TestCase):
    def follower(self):
        f = SegmentFollower("r1", LAYOUT, "a", math.pi)
        f.observe(0, 0, 0, 0, 0, stamp=1, wall=1)
        return f

    def test_world_frame_calibration_and_measured_stop_gate(self):
        f = self.follower()
        f.begin(command(), time_s=1, wall=1)
        v, w, ack = f.step(time_s=1, wall=1)
        self.assertGreater(v, 0)
        self.assertAlmostEqual(w, 0)
        self.assertIsNone(ack)
        f.observe(.49, 0, 0, .1, 0, stamp=2, wall=2)
        self.assertAlmostEqual(f.position[0], 9.51)
        self.assertEqual(f.step(time_s=2, wall=2), (0, 0, None))
        f.observe(.49, 0, 0, 0, 0, stamp=2.1, wall=2.1)
        self.assertIsNone(f.step(time_s=2.1, wall=2.1)[2])
        f.observe(.49, 0, 0, 0, 0, stamp=2.4, wall=2.4)
        ack = f.step(time_s=2.4, wall=2.4)[2]
        self.assertEqual(ack, dict(action="arrive", command_id="1", vehicle_id="r1",
                                   node_id="b", stopped=True))
        self.assertIsNone(f.step(time_s=2.5, wall=2.5)[2])
        self.assertEqual([e["kind"] for e in f.drain_observations()],
                         ["move_started", "arrival_stopped"])
        with self.assertRaises(ValueError):
            f.begin(command(), time_s=3, wall=2.5)

    def test_missing_or_stale_odometry_never_acknowledges(self):
        f = SegmentFollower("r1", LAYOUT, "a", math.pi)
        with self.assertRaises(ValueError):
            f.begin(command(), time_s=1, wall=1)
        f = self.follower()
        f.begin(command(), time_s=1, wall=1)
        self.assertEqual(f.step(time_s=5, wall=5), (0, 0, None))
        self.assertEqual(f.fault, "ODOMETRY_STALE")
        self.assertEqual(f.drain_observations()[0]["kind"], "motion_fault")

    def test_rejects_wrong_commands_and_regressed_sensor_clock(self):
        for key, value in (("vehicle_id", "other"), ("target", "a"),
                           ("source", "b"), ("segment_id", "absent")):
            f = self.follower()
            bad = command()
            bad[key] = value
            with self.assertRaises(ValueError):
                f.begin(bad, time_s=1, wall=1)
        f = self.follower()
        with self.assertRaises(ValueError):
            f.observe(0, 0, 0, 0, 0, stamp=.5, wall=2)
        self.assertEqual(f.fault, "ODOMETRY_CLOCK_REGRESSED")
        with self.assertRaises(ValueError):
            self.follower().observe(float("nan"), 0, 0, 0, 0, stamp=2, wall=2)

    def test_stop_and_cross_track_error_latch_without_arrival(self):
        f = self.follower()
        f.begin(command(), time_s=1, wall=1)
        f.stop("controller_stop")
        self.assertEqual(f.step(time_s=2, wall=2), (0, 0, None))
        with self.assertRaises(ValueError):
            f.begin(command(), time_s=2, wall=2)
        f = self.follower()
        f.begin(command(), time_s=1, wall=1)
        f.observe(.1, .3, 0, .1, 0, stamp=2, wall=2)
        self.assertEqual(f.step(time_s=2, wall=2), (0, 0, None))
        self.assertEqual(f.fault, "CROSS_TRACK_ERROR")

    def test_six_model_extension_keeps_unique_topics_and_two_arm_default(self):
        from amhs_simulator.layout_preview import build_world
        from amhs_simulator.station_scene import add_cell
        root = Path(__file__).resolve().parents[4]
        layout = json.loads((root/"config/layouts/legacy-warehouse-ros1-v1.json").read_text())
        world = build_world(layout, root/"sim/gazebo/worlds/legacy_warehouse.sdf")
        add_cell(world, layout, with_arms=False, vehicle_count=6)
        robots = [m for m in world.find("world").findall("model") if m.get("name").startswith("burger_")]
        self.assertEqual(len(robots), 6)
        self.assertEqual({m.find(".//odom_topic").text for m in robots},
                         {"/burger_"+str(i)+"/odom" for i in range(1, 7)})
        with self.assertRaises(ValueError):
            add_cell(world, layout, vehicle_count=6)


if __name__ == "__main__":
    unittest.main()
