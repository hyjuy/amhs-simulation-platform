"""Check ROS feedback from Gazebo Burger and OpenMANIPULATOR-X models.

Run in the isolated physical-model scene with no other motion controller.
This checks sensor delivery and motion, not physical grasp or handover safety.
"""
import argparse
import json
import math
import subprocess
from pathlib import Path
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, JointState, LaserScan
from std_msgs.msg import Float64


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--timeout', type=float, default=240)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error('--timeout must be positive and finite')
    rclpy.init()
    node = Node('physical_models_check', parameter_overrides=[Parameter('use_sim_time', value=True)])
    deadline = time.monotonic() + args.timeout
    messages, received, publishers = {}, {}, {}
    burgers = ('burger_1', 'burger_2')
    arms = ('loading_arm', 'unloading_arm')
    result = {'status': 'FAIL', 'burgers': {}, 'arms': {},
              'scope': 'sensor delivery and actuator motion; no grasp or handover safety verification'}

    def subscribe(topic, message_type):
        def receive(message):
            messages[topic] = message
            received[topic] = time.monotonic()
        node.create_subscription(message_type, topic, receive, qos_profile_sensor_data)

    for name in burgers:
        for suffix, message_type in [('odom', Odometry), ('imu', Imu), ('scan', LaserScan), ('joint_state', JointState)]:
            subscribe(f'/{name}/{suffix}', message_type)
        publishers[f'/{name}/cmd_vel'] = node.create_publisher(Twist, f'/{name}/cmd_vel', 10)
    for name in arms:
        subscribe(f'/{name}/joint_states', JointState)
        for joint in ('joint1', 'gripper_left_joint'):
            topic = f'/{name}/{joint}/cmd_pos'
            publishers[topic] = node.create_publisher(Float64, topic, 10)

    def wait_for(condition, label, limit=None):
        until = min(deadline, limit) if limit is not None else deadline
        while not condition():
            if time.monotonic() >= until:
                raise TimeoutError(label)
            rclpy.spin_once(node, timeout_sec=.02)

    def joints(topic):
        message = messages[topic]
        return dict(zip(message.name, message.position))

    def position(name):
        p = messages[f'/{name}/odom'].pose.pose.position
        if not all(math.isfinite(x) for x in (p.x, p.y, p.z)):
            raise ValueError(f'{name}: non-finite odometry')
        return p.x, p.y

    def world_position(name):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('World pose snapshot deadline expired')
        output = subprocess.run(
            ['gz', 'topic', '-e', '-t', '/world/amhs_layout_review/pose/info',
             '-n', '1', '--json-output'],
            capture_output=True, text=True, check=True, timeout=min(15, remaining))
        snapshot, _ = json.JSONDecoder().raw_decode(output.stdout.lstrip())
        pose = next((p for p in snapshot.get('pose', []) if p.get('name') == name), None)
        if pose is None:
            raise ValueError(f'{name}: missing named Gazebo world model pose')
        p = pose.get('position', {})
        coordinates = tuple(float(p.get(axis, 0)) for axis in ('x', 'y'))
        if not all(math.isfinite(x) for x in coordinates):
            raise ValueError(f'{name}: non-finite Gazebo world pose')
        return coordinates

    def stop_burgers():
        for _ in range(5):
            for name in burgers:
                publishers[f'/{name}/cmd_vel'].publish(Twist())
            rclpy.spin_once(node, timeout_sec=.05)

    try:
        expected = [f'/{name}/{suffix}' for name in burgers for suffix in ('odom', 'imu', 'scan', 'joint_state')]
        expected += [f'/{name}/joint_states' for name in arms]
        wait_for(lambda: all(topic in messages for topic in expected)
                 and all(p.get_subscription_count() > 0 for p in publishers.values())
                 and node.get_clock().now().nanoseconds > 0,
                 'Waiting for all sensors, joint feedback, clock, and command subscribers')
        for name in burgers:
            scan = messages[f'/{name}/scan']
            finite_ranges = [x for x in scan.ranges if math.isfinite(x) and scan.range_min <= x <= scan.range_max]
            if not finite_ranges or any(math.isnan(x) for x in scan.ranges):
                raise ValueError(f'{name}: LiDAR has no finite valid returns or contains NaN')
            imu = messages[f'/{name}/imu']
            values = [getattr(vector, axis) for vector in (imu.linear_acceleration, imu.angular_velocity)
                      for axis in ('x', 'y', 'z')]
            values += [getattr(imu.orientation, axis) for axis in ('x', 'y', 'z', 'w')]
            if not all(math.isfinite(x) for x in values):
                raise ValueError(f'{name}: non-finite IMU')
            topic = f'/{name}/joint_state'
            before_joints = joints(topic)
            wheels = ('wheel_left_joint', 'wheel_right_joint')
            if not all(j in before_joints and math.isfinite(before_joints[j]) for j in wheels):
                raise ValueError(f'{name}: missing wheel joint feedback')
            world_start = world_position(name)
            snapshot_finished = time.monotonic()
            wait_for(lambda: received[f'/{name}/odom'] > snapshot_finished,
                     f'{name}: fresh odometry after world snapshot')
            start = position(name)
            started = time.monotonic()
            motion_deadline = min(deadline, started + 3)
            command = Twist()
            command.linear.x = .04
            while time.monotonic() < motion_deadline:
                if math.dist(start, position(name)) >= .04:
                    break
                if time.monotonic() - received[f'/{name}/odom'] > 1:
                    raise TimeoutError(f'{name}: odometry stopped during motion')
                publishers[f'/{name}/cmd_vel'].publish(command)
                rclpy.spin_once(node, timeout_sec=.02)
            stop_burgers()
            distance = math.dist(start, position(name))
            world_end = world_position(name)
            world_distance = math.dist(world_start, world_end)
            after_joints = joints(topic)
            wheel_delta = {j: after_joints[j] - before_joints[j] for j in wheels}
            result['burgers'][name] = {'distance_m': distance, 'world_distance_m': world_distance,
                                        'world_start_xy': world_start, 'world_end_xy': world_end,
                                        'wheel_delta_rad': wheel_delta,
                                        'lidar_finite_returns': len(finite_ranges), 'imu_finite': True}
            if world_distance <= .02 or distance <= .02 or not all(math.isfinite(x) and abs(x) > .05 for x in wheel_delta.values()):
                raise AssertionError(f'{name}: drive or wheel feedback did not move enough')
        for name in arms:
            topic = f'/{name}/joint_states'
            started = time.monotonic()
            targets = {'joint1': (.2, .04), 'gripper_left_joint': (.008, .003)}
            for joint, (target, _) in targets.items():
                publishers[f'/{name}/{joint}/cmd_pos'].publish(Float64(data=target))
            def at_target():
                actual = joints(topic)
                right = actual.get('gripper_right_joint')
                synchronized = right is None or (
                    math.isfinite(right) and abs(right - .008) <= .003
                    and abs(right - actual.get('gripper_left_joint', math.inf)) <= .003)
                return received[topic] > started and synchronized and all(
                    joint in actual and math.isfinite(actual[joint]) and abs(actual[joint] - target) <= tolerance
                    for joint, (target, tolerance) in targets.items())
            wait_for(at_target, f'{name}: arm or gripper did not reach target', started + 8)
            actual = joints(topic)
            if 'gripper_right_joint' in actual:
                right = actual['gripper_right_joint']
                if not math.isfinite(right) or abs(right - actual['gripper_left_joint']) > .003:
                    raise AssertionError(f'{name}: gripper fingers are not synchronized')
            result['arms'][name] = {j: actual[j] for j in (*targets, 'gripper_right_joint') if j in actual}
        result['status'] = 'PASS'
    except Exception as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
        raise
    finally:
        try:
            stop_burgers()
        finally:
            result['clock_s'] = node.get_clock().now().nanoseconds / 1e9
            artifact = Path(args.output)
            artifact.parent.mkdir(parents=True, exist_ok=True)
            artifact.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
            print(json.dumps(result, allow_nan=False), flush=True)
            node.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
