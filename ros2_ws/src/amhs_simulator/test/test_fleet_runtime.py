"""ROS-facing command contract tested without pretending ROS transport was exercised."""
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from amhs_simulator.fleet_runtime import FleetRuntime
from amhs_simulator.fleet_validation import run_scenario, replay_execution
from amhs_simulator.validation_harness import Contract
from test_fleet_validation import scenario


class RuntimeTests(unittest.TestCase):
    def runtime(self, artifact):
        raw = scenario()
        contract = run_scenario(raw)["contract"]
        contract["safety_monitors"] = []
        return FleetRuntime(raw, Contract(**contract), artifact)

    def test_live_commands_require_clock_arrival_and_external_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            runtime = self.runtime(Path(tmp)/"run.json")
            send = lambda data, t: runtime.command(json.dumps(data), t)
            request = {"action": "submit", "job_id": "j1", "pickup": "b", "dropoff": "c"}
            self.assertFalse(send(request, 0)["accepted"])
            self.assertTrue(send(request, 1)["accepted"])
            commands = runtime.drain_commands()
            move = next(c for c in commands if c["action"] == "move")
            self.assertFalse(send({"action": "arrive", "command_id": move["command_id"],
                                   "vehicle_id": move["vehicle_id"], "node_id": move["target"],
                                   "stopped": 1}, 2)["accepted"])
            self.assertTrue(send({"action": "arrive", "command_id": move["command_id"],
                                  "vehicle_id": move["vehicle_id"], "node_id": move["target"],
                                  "stopped": True}, 2)["accepted"])
            self.assertTrue(send({"action": "transfer", "job_id": "j1",
                                  "cargo_confirmed": True, "arm_clear": True}, 3)["accepted"])
            self.assertTrue(runtime.drain_commands())
            self.assertTrue(runtime.drain_events())
            self.assertEqual(runtime.drain_events(), [])

    def test_fault_and_closure_emit_stop_and_keep_harness_honest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"run.json"
            runtime = self.runtime(path)
            runtime.command(json.dumps({"action":"submit", "job_id":"j1",
                                        "pickup":"b", "dropoff":"c"}), 1)
            runtime.drain_commands()
            runtime.tick(40)
            self.assertEqual({c["action"] for c in runtime.drain_commands()}, {"stop"})
            runtime.tick(60)
            result = json.loads(path.read_text())
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["gates"]["integrity"]["status"], "FAIL")
            self.assertEqual(result["execution"]["scope"], "external_acknowledgements")
            self.assertFalse(runtime.command("{}", 61)["accepted"])

    def test_live_adapter_rejects_unobserved_safety_claims_and_bad_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = scenario()
            with self.assertRaises(ValueError):
                FleetRuntime(raw, Contract(**run_scenario(raw)["contract"]), Path(tmp)/"run.json")
            runtime = self.runtime(Path(tmp)/"run.json")
            for payload in ("[]", "null", "{", '{"action":"unknown"}',
                            '{"action":"submit","job_id":"unknown","pickup":"a","dropoff":"b"}'):
                self.assertFalse(runtime.command(payload, 1)["accepted"])

    def test_execution_replay_recalculates_trajectory_and_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"run.json"
            result = run_scenario(scenario())
            path.write_text(json.dumps(result))
            self.assertEqual(replay_execution(path), result)
            result["execution"]["frames"][0]["positions"]["one"] = "tampered"
            path.write_text(json.dumps(result))
            with self.assertRaises(ValueError):
                replay_execution(path)


    def test_ros_wiring_stops_all_vehicles_when_transport_raises(self):
        from amhs_simulator.fleet_runtime import main
        published, subscriptions, timers = {}, {}, []
        class Node:
            def __init__(self, name):
                self.name = name
            def get_parameter(self, name):
                return SimpleNamespace(value=True)
            def create_publisher(self, message_type, topic, depth):
                published[topic] = []
                return SimpleNamespace(publish=published[topic].append)
            def create_subscription(self, message_type, topic, callback, depth):
                subscriptions[topic] = callback
            def create_timer(self, interval, callback):
                timers.append(callback)
            def get_clock(self):
                return SimpleNamespace(now=lambda: SimpleNamespace(nanoseconds=1_000_000_000))
            def destroy_node(self):
                pass
        def spin(node):
            subscriptions["/amhs/fleet/input"](SimpleNamespace(data=json.dumps(
                dict(action="submit", job_id="j1", pickup="b", dropoff="c"))))
            timers[0]()
            raise RuntimeError("transport lost")
        modules = {"rclpy": SimpleNamespace(init=lambda args, signal_handler_options: None, spin=spin, shutdown=lambda: None),
                   "rclpy.node": SimpleNamespace(Node=Node),
                   "rclpy.signals": SimpleNamespace(SignalHandlerOptions=SimpleNamespace(NO=0)),
                   "std_msgs": SimpleNamespace(),
                   "std_msgs.msg": SimpleNamespace(String=lambda **kw: SimpleNamespace(**kw))}
        with tempfile.TemporaryDirectory() as tmp:
            raw = scenario()
            contract = run_scenario(raw)["contract"]
            contract["safety_monitors"] = []
            config, spec, artifact = [Path(tmp)/n for n in ("scenario.json", "contract.json", "run.json")]
            config.write_text(json.dumps(raw))
            spec.write_text(json.dumps(contract))
            with patch.dict("sys.modules", modules), self.assertRaisesRegex(RuntimeError, "transport lost"):
                main(["--scenario", str(config), "--contract", str(spec), "--artifact", str(artifact)])
        messages = [json.loads(m.data) for m in published["/amhs/fleet/commands"]]
        self.assertEqual({m["vehicle_id"] for m in messages if m["action"] == "stop"}, {"one", "two"})
        self.assertTrue(published["/amhs/fleet/events"])


if __name__ == "__main__":
    unittest.main()
