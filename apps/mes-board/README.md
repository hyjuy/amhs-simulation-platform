# MES Board

The MES board is a future React/TypeScript operations UI for the AMHS digital twin. It consumes normalized REST snapshots and WebSocket telemetry from the API gateway; it must not subscribe to ROS 2 DDS directly or bypass fleet/traffic safety controls.

Implementation contract and requirements are maintained in [the MES analytics design](../../docs/mes-analytics/README.md).

Initial feature slices:

1. Run selector, 2D fleet map, fleet table, and live state updates.
2. Transport jobs, segment congestion heatmap, resources, and correlated timeline.
3. Bottleneck alerts and policy deployment/shadow/rollback visibility.

No application code is included yet. The API event envelope, read model, and staged validation expectations are documented before implementation so the ROS 2 bridge, analytics service, and board can evolve independently.
