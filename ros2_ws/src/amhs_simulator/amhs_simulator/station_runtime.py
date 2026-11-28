"""ROS acknowledgement adapter; messages do not constitute physical safety sensing."""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path

from .station_cell import Handover
from .validation_harness import Contract, write_artifact


class StationRuntime:
    def __init__(self, contract, artifact):
        self.control = Handover()
        if contract.fleet_size != len(self.control.device_ids) or contract.safety_monitors:
            raise ValueError('runtime requires two transport devices and no physical safety claims')
        self.contract, self.artifact = contract, artifact
        self.closed = False
        self._published = 0

    def tick(self, time_s):
        if self.closed or time_s < self.contract.drain_end_s:
            return False
        self.control.close(time_s=self.contract.drain_end_s)
        self.closed = True
        write_artifact(self.artifact, self.control.evaluate(self.contract))
        return True

    def command(self, payload, time_s):
        try:
            if isinstance(time_s, bool) or not isinstance(time_s, (int, float)) or not math.isfinite(time_s) or time_s <= 0:
                raise ValueError('waiting for positive simulation clock')
            self.tick(time_s)
            if self.closed:
                raise ValueError('run is closed')
            data = json.loads(payload)
            fields = {'request': {'job_id', 'device_id'},
                      'dock': {'job_id', 'station', 'stopped'},
                      'transfer': {'job_id', 'confirmed'},
                      'arm_clear': {'job_id'}, 'depart': {'job_id'}}
            if not isinstance(data, dict) or not isinstance(data.get('action'), str) or data['action'] not in fields:
                raise ValueError('unknown action')
            action = data.pop('action')
            if set(data) != fields[action]:
                raise ValueError('command fields do not match action')
            for key, value in data.items():
                if key in ('stopped', 'confirmed'):
                    if value is not True:
                        raise ValueError(key + ' requires exact true confirmation')
                elif not isinstance(value, str) or not value.strip():
                    raise ValueError(key + ' must be a nonempty string')
            getattr(self.control, action)(**data, time_s=time_s)
            return {'accepted': True, 'action': action, 'snapshot': self.control.snapshot()}
        except (ValueError, TypeError) as error:
            return {'accepted': False, 'error': str(error), 'snapshot': self.control.snapshot()}

    def drain_events(self):
        events = self.control.events
        pending = [asdict(event) for event in events[self._published:]]
        self._published = len(events)
        return pending


def main(argv=None):
    # Keep ROS imports at the edge so the acknowledgement contract is testable offline.
    import rclpy
    from rclpy.node import Node
    from std_msgs.msg import String

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contract', required=True)
    parser.add_argument('--artifact', required=True)
    options, ros_args = parser.parse_known_args(argv)
    runtime = StationRuntime(Contract(**json.loads(Path(options.contract).read_text())), options.artifact)
    rclpy.init(args=ros_args)
    node = Node('amhs_station')
    try:
        if node.get_parameter('use_sim_time').value is not True:
            raise ValueError('station runtime requires use_sim_time:=true')
        events = node.create_publisher(String, '/amhs/station/events', 100)
        state = node.create_publisher(String, '/amhs/station/state', 10)
        result = node.create_publisher(String, '/amhs/station/result', 10)

        def publish(publisher, value):
            publisher.publish(String(data=json.dumps(value, allow_nan=False)))

        def flush():
            for event in runtime.drain_events():
                publish(events, event)
            publish(state, runtime.control.snapshot())

        def now():
            return node.get_clock().now().nanoseconds / 1e9

        def receive(message):
            response = runtime.command(message.data, now())
            flush()
            publish(result, response)

        def deadline():
            if runtime.tick(now()):
                flush()
                node.get_logger().info('Run closed; artifact saved to ' + str(runtime.artifact))

        node.create_subscription(String, '/amhs/station/ack', receive, 100)
        node.create_timer(.1, deadline)
        node.get_logger().info('Waiting for simulation clock and external station acknowledgements')
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
