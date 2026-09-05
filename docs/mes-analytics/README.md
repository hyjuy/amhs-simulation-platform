# MES Board and Analytics Design

This directory defines the operating-view and closed-loop analytics boundary for the AMHS digital twin. It is intentionally transport-implementation agnostic: ROS 2 producers publish normalized telemetry, and the MES board consumes API/WebSocket projections rather than subscribing to robot topics directly.

## Documents

- [MES board requirements and data model](mes-board.md)
- [Telemetry, bottleneck analysis, and safe policy feedback](analytics-feedback.md)
- [Staged 2D AGV scale-validation plan](2d-scale-validation.md)

## Architectural decision

The initial system validates functionality in a deterministic 2D simulation. Policy recommendations may affect live control only after replay validation, shadow-mode observation, and an explicit rollout gate. The analyst or operator can always roll back to the last approved policy.
