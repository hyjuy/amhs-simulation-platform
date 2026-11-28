"""Generate a static Gazebo review world from the imported ROS1 contract."""
import argparse
import copy
import json
import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET


def element(parent, tag, text=None, **attrs):
    child = ET.SubElement(parent, tag, attrs)
    if text is not None:
        child.text = str(text)
    return child


def build_world(layout, legacy_world, overlay=False):
    nodes = {n['id']: n for n in layout['nodes']}
    if any(s[k] not in nodes for s in layout['segments'] for k in ('from', 'to')):
        raise ValueError('segment endpoint absent from layout')
    shelf_scale = layout.get('shelf_center_scale', 1.0)
    if not math.isfinite(shelf_scale) or shelf_scale <= 0:
        raise ValueError('shelf center scale must be positive and finite')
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

    def visual(link, name, pose, size, color):
        item = element(link, 'visual', name=name)
        element(item, 'pose', ' '.join(str(v) for v in pose))
        geometry = element(item, 'geometry')
        shape = element(geometry, 'box')
        element(shape, 'size', size)
        material = element(item, 'material')
        for field in ('ambient', 'diffuse'):
            element(material, field, color)
        element(item, 'cast_shadows', 'false')
        return item

    floor = element(layer('review_floor'), 'collision', name='ground')
    plane = element(element(floor, 'geometry'), 'plane')
    element(plane, 'normal', '0 0 1')
    element(plane, 'size', '30 25')
    if shelf_scale != 1:
        xs, ys = [n['x'] for n in nodes.values()], [n['y'] for n in nodes.values()]
        cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
        width, height = max(xs)-min(xs)+6, max(ys)-min(ys)+6
        plane.find('size').text = f'{width} {height}'
        element(floor, 'pose', f'{cx} {cy} 0 0 0 0')
        visual(world.find("./model[@name='review_floor']/link"), 'floor_surface',
               (cx, cy, -.02, 0, 0, 0), f'{width} {height} .04', '.22 .25 .28 1')
    shelves = layer('legacy_shelves')
    source = ET.parse(legacy_world).getroot()
    for model in source.findall('./world/model'):
        include = model.find('include')
        if include is not None and include.findtext('uri') == 'model://shelf':
            # shelf1..shelf72 are the internal pickup racks; shelf1-1 etc.
            # are the separate outer display racks in the source world.
            if not re.fullmatch(r'shelf\d+', model.get('name', '')):
                continue
            # Source shelf models have no parent pose. Fail rather than silently
            # dropping a future nested transform.
            if model.find('pose') is not None:
                raise ValueError('shelf parent transform requires composition')
            pose = [float(v) for v in include.findtext('pose', '0 0 0 0 0 0').split()]
            pose[0] *= shelf_scale
            pose[1] *= shelf_scale
            pose[2] += 1.0
            item = visual(shelves, model.get('name'), pose,
                          '0.9 0.4 2', '0.35 0.5 0.7 1')
            collision = element(shelves, 'collision', name=model.get('name') + '_collision')
            collision.append(copy.deepcopy(item.find('pose')))
            collision.append(copy.deepcopy(item.find('geometry')))
    starts = layer('fleet_starts')
    for vehicle in layout['fleet']:
        node = nodes[vehicle['start_node']]
        color = '0.2 1 0.3 1' if vehicle['id'].startswith('l') else '1 0.3 0.65 1'
        visual(starts, vehicle['id'], (node['x'], node['y'], .24, 0, 0, 0),
               '0.24 0.24 0.3', color)
    if not overlay:
        return root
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
    return root


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--overlay', action='store_true', help='show route and QR debug markers')
    parser.add_argument('--agvs', action='store_true', help='two physical AGVs, aligned to outgoing graph edges; no arms')
    args = parser.parse_args(argv)
    layout = json.loads((args.root/'config/layouts/legacy-warehouse-ros1-v1.json').read_text())
    root = build_world(layout, args.root/'sim/gazebo/worlds/legacy_warehouse.sdf', args.overlay or args.agvs)
    if args.agvs:
        from .station_scene import add_cell
        add_cell(root, layout, with_arms=False)
        nodes = {node['id']: node for node in layout['nodes']}
        for number, vehicle in enumerate(layout['fleet'][:2], 1):
            start = nodes[vehicle['start_node']]
            outgoing = sorted((e for e in layout['segments'] if e['from'] == vehicle['start_node']),
                              key=lambda e: e['id'])
            yaw = 0
            if outgoing:
                target = nodes[outgoing[0]['to']]
                yaw = math.atan2(target['y']-start['y'], target['x']-start['x'])
            root.find(f"./world/model[@name='burger_{number}']/pose").text = f"{start['x']} {start['y']} 0.02 0 0 {yaw}"

    args.output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root)
    ET.ElementTree(root).write(args.output, encoding='utf-8', xml_declaration=True)
    print(args.output)


if __name__ == '__main__':
    main()
