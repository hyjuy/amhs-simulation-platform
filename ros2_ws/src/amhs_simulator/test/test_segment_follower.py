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



    def test_ros_adapter_measured_ack_and_shutdown_zero(self):
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        import tempfile
        from amhs_simulator.segment_follower import main
        published, callbacks = {}, {}
        state = {"time": 1, "index": 0, "wall": 0}
        class Node:
            def __init__(self, name):
                pass
            def get_parameter(self, name):
                return NS(value=True)
            def create_publisher(self, cls, topic, depth):
                published[topic] = []
                return NS(publish=published[topic].append)
            def create_subscription(self, cls, topic, callback, qos):
                callbacks[topic] = callback
            def get_clock(self):
                return NS(now=lambda: NS(nanoseconds=int(state["time"]*1e9)))
            def destroy_node(self):
                state["destroyed"] = True
        def twist():
            return NS(linear=NS(x=0., y=0., z=0.), angular=NS(x=0., y=0., z=0.))
        def spin(node, timeout_sec):
            samples = [(1, 0, 0), (2, .49, .1), (2.1, .49, 0), (2.4, .49, 0)]
            i = state["index"]
            if i == len(samples):
                raise KeyboardInterrupt
            stamp, x, speed = samples[i]
            state.update(time=stamp, index=i+1)
            velocity = twist()
            velocity.linear.x = speed
            message = NS(header=NS(stamp=NS(sec=int(stamp), nanosec=round((stamp-int(stamp))*1e9))),
                         pose=NS(pose=NS(position=NS(x=x, y=0), orientation=NS(x=0, y=0, z=0, w=1))),
                         twist=NS(twist=velocity))
            callbacks["/burger_1/odom"](message)
            if i == 0:
                callbacks["/amhs/fleet/commands"](NS(data=json.dumps(command())))
        def monotonic():
            state["wall"] += .06
            return state["wall"]
        def initialize(**kwargs):
            self.assertEqual(kwargs["signal_handler_options"], 0)
        modules = {"rclpy": NS(init=initialize, ok=lambda: True, spin_once=spin, try_shutdown=lambda: None),
                   "rclpy.node": NS(Node=Node), "rclpy.qos": NS(qos_profile_sensor_data=object()),
                   "rclpy.signals": NS(SignalHandlerOptions=NS(NO=0)),
                   "geometry_msgs": NS(), "geometry_msgs.msg": NS(Twist=twist),
                   "nav_msgs": NS(), "nav_msgs.msg": NS(Odometry=object),
                   "std_msgs": NS(), "std_msgs.msg": NS(String=lambda **kw: NS(**kw))}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"scenario.json"
            path.write_text(json.dumps(dict(layout=LAYOUT, fleet={"r1": "a"},
                            motion={"r1": dict(model="burger_1", spawn_yaw=math.pi, max_speed=.12)})))
            with patch.dict("sys.modules", modules), patch("amhs_simulator.segment_follower.time.monotonic", monotonic), patch("amhs_simulator.segment_follower.time.sleep"):
                main(["--scenario", str(path)])
        acks = [json.loads(m.data) for m in published["/amhs/fleet/input"]]
        self.assertEqual(len(acks), 1)
        self.assertTrue(acks[0]["stopped"])
        velocities = published["/burger_1/cmd_vel"]
        self.assertGreater(velocities[0].linear.x, 0)
        self.assertTrue(all(m.linear.x == 0 and m.angular.z == 0 for m in velocities[-5:]))
        self.assertTrue(state["destroyed"])


if __name__ == "__main__":
    unittest.main()
