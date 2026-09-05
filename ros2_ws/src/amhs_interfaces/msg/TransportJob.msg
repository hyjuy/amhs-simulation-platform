# Immutable identity and requested transport intent. State changes are published as telemetry.
unique_identifier_msgs/UUID job_id
string carrier_id
string source_port_id
string destination_port_id
uint8 priority
builtin_interfaces/Time requested_at
builtin_interfaces/Time due_at

uint8 PENDING=0
uint8 DISPATCHED=1
uint8 IN_PROGRESS=2
uint8 COMPLETED=3
uint8 FAILED=4
uint8 CANCELLED=5
uint8 state
