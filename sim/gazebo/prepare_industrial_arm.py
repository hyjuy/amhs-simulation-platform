"""Vendor the pinned KUKA KR 50 R2100 model and adapt its URDF to native Gazebo."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as E

COMMIT = "e7d54de497aede62e65ff67249f4974b19a6928d"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    upstream = args.upstream.resolve()
    actual = subprocess.check_output(["git", "-c", "safe.directory="+str(upstream), "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()
    if actual != COMMIT:
        raise ValueError("upstream commit differs from pinned source")
    target = root/"sim/gazebo/models/kuka_kr50_r2100"
    target.mkdir(exist_ok=True)
    source = target/"source"
    source.mkdir(exist_ok=True)
    shutil.copy2(upstream/"LICENSE", target/"LICENSE")
    macro = upstream/"kuka_iontec_support/urdf/kr50_r2100_macro.xacro"
    shutil.copy2(macro, source/macro.name)
    shutil.copytree(upstream/"kuka_iontec_support/meshes/kr50_r2100", target/"meshes", dirs_exist_ok=True)
    wrapper = source/"gazebo.urdf.xacro"
    wrapper.write_text('''<robot xmlns:xacro="http://www.ros.org/wiki/xacro" name="kuka_kr50_r2100">
<xacro:include filename="kr50_r2100_macro.xacro"/>
<xacro:kuka_kr50_r2100_robot prefix="" package_name="kuka_iontec_support"/>
<link name="world"/>
<joint name="world_fixed" type="fixed"><parent link="world"/><child link="base_link"/></joint>
</robot>
''')
    urdf = subprocess.check_output(["xacro", str(wrapper)], text=True)
    urdf = urdf.replace("package://kuka_iontec_support/meshes/kr50_r2100/", "model://kuka_kr50_r2100/meshes/")
    (source/"robot.urdf").write_text(urdf)
    converted = subprocess.check_output(["gz", "sdf", "-p", str(source/"robot.urdf")], text=True)
    sdf = E.fromstring(converted)
    model = sdf.find("model")
    for joint in model.findall("joint[@type='revolute']"):
        # Simulation tuning only; upstream effort and velocity ceilings remain unchanged.
        number = int(joint.get("name").split("_")[-1])
        effort = float(joint.findtext("axis/limit/effort"))
        plugin = E.SubElement(model, "plugin", filename="gz-sim-joint-position-controller-system",
                              name="gz::sim::systems::JointPositionController")
        values = dict(joint_name=joint.get("name"),
                      topic="/kuka_kr50_r2100/"+joint.get("name")+"/cmd_pos",
                      p_gain=100000 if number <= 3 else (300 if number == 6 else 3000),
                      i_gain=200 if number <= 3 else 50,
                      d_gain=3000 if number <= 3 else (2 if number == 6 else 20),
                      cmd_max=effort, cmd_min=-effort, initial_position=0)
        for key, value in values.items():
            E.SubElement(plugin, key).text = str(value)
    plugin = E.SubElement(model, "plugin", filename="gz-sim-joint-state-publisher-system",
                          name="gz::sim::systems::JointStatePublisher")
    E.SubElement(plugin, "topic").text = "/kuka_kr50_r2100/joint_states"
    E.indent(sdf)
    E.ElementTree(sdf).write(target/"model.sdf", encoding="utf-8", xml_declaration=True)
    (target/"model.config").write_text('<model><name>KUKA KR 50 R2100</name><version>1.0</version><sdf version="1.12">model.sdf</sdf><description>Pinned industrial arm; no gripper or grasp verification.</description></model>\n')
    provenance = dict(upstream_url="https://github.com/kroshu/kuka_robot_descriptions",
                      upstream_commit=actual, rated_payload_kg=50, reach_m=2.101,
                      grasp_verified=False, payload_dynamics_verified=False,
                      controller="native Gazebo PID; simulation tuning, not KUKA servo behavior",
                      files={str(p.relative_to(target)): hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in sorted(target.rglob("*")) if p.is_file() and p.name != "provenance.json"})
    (target/"provenance.json").write_text(json.dumps(provenance, indent=2)+"\n")
    print(target)

if __name__ == "__main__":
    main()
