# Gazebo layout review

Run inside a GUI-enabled ROS2 development container:

```bash
bash sim/gazebo/run_layout_preview.sh
```

For the WSLg preview container created in this session, restart it from PowerShell:

```powershell
docker start amhs-layout-preview
docker logs --tail 20 amhs-layout-preview
```

Stop only this preview with `docker stop amhs-layout-preview`.
It uses the existing Dev Container image, user ubuntu, the project bind mount,
and the WSLg X11 socket. Software rendering is enabled; the preview container is
limited to two CPUs. No network port is published.

## What is displayed

The default runtime scene now contains only 64 internal pickup shelf boxes and
12 vehicle starting markers (76 visuals versus 2,748 previously). No outer walls,
ceiling, decoration, mesh assets, or outer display shelves are loaded. A hidden
ground collision plane remains. All shelf XY positions and yaw are preserved;
their conservative box dimensions are 0.9 x 0.4 x 2 m, pending footprint review.
Internal racks use source IDs shelf1..shelf72 (64 active source instances);
the 16 shelf1-N/shelf2-N outer racks are omitted from generated output.

The following diagnostic layers are optional:

```bash
bash sim/gazebo/run_layout_preview.sh --overlay
```

- Cyan: 723 directed segments, each with a two-stroke arrow near its destination.
- White: 462 QR graph nodes.
- Yellow: 24 legacy charging locations.
- Green: six left Burger starting markers.
- Pink: six right Burger starting markers.
- Blue: simple pickup shelf boxes at the original world's internal shelf poses.

All models are static. The hidden floor and 64 shelves have collision shapes.
The boxes marking vehicle starts are reference markers, not spawned robots.
Detailed meshes, QR image textures, cargo, exterior walls and ceiling are omitted.
Archived source worlds remain available for reference; the launcher regenerates
the simplified runtime scene instead of launching those archived worlds directly.

The initial camera looks downward. Use Gazebo view controls to zoom/pan and
the Entity tree to inspect the named layers. Node/vehicle visual names preserve IDs.
The generated file is `artifacts/layout-preview/world.sdf`; it is regenerated
from the contract and existing legacy world on every launch.

## Coordinate review

No alignment correction is applied. Graph coordinates follow x=node[id][1],
y=node[id][0]. The legacy left Burger spawn for lburger1 agrees at (-11.5,-1.5).
The lburger5 launch Y is -6.6 while the graph is -6.5: a 0.1 m discrepancy
requiring review before moving vehicles. The whole shared graph is shown,
including Waffle paths; it is not a Burger-only route map.

Review route placement against aisles, station access and starting positions.
Geometry alignment, footprint clearance and runtime safety remain unverified
until this visual review and later two-vehicle integration.
