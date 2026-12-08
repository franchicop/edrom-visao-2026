"""Organiza as fotos reais ja anotadas (formato YOLO) em 01_dataset_real/{images,labels}/{train,val,test}.

Entrada: uma pasta com as imagens (.jpg/.png) e os rotulos .txt de mesmo nome (podem estar na mesma
pasta ou em uma pasta 'labels' irma de 'images'; tambem aceita a exportacao do Roboflow).
Foto sem .txt e tratada como "sem bola" (negativa) e recebe arquivo vazio.

Uso (na raiz do repositorio):
  python tools/split_real.py --src C:\\fotos_anotadas --out 01_dataset_real
"""
import argparse
import random
import shutil
from pathlib import Path


def find_label(img):
    for cand in (img.with_suffix(".txt"),
                 img.parent.parent / "labels" / (img.stem + ".txt"),
                 img.parent / "labels" / (img.stem + ".txt")):
        if cand.exists():
            return cand
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", default="01_dataset_real")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    imgs = sorted(p for p in Path(a.src).rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not imgs:
        raise SystemExit("nenhuma imagem encontrada em %s" % a.src)
    random.Random(a.seed).shuffle(imgs)
    n = len(imgs)
    n_val = n_test = max(1, round(n * 0.15))
    out = Path(a.out)
    for k, img in enumerate(imgs):
        split = "test" if k < n_test else ("val" if k < n_test + n_val else "train")
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
        name = "real_%03d%s" % (k, img.suffix.lower())
        shutil.copy2(img, out / "images" / split / name)
        lbl = find_label(img)
        dst = out / "labels" / split / ("real_%03d.txt" % k)
        if lbl:
            shutil.copy2(lbl, dst)
        else:
            dst.write_text("")
    print("%d fotos -> %s (test %d, val %d, train %d)" % (n, out, n_test, n_val, n - n_test - n_val))


if __name__ == "__main__":
    main()
