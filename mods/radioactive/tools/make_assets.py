#!/usr/bin/env python3
"""Пиксель-арт мода «Radioactive»: оверлей энхансмента, три джокера, иконка.

Всё рисуется кодом по сетке 71x95 (размер карты в Balatro), без чужих ассетов.
Запуск: python3 mods/radioactive/tools/make_assets.py
"""
import math
import os
import random

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, ".."))
W, H = 71, 95

# --- палитра «радиоактив» ---
VOID = (6, 10, 8, 255)
INK = (10, 18, 12, 255)
DARK = (18, 34, 24, 255)
MID = (44, 92, 52, 255)
GREEN_D = (58, 130, 64, 255)
GREEN = (118, 214, 74, 255)
GREEN_L = (196, 255, 120, 255)
ACID = (226, 255, 170, 255)
WHITE = (250, 255, 240, 255)
FRAME_L = (208, 220, 205, 255)
FRAME_D = (12, 16, 14, 255)


def canvas(w=W, h=H):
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


def outline(layer, color, thickness=1):
    out = layer.copy()
    src = layer.load()
    dst = out.load()
    for _ in range(thickness):
        adds = []
        for x in range(layer.width):
            for y in range(layer.height):
                if src[x, y][3] > 0:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < layer.width and 0 <= ny < layer.height and src[nx, ny][3] > 128:
                        adds.append((x, y))
                        break
        for x, y in adds:
            dst[x, y] = color
        src = out.load()
    return out


def rounded_rect(im, x0, y0, x1, y1, radius, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            cx = min(max(x, x0 + radius), x1 - radius)
            cy = min(max(y, y0 + radius), y1 - radius)
            if (x - cx) ** 2 + (y - cy) ** 2 <= radius * radius:
                px(im, x, y, c)


def rounded_mask(w, h, radius):
    m = Image.new("L", (w, h), 0)
    d = m.load()
    for y in range(h):
        for x in range(w):
            cx = min(max(x, radius), w - 1 - radius)
            cy = min(max(y, radius), h - 1 - radius)
            if (x - cx) ** 2 + (y - cy) ** 2 <= radius * radius:
                d[x, y] = 255
    return m


# --------------------------------------------------------------------- значки
def trefoil(im, cx, cy, r, col=GREEN, dark=VOID):
    """Знак радиации: три сектора вокруг центра."""
    disc(im, cx, cy, max(1, r // 4), col)
    for k in range(3):
        ang = -math.pi / 2 + k * (2 * math.pi / 3)
        for i in range(80):
            a = ang + (i / 80.0 - 0.5) * 1.05
            for rr in range(max(2, r // 2), r + 1):
                x = int(cx + math.cos(a) * rr)
                y = int(cy + math.sin(a) * rr)
                px(im, x, y, col)
    # вырезы между секторами
    for k in range(3):
        ang = -math.pi / 2 + math.pi / 3 + k * (2 * math.pi / 3)
        for rr in range(1, r + 1):
            x = int(cx + math.cos(ang) * rr)
            y = int(cy + math.sin(ang) * rr)
            px(im, x, y, (0, 0, 0, 0))


# --------------------------------------------------- энхансмент: оверлей карты
def enhancement():
    """Зелёная «заражённая» плёнка, свечение и значок токсичности внизу слева."""
    im = canvas()
    mask = rounded_mask(W, H, 6)
    m = mask.load()

    # мягкая зелёная заливка, плотнее к краям (эффект свечения карты)
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                continue
            edge = min(x, y, W - 1 - x, H - 1 - y)
            if edge < 9:
                a = int(16 + (9 - edge) * 8)
                px(im, x, y, (92, 214, 108, min(104, a)))
            elif y % 6 == 0:
                px(im, x, y, (70, 178, 88, 12))

    # светящаяся рамка
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                continue
            edge = min(x, y, W - 1 - x, H - 1 - y)
            if edge == 3:
                px(im, x, y, (140, 255, 130, 120))
            elif edge == 4:
                px(im, x, y, (90, 210, 110, 70))

    # ореол вокруг значка токсичности
    for r in range(15, 0, -1):
        alpha = int(8 + (15 - r) * 3)
        for i in range(140):
            ang = i / 140.0 * math.tau
            gx = int(11 + math.cos(ang) * r)
            gy = int(H - 13 + math.sin(ang) * r)
            if 0 <= gx < W and 0 <= gy < H and m[gx, gy] and im.load()[gx, gy][3] < 60:
                px(im, gx, gy, (110, 230, 120, min(70, alpha)))

    # значок токсичности
    ic = canvas(17, 17)
    disc(ic, 8, 8, 7, (16, 30, 18, 235))
    trefoil(ic, 8, 8, 5, GREEN_L)
    ic = outline(ic, VOID, 1)
    im.alpha_composite(ic, (3, H - 21))

    return im


def card_bg(tint=(26, 40, 30), glow=True):
    im = canvas()
    mask = rounded_mask(W, H, 7)
    d = im.load()
    m = mask.load()
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                continue
            t = y / (H - 1)
            v = 0.75 + 0.25 * (1 - t)
            base = (int(tint[0] * v), int(tint[1] * v), int(tint[2] * v))
            n = random.choice((0, 0, 1, -1))
            d[x, y] = (base[0] + n, base[1] + n, base[2] + n, 255)

    # рамка
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                continue
            edge = min(x, y, W - 1 - x, H - 1 - y)
            if edge < 2:
                d[x, y] = FRAME_L
            elif edge < 4:
                d[x, y] = FRAME_D
            elif edge == 4:
                d[x, y] = (36, 58, 42, 255)
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                d[x, y] = (0, 0, 0, 0)
    return im


def blend(im, x, y, c):
    if not (0 <= x < im.width and 0 <= y < im.height):
        return
    d = im.load()
    r, g, b, _ = d[x, y]
    cr, cg, cb, ca = c
    a = ca / 255.0
    d[x, y] = (int(cr * a + r * (1 - a)), int(cg * a + g * (1 - a)),
               int(cb * a + b * (1 - a)), 255)


def glow(im, cx, cy, r, col, strength=0.5, power=2.0):
    """Мягкое радиальное свечение: попиксельная альфа, без «кольчатых» артефактов."""
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            dist = math.hypot(x - cx, y - cy)
            if dist > r:
                continue
            a = int(255 * strength * (1 - dist / r) ** power)
            if a > 0:
                blend(im, x, y, (col[0], col[1], col[2], a))


def circle_ring(im, cx, cy, r, col, thickness=1):
    steps = max(24, int(7 * r))
    for i in range(steps):
        ang = i / steps * math.tau
        for t in range(thickness):
            px(im, int(cx + math.cos(ang) * (r - t)), int(cy + math.sin(ang) * (r - t)), col)


def arc(im, cx, cy, r, a0, a1, col, thickness=1, squash=1.0):
    steps = max(12, int(abs(a1 - a0) * 18))
    for i in range(steps + 1):
        ang = a0 + (a1 - a0) * i / steps
        for t in range(thickness):
            x = int(cx + math.cos(ang) * (r - t))
            y = int(cy + math.sin(ang) * (r - t) * squash)
            px(im, x, y, col)


# --------------------------------------------------------------- джокер: Meltdown
def joker_meltdown():
    """Оплавленное ядро: мягкое свечение, расплав и трещины."""
    im = card_bg((18, 32, 24))
    cx, cy = 35, 45

    glow(im, cx, cy, 27, GREEN_D, strength=0.42, power=2.4)
    glow(im, cx, cy + 2, 15, GREEN, strength=0.55, power=2.0)

    # расплав под ядром
    disc(im, cx, cy + 9, 12, GREEN_D)
    disc(im, cx, cy + 8, 10, GREEN)
    disc(im, cx - 2, cy + 5, 7, GREEN_L)
    disc(im, cx - 3, cy + 3, 4, ACID)
    disc(im, cx - 4, cy + 2, 2, WHITE)

    # потёки вниз
    random.seed(11)
    for i in range(5):
        x = cx - 9 + i * 4 + random.randint(-1, 1)
        for k in range(random.randint(3, 8)):
            if random.random() < 0.85:
                px(im, x + random.randint(-1, 1), cy + 16 + k, random.choice((GREEN_D, GREEN)))

    # трещины-лучи от ядра
    random.seed(3)
    for k in range(7):
        ang = k / 7.0 * math.tau + 0.35
        x, y = cx, cy + 2
        for step in range(random.randint(9, 15)):
            x += math.cos(ang + random.uniform(-0.18, 0.18)) * 1.5
            y += math.sin(ang + random.uniform(-0.18, 0.18)) * 1.5
            px(im, int(x), int(y), ACID)
            if step % 3 == 0:
                px(im, int(x) + 1, int(y), GREEN_D)

    # испарение вверх
    random.seed(5)
    for _ in range(16):
        x = cx + random.randint(-14, 14)
        y = cy - random.randint(10, 30)
        col = random.choice((GREEN, GREEN_L, GREEN_D, ACID))
        px(im, x, y, col)
        if random.random() < 0.3:
            px(im, x + 1, y, GREEN_D)

    return outline(im, INK, 1)


# ----------------------------------------------------------- джокер: Geiger
def joker_geiger():
    """Дозиметр: круглый циферблат, толстая стрелка в красной зоне, волны."""
    im = card_bg((16, 30, 26))
    cx, cy = 34, 40

    # корпус: скруглённый, с фаской и тенью снизу
    rounded_rect(im, cx - 18, cy - 16, cx + 18, cy + 19, 7, (26, 42, 34, 255))
    rounded_rect(im, cx - 17, cy - 15, cx + 17, cy + 18, 7, (52, 78, 62, 255))
    rounded_rect(im, cx - 16, cy - 14, cx + 16, cy + 17, 6, (30, 48, 38, 255))
    for x in range(cx - 12, cx + 13):
        px(im, x, cy - 14, (86, 116, 96, 255))

    # циферблат
    disc(im, cx, cy, 13, (10, 20, 16, 255))
    circle_ring(im, cx, cy, 13, GREEN_D, 2)
    # красная зона сверху-справа
    arc(im, cx, cy, 11, -1.25, -0.25, (214, 74, 62), 2)
    # деления
    for i in range(12):
        ang = -math.pi / 2 + i * math.tau / 12
        r0 = 8 if i % 3 else 6
        col = ACID if i % 3 == 0 else GREEN_D
        for r in range(r0, 11):
            px(im, int(cx + math.cos(ang) * r), int(cy + math.sin(ang) * r), col)
    # стрелка
    for i in range(9):
        t = i / 8.0
        x = int(cx + math.cos(-2.55) * (2 + t * 8))
        y = int(cy + math.sin(-2.55) * (2 + t * 8))
        px(im, x, y, ACID)
        px(im, x, y + 1, GREEN_L)
    disc(im, cx, cy, 2, ACID)
    px(im, cx, cy, WHITE)

    # волны радиации справа от корпуса
    for i, r in enumerate((19, 22, 25)):
        arc(im, cx + 6, cy + 10, r, -0.62, 0.62, (128, 236, 128, 210 - i * 60), 1, squash=1.1)

    # трилистник на корпусе снизу
    ic = canvas(13, 13)
    disc(ic, 6, 6, 5, (14, 26, 20, 255))
    trefoil(ic, 6, 6, 4, GREEN_L)
    im.alpha_composite(ic, (cx - 6, cy + 9))

    return outline(im, INK, 1)


# --------------------------------------------------------- джокер: Half-Life
def hourglass_half(y, cy, top=22, waist=2, widest=13):
    """Полуширина силуэта песочных часов на высоте y."""
    if y < cy:
        t = (cy - waist - y) / float(top - waist)
        return int(2 + (widest - 2) * max(0.0, min(1.0, t)) ** 0.85)
    t = (y - cy - waist) / float(top - waist)
    return int(2 + (widest - 2) * max(0.0, min(1.0, t)) ** 0.85)


def joker_half_life():
    """Песочные часы: песок светится, полураспад идёт."""
    im = card_bg((22, 34, 26))
    cx, cy = 35, 47
    top, waist, widest = 22, 2, 13

    glow(im, cx, cy + 12, 16, GREEN, strength=0.35, power=2.2)

    # стекло: тёмная колба со светящимися стенками и блик по левой грани
    for y in range(cy - top, cy + top + 1):
        half = hourglass_half(y, cy, top, waist, widest)
        for x in range(cx - half, cx + half + 1):
            px(im, x, y, (26, 50, 40, 255))
        for t in range(2):
            px(im, cx - half + t, y, GREEN if t == 0 else GREEN_D)
            px(im, cx + half - t, y, GREEN if t == 0 else GREEN_D)
        # блик по внутренней левой грани
        if half > 4 and (y + cy) % 2 == 0:
            px(im, cx - half + 2, y, (86, 150, 110, 255))

    # обода сверху и снизу
    for x in range(cx - widest, cx + widest + 1):
        px(im, x, cy - top, GREEN_L)
        px(im, x, cy - top - 1, GREEN_D)
        px(im, x, cy + top, GREEN_L)
        px(im, x, cy + top + 1, GREEN_D)

    # песок в нижней колбе: ярче сверху, плотнее к низу
    for y in range(cy + 6, cy + top):
        half = hourglass_half(y, cy, top, widest=13) - 1
        level = max(0, half)
        t = (y - (cy + 6)) / float(max(1, top - 6))
        for x in range(cx - level, cx + level + 1):
            r = random.random()
            if r < 0.06:
                continue
            if t < 0.25:
                col = random.choice((ACID, GREEN_L))
            elif t < 0.7:
                col = random.choice((GREEN_L, GREEN))
            else:
                col = random.choice((GREEN, GREEN_D))
            px(im, x, y, col)
    # ровная поверхность песка
    for x in range(cx - 6, cx + 7):
        px(im, x, cy + 6, ACID)
        px(im, x, cy + 7, GREEN_L)

    # струйка
    for y in range(cy - 1, cy + 6):
        px(im, cx, y, ACID)
        if y % 2 == 0:
            px(im, cx - 1, y, GREEN_D)

    # остатки в верхней колбе
    for y in range(cy - 9, cy - 3):
        half = hourglass_half(y, cy, top, waist, widest) - 1
        for x in range(cx - 3, cx + 4):
            if abs(x - cx) <= half and random.random() < 0.30:
                px(im, x, y, GREEN_D)

    # засечки полураспада по бокам
    for i in range(4):
        y = cy - 14 + i * 9
        px(im, cx - 17, y, GREEN_L)
        px(im, cx - 16, y, GREEN)
        px(im, cx + 16, y, GREEN_L)
        px(im, cx + 17, y, GREEN)

    # светящиеся крупинки вокруг
    random.seed(7)
    for _ in range(10):
        px(im, cx + random.randint(-19, 19), cy + random.randint(-26, 26),
           random.choice((GREEN_D, GREEN)))

    return outline(im, INK, 1)


# -------------------------------------------------- ванильная карта для превью
def vanilla_card_base():
    """Белая карта с красным пипом — только чтобы показать оверлей энхансмента."""
    im = canvas()
    mask = rounded_mask(W, H, 6)
    m = mask.load()
    d = im.load()
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                continue
            t = y / (H - 1)
            v = 244 - int(16 * t)
            d[x, y] = (v, v - 6, v - 16, 255)
    for y in range(H):
        for x in range(W):
            if m[x, y] == 0:
                continue
            edge = min(x, y, W - 1 - x, H - 1 - y)
            if edge == 1:
                d[x, y] = (150, 140, 130, 255)
    # пипы: красный ромб в центре и надпись-«метка» в углах
    cx, cy = W // 2, H // 2
    for i in range(-6, 7):
        for t in range(-1, 2):
            px(im, cx + i, cy + t + (6 - abs(i)), (196, 44, 40, 255))
            px(im, cx + i, cy + t - (6 - abs(i)), (196, 44, 40, 255))
    for (ox, oy) in ((6, 8), (W - 12, H - 14)):
        rect(im, ox, oy, ox + 4, oy + 7, (60, 60, 70, 255))
    return im


# ------------------------------------------------------------------ иконка мода
def mod_icon():
    size = 32
    im = canvas(size, size)
    for x in range(size):
        for y in range(size):
            cx_ = min(max(x, 5), size - 1 - 5)
            cy_ = min(max(y, 5), size - 1 - 5)
            if (x - cx_) ** 2 + (y - cy_) ** 2 <= 25:
                t = y / size
                v = int(18 + 26 * (1 - t))
                px(im, x, y, (v // 2, v, v // 2 + 6, 255))
    for x in range(size):
        for y in range(size):
            if get(im, x, y)[3] == 0:
                continue
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                if get(im, x + dx, y + dy)[3] == 0:
                    px(im, x, y, GREEN_L)
    trefoil(im, 16, 16, 9, GREEN)
    im = outline(im, VOID, 1)
    return im


def main():
    for sub in ("assets/1x", "assets/2x"):
        os.makedirs(os.path.join(MOD, sub), exist_ok=True)

    enh = enhancement()
    enh.save(os.path.join(MOD, "assets/1x", "enhancement.png"))
    enh.resize((enh.width * 2, enh.height * 2), Image.NEAREST).save(
        os.path.join(MOD, "assets/2x", "enhancement.png"))

    jokers = [joker_meltdown(), joker_geiger(), joker_half_life()]
    sheet = Image.new("RGBA", (W * len(jokers), H), (0, 0, 0, 0))
    for i, j in enumerate(jokers):
        sheet.alpha_composite(j, (i * W, 0))
    sheet.save(os.path.join(MOD, "assets/1x", "jokers.png"))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(
        os.path.join(MOD, "assets/2x", "jokers.png"))

    ic = mod_icon()
    ic.resize((256, 256), Image.NEAREST).save(os.path.join(MOD, "assets/1x", "icon.png"))
    ic.resize((512, 512), Image.NEAREST).save(os.path.join(MOD, "assets/2x", "icon.png"))

    docs = os.path.normpath(os.path.join(MOD, "..", "..", "docs"))
    os.makedirs(docs, exist_ok=True)
    pad = 12
    cw, ch = W * 2, H * 2
    w = pad + (cw + pad) * (len(jokers) + 1)
    h = 64 + pad + ch + pad
    prev = Image.new("RGBA", (w, h), (14, 18, 15, 255))
    prev.alpha_composite(ic.resize((64, 64), Image.NEAREST), (pad, pad))
    y = 64 + pad
    base = vanilla_card_base()
    base.alpha_composite(enh)
    prev.alpha_composite(base.resize((cw, ch), Image.NEAREST), (pad, y))
    for i, j in enumerate(jokers):
        prev.alpha_composite(j.resize((cw, ch), Image.NEAREST), (pad + (i + 1) * (cw + pad), y))
    prev.save(os.path.join(docs, "radioactive_preview.png"))
    print("готово:", os.path.join(docs, "radioactive_preview.png"))


if __name__ == "__main__":
    main()
