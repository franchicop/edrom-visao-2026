"""Simulacao interativa: Webots (mundo futebol_interativo.wbt) + no de visao.

ros2 launch edrom_vision sim.launch.py
Em outro terminal, para dirigir a camera:  ros2 run teleop_twist_keyboard teleop_twist_keyboard
"""
import os
from launch.actions import ExecuteProcess

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from webots_ros2_driver.webots_launcher import WebotsLauncher

HOME = os.path.expanduser("~/edrom-visao-2026")


def generate_launch_description():
    world = DeclareLaunchArgument(
        "world", default_value=HOME + "/04_simulacao/webots/worlds/futebol_interativo.wbt")
    weights = DeclareLaunchArgument("weights", default_value=HOME + "/02_treino/best.pt")

    webots_bin = os.path.join(
        os.environ.get("WEBOTS_HOME", "/home/francisco/.ros/webotsR2025a/webots"),
        "webots",
    )
    webots = ExecuteProcess(
        cmd=[webots_bin, LaunchConfiguration("world")],
        output="screen",
    )
    vision = Node(package="edrom_vision", executable="vision_node", output="screen",
                  parameters=[{"weights": LaunchConfiguration("weights")}])

    return LaunchDescription([
        world, weights, webots, vision,
        RegisterEventHandler(OnProcessExit(target_action=webots, on_exit=[EmitEvent(event=Shutdown())])),
    ])
