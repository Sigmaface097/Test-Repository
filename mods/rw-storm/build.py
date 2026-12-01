#!/usr/bin/env python3
"""Генератор мода «ГРОЗА-7» для Rusted Warfare — версия 2.

Всё содержимое мода создаётся кодом: спрайты (PNG), звуки (WAV) и описание
юнита (.ini). Ручных файлов нет.

    pip install -r requirements.txt
    python mods/rw-storm/build.py
    python tools/rw_lint.py mods/rw-storm
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
UNIT_DIR = ROOT / "units" / "storm"

SS = 4                        # суперсэмплинг рисования
FRAME = 160                   # кадр корпуса, пикселей
FOOT = 64                     # спрайт ступни
SHIN = 24                     # ширина спрайта голени
POD = 64                      # спрайт лазерной турели
SR = 44100                    # частота дискретизации звука

# ----------------------------------------------------------------- палитра

INK = (14, 18, 25)
STEEL_DARK = (38, 45, 58)
STEEL = (74, 88, 108)
STEEL_MID = (96, 112, 134)
STEEL_LIGHT = (144, 160, 182)
PLATE = (58, 70, 88)
ACCENT = (232, 152, 40)
ACCENT_HOT = (255, 214, 140)
LASER = (96, 196, 255)
LASER_HOT = (196, 240, 255)
LASER_DEEP = (32, 96, 220)
BURN = (58, 44, 40)


# ------------------------------------------------------------------ график

def new_layer(size) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGBA", (size, size) if isinstance(size, int) else size, (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def composite(base: Image.Image, layer: Image.Image, blur: float = 0.0) -> Image.Image:
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    result = base.copy()
    result.alpha_composite(layer)
    return result


def downscale(image: Image.Image, width: int, height: int | None = None) -> Image.Image:
    return image.resize((width, height or width), Image.LANCZOS)


def glow(image: Image.Image, radius: float, strength: float) -> Image.Image:
    blurred = image.filter(ImageFilter.GaussianBlur(radius))
    alpha = blurred.split()[3].point(lambda value: int(value * strength))
    blurred.putalpha(alpha)
    result = Image.new("RGBA", image.size, (0, 0, 0, 0))
    result.alpha_composite(blurred)
    result.alpha_composite(image)
    return result


def gradient_poly(image: Image.Image, points, top, bottom) -> None:
    """Заливает полигон вертикальным градиентом: даёт объём без 3D."""
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    ys = [point[1] for point in points]
    y0, y1 = int(min(ys)), int(max(ys))
    gradient = Image.new("RGBA", image.size, (0, 0, 0, 0))
    pen = ImageDraw.Draw(gradient)
    for y in range(max(0, y0), min(image.height, y1) + 1):
        u = (y - y0) / max(1, y1 - y0)
        color = tuple(int(top[index] + (bottom[index] - top[index]) * u) for index in range(3))
        pen.line([(0, y), (image.width, y)], fill=color + (255,))
    image.paste(gradient, (0, 0), mask)
    ImageDraw.Draw(image).line([*points, points[0]], fill=INK, width=2)


def panel(draw: ImageDraw.ImageDraw, box, color, light=40, bevel=2) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=color, outline=INK, width=1)
    draw.line([(x0, y0), (x1, y0)], fill=tuple(min(255, c + light) for c in color), width=bevel)
    draw.line([(x0, y1), (x1, y1)], fill=tuple(max(0, c - light // 2) for c in color), width=bevel)


def poly(draw: ImageDraw.ImageDraw, points, color, width=1) -> None:
    draw.polygon(points, fill=color)
    draw.line([*points, points[0]], fill=INK, width=width, joint="curve")


def rivets(draw: ImageDraw.ImageDraw, positions, radius=2, color=STEEL_LIGHT) -> None:
    for x, y in positions:
        draw.ellipse([x - radius, y - radius, x + radius, y + radius], fill=color)


def hazard(draw: ImageDraw.ImageDraw, box, step, color=ACCENT) -> None:
    """Предупреждающая косая штриховка."""
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(28, 32, 40))
    x = x0 - (y1 - y0)
    while x < x1:
        draw.polygon([(x, y1), (x + step, y1), (x + step + (y1 - y0), y0), (x + (y1 - y0), y0)],
                     fill=color)
        x += step * 2


# ------------------------------------------------------------------ корпус

def draw_hull(frame: int, frames: int) -> Image.Image:
    """Корпус без ног: ноги в Rusted Warfare — отдельные процедурные спрайты."""
    size = FRAME * SS
    image, draw = new_layer(size)
    cx, cy = size // 2, size // 2
    pulse = 0.6 + 0.4 * math.sin(frame / max(1, frames) * math.tau)
    bob = int(round(2 * math.sin(frame / max(1, frames) * math.tau))) * SS

    cy += bob

    # --- нижняя рама и посадочные гнёзда ног
    panel(draw, [cx - 42 * SS, cy + 18 * SS, cx + 42 * SS, cy + 30 * SS], STEEL_DARK, light=22)
    for side in (-1, 1):
        for offset in (-22, 22):
            x = cx + side * 30 * SS + offset * SS // 2
            draw.ellipse([x - 6 * SS, cy + 20 * SS, x + 6 * SS, cy + 30 * SS],
                         fill=(24, 28, 36), outline=STEEL_MID, width=SS)

    # --- выхлопные блоки
    for side in (-1, 1):
        x = cx + side * 40 * SS
        panel(draw, [x - 8 * SS, cy - 24 * SS, x + 8 * SS, cy + 8 * SS], STEEL_DARK, light=26)
        for row in range(3):
            y = cy - 20 * SS + row * 9 * SS
            heat = int(120 + 110 * pulse * (1 - row * 0.25))
            draw.rectangle([x - 5 * SS, y, x + 5 * SS, y + 4 * SS],
                           fill=(min(255, heat), int(heat * 0.45), 40))

    # --- главный корпус
    body = [(cx - 44 * SS, cy - 16 * SS), (cx - 34 * SS, cy - 34 * SS),
            (cx - 12 * SS, cy - 40 * SS), (cx + 12 * SS, cy - 40 * SS),
            (cx + 34 * SS, cy - 34 * SS), (cx + 44 * SS, cy - 16 * SS),
            (cx + 38 * SS, cy + 20 * SS), (cx - 38 * SS, cy + 20 * SS)]
    gradient_poly(image, body, STEEL_LIGHT, STEEL_DARK)
    draw = ImageDraw.Draw(image)

    # бронеплиты сверху
    poly(draw, [(cx - 34 * SS, cy - 31 * SS), (cx - 10 * SS, cy - 37 * SS),
                (cx + 10 * SS, cy - 37 * SS), (cx + 34 * SS, cy - 31 * SS),
                (cx + 28 * SS, cy - 14 * SS), (cx - 28 * SS, cy - 14 * SS)], STEEL_MID)
    draw.line([(cx - 28 * SS, cy - 26 * SS), (cx + 28 * SS, cy - 26 * SS)],
              fill=STEEL_LIGHT, width=SS)

    # боковые юбки с рёбрами
    for side in (-1, 1):
        skirt = [(cx + side * 34 * SS, cy - 6 * SS), (cx + side * 46 * SS, cy - 2 * SS),
                 (cx + side * 44 * SS, cy + 18 * SS), (cx + side * 32 * SS, cy + 16 * SS)]
        gradient_poly(image, skirt, STEEL, STEEL_DARK)
        draw = ImageDraw.Draw(image)
        for rib in range(3):
            y = cy + (2 + rib * 5) * SS
            draw.line([(cx + side * 35 * SS, y), (cx + side * 44 * SS, y)], fill=INK, width=SS)

    # панельные швы и заклёпки
    for x in (-24, -8, 8, 24):
        draw.line([(cx + x * SS, cy - 12 * SS), (cx + x * SS, cy + 18 * SS)],
                  fill=INK, width=SS)
    rivets(draw, [(cx + x * SS, cy + y * SS) for x in (-30, -16, 16, 30) for y in (-8, 6, 16)],
           radius=2 * SS)

    # --- кабина и сенсор
    panel(draw, [cx - 18 * SS, cy - 36 * SS, cx + 18 * SS, cy - 22 * SS], (46, 58, 76), light=30)
    draw.line([(cx - 14 * SS, cy - 33 * SS), (cx + 14 * SS, cy - 33 * SS)], fill=ACCENT, width=2 * SS)
    draw.ellipse([cx - 5 * SS, cy - 31 * SS, cx + 5 * SS, cy - 25 * SS],
                 fill=(int(90 * pulse), int(180 * pulse), int(255 * pulse)))

    # --- люки на верхней палубе
    for offset in (-18, 18):
        panel(draw, [cx + (offset - 7) * SS, cy - 42 * SS, cx + (offset + 7) * SS, cy - 35 * SS],
              STEEL_DARK, light=24)
        draw.line([(cx + (offset - 5) * SS, cy - 38 * SS), (cx + (offset + 5) * SS, cy - 38 * SS)],
                  fill=STEEL_LIGHT, width=SS)

    # --- антенна и датчики
    draw.line([(cx + 30 * SS, cy - 34 * SS), (cx + 40 * SS, cy - 52 * SS)], fill=STEEL_LIGHT, width=SS)
    draw.ellipse([cx + 38 * SS, cy - 55 * SS, cx + 42 * SS, cy - 51 * SS], fill=ACCENT_HOT)

    # --- бортовые люки лазерных турелей (закрыты)
    for side in (-1, 1):
        x0 = cx + side * 26 * SS
        box = [min(x0, x0 + side * 18 * SS), cy - 8 * SS,
               max(x0, x0 + side * 18 * SS), cy + 8 * SS]
        panel(draw, box, PLATE, light=26)
        draw.line([(box[0] + 3 * SS, cy), (box[2] - 3 * SS, cy)], fill=INK, width=SS)
        rivets(draw, [(box[0] + 4 * SS, box[1] + 3 * SS), (box[2] - 4 * SS, box[3] - 3 * SS)],
               radius=2 * SS, color=ACCENT)

    # --- предупреждающая полоса на носу
    hazard(draw, [cx - 26 * SS, cy + 10 * SS, cx + 26 * SS, cy + 16 * SS], 6 * SS)

    # --- номер и эмблема
    draw.rectangle([cx - 12 * SS, cy - 6 * SS, cx - 2 * SS, cy + 4 * SS], fill=(30, 36, 46))
    draw.line([(cx - 10 * SS, cy + 2 * SS), (cx - 4 * SS, cy + 2 * SS)], fill=ACCENT, width=SS)

    image = downscale(image, FRAME)
    return glow(image, 2.0, 0.4)


def draw_foot() -> Image.Image:
    """Ступня: бронированная лапа с двумя когтями и гидроцилиндром."""
    size = FOOT * SS
    image, draw = new_layer(size)
    cx, cy = size // 2, size // 2

    # когти
    for side in (-1, 1):
        poly(draw, [(cx + side * 6 * SS, cy + 2 * SS), (cx + side * 24 * SS, cy + 6 * SS),
                    (cx + side * 26 * SS, cy + 14 * SS), (cx + side * 6 * SS, cy + 14 * SS)],
             STEEL_DARK)
        draw.line([(cx + side * 10 * SS, cy + 5 * SS), (cx + side * 24 * SS, cy + 8 * SS)],
                  fill=STEEL_LIGHT, width=SS)

    # корпус ступни
    body = [(cx - 14 * SS, cy - 10 * SS), (cx + 14 * SS, cy - 10 * SS),
            (cx + 18 * SS, cy + 2 * SS), (cx + 12 * SS, cy + 10 * SS),
            (cx - 12 * SS, cy + 10 * SS), (cx - 18 * SS, cy + 2 * SS)]
    gradient_poly(image, body, STEEL_MID, STEEL_DARK)
    draw = ImageDraw.Draw(image)

    # пятка и пальцы
    draw.rectangle([cx - 8 * SS, cy - 4 * SS, cx + 8 * SS, cy + 8 * SS], fill=STEEL, outline=INK)
    for offset in (-5, 5):
        draw.line([(cx + offset * SS, cy + 2 * SS), (cx + offset * SS, cy + 8 * SS)],
                  fill=INK, width=SS)

    # шарнир
    draw.ellipse([cx - 8 * SS, cy - 20 * SS, cx + 8 * SS, cy - 4 * SS],
                 fill=(30, 36, 46), outline=STEEL_LIGHT, width=SS)
    draw.ellipse([cx - 3 * SS, cy - 15 * SS, cx + 3 * SS, cy - 9 * SS], fill=ACCENT)
    rivets(draw, [(cx - 12 * SS, cy + 6 * SS), (cx + 12 * SS, cy + 6 * SS)], radius=SS, color=STEEL_LIGHT)
    return glow(downscale(image, FOOT), 1.4, 0.3)


def draw_shin(width: int = SHIN, height: int = 96) -> Image.Image:
    """Голень: поршень, растягивается движком между корпусом и ступнёй."""
    big = (width * SS, height * SS)
    image, draw = new_layer(big)
    w, h = big
    draw.rectangle([w * 0.28, h * 0.12, w * 0.72, h * 0.92], fill=STEEL, outline=INK)
    draw.rectangle([w * 0.42, h * 0.12, w * 0.58, h * 0.92], fill=STEEL_LIGHT)
    for row in range(4):
        y = h * 0.2 + row * h * 0.18
        draw.line([(w * 0.3, y), (w * 0.7, y)], fill=INK)
    draw.rectangle([w * 0.2, h * 0.06, w * 0.8, h * 0.2], fill=STEEL_DARK, outline=INK)
    draw.ellipse([w * 0.34, h * 0.0, w * 0.66, h * 0.24], fill=(28, 34, 44))
    return downscale(image, width, height)


# ------------------------------------------------------------ лазерные узлы

def draw_laser_pod() -> Image.Image:
    """Лазерная турель: ствол смотрит вверх (как у обычных башен)."""
    size = POD * SS
    image, draw = new_layer(size)
    cx = size // 2

    # излучатель
    draw.rectangle([cx - 5 * SS, 6 * SS, cx + 5 * SS, 34 * SS], fill=STEEL_DARK, outline=INK)
    for ring in range(3):
        y = 10 * SS + ring * 8 * SS
        draw.rectangle([cx - 8 * SS, y, cx + 8 * SS, y + 4 * SS], fill=STEEL, outline=INK)
    draw.ellipse([cx - 9 * SS, 2 * SS, cx + 9 * SS, 14 * SS], fill=LASER_DEEP)
    draw.ellipse([cx - 6 * SS, 4 * SS, cx + 6 * SS, 12 * SS], fill=LASER)
    draw.ellipse([cx - 3 * SS, 6 * SS, cx + 3 * SS, 10 * SS], fill=LASER_HOT)

    # корпус узла
    poly(draw, [(cx - 16 * SS, 34 * SS), (cx + 16 * SS, 34 * SS),
                (cx + 20 * SS, 46 * SS), (cx + 14 * SS, 60 * SS),
                (cx - 14 * SS, 60 * SS), (cx - 20 * SS, 46 * SS)], STEEL)
    panel(draw, [cx - 12 * SS, 38 * SS, cx + 12 * SS, 48 * SS], STEEL_MID, light=24)
    for side in (-1, 1):
        draw.ellipse([cx + side * 12 * SS - 4 * SS, 44 * SS,
                      cx + side * 12 * SS + 4 * SS, 52 * SS], fill=LASER_DEEP)
    rivets(draw, [(cx - 13 * SS, 55 * SS), (cx + 13 * SS, 55 * SS)], radius=2 * SS, color=ACCENT)
    return glow(downscale(image, POD), 2.4, 0.85)


def draw_hatch() -> Image.Image:
    """Крышка люка: при раскрытии поворачивается на петле."""
    size = 48 * SS
    image, draw = new_layer(size)
    panel(draw, [6 * SS, 18 * SS, 42 * SS, 30 * SS], PLATE, light=30)
    hazard(draw, [8 * SS, 20 * SS, 40 * SS, 28 * SS], 5 * SS)
    draw.ellipse([10 * SS, 22 * SS, 16 * SS, 26 * SS], fill=STEEL_LIGHT)
    return glow(downscale(image, 48), 1.2, 0.3)


# ----------------------------------------------------------------- эффекты

def fx_sheet(draw_frame, frames: int, size: int = FRAME, blur: float = 2.0, strength: float = 0.8):
    """Собирает горизонтальную ленту кадров эффекта."""
    def build() -> list[Image.Image]:
        return [glow(draw_frame(index, frames), blur, strength) for index in range(frames)]
    return build


def fx_laser_charge(frame: int, frames: int = 6) -> Image.Image:
    size = FRAME * SS
    image, draw = new_layer(size)
    cx = cy = size // 2
    progress = (frame + 1) / frames
    radius = (6 + 26 * progress) * SS
    layer, ldraw = new_layer(size)
    ldraw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                  fill=LASER_DEEP + (int(180 * progress),))
    ldraw.ellipse([cx - radius * 0.6, cy - radius * 0.6, cx + radius * 0.6, cy + radius * 0.6],
                  fill=LASER + (int(230 * progress),))
    ldraw.ellipse([cx - radius * 0.25, cy - radius * 0.25, cx + radius * 0.25, cy + radius * 0.25],
                  fill=LASER_HOT + (255,))
    image = composite(image, layer, blur=2.0)
    draw = ImageDraw.Draw(image)
    for index in range(3):
        ring = radius * (1.2 + index * 0.35) * (0.6 + progress)
        alpha = int(110 * progress * (1 - index * 0.3))
        draw.ellipse([cx - ring, cy - ring, cx + ring, cy + ring],
                     outline=LASER + (alpha,), width=2 * SS)
    return downscale(image, FRAME)


def fx_laser_muzzle(frame: int, frames: int = 5) -> Image.Image:
    size = FRAME * SS
    image, draw = new_layer(size)
    cx = cy = size // 2
    progress = frame / max(1, frames - 1)
    fade = max(0.0, 1 - progress)
    layer, ldraw = new_layer(size)
    radius = (10 + 30 * progress) * SS
    ldraw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                  fill=LASER + (int(220 * fade),))
    ldraw.ellipse([cx - radius * 0.5, cy - radius * 0.5, cx + radius * 0.5, cy + radius * 0.5],
                  fill=LASER_HOT + (int(255 * fade),))
    image = composite(image, layer, blur=2.6)
    draw = ImageDraw.Draw(image)
    for angle in range(0, 360, 30):
        rad = math.radians(angle)
        length = radius * (1.9 if angle % 90 == 0 else 1.25)
        draw.line([(cx, cy), (cx + math.cos(rad) * length, cy + math.sin(rad) * length)],
                  fill=LASER_HOT + (int(190 * fade),), width=2 * SS)
    return downscale(image, FRAME)


def fx_laser_impact(frame: int, frames: int = 8) -> Image.Image:
    size = FRAME * SS
    image = new_layer(size)[0]
    cx = cy = size // 2
    progress = frame / max(1, frames - 1)

    ring_radius = (10 + 40 * progress) * SS
    layer, ldraw = new_layer(size)
    ldraw.ellipse([cx - ring_radius, cy - ring_radius, cx + ring_radius, cy + ring_radius],
                  outline=LASER + (int(220 * (1 - progress)),), width=3 * SS)
    image = composite(image, layer, blur=1.5)

    core = (8 + 22 * max(0.0, 1 - progress * 1.6)) * SS
    if core > 2:
        blow, bdraw = new_layer(size)
        bdraw.ellipse([cx - core, cy - core, cx + core, cy + core],
                      fill=LASER_HOT + (int(240 * (1 - progress)),))
        bdraw.ellipse([cx - core * 0.55, cy - core * 0.55, cx + core * 0.55, cy + core * 0.55],
                      fill=(255, 255, 255, int(255 * (1 - progress))))
        image = composite(image, blow, blur=2.0)

    random.seed(77 + frame)
    sparks, sdraw = new_layer(size)
    for _ in range(16):
        angle = random.uniform(0, math.tau)
        distance = random.uniform(0.4, 1.3) * ring_radius
        x = cx + math.cos(angle) * distance
        y = cy + math.sin(angle) * distance
        sdraw.line([(cx + math.cos(angle) * ring_radius * 0.4,
                     cy + math.sin(angle) * ring_radius * 0.4), (x, y)],
                   fill=LASER + (int(230 * (1 - progress)),), width=SS)
    image = composite(image, sparks, blur=0.8)
    return downscale(image, FRAME)


def fx_spark(frame: int, frames: int = 4, color=ACCENT_HOT) -> Image.Image:
    size = FRAME * SS
    image = new_layer(size)[0]
    cx = cy = size // 2
    progress = frame / max(1, frames - 1)
    layer, ldraw = new_layer(size)
    random.seed(31 + frame)
    for _ in range(18):
        angle = random.uniform(0, math.tau)
        distance = random.uniform(6, 30) * SS * (0.4 + progress)
        ldraw.line([(cx, cy), (cx + math.cos(angle) * distance, cy + math.sin(angle) * distance)],
                   fill=color + (int(240 * (1 - progress)),), width=SS)
    image = composite(image, layer, blur=1.2)
    return downscale(image, FRAME)


def fx_cannon_flash(frame: int, frames: int = 5) -> Image.Image:
    size = FRAME * SS
    image = new_layer(size)[0]
    cx = cy = size // 2
    progress = frame / max(1, frames - 1)
    fade = max(0.0, 1 - progress)
    radius = (10 + 22 * progress) * SS
    layer, ldraw = new_layer(size)
    ldraw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                  fill=(255, int(210 - 40 * progress), int(120 * fade), int(230 * fade)))
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        length = radius * (1.6 if angle % 90 == 0 else 1.1)
        ldraw.line([(cx, cy), (cx + math.cos(rad) * length, cy + math.sin(rad) * length)],
                   fill=(255, 238, 190, int(200 * fade)), width=2 * SS)
    image = composite(image, layer, blur=2.0)
    return downscale(image, FRAME)


def fx_explosion(frame: int, frames: int = 8) -> Image.Image:
    size = FRAME * SS
    image = new_layer(size)[0]
    cx = cy = size // 2
    progress = frame / max(1, frames - 1)

    smoke, sdraw = new_layer(size)
    radius = (16 + 34 * progress) * SS
    sdraw.ellipse([cx - radius * 1.15, cy - radius * 1.15, cx + radius * 1.15, cy + radius * 1.15],
                  fill=(84, 70, 60, int(40 + 60 * progress)))
    image = composite(image, smoke, blur=8.0)

    outer = (12 + 34 * progress) * SS
    for factor, color in ((1.0, (236, 110, 44, int(200 * (1 - progress * 0.65)))),
                          (0.72, (255, 176, 78, int(230 * (1 - progress * 0.55)))),
                          (0.44, (255, 238, 186, int(250 * (1 - progress * 0.4)))),
                          (0.22, (255, 255, 245, int(255 * (1 - progress * 0.25))))):
        layer, ldraw = new_layer(size)
        ldraw.ellipse([cx - outer * factor, cy - outer * factor,
                       cx + outer * factor, cy + outer * factor],
                      fill=color[:3] + (max(0, color[3]),))
        image = composite(image, layer)
    draw = ImageDraw.Draw(image)

    if progress < 0.8:
        ring = outer * (1.05 + 0.5 * progress)
        draw.ellipse([cx - ring, cy - ring, cx + ring, cy + ring],
                     outline=(255, 226, 176, int(160 * (1 - progress))), width=2 * SS)

    random.seed(11 + frame)
    sparks, pdraw = new_layer(size)
    for _ in range(12):
        angle = random.uniform(0, math.tau)
        distance = outer * random.uniform(0.9, 1.7)
        x = cx + math.cos(angle) * distance
        y = cy + math.sin(angle) * distance
        pdraw.ellipse([x - 2 * SS, y - 2 * SS, x + 2 * SS, y + 2 * SS],
                      fill=(255, 214, 150, int(230 * (1 - progress))))
    image = composite(image, sparks, blur=1.0)
    return downscale(image, FRAME)


def fx_smoke(frame: int, frames: int = 6) -> Image.Image:
    size = FRAME * SS
    image = new_layer(size)[0]
    cx = cy = size // 2
    progress = frame / max(1, frames - 1)
    random.seed(21 + frame)
    layer, ldraw = new_layer(size)
    for _ in range(8):
        x = cx + random.randint(-16, 16) * SS
        y = cy + random.randint(-16, 16) * SS
        radius = (5 + 11 * progress) * SS
        ldraw.ellipse([x - radius, y - radius, x + radius, y + radius],
                      fill=(100, 96, 92, int(120 * (1 - progress))))
    image = composite(image, layer, blur=2.0)
    return downscale(image, FRAME)


def fx_dust(frame: int, frames: int = 5) -> Image.Image:
    size = FRAME * SS
    image, draw = new_layer(size)
    cx = cy = size // 2
    progress = frame / max(1, frames - 1)
    radius = (8 + 20 * progress) * SS
    draw.ellipse([cx - radius, cy - radius * 0.55, cx + radius, cy + radius * 0.55],
                 fill=(150, 132, 108, int(105 * (1 - progress))))
    return downscale(image, FRAME).filter(ImageFilter.GaussianBlur(2.2))


def sprite_orb(size: int, inner, outer, radius_ratio: float = 0.42) -> Image.Image:
    big = size * SS
    image, draw = new_layer(big)
    cx = cy = big // 2
    radius = big * radius_ratio
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=outer)
    draw.ellipse([cx - radius * 0.6, cy - radius * 0.6, cx + radius * 0.6, cy + radius * 0.6],
                 fill=inner)
    draw.ellipse([cx - radius * 0.28, cy - radius * 0.28, cx + radius * 0.28, cy + radius * 0.28],
                 fill=(255, 255, 255))
    return glow(downscale(image, size), 2.2, 1.0)


# ------------------------------------------------------------------- звук

def t_axis(seconds: float) -> np.ndarray:
    return np.arange(int(SR * seconds)) / SR


def adsr(seconds: float, attack: float = 0.004, decay: float = 0.4) -> np.ndarray:
    """Огибающая: линейная атака, экспоненциальный спад, мягкий хвост."""
    t = t_axis(seconds)
    attack_n = max(1, int(attack * SR))
    env = np.exp(-np.clip(t - attack, 0, None) / max(decay, 1e-4))
    env[:attack_n] *= np.linspace(0, 1, attack_n)
    return env


def mixdown(*signals: np.ndarray) -> np.ndarray:
    """Складывает сигналы разной длины, выравнивая по самому длинному."""
    length = max(len(signal) for signal in signals)
    out = np.zeros(length)
    for signal in signals:
        out[: len(signal)] += signal
    return out


def sweep(f0: float, f1: float, seconds: float, curve: float = 1.0, squareness: float = 0.0):
    t = t_axis(seconds)
    u = np.clip(t / seconds, 0, 1) ** curve
    freq = f0 * (f1 / f0) ** u
    phase = 2 * np.pi * np.cumsum(freq) / SR
    tone = np.sin(phase)
    if squareness:
        tone = (1 - squareness) * tone + squareness * np.tanh(6 * tone)
    return tone


def fm_tone(carrier: float, ratio: float, index: float, seconds: float):
    t = t_axis(seconds)
    modulator = np.sin(2 * np.pi * carrier * ratio * t) * index
    return np.sin(2 * np.pi * carrier * t + modulator)


def noise(seconds: float, seed: int = 0, pink: bool = False) -> np.ndarray:
    rng = np.random.default_rng(seed)
    data = rng.normal(0, 1, int(SR * seconds))
    if pink:
        data = np.cumsum(data)
        data -= np.linspace(data[0], data[-1], len(data))
        data /= np.max(np.abs(data)) + 1e-9
    return data


def one_pole_lowpass(signal: np.ndarray, cutoff: float) -> np.ndarray:
    """Однополюсный ФНЧ: устойчив всегда, без «взрыва» на низах."""
    cutoff = min(max(cutoff, 10.0), SR * 0.45)
    alpha = 1 - math.exp(-2 * math.pi * cutoff / SR)
    out = np.empty_like(signal)
    state = 0.0
    for index, value in enumerate(signal):
        state += alpha * (value - state)
        out[index] = state
    return out


def lowpass(signal: np.ndarray, cutoff: float) -> np.ndarray:
    return one_pole_lowpass(signal, cutoff)


def highpass(signal: np.ndarray, cutoff: float) -> np.ndarray:
    return signal - one_pole_lowpass(signal, cutoff)


def bandpass(signal: np.ndarray, low: float, high: float) -> np.ndarray:
    return lowpass(highpass(signal, low), high)


def shelf(signal: np.ndarray, cutoff: float, gain_db: float) -> np.ndarray:
    """Полка яркости: подмешивает верх через ФВЧ с нужным усилением."""
    gain = 10 ** (gain_db / 20) - 1
    return signal + gain * highpass(signal, cutoff)


def biquad(signal: np.ndarray, kind: str, freq: float, q: float = 0.707, gain_db: float = 0.0):
    """Оставлено для совместимости: тонкие обёртки над устойчивыми фильтрами."""
    if kind == "lowpass":
        return lowpass(signal, freq)
    if kind == "highpass":
        return highpass(signal, freq)
    if kind == "bandpass":
        return bandpass(signal, freq / max(q, 0.1), freq * max(q, 0.1))
    if kind == "peak":
        return shelf(signal, freq, gain_db)
    raise ValueError(kind)


def reverb(signal: np.ndarray, mix: float = 0.22, decay: float = 0.55, room: float = 0.032):
    """Дешёвый, но убедительный зал: четыре гребёнки + две всепропускающие."""
    dry = signal
    wet = np.zeros(len(signal) + int(SR * 0.4))
    padded = np.concatenate([signal, np.zeros(len(wet) - len(signal))])
    for index, delay in enumerate((room, room * 1.31, room * 1.53, room * 1.79)):
        length = int(delay * SR)
        buffer = np.zeros_like(padded)
        feedback = decay * (0.82 ** index)
        for sample in range(length, len(padded)):
            buffer[sample] = padded[sample] + feedback * buffer[sample - length]
        wet += buffer * (0.25 / (index + 1))
    for delay, gain in ((room * 0.7, 0.7), (room * 0.23, 0.7)):
        length = int(delay * SR)
        buffer = wet.copy()
        for sample in range(length, len(wet)):
            buffer[sample] = wet[sample] - gain * wet[sample - length] + gain * buffer[sample - length]
        wet = buffer
    wet = biquad(wet, "highpass", 160)
    wet *= mix / (np.max(np.abs(wet)) + 1e-9) * (np.max(np.abs(dry)) + 1e-9)
    out = np.zeros(len(wet))
    out[: len(dry)] += dry
    out += wet
    return out


def trim(signal: np.ndarray, seconds: float) -> np.ndarray:
    length = int(SR * seconds)
    return signal[:length] if len(signal) > length else signal


def dc_block(signal: np.ndarray, pole: float = 0.995) -> np.ndarray:
    """Устойчивый одно-полюсный ФВЧ: убирает постоянку без низкочастотного мусора."""
    out = np.empty_like(signal)
    previous_in = 0.0
    previous_out = 0.0
    for index, value in enumerate(signal):
        previous_out = value - previous_in + pole * previous_out
        previous_in = value
        out[index] = previous_out
    return out


def master(signal: np.ndarray, peak: float = 0.92) -> np.ndarray:
    """Нормализация, мягкая сатурация, огибающие по краям — без «кирпича»."""
    signal = np.nan_to_num(signal)
    signal = dc_block(signal)
    signal = signal / (np.max(np.abs(signal)) + 1e-9)
    signal = np.tanh(signal * 0.9) / math.tanh(0.9)
    fade = min(len(signal) // 6, int(SR * 0.015))
    if fade > 1:
        signal[:fade] *= np.linspace(0, 1, fade) ** 0.5
        signal[-fade:] *= np.linspace(1, 0, fade) ** 0.5
    signal = signal / (np.max(np.abs(signal)) + 1e-9) * peak
    return (signal * 32767).astype(np.int16)


def sound_cannon() -> np.ndarray:
    """Выстрел: удар, воздух, металлический резонанс и хвост в зале."""
    seconds = 1.1
    thump = adsr(seconds, attack=0.002, decay=0.22) * sweep(140, 46, seconds, curve=0.6)
    blast = adsr(seconds, attack=0.001, decay=0.14) * biquad(noise(seconds, 3), "lowpass", 9000)
    crack = adsr(seconds, attack=0.0, decay=0.045) * biquad(noise(seconds, 5), "bandpass", 3400, q=1.3)
    ring = adsr(seconds, attack=0.001, decay=0.28) * fm_tone(520, 2.01, 3.2, seconds) * 0.25
    mix = thump * 0.55 + _norm(blast) * 0.85 + _norm(crack) * 0.8 + ring
    mix = biquad(mix, "highpass", 40)
    mix = biquad(mix, "peak", 2400, q=1.0, gain_db=5)
    return master(reverb(mix, mix=0.18, decay=0.5))


def sound_laser() -> np.ndarray:
    """Лазер: разгон заряда, щелчок ионизации и стеклянный хвост."""
    seconds = 1.25
    charge = adsr(seconds, attack=0.32, decay=0.45) * sweep(220, 2400, seconds, curve=1.8) * 0.5
    zap = adsr(0.85, attack=0.002, decay=0.16) * sweep(3200, 220, 0.85, curve=0.45, squareness=0.35)
    fizz = adsr(0.55, attack=0.001, decay=0.12) * biquad(noise(0.55, 11), "highpass", 6200) * 0.85
    tail = adsr(1.1, attack=0.01, decay=0.55) * fm_tone(1350, 1.5, 5, 1.1) * 0.22
    mix = mixdown(charge, zap * 0.9, fizz, tail)
    mix = biquad(mix, "highpass", 60)
    mix = biquad(mix, "peak", 2600, q=1.1, gain_db=6)
    mix = biquad(mix, "peak", 7200, q=0.9, gain_db=3)
    return master(reverb(mix, mix=0.3, decay=0.62, room=0.041))


def sound_explosion() -> np.ndarray:
    """Смерть платформы: сабовый гул, рваный шум, обломки и длинный зал."""
    seconds = 2.6
    rumble = adsr(seconds, attack=0.004, decay=0.9) * sweep(52, 26, seconds, curve=1.4) * 1.0
    blast = adsr(seconds, attack=0.001, decay=0.42) * biquad(noise(seconds, 7), "lowpass", 2400)
    debris = adsr(seconds, attack=0.02, decay=1.5) * biquad(noise(seconds, 9), "highpass", 900)
    screech = adsr(seconds, attack=0.001, decay=0.35) * fm_tone(700, 3.7, 2.5, seconds) * 0.2
    mix = rumble + _norm(blast) * 0.8 + _norm(debris) * 0.28 + screech
    mix = biquad(mix, "highpass", 28)
    return master(reverb(mix, mix=0.26, decay=0.72, room=0.055))


def sound_select() -> np.ndarray:
    seconds = 0.3
    first = adsr(0.09, attack=0.004, decay=0.05) * sweep(620, 760, 0.09)
    second = adsr(0.2, attack=0.004, decay=0.08) * sweep(980, 1180, 0.2)
    mix = pad(first, int(SR * 0.3))
    start = int(SR * 0.07)
    mix[start:start + len(second)] += second
    mix = biquad(mix, "peak", 1400, q=1.2, gain_db=3)
    return master(trim(reverb(mix, mix=0.15), 0.34), 0.75)


def sound_move_order() -> np.ndarray:
    seconds = 0.34
    mix = np.zeros(int(SR * seconds))
    for index, freq in enumerate((480, 640, 820)):
        tone = adsr(0.1, attack=0.004, decay=0.05) * sweep(freq, freq * 1.05, 0.1)
        start = int(index * 0.075 * SR)
        mix[start:start + len(tone)] += tone
    mix = biquad(mix, "peak", 900, q=1.0, gain_db=2)
    return master(trim(reverb(mix, mix=0.16), 0.38), 0.7)


def sound_attack_order() -> np.ndarray:
    seconds = 0.42
    mix = np.zeros(int(SR * seconds))
    for index, freq in enumerate((860, 700, 520)):
        tone = adsr(0.14, attack=0.003, decay=0.07) * sweep(freq, freq * 0.82, 0.14, squareness=0.2)
        start = int(index * 0.1 * SR)
        mix[start:start + len(tone)] += tone * (0.9 - index * 0.12)
    click = adsr(0.06, attack=0.001, decay=0.03) * biquad(noise(0.06, 13), "bandpass", 3000, q=1.6)
    mix[: len(click)] += click * 0.35
    return master(trim(reverb(mix, mix=0.2), 0.46), 0.8)


def sound_servo() -> np.ndarray:
    """Сервопривод люка: жужжание с рывком в конце."""
    seconds = 0.7
    motor = adsr(seconds, attack=0.05, decay=0.5) * sweep(150, 210, seconds, squareness=0.5) * 0.5
    motor += adsr(seconds, attack=0.05, decay=0.4) * sweep(300, 420, seconds, squareness=0.25) * 0.2
    hiss = adsr(seconds, attack=0.02, decay=0.3) * biquad(noise(seconds, 17), "bandpass", 2400, q=0.9) * 0.35
    clank = adsr(0.2, attack=0.001, decay=0.09) * fm_tone(320, 2.3, 4, 0.2) * 0.5
    mix = motor + hiss
    start = int(SR * 0.55)
    mix[start:start + len(clank)] += clank[: len(mix) - start]
    mix = biquad(mix, "highpass", 90)
    return master(trim(reverb(mix, mix=0.22), 0.9), 0.7)


def _norm(signal: np.ndarray) -> np.ndarray:
    return signal / (np.max(np.abs(signal)) + 1e-9)


def pad(signal: np.ndarray, length: int) -> np.ndarray:
    out = np.zeros(max(length, len(signal)))
    out[: len(signal)] = signal
    if length < len(signal):
        out = out[:length]
    return out


def write_wav(path: Path, samples: np.ndarray) -> None:
    import wave

    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SR)
        handle.writeframes(samples.tobytes())


# ------------------------------------------------------- справка по ногам

def leg_block(index: int, foot_x: float, foot_y: float, attach_x: float, attach_y: float,
              end_dir: float, copy_from: int | None = None) -> str:
    if copy_from is not None:
        return (f"[leg_{index}]\nx: {foot_x}\ny: {foot_y}\n"
                f"attach_x: {attach_x}\nattach_y: {attach_y}\ncopyFrom: {copy_from}\n")
    return (f"[leg_{index}]\nx: {foot_x}\ny: {foot_y}\n"
            f"attach_x: {attach_x}\nattach_y: {attach_y}\n"
            f"endDirOffset: {end_dir}\nmoveSpeed: 2.2\nheightSpeed: 1.1\n"
            f"moveWarmUp: 0.12\nholdDisMin: 9\nholdDisMax: 26\nrotateSpeed: 3\n"
            f"image_foot: storm_foot.png\nimage_leg: storm_shin.png\n"
            f"image_end_teamColors: false\n")


# --------------------------------------------------------------------- ini

INI = """\
# ГРОЗА-7 — тяжёлая осадная платформа с лазерным комплексом.
# Файл сгенерирован build.py. Руками править бессмысленно — перезапишется.

[core]
name: stormWalker
displayText: ГРОЗА-7
displayText_en: STORM-7
displayDescription: -Тяжёлая осадная платформа на четырёх опорах\\n -Пушки: 150 урона + 95 по площади\\n -Секретное оружие: две выдвижные лазерные турели\\n -Лазеры жгут на 240 и требуют энергии\\n -Медленная, но почти неубиваемая
displayDescription_en: -Heavy four-legged siege platform\\n -Cannons: 150 damage + 95 splash\\n -Secret weapon: two retractable laser turrets\\n -Lasers hit for 240 and drain energy\\n -Slow, but nearly unkillable
class: CustomUnitMetadata
price: 5200
maxHp: 5400
mass: 14000
armour: 14
techLevel: 2
buildSpeed: 30s
radius: 30
displayRadius: 30
energyMax: 220
energyRegen: 3.4
energyNeedsToRechargeToFull: true
energyStartingPercentage: 1
isBio: false
softCollisionOnAll: 8
fogOfWarSightRange: 26
numBitsOnDeath: 10
explodeOnDeath: true
soundOnDeath: storm_death.wav
soundOnNewSelection: storm_select.wav
soundOnMoveOrder: storm_move.wav
soundOnAttackOrder: storm_attack.wav
builtFrom_1_name: landFactory
builtFrom_1_pos: 8

[graphics]
total_frames: {total_frames}
frame_width: {frame}
frame_height: {frame}
image: storm_body.png
image_wreak: storm_wreck.png
image_turret: storm_turret.png
image_shadow: AUTO
shadowOffsetX: 4
shadowOffsetY: 4
scaleImagesTo: 74
scaleTurretImagesTo: 44
animation_idle_start: 0
animation_idle_end: {idle_end}
animation_idle_speed: 10
animation_idle_pingPong: true
animation_moving_start: {move_start}
animation_moving_end: {move_end}
animation_moving_speed: 6
movementEffect: CUSTOM:stormDust
movementEffectRate: 0.22
dustEffect: false

[attack]
canAttack: true
canAttackFlyingUnits: true
canAttackLandUnits: true
canAttackUnderwaterUnits: false
turretSize: 30
turretTurnSpeed: 1.6
maxAttackRange: 225
shootDelay: 2.6s
isFixedFiring: false
turretMultiTargeting: true

[turret_1]
x: 0
y: -6
idleDir: 270
projectile: 1
energyUsage: 10
turnSpeed: 1.9
turnSpeedAcceleration: 1.0
shoot_sound: storm_cannon.wav
shoot_sound_vol: 0.55
shoot_flame: small
shoot_light: #FFD8A0CC
recoilOffset: -5
recoilOutTime: 6
recoilReturnTime: 16
canShoot: true

[turret_2]
x: -34
y: 0
invisible: true
idleDir: 270
projectile: 2
altProjectile: 3
altProjectileCondition: if self.energy(lessThan=40)
energyUsage: 34
turnSpeed: 5
turnSpeedAcceleration: 3
warmup: 0.45s
warmupCallDownRate: 1.6
barrelX: -34
barrelY: -6
barrelHeight: 6
chargeEffectImage: fx_laser_charge_single.png
warmupStartEffect: CUSTOM:laserCharge
shoot_sound: storm_laser.wav
shoot_sound_vol: 0.45
shoot_light: #66CCFFFF
onShoot_playAnimation: laserKick
canShoot: if self.energy(greaterThan=30)
limitingAngle: 200

[turret_3]
copyFrom: 2
x: 34
barrelX: 34
barrelY: -6

[projectile_1]
directDamage: 150
areaDamage: 95
areaRadius: 34
life: 150
speed: 7.5
drawSize: 0.9
image: storm_shell.png
targetGround: true
targetGroundSpread: 6
effectOnCreate: CUSTOM:stormMuzzle, CUSTOM:stormSpark
explodeEffect: CUSTOM:stormBoom

[projectile_2]
directDamage: 260
areaDamage: 70
areaRadius: 18
life: 90
speed: 17
drawSize: 1.5
image: storm_beam.png
shieldDamageMultiplier: 1.6
effectOnCreate: CUSTOM:laserMuzzle
explodeEffect: CUSTOM:laserImpact

[projectile_3]
directDamage: 60
areaDamage: 10
areaRadius: 8
life: 70
speed: 14
drawSize: 1.0
image: storm_beam.png
effectOnCreate: CUSTOM:laserMuzzle
explodeEffect: CUSTOM:laserImpact
# слабый залп, когда энергия на исходе

[effect_stormMuzzle]
life: 12
attachedToUnit: true
image: fx_muzzle.png
total_frames: 5
animateFrameStart: 0
animateFrameEnd: 4
animateFrameSpeed: 1.4
scaleFrom: 0.5
scaleTo: 0.8
priority: high

[effect_stormSpark]
life: 16
attachedToUnit: true
image: fx_spark.png
total_frames: 4
animateFrameStart: 0
animateFrameEnd: 3
animateFrameSpeed: 2.0
scaleFrom: 0.35
scaleTo: 0.55
dirOffsetRandom: 180
priority: high

[effect_stormBoom]
life: 46
attachedToUnit: false
image: fx_explosion.png
total_frames: 8
animateFrameStart: 0
animateFrameEnd: 7
animateFrameSpeed: 1.1
scaleFrom: 0.5
scaleTo: 1.5
priority: high

[effect_stormSmoke]
life: 70
attachedToUnit: false
image: fx_smoke.png
total_frames: 6
animateFrameStart: 0
animateFrameEnd: 5
animateFrameSpeed: 0.5
scaleFrom: 0.6
scaleTo: 1.2
alpha: 0.7
drawUnderUnits: true
priority: low

[effect_stormDust]
life: 26
attachedToUnit: false
image: fx_dust.png
total_frames: 5
animateFrameStart: 0
animateFrameEnd: 4
animateFrameSpeed: 0.8
scaleFrom: 0.5
scaleTo: 1.0
alpha: 0.5
drawUnderUnits: true
priority: low

[effect_laserCharge]
life: 30
attachedToUnit: true
image: fx_laser_charge.png
total_frames: 6
animateFrameStart: 0
animateFrameEnd: 5
animateFrameSpeed: 1.0
scaleFrom: 0.6
scaleTo: 1.0
priority: high
shoot_light: #66CCFFAA

[effect_laserMuzzle]
life: 14
attachedToUnit: true
image: fx_laser_muzzle.png
total_frames: 5
animateFrameStart: 0
animateFrameEnd: 4
animateFrameSpeed: 1.6
scaleFrom: 0.6
scaleTo: 1.0
priority: high

[effect_laserImpact]
life: 42
attachedToUnit: false
image: fx_laser_impact.png
total_frames: 8
animateFrameStart: 0
animateFrameEnd: 7
animateFrameSpeed: 1.2
scaleFrom: 0.45
scaleTo: 1.15
priority: high

[effect_hatchSparks]
life: 20
attachedToUnit: true
image: fx_spark_blue.png
total_frames: 4
animateFrameStart: 0
animateFrameEnd: 3
animateFrameSpeed: 1.8
scaleFrom: 0.3
scaleTo: 0.6
priority: high

{legs}
[arm_1]
x: -30
y: -2
dir: 270
image_end: storm_hatch.png
drawOverBody: true

[arm_2]
copyFrom: 1
x: 30

[arm_3]
x: -26
y: 2
dir: 270
image_end: storm_laser_pod.png
drawOverBody: true

[arm_4]
copyFrom: 3
x: 26

[animation_idle]
onActions: idle
pingPong: true
body_0s: {{frame: 0}}
body_0.5s: {{frame: 1}}
body_1s: {{frame: 2}}
body_1.5s: {{frame: 3}}
body_2s: {{frame: 4}}
body_2.5s: {{frame: 5}}
arm1_0s: {{x: -30, y: -2, dir: 270, alpha: 1}}
arm2_0s: {{x: 30, y: -2, dir: 270, alpha: 1}}
arm3_0s: {{x: -22, y: 4, dir: 270, alpha: 0.05, height: -4}}
arm4_0s: {{x: 22, y: 4, dir: 270, alpha: 0.05, height: -4}}

[animation_moving]
onActions: move
body_0s: {{frame: 6}}
body_0.18s: {{frame: 7}}
body_0.36s: {{frame: 8}}
body_0.54s: {{frame: 9}}
arm3_0s: {{x: -22, y: 4, dir: 270, alpha: 0.05, height: -4}}
arm4_0s: {{x: 22, y: 4, dir: 270, alpha: 0.05, height: -4}}

[animation_attack]
onActions: attack
body_0s: {{frame: 0}}
arm1_0s: {{x: -30, y: -2, dir: 270, alpha: 1}}
arm2_0s: {{x: 30, y: -2, dir: 270, alpha: 1}}
arm3_0s: {{x: -22, y: 4, dir: 270, alpha: 0.05, height: -4}}
arm3_0.25s: {{x: -36, y: 3, dir: 258, alpha: 1, height: 0}}
effect_0.25s: {{x: -36, y: 3, name: hatchSparks}}
arm3_0.55s: {{x: -36, y: -3, dir: 270, alpha: 1, height: 9}}
arm3_0.75s: {{x: -35, y: -3, dir: 270, alpha: 1, height: 10}}
arm4_0s: {{x: 22, y: 4, dir: 270, alpha: 0.05, height: -4}}
arm4_0.25s: {{x: 36, y: 3, dir: 282, alpha: 1, height: 0}}
effect_0.25s: {{x: 36, y: 3, name: hatchSparks}}
arm4_0.55s: {{x: 36, y: -3, dir: 270, alpha: 1, height: 9}}
arm4_0.75s: {{x: 35, y: -3, dir: 270, alpha: 1, height: 10}}
arm1_0.2s: {{x: -32, y: -4, dir: 250, alpha: 1}}
arm2_0.2s: {{x: 32, y: -4, dir: 290, alpha: 1}}

[animation_laserKick]
body_0s: {{frame: 0}}
arm3_0s: {{x: -35, y: -3, dir: 270, alpha: 1, height: 10}}
arm3_0.06s: {{x: -29, y: -2, dir: 270, alpha: 1, height: 11}}
arm3_0.3s: {{x: -35, y: -3, dir: 270, alpha: 1, height: 10}}
arm4_0s: {{x: 35, y: -3, dir: 270, alpha: 1, height: 10}}
arm4_0.06s: {{x: 29, y: -2, dir: 270, alpha: 1, height: 11}}
arm4_0.3s: {{x: 35, y: -3, dir: 270, alpha: 1, height: 10}}
effect_0.02s: {{x: -34, y: -8, name: laserMuzzle}}
effect_0.02s: {{x: 34, y: -8, name: laserMuzzle}}

[movement]
movementType: LAND
moveSpeed: 0.62
maxTurnSpeed: 1.7
turnAcceleration: 1.2
moveAccelerationSpeed: 0.09
moveDecelerationSpeed: 0.14

[ai]
useAsBuilder: false
{ai}
"""


# ------------------------------------------------------------------- сборка

IDLE_FRAMES = 6
MOVE_FRAMES = 4


def build_art() -> dict[str, int]:
    body = [draw_hull(index, IDLE_FRAMES) for index in range(IDLE_FRAMES)]
    body += [draw_hull(index, MOVE_FRAMES) for index in range(MOVE_FRAMES)]
    width = FRAME * len(body)
    canvas = Image.new("RGBA", (width, FRAME), (0, 0, 0, 0))
    for index, frame in enumerate(body):
        canvas.paste(frame, (index * FRAME, 0))
    canvas.save(UNIT_DIR / "storm_body.png")

    draw_turret().save(UNIT_DIR / "storm_turret.png")
    draw_laser_pod().save(UNIT_DIR / "storm_laser_pod.png")
    draw_hatch().save(UNIT_DIR / "storm_hatch.png")
    draw_foot().save(UNIT_DIR / "storm_foot.png")
    draw_shin().save(UNIT_DIR / "storm_shin.png")
    draw_wreck().save(UNIT_DIR / "storm_wreck.png")

    def save_sheet(name: str, frames: list[Image.Image], height: int = FRAME) -> None:
        sheet = Image.new("RGBA", (height * len(frames), height), (0, 0, 0, 0))
        for index, frame in enumerate(frames):
            sheet.paste(frame, (index * height, 0))
        sheet.save(UNIT_DIR / name)

    save_sheet("fx_muzzle.png", [fx_cannon_flash(i, 5) for i in range(5)])
    save_sheet("fx_spark.png", [fx_spark(i, 4) for i in range(4)])
    save_sheet("fx_spark_blue.png", [fx_spark(i, 4, LASER_HOT) for i in range(4)])
    save_sheet("fx_explosion.png", [fx_explosion(i, 8) for i in range(8)])
    save_sheet("fx_smoke.png", [fx_smoke(i, 6) for i in range(6)])
    save_sheet("fx_dust.png", [fx_dust(i, 5) for i in range(5)])
    save_sheet("fx_laser_charge.png", [fx_laser_charge(i, 6) for i in range(6)])
    fx_laser_charge(3, 6).save(UNIT_DIR / "fx_laser_charge_single.png")
    save_sheet("fx_laser_muzzle.png", [fx_laser_muzzle(i, 5) for i in range(5)])
    save_sheet("fx_laser_impact.png", [fx_laser_impact(i, 8) for i in range(8)])

    sprite_orb(28, LASER_HOT, LASER).save(UNIT_DIR / "storm_beam.png")
    sprite_orb(20, (255, 226, 180), (255, 160, 60)).save(UNIT_DIR / "storm_shell.png")

    return {"total_frames": len(body), "idle_end": IDLE_FRAMES - 1,
            "move_start": IDLE_FRAMES, "move_end": len(body) - 1}


def build_audio() -> None:
    write_wav(UNIT_DIR / "storm_cannon.wav", sound_cannon())
    write_wav(UNIT_DIR / "storm_laser.wav", sound_laser())
    write_wav(UNIT_DIR / "storm_death.wav", sound_explosion())
    write_wav(UNIT_DIR / "storm_select.wav", sound_select())
    write_wav(UNIT_DIR / "storm_move.wav", sound_move_order())
    write_wav(UNIT_DIR / "storm_attack.wav", sound_attack_order())


def build_preview() -> None:
    """Плакат: юнит до и после развёртывания лазеров, с эффектами."""
    width, height = 780, 420
    canvas = Image.new("RGBA", (width, height), (22, 26, 34, 255))
    draw = ImageDraw.Draw(canvas)
    for y in range(height):
        shade = 40 - int(16 * y / height)
        draw.line([(0, y), (width, y)], fill=(shade, shade + 4, shade + 10, 255))
    for x in range(0, width, 52):
        draw.line([(x, 0), (x, height)], fill=(46, 51, 62, 70))
    draw.line([(0, 330), (width, 330)], fill=(52, 58, 70, 160), width=2)

    hull = Image.open(UNIT_DIR / "storm_body.png").crop((0, 0, FRAME, FRAME))
    turret = Image.open(UNIT_DIR / "storm_turret.png")
    pod = Image.open(UNIT_DIR / "storm_laser_pod.png")
    hatch = Image.open(UNIT_DIR / "storm_hatch.png")
    foot = Image.open(UNIT_DIR / "storm_foot.png")
    shin = Image.open(UNIT_DIR / "storm_shin.png")
    muzzle = Image.open(UNIT_DIR / "fx_laser_muzzle.png").crop((FRAME * 3, 0, FRAME * 4, FRAME))
    impact = Image.open(UNIT_DIR / "fx_laser_impact.png").crop((FRAME * 3, 0, FRAME * 4, FRAME))
    beam = Image.open(UNIT_DIR / "storm_beam.png")

    unit_scale = 1.5
    body_px = int(FRAME * unit_scale)

    def leg(center, attach, foot_point, alpha=255) -> None:
        dx, dy = foot_point[0] - attach[0], foot_point[1] - attach[1]
        length = max(8, int(math.hypot(dx, dy)))
        angle = math.degrees(math.atan2(dy, dx))
        shin_img = shin.resize((int(SHIN * unit_scale), length), Image.LANCZOS).rotate(
            -(angle + 90), expand=True, resample=Image.BICUBIC)
        if alpha < 255:
            shin_img.putalpha(shin_img.split()[3].point(lambda value: value * alpha // 255))
        mid_x = center[0] + (attach[0] + foot_point[0]) / 2
        mid_y = center[1] + (attach[1] + foot_point[1]) / 2
        canvas.alpha_composite(shin_img, (int(mid_x - shin_img.width / 2),
                                          int(mid_y - shin_img.height / 2)))
        foot_img = foot.resize((int(FOOT * unit_scale * 0.8),
                                int(FOOT * unit_scale * 0.8)), Image.LANCZOS)
        canvas.alpha_composite(foot_img, (int(center[0] + foot_point[0] - foot_img.width / 2),
                                          int(center[1] + foot_point[1] - foot_img.height / 2)))

    def unit(center_x: int, center_y: int, deployed: bool) -> None:
        legs = [((-30, 10), (-46, 34)), ((30, 10), (46, 34)),
                ((-28, -14), (-42, -26)), ((28, -14), (42, -26))]
        for attach, foot_point in legs:
            leg((center_x, center_y), (attach[0] * unit_scale, attach[1] * unit_scale),
                (foot_point[0] * unit_scale, foot_point[1] * unit_scale))
        hull_img = hull.resize((body_px, body_px), Image.LANCZOS)
        canvas.alpha_composite(hull_img, (int(center_x - body_px / 2), int(center_y - body_px / 2)))
        turret_img = turret.resize((body_px, body_px), Image.LANCZOS)
        canvas.alpha_composite(turret_img, (int(center_x - body_px / 2),
                                            int(center_y - body_px / 2)))
        pod_px = int(POD * unit_scale)
        for side in (-1, 1):
            if deployed:
                pod_img = pod.resize((int(pod_px * 1.15), int(pod_px * 1.15)), Image.LANCZOS)
                canvas.alpha_composite(pod_img, (int(center_x + side * 64 * unit_scale - pod_img.width / 2),
                                                 int(center_y - 4 * unit_scale - pod_img.height * 0.55)))
            hat_img = hatch.resize((int(34 * unit_scale), int(34 * unit_scale)), Image.LANCZOS)
            hat_img = hat_img.rotate(-75 * side if deployed else 0, expand=True,
                                     resample=Image.BICUBIC)
            canvas.alpha_composite(hat_img, (int(center_x + side * 44 * unit_scale - hat_img.width / 2),
                                             int(center_y - 2 * unit_scale - hat_img.height / 2)))

    unit(220, 235, deployed=False)
    unit(560, 235, deployed=True)

    for side in (-1, 1):
        flash = muzzle.resize((int(FRAME * 1.1), int(FRAME * 1.1)), Image.LANCZOS)
        fx_x = 560 + side * 64 * unit_scale
        canvas.alpha_composite(flash, (int(fx_x - FRAME * 0.55), int(235 - 160)))
        bolt = beam.resize((BEAM_PX, BEAM_PX), Image.LANCZOS)
        canvas.alpha_composite(bolt, (int(fx_x - BEAM_PX / 2), 58))
        draw.line([(fx_x, 92), (fx_x, 200)], fill=(120, 210, 255, 90), width=4)

    impact_img = impact.resize((int(FRAME * 1.4), int(FRAME * 1.4)), Image.LANCZOS)
    canvas.alpha_composite(impact_img, (660, 30))

    canvas.convert("RGB").save(ROOT / "preview.png")


BEAM_PX = 26


def draw_turret() -> Image.Image:
    """Основная башня: спаренная пушка с маской, откатными рельсами и боеукладкой."""
    size = FRAME * SS
    image, draw = new_layer(size)
    cx = size // 2
    top, bottom = int(20 * SS), int(92 * SS)

    # стволы
    for offset in (-11, 11):
        x = cx + offset * SS
        draw.rectangle([x - 6 * SS, top, x + 6 * SS, bottom], fill=STEEL_DARK, outline=INK)
        draw.line([(x - 4 * SS, top + SS), (x - 4 * SS, bottom - SS)], fill=STEEL_LIGHT, width=2 * SS)
        draw.rectangle([x - 9 * SS, top, x + 9 * SS, top + 8 * SS], fill=STEEL, outline=INK)
        draw.rectangle([x - 9 * SS, top + 16 * SS, x + 9 * SS, top + 22 * SS], fill=STEEL_DARK, outline=INK)
        draw.rectangle([x - 8 * SS, bottom - 16 * SS, x + 8 * SS, bottom - 6 * SS], fill=STEEL_MID, outline=INK)
        draw.ellipse([x - 6 * SS, top + 1 * SS, x + 6 * SS, top + 6 * SS], fill=(12, 14, 20))

    # маска орудия
    mantlet = [(cx - 26 * SS, 88 * SS), (cx - 18 * SS, 62 * SS), (cx + 18 * SS, 62 * SS),
               (cx + 26 * SS, 88 * SS), (cx + 22 * SS, 100 * SS), (cx - 22 * SS, 100 * SS)]
    gradient_poly(image, mantlet, STEEL_LIGHT, STEEL_DARK)
    draw = ImageDraw.Draw(image)
    draw.line([(cx - 20 * SS, 74 * SS), (cx + 20 * SS, 74 * SS)], fill=STEEL_LIGHT, width=SS)

    # корпус башни
    body = [(cx - 32 * SS, 96 * SS), (cx - 26 * SS, 86 * SS), (cx + 26 * SS, 86 * SS),
            (cx + 32 * SS, 96 * SS), (cx + 28 * SS, 134 * SS), (cx - 28 * SS, 134 * SS)]
    gradient_poly(image, body, STEEL_MID, STEEL_DARK)
    draw = ImageDraw.Draw(image)

    # боеукладка по бортам
    for side in (-1, 1):
        x = cx + side * 24 * SS
        draw.ellipse([x - 9 * SS, 104 * SS, x + 9 * SS, 124 * SS], fill=STEEL_DARK, outline=INK)
        draw.ellipse([x - 4 * SS, 110 * SS, x + 4 * SS, 118 * SS], fill=ACCENT)
        for row in range(2):
            draw.line([(x - 8 * SS, (108 + row * 6) * SS), (x + 8 * SS, (108 + row * 6) * SS)],
                      fill=STEEL, width=SS)

    # оптика
    draw.ellipse([cx - 6 * SS, 78 * SS, cx + 6 * SS, 90 * SS], fill=(20, 30, 44), outline=STEEL_LIGHT)
    draw.ellipse([cx - 4 * SS, 81 * SS, cx + 4 * SS, 87 * SS], fill=ENERGY_COLOR)

    # кормовая плита и швы
    draw.line([(cx - 26 * SS, 130 * SS), (cx + 26 * SS, 130 * SS)], fill=ACCENT, width=2 * SS)
    for offset in (-14, 0, 14):
        draw.line([(cx + offset * SS, 96 * SS), (cx + offset * SS, 126 * SS)], fill=INK, width=SS)
    rivets(draw, [(cx - 22 * SS, 122 * SS), (cx + 22 * SS, 122 * SS),
                  (cx - 18 * SS, 92 * SS), (cx + 18 * SS, 92 * SS)], radius=2 * SS)

    shifted = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shifted.alpha_composite(image, (0, 4 * SS))
    return glow(downscale(shifted, FRAME), 2.0, 0.5)


ENERGY_COLOR = (96, 214, 255)


def draw_wreck() -> Image.Image:
    size = FRAME * SS
    image, draw = new_layer(size)
    cx, cy = size // 2, size // 2
    random.seed(4)
    for _ in range(12):
        x = cx + random.randint(-40, 30) * SS
        y = cy + random.randint(-30, 30) * SS
        w = random.randint(5, 14) * SS
        h = random.randint(4, 10) * SS
        shade = random.choice([BURN, STEEL_DARK, (60, 56, 50), (40, 38, 36)])
        draw.rectangle([x, y, x + w, y + h], fill=shade, outline=INK)
    draw.ellipse([cx - 34 * SS, cy + 8 * SS, cx + 34 * SS, cy + 30 * SS], fill=(24, 22, 22))
    return downscale(image, FRAME)


def main() -> int:
    UNIT_DIR.mkdir(parents=True, exist_ok=True)
    frames = build_art()
    build_audio()

    legs = "".join([
        leg_block(1, -46, 30, -30, 8, -12),
        leg_block(2, 46, 30, 30, 8, 12, copy_from=1),
        leg_block(3, -42, -28, -28, -12, -20),
        leg_block(4, 42, -28, 28, -12, 20, copy_from=3),
    ])

    (UNIT_DIR / "storm.ini").write_text(
        INI.format(total_frames=frames["total_frames"], frame=FRAME,
                   idle_end=frames["idle_end"], move_start=frames["move_start"],
                   move_end=frames["move_end"], legs=legs,
                   ai="buildPriority: 0.05"),
        encoding="utf-8",
    )
    (ROOT / "mod-info.txt").write_text(MOD_INFO, encoding="utf-8")
    build_preview()

    files = sorted(path.name for path in UNIT_DIR.iterdir() if path.is_file())
    print(f"мод собран: {UNIT_DIR}")
    print(f"файлов: {len(files)}")
    for name in files:
        print(f"  {name}")
    return 0


MOD_INFO = """\
[mod]
title: ГРОЗА-7 — осадная платформа
description: Один новый юнит: четырёхногая осадная платформа «ГРОЗА-7» с выдвижными лазерными турелями. Все спрайты и звуки сгенерированы кодом (build.py). Собирается на landFactory, 2-й технологический уровень.
"""


if __name__ == "__main__":
    raise SystemExit(main())
