#!/usr/bin/env python3
"""Превью: каталог деталей из настоящих PNG-спрайтов (не скриншот игры).

Запуск: python3 tools/mockup.py  ->  preview.png
"""
from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = ROOT / "assets" / "parts"

NAMES = [
    ("frame_wood", "Рама дерев."), ("frame_metal", "Рама металл"), ("seat", "Кабина"),
    ("wheel_small", "Колесо малое"), ("wheel_med", "Колесо"), ("wheel_off", "Колесо грунт"),
    ("track", "Гусеница"), ("engine_small", "Двигатель слабый"), ("engine_med", "Двигатель средний"),
    ("engine_big", "Двигатель мощный"), ("fan", "Вентилятор"), ("propeller", "Пропеллер"),
    ("piston", "Поршень"), ("rotor", "Винт вертолёта"), ("wing_wood", "Крыло"),
    ("tail", "Хвост"), ("umbrella_y", "Зонт жёлтый"), ("umbrella_b", "Зонт чёрный"),
    ("spring", "Пружина"), ("balloon", "Шар"),
]

COLS = 5
CELL = 150
PAD = 18
TOP = 92


def font(size: int):
    for name in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default(size=size)


def main() -> None:
    rows = (len(NAMES) + COLS - 1) // COLS
    w = COLS * (CELL + PAD) + PAD
    h = TOP + rows * (CELL + 34) + PAD
    img = Image.new("RGB", (w, h), (12, 15, 26))
    d = ImageDraw.Draw(img)

    # лёгкий градиент фона
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=(int(12 + 14 * t), int(15 + 10 * t), int(26 + 26 * t)))

    d.text((PAD + 4, 22), "VANTA Contraptions", font=font(34), fill=(33, 211, 238))
    d.text((PAD + 4, 62), "20 деталей, спрайты сгенерированы кодом (assets/parts/*.png)",
           font=font(16), fill=(150, 160, 190))

    for i, (key, label) in enumerate(NAMES):
        row = i // COLS
        col = i % COLS
        x = PAD + col * (CELL + PAD)
        y = TOP + row * (CELL + 34)

        d.rounded_rectangle((x, y, x + CELL, y + CELL), 14,
                            fill=(26, 30, 46), outline=(46, 54, 82), width=2)
        path = PARTS / f"{key}.png"
        if path.exists():
            sprite = Image.open(path).convert("RGBA").resize((104, 104), Image.LANCZOS)
            img.paste(sprite, (x + (CELL - 104) // 2, y + (CELL - 104) // 2), sprite)

        tw = d.textlength(label, font=font(13))
        d.text((x + (CELL - tw) / 2, y + CELL + 8), label, font=font(13), fill=(214, 222, 236))

    out = ROOT / "preview.png"
    img.save(out)
    print(f"превью: {out} ({w}x{h})")


if __name__ == "__main__":
    main()
