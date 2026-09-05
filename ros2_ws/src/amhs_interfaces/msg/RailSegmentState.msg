# Occupancy and reservation information for one directed rail or guide-path segment.
string segment_id
string[] occupying_vehicle_ids
string[] queued_vehicle_ids
string[] reserved_vehicle_ids
float32 occupancy_ratio
float32 queue_length
builtin_interfaces/Time next_available_at
builtin_interfaces/Time stamp

uint8 AVAILABLE=0
uint8 RESERVED=1
uint8 OCCUPIED=2
uint8 BLOCKED=3
uint8 OUT_OF_SERVICE=4
uint8 state
