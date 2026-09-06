"""Import literal ROS1 topology without executing legacy code or requiring ROS."""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET


def read_literal(path, name):
    tree = ast.parse(Path(path).read_text(encoding="utf-8-sig"))
    assignments = [item.value for item in tree.body if isinstance(item, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == name for t in item.targets)]
    if len(assignments) != 1:
        raise ValueError("expected one literal assignment: " + name)
    for item in ast.walk(assignments[0]):
        if isinstance(item, ast.Dict):
            keys = [ast.literal_eval(key) for key in item.keys]
            if len(keys) != len(set(keys)):
                raise ValueError("duplicate dictionary key")
    return ast.literal_eval(assignments[0])


def build_layout(graph, coordinates, fleet):
    if not graph or not isinstance(graph, dict):
        raise ValueError("graph must be a nonempty mapping")
    referenced = set(graph) | {target for edges in graph.values() for target in edges}
    if referenced - set(graph) or referenced - set(coordinates):
        raise ValueError("undefined graph node or missing coordinate")
    if any(not isinstance(n, str) or not n or ":" in n or "->" in n for n in referenced):
        raise ValueError("invalid node identifier")
    if not set(fleet.values()) <= referenced or len(set(fleet.values())) != len(fleet):
        raise ValueError("fleet starts must be unique graph nodes")
    nodes = []
    for name in sorted(graph):
        point = coordinates[name]
        if len(point) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in point):
            raise ValueError("coordinates must be two finite numbers")
        nodes.append(dict(id=name, x=point[1], y=point[0], type="unclassified"))
    by_id = {n["id"]: n for n in nodes}
    neighbors = {n: set() for n in graph}
    segments, lanes = [], {}
    for source, edges in sorted(graph.items()):
        for target, heading in sorted(edges.items()):
            if source == target or type(heading) not in (int, float) or not math.isfinite(heading):
                raise ValueError("invalid edge or heading")
            a, b = by_id[source], by_id[target]
            length = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
            if length == 0:
                raise ValueError("zero-length edge")
            lane = "lane:" + ":".join(sorted((source, target)))
            lanes[lane] = dict(id=lane, type="lane_candidate", capacity=1)
            neighbors[source].add(target)
            neighbors[target].add(source)
            segments.append(dict(id=source + "->" + target, **{"from": source, "to": target},
                                 length_m=round(length, 6), heading_deg=heading,
                                 capacity=1, resources=[lane, "node:" + target]))
    # Node resources model arrival occupancy only; swept-path conflict zones need review.
    resources = [dict(id="node:" + n, type="junction_candidate" if len(neighbors[n]) > 2
                      else "node_candidate", capacity=1) for n in sorted(graph)]
    return dict(schema_version=1, layout_id="legacy-warehouse-ros1-v1",
                status="DRAFT_REQUIRES_GEOMETRY_REVIEW", coordinate_system="meters",
                coordinate_transform="x=node[id][1]; y=node[id][0]",
                nodes=nodes, segments=segments,
                resources=resources + [lanes[k] for k in sorted(lanes)],
                fleet=[dict(id=v, start_node=n) for v, n in sorted(fleet.items())],
                unused_coordinate_ids=sorted(set(coordinates) - referenced),
                review_required=["world coordinate alignment", "station roles and task access",
                                 "vehicle footprint and crossing conflict zones",
                                 "speed limits and travel time costs"],
                validation=dict(initial_vehicle_count=2,
                                promotion_vehicle_counts=[2, 4, 6, 8, 10, 12]))


def import_workspace(source):
    source = Path(source)
    folder = source / "src" / "ssapang" / "src"
    fleet, stations = {}, []
    paths = [folder / "graph.py", folder / "node.py"]
    for side, prefix in (("left", "lburger"), ("right", "rburger")):
        path = folder / (side + "_burger_control_tower.cpp")
        paths.append(path)
        text = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(encoding="utf-8"), flags=re.S)
        count = int(re.search(r"int\s+robotCnt\s*=\s*(\d+)", text)[1])
        array = re.search(r"startNode\[\d+\]\s*=\s*\{([^}]+)\}", text)[1]
        starts = re.findall(r'"([^"]*)"', array)
        if starts[0] != "" or count != 6 or len(starts) <= count:
            raise ValueError("expected reviewed six-vehicle tower")
        fleet.update({prefix + str(i): starts[i] for i in range(1, count + 1)})
        stations.extend(starts[1:])
    result = build_layout(read_literal(paths[0], "graph"), read_literal(paths[1], "node"), fleet)
    if not set(stations) <= {n["id"] for n in result["nodes"]}:
        raise ValueError("station absent from graph")
    for node in result["nodes"]:
        if node["id"] in stations:
            node["type"] = "legacy_charging_station"
    world = source / "src" / "ssapang_map" / "worlds" / "ssapang_center.world"
    paths.append(world)
    root = ET.parse(world).getroot()
    result["world"] = dict(file="ssapang_center.world",
                           model_uris=sorted({n.text.strip() for n in root.findall(".//include/uri")}),
                           invalid_pose_count=sum(len((n.text or "").split()) != 6
                                                  for n in root.findall(".//pose")))
    result["sources"] = {p.relative_to(source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in paths}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="ROS1 ssapang_ws directory")
    args = parser.parse_args(argv)
    print(json.dumps(import_workspace(args.workspace), indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
