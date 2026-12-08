"""Detector YOLO (Ultralytics) para bola, trave e robo."""


class Detector:
    def __init__(self, weights, conf=0.25, imgsz=640, device="cpu"):
        from ultralytics import YOLO      # importa so quando usado
        self.model = YOLO(str(weights))
        self.conf, self.imgsz, self.device = conf, imgsz, device

    def detect(self, bgr):
        """Retorna lista de {'cls', 'score', 'bbox': (x1, y1, x2, y2)} em pixels."""
        res = self.model.predict(bgr, conf=self.conf, imgsz=self.imgsz,
                                 device=self.device, verbose=False)[0]
        out = []
        for b in res.boxes:
            x1, y1, x2, y2 = (float(v) for v in b.xyxy[0].tolist())
            out.append({"cls": self.model.names[int(b.cls[0])],
                        "score": float(b.conf[0]), "bbox": (x1, y1, x2, y2)})
        return out
