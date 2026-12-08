"""No ROS 2 de visao: imagem -> YOLO + segmentacao + distancia.

Assina   /camera/image_raw              (sensor_msgs/Image)
         /ground_truth/ball_distance    (std_msgs/Float32, so na simulacao: distancia real da bola)
Publica  /vision/annotated              (Image com caixas, segmentacao e distancias)
         /vision/detections             (vision_msgs/Detection2DArray)
         /vision/detections_json        (std_msgs/String, tudo em JSON, com distancias)
         /vision/ball_distance          (std_msgs/Float32, distancia estimada da bola, em m)
         /vision/mask_field, /vision/mask_lines   (mascaras mono8)
Grava    docs/distancia_sim.csv         (estimada x real, para o relatorio)
"""
import csv
import json
import os
import sys
import time

import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import Float32, String

try:
    from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose
    HAVE_VISION_MSGS = True
except ImportError:
    HAVE_VISION_MSGS = False

HOME = os.path.expanduser("~/edrom-visao-2026")


class VisionNode(Node):
    def __init__(self):
        super().__init__("vision_node")
        self.declare_parameter("core_path", HOME + "/03_pipeline")
        self.declare_parameter("weights", HOME + "/02_treino/best.pt")
        self.declare_parameter("image_topic", "/camera/image_raw")
        self.declare_parameter("hfov", 1.0)
        self.declare_parameter("cam_height", 0.55)
        self.declare_parameter("cam_pitch", 0.3)
        self.declare_parameter("ball_diameter", 0.15)
        self.declare_parameter("conf", 0.25)
        self.declare_parameter("max_rate", 4.0)          # processa no maximo N imagens por segundo
        self.declare_parameter("log_csv", HOME + "/docs/distancia_sim.csv")

        sys.path.insert(0, self.get_parameter("core_path").value)
        from vision_core.pipeline import VisionPipeline
        p = lambda n: self.get_parameter(n).value
        self.pipe = VisionPipeline(p("weights"), hfov=p("hfov"), cam_height=p("cam_height"),
                                   cam_pitch=p("cam_pitch"), ball_diameter=p("ball_diameter"),
                                   conf=p("conf"))
        self.min_dt = 1.0 / max(p("max_rate"), 0.1)
        self.bridge = CvBridge()
        self.last = 0.0
        self.gt = None
        self.n = 0
        self.t0 = time.time()

        self.pub_img = self.create_publisher(Image, "/vision/annotated", 1)
        self.pub_json = self.create_publisher(String, "/vision/detections_json", 10)
        self.pub_ball = self.create_publisher(Float32, "/vision/ball_distance", 10)
        self.pub_field = self.create_publisher(Image, "/vision/mask_field", 1)
        self.pub_lines = self.create_publisher(Image, "/vision/mask_lines", 1)
        self.pub_det = self.create_publisher(Detection2DArray, "/vision/detections", 10) if HAVE_VISION_MSGS else None

        self.create_subscription(Float32, "/ground_truth/ball_distance", self.on_gt, 10)
        self.create_subscription(Image, p("image_topic"), self.on_image, qos_profile_sensor_data)

        path = p("log_csv")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        new = not os.path.exists(path)
        self.csv_file = open(path, "a", newline="", encoding="utf-8")
        self.csv = csv.writer(self.csv_file)
        if new:
            self.csv.writerow(["t_s", "estimada_m", "real_m", "erro_m", "score"])
        self.get_logger().info("vision_node pronto; imagem em %s" % p("image_topic"))

    def on_gt(self, msg):
        self.gt = float(msg.data)

    def _det_array(self, header, dets):
        arr = Detection2DArray()
        arr.header = header
        for d in dets:
            x1, y1, x2, y2 = d["bbox"]
            det = Detection2D()
            det.header = header
            det.bbox.size_x = float(x2 - x1)
            det.bbox.size_y = float(y2 - y1)
            cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            try:                                   # vision_msgs 4.x (Jazzy)
                det.bbox.center.position.x, det.bbox.center.position.y = cx, cy
            except AttributeError:                 # vision_msgs 3.x (Humble)
                det.bbox.center.x, det.bbox.center.y = cx, cy
            hyp = ObjectHypothesisWithPose()
            try:
                hyp.hypothesis.class_id, hyp.hypothesis.score = d["cls"], float(d["score"])
            except AttributeError:
                hyp.id, hyp.score = d["cls"], float(d["score"])
            det.results.append(hyp)
            arr.detections.append(det)
        return arr

    def on_image(self, msg):
        now = time.time()
        if now - self.last < self.min_dt:
            return
        self.last = now
        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        res = self.pipe.process(frame)
        dets = res["detections"]

        out = self.bridge.cv2_to_imgmsg(self.pipe.draw(frame, res), "bgr8")
        out.header = msg.header
        self.pub_img.publish(out)
        for topic, key in ((self.pub_field, "field"), (self.pub_lines, "lines")):
            m = self.bridge.cv2_to_imgmsg(res["segmentation"][key], "mono8")
            m.header = msg.header
            topic.publish(m)
        if self.pub_det is not None:
            self.pub_det.publish(self._det_array(msg.header, dets))
        self.pub_json.publish(String(data=json.dumps(
            [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items() if k != "bbox"}
             | {"bbox": [round(c, 1) for c in d["bbox"]]} for d in dets])))

        balls = [d for d in dets if d["cls"] == "ball" and "distance" in d]
        if balls:
            b = max(balls, key=lambda d: d["score"])
            self.pub_ball.publish(Float32(data=float(b["distance"])))
            if self.gt is not None:
                self.csv.writerow(["%.2f" % (now - self.t0), "%.4f" % b["distance"], "%.4f" % self.gt,
                                   "%.4f" % (b["distance"] - self.gt), "%.3f" % b["score"]])
                self.csv_file.flush()
        self.n += 1
        if self.n % 20 == 0:
            self.get_logger().info("%.1f img/s | deteccoes: %s" % (
                self.n / max(now - self.t0, 1e-6), [d["cls"] for d in dets]))

    def destroy_node(self):
        self.csv_file.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = VisionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
