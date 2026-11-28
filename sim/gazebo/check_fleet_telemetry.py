#!/usr/bin/env python3
"""Check passive collection from the existing two-AGV Gazebo review world.

Run in the sourced ROS container; never publishes robot motion commands.
Starts a dedicated bridge/collector, resumes world physics, and stops only
those two child processes after collecting clock and both odometry streams.
"""
import argparse
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys
import time

from amhs_simulator.validation_harness import write_artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    args.output.mkdir(parents=True, exist_ok=False)
    layout = json.loads((root/"config/layouts/legacy-warehouse-ros1-v1.json").read_text())
    starts = {v["id"]: v["start_node"] for v in layout["fleet"][:2]}
    scenario = dict(layout=layout, fleet=starts, jobs=[])
    digest = hashlib.sha256(json.dumps(layout, sort_keys=True, ensure_ascii=True,
                                       allow_nan=False).encode()).hexdigest()
    contract = dict(scenario_id="gazebo-sensor-collection-smoke", layout_version=digest,
                    demand_version=hashlib.sha256(b"[]").hexdigest(),
                    policy_version="sensor-observation-only", seed=0, fleet_size=2,
                    measurement_start_s=0, measurement_end_s=30, drain_end_s=30,
                    expected_job_ids=[], safety_monitors=[])
    mappings = {"/burger_"+str(i)+"/odom": v for i, v in enumerate(starts, 1)}
    bridge = [dict(ros_topic_name="/clock", gz_topic_name="/world/amhs_layout_review/clock",
                   ros_type_name="rosgraph_msgs/msg/Clock", gz_type_name="gz.msgs.Clock",
                   direction="GZ_TO_ROS")]
    bridge += [dict(ros_topic_name=t, gz_topic_name=t, ros_type_name="nav_msgs/msg/Odometry",
                    gz_type_name="gz.msgs.Odometry", direction="GZ_TO_ROS") for t in mappings]
    for name, value in (("scenario.json", scenario), ("contract.json", contract), ("bridge.json", bridge)):
        write_artifact(args.output/name, value)
    collector_cmd = [sys.executable, "-m", "amhs_simulator.fleet_telemetry", "record",
                     "--scenario", str(args.output/"scenario.json"),
                     "--contract", str(args.output/"contract.json"),
                     "--output", str(args.output/"telemetry")]
    for topic, vehicle in mappings.items():
        collector_cmd += ["--odom", vehicle+"="+topic]
    collector_cmd += ["--ros-args", "-p", "use_sim_time:=true"]
    processes = []
    with (args.output/"processes.log").open("x") as output:
        try:
            processes.append(subprocess.Popen(
                ["ros2", "run", "ros_gz_bridge", "parameter_bridge", "--ros-args", "-p",
                 "config_file:="+str(args.output/"bridge.json")], stdout=output, stderr=subprocess.STDOUT))
            processes.append(subprocess.Popen(collector_cmd, stdout=output, stderr=subprocess.STDOUT))
            subprocess.run(
                ["gz", "service", "-s", "/world/amhs_layout_review/control",
                 "--reqtype", "gz.msgs.WorldControl", "--reptype", "gz.msgs.Boolean",
                 "--timeout", "3000", "--req", "pause: false"],
                check=True, timeout=10, stdout=output, stderr=subprocess.STDOUT)
            deadline = time.monotonic()+40
            counts = {}
            while time.monotonic() < deadline:
                if any(p.poll() is not None for p in processes):
                    raise RuntimeError("bridge or collector exited; inspect processes.log")
                path = args.output/"telemetry/events.jsonl"
                counts = {}
                if path.exists():
                    for line in path.read_text().splitlines():
                        try:
                            row = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        counts[row["topic"]] = counts.get(row["topic"], 0)+1
                if all(counts.get(topic, 0) >= 5 for topic in ["/clock", *mappings]):
                    break
                time.sleep(.2)
            else:
                raise TimeoutError("missing Gazebo clock/odometry: "+str(counts))
        finally:
            for process in reversed(processes):
                if process.poll() is None:
                    process.send_signal(signal.SIGINT)
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.terminate()
                        process.wait(timeout=5)
    report = json.loads((args.output/"telemetry/summary.json").read_text())
    assert all(report["topic_counts"].get(topic, 0) >= 5 for topic in ["/clock", *mappings])
    assert report["scope"] == "ros_observation" and report["physical_safety_verified"] is False
    result = dict(status="PASS", scope="gazebo_clock_and_two_odometry_streams",
                  topic_counts=report["topic_counts"], motion_commands_sent=0,
                  missing_controller_topics=report["missing_topics"],
                  physical_fleet_execution_verified=False)
    write_artifact(args.output/"check.json", result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
