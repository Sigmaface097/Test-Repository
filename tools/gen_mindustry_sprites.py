#!/usr/bin/env python3
"""Генерация всех спрайтов мода geltin-industry.

Mindustry берёт текстуры из <мод>/sprites/**.png по имени контента:
  * предмет gel-crystal      -> sprites/items/gel-crystal.png (32x32)
  * блок size N              -> sprites/blocks/<name>.png (N*32)
  * блок с variants: N       -> sprites/blocks/<name>1..N.png (32x32)
  * турель                   -> <name>.png (ствол) + <name>-base.png (основание)
                                + необязательный <name>-heat.png (нагрев)
  * юнит                     -> sprites/units/<name>.png (квадрат, смотрит ВВЕРХ)

Все текстуры рисуются кодом — их можно перегенерировать или заменить
на нормальный арт, не трогая hjson-описание мода.

Использование: python3 tools/gen_mindustry_sprites.py
"""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

MOD = Path("games/mindustry/geltin-industry")
TILE = 32

CYAN = (127, 227, 255, 255)
CYAN_DARK = (40, 120, 160, 255)
CYAN_PALE = (205, 245, 255, 255)
STEEL = (74, 82, 92, 255)
STEEL_DARK = (44, 50, 58, 255)
STEEL_LIGHT = (110, 120, 132, 255)
BLACK = (22, 26, 31, 255)


def save(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def glow(size: int, blobs: list[tuple[int, int, int, tuple[int, int, int, int]]], blur: int = 6) -> Image.Image:
    """Слой мягкого свечения: несколько кругов + размытие."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for cx, cy, r, col in blobs:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    return layer.filter(ImageFilter.GaussianBlur(blur))


# ---------------------------------------------------------------- предмет / руда


def item_icon(path: Path) -> None:
    """Кристалл: ромб с бликом и тёмной обводкой."""
    img = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(16, 3), (27, 15), (16, 29), (5, 15)], fill=CYAN, outline=CYAN_DARK)
    d.polygon([(16, 6), (23, 15), (16, 24), (9, 15)], fill=CYAN_PALE)
    d.line([(16, 6), (16, 24)], fill=CYAN_DARK)
    save(img, path)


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
    save(img, path)


# ---------------------------------------------------------------- машины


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
    save(img, path)


# ---------------------------------------------------------------- турель 3x3


def turret_base(path: Path) -> None:
    """Основание 96x96: восьмиугольная платформа с энергокольцом."""
    s = TILE * 3
    c = s // 2
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    oct_outer = [(14, 4), (s - 14, 4), (s - 4, 14), (s - 4, s - 14),
                 (s - 14, s - 4), (14, s - 4), (4, s - 14), (4, 14)]
    d.polygon(oct_outer, fill=(52, 59, 68, 255), outline=BLACK)
    inset = 8
    d.polygon([(p[0] * 0 + inset + (p[0] - 4) * (s - 2 * inset - 8) // (s - 8),
                inset + (p[1] - 4) * (s - 2 * inset - 8) // (s - 8)) for p in oct_outer],
              outline=STEEL_LIGHT)

    # энергокольцо
    img.alpha_composite(glow(s, [(c, c, 30, (60, 190, 230, 90))], blur=8))
    d.ellipse([c - 26, c - 26, c + 26, c + 26], outline=CYAN_DARK, width=3)
    for start in (0, 90, 180, 270):
        d.arc([c - 26, c - 26, c + 26, c + 26], start + 8, start + 62, fill=CYAN, width=3)

    # центральная площадка
    d.ellipse([c - 18, c - 18, c + 18, c + 18], fill=(64, 72, 82, 255), outline=BLACK, width=2)
    d.ellipse([c - 8, c - 8, c + 8, c + 8], fill=CYAN_DARK)
    d.ellipse([c - 4, c - 4, c + 4, c + 4], fill=CYAN_PALE)

    # болты и вентиляция
    for ang in range(0, 360, 45):
        import math
        bx = c + int(38 * math.cos(math.radians(ang)))
        by = c + int(38 * math.sin(math.radians(ang)))
        d.ellipse([bx - 3, by - 3, bx + 3, by + 3], fill=(34, 39, 46, 255), outline=STEEL_LIGHT)
    for dy in (-30, 30):
        d.rectangle([c - 16, c + dy - 2, c + 16, c + dy + 2], fill=BLACK)
        d.rectangle([c - 16, c + dy - 1, c + 16, c + dy + 1], fill=(30, 36, 42, 255))
    save(img, path)


def turret_barrel(path: Path) -> None:
    """Ствол 96x96: двурельсовая пушка, смотрит ВВЕРХ (как все турели)."""
    s = TILE * 3
    c = s // 2
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # корпус ствола
    d.rectangle([c - 12, 10, c + 12, 62], fill=(62, 70, 80, 255), outline=BLACK, width=2)
    d.rectangle([c - 9, 14, c + 9, 58], fill=(48, 55, 63, 255))
    # рельсы с энергией
    for dx in (-6, 6):
        d.rectangle([c + dx - 1, 16, c + dx + 1, 56], fill=CYAN_DARK)
        d.rectangle([c + dx - 1, 20, c + dx + 1, 52], fill=CYAN)
    # дульный тормоз
    d.rectangle([c - 15, 4, c + 15, 18], fill=(56, 64, 74, 255), outline=BLACK, width=2)
    d.rectangle([c - 15, 9, c - 5, 13], fill=BLACK)
    d.rectangle([c + 5, 9, c + 15, 13], fill=BLACK)
    d.rectangle([c - 4, 6, c + 4, 16], fill=CYAN_PALE)
    # казённик
    d.rectangle([c - 17, 54, c + 17, 74], fill=(66, 74, 84, 255), outline=BLACK, width=2)
    for i in range(3):
        d.line([(c - 14, 58 + i * 5), (c + 14, 58 + i * 5)], fill=STEEL_LIGHT)
    # ось вращения
    d.ellipse([c - 13, c - 13, c + 13, c + 13], fill=(56, 64, 74, 255), outline=BLACK, width=2)
    d.ellipse([c - 5, c - 5, c + 5, c + 5], fill=CYAN)
    save(img, path)


def turret_heat(path: Path) -> None:
    """Слой нагрева: свечение у дула и в стволе."""
    s = TILE * 3
    c = s // 2
    img = glow(s, [(c, 14, 16, (140, 235, 255, 150)),
                   (c, 36, 10, (110, 210, 245, 90))], blur=7)
    save(img, path)


# ---------------------------------------------------------------- стена


def gel_wall(path: Path) -> None:
    """Студенистый блок 32x32: полупрозрачная толща геля в стальной раме."""
    img = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, TILE - 2, TILE - 2], fill=(58, 74, 86, 255), outline=BLACK, width=2)
    # толща геля
    d.rectangle([5, 5, TILE - 6, TILE - 6], fill=(88, 176, 200, 235), outline=(36, 64, 76, 255))
    d.rectangle([7, 7, TILE - 10, TILE - 12], fill=(132, 214, 236, 210))
    # пузыри и блик
    for cx, cy, r in [(10, 20, 2), (18, 12, 2), (21, 22, 3)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(200, 240, 255, 190))
    d.line([(7, 8), (TILE - 9, 8)], fill=(230, 250, 255, 220))
    # заклёпки по углам
    for cx, cy in [(4, 4), (TILE - 5, 4), (4, TILE - 5), (TILE - 5, TILE - 5)]:
        d.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=STEEL_LIGHT)
    save(img, path)


# ---------------------------------------------------------------- юнит


def drone(path: Path) -> None:
    """Гелевый дрон 64x64, смотрит ВВЕРХ (нос сверху)."""
    s = 64
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = s // 2

    # двигатели-сопла
    for dx in (-16, 16):
        d.rectangle([cx + dx - 5, 36, cx + dx + 5, 52], fill=(46, 52, 60, 255), outline=BLACK)
        d.ellipse([cx + dx - 4, 48, cx + dx + 4, 58], fill=CYAN_DARK)
        d.ellipse([cx + dx - 2, 50, cx + dx + 2, 56], fill=CYAN_PALE)

    # корпус
    hull = [(cx, 5), (cx + 12, 26), (cx + 9, 46), (cx - 9, 46), (cx - 12, 26)]
    d.polygon(hull, fill=(64, 72, 82, 255), outline=BLACK)
    d.polygon([(cx, 9), (cx + 7, 27), (cx + 5, 42), (cx - 5, 42), (cx - 7, 27)],
              fill=(82, 92, 104, 255))

    # кабина с гелем
    d.ellipse([cx - 5, 18, cx + 5, 30], fill=CYAN_DARK, outline=BLACK)
    d.ellipse([cx - 3, 20, cx + 3, 27], fill=CYAN)
    d.ellipse([cx - 2, 21, cx + 1, 24], fill=CYAN_PALE)

    # крылья-плавники
    for sx in (-1, 1):
        d.polygon([(cx + sx * 11, 24), (cx + sx * 22, 34), (cx + sx * 20, 40), (cx + sx * 10, 34)],
                  fill=(52, 60, 70, 255), outline=BLACK)
        d.line([(cx + sx * 12, 26), (cx + sx * 20, 35)], fill=CYAN)

    # носовой сенсор
    d.ellipse([cx - 2, 3, cx + 2, 7], fill=CYAN)
    save(img, path)


# ---------------------------------------------------------------- завод юнитов


def unit_factory(path: Path) -> None:
    """Завод юнитов 3x3: стальной корпус, чан с гелем, трубы."""
    s = TILE * 3
    c = s // 2
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([3, 3, s - 4, s - 4], fill=(58, 66, 76, 255), outline=BLACK, width=2)
    d.rectangle([7, 7, s - 8, s - 8], outline=STEEL_LIGHT)

    img.alpha_composite(glow(s, [(c, c, 26, (70, 200, 235, 90))], blur=8))
    d.ellipse([c - 22, c - 22, c + 22, c + 22], fill=(46, 62, 72, 255), outline=BLACK, width=2)
    d.ellipse([c - 17, c - 17, c + 17, c + 17], fill=(96, 186, 208, 255))
    d.ellipse([c - 10, c - 10, c + 10, c + 10], fill=(170, 232, 248, 255))
    d.ellipse([c - 4, c - 6, c + 4, c + 2], fill=(230, 250, 255, 255))

    # трубы к краям
    for y in (c - 4, c + 4):
        d.rectangle([14, y - 3, c - 20, y + 3], fill=(40, 46, 54, 255), outline=BLACK)
        d.rectangle([c + 20, y - 3, s - 15, y + 3], fill=(40, 46, 54, 255), outline=BLACK)
    # болты
    for bx, by in [(9, 9), (s - 10, 9), (9, s - 10), (s - 10, s - 10)]:
        d.ellipse([bx - 3, by - 3, bx + 3, by + 3], fill=(34, 39, 46, 255), outline=STEEL_LIGHT)
    save(img, path)


def main() -> int:
    sp = MOD / "sprites"

    # предметы и руда
    item_icon(sp / "items" / "gel-crystal.png")
    for i in range(1, 4):
        ore(sp / "blocks" / f"ore-gel-crystal{i}.png", seed=i)

    # машины
    machine(sp / "blocks" / "gel-kiln.png", (255, 190, 90, 255))
    machine(sp / "blocks" / "gel-press.png", (150, 240, 255, 255))

    # турель 3x3
    turret_base(sp / "blocks" / "gel-turret-base.png")
    turret_barrel(sp / "blocks" / "gel-turret.png")
    turret_heat(sp / "blocks" / "gel-turret-heat.png")

    # стена, юнит, завод
    gel_wall(sp / "blocks" / "gel-wall.png")
    unit_factory(sp / "blocks" / "gel-drone-factory.png")
    drone(sp / "units" / "gel-drone.png")

    for p in sorted(sp.rglob("*.png")):
        w, h = Image.open(p).size
        print(f"{p.relative_to(MOD)}  {w}x{h}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
