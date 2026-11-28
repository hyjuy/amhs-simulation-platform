"""Straight graph-segment follower for the isolated Gazebo validation scene.

Arrival requires fresh measured odometry at the target AND settled velocity.
Initial odometry is calibrated against the known spawn pose; independent world
pose checks remain necessary. This is not a general navigation/safety stack.
"""
import argparse
import json
import math
from pathlib import Path
import time

from amhs_traffic_control.graph import Graph, identifier, number


class SegmentFollower:
    def __init__(self, vehicle_id, layout, start_node, start_yaw, *, max_speed=.12, stale_s=1):
        self.vehicle_id = identifier(vehicle_id)
        self.graph = Graph.from_dict(layout)
        self.nodes = {n["id"]: (n["x"], n["y"]) for n in layout["nodes"]}
        self.node = start_node
        self.spawn = self.nodes[start_node]
        if not math.isfinite(start_yaw):
            raise ValueError("finite spawn yaw required")
        self.spawn_yaw = start_yaw
        self.max_speed = number(max_speed, "max_speed", positive=True)
        self.stale_s = number(stale_s, "stale_s", positive=True)
        if self.max_speed > .2:
            raise ValueError("validation follower speed limited to 0.2 m/s")
        self.origin = self.sample = self.position = self.command = None
        self.fault = None
        self.seen, self.observations = set(), []
        self.settled_since = None
        self.started = False

    def _emit(self, kind, stamp, **extra):
        c = self.command or {}
        self.observations.append(dict(kind=kind, vehicle_id=self.vehicle_id, time_s=stamp,
                                      command_id=c.get("command_id"), segment_id=c.get("segment_id"),
                                      source="measured_odometry_follower", **extra))

    def drain_observations(self):
        rows, self.observations = self.observations, []
        return rows

    def stop(self, reason):
        if self.fault is None:
            self.fault = reason
            self._emit("motion_fault", self.sample["stamp"] if self.sample else 0, reason=reason)

    def observe(self, x, y, yaw, linear, angular, *, stamp, wall):
        if any(type(v) not in (int, float) or not math.isfinite(v)
               for v in (x, y, yaw, linear, angular, stamp, wall)):
            self.stop("INVALID_ODOMETRY")
            raise ValueError("finite odometry required")
        if self.sample and stamp < self.sample["stamp"]:
            self.stop("ODOMETRY_CLOCK_REGRESSED")
            raise ValueError("odometry clock regressed")
        if self.sample and stamp == self.sample["stamp"]:
            return
        if self.origin is None:
            if abs(linear) > .01 or abs(angular) > .03:
                raise ValueError("initial odometry must be stationary")
            self.origin = x, y, yaw
        rotation = self.spawn_yaw-self.origin[2]
        dx, dy = x-self.origin[0], y-self.origin[1]
        self.position = (self.spawn[0]+math.cos(rotation)*dx-math.sin(rotation)*dy,
                         self.spawn[1]+math.sin(rotation)*dx+math.cos(rotation)*dy)
        self.sample = dict(yaw=yaw+rotation, linear=linear, angular=angular, stamp=stamp, wall=wall)

    def begin(self, command, *, time_s, wall):
        if self.fault or self.command or not self.sample or wall-self.sample["wall"] > self.stale_s:
            raise ValueError("follower unavailable or odometry stale")
        required = {"action", "command_id", "vehicle_id", "segment_id", "source", "target", "issued_s"}
        if not isinstance(command, dict) or set(command) != required:
            raise ValueError("invalid movement fields")
        edge = self.graph.edges.get(command["segment_id"])
        if (command["action"] != "move" or command["vehicle_id"] != self.vehicle_id
                or edge is None or edge.source != command["source"] or edge.target != command["target"]
                or command["source"] != self.node or command["command_id"] in self.seen):
            raise ValueError("invalid/replayed movement command")
        identifier(command["command_id"])
        number(command["issued_s"], "issued_s")
        if command["issued_s"] > time_s or math.dist(self.position, self.nodes[self.node]) > .08:
            raise ValueError("command time/source differs from measured state")
        self.command = dict(command)
        self.seen.add(command["command_id"])
        self.command_start = self.position
        self.started, self.settled_since = False, None

    def step(self, *, time_s, wall):
        if self.fault or not self.command:
            return 0, 0, None
        if wall-self.sample["wall"] > self.stale_s:
            self.stop("ODOMETRY_STALE")
            return 0, 0, None
        c, p = self.command, self.sample
        if time_s < c["issued_s"] or time_s-c["issued_s"] > 60:
            self.stop("COMMAND_CLOCK_OR_TIMEOUT")
            return 0, 0, None
        a, b = self.nodes[c["source"]], self.nodes[c["target"]]
        length = math.dist(a, b)
        cross = abs((b[0]-a[0])*(self.position[1]-a[1])-(b[1]-a[1])*(self.position[0]-a[0]))/length
        if cross > .08:
            self.stop("CROSS_TRACK_ERROR")
            return 0, 0, None
        if not self.started and math.dist(self.position, self.command_start) > .003:
            self._emit("move_started", p["stamp"], position=list(self.position))
            self.started = True
        distance = math.dist(self.position, b)
        if distance <= .025:
            if abs(p["linear"]) <= .01 and abs(p["angular"]) <= .03 and p["stamp"] > c["issued_s"]:
                if self.settled_since is None:
                    self.settled_since = p["stamp"]
                if p["stamp"]-self.settled_since >= .2:
                    ack = dict(action="arrive", command_id=c["command_id"], vehicle_id=self.vehicle_id,
                               node_id=c["target"], stopped=True)
                    self._emit("arrival_stopped", p["stamp"], position=list(self.position),
                               target_error_m=distance, linear_speed=p["linear"], angular_speed=p["angular"])
                    self.node, self.command = c["target"], None
                    return 0, 0, ack
            else:
                self.settled_since = None
            return 0, 0, None
        self.settled_since = None
        heading = math.atan2(b[1]-self.position[1], b[0]-self.position[0])
        error = math.atan2(math.sin(heading-p["yaw"]), math.cos(heading-p["yaw"]))
        angular = max(-.6, min(.6, 2*error))
        return (min(self.max_speed, .8*distance) if abs(error) < .12 else 0), angular, None


def main(argv=None):
    import rclpy
    from rclpy.node import Node
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import qos_profile_sensor_data
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from std_msgs.msg import String

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=Path, required=True)
    args, ros_args = parser.parse_known_args(argv)
    scenario = json.loads(args.scenario.read_text())
    rclpy.init(args=ros_args, signal_handler_options=SignalHandlerOptions.NO)
    node = Node("amhs_segment_follower")
    followers, publishers = {}, {}
    try:
        if node.get_parameter("use_sim_time").value is not True:
            raise ValueError("follower requires use_sim_time:=true")
        observations = node.create_publisher(String, "/amhs/fleet/observations", 100)
        feedback = node.create_publisher(String, "/amhs/fleet/input", 100)
        for vehicle, start in scenario["fleet"].items():
            config = scenario["motion"][vehicle]
            followers[vehicle] = SegmentFollower(vehicle, scenario["layout"], start,
                                                 config["spawn_yaw"], max_speed=config["max_speed"])
            publishers[vehicle] = node.create_publisher(Twist, "/"+config["model"]+"/cmd_vel", 10)

            def receive(message, vehicle=vehicle):
                q, p = message.pose.pose.orientation, message.pose.pose.position
                velocity = message.twist.twist
                yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
                stamp = message.header.stamp.sec+message.header.stamp.nanosec/1e9
                try:
                    followers[vehicle].observe(p.x, p.y, yaw, math.hypot(velocity.linear.x, velocity.linear.y),
                                               velocity.angular.z, stamp=stamp, wall=time.monotonic())
                except ValueError as error:
                    followers[vehicle].stop(str(error))
            node.create_subscription(Odometry, "/"+config["model"]+"/odom", receive, qos_profile_sensor_data)

        def command(message):
            try:
                data = json.loads(message.data)
                follower = followers[data["vehicle_id"]]
                if data["action"] == "stop":
                    follower.stop(data.get("reason", "controller_stop"))
                else:
                    follower.begin(data, time_s=node.get_clock().now().nanoseconds/1e9, wall=time.monotonic())
            except (ValueError, TypeError, KeyError) as error:
                for follower in followers.values():
                    follower.stop("INVALID_COMMAND: "+str(error))
        node.create_subscription(String, "/amhs/fleet/commands", command, 100)
        previous = 0
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=.02)
            wall = time.monotonic()
            if wall-previous < .05:
                continue
            previous = wall
            for vehicle, follower in followers.items():
                linear, angular, ack = follower.step(time_s=node.get_clock().now().nanoseconds/1e9, wall=wall)
                message = Twist()
                message.linear.x, message.angular.z = float(linear), float(angular)
                publishers[vehicle].publish(message)
                for event in follower.drain_observations():
                    observations.publish(String(data=json.dumps(event)))
                if ack is not None:
                    feedback.publish(String(data=json.dumps(ack)))
    except KeyboardInterrupt:
        pass
    finally:
        for _ in range(5):
            for publisher in publishers.values():
                publisher.publish(Twist())
            time.sleep(.02)
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
