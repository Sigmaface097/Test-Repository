"""Юнит «Копейщик» — артиллерийская САУ для Zero-K (наша модель).

Оси: Y вверх, +X вперёд, +Z вправо.
Модель собрана из «кусков» (pieces) — так же, как их ждёт движок:
корпус, гусеницы, башня, ствол. Башня и ствол получают трансформации,
поэтому отдачу и поворот можно проверить рендером до сборки мода.
"""

from __future__ import annotations

import math

import numpy as np

from tools.meshlib import Mesh, box, cyl, frustum, prism

# --------------------------------------------------------------------------
# матрицы
# --------------------------------------------------------------------------

def T(x: float = 0.0, y: float = 0.0, z: float = 0.0) -> np.ndarray:
    m = np.eye(4, dtype=np.float32)
    m[0, 3], m[1, 3], m[2, 3] = x, y, z
    return m


def Ry(deg: float) -> np.ndarray:
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    m = np.eye(4, dtype=np.float32)
    m[0, 0], m[0, 2] = ca, sa
    m[2, 0], m[2, 2] = -sa, ca
    return m


def Rz(deg: float) -> np.ndarray:
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    m = np.eye(4, dtype=np.float32)
    m[0, 0], m[0, 1] = ca, -sa
    m[1, 0], m[1, 1] = sa, ca
    return m


# --------------------------------------------------------------------------
# размеры
# --------------------------------------------------------------------------

TRACK_LEN = 5.0
TRACK_W = 0.54
TRACK_Z = 1.02
TOP_RUN_Y = 0.90
BOT_RUN_Y = 0.09
HULL_Y0 = 0.62
HULL_H = 0.74
HULL_LEN = 3.95
HULL_W = 2.00
TURRET_Y = HULL_Y0 + HULL_H + 0.30


# --------------------------------------------------------------------------
# детали
# --------------------------------------------------------------------------

def _track(side: int) -> Mesh:
    """Гусеничная лента: верхняя и нижняя ветви + катки между ними."""
    z = side * TRACK_Z
    m = Mesh()

    # ветви ленты
    m.add(box(TRACK_LEN, 0.11, TRACK_W, "tread").translated(0, TOP_RUN_Y, z))
    m.add(box(TRACK_LEN, 0.11, TRACK_W, "tread").translated(0, BOT_RUN_Y, z))

    # грунтозацепы на верхней ветви
    for i in range(13):
        x = -TRACK_LEN / 2 + 0.22 + i * (TRACK_LEN - 0.44) / 12
        m.add(box(0.24, 0.05, TRACK_W + 0.05, "tread").translated(x, TOP_RUN_Y + 0.07, z))
    # и на нижней
    for i in range(13):
        x = -TRACK_LEN / 2 + 0.22 + i * (TRACK_LEN - 0.44) / 12
        m.add(box(0.24, 0.05, TRACK_W + 0.05, "tread").translated(x, BOT_RUN_Y - 0.07, z))

    # опорные катки
    for i in range(5):
        x = -1.65 + i * 0.83
        m.add(cyl(0.27, 0.42, 12, axis="z", mat="wheel").translated(x, 0.44, z))
        m.add(cyl(0.062, 0.46, 8, axis="z", mat="hull_dark").translated(x, 0.44, z))

    # ленивец и ведущее колесо
    for x, r in ((-TRACK_LEN / 2 + 0.40, 0.38), (TRACK_LEN / 2 - 0.40, 0.36)):
        m.add(cyl(r, 0.44, 14, axis="z", mat="wheel").translated(x, 0.46, z))
        m.add(cyl(0.09, 0.48, 8, axis="z", mat="hull_dark").translated(x, 0.46, z))
        for k in range(6):
            a = math.pi * k / 3
            m.add(box(0.09, 0.09, 0.09, "hull_dark").translated(
                x + math.cos(a) * r * 0.6, 0.50 + math.sin(a) * r * 0.6, z))
    return m


def _hull() -> Mesh:
    m = Mesh()
    y = HULL_Y0 + HULL_H / 2

    # основной корпус
    m.add(box(HULL_LEN, HULL_H, HULL_W, "hull").translated(0.10, y, 0))

    # наклонная лобовая плита (нормальный усечённый объём, без «бабочек»)
    m.add(frustum(back_w=HULL_W, back_h=HULL_H, front_w=1.72, front_h=0.46,
                  length=0.95, mat="hull", front_drop=-0.10).translated(2.55, y + 0.02, 0))

    # скулы: узкие полки над гусеницами
    for s in (-1, 1):
        m.add(box(HULL_LEN + 0.30, 0.09, 0.46, "hull_light").translated(0.10, HULL_Y0 + HULL_H + 0.02, s * 1.02))
        m.add(box(1.30, 0.07, 0.30, "hull_dark").translated(1.30, HULL_Y0 + HULL_H + 0.10, s * 0.86))
        # бортовой экран: закрывает щель между полкой и гусеницей
        m.add(box(HULL_LEN + 0.24, 0.46, 0.055, "hull_dark")
              .translated(0.10, HULL_Y0 + HULL_H - 0.14, s * 1.045))

    # кормовая плита с решёткой
    m.add(box(0.34, HULL_H - 0.12, HULL_W - 0.10, "hull_dark").translated(-1.95, y, 0))
    for i in range(4):
        m.add(box(0.10, 0.44, HULL_W - 0.34, "tread").translated(-1.99, y + 0.02, 0))
    # выхлоп
    for s in (-1, 1):
        m.add(cyl(0.10, 0.34, 8, axis="x", mat="metal").translated(-2.10, y + 0.24, s * 0.52))
        m.add(cyl(0.12, 0.10, 8, axis="x", mat="tread").translated(-2.24, y + 0.24, s * 0.52))

    # люк механика-водителя и приборы
    m.add(cyl(0.27, 0.09, 12, axis="y", mat="hull_light").translated(1.62, HULL_Y0 + HULL_H + 0.10, 0.28))
    m.add(cyl(0.20, 0.06, 12, axis="y", mat="hull_dark").translated(1.62, HULL_Y0 + HULL_H + 0.16, 0.28))
    for dz in (-0.15, 0.0, 0.15):
        m.add(box(0.16, 0.07, 0.11, "hull_dark").translated(1.92, HULL_Y0 + HULL_H + 0.12, dz))
        m.add(box(0.05, 0.05, 0.09, "glass").translated(1.98, HULL_Y0 + HULL_H + 0.12, dz))

    # фары с козырьками
    for s in (-1, 1):
        m.add(box(0.16, 0.18, 0.24, "hull_dark").translated(2.12, y + 0.24, s * 0.66))
        m.add(box(0.07, 0.13, 0.17, "glass").translated(2.20, y + 0.24, s * 0.66))
        m.add(box(0.22, 0.05, 0.26, "hull_dark").translated(2.16, y + 0.35, s * 0.66))

    # буксировочные крюки
    for s in (-1, 1):
        m.add(box(0.22, 0.12, 0.10, "metal").translated(2.62, y - 0.24, s * 0.52))

    # запасные траки на лбу
    for i in range(3):
        m.add(box(0.16, 0.10, 0.62, "tread").translated(2.28 + i * 0.02, y + 0.16 + i * 0.10, -0.02))

    # ящики ЗИП на полках
    for s in (-1, 1):
        m.add(box(0.72, 0.24, 0.42, "hull_dark").translated(-0.55, HULL_Y0 + HULL_H + 0.18, s * 0.90))

    # командные полосы
    for s in (-1, 1):
        m.add(box(1.60, 0.08, 0.06, "team").translated(0.30, HULL_Y0 + 0.30, s * (HULL_W / 2 + 0.01)))
    return m


TURRET_X = -0.10
TURRET_R = 1.06


def _turret() -> Mesh:
    m = Mesh()
    # корпус башни
    m.add(prism(TURRET_R, 0.60, 8, "hull", phase=math.pi / 8).translated(0, 0.30, 0))
    # скошенная крыша
    m.add(prism(0.84, 0.10, 8, "hull", phase=math.pi / 8).translated(0, 0.64, 0))
    m.add(prism(0.90, 0.05, 8, "hull_dark", phase=math.pi / 8).translated(0, 0.58, 0))
    # кормовая корзина
    m.add(box(0.60, 0.44, 1.10, "hull_dark").translated(-0.92, 0.30, 0))
    for i in range(4):
        m.add(box(0.06, 0.36, 0.90, "metal").translated(-1.22, 0.30, 0))
    # маска орудия
    m.add(frustum(back_w=0.78, back_h=0.58, front_w=0.40, front_h=0.32,
                  length=0.42, mat="hull").translated(0.86, 0.30, 0))
    m.add(cyl(0.215, 0.26, 12, axis="x", mat="hull_dark").translated(1.10, 0.30, 0))
    # командирская башенка с люком
    m.add(cyl(0.32, 0.24, 12, axis="y", mat="hull_light").translated(-0.36, 0.84, 0.36))
    m.add(cyl(0.24, 0.06, 12, axis="y", mat="hull_dark").translated(-0.36, 0.98, 0.36))
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.add(box(0.10, 0.10, 0.10, "glass").translated(
            -0.36 + math.cos(a) * 0.22, 0.90, 0.36 + math.sin(a) * 0.22))
    # антенна (короткая, с шариком)
    m.add(cyl(0.030, 0.62, 6, axis="y", mat="metal").translated(-0.66, 1.24, -0.40))
    m.add(cyl(0.055, 0.07, 8, axis="y", mat="team").translated(-0.66, 1.56, -0.40))
    # зенитный пулемёт
    m.add(cyl(0.055, 0.60, 8, axis="x", mat="barrel").translated(0.05, 0.98, 0.30))
    m.add(box(0.20, 0.12, 0.12, "hull_dark").translated(-0.12, 0.94, 0.30))
    # полосы команды на башне
    for s in (-1, 1):
        m.add(box(0.98, 0.09, 0.06, "hull_light").translated(-0.10, 0.52, s * 0.86))
        m.add(box(0.70, 0.07, 0.06, "team").translated(-0.10, 0.38, s * 0.92))
    return m


def _barrel() -> Mesh:
    """Ствол: казённик в нуле, дуло в +X."""
    m = Mesh()
    m.add(cyl(0.140, 2.95, 16, axis="x", mat="gun").translated(1.52, 0, 0))
    m.add(cyl(0.180, 0.66, 16, axis="x", mat="gun").translated(0.22, 0, 0))
    # дульный тормоз: две камеры с прорезями
    m.add(cyl(0.205, 0.20, 16, axis="x", mat="gun").translated(3.02, 0, 0))
    m.add(cyl(0.205, 0.16, 16, axis="x", mat="gun").translated(3.26, 0, 0))
    for dz in (-1, 1):
        m.add(box(0.44, 0.30, 0.05, "hull_dark").translated(3.12, 0, dz * 0.16))
    # хомуты
    for x in (0.78, 1.48):
        m.add(cyl(0.172, 0.10, 12, axis="x", mat="hull_dark").translated(x, 0, 0))
    return m


def build(elevation: float = 0.0, traverse: float = 0.0,
          recoil: float = 0.0) -> list[tuple[str, Mesh, np.ndarray]]:
    turret_world = T(TURRET_X, TURRET_Y, 0.0) @ Ry(traverse)
    barrel_world = (turret_world @ T(0.0, 0.34, 0.0) @ Rz(elevation)
                    @ T(-recoil, 0.0, 0.0))
    return [
        ("track_l", _track(-1), None),
        ("track_r", _track(1), None),
        ("hull", _hull(), None),
        ("turret", _turret(), turret_world),
        ("barrel", _barrel(), barrel_world),
    ]
