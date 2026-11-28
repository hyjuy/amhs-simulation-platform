"""Re-space the legacy topology for the 1.0 x 0.7 m industrial AGV.

Geometry and finite swept reservations only; this is not loaded braking validation.
"""
import argparse
from copy import deepcopy
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import xml.etree.ElementTree as E
from amhs_traffic_control.graph import _intersect
from .layout_preview import build_world, element

def point_distance(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    norm = dx*dx+dy*dy
    t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/norm)) if norm else 0
    return math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)

def segment_distance(a, b, c, d):
    if _intersect(a,b,c,d):
        return 0
    return min(point_distance(p,u,v) for p,u,v in ((a,c,d),(b,c,d),(c,a,b),(d,a,b)))

def add_clearances(layout, radius):
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError("positive clearance radius required")
    nodes = {n["id"]: n for n in layout["nodes"]}
    xy = {k:(n["x"],n["y"]) for k,n in nodes.items()}
    primitives = [(xy[k],xy[k],{k},[n]) for k,n in sorted(nodes.items())]
    corridors = {}
    for edge in layout["segments"]:
        corridors.setdefault(tuple(sorted((edge["from"],edge["to"]))), []).append(edge)
    primitives += [(xy[a],xy[b],{a,b},edges) for (a,b),edges in sorted(corridors.items())]
    zones = []
    for left,right in combinations(primitives,2):
        a,b,ends1,items1 = left
        c,d,ends2,items2 = right
        if ends1 & ends2:
            continue  # The controller already holds shared source/destination nodes.
        gapx = max(min(a[0],b[0])-max(c[0],d[0]), min(c[0],d[0])-max(a[0],b[0]), 0)
        gapy = max(min(a[1],b[1])-max(c[1],d[1]), min(c[1],d[1])-max(a[1],b[1]), 0)
        if math.hypot(gapx,gapy) > 2*radius or segment_distance(a,b,c,d) > 2*radius:
            continue
        name = "industrial-clearance:"+str(len(zones)+1)
        zones.append(dict(id=name, type="finite_agv_swept_occupancy", capacity=1))
        for item in items1+items2:
            item["resources"] = sorted(set(item.get("resources", [])) | {name})
    layout["resources"].extend(zones)
    return len(zones)

def clearance_failures(layout, world, radius):
    failures = []
    for shelf in world.findall(".//model[@name='legacy_shelves']/link/collision"):
        x,y,_,_,_,yaw = map(float,shelf.findtext("pose").split())
        sx,sy,_ = map(float,shelf.findtext("geometry/box/size").split())
        hx,hy = sx/2+radius,sy/2+radius
        points = {}
        for n in layout["nodes"]:
            dx,dy = n["x"]-x,n["y"]-y
            points[n["id"]] = (dx*math.cos(yaw)+dy*math.sin(yaw),-dx*math.sin(yaw)+dy*math.cos(yaw))
        corners = [(-hx,-hy),(hx,-hy),(hx,hy),(-hx,hy)]
        for name,(px,py) in points.items():
            if abs(px) <= hx and abs(py) <= hy:
                failures.append((shelf.get("name"),name))
        for edge in layout["segments"]:
            a,b = points[edge["from"]],points[edge["to"]]
            if any(_intersect(a,b,corners[i],corners[(i+1)%4]) for i in range(4)):
                failures.append((shelf.get("name"),edge["id"]))
    return failures

def build_layout(source, root):
    if source.get("layout_id") != "legacy-warehouse-ros1-v1" or source.get("geometry_revision") != "shelf-docks-v2":
        raise ValueError("requires the repaired legacy source; do not scale an industrial layout twice")
    model_path = root/"sim/gazebo/models/industrial_agv/model.sdf"
    sx,sy,_ = map(float,E.parse(model_path).findtext(".//collision[@name='deck']/geometry/box/size").split())
    body_radius = math.hypot(sx,sy)/2
    radius = body_radius+.1
    spacing = math.ceil(2*radius*10)/10
    regular = [n for n in source["nodes"] if n["type"] != "shelf_dock"]
    original_spacing = min(math.hypot(a["x"]-b["x"],a["y"]-b["y"]) for a,b in combinations(regular,2))
    scale = spacing/original_spacing
    layout = deepcopy(source)
    nodes = {n["id"]:n for n in layout["nodes"]}
    for node in nodes.values():
        node["x"],node["y"] = node["x"]*scale,node["y"]*scale
        if "shelf_center" in node:
            node["shelf_center"] = {k:v*scale for k,v in node["shelf_center"].items()}
    # Conservative radius of the unchanged 0.9 x 0.4 m shelf plus the AGV disk.
    setback = math.ceil((radius+math.hypot(.45,.2)+.02)*20)/20
    for node in nodes.values():
        if node["type"] != "shelf_dock":
            continue
        edge = next(e for e in layout["segments"] if e["from"] == node["id"])
        approach = nodes[edge["to"]]
        center = node["shelf_center"]
        dx,dy = center["x"]-approach["x"],center["y"]-approach["y"]
        length = math.hypot(dx,dy)
        if setback >= length:
            raise ValueError("dock setback would cross its approach")
        node.update(x=round(center["x"]-dx/length*setback,6),
                    y=round(center["y"]-dy/length*setback,6))
    for edge in layout["segments"]:
        a,b = nodes[edge["from"]],nodes[edge["to"]]
        edge["length_m"] = round(math.hypot(b["x"]-a["x"],b["y"]-a["y"]),6)
        edge["heading_deg"] = math.degrees(math.atan2(b["y"]-a["y"],b["x"]-a["x"]))
    layout.update(layout_id="industrial-warehouse-v1", geometry_revision="industrial-agv-spacing-v1",
                  shelf_center_scale=scale, status="STATIC_GEOMETRY_CHECKED_DYNAMIC_VALIDATION_PENDING",
                  coordinate_transform="legacy source XY multiplied by shelf_center_scale; docks recomputed",
                  docking_envelope=dict(stowed_robot_radius_m=body_radius, shelf_margin_m=.1,
                                        clearance_radius_m=radius, independent_node_spacing_m=spacing,
                                        shelf_center_setback_m=setback, scope="static_geometry_and_exclusive_resources"),
                  fleet=[dict(id="agv_"+str(i),start_node=v["start_node"]) for i,v in enumerate(source["fleet"][:6],1)],
                  source_layout_sha256=hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest(),
                  vehicle_model_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest())
    layout["finite_clearance_zone_count"] = add_clearances(layout,radius)
    layout["review_required"] = ["loaded stopping distance and swept geometry", "station and arm placement",
                                 "eight logical shelf targets absent from legacy physical world", "physical six-AGV execution"]
    world = build_world(layout,root/"sim/gazebo/worlds/legacy_warehouse.sdf")
    failures = clearance_failures(layout,world,radius)
    if failures:
        raise ValueError("industrial layout collides with shelves: "+repr(failures[:5]))
    return layout

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[4]
    output = args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    source = json.loads((root/"config/layouts/legacy-warehouse-ros1-v1.json").read_text())
    layout = build_layout(source,root)
    text = json.dumps(layout,indent=2,sort_keys=True)+"\n"
    (root/"config/layouts/industrial-warehouse-v1.json").write_text(text)
    (output/"layout.json").write_text(text)
    world = build_world(layout,root/"sim/gazebo/worlds/legacy_warehouse.sdf",overlay=True)
    w = world.find("world")
    for m in w.findall("model[@name='fleet_starts']"):
        w.remove(m)
    element(w,"plugin",filename="gz-sim-physics-system",name="gz::sim::systems::Physics")
    nodes = {n["id"]:n for n in layout["nodes"]}
    jobs = []
    for vehicle in layout["fleet"]:
        start = nodes[vehicle["start_node"]]
        edge = next(e for e in layout["segments"] if e["from"] == start["id"])
        goal = nodes[edge["to"]]
        drop = next(e["to"] for e in layout["segments"] if e["from"] == goal["id"] and e["to"] != start["id"])
        jobs.append(dict(id="job-"+vehicle["id"],pickup=goal["id"],dropoff=drop,at_s=0))
        model = deepcopy(E.parse(root/"sim/gazebo/models/industrial_agv/model.sdf").getroot().find("model"))
        model.set("name",vehicle["id"])
        element(model,"pose",f'{start["x"]} {start["y"]} .002 0 0 {math.atan2(goal["y"]-start["y"],goal["x"]-start["x"])}')
        for item in model.iter():
            if item.text and item.tag in ("topic","odom_topic","tf_topic","frame_id","child_frame_id"):
                item.text = item.text.replace("industrial_agv/",vehicle["id"]+"/")
        w.append(model)
    E.indent(world)
    E.ElementTree(world).write(output/"world.sdf",encoding="utf-8",xml_declaration=True)
    scenario = dict(scenario_id="industrial-warehouse-six-v1",layout=layout,
                    fleet={v["id"]:v["start_node"] for v in layout["fleet"]},jobs=jobs,
                    seed=7,measurement_end_s=100,drain_end_s=120,service_s=2,ack_timeout_s=60)
    (output/"scenario.json").write_text(json.dumps(scenario,indent=2)+"\n")
    from .fleet_validation import run_scenario
    result = run_scenario(scenario)
    (output/"execution.json").write_text(json.dumps(result,indent=2)+"\n")
    old_world = build_world(source,root/"sim/gazebo/worlds/legacy_warehouse.sdf")
    report = dict(status=result["status"],scope="static_geometry_and_discrete_fleet",
                  physical_six_agv_verified=False,nodes=len(nodes),segments=len(layout["segments"]),
                  shelves=len(world.findall(".//model[@name='legacy_shelves']/link/collision")),
                  original_clearance_failures=len(clearance_failures(source,old_world,layout["docking_envelope"]["clearance_radius_m"])),
                  new_clearance_failures=0,scale=layout["shelf_center_scale"],envelope=layout["docking_envelope"],
                  clearance_zones=layout["finite_clearance_zone_count"],metrics=result["metrics"])
    (output/"check.json").write_text(json.dumps(report,indent=2)+"\n")
    (output/"review.config").write_text('<window><width>1280</width><height>900</height></window><plugin filename="MinimalScene" name="3D View"><engine>ogre2</engine><scene>scene</scene><ambient_light>0.8 0.8 0.8</ambient_light><camera_pose>50 -80 70 0 .8 2.2</camera_pose></plugin><plugin filename="GzSceneManager" name="Scene Manager"/><plugin filename="InteractiveViewControl" name="View control"/><plugin filename="EntityTree" name="Entity tree"/>')
    print(json.dumps(report))
    if result["status"] == "FAIL":
        raise SystemExit(1)

if __name__ == "__main__":
    main()
