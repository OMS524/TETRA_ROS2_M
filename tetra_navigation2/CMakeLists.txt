################################################################################
# Set minimum required version of cmake, project name and compile options
################################################################################
cmake_minimum_required(VERSION 3.12)
project(tetra_navigation2)

################################################################################
# Find ament packages and libraries for ament and system dependencies
################################################################################
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(tf2 REQUIRED)
find_package(tf2_ros REQUIRED)
find_package(pcl_conversions REQUIRED)
find_package(PCL REQUIRED COMPONENTS filters)

add_executable(depth_obstacle_filter src/depth_obstacle_filter.cpp)
target_compile_features(depth_obstacle_filter PRIVATE cxx_std_17)
ament_target_dependencies(depth_obstacle_filter rclcpp geometry_msgs sensor_msgs tf2 tf2_ros pcl_conversions)
target_link_libraries(depth_obstacle_filter pcl_filters)

add_executable(nav_sensor_guard src/nav_sensor_guard.cpp)
target_compile_features(nav_sensor_guard PRIVATE cxx_std_17)
ament_target_dependencies(nav_sensor_guard rclcpp geometry_msgs sensor_msgs)

################################################################################
# Install
################################################################################
install(TARGETS depth_obstacle_filter nav_sensor_guard DESTINATION lib/${PROJECT_NAME})
install(
  DIRECTORY launch maps params rviz behavior_trees
  DESTINATION share/${PROJECT_NAME}
)

################################################################################
# Macro for ament package
################################################################################
ament_package()
