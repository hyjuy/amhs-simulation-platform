cmake_minimum_required(VERSION 3.8)
project(amhs_interfaces)

find_package(ament_cmake REQUIRED)
find_package(builtin_interfaces REQUIRED)
find_package(unique_identifier_msgs REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/TransportJob.msg"
  "msg/VehicleState.msg"
  "msg/RailSegmentState.msg"
  "msg/TelemetryEvent.msg"
  "msg/BottleneckFeedback.msg"
  "srv/ReserveRoute.srv"
  "action/Transport.action"
  DEPENDENCIES builtin_interfaces unique_identifier_msgs
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
