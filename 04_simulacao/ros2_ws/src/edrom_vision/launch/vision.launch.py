"""Sobe so o no de visao (use com qualquer camera/simulador que publique sensor_msgs/Image).

Exemplo: ros2 launch edrom_vision vision.launch.py image_topic:=/e_puck/camera/image_color
"""
import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

HOME = os.path.expanduser("~/edrom-visao-2026")


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/image_raw"),
        DeclareLaunchArgument("weights", default_value=HOME + "/02_treino/best.pt"),
        Node(package="edrom_vision", executable="vision_node", output="screen",
             parameters=[{"image_topic": LaunchConfiguration("image_topic"),
                          "weights": LaunchConfiguration("weights")}]),
    ])
