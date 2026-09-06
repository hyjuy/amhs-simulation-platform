"""Generate a static Gazebo review world from the imported ROS1 contract."""
import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET


def element(parent, tag, text=None, **attrs):
    child = ET.SubElement(parent, tag, attrs)
    if text is not None:
        child.text = str(text)
    return child


def build_world(layout, legacy_world):
    nodes = {n['id']: n for n in layout['nodes']}
    if any(s[k] not in nodes for s in layout['segments'] for k in ('from', 'to')):
        raise ValueError('segment endpoint absent from layout')
    root = ET.Element('sdf', version='1.10')
    world = element(root, 'world', name='amhs_layout_review')
    element(world, 'gravity', '0 0 -9.8')
    scene = element(world, 'scene')
    element(scene, 'ambient', '0.8 0.8 0.8 1')
    element(scene, 'background', '0.12 0.15 0.2 1')
    element(world, 'plugin', filename='gz-sim-scene-broadcaster-system',
            name='gz::sim::systems::SceneBroadcaster')
    light = element(world, 'light', name='sun', type='directional')
    element(light, 'pose', '0 0 20 0 0 0')
    element(light, 'direction', '0 0 -1')
    element(light, 'diffuse', '0.9 0.9 0.9 1')

    def layer(name):
        model = element(world, 'model', name=name)
        element(model, 'static', 'true')
        return element(model, 'link', name='markers')

    def visual(link, name, pose, size, color, mesh=False):
        item = element(link, 'visual', name=name)
        element(item, 'pose', ' '.join(str(v) for v in pose))
        geometry = element(item, 'geometry')
        shape = element(geometry, 'mesh' if mesh else 'box')
        element(shape, 'uri' if mesh else 'size', size)
        material = element(item, 'material')
        for field in ('ambient', 'diffuse'):
            element(material, field, color)
        element(item, 'cast_shadows', 'false')
        return item

    visual(layer('review_floor'), 'floor', (0, -8, -0.06, 0, 0, 0),
           '30 25 0.1', '0.22 0.25 0.3 1')
    shelves = layer('legacy_shelves')
    source = ET.parse(legacy_world).getroot()
    for model in source.findall('./world/model'):
        include = model.find('include')
        if include is not None and include.findtext('uri') == 'model://shelf':
            # Source shelf models have no parent pose. Fail rather than silently
            # dropping a future nested transform.
            if model.find('pose') is not None:
                raise ValueError('shelf parent transform requires composition')
            pose = [float(v) for v in include.findtext('pose', '0 0 0 0 0 0').split()]
            item = visual(shelves, model.get('name'), pose,
                          'model://shelf/meshes/shelf.dae', '0.35 0.5 0.7 1', mesh=True)
            element(item, 'transparency', '0.55')
    routes = layer('directed_routes')
    for i, segment in enumerate(layout['segments']):
        a, b = nodes[segment['from']], nodes[segment['to']]
        dx, dy = b['x']-a['x'], b['y']-a['y']
        yaw, length = math.atan2(dy, dx), math.hypot(dx, dy)
        visual(routes, 'route_' + str(i), ((a['x']+b['x'])/2, (a['y']+b['y'])/2,
                                         0.04, 0, 0, yaw),
               f'{length} 0.025 0.015', '0.2 0.8 0.85 1')
        tipx, tipy = a['x'] + dx*.72, a['y'] + dy*.72
        arm = min(.12, length*.2)
        for side in (-1, 1):
            angle = yaw + math.pi + side*.5
            visual(routes, f'arrow_{i}_{side}', (tipx+arm/2*math.cos(angle),
                   tipy+arm/2*math.sin(angle), .05, 0, 0, angle),
                   f'{arm} 0.04 0.02', '0.6 1 1 1')
    qr, chargers = layer('qr_nodes'), layer('charging_stations')
    for node in layout['nodes']:
        pose = (node['x'], node['y'], .08, 0, 0, 0)
        visual(qr, node['id'], pose, '0.09 0.09 0.04', '0.95 0.95 0.95 1')
        if node['type'] == 'legacy_charging_station':
            visual(chargers, node['id'], (node['x'], node['y'], .065, 0, 0, 0),
                   '0.38 0.38 0.02', '1 0.8 0.1 1')
    starts = layer('fleet_starts')
    for vehicle in layout['fleet']:
        node = nodes[vehicle['start_node']]
        color = '0.2 1 0.3 1' if vehicle['id'].startswith('l') else '1 0.3 0.65 1'
        visual(starts, vehicle['id'], (node['x'], node['y'], .24, 0, 0, 0),
               '0.24 0.24 0.3', color)
    return root


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    layout = json.loads((args.root/'config/layouts/legacy-warehouse-ros1-v1.json').read_text())
    root = build_world(layout, args.root/'sim/gazebo/worlds/legacy_warehouse.sdf')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root)
    ET.ElementTree(root).write(args.output, encoding='utf-8', xml_declaration=True)
    print(args.output)


if __name__ == '__main__':
    main()
