"""Load the imported warehouse topology as the deterministic 2D map."""
import json
from pathlib import Path

from amhs_traffic_control.graph import Graph


def load(root, settings_path):
    root = Path(root).resolve()
    settings = json.loads(Path(settings_path).read_text(encoding="utf-8"))
    layout_path = (root / settings["layout_file"]).resolve()
    if root not in layout_path.parents:
        raise ValueError("layout file must be inside the project root")
    layout = json.loads(layout_path.read_text(encoding="utf-8"))
    starts = {vehicle["id"]: vehicle["start_node"] for vehicle in layout["fleet"]}
    fleet = {vehicle_id: starts[vehicle_id] for vehicle_id in settings["fleet"]}
    return Graph.from_dict(layout), dict(fleet=fleet,
                                         fleet_sizes=tuple(settings["fleet_sizes"]),
                                         repetitions=settings["repetitions"])
