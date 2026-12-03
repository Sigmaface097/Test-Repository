#!/usr/bin/env python3
"""Пиксель-арт джокера «Grey Reversal» для Balatro (стиль игры).

Джокер в Balatro — это спрайт 71x95, который целиком является картой:
скруглённая рамка, фон-градиент и арт по центру. Рисуем всё кодом,
без чужих ассетов: жёсткий контур, ограниченная палитра, дизеринг.

Запуск: python3 mods/grey_reversal/tools/make_gfx.py
"""
import os
import math
import random

from PIL import Image

HERE = os.path.dirname(__file__)
MOD = os.path.normpath(os.path.join(HERE, ".."))

W, H = 71, 95

# --- палитра: серый «негатив», как у negative-карт в игре ---
BLACK = (10, 10, 13, 255)
INK = (18, 18, 22, 255)
CARD_D = (26, 26, 31, 255)
CARD = (38, 38, 45, 255)
CARD_L = (54, 54, 63, 255)
FRAME_D = (12, 12, 15, 255)
FRAME = (128, 128, 140, 255)
FRAME_L = (205, 205, 216, 255)
BONE_D = (108, 108, 120, 255)
BONE = (168, 168, 180, 255)
BONE_L = (219, 219, 228, 255)
WHITE = (245, 245, 250, 255)
VOID = (6, 6, 9, 255)
GLOW = (150, 220, 255, 255)


def canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def px(im, x, y, c):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.load()[x, y] = c


def get(im, x, y):
    if 0 <= x < im.width and 0 <= y < im.height:
        return im.load()[x, y]
    return (0, 0, 0, 0)


def rect(im, x0, y0, x1, y1, c):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            px(im, x, y, c)


def disc(im, cx, cy, r, c):
    for x in range(int(cx - r - 1), int(cx + r + 2)):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * 0.5:
                px(im, x, y, c)


def rounded_mask(w, h, radius):
    """Маска скруглённого прямоугольника (карта)."""
    m = Image.new("L", (w, h), 0)
    d = m.load()
    for y in range(h):
        for x in range(w):
            # расстояние до ближайшего «углового» центра
            cx = min(max(x, radius), w - 1 - radius)
            cy = min(max(y, radius), h - 1 - radius)
            if (x - cx) ** 2 + (y - cy) ** 2 <= radius * radius:
                d[x, y] = 255
    return m


def outline(layer, color, thickness=1):
    """Жёсткий контур вокруг непрозрачных пикселей слоя."""
    w, h = layer.size
    out = layer.copy()
    src = layer.load()
    dst = out.load()
    for _ in range(thickness):
        adds = []
        for x in range(w):
            for y in range(h):
                if src[x, y][3] > 0:
                    continue
                near = False
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 128:
                        near = True
                        break
                if near:
                    adds.append((x, y))
        for x, y in adds:
            dst[x, y] = color
        src = out.load()
    return out


def card_background(im):
    """Фон карты: холодный серый градиент + дизеринг + виньетка."""
    d = im.load()
    for y in range(H):
        for x in range(W):
            t = y / (H - 1)
            base = 26 + int(16 * (1 - t))
            # дизеринг «бумаги»
            n = random.choice((0, 0, 0, 1, -1))
            v = base + n
            d[x, y] = (v, v, v + 4, 255)

    # виньетка по краям
    for y in range(H):
        for x in range(W):
            edge = min(x, y, W - 1 - x, H - 1 - y)
            if edge < 10:
                k = (10 - edge) / 10.0
                r, g, b, a = d[x, y]
                d[x, y] = (int(r * (1 - 0.35 * k)), int(g * (1 - 0.35 * k)), int(b * (1 - 0.3 * k)), 255)

    # верхняя «подсветка» карты
    for y in range(4, 12):
        for x in range(W):
            r, g, b, a = d[x, y]
            d[x, y] = (min(255, r + 3), min(255, g + 3), min(255, b + 4), 255)


def frame(im):
    """Рамка карты в духе Balatro: светлая кромка + тёмная внутренняя линия."""
    mask = rounded_mask(W, H, 7)
    m = mask.load()
    d = im.load()

    # внешняя светлая кромка
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                continue
            near_edge = False
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < W and 0 <= ny < H) or m[nx, ny] == 0:
                    near_edge = True
                    break
            if near_edge:
                d[x, y] = FRAME_L
            elif min(x, y, W - 1 - x, H - 1 - y) < 5:
                d[x, y] = FRAME_D
            elif min(x, y, W - 1 - x, H - 1 - y) < 6:
                d[x, y] = FRAME

    # тонкая тёмная линия внутри рамки
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                continue
            if min(x, y, W - 1 - x, H - 1 - y) == 6:
                d[x, y] = (10, 10, 13, 255)

    # маска: всё за пределами скругления — прозрачное
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                d[x, y] = (0, 0, 0, 0)


def skull_art():
    """Череп-негатив: глубокие глазницы со свечением, скулы, крошащаяся в пустоту челюсть."""
    art = canvas(W, H)
    random.seed(7)

    cx, cy = 35, 34

    # холодная подсветка за черепом (глубина, «негатив»)
    for r in range(34, 14, -1):
        a = int(46 * (34 - r) / 20.0)
        for i in range(240):
            ang = i / 240.0 * math.tau
            x = int(cx + math.cos(ang) * r)
            y = int(cy - 3 + math.sin(ang) * r * 0.98)
            if get(art, x, y)[3] == 0:
                px(art, x, y, (30, 38, 48, a))

    # --- черепная коробка ---
    disc(art, cx, cy - 12, 11, BONE)                         # свод
    rect(art, cx - 12, cy - 12, cx + 12, cy - 4, BONE)       # лоб
    rect(art, cx - 11, cy - 4, cx + 11, cy - 1, BONE_D)      # скулы в тень

    # свет сверху-слева: тонкая дуга по кромке
    for i in range(46):
        ang = math.pi * (0.62 + i / 46.0 * 0.55)
        for rr in (10.0, 9.0):
            x = int(cx + math.cos(ang) * rr)
            y = int(cy - 12 + math.sin(ang) * rr)
            if get(art, x, y)[1] >= BONE[0] - 1 and get(art, x, y)[3] > 0:
                px(art, x, y, BONE_L)
    rect(art, cx - 11, cy - 11, cx - 10, cy - 4, BONE_L)
    # тень — узкая полоса по нижне-правому краю
    for i in range(6):
        px(art, cx + 11 - i, cy - 9 + i, BONE_D)
        px(art, cx + 12 - i, cy - 9 + i, BONE_D)
    rect(art, cx + 1, cy - 2, cx + 10, cy - 2, BONE_D)
    # скуловые выступы
    px(art, cx - 13, cy - 5, BONE); px(art, cx - 13, cy - 4, BONE_D)
    px(art, cx + 13, cy - 5, BONE_D); px(art, cx + 13, cy - 4, BONE_D)

    # надбровная дуга с тенью под ней
    rect(art, cx - 10, cy - 12, cx + 10, cy - 12, BONE_D)
    rect(art, cx - 10, cy - 11, cx + 10, cy - 11, (128, 128, 140, 255))

    # --- глазницы: провал + свечение по краю ---
    for ex in (cx - 6, cx + 6):
        rect(art, ex - 3, cy - 10, ex + 3, cy - 5, VOID)
        rect(art, ex - 2, cy - 11, ex + 2, cy - 11, VOID)
        rect(art, ex - 2, cy - 4, ex + 2, cy - 4, VOID)
        # впадина вокруг глазницы
        px(art, ex - 4, cy - 10, (86, 86, 98, 255))
        px(art, ex + 4, cy - 10, (86, 86, 98, 255))
        # зрачок-искра
        px(art, ex, cy - 8, WHITE)
        px(art, ex, cy - 7, GLOW)
        px(art, ex - 1, cy - 8, GLOW)

    # --- нос ---
    px(art, cx, cy - 4, VOID)
    px(art, cx - 1, cy - 3, VOID)
    px(art, cx + 1, cy - 3, VOID)

    # --- верхняя челюсть с зубами ---
    rect(art, cx - 11, cy - 2, cx + 11, cy, BONE_D)
    rect(art, cx - 9, cy + 1, cx + 9, cy + 4, BONE)
    rect(art, cx - 9, cy + 1, cx - 8, cy + 4, BONE_L)
    rect(art, cx + 8, cy + 1, cx + 9, cy + 4, BONE_D)
    for tx in range(cx - 7, cx + 8, 3):
        rect(art, tx, cy + 1, tx, cy + 3, VOID)

    # --- трещины по черепу ---
    crack = [(cx - 12, cy - 15), (cx - 11, cy - 13), (cx - 10, cy - 11), (cx - 9, cy - 10),
             (cx - 8, cy - 12), (cx - 7, cy - 14)]
    for x, y in crack:
        px(art, x, y, INK)
    for i in range(5):
        px(art, cx + 11 - i, cy - 16 + i, INK)

    # --- челюсть крошится в пустоту ---
    frag_y = cy + 5
    for row in range(7):
        y = frag_y + row
        density = 0.95 - row * 0.12
        half = 8 - row
        if half <= 0:
            break
        for x in range(cx - half, cx + half + 1):
            if random.random() < density:
                c = BONE if row < 2 else (BONE_D if row < 5 else (96, 96, 108, 255))
                if random.random() < 0.18:
                    c = VOID
                px(art, x, y, c)

    # осколки: сужающийся книзу конус
    for row in range(14):
        y = cy + 12 + row
        half = max(1, 8 - row // 2)
        count = max(1, 5 - row // 3)
        for _ in range(count):
            x = cx + random.randint(-half, half)
            c = random.choice((BONE_D, (96, 96, 108, 255), (72, 72, 84, 255), (56, 56, 66, 255)))
            px(art, x, y, c)

    # --- шевроны «реверс» понизу ---
    for k, oy in enumerate((30, 35)):
        ay = cy + oy
        col = FRAME if k == 0 else (120, 120, 132, 255)
        for i in range(7):
            px(art, cx - 7 + i, ay + i, col)
            px(art, cx + 7 - i, ay + i, col)

    return outline(art, BLACK, 1)


def joker():
    im = canvas(W, H)
    card_background(im)
    frame(im)
    art = skull_art()

    # накладываем арт по центру
    im.alpha_composite(art, (0, 0))

    # «негативная» полоса-градиент сверху (как у negative-редакции)
    d = im.load()
    for y in range(6, 10):
        for x in range(6, W - 6):
            if d[x, y][3] == 0:
                continue
            k = (10 - y) / 4.0
            r, g, b, a = d[x, y]
            d[x, y] = (int(r * (1 - 0.25 * k)), int(g * (1 - 0.25 * k)), int(b * (1 - 0.2 * k) + 10 * k), 255)
    return im


def mod_icon():
    """Иконка мода для менеджера модов: череп в сером круге (32x32 -> апскейл)."""
    size = 32
    im = canvas(size, size)

    # скруглённая «карта»
    for x in range(size):
        for y in range(size):
            cx_ = min(max(x, 5), size - 1 - 5)
            cy_ = min(max(y, 5), size - 1 - 5)
            if (x - cx_) ** 2 + (y - cy_) ** 2 <= 25:
                t = y / size
                v = int(30 + 22 * (1 - t))
                px(im, x, y, (v, v, v + 5, 255))

    # рамка
    for x in range(size):
        for y in range(size):
            if get(im, x, y)[3] == 0:
                continue
            edge = False
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                n = get(im, x + dx, y + dy)
                if n[3] == 0:
                    edge = True
            if edge:
                px(im, x, y, FRAME_L)

    # череп — крупно, на всю иконку
    cx, cy = 16, 14
    disc(im, cx, cy - 3, 7, BONE)
    rect(im, cx - 7, cy - 3, cx + 7, cy + 2, BONE)
    rect(im, cx - 6, cy - 6, cx - 2, cy - 5, BONE_L)
    rect(im, cx + 3, cy - 1, cx + 7, cy + 2, BONE_D)
    rect(im, cx - 3, cy - 4, cx - 1, cy - 1, VOID)
    rect(im, cx + 1, cy - 4, cx + 3, cy - 1, VOID)
    px(im, cx - 2, cy - 3, WHITE)
    px(im, cx + 2, cy - 3, WHITE)
    px(im, cx, cy + 1, VOID)
    rect(im, cx - 4, cy + 3, cx + 4, cy + 6, BONE)
    for tx in range(cx - 3, cx + 4, 2):
        rect(im, tx, cy + 3, tx, cy + 6, VOID)

    im = outline(im, BLACK, 1)
    return im


def main():
    for sub in ("assets/1x", "assets/2x"):
        os.makedirs(os.path.join(MOD, sub), exist_ok=True)

    j = joker()
    j.save(os.path.join(MOD, "assets", "1x", "jokers.png"))
    j.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(MOD, "assets", "2x", "jokers.png"))

    ic = mod_icon()
    ic.resize((256, 256), Image.NEAREST).save(os.path.join(MOD, "assets", "1x", "icon.png"))

    docs = os.path.normpath(os.path.join(MOD, "..", "..", "docs"))
    os.makedirs(docs, exist_ok=True)
    sheet = Image.new("RGBA", (71 * 4 + 32 * 6 + 60, 95 * 4 + 32), (18, 16, 22, 255))
    sheet.alpha_composite(j.resize((71 * 4, 95 * 4), Image.NEAREST), (16, 16))
    sheet.alpha_composite(ic.resize((32 * 6, 32 * 6), Image.NEAREST), (71 * 4 + 40, 16))
    sheet.save(os.path.join(docs, "joker_preview.png"))
    print("готово: assets/1x/jokers.png, assets/2x/jokers.png, assets/1x/icon.png, docs/joker_preview.png")


if __name__ == "__main__":
    main()
