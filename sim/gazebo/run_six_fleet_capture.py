#!/usr/bin/env python3
"""Run six Gazebo pickup legs with measured feedback and persistent telemetry.

Uses an isolated Gazebo partition/ROS domain. No cargo or arm confirmations
are fabricated: jobs remain loading after reaching their pickup locations.
"""
import argparse
from contextlib import ExitStack
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from amhs_simulator.layout_preview import build_world
from amhs_simulator.station_scene import add_cell
from amhs_simulator.validation_harness import write_artifact


def prepare(root, output):
    layout = json.loads((root/"config/layouts/legacy-warehouse-ros1-v1.json").read_text())
    vehicles = layout["fleet"][:6]
    nodes = {n["id"]: n for n in layout["nodes"]}
    jobs, motion = [], {}
    for i, vehicle in enumerate(vehicles, 1):
        start = vehicle["start_node"]
        edge = sorted((e for e in layout["segments"] if e["from"] == start), key=lambda e: e["id"])[0]
        pickup = edge["to"]
        dropoff = next(e["to"] for e in layout["segments"] if e["from"] == pickup)
        yaw = math.atan2(nodes[pickup]["y"]-nodes[start]["y"], nodes[pickup]["x"]-nodes[start]["x"])
        motion[vehicle["id"]] = dict(model="burger_"+str(i), spawn_yaw=yaw, max_speed=.07+.01*i)
        jobs.append(dict(id="pickup-"+str(i), pickup=pickup, dropoff=dropoff))
    scenario = dict(scenario_id="six-gazebo-pickup-legs-v1", layout=layout,
                    fleet={v["id"]: v["start_node"] for v in vehicles}, jobs=jobs,
                    motion=motion, ack_timeout_s=60)
    version = lambda obj: hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=True,
                                                   allow_nan=False).encode()).hexdigest()
    contract = dict(scenario_id=scenario["scenario_id"], layout_version=version(layout),
                    demand_version=version(jobs), policy_version="graph-cbs-barrier-v1",
                    seed=0, fleet_size=6, measurement_start_s=0, measurement_end_s=25,
                    drain_end_s=30, expected_job_ids=[j["id"] for j in jobs], safety_monitors=[])
    sdf = build_world(layout, root/"sim/gazebo/worlds/legacy_warehouse.sdf")
    add_cell(sdf, layout, with_arms=False, vehicle_count=6)
    world = sdf.find("world")
    world.set("name", "amhs_fleet_six")
    physics = ET.SubElement(world, "physics", name="pickup_validation", type="ignored")
    ET.SubElement(physics, "max_step_size").text = "0.005"
    ET.SubElement(physics, "real_time_factor").text = "1.0"
    for vehicle, config in motion.items():
        model = world.find("model[@name='"+config["model"]+"']")
        start = nodes[scenario["fleet"][vehicle]]
        model.find("pose").text = f'{start["x"]} {start["y"]} 0.02 0 0 {config["spawn_yaw"]}'
        # This smoke exercises physics/odometry only; skip expensive camera/LiDAR rendering.
        for link in model.findall("link"):
            for sensor in link.findall("sensor"):
                link.remove(sensor)
    for plugin in list(world.findall("plugin")):
        if plugin.get("name") in ("gz::sim::systems::Sensors", "gz::sim::systems::Imu"):
            world.remove(plugin)
    ET.indent(sdf)
    ET.ElementTree(sdf).write(output/"world.sdf", encoding="utf-8", xml_declaration=True)
    bridge = [dict(ros_topic_name="/clock", gz_topic_name="/world/amhs_fleet_six/clock",
                   ros_type_name="rosgraph_msgs/msg/Clock", gz_type_name="gz.msgs.Clock",
                   direction="GZ_TO_ROS")]
    for config in motion.values():
        for suffix, ros_type, gz_type, direction in (
                ("odom", "nav_msgs/msg/Odometry", "gz.msgs.Odometry", "GZ_TO_ROS"),
                ("cmd_vel", "geometry_msgs/msg/Twist", "gz.msgs.Twist", "ROS_TO_GZ")):
            topic = "/"+config["model"]+"/"+suffix
            bridge.append(dict(ros_topic_name=topic, gz_topic_name=topic, ros_type_name=ros_type,
                               gz_type_name=gz_type, direction=direction))
    for name, value in (("scenario.json", scenario), ("contract.json", contract), ("bridge.json", bridge)):
        write_artifact(output/name, value)
    return scenario


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    scenario = prepare(root, output)
    # Keep the user's existing review world and ROS graph separate.
    os.environ["GZ_PARTITION"] = "amhs_six_capture_"+str(os.getpid())
    os.environ["ROS_DOMAIN_ID"] = "84"
    os.environ["GZ_SIM_RESOURCE_PATH"] = str(root/"sim/gazebo/models")
    import rclpy
    from rclpy.node import Node
    from rclpy.parameter import Parameter
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from std_msgs.msg import String

    rclpy.init()
    node = Node("six_fleet_capture_check", parameter_overrides=[Parameter("use_sim_time", value=True)])
    state, observations, results, odom = {}, [], [], {}
    node.create_subscription(String, "/amhs/fleet/state",
                             lambda m: state.update(json.loads(m.data)), 100)
    node.create_subscription(String, "/amhs/fleet/observations",
                             lambda m: observations.append(json.loads(m.data)), 100)
    node.create_subscription(String, "/amhs/fleet/result",
                             lambda m: results.append(json.loads(m.data)), 100)
    for vehicle, config in scenario["motion"].items():
        node.create_subscription(Odometry, "/"+config["model"]+"/odom",
                                 lambda m, v=vehicle: odom.update({v: m}), qos_profile_sensor_data)
    requests = node.create_publisher(String, "/amhs/fleet/input", 100)
    report = dict(status="FAIL", scope="six_physical_pickup_legs",
                  cargo_transfer_verified=False, physical_safety_verified=False)
    processes = []
    deadline = time.monotonic()+300
    with ExitStack() as stack:
        def launch(name, command):
            log = stack.enter_context((output/(name+".log")).open("x"))
            process = subprocess.Popen(command, cwd=root, stdout=log, stderr=subprocess.STDOUT)
            processes.append(process)

        def wait_for(condition):
            while not condition():
                if time.monotonic() >= deadline:
                    raise TimeoutError("capture deadline; inspect process logs")
                if any(p.poll() is not None for p in processes):
                    raise RuntimeError("a child process exited; inspect process logs")
                if state.get("closed", False):
                    raise RuntimeError("measurement closed before required milestone")
                if any(e["kind"] == "motion_fault" and e.get("reason") not in ("run_closed", "shutdown")
                       for e in observations):
                    raise RuntimeError("motion observer reported a fault")
                if state.get("status") == "FAULTED":
                    raise RuntimeError("fleet fault: "+json.dumps(state.get("diagnostics", {}).get("fault")))
                rclpy.spin_once(node, timeout_sec=.02)

        try:
            launch("gazebo", ["gz", "sim", "-s", str(output/"world.sdf")])
            launch("bridge", ["ros2", "run", "ros_gz_bridge", "parameter_bridge", "--ros-args", "-p",
                              "config_file:="+str(output/"bridge.json")])
            collector = [sys.executable, "-m", "amhs_simulator.fleet_telemetry", "record",
                         "--scenario", str(output/"scenario.json"), "--contract", str(output/"contract.json"),
                         "--output", str(output/"telemetry")]
            for vehicle, config in scenario["motion"].items():
                collector += ["--odom", vehicle+"=/"+config["model"]+"/odom"]
            launch("collector", collector+["--ros-args", "-p", "use_sim_time:=true"])
            launch("follower", [sys.executable, "-m", "amhs_simulator.segment_follower",
                                "--scenario", str(output/"scenario.json"),
                                "--ros-args", "-p", "use_sim_time:=true"])
            launch("fleet", [sys.executable, "-m", "amhs_simulator.fleet_runtime",
                             "--scenario", str(output/"scenario.json"), "--contract", str(output/"contract.json"),
                             "--artifact", str(output/"execution.json"),
                             "--ros-args", "-p", "use_sim_time:=true"])
            wait_for(lambda: node.count_publishers("/amhs/fleet/state") >= 1
                     and node.count_subscribers("/amhs/fleet/commands") >= 2
                     and node.count_subscribers("/amhs/fleet/observations") >= 2
                     and node.count_subscribers("/amhs/fleet/transitions") >= 1
                     and requests.get_subscription_count() >= 2)
            control = subprocess.run(
                ["gz", "service", "-s", "/world/amhs_fleet_six/control",
                 "--reqtype", "gz.msgs.WorldControl", "--reptype", "gz.msgs.Boolean",
                 "--timeout", "5000", "--req", "pause: false"],
                check=True, capture_output=True, text=True, timeout=10)
            if "data: true" not in control.stdout:
                raise RuntimeError("Gazebo did not acknowledge unpause")
            wait_for(lambda: len(odom) == 6 and bool(state))
            request_time = node.get_clock().now().nanoseconds/1e9
            if not 0 < request_time < 10:
                raise RuntimeError("startup too late for fixed measurement window")
            for job in scenario["jobs"]:
                requests.publish(String(data=json.dumps(dict(action="submit", job_id=job["id"],
                                                             pickup=job["pickup"], dropoff=job["dropoff"]))))
            wait_for(lambda: len(state.get("jobs", {})) == 6
                     and all(j["phase"] == "loading" for j in state["jobs"].values()))
            loaded_at = node.get_clock().now().nanoseconds/1e9
            wait_for(lambda: state.get("closed", False))
            snapshot = subprocess.run(
                ["gz", "topic", "-e", "-t", "/world/amhs_fleet_six/pose/info",
                 "-n", "1", "--json-output"], check=True, capture_output=True, text=True, timeout=15)
            poses, _ = json.JSONDecoder().raw_decode(snapshot.stdout.lstrip())
            world_poses = {p["name"]: p.get("position", {}) for p in poses.get("pose", []) if "name" in p}
            nodes = {n["id"]: n for n in scenario["layout"]["nodes"]}
            checked = {}
            for vehicle, config in scenario["motion"].items():
                job = next(j for j in state["jobs"].values() if j["vehicle"] == vehicle)
                target = nodes[job["pickup"]]
                position = world_poses[config["model"]]
                error = math.hypot(position.get("x", 0)-target["x"], position.get("y", 0)-target["y"])
                measured = [e for e in observations if e["vehicle_id"] == vehicle and e["kind"] == "arrival_stopped"]
                if error > .05 or len(measured) != 1:
                    raise AssertionError("unverified physical arrival: "+vehicle)
                checked[vehicle] = dict(world_target_error_m=error, observation=measured[0])
            if any(r.get("accepted") is False for r in results):
                raise AssertionError("controller rejected an input")
            if any(e["kind"] == "motion_fault" and e.get("reason") not in ("run_closed", "shutdown")
                   for e in observations):
                raise AssertionError("motion observer reported a fault")
            report.update(status="PASS", loaded_at_s=loaded_at, request_time_s=request_time,
                          vehicles=checked, completed_pickup_legs=6, completed_transport_jobs=0)
        except Exception as error:
            report["error"] = type(error).__name__+": "+str(error)
            raise
        finally:
            for process in reversed(processes):
                if process.poll() is None:
                    process.send_signal(signal.SIGINT)
                    try:
                        process.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        process.terminate()
                        process.wait(timeout=5)
            node.destroy_node()
            rclpy.try_shutdown()
            summary_path = output/"telemetry/summary.json"
            if summary_path.exists():
                summary = json.loads(summary_path.read_text())
                if summary["missing_topics"] or summary["data_quality_issues"]:
                    report.update(status="FAIL", error="incomplete telemetry")
            else:
                report.update(status="FAIL", error=report.get("error", "telemetry summary missing"))
            write_artifact(output/"check.json", report)
    summary = json.loads((output/"telemetry/summary.json").read_text())
    if report["status"] != "PASS" or summary["missing_topics"] or summary["data_quality_issues"]:
        raise AssertionError("incomplete telemetry: "+json.dumps(summary["missing_topics"]))
    print(json.dumps(dict(status=report["status"], completed_pickup_legs=6,
                          loaded_at_s=report["loaded_at_s"], topic_counts=summary["topic_counts"])))


if __name__ == "__main__":
    main()
