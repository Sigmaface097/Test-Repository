#!/usr/bin/env python3
"""Генерация спрайтов для мода geltin-industry.

Mindustry берёт текстуры из <мод>/sprites/**.png по имени контента:
  * предмет gel-crystal   -> sprites/items/gel-crystal.png (32x32)
  * блок size 2           -> sprites/blocks/<name>.png (64x64 = size*32)
  * блок с variants: N    -> sprites/blocks/<name>1.png ... <name>N.png (32x32)

Рисуем процедурно, чтобы текстуры можно было перегенерировать и легко
заменить на нормальный арт, не трогая код мода.

Использование: python3 tools/gen_mindustry_sprites.py
"""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw

MOD = Path("games/mindustry/geltin-industry")
TILE = 32

CYAN = (127, 227, 255, 255)
CYAN_DARK = (40, 120, 160, 255)
CYAN_PALE = (205, 245, 255, 255)
STEEL = (74, 82, 92, 255)
STEEL_DARK = (44, 50, 58, 255)
STEEL_LIGHT = (110, 120, 132, 255)


def item_icon(path: Path) -> None:
    """Кристалл: ромб с бликом и тёмной обводкой."""
    img = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(16, 3), (27, 15), (16, 29), (5, 15)]
    d.polygon(pts, fill=CYAN, outline=CYAN_DARK)
    d.polygon([(16, 6), (23, 15), (16, 24), (9, 15)], fill=CYAN_PALE)
    d.line([(16, 6), (16, 24)], fill=CYAN_DARK)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def machine(path: Path, accent: tuple[int, int, int, int]) -> None:
    """Корпус машины 2x2: сталь, заклёпки, светящееся окно."""
    w = TILE * 2
    img = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([2, 2, w - 3, w - 3], fill=STEEL, outline=STEEL_DARK, width=2)
    d.rectangle([6, 6, w - 7, w - 7], outline=STEEL_LIGHT, width=1)
    for cx, cy in [(7, 7), (w - 8, 7), (7, w - 8), (w - 8, w - 8)]:
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=STEEL_DARK)
    d.rectangle([14, 20, w - 15, w - 16], fill=STEEL_DARK)
    d.rectangle([17, 23, w - 18, w - 19], fill=accent, outline=STEEL_LIGHT)
    d.line([(10, w // 2), (w - 10, w // 2)], fill=STEEL_LIGHT)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def ore(path: Path, seed: int) -> None:
    """Вкрапления руды: прозрачный фон + кристаллы + каменная крошка."""
    rnd = random.Random(seed)
    img = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(9):
        x, y = rnd.randint(3, TILE - 6), rnd.randint(3, TILE - 6)
        s = rnd.randint(2, 4)
        d.rectangle([x, y, x + s, y + s], fill=CYAN_DARK)
        d.rectangle([x, y, x + s - 1, y + s - 1], fill=CYAN)
    for _ in range(14):
        x, y = rnd.randint(2, TILE - 3), rnd.randint(2, TILE - 3)
        d.point((x, y), fill=(120, 126, 134, 160))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def main() -> int:
    sprites = MOD / "sprites"
    item_icon(sprites / "items" / "gel-crystal.png")
    machine(sprites / "blocks" / "gel-kiln.png", (255, 190, 90, 255))
    machine(sprites / "blocks" / "gel-press.png", (150, 240, 255, 255))
    for i in range(1, 4):
        ore(sprites / "blocks" / f"ore-gel-crystal{i}.png", seed=i)

    for p in sorted(sprites.rglob("*.png")):
        print(f"{p}  {Image.open(p).size[0]}x{Image.open(p).size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
