"""Процедурные эффекты: кольцо удара, «Копьё Пустоты», вспышка.

Все спрайты рисуются кодом, без внешних картинок. Координаты — в пикселях
спрайта, точка привязки в центре (или в центре копья для снаряда).
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter

from .render import COLORS

CYAN = COLORS["cyan"]
WHITE = COLORS["white"]
VIOLET = COLORS["violet"]


def _canvas(w: int, h: int) -> Image.Image:
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def _glow(img: Image.Image, radius: float = 2.0) -> Image.Image:
    alpha = img.split()[3]
    blurred = alpha.filter(ImageFilter.GaussianBlur(radius))
    out = img.copy()
    out.putalpha(blurred.point(lambda v: min(255, int(v * 1.35))))
    return Image.alpha_composite(out, img)


def impact_ring(frames: int = 4, size: int = 72) -> list[Image.Image]:
    """Расходящееся кольцо попадания."""
    result = []
    cx = cy = size / 2
    for i in range(frames):
        img = _canvas(size, size)
        d = ImageDraw.Draw(img)
        t = i / max(1, frames - 1)
        radius = 6 + t * (size / 2 - 10)
        alpha = int(255 * (1.0 - t * 0.85))
        width = max(1, int(3 * (1.0 - t)))
        d.ellipse(
            [cx - radius, cy - radius * 0.75, cx + radius, cy + radius * 0.75],
            outline=(*CYAN, alpha),
            width=width,
        )
        # Внутренние лучи-осколки.
        for k in range(6):
            ang = math.radians(k * 60 + t * 40)
            r1 = radius * 0.35
            r2 = radius * 0.85
            d.line(
                [cx + math.cos(ang) * r1, cy + math.sin(ang) * r1 * 0.75,
                 cx + math.cos(ang) * r2, cy + math.sin(ang) * r2 * 0.75],
                fill=(*WHITE, int(alpha * 0.8)),
            )
        result.append(_glow(img))
    return result


def guard_spark(frames: int = 3, size: int = 56) -> list[Image.Image]:
    """Вспышка блока — фиолетовые дуги."""
    result = []
    cx = cy = size / 2
    for i in range(frames):
        img = _canvas(size, size)
        d = ImageDraw.Draw(img)
        t = i / max(1, frames - 1)
        radius = 8 + t * 18
        alpha = int(255 * (1.0 - t * 0.8))
        for k in range(4):
            ang0 = -50 + k * 30 + t * 20
            d.arc([cx - radius, cy - radius, cx + radius, cy + radius],
                  start=ang0, end=ang0 + 22, fill=(*VIOLET, alpha), width=2)
        result.append(_glow(img))
    return result


def void_lance(frames: int = 3, w: int = 72, h: int = 28) -> list[Image.Image]:
    """Снаряд: вытянутый клинок с ядром и осколками."""
    result = []
    cy = h / 2
    for i in range(frames):
        img = _canvas(w, h)
        d = ImageDraw.Draw(img)
        pulse = 1.0 + 0.08 * math.sin(i / max(1, frames) * math.tau)
        nose = w - 6
        tail = 6
        half = 5 * pulse
        d.polygon(
            [(nose, cy), (nose - 16, cy - half), (tail + 10, cy - half * 0.6),
             (tail, cy), (tail + 10, cy + half * 0.6), (nose - 16, cy + half)],
            fill=(*CYAN, 235),
        )
        d.polygon(
            [(nose - 4, cy), (nose - 14, cy - half * 0.45), (tail + 14, cy),
             (nose - 14, cy + half * 0.45)],
            fill=(*WHITE, 255),
        )
        for k in range(3):
            x = tail + 4 + k * 9 + (i * 2) % 5
            d.polygon([(x, cy - 9 - k * 2), (x + 4, cy - 5 - k * 2), (x - 1, cy - 4 - k * 2)],
                      fill=(*VIOLET, 190))
        result.append(_glow(img))
    return result


def void_burst(frames: int = 4, size: int = 96) -> list[Image.Image]:
    """Взрыв снаряда: шипы + кольцо."""
    result = []
    cx = cy = size / 2
    for i in range(frames):
        img = _canvas(size, size)
        d = ImageDraw.Draw(img)
        t = i / max(1, frames - 1)
        alpha = int(255 * (1.0 - t * 0.9))
        inner = 6 + t * 22
        outer = 14 + t * 34
        for k in range(8):
            ang = math.radians(k * 45 + t * 25)
            d.polygon(
                [
                    (cx + math.cos(ang) * outer, cy + math.sin(ang) * outer),
                    (cx + math.cos(ang + 0.22) * inner, cy + math.sin(ang + 0.22) * inner),
                    (cx + math.cos(ang - 0.22) * inner, cy + math.sin(ang - 0.22) * inner),
                ],
                fill=(*CYAN, alpha),
            )
        d.ellipse([cx - inner * 0.7, cy - inner * 0.7, cx + inner * 0.7, cy + inner * 0.7],
                  fill=(*WHITE, alpha))
        result.append(_glow(img, 2.5))
    return result


def aura_ring(frames: int = 4, size: int = 128) -> list[Image.Image]:
    """Аура супера — вертикальное кольцо вокруг персонажа."""
    result = []
    cx = size / 2
    cy = size * 0.62
    for i in range(frames):
        img = _canvas(size, size)
        d = ImageDraw.Draw(img)
        t = i / max(1, frames - 1)
        for k in range(3):
            radius = 18 + k * 9 + t * 12
            alpha = int(200 * (1.0 - t * 0.7) * (1.0 - k * 0.25))
            d.ellipse([cx - radius, cy - radius * 1.5, cx + radius, cy + radius * 1.5],
                      outline=(*(CYAN if k % 2 == 0 else VIOLET), alpha), width=2)
        result.append(_glow(img, 2.2))
    return result


def build_effects() -> dict[int, list[Image.Image]]:
    """Анимации эффектов: номер анимации -> кадры (нужны только для Explod/Projectile)."""
    return {
        7000: impact_ring(),
        7001: guard_spark(),
        7100: void_lance(),
        7101: void_burst(),
        7200: aura_ring(),
    }
