"""Medicao de distancia com camera monocular (modelo pinhole).

Convencao de eixos da camera (igual ao Webots/ROS "FLU"): x para frente, y para a esquerda,
z para cima. Pixel (u, v): u cresce para a direita, v cresce para baixo.
A camera fica a altura `cam_h` do chao e inclinada `pitch` rad para baixo.

Dois metodos:
  1) tamanho conhecido: d = f * D_real / largura_em_pixels   (bom para a bola)
  2) plano do chao:     interseta o raio do pixel com o chao (bom para base de traves/robos)
"""
import math


def focal_px(width, hfov):
    """Distancia focal em pixels a partir da largura da imagem e do campo de visao horizontal (rad)."""
    return (width / 2.0) / math.tan(hfov / 2.0)


def ray(u, v, width, height, hfov):
    """Raio (x, y, z) no referencial da camera para o pixel (u, v), com x = 1."""
    f = focal_px(width, hfov)
    return (1.0, -(u - width / 2.0) / f, -(v - height / 2.0) / f)


def to_level_frame(vec, pitch):
    """Gira um vetor do referencial da camera para o referencial 'nivelado' (tira a inclinacao)."""
    x, y, z = vec
    c, s = math.cos(pitch), math.sin(pitch)
    return (x * c + z * s, y, -x * s + z * c)


def bearing(u, width, hfov):
    """Angulo horizontal do pixel em relacao ao eixo da camera (rad, positivo = esquerda)."""
    return math.atan2(-(u - width / 2.0), focal_px(width, hfov))


def distance_from_size(real_size_m, size_px, u, v, width, height, hfov):
    """Distancia pelo tamanho aparente de um objeto de tamanho conhecido.

    Retorna (profundidade ao longo do eixo optico, distancia euclidiana ate o objeto).
    """
    if size_px <= 0:
        return None
    z = focal_px(width, hfov) * real_size_m / size_px
    r = ray(u, v, width, height, hfov)
    return z, z * math.sqrt(r[0] ** 2 + r[1] ** 2 + r[2] ** 2)


def distance_on_plane(u, v, width, height, hfov, cam_h, pitch, plane_h=0.0):
    """Interseta o raio do pixel com um plano horizontal a altura `plane_h` do chao.

    Retorna (distancia_horizontal, distancia_euclidiana) ou None se o raio nao atinge o plano.
    """
    r = to_level_frame(ray(u, v, width, height, hfov), pitch)
    dz = cam_h - plane_h
    if dz <= 0 or r[2] >= -1e-9:
        return None
    t = dz / (-r[2])
    return t * math.hypot(r[0], r[1]), t * math.sqrt(r[0] ** 2 + r[1] ** 2 + r[2] ** 2)
