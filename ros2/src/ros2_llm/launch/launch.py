"""
Launch-Datei
Autor: Pascal Grosch, Felix Moser
Beschreibung: Startet CLI-Node und Main aus local_llm.
"""

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, ExecuteProcess, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    # Pfade aus Package-Share (für Karten/Param-Dateien)
    pkg_share = get_package_share_directory('ros2_llm')
    nav2_launch_file = '/opt/ros/humble/share/nav2_bringup/launch/bringup_launch.py'
    map_yaml = os.path.join(pkg_share, 'maps', 'map.yaml')
    nav2_params = os.path.join(pkg_share, 'config', 'nav2_params.yaml')

    # Arbeitsverzeichnis
    local_llm_dir = '/home/jetson/git/llm-zur-steuerung-des-citybots/local_llm'

    return LaunchDescription([
        # --- CLI-Node ---
        TimerAction(
            period=3.0,  # Verzögerter Start, damit ROS-Umgebung steht
            actions=[
                ExecuteProcess(
                    cmd=['uv', 'run', 'nodes/ros2_cmd_execute.py'],
                    cwd=local_llm_dir,
                    output='screen',
                    additional_env={'TYPEGUARD_DISABLE': '1'}  # TTS/Typeguard beschleunigen
                )
            ]
        ),

        # --- Main ---
        TimerAction(
            period=4.0,
            actions=[
                ExecuteProcess(
                    cmd=['uv', 'run', 'main.py'],
                    cwd=local_llm_dir,
                    output='screen',
                    additional_env={'TYPEGUARD_DISABLE': '1'}
                )
            ]
        ),

        # --- Nav2 bringup ---
        # TimerAction(
        #     period=2.0,
        #     actions=[
        #         IncludeLaunchDescription(
        #             PythonLaunchDescriptionSource(nav2_launch_file),
        #             launch_arguments={
        #                 'use_sim_time': 'false',
        #                 'map': map_yaml,
        #                 'params_file': nav2_params,
        #             }.items()
        #         )
        #     ]
        # ),

        # --- Statischer TF (map->odom) ---
        # TimerAction(
        #     period=1.0,
        #     actions=[
        #         ExecuteProcess(
        #             cmd=[
        #                 'ros2', 'run', 'tf2_ros', 'static_transform_publisher',
        #                 '0', '0', '0', '0', '0', '0', 'map', 'odom'
        #             ],
        #             output='screen'
        #         )
        #     ]
        # ),
    ])
