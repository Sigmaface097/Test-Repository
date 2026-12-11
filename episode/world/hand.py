"""The POV cameraman's arm: a sleeve from the shoulder to the wrist plus a fist.

Everything lives in camera space (x right, y up, z forward, metres), so the
arm always enters from the bottom-right corner of the screen no matter how the
camera shakes.
"""
import numpy as np

from engine.core import F, Mat, box, cylinder, sphere, T, Rx, Ry, Rz
from engine.render import Item
from engine import tex as TEX

M_GLOVE = Mat(TEX.fabric(61, 256, tint=(0.14, 0.14, 0.16)), spec=0.55, shin=38, wrap=0.32, rim=0.55)
M_GLOVE2 = Mat(TEX.fabric(62, 256, tint=(0.20, 0.20, 0.22)), spec=0.40, shin=28, wrap=0.38, rim=0.5)
M_SLEEVE = Mat(TEX.fabric(63, 256, tint=(0.15, 0.19, 0.25)), spec=0.12, shin=14, wrap=0.5, rim=0.7)
M_CUFF = Mat(TEX.fabric(64, 256, tint=(0.28, 0.32, 0.36)), spec=0.22, shin=22, wrap=0.45, rim=0.55)


def _norm(v):
    v = np.asarray(v, F)
    return v / (np.linalg.norm(v) + 1e-9)


def align_y(direction, ref=(0.0, 0.0, 1.0)):
    """Rotation matrix that maps local +Y onto `direction`."""
    d = _norm(direction)
    r = _norm(ref)
    if abs(float(np.dot(d, r))) > 0.98:
        r = np.array([1.0, 0, 0], F)
    x = _norm(np.cross(r, d))
    z = np.cross(x, d)
    m = np.eye(4, dtype=F)
    m[:3, 0], m[:3, 1], m[:3, 2] = x, d, z
    return m


def align_z(direction, ref=(0.0, 1.0, 0.0)):
    """Rotation matrix that maps local +Z onto `direction`."""
    d = _norm(direction)
    r = _norm(ref)
    if abs(float(np.dot(d, r))) > 0.98:
        r = np.array([1.0, 0, 0], F)
    x = _norm(np.cross(r, d))
    y = np.cross(d, x)
    m = np.eye(4, dtype=F)
    m[:3, 0], m[:3, 1], m[:3, 2] = x, y, d
    return m


def _fist_meshes():
    """Fist with the knuckles along +Z, wrist at the origin."""
    parts = []
    parts.append((sphere(0.070, 22, 16, squash=(1.0, 1.02, 0.95)), M_GLOVE, T(0, 0, 0.030)))
    for i in range(4):
        x = -0.042 + i * 0.028
        parts.append((sphere(0.023, 14, 10, squash=(1.0, 1.05, 0.9)), M_GLOVE2,
                      T(x, 0.024 - abs(i - 1.5) * 0.005, 0.085)))
    for i in range(4):
        x = -0.042 + i * 0.028
        parts.append((box(0.025, 0.042, 0.048, tile=0.2), M_GLOVE2, T(x, -0.040, 0.050)))
    parts.append((cylinder(0.023, 0.020, 0.068, 12, tile=0.2), M_GLOVE,
                  np.matmul(np.matmul(T(0.050, -0.012, 0.038), Rz(-1.0)), Rx(np.pi / 2))))
    return parts


FIST = _fist_meshes()


def items(cam_mat, wrist, shoulder=(0.30, -0.62, 0.02), aim=None, scale=1.0):
    """Build the arm: sleeve from shoulder to wrist + fist aimed along `aim`."""
    wrist = np.asarray(wrist, F)
    shoulder = np.asarray(shoulder, F)
    d = wrist - shoulder
    length = float(np.linalg.norm(d))
    out = []
    # sleeve: a tapered cylinder from the shoulder to the wrist
    base = np.matmul(T(*shoulder), align_y(d))
    out.append(Item(cylinder(0.062, 0.050, length * 0.92, 16, tile=0.35), base, M_SLEEVE))
    # cuff
    cuff = np.matmul(T(*(wrist - _norm(d) * 0.055)), align_y(d))
    out.append(Item(cylinder(0.058, 0.056, 0.055, 16, tile=0.3), cuff, M_CUFF))
    # fist
    aim = _norm(d) if aim is None else _norm(aim)
    fb = np.matmul(T(*wrist), align_z(aim))
    if scale != 1.0:
        s = np.eye(4, dtype=F)
        s[0, 0] = s[1, 1] = s[2, 2] = scale
        fb = np.matmul(fb, s)
    for mesh, mat, m in FIST:
        out.append(Item(mesh, np.matmul(np.matmul(cam_mat, fb), m), mat))
    # the sleeve parts are already in camera space; push them through the camera
    for i in range(2):
        out[i] = Item(out[i].mesh, np.matmul(cam_mat, out[i].model), out[i].mat)
    return out
