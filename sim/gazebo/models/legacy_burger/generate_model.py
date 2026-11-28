"""Regenerate the Jetty SDF from the unchanged local ROS1 ssabot xacros."""
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        source = HERE / 'source'
        xacro = (source / 'turtlebot3_burger.urdf.xacro').read_text().replace(
            '$(find ssabot)/urdf/', str(source) + '/')
        (directory / 'burger.xacro').write_text(xacro)
        robot = ET.fromstring(subprocess.check_output(['xacro', str(directory / 'burger.xacro')]))
        lidar = robot.find("gazebo[@reference='base_scan']/sensor")
        robot.remove(robot.find("gazebo[@reference='base_scan']"))
        for gazebo in robot.findall('gazebo'):
            for plugin in gazebo.findall('plugin'):
                gazebo.remove(plugin)
        for transmission in robot.findall('transmission'):
            robot.remove(transmission)
        for mesh in robot.findall('.//mesh'):
            mesh.set('filename', mesh.get('filename').replace('package://ssabot/', 'model://legacy_burger/'))
        (directory / 'burger.urdf').write_text(ET.tostring(robot, encoding='unicode'))
        sdf = ET.fromstring(subprocess.check_output(['gz', 'sdf', '-p', str(directory / 'burger.urdf')]))
    model = sdf.find('model')
    model.set('name', 'legacy_burger')
    base = model.find("link[@name='base_footprint']")
    imu = base.find("sensor[@type='imu']")
    ET.SubElement(imu, 'topic').text = '/model/legacy_burger/imu'
    ET.SubElement(imu, 'update_rate').text = '100'
    for plugin in lidar.findall('plugin'):
        lidar.remove(plugin)
    lidar.set('type', 'gpu_lidar')
    lidar.find('ray').tag = 'lidar'
    # ROS1 had an orphan base_scan reference. Put its unchanged scan above the bin.
    lidar.find('pose').text = '-0.064 0 0.40 0 0 0'
    ET.SubElement(lidar, 'always_on').text = 'true'
    ET.SubElement(lidar, 'topic').text = '/model/legacy_burger/scan'
    base.append(lidar)
    plugins = '''<plugins>
      <plugin filename="gz-sim-diff-drive-system" name="gz::sim::systems::DiffDrive">
        <left_joint>wheel_left_joint</left_joint><right_joint>wheel_right_joint</right_joint>
        <wheel_separation>0.320</wheel_separation><wheel_radius>0.066</wheel_radius>
        <topic>/model/legacy_burger/cmd_vel</topic><odom_topic>/model/legacy_burger/odom</odom_topic>
        <tf_topic>/model/legacy_burger/tf</tf_topic><frame_id>legacy_burger/odom</frame_id>
        <child_frame_id>legacy_burger/base_footprint</child_frame_id><odom_publish_frequency>30</odom_publish_frequency>
      </plugin>
      <plugin filename="gz-sim-joint-state-publisher-system" name="gz::sim::systems::JointStatePublisher">
        <topic>/model/legacy_burger/joint_state</topic>
      </plugin>
      <plugin filename="gz-sim-joint-position-controller-system" name="gz::sim::systems::JointPositionController">
        <joint_name>dump_joint</joint_name><topic>/model/legacy_burger/dump_joint/cmd_pos</topic>
        <p_gain>1</p_gain><cmd_min>-1</cmd_min><cmd_max>1</cmd_max>
      </plugin>
    </plugins>'''
    model.extend(ET.fromstring(plugins))
    ET.indent(sdf)
    ET.ElementTree(sdf).write(HERE / 'model.sdf', encoding='unicode', xml_declaration=True)


if __name__ == '__main__':
    main()