#!/usr/bin/env python3
"""Пиксель-арт архимага-союзника (Noita-стиль).

Рисует покадрово вручную расставленными примитивами: 32x32, без сглаживания,
жёсткий контур в 1 px, ограниченная палитра. Кадры анимации — отдельные PNG,
в моде они переключаются через несколько SpriteComponent.

Запуск: python3 mods/archmage_ally/tools/make_gfx.py
"""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "files", "gfx")

OUTLINE = (14, 13, 19, 255)
ROBE_D = (34, 26, 51, 255)
ROBE = (58, 45, 88, 255)
ROBE_L = (94, 74, 134, 255)
ROBE_XL = (132, 108, 176, 255)
GOLD_D = (122, 92, 32, 255)
GOLD = (201, 162, 58, 255)
GOLD_L = (246, 216, 126, 255)
SHADOW = (16, 12, 24, 255)
SKIN = (206, 178, 150, 255)
SKIN_D = (150, 122, 100, 255)
CYAN_D = (34, 104, 152, 255)
CYAN = (94, 206, 255, 255)
CYAN_L = (206, 248, 255, 255)
WHITE = (255, 255, 255, 255)


def canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def rect(im, x0, y0, x1, y1, color):
    px = im.load()
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            if 0 <= x < im.width and 0 <= y < im.height:
                px[x, y] = color


def pset(im, x, y, color):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.load()[x, y] = color


def pget(im, x, y):
    if 0 <= x < im.width and 0 <= y < im.height:
        return im.load()[x, y]
    return (0, 0, 0, 0)


def disc(im, cx, cy, r, color):
    px = im.load()
    for x in range(cx - r, cx + r + 1):
        for y in range(cy - r, cy + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * 0.4:
                if 0 <= x < im.width and 0 <= y < im.height:
                    px[x, y] = color


def outline(im, color=OUTLINE):
    w, h = im.size
    src = im.load()
    res = im.copy()
    dst = res.load()
    for x in range(w):
        for y in range(h):
            if src[x, y][3] != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 200:
                    dst[x, y] = color
                    break
    return res


def mage(bob=0, hem=0, orb=2, eyes=1, cast=False):
    """32x32 архимаг: капюшон, свечение глаз, руны, парящая сфера."""
    im = canvas(32, 32)
    d = bob  # вертикальное покачивание

    if not cast:
        # ---------- капюшон ----------
        rect(im, 11, 3 + d, 20, 4 + d, ROBE)
        rect(im, 10, 4 + d, 21, 5 + d, ROBE)
        rect(im, 9, 5 + d, 22, 8 + d, ROBE)
        rect(im, 10, 9 + d, 21, 10 + d, ROBE_D)
        rect(im, 12, 3 + d, 19, 3 + d, ROBE_L)
        pset(im, 11, 3 + d, ROBE_XL)
        pset(im, 20, 3 + d, ROBE_XL)
        # тень лица
        rect(im, 12, 6 + d, 19, 9 + d, SHADOW)
        # глаза
        if eyes:
            pset(im, 13, 7 + d, CYAN_L)
            pset(im, 14, 7 + d, CYAN)
            pset(im, 17, 7 + d, CYAN)
            pset(im, 18, 7 + d, CYAN_L)
        else:
            pset(im, 13, 7 + d, CYAN_D)
            pset(im, 14, 7 + d, CYAN_D)
            pset(im, 17, 7 + d, CYAN_D)
            pset(im, 18, 7 + d, CYAN_D)
        # золотая окантовка капюшона
        rect(im, 11, 5 + d, 11, 6 + d, GOLD_D)
        rect(im, 20, 5 + d, 20, 6 + d, GOLD_D)
        pset(im, 10, 8 + d, GOLD)
        pset(im, 21, 8 + d, GOLD)

        # ---------- плечи и мантия ----------
        rect(im, 8, 10 + d, 23, 12 + d, ROBE)
        rect(im, 8, 10 + d, 8, 12 + d, ROBE_D)
        rect(im, 23, 10 + d, 23, 12 + d, ROBE_D)
        rect(im, 9, 10 + d, 22, 10 + d, ROBE_L)
        # золотые эполеты
        rect(im, 9, 11 + d, 10, 12 + d, GOLD)
        rect(im, 21, 11 + d, 22, 12 + d, GOLD)
        pset(im, 9, 11 + d, GOLD_L)
        pset(im, 22, 11 + d, GOLD_L)

        # ---------- тело мантии ----------
        rect(im, 10, 13 + d, 21, 22 + d, ROBE)
        rect(im, 10, 13 + d, 10, 22 + d, ROBE_D)
        rect(im, 21, 13 + d, 21, 22 + d, ROBE_D)
        rect(im, 11, 13 + d, 13, 21 + d, ROBE_L)      # блик ткани
        # руническая цепь на груди
        rect(im, 15, 13 + d, 16, 17 + d, GOLD_D)
        rect(im, 15, 14 + d, 16, 16 + d, GOLD)
        pset(im, 15, 15 + d, GOLD_L)
        pset(im, 15, 18 + d, CYAN)
        pset(im, 16, 18 + d, CYAN_D)

        # ---------- руки ----------
        rect(im, 8, 14 + d, 9, 18 + d, ROBE)
        rect(im, 22, 14 + d, 23, 18 + d, ROBE)
        pset(im, 9, 18 + d, SKIN_D)
        pset(im, 22, 18 + d, SKIN_D)
        pset(im, 8, 15 + d, ROBE_L)
        pset(im, 23, 15 + d, ROBE_L)

        # ---------- подол ----------
        rect(im, 9, 23 + d, 22, 26 + d, ROBE)
        rect(im, 8, 24 + d, 23, 26 + d, ROBE)
        rect(im, 8, 26 + d, 23, 26 + d, ROBE_D)
        # рваный край с покачиванием
        for i, x in enumerate(range(8, 24, 2)):
            h = 1 + ((i + hem) % 2)
            rect(im, x, 27 + d, x + 1, 26 + d + h, ROBE_D if i % 2 else ROBE)
        pset(im, 9, 24 + d, GOLD_D)
        pset(im, 22, 24 + d, GOLD_D)

        # ---------- сфера в руках ----------
        ox, oy = 15, 22 + d
        disc(im, ox, oy, orb, CYAN_D)
        disc(im, ox, oy, orb - 1, CYAN)
        pset(im, ox, oy - 1, CYAN_L)
        pset(im, ox + 1, oy, WHITE)

        # искры вокруг
        pset(im, 6, 9 + d, CYAN_D)
        pset(im, 25, 13 + d, CYAN_D)
        pset(im, 5, 20 + d, CYAN)
        pset(im, 26, 21 + d, CYAN_D)
        pset(im, 12, 2 + d, CYAN_D)
        pset(im, 19, 2 + d, CYAN)

    else:
        # кадр каста = обычная поза + вспышка силы поверх (силуэт не ломается)
        pass

    return outline(im)


def mage_cast():
    """Кадр каста: обычная поза плюс вспышка силы — силуэт остаётся целым."""
    im = mage(bob=0, hem=0, orb=3, eyes=1)

    # сияние над головой
    disc(im, 16, 1, 3, CYAN_D)
    disc(im, 16, 1, 2, CYAN)
    pset(im, 16, 0, WHITE)
    pset(im, 17, 1, CYAN_L)

    # столб света по рунической цепи
    for y in range(13, 20):
        pset(im, 15, y, CYAN)
    pset(im, 15, 15, WHITE)

    # вспышка сферы
    disc(im, 15, 22, 4, CYAN_D)
    disc(im, 15, 22, 3, CYAN)
    pset(im, 15, 21, WHITE)
    pset(im, 14, 22, CYAN_L)

    # искры по сторонам
    pset(im, 4, 12, CYAN)
    pset(im, 27, 12, CYAN)
    pset(im, 3, 19, CYAN_D)
    pset(im, 28, 19, CYAN_D)
    pset(im, 6, 25, CYAN_L)
    pset(im, 25, 25, CYAN)

    return im


def bolt():
    """Снаряд: 10x10 сгусток звёздной плазмы."""
    im = canvas(10, 10)
    disc(im, 5, 5, 3, CYAN_D)
    disc(im, 5, 5, 2, CYAN)
    pset(im, 5, 5, WHITE)
    pset(im, 5, 4, CYAN_L)
    pset(im, 4, 5, CYAN_L)
    pset(im, 2, 3, CYAN_D)
    pset(im, 7, 7, CYAN_D)
    pset(im, 8, 2, CYAN)
    return outline(im)


def icon():
    """Иконка заклинания 16x16: мини-маг."""
    im = canvas(16, 16)
    rect(im, 5, 1, 10, 2, ROBE)
    rect(im, 4, 3, 11, 5, ROBE)
    rect(im, 6, 3, 9, 4, SHADOW)
    pset(im, 6, 3, CYAN_L)
    pset(im, 9, 3, CYAN_L)
    rect(im, 4, 6, 11, 7, ROBE_L)
    rect(im, 5, 8, 10, 12, ROBE)
    rect(im, 7, 7, 8, 10, GOLD)
    rect(im, 3, 8, 4, 9, ROBE)
    rect(im, 11, 8, 12, 9, ROBE)
    disc(im, 8, 13, 1, CYAN)
    pset(im, 8, 13, WHITE)
    pset(im, 1, 5, CYAN_D)
    pset(im, 14, 10, CYAN_D)
    pset(im, 2, 12, CYAN)
    pset(im, 13, 3, CYAN)
    return outline(im)


def main():
    os.makedirs(OUT, exist_ok=True)

    frames = [
        mage(bob=0, hem=0, orb=2, eyes=1),
        mage(bob=-1, hem=1, orb=2, eyes=0),
        mage(bob=0, hem=1, orb=3, eyes=1),
        mage(bob=1, hem=0, orb=2, eyes=0),
    ]
    for i, f in enumerate(frames):
        f.save(os.path.join(OUT, "archmage_%d.png" % i))
    mage_cast().save(os.path.join(OUT, "archmage_cast.png"))
    bolt().save(os.path.join(OUT, "bolt.png"))
    icon().save(os.path.join(OUT, "icon_archmage.png"))

    docs = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs")
    os.makedirs(docs, exist_ok=True)
    sheet = Image.new("RGBA", (32 * 5 * 5 + 60, 32 * 5 + 30), (22, 19, 30, 255))
    for i, f in enumerate(frames + [mage_cast()]):
        sheet.paste(f.resize((160, 160), Image.NEAREST), (10 + i * 165, 10))
    sheet.save(os.path.join(docs, "archmage_preview.png"))
    print("готово: 4 кадра + каст + снаряд + иконка; превью docs/archmage_preview.png")


if __name__ == "__main__":
    main()
