"""Post processing: bloom, filmic tonemap, grade, lens dirt, grain, HUD."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

F = np.float32
_cache = {}


def tonemap(x, exposure=1.0, contrast=1.0, sat=1.0, lift=0.0):
    x = np.clip(x * exposure + lift, 0, None)
    # ACES-ish approximation
    y = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    y = np.clip(y, 0, 1)
    # contrast around 0.5 pivot
    y = np.clip((y - 0.5) * contrast + 0.5, 0, 1)
    # saturation
    lum = (y[..., 0:1] * 0.2126 + y[..., 1:2] * 0.7152 + y[..., 2:3] * 0.0722)
    return np.clip(lum + (y - lum) * sat, 0, 1)


def _pil(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))


def bloom(img, threshold=0.72, strength=0.45, radius=9):
    key = ("bloommask", img.shape)
    small = _pil(np.clip(img - threshold, 0, None) * 3.0).resize(
        (img.shape[1] // 4, img.shape[0] // 4), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(radius / 4))
    up = np.asarray(small.resize((img.shape[1], img.shape[0]), Image.BILINEAR), F) / 255.0
    up2 = np.asarray(_pil(up).filter(ImageFilter.GaussianBlur(radius)),
                     F) / 255.0
    return img + max(strength, 0.0) * (up * 0.6 + up2 * 0.4)


def vignette_mask(h, w, power=2.4, amount=0.55):
    key = ("vig", h, w, power)
    if key in _cache:
        return _cache[key]
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    nx = (xx - w / 2) / (w / 2)
    ny = (yy - h / 2) / (h / 2)
    r = np.sqrt(nx ** 2 + ny ** 2) / 1.4142
    m = 1.0 - amount * np.clip(r, 0, 1) ** power
    _cache[key] = m[..., None].astype(F)
    return _cache[key]


def chroma(img, amount=0.0015):
    h, w = img.shape[:2]
    out = img.copy()
    for ch, s in ((0, 1 + amount), (2, 1 - amount)):
        if abs(s - 1) < 1e-6:
            continue
        pl = _pil(img[..., ch])
        nw, nh = int(w * s), int(h * s)
        pl = pl.resize((nw, nh), Image.BILINEAR)
        left, top = (nw - w) // 2, (nh - h) // 2
        out[..., ch] = np.asarray(pl.crop((left, top, left + w, top + h)), F) / 255.0
    return out


def film_grain(h, w, seed):
    key = ("grain", h, w, seed)
    if key in _cache:
        return _cache[key]
    rng = np.random.default_rng(seed)
    g = rng.normal(0, 1, (h, w)).astype(F)
    g = np.asarray(_pil(g * 0.5 + 0.5).filter(ImageFilter.GaussianBlur(0.6)), F) / 255.0 - 0.5
    _cache[key] = g[..., None].astype(F)
    return _cache[key]


def _font(size):
    key = ("font", size)
    if key in _cache:
        return _cache[key]
    try:
        f = ImageFont.load_default(size=size)
    except Exception:
        f = ImageFont.load_default()
    _cache[key] = f
    return f


def overlay(img, hud, titles=()):
    """img float HxWx3 -> PIL, draw HUD/text, back to float."""
    pl = _pil(img)
    d = ImageDraw.Draw(pl)
    if hud:
        hud(d, pl)
    for t in titles:
        d.text((t["x"], t["y"]), t["text"], fill=t.get("fill", (255, 255, 255)),
               font=_font(t.get("size", 24)), anchor=t.get("anchor", "la"),
               stroke_width=t.get("stroke", 0), stroke_fill=t.get("stroke_fill", (0, 0, 0)))
    return np.asarray(pl, F) / 255.0


def camera_shake_px(cam, t, amp=1.0):
    return 0.0
