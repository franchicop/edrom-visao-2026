"""Segmentacao classica (OpenCV): area do campo (verde) e linhas brancas."""
import cv2
import numpy as np


def _fill_external(mask):
    """Preenche buracos: desenha o contorno externo preenchido."""
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros_like(mask)
    cv2.drawContours(out, cnts, -1, 255, thickness=cv2.FILLED)
    return out


def segment(bgr, exclude_boxes=None, green_lo=(30, 35, 25), green_hi=(95, 255, 255),
            white_s_max=70, white_v_min=140):
    """Retorna dict com 'field' (mascara do campo), 'lines' (mascara das linhas) e 'segments'.

    exclude_boxes: lista de (x1, y1, x2, y2) de objetos ja detectados (bola, robos, traves)
    que nao devem contar como linha.
    """
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    # --- campo: pixels verdes; mantem componentes grandes e fecha as frestas das linhas
    green = cv2.inRange(hsv, np.array(green_lo), np.array(green_hi))
    green = cv2.morphologyEx(green, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(green)
    keep = np.zeros_like(green)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= 0.005 * h * w:
            keep[lab == i] = 255
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    field = _fill_external(keep)

    # --- linhas: pixels claros e pouco saturados, perto do campo, fora dos objetos detectados
    cand = cv2.inRange(hsv, np.array((0, 0, white_v_min)), np.array((179, white_s_max, 255)))
    near_field = cv2.dilate(field, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    lines = cv2.bitwise_and(cand, near_field)
    for (x1, y1, x2, y2) in (exclude_boxes or []):
        pad = 6
        lines[max(0, int(y1) - pad):min(h, int(y2) + pad), max(0, int(x1) - pad):min(w, int(x2) + pad)] = 0
    lines = cv2.morphologyEx(lines, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)))

    segs = cv2.HoughLinesP(lines, 1, np.pi / 180, threshold=40, minLineLength=40, maxLineGap=12)
    segments = [] if segs is None else [tuple(int(v) for v in row) for row in segs.reshape(-1, 4)]
    return {"field": field, "lines": lines, "segments": segments}


def draw_segmentation(bgr, seg, alpha=0.35):
    """Sobrepoe o campo (verde) e as linhas (vermelho) na imagem."""
    out = bgr.copy()
    tint = out.copy()
    tint[seg["field"] > 0] = (0, 200, 0)
    out = cv2.addWeighted(tint, alpha, out, 1 - alpha, 0)
    out[seg["lines"] > 0] = (0, 0, 255)
    for (x1, y1, x2, y2) in seg["segments"]:
        cv2.line(out, (x1, y1), (x2, y2), (255, 0, 255), 1)
    return out
