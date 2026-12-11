"""The Skibidi Toilet: procedural ceramic toilet + a singing human head.

Local space: origin on the floor, +Y up, the face looks toward +Z.
Everything is maths: lathe profiles for the bowl, spheres for the head,
boxes for the tank.  No external model files.
"""
import numpy as np

from engine.core import (F, Mat, box, clip_mesh, cylinder, lathe, ring, sphere)
from engine import tex as T

WHITE = T.ceramic(5, 256, tint=(0.955, 0.955, 0.94), dirt=0.22)
WHITE2 = T.ceramic(7, 256, tint=(0.93, 0.935, 0.925), dirt=0.3)
SKIN = T.skin(6, 256, tint=(0.86, 0.68, 0.57))
SKIN2 = T.skin(16, 256, tint=(0.80, 0.62, 0.52))
HAIR = T.fabric(21, 256, tint=(0.16, 0.12, 0.10))
TEETH = T.ceramic(22, 128, tint=(0.96, 0.95, 0.90), dirt=0.5)
MOUTH = T.solid((0.10, 0.035, 0.04), 8)
WATER = T.water(10, 128)
PORCELAIN = Mat(WHITE, spec=1.15, shin=110, wrap=0.28, rim=0.42, fresnel=0.4)
PORCELAIN2 = Mat(WHITE2, spec=0.9, shin=80, wrap=0.3, rim=0.3)
SKIN_M = Mat(SKIN, spec=0.35, shin=28, wrap=0.55, rim=0.55)
SKIN_M2 = Mat(SKIN2, spec=0.3, shin=22, wrap=0.55, rim=0.5)
HAIR_M = Mat(HAIR, spec=0.25, shin=14, wrap=0.4, rim=0.7)
TEETH_M = Mat(TEETH, spec=0.8, shin=60, wrap=0.4)
MOUTH_M = Mat(MOUTH, spec=0.2, shin=10, wrap=0.5, emis=0.0)
WATER_M = Mat(WATER, spec=1.4, shin=140, wrap=0.4, rim=0.3)
EYE_M = Mat(T.eye_tex(128), spec=1.6, shin=200, wrap=0.2, rim=0.2)
EYE_WHITE_M = Mat(T.solid((0.93, 0.92, 0.90), 8), spec=1.8, shin=220, wrap=0.15)
IRIS_M = Mat(T.solid((0.10, 0.16, 0.12), 8), spec=2.0, shin=240, wrap=0.1)
HILIGHT_M = Mat(T.solid((1.0, 1.0, 1.0), 8), emis=1.6)

BOWL_PROFILE = [
    (0.000, 0.000),
    (0.185, 0.000),
    (0.196, 0.018),
    (0.176, 0.045),
    (0.150, 0.075),
    (0.134, 0.115),
    (0.130, 0.160),
    (0.140, 0.210),
    (0.163, 0.255),
    (0.192, 0.295),
    (0.216, 0.330),
    (0.232, 0.365),
    (0.240, 0.398),
    (0.243, 0.420),
    (0.247, 0.436),
    (0.238, 0.443),
    (0.205, 0.437),
    (0.175, 0.420),
    (0.150, 0.395),
]

TANK_W, TANK_H, TANK_D = 0.42, 0.34, 0.19
TANK_Z = -0.215
TANK_Y0 = 0.26

HEAD_Y = 0.638
HEAD_R = 0.128


def build_head(open_amount=0.0):
    """A human head: cranium, grin with teeth, eyes with real pupils."""
    R = HEAD_R
    parts = []
    # --- skull
    parts.append((sphere(R, 32, 24, squash=(0.94, 1.10, 1.00)), SKIN_M, _tr(0, 0.012, -0.004)))
    # --- jaw / chin
    parts.append((sphere(R * 0.78, 26, 18, squash=(0.92, 0.80, 0.95)), SKIN_M,
                  _tr(0, -R * 0.62, 0.014)))
    parts.append((sphere(R * 0.30, 16, 12, squash=(1.15, 0.75, 1.0)), SKIN_M2,
                  _tr(0, -R * 0.78, 0.052)))
    # --- cheeks
    for sx in (-1, 1):
        parts.append((sphere(R * 0.34, 16, 12, squash=(1.0, 0.9, 0.8)), SKIN_M,
                      _tr(sx * R * 0.52, -R * 0.22, R * 0.62)))
    # --- brow ridge
    parts.append((sphere(R * 0.86, 22, 14, squash=(1.0, 0.26, 0.42)), SKIN_M2,
                  _tr(0, R * 0.235, R * 0.62)))
    # --- eyes: white ball + dark iris in front of it + specular dot
    for sx in (-1, 1):
        ex, ey, ez = sx * R * 0.40, R * 0.10, R * 0.72
        parts.append((sphere(R * 0.27, 20, 16), EYE_WHITE_M, _tr(ex, ey, ez)))
        parts.append((sphere(R * 0.135, 16, 12, squash=(1, 1, 0.55)), IRIS_M,
                      _tr(ex, ey, ez + R * 0.20)))
        parts.append((sphere(R * 0.045, 10, 8), HILIGHT_M,
                      _tr(ex - sx * R * 0.03, ey + R * 0.05, ez + R * 0.245)))
        # upper lid
        parts.append((sphere(R * 0.29, 18, 12, squash=(1.0, 0.55, 0.85)), SKIN_M,
                      _tr(ex, ey + R * 0.16, ez - R * 0.01)))
    # --- eyebrows (angry, slanted inward)
    for sx in (-1, 1):
        parts.append((box(R * 0.44, R * 0.075, R * 0.10, tile=0.3), HAIR_M,
                      np.matmul(_tr(sx * R * 0.40, R * 0.315, R * 0.845), _rz(sx * 0.24))))
    # --- nose
    parts.append((sphere(R * 0.20, 18, 14, squash=(0.85, 1.15, 1.25)), SKIN_M2,
                  _tr(0, -R * 0.10, R * 0.86)))
    parts.append((sphere(R * 0.13, 14, 10, squash=(1.7, 0.6, 1.0)), SKIN_M2,
                  _tr(0, -R * 0.26, R * 0.84)))
    # --- mouth: dark cavity, then two rows of teeth in front of it
    oy = -R * 0.52
    parts.append((sphere(R * 0.50, 24, 16, squash=(1.45, 0.30 + 0.55 * open_amount, 0.45)),
                  MOUTH_M, _tr(0, oy, R * 0.60)))
    for i in range(-3, 4):
        x = i * R * 0.135
        arc = (i * i) * R * 0.022
        parts.append((box(R * 0.115, R * 0.12, R * 0.05, tile=0.2), TEETH_M,
                      _tr(x, oy + R * 0.11 + arc, R * 0.815)))
        parts.append((box(R * 0.115, R * 0.11, R * 0.05, tile=0.2), TEETH_M,
                      _tr(x, oy - R * 0.13 - R * 0.20 * open_amount + arc, R * 0.805)))
    # --- ears
    for sx in (-1, 1):
        parts.append((sphere(R * 0.22, 14, 10, squash=(0.45, 1.15, 0.85)), SKIN_M,
                      _tr(sx * R * 0.93, -R * 0.02, -R * 0.02)))
    # --- hair: a cap covering the top and the back
    cap = sphere(R * 1.045, 30, 20, squash=(0.96, 1.12, 1.02))
    cap = clip_mesh(cap, lambda c: (c[1] > R * 0.46) or (c[2] < -R * 0.28) or
                    (c[1] > R * 0.18 and abs(c[0]) > R * 0.62))
    parts.append((cap, HAIR_M, _tr(0, 0.012, -0.004)))
    # sideburns
    for sx in (-1, 1):
        parts.append((box(R * 0.13, R * 0.45, R * 0.36, tile=0.3), HAIR_M,
                      _tr(sx * R * 0.88, -R * 0.10, -R * 0.10)))
    return parts


def build_bowl():
    parts = []
    prof = [(r * 0.92, y * 1.045) for r, y in BOWL_PROFILE]
    parts.append((lathe(prof, 44, tile=0.55, close_bottom=True, close_top=False),
                  PORCELAIN, np.eye(4)))
    # seat ring around the rim
    seat = lathe([(0.248, 0.436), (0.268, 0.446), (0.272, 0.462), (0.252, 0.470)],
                 44, tile=0.5, close_bottom=False, close_top=False)
    parts.append((seat, PORCELAIN2, np.eye(4)))
    # water surface inside the bowl (hidden behind the head, but closes the hole)
    parts.append((ring(0.0, 0.19, 0.398, 40), WATER_M, np.eye(4)))
    # pedestal foot detail
    parts.append((cylinder(0.205, 0.196, 0.02, 40, tile=0.4), PORCELAIN2,
                  _tr(0, 0.0, 0)))
    return parts


def build_tank():
    parts = []
    parts.append((box(TANK_W, TANK_H, TANK_D, tile=0.45), PORCELAIN,
                  _tr(0, TANK_Y0 + TANK_H / 2, TANK_Z)))
    # lid
    parts.append((box(TANK_W + 0.03, 0.032, TANK_D + 0.028, tile=0.4), PORCELAIN2,
                  _tr(0, TANK_Y0 + TANK_H + 0.016, TANK_Z)))
    # flush button
    parts.append((cylinder(0.028, 0.026, 0.008, 20, tile=0.2), PORCELAIN2,
                  _tr(0.13, TANK_Y0 + TANK_H + 0.030, TANK_Z)))
    # chrome handle on the side
    parts.append((cylinder(0.012, 0.012, 0.075, 12, tile=0.2), Mat(T.metal(9, 128), spec=1.2, shin=200),
                  np.matmul(_tr(0.222, TANK_Y0 + 0.30, TANK_Z), _rz(np.pi / 2))))
    # pipe from tank to bowl
    parts.append((cylinder(0.035, 0.035, 0.10, 16, tile=0.3), PORCELAIN2,
                  np.matmul(_tr(0, TANK_Y0 - 0.06, TANK_Z + 0.02), _rz(0.0))))
    return parts


def build(scale=1.0, sing=0.0, head_tilt=(0.0, 0.0, 0.0)):
    """Return the full list of (mesh, mat, model_matrix) in *local* space."""
    items = []
    for mesh, mat, m in build_bowl():
        items.append((mesh, mat, m))
    for mesh, mat, m in build_tank():
        items.append((mesh, mat, m))
    tilt = np.matmul(_ry(head_tilt[1]), np.matmul(_rx(head_tilt[0]), _rz(head_tilt[2])))
    head_base = np.matmul(_tr(0, HEAD_Y, -0.010), tilt)
    for mesh, mat, m in build_head(sing):
        items.append((mesh, mat, np.matmul(head_base, m)))
    # neck: short cylinder, hidden between rim and jaw
    items.append((cylinder(0.072, 0.068, 0.10, 20, tile=0.3), SKIN_M,
                  _tr(0, HEAD_Y - 0.105, -0.010)))
    if scale != 1.0:
        sc = _s(scale)
        items = [(m, mat, np.matmul(sc, mm)) for m, mat, mm in items]
    return items


# ---------------------------------------------------------------- tiny matrix
def _tr(x, y, z):
    m = np.eye(4, dtype=F)
    m[0, 3], m[1, 3], m[2, 3] = x, y, z
    return m


def _s(k):
    m = np.eye(4, dtype=F)
    m[0, 0] = m[1, 1] = m[2, 2] = k
    return m


def _rx(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4, dtype=F)
    m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c
    return m


def _ry(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4, dtype=F)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    return m


def _rz(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4, dtype=F)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    return m
