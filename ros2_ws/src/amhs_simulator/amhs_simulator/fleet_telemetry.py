"""Passive fleet/Gazebo telemetry and reproducible offline collection (stdlib core)."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from uuid import uuid4

from amhs_traffic_control.graph import number
from .validation_harness import _json_safe, write_artifact

PREFIX = "/amhs/fleet/"
TOPICS = [PREFIX+n for n in ("input", "commands", "events", "transitions", "state", "result", "observations")]


class Journal:
    """One new directory per run; flush each record, never overwrite raw evidence."""
    def __init__(self, directory, manifest):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=False)
        self.manifest = dict(manifest, schema_version=1, run_id=str(uuid4()),
                             created_at=datetime.now(timezone.utc).isoformat(),
                             collector_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        write_artifact(self.directory/"manifest.json", self.manifest)
        self.stream = (self.directory/"events.jsonl").open("x", encoding="utf-8")
        self.sequence, self.epoch, self.last_clock = 0, 0, None
        self.started = time.monotonic()

    def record(self, topic, payload, time_s=None, *, vehicle_id=None, source_time_s=None):
        if time_s is not None:
            number(time_s, "simulation time")
        if source_time_s is not None:
            number(source_time_s, "source time")
        if topic == "/clock" and time_s is not None:
            if self.last_clock is not None and time_s < self.last_clock:
                self.epoch += 1
            self.last_clock = time_s
        self.sequence += 1
        row = dict(schema_version=1, run_id=self.manifest["run_id"], sequence=self.sequence,
                   clock_epoch=self.epoch, topic=topic, simulation_time_s=time_s,
                   source_time_s=source_time_s, vehicle_id=vehicle_id,
                   received_at=datetime.now(timezone.utc).isoformat(),
                   received_monotonic_s=time.monotonic()-self.started, payload=_json_safe(payload))
        self.stream.write(json.dumps(row, ensure_ascii=True, allow_nan=False)+"\n")
        self.stream.flush()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stream.close()


def export_execution(result, directory):
    execution = result["execution"]
    if execution["scope"] != "discrete_graph_simulation" or "state_machine_version" not in execution:
        raise ValueError("export requires a graph execution artifact with exact transitions")
    manifest = dict(scope=execution["scope"], contract=result["contract"],
                    scenario=execution["scenario"], expected_topics=[PREFIX+"transitions", PREFIX+"state"],
                    timing="simulated graph ticks, not measured physical travel")
    with Journal(directory, manifest) as log:
        write_artifact(log.directory/"execution.json", result)
        rows = []
        for event in result["events"]:
            rows.append((event["time_s"], PREFIX+"events", event))
        for transition in execution["transitions"]:
            rows.append((transition["time_s"], PREFIX+"transitions", transition))
        for frame in execution["frames"]:
            rows.append((frame["time_s"], PREFIX+"state", frame))
            for command in frame["commands"]:
                rows.append((frame["time_s"], PREFIX+"commands", command))
        rows.append((result["contract"]["drain_end_s"], "validation/result",
                     dict(status=result["status"], metrics=result["metrics"],
                          final_snapshot=result["final_snapshot"], gates=result["gates"])))
        for t, topic, payload in sorted(rows, key=lambda item: item[0]):
            log.record(topic, payload, t, source_time_s=t)


def _csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def summarize(directory):
    """Rebuild derived files. Gaps/censoring remain visible; no physical-safety claim."""
    directory = Path(directory)
    manifest = json.loads((directory/"manifest.json").read_text(encoding="utf-8"))
    counts, totals = Counter(), Counter()
    active, last_sequence, horizons = {}, {}, {}
    intervals, waits, issues = [], [], []
    validation, final_jobs = {}, {}
    previous_record = 0

    def interval(key, end, censored):
        state = active.pop(key)
        duration = end-state["start_s"]
        if duration < 0:
            issues.append("transition time regressed: "+str(key))
            return
        if state["state"] != "CLOSED":
            intervals.append(dict(clock_epoch=key[0], vehicle_id=key[1], **state,
                                  end_s=end, duration_s=duration, censored=censored))
            totals[state["state"]] += duration

    with (directory/"events.jsonl").open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                issues.append("unreadable journal line "+str(line_number))
                continue
            if row["run_id"] != manifest["run_id"] or row["sequence"] != previous_record+1:
                issues.append("journal identity/sequence mismatch at "+str(line_number))
            previous_record = row["sequence"]
            topic, data, epoch = row["topic"], row["payload"], row["clock_epoch"]
            counts[topic] += 1
            t = row["simulation_time_s"]
            if t is not None:
                horizons[epoch] = max(horizons.get(epoch, 0), t)
            if not isinstance(data, dict):
                continue
            if data.get("decode_error"):
                issues.append("invalid JSON message at "+str(line_number))
            if topic == PREFIX+"transitions":
                try:
                    number(data["time_s"], "transition time")
                    if (type(data["sequence"]) is not int or data["sequence"] < 1
                            or any(not isinstance(data[k], str) or not data[k]
                                   for k in ("vehicle_id", "from", "to"))):
                        raise ValueError("invalid transition")
                except (ValueError, TypeError, KeyError):
                    issues.append("invalid transition at "+str(line_number))
                    continue
                key = epoch, data["vehicle_id"]
                sequence = data["sequence"]
                if sequence != last_sequence.get(key, 0)+1:
                    issues.append("missing/duplicate transition: "+str(key))
                    # Do not attribute an unobserved gap to the previous state.
                    active.pop(key, None)
                last_sequence[key] = sequence
                if key in active:
                    if active[key]["state"] != data["from"]:
                        issues.append("transition state mismatch: "+str(key))
                        active.pop(key)
                    else:
                        interval(key, data["time_s"], data["to"] == "CLOSED")
                active[key] = dict(state=data["to"], start_s=data["time_s"],
                                   reason=data.get("reason"), job_id=data.get("job_id"),
                                   command_id=data.get("command_id"))
            if topic == PREFIX+"state":
                diag = data.get("diagnostics", {})
                if data.get("jobs") is not None:
                    final_jobs = data["jobs"]
                for vehicle, state in diag.get("robots", {}).items():
                    if state["state"] not in ("WAITING_ROUTE", "WAITING_BARRIER", "LOADING", "UNLOADING"):
                        continue
                    waits.append(dict(clock_epoch=epoch, simulation_time_s=t, vehicle_id=vehicle,
                                      state=state["state"], reason=state.get("reason"),
                                      job_id=state.get("job_id"), command_id=state.get("command_id"),
                                      position=state.get("position"),
                                      waiting_for_command_ids=json.dumps(state.get("waiting_for_command_ids", [])),
                                      held_resources=json.dumps(state.get("held_resources", [])),
                                      outgoing=json.dumps(state.get("outgoing", []))))
            if topic == "validation/result":
                validation = data
    for key in list(active):
        interval(key, horizons.get(key[0], active[key]["start_s"]), True)
    if len(horizons) > 1:
        issues.append("simulation clock reset; intervals separated by clock_epoch")
    missing = sorted(set(manifest.get("expected_topics", []))-set(counts))
    report = dict(schema_version=1, run_id=manifest["run_id"], scope=manifest["scope"],
                  fleet_size=manifest.get("contract", {}).get("fleet_size"),
                  topic_counts=dict(counts), missing_topics=missing, data_quality_issues=issues,
                  intervals_complete=not issues and counts[PREFIX+"transitions"] > 0,
                  state_robot_seconds=dict(totals), state_interval_count=len(intervals),
                  censored_interval_count=sum(r["censored"] for r in intervals),
                  validation_status=validation.get("status", "NOT_EVALUATED"),
                  metrics=validation.get("metrics", {}), final_jobs=final_jobs,
                  final_snapshot=validation.get("final_snapshot"),
                  physical_safety_verified=False,
                  limitations=["ROS receipt time is not physical arrival time.",
                               "Wait samples are occupancy observations, not causal or deadlock proof.",
                               "Intervals start at first observed transition; initial idle time is excluded.",
                               "State totals include observed censored durations, in robot-seconds.",
                               "Missing sensors or confirmations are not replaced by fabricated values."])
    _csv(directory/"state_intervals.csv",
         ["clock_epoch", "vehicle_id", "state", "start_s", "end_s", "duration_s",
          "censored", "reason", "job_id", "command_id"], intervals)
    _csv(directory/"wait_samples.csv",
         ["clock_epoch", "simulation_time_s", "vehicle_id", "state", "reason",
          "job_id", "command_id", "position", "waiting_for_command_ids", "held_resources", "outgoing"], waits)
    (directory/"summary.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n",
                                         encoding="utf-8")
    return report


def record_ros(directory, scenario_path, contract_path, odom, ros_args):
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from rosgraph_msgs.msg import Clock
    from std_msgs.msg import String
    from rosidl_runtime_py.convert import message_to_ordereddict

    scenario = json.loads(scenario_path.read_text(encoding="utf-8-sig"))
    contract = json.loads(contract_path.read_text(encoding="utf-8-sig"))
    from .validation_harness import Contract
    spec = Contract(**contract)
    layout_hash = hashlib.sha256(json.dumps(scenario["layout"], sort_keys=True,
                                            ensure_ascii=True, allow_nan=False).encode()).hexdigest()
    vehicles = scenario.get("fleet")
    if vehicles is None:
        vehicles = {v["id"]: v["start_node"] for v in scenario["layout"]["fleet"]}
    if layout_hash != spec.layout_version or len(vehicles) != spec.fleet_size:
        raise ValueError("scenario layout/fleet differs from contract")
    if set(j["id"] for j in scenario["jobs"]) != set(spec.expected_job_ids):
        raise ValueError("scenario demand differs from contract")
    mappings = {}
    for value in odom:
        vehicle, separator, topic = value.partition("=")
        if not separator or vehicle not in vehicles or not topic.startswith("/") or topic in mappings:
            raise ValueError("--odom requires a unique vehicle_id=/topic from the scenario")
        if vehicle in mappings.values():
            raise ValueError("duplicate odometry vehicle")
        mappings[topic] = vehicle
    manifest = dict(scope="ros_observation", scenario=scenario, contract=contract,
                    expected_topics=TOPICS+["/clock"]+list(mappings), odometry_topics=mappings,
                    timing="simulation clock at receipt; odometry retains its header stamp")
    rclpy.init(args=ros_args)
    node = Node("amhs_fleet_telemetry")
    created = False
    try:
        if node.get_parameter("use_sim_time").value is not True:
            raise ValueError("collector requires use_sim_time:=true")
        with Journal(directory, manifest) as log:
            created = True
            clock_seen = False

            def now():
                return node.get_clock().now().nanoseconds/1e9 if clock_seen else None

            def receive_clock(message):
                nonlocal clock_seen
                t = message.clock.sec+message.clock.nanosec/1e9
                log.record("/clock", message_to_ordereddict(message), t, source_time_s=t)
                clock_seen = True

            def receive_json(topic, message):
                try:
                    payload = json.loads(message.data)
                except (ValueError, TypeError) as error:
                    payload = dict(raw=message.data, decode_error=str(error))
                source_t = payload.get("time_s", payload.get("issued_s")) if isinstance(payload, dict) else None
                # Preserve malformed producer data without passing it as a validated timestamp.
                try:
                    if source_t is not None:
                        number(source_t, "producer time")
                except ValueError:
                    source_t = None
                log.record(topic, payload, now(), source_time_s=source_t)

            def receive_odom(topic, message):
                stamp = message.header.stamp
                log.record(topic, message_to_ordereddict(message), now(),
                           vehicle_id=mappings[topic], source_time_s=stamp.sec+stamp.nanosec/1e9)

            node.create_subscription(Clock, "/clock", receive_clock, qos_profile_sensor_data)
            for topic in TOPICS:
                node.create_subscription(String, topic, lambda message, topic=topic: receive_json(topic, message), 1000)
            for topic in mappings:
                node.create_subscription(Odometry, topic, lambda message, topic=topic: receive_odom(topic, message),
                                         qos_profile_sensor_data)
            node.get_logger().info("Passive telemetry recording to "+str(directory)+"; Ctrl-C to summarize")
            try:
                rclpy.spin(node)
            except KeyboardInterrupt:
                pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
        if created:
            summarize(directory)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for name in ("simulate", "export"):
        sub = commands.add_parser(name)
        sub.add_argument("input", type=Path)
        sub.add_argument("--output", type=Path, required=True)
    sub = commands.add_parser("summarize")
    sub.add_argument("directory", type=Path)
    sub = commands.add_parser("record")
    sub.add_argument("--scenario", type=Path, required=True)
    sub.add_argument("--contract", type=Path, required=True)
    sub.add_argument("--output", type=Path, required=True)
    sub.add_argument("--odom", action="append", default=[], metavar="VEHICLE=/TOPIC")
    args, ros_args = parser.parse_known_args(argv)
    if ros_args and args.mode != "record":
        parser.error("unrecognized arguments: "+" ".join(ros_args))
    try:
        if args.mode == "record":
            record_ros(args.output, args.scenario, args.contract, args.odom, ros_args)
            return 0
        if args.mode == "summarize":
            report = summarize(args.directory)
        else:
            raw = json.loads(args.input.read_text(encoding="utf-8-sig"))
            if args.mode == "simulate":
                from .fleet_validation import run_scenario
                raw = run_scenario(raw)
            export_execution(raw, args.output)
            report = summarize(args.output)
        print(json.dumps(report, sort_keys=True))
        return 1 if report["validation_status"] == "FAIL" else 0
    except (ValueError, TypeError, KeyError, OSError) as error:
        parser.exit(1, str(error)+"\n")


if __name__ == "__main__":
    raise SystemExit(main())