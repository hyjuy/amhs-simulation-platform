"""Adapt gz sdf output; run in the project root after xacro and gz sdf -p."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = ET.parse('artifacts/open_manipulator_x.sdf').getroot()
model = root.find('model')
for uri in model.findall('.//mesh/uri'):
    uri.text = uri.text.replace('open_manipulator_description/meshes/open_manipulator_x/', 'open_manipulator_x/meshes/')
# DART has no mimic constraint: independent palm PID controllers share one target.
axis = model.find("joint[@name='gripper_right_joint']/axis")
axis.remove(axis.find('mimic'))
fixed = ET.SubElement(model, 'joint', name='world_fixed', type='fixed')
ET.SubElement(fixed, 'parent').text = 'world'
ET.SubElement(fixed, 'child').text = 'link1'
for name in ['joint1', 'joint2', 'joint3', 'joint4', 'gripper_left_joint', 'gripper_right_joint']:
    plugin = ET.SubElement(model, 'plugin', filename='gz-sim-joint-position-controller-system', name='gz::sim::systems::JointPositionController')
    for tag, value in {'joint_name': name, 'topic': '/open_manipulator_x/' + name.replace('gripper_right_joint', 'gripper_left_joint') + '/cmd_pos', 'p_gain': '20', 'i_gain': '1', 'd_gain': '0.1', 'cmd_max': '10', 'cmd_min': '-10'}.items():
        ET.SubElement(plugin, tag).text = value
plugin = ET.SubElement(model, 'plugin', filename='gz-sim-joint-state-publisher-system', name='gz::sim::systems::JointStatePublisher')
ET.SubElement(plugin, 'topic').text = '/open_manipulator_x/joint_states'
ET.indent(root, space='  ')
ET.ElementTree(root).write('sim/gazebo/models/open_manipulator_x/model.sdf', encoding='utf-8', xml_declaration=True)