cmake_minimum_required(VERSION 3.8)
project(ros2_llm)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()


# Dependencys
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(nav2_bringup REQUIRED)
find_package(robot_state_publisher REQUIRED)
find_package(std_msgs REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(nav2_msgs REQUIRED)
find_package(tf2 REQUIRED)
find_package(tf2_geometry_msgs REQUIRED)
find_package(builtin_interfaces REQUIRED)

# unsere Executables --------------------------------------------

add_executable(goalPose src/goalPose.cpp)
ament_target_dependencies(goalPose 
  rclcpp
  geometry_msgs
  nav2_msgs
  rclcpp_action
  tf2
  tf2_geometry_msgs)

# ------------------------------------------------------------------------------------------

# Launch Ordner installieren
install(
  DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}/
)

install(TARGETS goalPose 
  DESTINATION lib/${PROJECT_NAME}
)

# Maps Ordner installieren
install(
  DIRECTORY maps
  DESTINATION share/${PROJECT_NAME}/
)

# Config Ordner installieren
install(
  DIRECTORY config
  DESTINATION share/${PROJECT_NAME}/
)

# festlegen, dass wir ament nutzen
ament_package()

