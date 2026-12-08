"""Pipeline completo: imagem -> deteccao (YOLO) -> segmentacao (OpenCV) -> distancia."""
import cv2

from . import distance as dist
from .segmentation import segment, draw_segmentation

COLORS = {"ball": (0, 140, 255), "goalpost": (255, 200, 0), "robot": (0, 0, 255)}


class VisionPipeline:
    def __init__(self, weights=None, hfov=1.0, cam_height=0.55, cam_pitch=0.3,
                 ball_diameter=0.15, conf=0.25, imgsz=640, device="cpu", detector=None):
        if detector is None:
            from .detector import Detector
            detector = Detector(weights, conf=conf, imgsz=imgsz, device=device)
        self.detector = detector
        self.hfov, self.cam_h, self.pitch = hfov, cam_height, cam_pitch
        self.ball_d = ball_diameter

    def set_camera(self, hfov=None, cam_height=None, pitch=None):
        """Atualiza os parametros da camera (ex.: quando cada imagem tem uma pose diferente)."""
        if hfov is not None:
            self.hfov = hfov
        if cam_height is not None:
            self.cam_h = cam_height
        if pitch is not None:
            self.pitch = pitch

    def _measure(self, det, w, h):
        x1, y1, x2, y2 = det["bbox"]
        cu, cv_ = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        out = {}
        if det["cls"] == "ball":
            r = self.ball_d / 2.0
            s = dist.distance_from_size(self.ball_d, x2 - x1, cu, cv_, w, h, self.hfov)
            p = dist.distance_on_plane(cu, cv_, w, h, self.hfov, self.cam_h, self.pitch, plane_h=r)
            if s:
                out["dist_size"] = s[1]
            if p:
                out["dist_plane"] = p[1]
                out["ground"] = p[0]
            vals = [out[k] for k in ("dist_size", "dist_plane") if k in out]
            if vals:
                out["distance"] = sum(vals) / len(vals)       # media dos dois metodos
        else:
            # base do objeto = meio da borda de baixo da caixa, no chao
            p = dist.distance_on_plane((x1 + x2) / 2.0, y2, w, h, self.hfov, self.cam_h, self.pitch, 0.0)
            if p:
                out["ground"] = p[0]
                out["distance"] = p[1]
        out["bearing"] = dist.bearing(cu, w, self.hfov)
        return out

    def process(self, bgr):
        h, w = bgr.shape[:2]
        dets = self.detector.detect(bgr)
        seg = segment(bgr, exclude_boxes=[d["bbox"] for d in dets])
        for d in dets:
            d.update(self._measure(d, w, h))
        return {"detections": dets, "segmentation": seg}

    @staticmethod
    def draw(bgr, result, show_seg=True):
        out = draw_segmentation(bgr, result["segmentation"]) if show_seg else bgr.copy()
        for d in result["detections"]:
            x1, y1, x2, y2 = (int(v) for v in d["bbox"])
            col = COLORS.get(d["cls"], (255, 255, 255))
            cv2.rectangle(out, (x1, y1), (x2, y2), col, 2)
            label = "%s %.2f" % (d["cls"], d["score"])
            if "distance" in d:
                label += " | %.2f m" % d["distance"]
            cv2.putText(out, label, (x1, max(14, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1, cv2.LINE_AA)
        return out
