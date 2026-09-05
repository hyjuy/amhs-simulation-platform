# amhs_traffic_control

ROS 2 `ament_python` package metadata plus a pure-Python 2D traffic safety primitive.

`SegmentReservationBook` guarantees exclusive ownership for each segment. A second AGV cannot reserve an occupied segment, and only the current owner can release it. This is the initial safety gate before time-window reservations, rerouting, and deadlock recovery are added.

The package intentionally has no ROS runtime dependency so its conflict behavior remains deterministic and independently testable.
