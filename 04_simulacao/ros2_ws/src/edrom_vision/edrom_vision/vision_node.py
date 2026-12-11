"""No ROS 2 de visao: imagem -> YOLO + segmentacao + distancia (com filtro de Kalman 1D).

Assina   /camera/image_raw              (sensor_msgs/Image)
         /ground_truth/ball_distance    (std_msgs/Float32, so na simulacao: distancia real da bola)
Publica  /vision/annotated              (Image com caixas, segmentacao e distancias)
         /vision/detections             (vision_msgs/Detection2DArray)
         /vision/detections_json        (std_msgs/String, tudo em JSON, com distancias)
         /vision/ball_distance          (std_msgs/Float32, distancia filtrada da bola, em m)
         /vision/ball_distance_raw      (std_msgs/Float32, distancia bruta da bola, em m)
         /vision/mask_field, /vision/mask_lines   (mascaras mono8)
Grava    docs/distancia_sim.csv         (filtrada x bruta x real, para o relatorio)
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


class BallDistanceKalman:
    """Filtro de Kalman 1D com rejeicao de outliers para distancia da bola."""

    def __init__(self, q=0.20, r=0.10, min_dist=0.2, max_dist=12.0,
                 max_jump=2.0, reset_timeout=2.0, max_rejects=3):
        self.q = q
        self.r = r
        self.min_dist = min_dist
        self.max_dist = max_dist
        self.max_jump = max_jump
        self.reset_timeout = reset_timeout
        self.max_rejects = max_rejects
        self.x = None
        self.p = 1.0
        self.last_t = None
        self.rejects = 0

    def update(self, z, now):
        if not (self.min_dist <= z <= self.max_dist):
            return self.x, True

        if self.x is None or self.last_t is None or (now - self.last_t) > self.reset_timeout:
            self.x = z
            self.p = self.r
            self.last_t = now
            self.rejects = 0
            return self.x, False

        dt = max(now - self.last_t, 1e-3)
        if abs(z - self.x) > self.max_jump:
            self.rejects += 1
            if self.rejects < self.max_rejects:
                return self.x, True
            # Apos N medicoes consecutivas fora da janela (ex.: teleporte da bola), reinicializa
            self.x = z
            self.p = self.r
            self.last_t = now
            self.rejects = 0
            return self.x, False

        p_pred = self.p + self.q * dt
        k = p_pred / (p_pred + self.r)
        self.x = self.x + k * (z - self.x)
        self.p = (1.0 - k) * p_pred
        self.last_t = now
        self.rejects = 0
        return self.x, False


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
        self.declare_parameter("kf_q", 0.20)             # ruido de processo do Kalman 1D (m^2/s)
        self.declare_parameter("kf_r", 0.10)             # ruido de medicao do Kalman 1D (m^2)
        self.declare_parameter("max_ball_dist", 12.0)    # limite fisico do campo (m)
        self.declare_parameter("max_jump_m", 2.0)        # salto maximo aceito entre quadros (m)
        self.declare_parameter("log_csv", HOME + "/docs/distancia_sim.csv")

        sys.path.insert(0, self.get_parameter("core_path").value)
        from vision_core.pipeline import VisionPipeline
        p = lambda n: self.get_parameter(n).value
        self.pipe = VisionPipeline(p("weights"), hfov=p("hfov"), cam_height=p("cam_height"),
                                   cam_pitch=p("cam_pitch"), ball_diameter=p("ball_diameter"),
                                   conf=p("conf"))
        self.ball_kf = BallDistanceKalman(
            q=p("kf_q"), r=p("kf_r"), max_dist=p("max_ball_dist"), max_jump=p("max_jump_m")
        )
        self.min_dt = 1.0 / max(p("max_rate"), 0.1)
        self.bridge = CvBridge()
        self.last = 0.0
        self.gt = None
        self.n = 0
        self.t0 = time.time()

        self.pub_img = self.create_publisher(Image, "/vision/annotated", 1)
        self.pub_json = self.create_publisher(String, "/vision/detections_json", 10)
        self.pub_ball = self.create_publisher(Float32, "/vision/ball_distance", 10)
        self.pub_ball_raw = self.create_publisher(Float32, "/vision/ball_distance_raw", 10)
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
            self.csv.writerow(["t_s", "estimada_m", "bruta_m", "real_m", "erro_m", "erro_bruto_m", "score"])
        self.get_logger().info("vision_node pronto (Kalman 1D ativo); imagem em %s" % p("image_topic"))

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

        balls = [d for d in dets if d["cls"] == "ball" and "distance" in d]
        best_ball = None
        raw_dist = None
        filt_dist = None
        if balls:
            best_ball = max(balls, key=lambda d: d["score"])
            raw_dist = float(best_ball["distance"])
            filt_dist, rejected = self.ball_kf.update(raw_dist, now)
            best_ball["distance_raw"] = raw_dist
            best_ball["outlier_rejected"] = rejected
            if filt_dist is not None:
                best_ball["distance"] = filt_dist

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

        if best_ball is not None and raw_dist is not None:
            self.pub_ball_raw.publish(Float32(data=raw_dist))
            if filt_dist is not None:
                self.pub_ball.publish(Float32(data=float(filt_dist)))
                if self.gt is not None:
                    self.csv.writerow([
                        "%.2f" % (now - self.t0),
                        "%.4f" % filt_dist,
                        "%.4f" % raw_dist,
                        "%.4f" % self.gt,
                        "%.4f" % (filt_dist - self.gt),
                        "%.4f" % (raw_dist - self.gt),
                        "%.3f" % best_ball["score"],
                    ])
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
