"""ROS topic adapter for graph fleet commands and external confirmations."""
import argparse
import hashlib
import json
from pathlib import Path

from amhs_traffic_control.fleet import Fleet
from amhs_traffic_control.graph import Graph, number
from .validation_harness import Contract, Event, evaluate, write_artifact


class FleetRuntime:
    def __init__(self, scenario, contract, artifact):
        graph = Graph.from_dict(scenario["layout"])
        starts = scenario.get("fleet")
        if starts is None:
            entries = scenario["layout"].get("fleet", [])
            starts = {item["id"]: item["start_node"] for item in entries}
            if len(starts) != len(entries):
                raise ValueError("duplicate vehicle")
        digest = hashlib.sha256(json.dumps(scenario["layout"], sort_keys=True,
                                           ensure_ascii=True, allow_nan=False).encode()).hexdigest()
        if (contract.fleet_size != len(starts) or contract.safety_monitors
                or contract.layout_version != digest):
            raise ValueError("runtime requires matching layout/fleet and no unobserved safety claims")
        self.control = Fleet(graph, starts, ack_timeout_s=scenario.get("ack_timeout_s", 30),
                             max_steps=scenario.get("max_steps", 128),
                             max_search=scenario.get("max_search", 100000))
        self.contract, self.artifact = contract, artifact
        self.closed = self._stopped = False
        self._commands, self._published = [], 0
        self._published_transitions = 0
        self._demand = {j["id"]: j for j in scenario["jobs"]}
        if set(self._demand) != set(contract.expected_job_ids) or len(self._demand) != len(scenario["jobs"]):
            raise ValueError("scenario demand must match contract manifest")

    def _stop(self, reason):
        if not self._stopped:
            self._commands = [dict(action="stop", vehicle_id=v, reason=reason)
                              for v in sorted(self.control.positions)]
            self._stopped = True

    def tick(self, time_s):
        number(time_s, "time_s")
        if self.closed or time_s == 0:
            return False
        if time_s >= self.contract.drain_end_s:
            self._stop("run_closed")
            self.control.close(time_s=self.contract.drain_end_s)
            result = evaluate(self.contract, [Event(**e) for e in self.control.events], self.control.snapshot())
            result["execution"] = dict(scope="external_acknowledgements",
                                       final_positions=self.control.positions, pending=self.control.pending,
                                       state_machine_version=1, transitions=self.control.transitions,
                                       final_diagnostics=self.control.diagnostics())
            write_artifact(self.artifact, result)
            self.closed = True
            return True
        self._commands.extend(dict(action="move", **c) for c in self.control.next_batch(time_s=time_s))
        if self.control.status == "FAULTED":
            self._stop("faulted")
        return False

    def command(self, payload, time_s):
        try:
            number(time_s, "simulation clock", positive=True)
            self.tick(time_s)
            if self.closed:
                raise ValueError("run is closed")
            data = json.loads(payload)
            fields = {"submit": {"job_id", "pickup", "dropoff"},
                      "arrive": {"command_id", "vehicle_id", "node_id", "stopped"},
                      "transfer": {"job_id", "cargo_confirmed", "arm_clear"},
                      "block_edges": {"edge_ids"}}
            if not isinstance(data, dict) or not isinstance(data.get("action"), str) or data["action"] not in fields:
                raise ValueError("unknown action")
            action = data.pop("action")
            if set(data) != fields[action]:
                raise ValueError("fields do not match action")
            for key, value in data.items():
                if key in ("cargo_confirmed", "arm_clear", "stopped"):
                    if value is not True:
                        raise ValueError("confirmation requires exact true")
                elif key == "edge_ids":
                    if not isinstance(value, list) or any(not isinstance(v, str) for v in value):
                        raise ValueError("edge_ids must be a list of strings")
                elif not isinstance(value, str) or not value.strip():
                    raise ValueError("nonempty identifier required")
            if action == "submit":
                job = self._demand.get(data["job_id"])
                if (job is None or job["pickup"] != data["pickup"] or job["dropoff"] != data["dropoff"]
                        or not self.contract.measurement_start_s <= time_s < self.contract.measurement_end_s):
                    raise ValueError("request differs from measurement demand manifest")
            method = {"submit": self.control.submit, "arrive": self.control.acknowledge,
                      "transfer": self.control.confirm_transfer, "block_edges": self.control.block_edges}[action]
            method(**data, time_s=time_s)
            self.tick(time_s)
            return dict(accepted=True, action=action, snapshot=self.control.snapshot(),
                        diagnostics=self.control.diagnostics())
        except (ValueError, TypeError, KeyError) as error:
            if self.control.status == "FAULTED":
                self._stop("faulted")
            return dict(accepted=False, error=str(error), snapshot=self.control.snapshot(),
                        diagnostics=self.control.diagnostics())

    def drain_transitions(self):
        transitions = self.control.transitions
        pending = transitions[self._published_transitions:]
        self._published_transitions = len(transitions)
        return pending

    def drain_commands(self):
        pending, self._commands = self._commands, []
        return pending

    def drain_events(self):
        events = self.control.events
        pending = list(events[self._published:])
        self._published = len(events)
        return pending


def main(argv=None):
    import rclpy
    from rclpy.node import Node
    from rclpy.signals import SignalHandlerOptions
    from std_msgs.msg import String

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    options, ros_args = parser.parse_known_args(argv)
    runtime = FleetRuntime(json.loads(options.scenario.read_text(encoding="utf-8-sig")),
                           Contract(**json.loads(options.contract.read_text(encoding="utf-8-sig"))),
                           options.artifact)
    rclpy.init(args=ros_args, signal_handler_options=SignalHandlerOptions.NO)
    node = Node("amhs_fleet")
    commands = None
    try:
        if node.get_parameter("use_sim_time").value is not True:
            raise ValueError("fleet runtime requires use_sim_time:=true")
        commands = node.create_publisher(String, "/amhs/fleet/commands", 100)
        events = node.create_publisher(String, "/amhs/fleet/events", 100)
        transitions = node.create_publisher(String, "/amhs/fleet/transitions", 100)
        state = node.create_publisher(String, "/amhs/fleet/state", 10)
        results = node.create_publisher(String, "/amhs/fleet/result", 100)

        def publish(publisher, value):
            publisher.publish(String(data=json.dumps(value, allow_nan=False)))

        def now():
            return node.get_clock().now().nanoseconds/1e9

        def flush():
            for command in runtime.drain_commands():
                publish(commands, command)
            for event in runtime.drain_events():
                publish(events, event)
            for transition in runtime.drain_transitions():
                publish(transitions, transition)
            publish(state, dict(positions=runtime.control.positions, jobs=runtime.control.jobs,
                                cargo=runtime.control.cargo, pending=runtime.control.pending,
                                status=runtime.control.status, closed=runtime.closed,
                                diagnostics=runtime.control.diagnostics()))

        def receive(message):
            publish(results, runtime.command(message.data, now()))
            flush()

        def timer():
            runtime.tick(now())
            flush()

        node.create_subscription(String, "/amhs/fleet/input", receive, 100)
        node.create_timer(.1, timer)
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            runtime._stop("shutdown")
            if commands is not None:
                for command in runtime.drain_commands():
                    commands.publish(String(data=json.dumps(command)))
        finally:
            node.destroy_node()
            rclpy.shutdown()


if __name__ == "__main__":
    main()
