"""Roda o pipeline (YOLO + segmentacao + distancia) em imagens ou na webcam.

Exemplos (na raiz do repositorio):
  python 03_pipeline/run_image.py --weights 02_treino/best.pt --source 01_dataset/images/test --out docs/exemplos --limit 20
  python 03_pipeline/run_image.py --weights 02_treino/best.pt --source foto.jpg --show
  python 03_pipeline/run_image.py --weights 02_treino/best.pt --source 0 --show       # webcam

Para imagens do dataset sintetico use --meta 01_dataset/meta.jsonl: cada imagem usa a altura e a
inclinacao reais da camera. Para fotos reais e webcam, informe --cam-height, --pitch e --hfov
(o hfov real vem da calibracao da camera).
"""
import argparse
import json
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vision_core.pipeline import VisionPipeline  # noqa: E402


def load_meta(path):
    meta = {}
    if path:
        for line in open(path, encoding="utf-8"):
            rec = json.loads(line)
            meta[rec["image"]] = rec
    return meta


def list_images(src):
    p = Path(src)
    if p.is_file():
        return [p]
    return sorted(q for q in p.rglob("*") if q.suffix.lower() in (".jpg", ".jpeg", ".png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True)
    ap.add_argument("--source", required=True, help="arquivo, pasta ou indice da webcam (0)")
    ap.add_argument("--out", default="docs/exemplos")
    ap.add_argument("--limit", type=int, default=0, help="maximo de imagens (0 = todas)")
    ap.add_argument("--meta", default="", help="meta.jsonl do dataset (pose real da camera)")
    ap.add_argument("--hfov", type=float, default=1.0)
    ap.add_argument("--cam-height", type=float, default=0.55)
    ap.add_argument("--pitch", type=float, default=0.3)
    ap.add_argument("--ball-diameter", type=float, default=0.15)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--no-seg", action="store_true", help="nao desenha a segmentacao")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()

    pipe = VisionPipeline(a.weights, hfov=a.hfov, cam_height=a.cam_height, cam_pitch=a.pitch,
                          ball_diameter=a.ball_diameter, conf=a.conf, device=a.device)
    meta = load_meta(a.meta)

    if a.source.isdigit():                                   # webcam
        cap = cv2.VideoCapture(int(a.source))
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            cv2.imshow("pipeline (q para sair)", pipe.draw(frame, pipe.process(frame), not a.no_seg))
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        cap.release()
        cv2.destroyAllWindows()
        return

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    log = open(out / "deteccoes.jsonl", "w", encoding="utf-8")
    paths = list_images(a.source)
    if a.limit:
        paths = paths[:a.limit]
    for p in paths:
        img = cv2.imread(str(p))
        if img is None:
            continue
        rec = meta.get(p.name)
        if rec:
            pipe.set_camera(hfov=rec["fov"], cam_height=rec["cam"]["z"], pitch=rec["cam"]["pitch"])
        res = pipe.process(img)
        cv2.imwrite(str(out / p.name), pipe.draw(img, res, not a.no_seg))
        log.write(json.dumps({"image": p.name, "detections": res["detections"]}) + "\n")
        if a.show:
            cv2.imshow(p.name, pipe.draw(img, res, not a.no_seg))
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    log.close()
    print("%d imagens processadas -> %s" % (len(paths), out))


if __name__ == "__main__":
    main()
