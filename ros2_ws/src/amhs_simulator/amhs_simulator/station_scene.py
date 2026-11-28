"""Compose the original Burger and official fixed-base OpenMANIPULATOR-X assets."""
import copy
from pathlib import Path
import xml.etree.ElementTree as ET
from .layout_preview import element

MODELS = Path(__file__).resolve().parents[4] / 'sim/gazebo/models'


def add_cell(root, layout, *, with_arms=True, vehicle_count=2):
    """Insert physical transporters; the default cell retains its two fixed arms.

    Arm placement remains a review layout beside the original first two starts.
    Their base is fixed to the world; the arm models themselves remain dynamic.
    """
    if type(vehicle_count) is not int or vehicle_count < 1 or (with_arms and vehicle_count != 2):
        raise ValueError('positive vehicle_count required; fixed arms require two vehicles')
    world = root.find('world')
    if world is None:
        raise ValueError('SDF world required')
    try:
        nodes = {node['id']: node for node in layout['nodes']}
        positions = [(nodes[item['start_node']]['x'], nodes[item['start_node']]['y'])
                     for item in layout['fleet'][:vehicle_count]]
    except (KeyError, TypeError) as exc:
        raise ValueError('requested number of valid fleet start nodes required') from exc
    if len(positions) != vehicle_count:
        raise ValueError('two valid fleet start nodes required')
    models = {name: ET.parse(MODELS / name / 'model.sdf').getroot().find('model')
              for name in (('legacy_burger', 'open_manipulator_x') if with_arms else ('legacy_burger',))}
    if any(model is None for model in models.values()):
        raise ValueError('physical model asset is missing its SDF model')

    def instance(asset, name, x, y, yaw=0):
        model = copy.deepcopy(models[asset])
        model.set('name', name)
        pose = model.find('pose')
        if pose is None:
            pose = element(model, 'pose')
        pose.text = f'{x} {y} 0.02 0 0 {yaw}'
        for item in model.iter():
            if item.tag in ('topic', 'odom_topic', 'tf_topic', 'frame_id', 'child_frame_id', 'gz_frame_id') and item.text:
                item.text = item.text.replace('/model/' + asset + '/', '/' + name + '/')
                item.text = item.text.replace('/' + asset + '/', '/' + name + '/')
                if item.tag in ('frame_id', 'child_frame_id', 'gz_frame_id'):
                    item.text = item.text.replace(asset + '/', name + '/')
        return model

    cell = [instance('legacy_burger', f'burger_{number}', x, y)
            for number, (x, y) in enumerate(positions, 1)]
    if with_arms:
        cell += [instance('open_manipulator_x', name, x + .65, y, 3.141592653589793)
                 for name, (x, y) in zip(('loading_arm', 'unloading_arm'), positions)]
    for starts in world.findall("model[@name='fleet_starts']"):
        world.remove(starts)
    for model in cell:
        world.append(model)
    plugins = {p.get('name') for p in world.findall('plugin')}
    for filename, name in [('physics', 'Physics'), ('user-commands', 'UserCommands'),
                           ('sensors', 'Sensors'), ('imu', 'Imu'), ('scene-broadcaster', 'SceneBroadcaster')]:
        full_name = 'gz::sim::systems::' + name
        if full_name not in plugins:
            plugin = element(world, 'plugin', filename='gz-sim-' + filename + '-system', name=full_name)
            if name == 'Sensors':
                element(plugin, 'render_engine', 'ogre2')