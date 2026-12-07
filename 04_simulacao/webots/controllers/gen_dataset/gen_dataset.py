"""Gera o dataset sintetico (etapa A) no Webots: imagens + rotulos YOLO + metadados.

Uso:
  1) Deixe QUICK_TEST = True: gera 20 imagens em 01_dataset/_teste, so para conferir.
  2) Confira com: python tools/check_labels.py 01_dataset/_teste
  3) Mude QUICK_TEST para False e rode de novo (modo Fast do Webots) para gerar tudo.

Saida (formato YOLO):
  01_dataset/images/{train,val,test}/*.jpg
  01_dataset/labels/{train,val,test}/*.txt
  01_dataset/data.yaml
  01_dataset/meta.jsonl   (pose da camera e distancia real de cada objeto)
"""
import json
import math
import random
from pathlib import Path

from controller import Supervisor

# ---------------- configuracao ----------------
QUICK_TEST = False       # True: so 20 imagens em 01_dataset/_teste
EPISODES = 24           # cada episodio e uma "cena" (cor do campo, luz, cor da bola...)
PER_EPISODE = 50        # imagens por episodio -> 24 x 50 = 1200 imagens
SEED = 42
JPEG_QUALITY = 85

W, H = 640, 480         # igual ao da camera no .wbt
FIELD_X, FIELD_Y = 4.5, 3.0     # meia dimensao do campo (9 x 6 m)
BALL_R = 0.075
GOAL_Y = 1.3
CLASSES = ["ball", "goalpost", "robot"]
N_ROBOTS = 3

# futebol.wbt fica em 04_simulacao/webots/worlds e este arquivo em
# 04_simulacao/webots/controllers/gen_dataset -> a raiz do repositorio e parents[4]
REPO = Path(__file__).resolve().parents[4]
OUT = REPO / "01_dataset" / "_teste" if QUICK_TEST else REPO / "01_dataset"

# ---------------- Webots ----------------
robot = Supervisor()
TS = int(robot.getBasicTimeStep())
cam = robot.getDevice("camera")
cam.enable(TS)
cam.recognitionEnable(TS)


def get_node(name):
    n = robot.getFromDef(name)
    if n is None:
        raise RuntimeError("DEF %s nao encontrado no mundo (.wbt)" % name)
    return n


cam_robot = get_node("CAM_ROBOT")
cam_node = get_node("CAM")
ball = get_node("BALL")
sun = get_node("SUN")
floor_app = get_node("FLOOR_APP")
ball_app = get_node("BALL_APP")
robot_app = get_node("ROBOT_APP")
robots = [get_node("ROBOT%d" % i) for i in range(1, N_ROBOTS + 1)]


def set_pos(node, x, y, z):
    node.getField("translation").setSFVec3f([float(x), float(y), float(z)])


def set_yaw(node, yaw):
    node.getField("rotation").setSFRotation([0.0, 0.0, 1.0, float(yaw)])


def step(n=2):
    for _ in range(n):
        if robot.step(TS) == -1:
            raise SystemExit(0)


def attr(obj, *names):
    """Le um atributo/metodo do objeto de reconhecimento (a API muda de nome entre versoes)."""
    for name in names:
        a = getattr(obj, name, None)
        if a is None:
            continue
        return a() if callable(a) else a
    raise AttributeError(names[0])


# ---------------- sorteios ----------------
def in_field(x, y, m=0.2):
    return abs(x) <= FIELD_X - m and abs(y) <= FIELD_Y - m


def random_free(rng):
    return (rng.uniform(-FIELD_X + 0.3, FIELD_X - 0.3),
            rng.uniform(-FIELD_Y + 0.3, FIELD_Y - 0.3))


def place_in_view(rng, cx, cy, yaw, dmin, dmax, tries=30):
    """Ponto no campo, na frente da camera (dentro do cone de visao)."""
    for _ in range(tries):
        d = dmin + (dmax - dmin) * rng.random() ** 1.3
        a = yaw + rng.uniform(-0.40, 0.40)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        if in_field(x, y):
            return x, y
    return None


def far_from_all(p, others, dist=0.5):
    return all(math.hypot(p[0] - q[0], p[1] - q[1]) > dist for q in others)


def scene_setup(rng):
    """Uma 'cena' por episodio: cor do campo, luz, cor da bola e dos robos."""
    floor_color = [rng.uniform(0.05, 0.2), rng.uniform(0.25, 0.6), rng.uniform(0.08, 0.2)]
    floor_app.getField("baseColor").setSFColor(floor_color)
    sun.getField("intensity").setSFFloat(rng.uniform(0.7, 1.6))
    sun.getField("direction").setSFVec3f([rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), -1.0])
    ball_app.getField("baseColor").setSFColor(
        rng.choice([[1.0, 1.0, 1.0], [1.0, 0.5, 0.1], [0.95, 0.9, 0.2]]))
    robot_app.getField("baseColor").setSFColor(
        rng.choice([[0.1, 0.1, 0.1], [0.1, 0.2, 0.7], [0.8, 0.1, 0.1], [0.9, 0.9, 0.9]]))


def sample_pose(rng):
    """Sorteia camera, bola e robos; aplica no mundo. Retorna a pose da camera."""
    cx, cy = random_free(rng)
    cz = rng.uniform(0.40, 0.75)
    if rng.random() < 0.4:      # olha para um gol (aparecem traves)
        tx, ty = rng.choice([-FIELD_X, FIELD_X]), rng.uniform(-GOAL_Y, GOAL_Y)
    else:
        tx, ty = random_free(rng)
    yaw = math.atan2(ty - cy, tx - cx) + rng.uniform(-0.5, 0.5)
    pitch = rng.uniform(0.15, 0.5)      # inclinacao para baixo (rad)

    set_pos(cam_robot, cx, cy, cz)
    set_yaw(cam_robot, yaw)
    cam_node.getField("rotation").setSFRotation([0.0, 1.0, 0.0, float(pitch)])

    placed = []
    bp = place_in_view(rng, cx, cy, yaw, 0.8, 6.0) if rng.random() < 0.85 else None
    if bp is None:
        bp = random_free(rng)
    placed.append(bp)
    set_pos(ball, bp[0], bp[1], BALL_R)

    n_robots = rng.choice([0, 1, 1, 2, 2, 3])
    for i, rb in enumerate(robots):
        p = None
        if i < n_robots:
            for _ in range(20):
                q = place_in_view(rng, cx, cy, yaw, 1.0, 6.0)
                if q and far_from_all(q, placed):
                    p = q
                    break
        if p is None:
            set_pos(rb, 50 + 2 * i, 50, 0)     # "estaciona" fora do campo
        else:
            placed.append(p)
            set_pos(rb, p[0], p[1], 0)
            set_yaw(rb, rng.uniform(-math.pi, math.pi))
    return {"x": cx, "y": cy, "z": cz, "yaw": yaw, "pitch": pitch}


def read_labels():
    """Le os objetos reconhecidos pela camera e converte para linhas YOLO."""
    lines, objs = [], []
    for o in cam.getRecognitionObjects():
        model = str(attr(o, "getModel", "get_model", "model"))
        if model not in CLASSES:
            continue
        px, py = list(attr(o, "getPositionOnImage", "get_position_on_image", "position_on_image"))[:2]
        sw, sh = list(attr(o, "getSizeOnImage", "get_size_on_image", "size_on_image"))[:2]
        rel = list(attr(o, "getPosition", "get_position", "position"))[:3]

        x1, y1, x2, y2 = px - sw / 2, py - sh / 2, px + sw / 2, py + sh / 2
        full = max(sw * sh, 1e-6)
        cx1, cy1, cx2, cy2 = max(0, x1), max(0, y1), min(W, x2), min(H, y2)
        bw, bh = cx2 - cx1, cy2 - cy1
        if bw < 3 or bh < 3 or (bw * bh) / full < 0.35:
            continue        # pequeno demais ou quase todo fora da imagem

        lines.append("%d %.6f %.6f %.6f %.6f" % (
            CLASSES.index(model), (cx1 + cx2) / 2 / W, (cy1 + cy2) / 2 / H, bw / W, bh / H))
        objs.append({
            "cls": model,
            "dist": round(math.sqrt(sum(v * v for v in rel)), 4),
            "rel": [round(v, 4) for v in rel],
            "bbox": [round(cx1, 1), round(cy1, 1), round(cx2, 1), round(cy2, 1)],
        })
    return lines, objs


# ---------------- principal ----------------
def main():
    rng = random.Random(SEED)

    if QUICK_TEST:
        plan = [(0, "train", 20)]
    else:
        n_eval = max(1, round(EPISODES * 0.17))
        ids = list(range(EPISODES))
        rng.shuffle(ids)
        split_of = {}
        for k, e in enumerate(ids):
            split_of[e] = "test" if k < n_eval else ("val" if k < 2 * n_eval else "train")
        plan = [(e, split_of[e], PER_EPISODE) for e in range(EPISODES)]

    OUT.mkdir(parents=True, exist_ok=True)
    meta = open(OUT / "meta.jsonl", "w", encoding="utf-8")
    counts = {c: 0 for c in CLASSES}
    total = 0

    for ep, split, n in plan:
        (OUT / "images" / split).mkdir(parents=True, exist_ok=True)
        (OUT / "labels" / split).mkdir(parents=True, exist_ok=True)
        scene_setup(rng)
        saved, attempts = 0, 0
        while saved < n and attempts < n * 4:
            attempts += 1
            pose = sample_pose(rng)
            step(2)                      # deixa o Webots atualizar a imagem e o reconhecimento
            lines, objs = read_labels()
            if not lines and rng.random() < 0.8:
                continue                 # poucas imagens sem nada (negativas) sao uteis
            name = "ep%02d_%03d" % (ep, saved)
            cam.saveImage(str(OUT / "images" / split / (name + ".jpg")), JPEG_QUALITY)
            (OUT / "labels" / split / (name + ".txt")).write_text(
                "".join(l + "\n" for l in lines), encoding="utf-8")
            meta.write(json.dumps({
                "image": name + ".jpg", "split": split, "episode": ep,
                "cam": {k: round(v, 4) for k, v in pose.items()},
                "fov": 1.0, "width": W, "height": H, "objects": objs,
            }) + "\n")
            for o in objs:
                counts[o["cls"]] += 1
            saved += 1
            total += 1
        print("[gen_dataset] episodio %d (%s): %d imagens | total %d" % (ep, split, saved, total),
              flush=True)

    meta.close()
    if not QUICK_TEST:
        (OUT / "data.yaml").write_text(
            "path: /content/dataset\n"
            "train: images/train\nval: images/val\ntest: images/test\n"
            "names:\n  0: ball\n  1: goalpost\n  2: robot\n", encoding="utf-8")
    print("[gen_dataset] FIM. %d imagens em %s | objetos: %s" % (total, OUT, counts), flush=True)
    robot.simulationQuit(0)


main()
