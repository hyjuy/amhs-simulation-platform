# Append-only event for traceability, MES display, and offline bottleneck analysis.
unique_identifier_msgs/UUID event_id
builtin_interfaces/Time stamp
string run_id
string event_type
string vehicle_id
unique_identifier_msgs/UUID job_id
string segment_id
float64 x_m
float64 y_m
string payload_json

uint8 INFO=0
uint8 WARNING=1
uint8 ERROR=2
uint8 severity
