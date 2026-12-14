"""Stationary D435i obstacle marking and clearing test with a running TETRA bringup."""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import yaml


def generate_launch_description():
    share = Path(get_package_share_directory('tetra_navigation2'))
    navigation = share / 'params/navigation.yaml'
    params = yaml.safe_load(navigation.read_text())['local_costmap']['local_costmap']['ros__parameters']
    # A stationary base provides a fixed reference even when odometry is unavailable.
    params['global_frame'] = 'base_footprint'
    params['footprint'] = ParameterValue(params['footprint'], value_type=str)
    return LaunchDescription([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(share / 'launch/depth_obstacle_filter.launch.py')),
            launch_arguments={'params_file': str(navigation), 'height_frame': params['global_frame']}.items()),
        Node(package='nav2_costmap_2d', executable='nav2_costmap_2d',
             parameters=[params], output='screen',
             remappings=[('/costmap/costmap', '/depth_test/costmap'),
                         ('/costmap/costmap_updates', '/depth_test/costmap_updates')]),
        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
             name='depth_test_lifecycle_manager', parameters=[{
                 'autostart': True, 'node_names': ['/costmap/costmap'], 'bond_timeout': 0.0,
             }]),
    ])
