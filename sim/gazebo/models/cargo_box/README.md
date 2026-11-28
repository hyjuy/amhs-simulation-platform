# Parcel payload assumption — 2026-09-12

The user requested an ordinary box at the maximum parcel weight, picked and
placed by robot arms at both stations. Use Korea Post's domestic parcel limit
as the explicit test basis: 30 kg gross mass, including packaging and contents.
This is not a universal maximum for all parcel carriers or services.

Source checked 2026-09-12:
https://parcel.epost.go.kr/parcel/use_guide/limititem_1.jsp
Korea Post also limits the sum of the three sides to 1.6 m and any side to 1 m.

The existing 0.3 x 0.3 x 0.3 m visual/collision geometry is retained as a test
size assumption, not a user-measured dimension and not the maximum-size case.
The centered payload is approximated as a homogeneous rigid cuboid. For 30 kg,
Ixx = m*(y*y+z*z)/12 = 0.45 kg m^2; Iyy = Izz = 0.45; products of inertia = 0.
These replace the legacy 0.0001 kg mass and inconsistent inertia values.
The box is not deformable cardboard. Existing friction/contact values are
legacy assumptions and have not been calibrated to a real loaded carton.

## Equipment compatibility: not commissioned

The current OpenMANIPULATOR-X is rated for 0.5 kg, reach 0.38 m, and gripper
stroke 0.020–0.075 m according to ROBOTIS:
https://emanual.robotis.com/docs/en/platform/openmanipulator_x/specification/

The 30 kg parcel alone is 60 times that payload rating. The current gripper
cannot pinch opposite faces of the 0.3 m cube within its rated opening. Do not
increase motor gains/effort limits or fabricate attachment acknowledgements to
represent this as a successful physical grasp.

Before the physical loading/transport/unloading milestone:
1. Integrate an arm whose rated payload accommodates the parcel AND end effector,
   subject to manufacturer load diagrams, moment/inertia limits and reach.
2. Model an end effector suitable for this carton (including gripping/contact
   behavior); no particular vacuum or clamp mechanism has been commissioned.
3. Validate the custom Burger chassis, tray, joints, braking and stability with
   the loaded mass. Its 30 kg payload capability is currently unverified.
4. Verify contact/retention/release, measured arm clearance and the complete job
   lifecycle in Gazebo before scaling to six vehicles.

Changing this asset affects worlds that load it on a subsequent spawn/reload.
It does not modify an already-running scene. The existing six-robot pickup smoke
contains no cargo and is not evidence for 30 kg transport or handover.