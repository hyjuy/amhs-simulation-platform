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

- Cyan: 723 directed segments, each with a two-stroke arrow near its destination.
- White: 462 QR graph nodes.
- Yellow: 24 legacy charging locations.
- Green: six left Burger starting markers.
- Pink: six right Burger starting markers.
- Translucent blue: original shelf mesh at the original world's shelf include poses.

All models are static and have no collision shapes. The boxes marking vehicle
starts are reference markers, not spawned robots. Shelf holes and separate
shelf details, QR image textures, cargo and warehouse ground are not imported:
this is a review scene using the original shelf mesh/poses and a neutral floor.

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
