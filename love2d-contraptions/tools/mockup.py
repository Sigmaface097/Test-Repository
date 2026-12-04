#!/usr/bin/env python3
"""Эскиз экрана сборки (не скриншот: LÖVE в песочнице не запускается).

Рисует то же, что love2d-код: небо, холмы, сетку, детали, палитру.
Запуск: python3 tools/mockup.py  ->  preview.png
"""
from __future__ import annotations

import math
import pathlib

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
CELL_UI = 56
COLS, ROWS = 9, 7

SKY_TOP = (13, 18, 41)
SKY_BOT = (51, 31, 77)
INK = (10, 13, 23)
PANEL = (28, 33, 51)
PANEL_HI = (46, 54, 82)
CYAN = (33, 211, 238)
MAGENTA = (227, 59, 161)
LIME = (158, 242, 89)
WOOD = (184, 130, 71)
WOOD_DARK = (128, 84, 43)
METAL = (140, 153, 173)
METAL_DARK = (77, 87, 107)
GLASS = (166, 235, 250)
BALLOON = (242, 89, 107)
DIRT = (61, 51, 41)
GRASS = (87, 158, 71)
WHITE = (255, 255, 255)


def height_at(x: float) -> float:
    if x < 780:
        return 470
    t = (x - 780) / 950
    h = 470 - 125 * math.sin(t * 1.7) + 55 * math.sin(t * 0.6 + 1.2) - 30 * math.sin(t * 2.9)
    return max(240, min(470, h))


def font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default(size=size)


def rounded(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def draw_frame(d, cx, cy, s):
    h = s * 0.92
    rounded(d, (cx - h / 2, cy - h / 2, cx + h / 2, cy + h / 2), 8, fill=WOOD, outline=WOOD_DARK, width=3)
    for k in (-0.28, 0.06):
        y = cy + h * k
        d.line((cx - h * 0.34, y, cx + h * 0.34, y), fill=WOOD_DARK, width=2)


def draw_wheel(d, cx, cy, r, motor=False):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=METAL_DARK)
    d.ellipse((cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72), fill=MAGENTA if motor else METAL)
    for i in range(4):
        a = i * math.pi / 2
        d.line((cx + math.cos(a) * r * 0.18, cy + math.sin(a) * r * 0.18,
                cx + math.cos(a) * r * 0.6, cy + math.sin(a) * r * 0.6), fill=METAL_DARK, width=3)
    d.ellipse((cx - r * 0.16, cy - r * 0.16, cx + r * 0.16, cy + r * 0.16), fill=INK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=2)


def draw_seat(d, cx, cy, s):
    h = s * 0.92
    rounded(d, (cx - h / 2, cy - h / 2, cx + h / 2, cy + h / 2), 12, fill=CYAN, outline=INK, width=3)
    for dx in (-0.16, 0.16):
        d.ellipse((cx + h * dx - h * 0.13, cy - h * 0.08 - h * 0.13,
                   cx + h * dx + h * 0.13, cy - h * 0.08 + h * 0.13), fill=WHITE)
        d.ellipse((cx + h * (dx + 0.02) - h * 0.06, cy - h * 0.06 - h * 0.06,
                   cx + h * (dx + 0.02) + h * 0.06, cy - h * 0.06 + h * 0.06), fill=INK)


def draw_balloon(d, cx, cy, s):
    r = s * 0.42
    top = cy - s * 0.75
    d.line((cx, cy - s * 0.2, cx, top + r * 0.9), fill=INK, width=2)
    d.ellipse((cx - r, top - r, cx + r, top + r), fill=BALLOON, outline=INK, width=2)
    d.ellipse((cx - r * 0.55, top - r * 0.6, cx - r * 0.05, top - r * 0.1), fill=(255, 220, 220))


def draw_part(d, kind, cx, cy, s):
    if kind == "frame":
        draw_frame(d, cx, cy, s)
    elif kind == "seat":
        draw_seat(d, cx, cy, s)
    elif kind == "balloon":
        draw_balloon(d, cx, cy, s)
    elif kind == "wheel":
        draw_wheel(d, cx, cy, s * 0.42, motor=False)
    elif kind == "motor":
        draw_wheel(d, cx, cy, s * 0.42, motor=True)


def main() -> None:
    img = Image.new("RGB", (W, H), SKY_TOP)
    d = ImageDraw.Draw(img)

    for y in range(H):
        t = y / H
        d.line((0, y, W, y), fill=tuple(int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * t) for i in range(3)))
    for i in range(1, 61):
        sx, sy = int((i * 137.5) % W), int((i * 71.3) % (H * 0.6))
        r = 2 if i % 3 == 0 else 1
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(120, 130, 170))

    # рельеф (камера сборки: смещение 90 по Y)
    for x in range(-40, W + 40, 30):
        top = height_at(x) - 90
        d.rectangle((x, top, x + 30, top + 12), fill=GRASS)
        d.rectangle((x, top + 10, x + 30, H), fill=DIRT)

    # финишный флаг (справа за экраном, для вида добавим маркер)
    d.text((24, H - 150), "финиш — через 4200 px по миру", font=font(14), fill=(150, 160, 190))

    # сетка сборки
    gw, gh = COLS * CELL_UI, ROWS * CELL_UI
    gx, gy = (W - gw) // 2, 160
    rounded(d, (gx - 10, gy - 10, gx + gw + 10, gy + gh + 10), 14, fill=(24, 28, 44, 255))
    for c in range(COLS):
        for r in range(ROWS):
            x, y = gx + c * CELL_UI, gy + r * CELL_UI
            rounded(d, (x + 2, y + 2, x + CELL_UI - 2, y + CELL_UI - 2), 8, fill=PANEL_HI)

    starter = [(4, 4, "seat"), (4, 5, "frame"), (3, 5, "wheel"), (5, 5, "motor")]
    # доп. детали для красоты эскиза
    starter += [(2, 5, "wheel"), (5, 4, "balloon")]
    for c, r, t in starter:
        cx = gx + (c - 1) * CELL_UI + CELL_UI // 2
        cy = gy + (r - 1) * CELL_UI + CELL_UI // 2
        draw_part(d, t, cx, cy, CELL_UI)

    # палитра
    d.rectangle((0, H - 114, W, H), fill=PANEL)
    items = [("frame", "Рама"), ("wheel", "Колесо"), ("motor", "Мотор"),
             ("balloon", "Шар"), ("seat", "Кабина")]
    size, gap = 78, 12
    total = len(items) * size + (len(items) - 1) * gap
    x = (W - total) // 2
    for i, (kind, label) in enumerate(items):
        y = H - 102
        selected = kind == "frame"
        rounded(d, (x, y, x + size, y + size), 12,
                fill=PANEL_HI if selected else INK,
                outline=CYAN if selected else PANEL_HI, width=3 if selected else 1)
        icon_y = y + size // 2 - 6 + (14 if kind == "balloon" else 0)
        draw_part(d, kind, x + size // 2, icon_y, 46)
        tw = d.textlength(label, font=font(13))
        d.text((x + (size - tw) / 2, y + size - 22), label, font=font(13),
               fill=WHITE if selected else METAL)
        x += size + gap

    # кнопки
    rounded(d, (W - 236, 26, W - 30, 82), 12, fill=PANEL_HI, outline=CYAN, width=2)
    d.text((W - 206, 42), "ПОЕХАЛИ!", font=font(22), fill=WHITE)
    rounded(d, (26, 26, 176, 70), 10, fill=PANEL, outline=CYAN, width=2)
    d.text((58, 38), "Очистить", font=font(16), fill=WHITE)
    rounded(d, (26, 80, 176, 124), 10, fill=PANEL, outline=CYAN, width=2)
    d.text((70, 92), "Заново", font=font(16), fill=WHITE)
    d.text((200, 32), "Собери машину на сетке и жми «Поехали!»", font=font(16), fill=(190, 200, 220))
    d.text((200, 56), "ЛКМ — поставить, ПКМ — убрать", font=font(16), fill=(150, 160, 190))

    d.text((24, 12), "VANTA Contraptions — эскиз экрана сборки", font=font(14), fill=(140, 150, 180))

    out = pathlib.Path(__file__).resolve().parent.parent / "preview.png"
    img.save(out)
    print(f"эскиз: {out}")


if __name__ == "__main__":
    main()
