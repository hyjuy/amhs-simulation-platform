"""Illustrative static cell markers; no physical arm model or motion control."""
from amhs_simulator.layout_preview import element


def add_cell(root, layout):
    """Place two transporters and provisional arm markers at the first two starts.

    The legacy layout has no loading/unloading station mapping. Arm positions
    beside the starts are review placeholders, not commissioned station poses.
    """
    world = root.find('world')
    if world is None:
        raise ValueError('SDF world required')
    try:
        nodes = {node['id']: node for node in layout['nodes']}
        positions = [(nodes[item['start_node']]['x'], nodes[item['start_node']]['y'])
                     for item in layout['fleet'][:2]]
    except (KeyError, TypeError) as exc:
        raise ValueError('two valid fleet start nodes required') from exc
    if len(positions) != 2:
        raise ValueError('two valid fleet start nodes required')

    for starts in world.findall("model[@name='fleet_starts']"):
        world.remove(starts)

    def marker(name, x, y):
        model = element(world, 'model', name=name)
        element(model, 'static', 'true')
        element(model, 'pose', f'{x} {y} 0 0 0 0')
        return element(model, 'link', name='marker')

    def box(link, name, pose, size, color):
        visual = element(link, 'visual', name=name)
        element(visual, 'pose', pose)
        element(element(element(visual, 'geometry'), 'box'), 'size', size)
        material = element(visual, 'material')
        element(material, 'ambient', color)
        element(material, 'diffuse', color)

    for number, (x, y) in enumerate(positions, 1):
        box(marker(f'burger_{number}', x, y), 'body', '0 0 0.15 0 0 0',
            '0.24 0.24 0.3', '0.2 0.8 0.3 1')
    for name, (x, y) in zip(('loading_arm', 'unloading_arm'), positions):
        link = marker(name, x + 0.7, y)
        box(link, 'pedestal', '0 0 0.3 0 0 0', '0.2 0.2 0.6', '1 0.65 0.1 1')
        box(link, 'reach', '-0.25 0 0.65 0 0 0', '0.7 0.12 0.12', '1 0.65 0.1 1')
