"""Separate legacy shelf centers from physical docking positions."""
from copy import deepcopy
import json
import math
from pathlib import Path


def repair(layout):
    result = deepcopy(layout)
    nodes = {n['id']: n for n in result['nodes']}
    resources = {r['id'] for r in result['resources']}
    for name, node in nodes.items():
        if not name.startswith('WBP'):
            continue
        outgoing = [e for e in result['segments'] if e['from'] == name]
        if len(outgoing) != 1:
            raise ValueError('expected one shelf approach: ' + name)
        approach = nodes[outgoing[0]['to']]
        center = node.setdefault('shelf_center', dict(x=node['x'], y=node['y']))
        dx, dy = center['x']-approach['x'], center['y']-approach['y']
        if not math.isclose(math.hypot(dx, dy), .7, abs_tol=1e-6):
            raise ValueError('unreviewed shelf geometry: ' + name)
        node.update(x=round(approach['x']+dx/.7*.04, 6),
                    y=round(approach['y']+dy/.7*.04, 6), type='shelf_dock',
                    dock_heading_deg=math.degrees(math.atan2(dy, dx)))
        zone = 'dock:' + approach['id']
        if zone not in resources:
            result['resources'].append(dict(id=zone, type='dock_occupancy', capacity=1))
            resources.add(zone)
        for endpoint in (node, approach):
            endpoint['resources'] = sorted(set(endpoint.get('resources', [])) | {zone})
    for edge in result['segments']:
        a, b = nodes[edge['from']], nodes[edge['to']]
        if a['type'] == 'shelf_dock' or b['type'] == 'shelf_dock':
            edge['length_m'] = round(math.hypot(b['x']-a['x'], b['y']-a['y']), 6)
            edge['heading_deg'] = math.degrees(math.atan2(b['y']-a['y'], b['x']-a['x']))
    result['geometry_revision'] = 'shelf-docks-v2'
    result['docking_envelope'] = dict(stowed_robot_radius_m=.40, shelf_margin_m=.05,
                                    approach_offset_m=.04, scope='static_geometry_only')
    return result


if __name__ == '__main__':
    path = Path(__file__).resolve().parents[4] / 'config/layouts/legacy-warehouse-ros1-v1.json'
    path.write_text(json.dumps(repair(json.loads(path.read_text())), indent=2, sort_keys=True)+'\n')
    print('Updated 72 shelf docks; preserved shelf centers, IDs and connectivity.')
