"""Generate and verify the replacement industrial loading/unloading arm cell.

Two KUKA arms and one industrial AGV; no gripper, attachment or transfer is fabricated.
"""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import time
import xml.etree.ElementTree as E

def put(parent, tag, text=None, **attrs):
    child = E.SubElement(parent, tag, attrs)
    if text is not None:
        child.text = str(text)
    return child

def prepare(root, output):
    sdf = E.Element("sdf", version="1.12")
    world = put(sdf, "world", name="industrial_arm_review")
    put(world, "gravity", "0 0 -9.81")
    physics = put(world, "physics", name="default", type="ignored")
    put(physics, "max_step_size", ".001")
    for name in ("Physics", "UserCommands", "SceneBroadcaster"):
        filename = {"Physics":"physics", "UserCommands":"user-commands", "SceneBroadcaster":"scene-broadcaster"}[name]
        put(world, "plugin", filename="gz-sim-"+filename+"-system", name="gz::sim::systems::"+name)
    light = put(world, "light", name="sun", type="directional")
    put(light, "pose", "0 0 10 0 0 0")
    put(light, "diffuse", ".9 .9 .9 1")
    put(light, "direction", "-.5 .3 -1")
    def box(name, pose, size):
        model = put(world, "model", name=name)
        put(model, "static", "true")
        put(model, "pose", pose)
        link = put(model, "link", name="body")
        for tag in ("collision", "visual"):
            shape = put(put(put(link, tag, name=tag), "geometry"), "box")
            put(shape, "size", size)
        return model
    box("floor", "3 0 -.05 0 0 0", "12 8 .1")
    # Separate anchored supports: base mounting height is not the grasp TCP height.
    box("loading_pedestal", "0 0 .3 0 0 0", ".8 .8 .6")
    box("unloading_pedestal", "6 0 .3 0 0 0", ".8 .8 .6")
    box("pickup_table", "1.5 -1 .3 0 0 0", ".8 .8 .6")
    box("dropoff_table", "7.5 -1 .3 0 0 0", ".8 .8 .6")
    for asset, name, pose in (
            ("kuka_kr50_r2100", "loading_arm", "0 0 .6 0 0 0"),
            ("kuka_kr50_r2100", "unloading_arm", "6 0 .6 0 0 0"),
            ("industrial_agv", "agv_1", "1.5 1 .002 0 0 0"),
            ("cargo_box", "parcel_30kg", "1.5 -1 .751 0 0 0")):
        model = copy.deepcopy(E.parse(root/"sim/gazebo/models"/asset/"model.sdf").getroot().find("model"))
        model.set("name", name)
        if asset == "cargo_box":
            # Legacy SDF 1.7 link names cannot be embedded unchanged in SDF 1.12.
            model.find("link").set("name", "box_link_0")
            material = model.find(".//visual/material")
            for child in list(material):
                material.remove(child)
            put(material, "diffuse", ".65 .4 .15 1")
            put(material, "ambient", ".65 .4 .15 1")
        pose_node = model.find("pose")
        if pose_node is None:
            pose_node = put(model, "pose")
        pose_node.text = pose
        for item in model.iter():
            if item.tag in ("frame_id", "child_frame_id") and item.text:
                item.text = item.text.replace(asset+"/", name+"/")
            if item.tag in ("topic", "odom_topic", "tf_topic") and item.text:
                item.text = item.text.replace("/model/"+asset+"/", "/"+name+"/").replace("/"+asset+"/", "/"+name+"/")
        for link in model.findall("link"):
            for sensor in link.findall("sensor"):
                link.remove(sensor)
        world.append(model)
    E.indent(sdf)
    E.ElementTree(sdf).write(output/"world.sdf", encoding="utf-8", xml_declaration=True)
    bridges = [dict(ros_topic_name="/clock", gz_topic_name="/world/industrial_arm_review/clock",
                    ros_type_name="rosgraph_msgs/msg/Clock", gz_type_name="gz.msgs.Clock", direction="GZ_TO_ROS")]
    for arm in ("loading_arm", "unloading_arm"):
        bridges.append(dict(ros_topic_name="/"+arm+"/joint_states", gz_topic_name="/"+arm+"/joint_states",
                            ros_type_name="sensor_msgs/msg/JointState", gz_type_name="gz.msgs.Model", direction="GZ_TO_ROS"))
        for i in range(1, 7):
            topic = "/"+arm+"/joint_"+str(i)+"/cmd_pos"
            bridges.append(dict(ros_topic_name=topic, gz_topic_name=topic, ros_type_name="std_msgs/msg/Float64",
                                gz_type_name="gz.msgs.Double", direction="ROS_TO_GZ"))
    (output/"station_geometry.json").write_text(json.dumps(dict(
        arm_base_z_m=.6, pedestal_top_z_m=.6, table_top_z_m=.6, agv_deck_top_z_m=.6,
        parcel_center_z_m=.75, parcel_top_z_m=.9,
        side_grasp_tcp_z_m=.75, top_grasp_contact_z_m=.9,
        grasp_method="not_commissioned", tcp_offset="requires_selected_end_effector",
        note="Grasp target and base height differ; loaded chassis tray height must be measured."), indent=2))
    (output/"bridge.json").write_text(json.dumps(bridges, indent=2)+"\n")
    (output/"review.config").write_text('<window><width>1280</width><height>900</height></window><plugin filename="MinimalScene" name="3D View"><engine>ogre2</engine><scene>scene</scene><ambient_light>0.8 0.8 0.8</ambient_light><camera_pose>9 -8 6 0 .5 2.2</camera_pose></plugin><plugin filename="GzSceneManager" name="Scene Manager"/><plugin filename="InteractiveViewControl" name="View control"/><plugin filename="EntityTree" name="Entity tree"/>')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--gui", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    prepare(root, output)
    os.environ["GZ_PARTITION"] = "industrial_arm_"+str(os.getpid())
    os.environ["ROS_DOMAIN_ID"] = "85"
    os.environ["GZ_SIM_RESOURCE_PATH"] = str(root/"sim/gazebo/models")
    import rclpy
    from rclpy.node import Node
    from rclpy.parameter import Parameter
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import JointState
    from std_msgs.msg import Float64
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = Node("industrial_arm_check", parameter_overrides=[Parameter("use_sim_time", value=True)])
    samples, velocities, publishers, processes, logs = {}, {}, {}, [], []
    report = dict(status="FAIL", scope="unloaded_industrial_arm_control", grasp_verified=False,
                  payload_dynamics_verified=False, cargo_kg=30, arms={})
    deadline = time.monotonic()+180
    names = ("loading_arm", "unloading_arm")
    for arm in names:
        def receive(message, arm=arm):
            samples[arm] = (time.monotonic(), dict(zip(message.name, message.position)))
            velocities[arm] = dict(zip(message.name, message.velocity))
        node.create_subscription(JointState, "/"+arm+"/joint_states", receive, qos_profile_sensor_data)
        for i in range(1, 7):
            publishers[arm, "joint_"+str(i)] = node.create_publisher(Float64, "/"+arm+"/joint_"+str(i)+"/cmd_pos", 10)
    def wait(condition):
        while not condition():
            if time.monotonic() > deadline or any(p.poll() is not None for p in processes):
                raise TimeoutError("arm verification stopped; inspect logs")
            rclpy.spin_once(node, timeout_sec=.05)
    def snapshot():
        raw = subprocess.check_output(["gz", "topic", "-e", "-t", "/world/industrial_arm_review/pose/info",
                                       "-n", "1", "--json-output"], text=True, timeout=15)
        (output/"world-pose.json").write_text(raw)
        return json.JSONDecoder().raw_decode(raw.lstrip())[0]
    try:
        for name, command in (
            ("gazebo", ["gz", "sim", "-r"]+([] if args.gui else ["-s"])+["--gui-config", str(output/"review.config"), str(output/"world.sdf")]),
            ("bridge", ["ros2", "run", "ros_gz_bridge", "parameter_bridge", "--ros-args", "-p", "config_file:="+str(output/"bridge.json")])):
            log = (output/(name+".log")).open("x")
            logs.append(log)
            processes.append(subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT))
        wait(lambda: len(samples) == 2 and all(p.get_subscription_count() for p in publishers.values()))
        before = {arm: dict(samples[arm][1]) for arm in names}
        targets = {"joint_1": .1, "joint_2": -.1, "joint_3": .1,
                   "joint_4": .1, "joint_5": .1, "joint_6": .1}
        issued = time.monotonic()
        for (arm, joint), publisher in publishers.items():
            publisher.publish(Float64(data=targets[joint]))
        settled_since = [None]
        def converged():
            ready = all(samples[arm][0] > issued and time.monotonic()-samples[arm][0] < 1
                       and all(j in samples[arm][1] and math.isfinite(samples[arm][1][j])
                               and abs(samples[arm][1][j]-v) < .04
                               and abs(velocities[arm].get(j, math.inf)) < .02 for j, v in targets.items())
                       for arm in names)
            now = node.get_clock().now().nanoseconds/1e9
            if not ready:
                settled_since[0] = None
                return False
            if settled_since[0] is None:
                settled_since[0] = now
            return now-settled_since[0] >= 1.0
        wait(converged)
        for arm in names:
            report["arms"][arm] = dict(before=before[arm], measured=samples[arm][1], velocities=velocities[arm], targets=targets)
        poses = snapshot()
        found = {p["name"]: p.get("position", {}) for p in poses["pose"] if "name" in p}
        for name in ("loading_arm", "unloading_arm", "agv_1", "parcel_30kg"):
            if name not in found:
                raise AssertionError("world model missing: "+name)
        if abs(found["agv_1"].get("z", 0)) > .02:
            raise AssertionError("AGV deck height differs from 0.6 m design")
        if abs(found["parcel_30kg"].get("z", 0)-.75) > .03:
            raise AssertionError("30 kg parcel is not supported by pickup table")
        report.update(status="PASS", clock_s=node.get_clock().now().nanoseconds/1e9, world_models={n: found[n] for n in ("loading_arm", "unloading_arm", "loading_pedestal", "unloading_pedestal", "pickup_table", "dropoff_table", "agv_1", "parcel_30kg")}, settled_duration_s=1.0)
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
        for log in logs:
            log.close()
        node.destroy_node()
        rclpy.try_shutdown()
        (output/"check.json").write_text(json.dumps(report, indent=2)+"\n")
        print(json.dumps(dict(status=report["status"], scope=report["scope"])))

if __name__ == "__main__":
    main()
