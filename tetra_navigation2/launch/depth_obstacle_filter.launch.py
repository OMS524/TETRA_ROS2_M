"""Connect the camera and marking cloud using the active local costmap profile."""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import yaml


def start_filter(context):
    config = yaml.safe_load(Path(LaunchConfiguration('params_file').perform(context)).read_text())
    if 'depth_obstacle_filter' not in config:
        return []  # Older and lidar-only profiles do not request this filter.
    costmap = config['local_costmap']['local_costmap']['ros__parameters']
    voxel = costmap['voxel_layer']
    mark = voxel['depth_mark']
    input_topic = voxel['depth_clear']['topic']
    if input_topic == mark['topic']:
        raise ValueError('Filtered depth marking and camera input must use different topics')
    return [Node(
        package='tetra_navigation2', executable='depth_obstacle_filter', output='screen',
        parameters=[config['depth_obstacle_filter']['ros__parameters'], {
            'height_frame': LaunchConfiguration('height_frame').perform(context) or costmap['global_frame'],
            'min_height': mark['min_obstacle_height'], 'max_height': mark['max_obstacle_height'],
            'max_range': mark['obstacle_max_range'],
            'use_sim_time': ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool),
        }],
        remappings=[('points_in', input_topic), ('points_out', mark['topic']),
                    ('/tf', 'tf'), ('/tf_static', 'tf_static')],
    )]


def generate_launch_description():
    default_params = Path(get_package_share_directory('tetra_navigation2')) / 'params/navigation.yaml'
    return LaunchDescription([
        DeclareLaunchArgument('params_file', default_value=str(default_params)),
        DeclareLaunchArgument('height_frame', default_value=''),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        OpaqueFunction(function=start_filter),
    ])
