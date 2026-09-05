# Snapshot emitted whenever a vehicle changes state or traverses a segment.
string vehicle_id
float64 x_m
float64 y_m
float32 heading_rad
float32 speed_mps
float32 battery_percent
string current_segment_id
string carried_carrier_id
unique_identifier_msgs/UUID active_job_id
builtin_interfaces/Time stamp

uint8 IDLE=0
uint8 RESERVING=1
uint8 MOVING_TO_PICKUP=2
uint8 LOADING=3
uint8 MOVING_TO_DROPOFF=4
uint8 UNLOADING=5
uint8 CHARGING=6
uint8 BLOCKED=7
uint8 FAULTED=8
uint8 state
