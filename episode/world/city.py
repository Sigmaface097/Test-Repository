"""A city street, built from primitives and procedural textures."""
import numpy as np

from engine.core import (F, Mat, box, cylinder, plane, ring, sphere, T, Rx, Ry, Rz, S as Sc)
from engine.render import Item
from engine import tex as TEX

# ---- materials (generated once) -------------------------------------------
M_ROAD = Mat(TEX.asphalt(1, 512), spec=0.22, shin=26, wrap=0.18, rim=0.6)
M_WALK = Mat(TEX.concrete(2, 512), spec=0.12, shin=18, wrap=0.22, rim=0.35)
M_CURB = Mat(TEX.concrete(31, 256, tile_lines=False), spec=0.1, shin=14, wrap=0.3)
M_LINE = Mat(TEX.solid((0.92, 0.88, 0.70), 8), spec=0.2, shin=20, wrap=0.4, emis=0.1)
M_METAL = Mat(TEX.metal(9, 256), spec=0.9, shin=90, wrap=0.25, rim=0.6)
M_DARKMETAL = Mat(TEX.metal(19, 256, tint=(0.20, 0.21, 0.23), rust=0.2), spec=0.7,
                  shin=60, wrap=0.25, rim=0.5)
M_GLASS = Mat(TEX.solid((0.06, 0.09, 0.11), 8), spec=2.2, shin=260, wrap=0.15, rim=0.9)
M_TIRE = Mat(TEX.solid((0.05, 0.05, 0.055), 8), spec=0.25, shin=18, wrap=0.2)
M_LAMP = Mat(TEX.solid((1.0, 0.86, 0.62), 8), emis=2.6)
M_FOLIAGE = Mat(TEX.fabric(41, 256, tint=(0.10, 0.16, 0.08)), spec=0.12, shin=10, wrap=0.8, rim=0.35)
M_WOOD = Mat(TEX.fabric(43, 256, tint=(0.24, 0.18, 0.12)), spec=0.15, shin=14, wrap=0.5)
M_RED = Mat(TEX.metal(44, 128, tint=(0.45, 0.10, 0.08), rust=0.5), spec=0.6, shin=40, wrap=0.35)
M_SIGN = Mat(TEX.solid((0.10, 0.30, 0.55), 8), spec=0.5, shin=60, wrap=0.3, emis=0.12)
M_WHITE_PAINT = Mat(TEX.solid((0.85, 0.86, 0.84), 8), spec=0.3, shin=30, wrap=0.35)

FACADES = [
    (Mat(TEX.facade(3, 512, base=(0.46, 0.44, 0.40), lit=0.22, floors=7, cols=6), spec=0.15, shin=24, rim=0.3), 0.42),
    (Mat(TEX.facade(13, 512, base=(0.34, 0.33, 0.32), lit=0.30, floors=9, cols=7), spec=0.18, shin=28, rim=0.3), 0.44),
    (Mat(TEX.facade(23, 512, base=(0.52, 0.47, 0.42), lit=0.14, floors=5, cols=5), spec=0.12, shin=20, rim=0.3), 0.30),
    (Mat(TEX.brick(4, 256), spec=0.1, shin=16, rim=0.3), 0.26),
    (Mat(TEX.facade(33, 512, base=(0.30, 0.34, 0.38), lit=0.26, floors=11, cols=8), spec=0.2, shin=30, rim=0.35), 0.5),
]

ROAD_HALF = 4.6
WALK_W = 3.2
CURB_H = 0.16
Z0, Z1 = -14.0, 130.0


def _car(items, x, z, yaw, color):
    body_mat = Mat(TEX.metal(50 + int(x * 3), 256, tint=color, rust=0.12), spec=1.0,
                   shin=110, wrap=0.3, rim=0.5)
    L, Wd = 4.1, 1.78
    base = np.matmul(T(x, 0.0, z), Ry(yaw))
    # lower body sits above the wheels
    items.append(Item(box(L, 0.52, Wd, tile=1.2), np.matmul(base, T(0, 0.60, 0)), body_mat))
    # bonnet / boot shoulders
    items.append(Item(box(L * 0.98, 0.16, Wd * 0.96, tile=1.2),
                      np.matmul(base, T(0, 0.92, 0)), body_mat))
    # glass house
    items.append(Item(box(L * 0.50, 0.42, Wd * 0.90, tile=1.0),
                      np.matmul(base, T(-0.18, 1.10, 0)), M_GLASS))
    items.append(Item(box(L * 0.52, 0.10, Wd * 0.92, tile=1.0),
                      np.matmul(base, T(-0.18, 1.34, 0)), body_mat))
    # sills and bumpers
    items.append(Item(box(L * 1.01, 0.10, Wd * 1.01, tile=1.0),
                      np.matmul(base, T(0, 0.38, 0)), M_DARKMETAL))
    items.append(Item(box(0.12, 0.22, Wd * 0.98, tile=0.8),
                      np.matmul(base, T(L / 2, 0.52, 0)), M_DARKMETAL))
    items.append(Item(box(0.12, 0.22, Wd * 0.98, tile=0.8),
                      np.matmul(base, T(-L / 2, 0.52, 0)), M_DARKMETAL))
    for dx, dz in ((1.32, 0.80), (-1.32, 0.80), (1.32, -0.80), (-1.32, -0.80)):
        items.append(Item(cylinder(0.31, 0.31, 0.20, 16, tile=0.6),
                          np.matmul(np.matmul(base, T(dx, 0.33, dz)), Rx(np.pi / 2)), M_TIRE))
        items.append(Item(cylinder(0.17, 0.17, 0.215, 12, tile=0.4),
                          np.matmul(np.matmul(base, T(dx, 0.33, dz)), Rx(np.pi / 2)), M_METAL))
    # headlights and tail lights
    for dz in (0.58, -0.58):
        items.append(Item(box(0.05, 0.13, 0.26, tile=0.5),
                          np.matmul(base, T(L / 2 + 0.02, 0.66, dz)),
                          Mat(TEX.solid((1.0, 0.95, 0.85), 8), emis=1.2)))
        items.append(Item(box(0.05, 0.11, 0.24, tile=0.5),
                          np.matmul(base, T(-L / 2 - 0.02, 0.66, dz)),
                          Mat(TEX.solid((0.85, 0.10, 0.06), 8), emis=0.5)))


def _lamp(items, x, z, side):
    base = T(x, CURB_H, z)
    items.append(Item(cylinder(0.13, 0.09, 6.2, 14, tile=0.8), np.matmul(base, T(0, 0, 0)), M_DARKMETAL))
    arm_len = 1.9
    items.append(Item(box(arm_len, 0.09, 0.09, tile=0.6),
                      np.matmul(base, T(-side * arm_len / 2, 6.15, 0)), M_DARKMETAL))
    items.append(Item(box(0.52, 0.14, 0.30, tile=0.5),
                      np.matmul(base, T(-side * (arm_len - 0.2), 6.05, 0)), M_DARKMETAL))
    items.append(Item(box(0.44, 0.05, 0.24, tile=0.5),
                      np.matmul(base, T(-side * (arm_len - 0.2), 5.96, 0)), M_LAMP))


def _bin(items, x, z, yaw=0.0):
    b = np.matmul(T(x, CURB_H, z), Ry(yaw))
    items.append(Item(cylinder(0.30, 0.34, 1.02, 18, tile=0.7), np.matmul(b, T(0, 0, 0)), M_DARKMETAL))
    items.append(Item(cylinder(0.36, 0.36, 0.06, 18, tile=0.7), np.matmul(b, T(0, 1.02, 0)), M_METAL))


def _tree(items, x, z, seed):
    rng = np.random.default_rng(seed)
    items.append(Item(cylinder(0.16, 0.11, 2.6, 10, tile=0.6), T(x, CURB_H, z), M_WOOD))
    for i in range(3):
        r = 1.0 + rng.random() * 0.55
        ox = (rng.random() - 0.5) * 1.1
        oz = (rng.random() - 0.5) * 1.1
        oy = 2.7 + i * 0.75 + rng.random() * 0.3
        items.append(Item(sphere(r, 14, 10, squash=(1.0, 0.85, 1.0)),
                          T(x + ox, CURB_H + oy, z + oz), M_FOLIAGE))


def _hydrant(items, x, z):
    b = T(x, CURB_H, z)
    items.append(Item(cylinder(0.11, 0.10, 0.62, 14, tile=0.4), b, M_RED))
    items.append(Item(sphere(0.11, 14, 10, squash=(1, 0.7, 1)), np.matmul(b, T(0, 0.64, 0)), M_RED))
    items.append(Item(cylinder(0.045, 0.045, 0.34, 10, tile=0.3),
                      np.matmul(b, np.matmul(T(0, 0.42, 0), Rz(np.pi / 2))), M_RED))


def _traffic_light(items, x, z, side):
    b = T(x, CURB_H, z)
    items.append(Item(cylinder(0.08, 0.07, 3.6, 12, tile=0.6), b, M_DARKMETAL))
    items.append(Item(box(0.34, 0.92, 0.26, tile=0.6), np.matmul(b, T(-side * 0.1, 3.4, 0)), M_DARKMETAL))
    for i, c in enumerate([(0.9, 0.08, 0.05), (0.95, 0.7, 0.06), (0.1, 0.8, 0.2)]):
        items.append(Item(cylinder(0.075, 0.075, 0.04, 12, tile=0.2),
                          np.matmul(np.matmul(b, T(-side * 0.1, 3.15 + i * 0.26, 0.14)), Rx(np.pi / 2)),
                          Mat(TEX.solid(c, 8), emis=1.5 if i == 0 else 0.25)))


def _sign(items, x, z, side):
    b = T(x, CURB_H, z)
    items.append(Item(cylinder(0.045, 0.045, 2.6, 10, tile=0.4), b, M_DARKMETAL))
    items.append(Item(box(0.52, 0.52, 0.04, tile=0.5),
                      np.matmul(np.matmul(b, T(-side * 0.28, 2.35, 0)), Ry(0.15)), M_SIGN))


def build(seed=7):
    rng = np.random.default_rng(seed)
    items = []

    # ---------------------------------------------------------------- ground
    items.append(Item(plane(-ROAD_HALF, Z0, ROAD_HALF, Z1, 0.0, 0.20), np.eye(4), M_ROAD))
    for side in (-1, 1):
        x0 = side * ROAD_HALF
        x1 = side * (ROAD_HALF + WALK_W)
        items.append(Item(plane(min(x0, x1), Z0, max(x0, x1), Z1, CURB_H, 0.55),
                          np.eye(4), M_WALK))
        # curb face
        items.append(Item(box(WALK_W, CURB_H, Z1 - Z0, tile=0.6),
                          T(side * (ROAD_HALF + WALK_W / 2), CURB_H / 2, (Z0 + Z1) / 2), M_CURB))

    # road markings
    for z in np.arange(Z0 + 2, Z1, 6.0):
        items.append(Item(box(0.14, 0.012, 3.0, tile=0.4), T(0, 0.008, z), M_LINE))
    for z in np.arange(Z0 + 6, Z1, 26.0):  # crosswalks
        for k in range(9):
            items.append(Item(box(0.42, 0.012, 3.2, tile=0.4),
                              T(-3.8 + k * 0.95, 0.008, z + 1.5), M_LINE))

    # ------------------------------------------------------------- buildings
    z = Z0 - 4
    while z < Z1:
        w = rng.uniform(7, 13)
        h = rng.uniform(7, 22)
        mat, _ = FACADES[int(rng.integers(0, len(FACADES)))]
        for side in (-1, 1):
            depth = rng.uniform(8, 14)
            x = side * (ROAD_HALF + WALK_W + depth / 2 + 0.2)
            hh = h * rng.uniform(0.75, 1.35)
            items.append(Item(box(depth, hh, w - 0.4, tile=4.0),
                              T(x, hh / 2, z + w / 2), mat))
            # roof lip
            items.append(Item(box(depth + 0.3, 0.35, w - 0.1, tile=1.0),
                              T(x, hh + 0.15, z + w / 2), M_CURB))
        z += w + rng.uniform(0.6, 2.2)

    # distant skyline (fog swallows it)
    for i in range(40):
        x = rng.uniform(-70, 70)
        zz = rng.uniform(95, 165)
        h = rng.uniform(10, 34)
        w = rng.uniform(6, 16)
        items.append(Item(box(w, h, w, tile=6.0), T(x, h / 2, zz),
                          Mat(TEX.facade(int(rng.integers(0, 90)), 256,
                                         base=(0.30, 0.33, 0.38), lit=0.18, floors=8, cols=6),
                              spec=0.1, shin=20)))

    # ---------------------------------------------------------------- props
    for zz in np.arange(Z0 + 6, Z1, 21.0):
        _lamp(items, ROAD_HALF + 0.6, zz, 1)
        _lamp(items, -ROAD_HALF - 0.6, zz + 10.5, -1)
    for zz, side in ((4.0, 1), (12.0, 1), (26.0, -1), (41.0, 1)):
        _bin(items, side * (ROAD_HALF + 1.1), zz, rng.random())
    for zz in (8.0, 24.0, 46.0, 62.0):
        _tree(items, ROAD_HALF + 2.1, zz, int(zz))
    _hydrant(items, ROAD_HALF + 0.9, 17.5)
    _sign(items, ROAD_HALF + 1.2, 30.0, 1)
    _sign(items, -ROAD_HALF - 1.2, 55.0, -1)
    _traffic_light(items, ROAD_HALF + 0.4, 33.0, 1)

    for zz, x, yaw, col in ((9.5, ROAD_HALF - 1.15, 0.0, (0.42, 0.06, 0.06)),
                            (19.0, -ROAD_HALF + 1.2, np.pi, (0.12, 0.18, 0.30)),
                            (35.0, ROAD_HALF - 1.2, 0.0, (0.55, 0.55, 0.52)),
                            (52.0, -ROAD_HALF + 1.2, np.pi, (0.20, 0.22, 0.20))):
        _car(items, x, zz, yaw, col)
    return items
