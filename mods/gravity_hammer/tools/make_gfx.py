#!/usr/bin/env python3
"""Генератор пиксель-арта для мода Gravity Hammer (Noita).

Рисует спрайты по сетке пикселей вручную расставленными примитивами,
без сглаживания: чистый пиксель-арт с тёмным контуром, как в Noita.

Запуск:  python3 mods/gravity_hammer/tools/make_gfx.py
"""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "files", "gfx")

# палитра в духе Noita: холодная сталь + золото + звёздная плазма
OUTLINE = (16, 17, 23, 255)
STEEL_D = (43, 48, 64, 255)
STEEL = (77, 85, 102, 255)
STEEL_L = (139, 151, 173, 255)
GOLD_D = (138, 104, 30, 255)
GOLD = (200, 162, 58, 255)
GOLD_L = (245, 214, 120, 255)
WOOD_D = (58, 40, 28, 255)
WOOD = (92, 64, 44, 255)
WOOD_L = (128, 92, 62, 255)
PLASMA_D = (34, 108, 160, 255)
PLASMA = (90, 200, 255, 255)
PLASMA_L = (190, 245, 255, 255)


def canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def rect(im, x0, y0, x1, y1, color):
    px = im.load()
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            if 0 <= x < im.width and 0 <= y < im.height:
                px[x, y] = color


def px_set(im, x, y, color):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.load()[x, y] = color


def outline(im, color=OUTLINE):
    """Жёсткий контур в 1 пиксель вокруг непрозрачных пикселей."""
    w, h = im.size
    src = im.load()
    res = im.copy()
    dst = res.load()
    for x in range(w):
        for y in range(h):
            if src[x, y][3] != 0:
                continue
            near = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 200:
                    near = True
                    break
            if near:
                dst[x, y] = color
    return res


def hammer_28():
    im = canvas(28, 28)

    # --- рукоять (с лёгким сужением и обмоткой) ---
    rect(im, 12, 10, 15, 24, WOOD)
    rect(im, 12, 10, 12, 24, WOOD_D)
    rect(im, 15, 10, 15, 24, WOOD_L)
    for y in (13, 14, 19, 20):
        rect(im, 12, y, 15, y, GOLD_D)
        px_set(im, 15, y, GOLD)
    # пара царапин на рукояти
    px_set(im, 14, 16, WOOD_D)
    px_set(im, 13, 22, WOOD_D)

    # --- навершие ---
    rect(im, 10, 25, 17, 26, STEEL)
    rect(im, 10, 25, 17, 25, STEEL_L)
    rect(im, 10, 26, 17, 26, STEEL_D)
    rect(im, 13, 27, 14, 27, GOLD)          # шип-противовес

    # --- голова: основной блок со срезанными углами ---
    rect(im, 4, 3, 23, 3, STEEL_L)
    rect(im, 3, 4, 24, 8, STEEL)
    rect(im, 4, 9, 23, 9, STEEL_D)
    # фаска-блик по верхней кромке
    rect(im, 5, 4, 22, 4, STEEL_L)
    # нижняя тень
    rect(im, 5, 8, 22, 8, STEEL_D)
    # левая боевая грань (клин)
    rect(im, 1, 5, 2, 7, STEEL)
    px_set(im, 0, 6, STEEL_D)
    px_set(im, 2, 5, STEEL_L)
    # правый противовес
    rect(im, 25, 5, 26, 7, STEEL_D)
    px_set(im, 26, 4, STEEL)
    px_set(im, 27, 6, GOLD_D)
    # заклёпки
    for bx in (5, 22):
        px_set(im, bx, 5, GOLD_L)
        px_set(im, bx, 7, GOLD_D)
    # золотые руны по бокам: вертикальный штрих с перекладиной
    for cx in (7, 20):
        rect(im, cx, 4, cx, 8, GOLD_D)
        rect(im, cx, 5, cx + 1, 6, GOLD)
        px_set(im, cx, 4, GOLD_L)
        px_set(im, cx + 1, 7, GOLD_D)
    # центральное плазменное ядро
    rect(im, 12, 4, 15, 8, STEEL_D)
    rect(im, 13, 5, 14, 7, PLASMA_D)
    rect(im, 13, 5, 14, 6, PLASMA)
    px_set(im, 14, 5, PLASMA_L)
    px_set(im, 13, 6, PLASMA_L)
    px_set(im, 12, 4, PLASMA_D)
    px_set(im, 15, 8, PLASMA_D)
    # искры, вырывающиеся из металла
    px_set(im, 9, 3, PLASMA)
    px_set(im, 18, 9, PLASMA)
    px_set(im, 3, 9, PLASMA_D)
    px_set(im, 24, 3, PLASMA_D)
    # сколы — только тенью, без «дыр»
    px_set(im, 6, 8, STEEL_D)
    px_set(im, 21, 4, STEEL_D)

    return outline(im)


def icon_16():
    """Иконка заклинания: 16x16, как ванильные карточки."""
    im = canvas(16, 16)

    # рукоять
    rect(im, 7, 7, 8, 14, WOOD)
    rect(im, 7, 7, 7, 14, WOOD_D)
    rect(im, 8, 7, 8, 14, WOOD_L)
    for y in (9, 12):
        rect(im, 7, y, 8, y, GOLD_D)

    # голова
    rect(im, 2, 2, 13, 6, STEEL)
    rect(im, 2, 2, 13, 2, STEEL_L)
    rect(im, 2, 6, 13, 6, STEEL_D)
    rect(im, 2, 3, 2, 5, STEEL_L)
    rect(im, 13, 3, 13, 5, STEEL_D)
    # инкрустация
    rect(im, 4, 3, 4, 4, GOLD)
    rect(im, 11, 3, 11, 4, GOLD)
    # руна
    rect(im, 7, 3, 8, 5, PLASMA_D)
    rect(im, 7, 3, 8, 4, PLASMA)
    px_set(im, 8, 3, PLASMA_L)
    # навершие
    rect(im, 6, 15, 9, 15, STEEL_D)
    # искры
    px_set(im, 1, 4, PLASMA)
    px_set(im, 14, 4, PLASMA_D)
    px_set(im, 5, 1, PLASMA_L)
    px_set(im, 10, 1, PLASMA)

    return outline(im)


def main():
    os.makedirs(OUT, exist_ok=True)
    big = hammer_28()
    big.save(os.path.join(OUT, "hammer.png"))
    icon = icon_16()
    icon.save(os.path.join(OUT, "icon_gravity_hammer.png"))
    print("hammer.png", big.size, "| icon_gravity_hammer.png", icon.size)

    # превью x8 — для README (в игру не грузится)
    docs = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs")
    os.makedirs(docs, exist_ok=True)
    sheet = Image.new("RGBA", (28 * 8 + 16 * 8 + 48, 28 * 8 + 16), (24, 22, 28, 255))
    sheet.paste(big.resize((big.width * 8, big.height * 8), Image.NEAREST), (16, 8))
    sheet.paste(icon.resize((icon.width * 8, icon.height * 8), Image.NEAREST), (28 * 8 + 32, 8))
    sheet.save(os.path.join(docs, "preview.png"))
    print("docs/preview.png", sheet.size)


if __name__ == "__main__":
    main()
