"""Ponte Webots <-> ROS 2 (controlador da camera).

Publica  /camera/image_raw             (sensor_msgs/Image, bgr8)
         /ground_truth/ball_distance   (std_msgs/Float32: distancia 3D real camera -> bola, em m)
         /ground_truth/json            (std_msgs/String: distancias reais, em JSON)
Assina   /cmd_vel                      (geometry_msgs/Twist: dirige a camera, ex.: teleop_twist_keyboard)

Precisa do ambiente do ROS 2 carregado ao abrir o Webots (use: ros2 launch edrom_vision sim.launch.py).
"""
import json
import math
import time

import numpy as np
import rclpy
from controller import Supervisor
from geometry_msgs.msg import Twist
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import Float32, String

PUBLISH_EVERY = 2        # publica a cada N passos de simulacao (32 ms cada -> ~15 Hz)
CMD_TIMEOUT = 0.5        # para a camera se parar de chegar /cmd_vel (s)
FIELD_X, FIELD_Y = 4.5, 3.0

robot = Supervisor()
TS = int(robot.getBasicTimeStep())
cam = robot.getDevice("camera")
cam.enable(TS)
W, H = cam.getWidth(), cam.getHeight()
cam_robot = robot.getFromDef("CAM_ROBOT")
ball = robot.getFromDef("BALL")
f_t = cam_robot.getField("translation")
f_r = cam_robot.getField("rotation")

rclpy.init(args=None)
node = rclpy.create_node("webots_bridge")
pub_img = node.create_publisher(Image, "/camera/image_raw", qos_profile_sensor_data)
pub_gt = node.create_publisher(Float32, "/ground_truth/ball_distance", 10)
pub_gt_json = node.create_publisher(String, "/ground_truth/json", 10)
cmd = {"v": 0.0, "w": 0.0, "t": 0.0}


def on_cmd(msg):
    cmd["v"], cmd["w"], cmd["t"] = msg.linear.x, msg.angular.z, time.time()


node.create_subscription(Twist, "/cmd_vel", on_cmd, 10)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def publish_image():
    raw = cam.getImage()
    if raw is None:
        return
    arr = np.frombuffer(raw, dtype=np.uint8).reshape((H, W, 4))[:, :, :3]     # BGRA -> BGR
    msg = Image()
    msg.header.stamp = node.get_clock().now().to_msg()
    msg.header.frame_id = "camera"
    msg.height, msg.width, msg.encoding = H, W, "bgr8"
    msg.is_bigendian, msg.step = 0, W * 3
    msg.data = arr.tobytes()
    pub_img.publish(msg)


def publish_truth():
    c, b = cam_robot.getPosition(), ball.getPosition()
    d3 = math.dist(c, b)
    dg = math.hypot(b[0] - c[0], b[1] - c[1])
    pub_gt.publish(Float32(data=float(d3)))
    pub_gt_json.publish(String(data=json.dumps(
        {"ball": {"dist": d3, "ground": dg}, "cam_height": c[2]})))


x, y, z = f_t.getSFVec3f()
rot = f_r.getSFRotation()
yaw = rot[3] if rot[2] >= 0 else -rot[3]
dt = TS / 1000.0
step = 0
while robot.step(TS) != -1:
    step += 1
    rclpy.spin_once(node, timeout_sec=0.0)
    v, w = (cmd["v"], cmd["w"]) if time.time() - cmd["t"] < CMD_TIMEOUT else (0.0, 0.0)
    if v or w:
        yaw += w * dt
        x = clamp(x + v * math.cos(yaw) * dt, -FIELD_X, FIELD_X)
        y = clamp(y + v * math.sin(yaw) * dt, -FIELD_Y, FIELD_Y)
        f_t.setSFVec3f([x, y, z])
        f_r.setSFRotation([0.0, 0.0, 1.0, yaw])
    if step % PUBLISH_EVERY == 0:
        publish_image()
        publish_truth()

node.destroy_node()
rclpy.shutdown()
