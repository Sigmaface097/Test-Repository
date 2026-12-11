"""Procedural sky: gradient, sun, clouds, horizon haze - computed per pixel."""
import numpy as np

from . import tex as T
from .core import F

_fbm_cache = {}


def _clouds(res=512, seed=3):
    key = (res, seed)
    if key not in _fbm_cache:
        n = T.fbm(res, res, 5, 90, seed)
        n2 = T.fbm(res, res, 4, 30, seed + 4)
        _fbm_cache[key] = np.clip(n * 0.75 + n2 * 0.45 - 0.28, 0, 1).astype(F)
    return _fbm_cache[key]


def render(cam, w, h, L, zeniths=(0.10, 0.22, 0.42), horizon=(0.62, 0.66, 0.70),
           sun_dir=(0.4, 0.8, 0.45), sun_col=(1.0, 0.88, 0.66), sun_gain=6.0,
           cloud_col=(0.80, 0.80, 0.82), cloud_cov=0.55, seed=3, night=0.0):
    fov = np.radians(cam.fov)
    fx = (w * 0.5) / np.tan(fov * 0.5)
    cp, sp = np.cos(cam.pitch), np.sin(cam.pitch)
    fwd = np.array([np.cos(cam.yaw) * cp, sp, np.sin(cam.yaw) * cp], F)
    fwd /= np.linalg.norm(fwd) + 1e-9
    right = np.cross(fwd, np.array([0, 1, 0], F))
    right /= np.linalg.norm(right) + 1e-9
    up = np.cross(right, fwd)
    if cam.roll:
        c, s = np.cos(cam.roll), np.sin(cam.roll)
        right, up = right * c + up * s, -right * s + up * c

    X = ((np.arange(w, dtype=F) + 0.5) - w / 2)[None, :] / fx
    Y = -((np.arange(h, dtype=F) + 0.5) - h / 2)[:, None] / fx
    d = (fwd[None, None, :] + right[None, None, :] * X[..., None]
         + up[None, None, :] * Y[..., None])
    d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-9

    dy = np.clip(d[..., 1], -1, 1)
    t = np.clip(dy, 0, 1)[..., None] ** 0.55
    zen = np.asarray(zeniths, F)
    hor = np.asarray(horizon, F)
    img = hor[None, None, :] * (1 - t) + zen[None, None, :] * t
    if night:
        img *= (1.0 - night * 0.85)

    sd = np.asarray(sun_dir, F)
    sd = sd / np.linalg.norm(sd)
    s = np.clip(np.einsum("ijk,k->ij", d, sd), -1, 1)
    glow = np.clip(s, 0, 1) ** 12 * 0.55 + np.clip(s, 0, 1) ** 120 * 0.9
    disc = (s > 0.9993).astype(F)
    sunc = np.asarray(sun_col, F)
    img += (glow * sun_gain * 0.25)[..., None] * sunc[None, None, :]
    img += (disc * sun_gain)[..., None] * sunc[None, None, :]

    # clouds on a plane above the camera
    cloud = _clouds(512, seed)
    ch, cw = cloud.shape
    inv = 1.0 / np.maximum(dy, 0.035)
    cu = np.mod(d[..., 0] * inv * 0.10 + 0.31, 1.0)
    cv = np.mod(d[..., 2] * inv * 0.10 + 0.17, 1.0)
    u = (cu * (cw - 1)).astype(np.int32)
    v = (cv * (ch - 1)).astype(np.int32)
    c = cloud[v, u]
    mask = np.clip((c - (1.0 - cloud_cov)) * 2.6, 0, 1) * np.clip((dy - 0.02) * 6, 0, 1)
    cc = np.asarray(cloud_col, F)
    lit = cc[None, None, :] * (0.75 + 0.5 * np.clip(s, 0, 1)[..., None])
    img = img * (1 - mask[..., None] * 0.9) + lit * (mask[..., None] * 0.9)

    # horizon haze so buildings melt into the sky
    haze = np.clip(1.0 - np.abs(dy) * 7.0, 0, 1)[..., None] ** 1.5
    img = img * (1 - haze * 0.55) + np.asarray(L.fog, F)[None, None, :] * (haze * 0.55)
    return img.astype(F)
