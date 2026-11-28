"""Exercise the real ROS acknowledgement transport; does not emulate physical sensing."""
import argparse
import json
from pathlib import Path
import time

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from std_msgs.msg import String


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', required=True)
    parser.add_argument('--timeout', type=float, default=120)
    args = parser.parse_args()
    rclpy.init()
    node = Node('station_runtime_check', parameter_overrides=[Parameter('use_sim_time', value=True)])
    publisher = node.create_publisher(String, '/amhs/station/ack', 10)
    responses, events = [], []
    node.create_subscription(String, '/amhs/station/result', lambda m: responses.append(json.loads(m.data)), 10)
    node.create_subscription(String, '/amhs/station/events', lambda m: events.append(json.loads(m.data)), 100)
    deadline = time.monotonic() + args.timeout

    def wait_for(condition):
        while not condition():
            if time.monotonic() >= deadline:
                raise TimeoutError('ROS station integration timed out')
            rclpy.spin_once(node, timeout_sec=.1)

    def send(action, accepted=True, **fields):
        count = len(responses)
        publisher.publish(String(data=json.dumps(dict(action=action, **fields))))
        wait_for(lambda: len(responses) > count)
        assert responses[-1]['accepted'] is accepted, responses[-1]

    try:
        wait_for(lambda: publisher.get_subscription_count() > 0 and node.get_clock().now().nanoseconds > 0)
        send('request', job_id='ros-a', device_id='burger_1')
        send('request', job_id='ros-b', device_id='burger_2')
        send('dock', job_id='ros-a', station='loading', stopped=True)
        send('dock', accepted=False, job_id='ros-b', station='loading', stopped=True)
        send('transfer', accepted=False, job_id='ros-a', confirmed=False)
        send('transfer', job_id='ros-a', confirmed=True)
        send('arm_clear', job_id='ros-a')
        send('depart', job_id='ros-a')
        for job, station in [('ros-b', 'loading'), ('ros-a', 'unloading'), ('ros-b', 'unloading')]:
            send('dock', job_id=job, station=station, stopped=True)
            send('transfer', job_id=job, confirmed=True)
            send('arm_clear', job_id=job)
            send('depart', job_id=job)
        print('ROS acknowledgements processed; waiting for contract horizon', flush=True)
        artifact = Path(args.artifact)
        wait_for(lambda: any(e['kind'] == 'run_closed' for e in events) and artifact.exists())
        result = json.loads(artifact.read_text())
        assert result['metrics']['completed'] == 2, result
        assert result['gates']['integrity']['status'] == 'PASS', result
        assert result['gates']['safety']['status'] == 'NOT_EVALUATED', result
        assert result['simulator_snapshot'] == result['final_snapshot'], result
        assert result['status'] == 'NOT_EVALUATED', result
        assert events == result['events'], 'ROS event stream differs from persisted ledger'
        print(json.dumps({'completed': 2, 'received_events': len(events), 'status': result['status'],
                          'artifact': str(artifact), 'clock_s': node.get_clock().now().nanoseconds / 1e9}), flush=True)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
