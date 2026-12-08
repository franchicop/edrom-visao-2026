"""Avalia o algoritmo de distancia contra a distancia real gravada pelo Webots (meta.jsonl).

Usa as caixas reais (rotulos) para isolar o erro do ALGORITMO de distancia, sem o erro do detector.
  bola:           tamanho conhecido ('size') e plano do chao ('plane') -> distancia 3D ate o centro
  trave / robo:   plano do chao na base da caixa ('plane_ground')    -> distancia horizontal

Uso (na raiz do repositorio):
  python 03_pipeline/evaluate_distance.py --meta 01_dataset/meta.jsonl --split test --out docs
Gera docs/distancia_erros.csv e docs/distancia_erros.png e imprime o resumo.
"""
import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vision_core import distance as dist  # noqa: E402

Z0 = {"ball": 0.075, "goalpost": 0.6, "robot": 0.0}   # altura da origem de cada objeto no .wbt
BALL_D = 0.15


def collect(meta_path, split):
    rows = []
    for line in open(meta_path, encoding="utf-8"):
        rec = json.loads(line)
        if split != "all" and rec["split"] != split:
            continue
        cam, W, H, fov = rec["cam"], rec["width"], rec["height"], rec["fov"]
        for o in rec["objects"]:
            cls, d3 = o["cls"], o["dist"]
            x1, y1, x2, y2 = o["bbox"]
            side = x1 <= 1 or x2 >= W - 1
            top, bottom = y1 <= 1, y2 >= H - 1
            cu, cv_ = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            if cls == "ball":
                if not side:
                    s = dist.distance_from_size(BALL_D, x2 - x1, cu, cv_, W, H, fov)
                    rows.append((cls, "size", rec["image"], d3, s[1]))
                if not (side or top or bottom):
                    p = dist.distance_on_plane(cu, cv_, W, H, fov, cam["z"], cam["pitch"], Z0["ball"])
                    if p:
                        rows.append((cls, "plane", rec["image"], d3, p[1]))
            elif not (side or bottom):
                gt = math.sqrt(max(d3 ** 2 - (cam["z"] - Z0[cls]) ** 2, 0.0))   # distancia horizontal real
                p = dist.distance_on_plane((x1 + x2) / 2.0, y2, W, H, fov, cam["z"], cam["pitch"], 0.0)
                if p:
                    rows.append((cls, "plane_ground", rec["image"], gt, p[0]))
    return rows


def summarize(rows):
    groups = defaultdict(list)
    for cls, method, _, gt, est in rows:
        groups[(cls, method)].append((gt, est))
    print("%-10s %-13s %5s %9s %9s %9s" % ("classe", "metodo", "n", "MAE(m)", "RMSE(m)", "erro%"))
    for (cls, method), v in sorted(groups.items()):
        err = [e - g for g, e in v]
        mae = sum(abs(x) for x in err) / len(err)
        rmse = math.sqrt(sum(x * x for x in err) / len(err))
        rel = 100 * sum(abs(e - g) / g for g, e in v if g > 0) / len(v)
        print("%-10s %-13s %5d %9.3f %9.3f %8.1f%%" % (cls, method, len(v), mae, rmse, rel))
        bins = [(0, 2), (2, 4), (4, 99)]
        for lo, hi in bins:
            sub = [(g, e) for g, e in v if lo <= g < hi]
            if sub:
                print("    %d-%s m: n=%d  MAE=%.3f m" % (lo, hi if hi < 99 else "+", len(sub),
                      sum(abs(e - g) for g, e in sub) / len(sub)))
    return groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", default="01_dataset/meta.jsonl")
    ap.add_argument("--split", default="test", help="train, val, test ou all")
    ap.add_argument("--out", default="docs")
    a = ap.parse_args()

    rows = collect(a.meta, a.split)
    if not rows:
        sys.exit("nenhuma medicao encontrada (confira --meta e --split)")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "distancia_erros.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["classe", "metodo", "imagem", "real_m", "estimada_m", "erro_m"])
        for cls, m, img, gt, est in rows:
            w.writerow([cls, m, img, "%.4f" % gt, "%.4f" % est, "%.4f" % (est - gt)])

    groups = summarize(rows)
    keys = sorted(groups)
    fig, axes = plt.subplots(1, len(keys), figsize=(4.2 * len(keys), 4), squeeze=False)
    for ax, k in zip(axes[0], keys):
        g = [x[0] for x in groups[k]]
        e = [x[1] for x in groups[k]]
        ax.scatter(g, e, s=8, alpha=0.6)
        m = max(g + e)
        ax.plot([0, m], [0, m], "r--", lw=1)
        ax.set_title("%s (%s)" % k)
        ax.set_xlabel("distancia real (m)")
        ax.set_ylabel("estimada (m)")
    fig.tight_layout()
    fig.savefig(out / "distancia_erros.png", dpi=130)

    allrel = sorted(abs(e - g) / g for g, e in [(x[3], x[4]) for x in rows] if g > 0)
    if allrel[len(allrel) // 2] > 0.3:
        print("\nATENCAO: erro mediano > 30%. Confira o sinal do pitch, o FOV e as alturas em Z0 (evaluate_distance.py).")
    print("\nsalvo em", out / "distancia_erros.csv", "e", out / "distancia_erros.png")


if __name__ == "__main__":
    main()
