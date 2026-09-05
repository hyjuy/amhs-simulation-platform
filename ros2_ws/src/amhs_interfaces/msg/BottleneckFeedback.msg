# Candidate controller adjustment. It must pass policy validation before activation.
unique_identifier_msgs/UUID feedback_id
builtin_interfaces/Time generated_at
string analysis_window_id
string bottleneck_type
string[] affected_segment_ids
string[] affected_vehicle_ids
float32 congestion_score
float32 confidence
string proposed_policy_id
string parameters_json
bool requires_human_approval
bool simulation_validated
string rationale
