"""Процедурная арена «Null Zone»: небо, дальние осколки, сетка и пол.

Все спрайты рисуются кодом (PIL + numpy). Размер сцены 640x240 при
localcoord 320x240 — то есть с запасом под камеру.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .render import COLORS

W = 640
H = 240
HORIZON = 176          # zoffset арены: линия пола


def _vgrad(w: int, h: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        t = y / max(1, h - 1)
        arr[y, :] = [int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)]
    return Image.fromarray(arr, "RGB").convert("RGBA")


def sky() -> Image.Image:
    """Небо: холодный градиент, звёзды, тонкие сканлайны."""
    img = _vgrad(W, H, (6, 8, 16), (22, 30, 48))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(2026)
    for _ in range(140):
        x = int(rng.integers(0, W))
        y = int(rng.integers(0, HORIZON))
        bright = int(rng.integers(70, 200))
        d.point((x, y), fill=(bright, bright, min(255, bright + 40), 255))
    # Далёкое свечение у горизонта.
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W * 0.2, HORIZON - 90, W * 0.8, HORIZON + 40], fill=(10, 90, 96))
    glow = glow.filter(ImageFilter.GaussianBlur(38))
    base = np.asarray(img.convert("RGB")).astype(np.int16) + np.asarray(glow).astype(np.int16)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return img


def far_shards() -> Image.Image:
    """Дальний план: парящие обломки и тонкие мачты."""
    img = Image.new("RGBA", (W, HORIZON), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(7)
    for _ in range(26):
        x = int(rng.integers(-40, W + 40))
        y = int(rng.integers(40, HORIZON - 10))
        w = int(rng.integers(10, 46))
        h = int(rng.integers(6, 18))
        shade = int(rng.integers(24, 46))
        d.polygon(
            [(x, y), (x + w, y - h // 2), (x + w + 6, y + h // 3), (x + 4, y + h)],
            fill=(shade, shade + 6, shade + 16, 235),
        )
    for i in range(9):
        x = 40 + i * 70
        d.line([(x, HORIZON), (x + 4, HORIZON - 60 - (i % 3) * 18)], fill=(30, 40, 56, 220), width=2)
    return img


def mid_grid() -> Image.Image:
    """Средний план: перспективная сетка, уходящая к горизонту."""
    img = Image.new("RGBA", (W, 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W / 2
    for i in range(-14, 15):
        x_bottom = cx + i * 46
        d.line([(cx + i * 6, 0), (x_bottom, 90)], fill=(20, 76, 76, 55), width=1)
    for k in range(1, 9):
        y = int(90 * (k / 9) ** 1.7)
        d.line([(0, y), (W, y)], fill=(20, 76, 76, 45), width=1)
    return img


def floor() -> Image.Image:
    """Пол: тёмное зеркало с циановой сеткой и бликом."""
    h = H - HORIZON
    img = _vgrad(W, h, (14, 18, 26), (7, 9, 14))
    d = ImageDraw.Draw(img)
    # Перспективные линии.
    cx = W / 2
    for i in range(-16, 17):
        x_bottom = cx + i * 40
        d.line([(cx + i * 4, 0), (x_bottom, h)], fill=(18, 66, 66, 80), width=1)
    for k in range(1, 10):
        y = int(h * (k / 10) ** 1.45)
        d.line([(0, y), (W, y)], fill=(18, 66, 66, 70), width=1)
    # Световая полоса у горизонта.
    d.rectangle([0, 0, W, 2], fill=(70, 210, 198, 220))
    d.rectangle([0, 2, W, 5], fill=(30, 90, 96, 90))
    # Отражение «глаза» сцены.
    glow = Image.new("RGB", (W, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W * 0.28, -30, W * 0.72, 44], fill=(0, 60, 62))
    glow = glow.filter(ImageFilter.GaussianBlur(26))
    base = np.asarray(img.convert("RGB")).astype(np.int16) + np.asarray(glow).astype(np.int16)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return img


def foreground_vignette() -> Image.Image:
    """Лёгкая виньетка по краям, чтобы персонаж читался."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    xs = np.linspace(-1, 1, W)[None, :]
    ys = np.linspace(-1, 1, H)[:, None]
    d = np.sqrt(xs ** 2 * 0.7 + ys ** 2 * 1.2)
    alpha = np.clip((d - 0.75) * 180, 0, 70).astype(np.uint8)
    arr[:, :, 0] = 4
    arr[:, :, 1] = 6
    arr[:, :, 2] = 12
    arr[:, :, 3] = alpha
    return Image.fromarray(arr, "RGBA")


def build_stage_sprites() -> list[tuple[int, int, Image.Image, tuple[int, int]]]:
    """(group, number, картинка, ось) для stage-архива."""
    return [
        (0, 0, sky(), (0, 0)),
        (1, 0, far_shards(), (0, 0)),
        (2, 0, mid_grid(), (0, 0)),
        (3, 0, floor(), (0, 0)),
        (4, 0, foreground_vignette(), (0, 0)),
        # Превью для меню выбора стадии: официальный screenpack берёт
        # именно 9000,1 (240x100, ось 0,0).
        (9000, 1, portrait(), (0, 0)),
    ]


def portrait() -> Image.Image:
    """Спрайт 9000,1 — превью арены для меню выбора стадии.

    Официальный screenpack Ikemen GO ждёт здесь картинку 240x100 с осью 0,0
    (`[Select Stage]`/`stage.portrait.spr = 9000,1`). Без этого спрайта меню
    показывает заглушку, и стадию невозможно опознать до боя.
    """
    scene = sky()
    for layer in (far_shards(), mid_grid(), floor(), foreground_vignette()):
        scene.alpha_composite(layer, (0, 0))
    thumb = scene.resize((240, 90), Image.LANCZOS)
    img = Image.new("RGBA", (240, 100), (4, 6, 12, 255))
    img.alpha_composite(thumb, (0, 5))
    d = ImageDraw.Draw(img)
    # Тонкая рамка в цвет арены, чтобы превью читалось на любом фоне меню.
    d.rectangle([0, 0, 239, 99], outline=(58, 244, 228, 110))
    d.line([(0, 4), (239, 4)], fill=(58, 244, 228, 40))
    return img
