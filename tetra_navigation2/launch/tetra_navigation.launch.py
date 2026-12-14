"""Humble navigation for the TETRA M / RPLIDAR A2M12 profile."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, IncludeLaunchDescription, LogInfo, OpaqueFunction,
    RegisterEventHandler, SetLaunchConfiguration,
)
from launch.event_handlers import OnShutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def select_profile(context, share):
    if LaunchConfiguration('profile').perform(context) == 'default':
        return []

    # All Nav2 nodes, including the depth filter, must see the same resolved file.
    config = yaml.safe_load(Path(LaunchConfiguration('params_file').perform(context)).read_text())
    profile = yaml.safe_load((Path(share) / 'params/mppi_45.yaml').read_text())
    config['controller_server']['ros__parameters'].update(profile['controller_server']['ros__parameters'])

    local = config['local_costmap']['local_costmap']['ros__parameters']
    local.update(profile['local_costmap']['local_costmap']['ros__parameters'])
    voxel = local['voxel_layer']
    if 'depth_obstacle_filter' not in config or not {'scan', 'depth_mark', 'depth_clear'}.issubset(
            voxel['observation_sources'].split()):
        raise ValueError('mppi_45 requires the TETRA scan, depth filter and local depth sources')
    global_map = config['global_costmap']['global_costmap']['ros__parameters']
    global_map['plugins'] = [p for p in global_map['plugins'] if p != 'depth_voxel_layer']
    global_map.pop('depth_voxel_layer', None)

    # Keep the lidar, existing stop/slowdown polygons and velocity limits.
    monitor = config['collision_monitor']['ros__parameters']
    monitor.update(profile['collision_monitor']['ros__parameters'])
    mark = voxel['depth_mark']
    monitor['observation_sources'].append('depth')
    monitor['depth'] = {
        'type': 'pointcloud', 'topic': mark['topic'],
        'min_height': mark['min_obstacle_height'], 'max_height': mark['max_obstacle_height'],
    }
    output = monitor['cmd_vel_out_topic']
    monitor['cmd_vel_out_topic'] = 'cmd_vel_monitored'
    config['velocity_smoother']['ros__parameters'].update(profile['velocity_smoother']['ros__parameters'])

    work = TemporaryDirectory(prefix='tetra-mppi-')
    params = Path(work.name) / 'navigation.yaml'
    params.write_text(yaml.safe_dump(config, sort_keys=False))
    return [
        RegisterEventHandler(OnShutdown(on_shutdown=[
            OpaqueFunction(function=lambda _: work.cleanup())])),
        SetLaunchConfiguration('params_file', str(params)),
        LogInfo(msg='TETRA mppi_45: FollowPath MPPI, local depth only, lidar + depth monitor'),
        Node(package='tetra_navigation2', executable='nav_sensor_guard', output='screen',
             parameters=[{'use_sim_time': ParameterValue(LaunchConfiguration('use_sim_time'),
                                                          value_type=bool),
                          'sensor_timeout': monitor['source_timeout']}],
             remappings=[('scan', monitor['scan']['topic']), ('obstacles', mark['topic']),
                         ('cmd_vel_nav2', output)]),
    ]


def generate_launch_description():
    share = get_package_share_directory('tetra_navigation2')
    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('map_name', default_value='office.yaml',
                              description='Map in the installed tetra_navigation2/maps directory'),
        DeclareLaunchArgument('map', default_value=PathJoinSubstitution([
            share, 'maps', LaunchConfiguration('map_name')]),
            description='Absolute path to your map YAML; overrides map_name'),
        DeclareLaunchArgument('params_file', default_value=os.path.join(
            share, 'params', 'navigation.yaml')),
        DeclareLaunchArgument('profile', default_value='default', choices=['default', 'mppi_45'],
                              description='Use params_file as-is or the 45-degree RealSense MPPI profile'),
        DeclareLaunchArgument('autostart', default_value='true'),
        DeclareLaunchArgument('use_composition', default_value='false'),
        OpaqueFunction(function=select_profile, args=[share]),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(share, 'launch', 'bringup_launch.py')),
            launch_arguments={
                'use_sim_time': LaunchConfiguration('use_sim_time'),
                'map': LaunchConfiguration('map'),
                'params_file': LaunchConfiguration('params_file'),
                'autostart': LaunchConfiguration('autostart'),
                'use_composition': LaunchConfiguration('use_composition'),
            }.items()),
    ])
