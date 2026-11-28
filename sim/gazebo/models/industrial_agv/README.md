# Industrial AGV concept for the parcel-handling cell

Simulation design assumptions, not a commercial product or certified payload:
- Deck: 1.0 x 0.7 m, top at z=0.6 m when the chassis origin is on the floor.
- Worktable top also z=0.6 m; a 0.3 m carton center is then z=0.75 m.
- Tare: 75 kg (70 kg approximate chassis, two 2 kg drive wheels, two 0.5 kg casters).
- The centered chassis inertia approximates a homogeneous 1.0 x 0.7 x 0.6 m body.
  It is not measured mass distribution of a manufactured frame.
- Wheel radius 0.125 m; separation 0.62 m. Two passive spherical caster joints.
- Native DiffDrive: 0.25 m/s speed, 0.15 m/s^2 acceleration; 0.4 rad/s turn speed.
- Wheel effort/velocity limits are design values (30 Nm / 4 rad/s), not validated motors.

The model replaces Burger only in check_industrial_arm.py's new station cell,
where it is instantiated as agv_1. Legacy warehouse and six-robot scenarios
remain historical baselines. The deck is a flat platform because both loading
and unloading use robot arms; it has no tipping bin or automatic payload latch.
Cargo retention, loaded braking, turning stability, drive response and 30 kg
transport remain to be verified. A stationary scene check is not a payload rating.

The model provides /industrial_agv/cmd_vel, /odom, /tf, /joint_states
(with the full model prefix on every topic; scene instances use /agv_1 instead).
The current arm smoke bridges arm control only and does not drive this AGV.

For the 1.0 x 0.7 m deck, the minimum planar circumscribed radius is about 0.6103 m.
Any later warehouse routing must recalculate swept envelopes and clearances;
the old Burger's 0.40 m envelope cannot be reused for this chassis.

See docs/mes-analytics/industrial-arm.md for the station, pedestal and TCP heights.