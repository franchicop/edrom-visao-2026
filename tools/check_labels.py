"""Desenha os rotulos YOLO sobre as imagens para conferir se estao certos.

Uso (na raiz do repositorio):
    python tools/check_labels.py 01_dataset/_teste

Cria a pasta 'vis' dentro da pasta indicada, com as imagens ja com as caixas desenhadas.
"""
import sys
from pathlib import Path

import cv2

NAMES = ["ball", "goalpost", "robot"]
COLORS = {0: (0, 140, 255), 1: (255, 200, 0), 2: (0, 0, 255)}   # BGR

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("01_dataset/_teste")
out = root / "vis"
out.mkdir(exist_ok=True)

n_img, counts = 0, {name: 0 for name in NAMES}
for img_path in sorted((root / "images").rglob("*.jpg")):
    split = img_path.parent.name
    lbl = root / "labels" / split / (img_path.stem + ".txt")
    img = cv2.imread(str(img_path))
    if img is None:
        continue
    h, w = img.shape[:2]
    if lbl.exists():
        for line in lbl.read_text().splitlines():
            parts = line.split()
            if len(parts) != 5:
                continue
            c = int(parts[0])
            cx, cy, bw, bh = (float(v) for v in parts[1:])
            x1, y1 = int((cx - bw / 2) * w), int((cy - bh / 2) * h)
            x2, y2 = int((cx + bw / 2) * w), int((cy + bh / 2) * h)
            cv2.rectangle(img, (x1, y1), (x2, y2), COLORS.get(c, (255, 255, 255)), 2)
            cv2.putText(img, NAMES[c], (x1, max(12, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, COLORS.get(c, (255, 255, 255)), 1)
            counts[NAMES[c]] += 1
    cv2.imwrite(str(out / img_path.name), img)
    n_img += 1

print("%d imagens conferidas em %s" % (n_img, out))
print("caixas por classe:", counts)
