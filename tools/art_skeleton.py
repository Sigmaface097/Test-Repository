"""Процедурная пиксель-графика для мода «Чёрный Скелет» (v3).

Промо-лист поз (в самой игре части актора анимируются физикой, см. art_parts.py).
Крупный скелет: рогатый череп со светящейся глазницей, массивные
наплечники с шипами, грудная клетка дугами, тазовые пластины,
рваный плащ, двуручная коса с длинным серпом и светящейся кромкой.

Запуск:
    python3 tools/art_skeleton.py            # 12 кадров + контактный лист
    python3 tools/art_skeleton.py zoom idle_0 # увеличенный один кадр
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT_SPRITES = ROOT / "docs" / "frames"
OUT_DOCS = ROOT / "docs"

W, H = 224, 186
GROUND = 174

OUTLINE = (9, 9, 11, 255)
BONE = (222, 214, 196, 255)
BONE_HI = (246, 242, 230, 255)
BONE_MID = (172, 163, 144, 255)
BONE_DARK = (112, 105, 90, 255)
ARMOR = (26, 26, 32, 255)
ARMOR_MID = (44, 45, 56, 255)
ARMOR_HI = (78, 80, 96, 255)
CLOTH = (20, 18, 24, 255)
CLOTH_MID = (34, 30, 38, 255)
CLOTH_HI = (52, 46, 56, 255)
STEEL = (132, 136, 148, 255)
STEEL_HI = (196, 202, 214, 255)
GLOW = (116, 179, 58, 255)       # idx 149 палитры CC
GLOW_HOT = (202, 231, 90, 255)    # idx 135 палитры CC
WOOD = (86, 56, 34, 255)
WOOD_HI = (128, 84, 50, 255)
VOID = (3, 5, 5, 255)


def _p(pts, margin=0):
    out = []
    for p in pts:
        x, y = int(round(p[0])), int(round(p[1]))
        if margin:
            x = max(margin, min(W - 1 - margin, x))
            y = max(margin, min(H - 1 - margin, y))
        out.append((x, y))
    return out


def _line(d, pts, color, width=1):
    d.line(_p(pts), fill=color, width=max(1, int(round(width))), joint="curve")


def _capsule(d, p0, p1, r, fill, outline=True, hi=None):
    """Кость/конечность: обводка, тело, блик."""
    ri = int(round(r))
    if outline:
        _line(d, [p0, p1], OUTLINE, ri * 2 + 2)
        for p in (p0, p1):
            d.ellipse([p[0] - ri - 1, p[1] - ri - 1, p[0] + ri + 1, p[1] + ri + 1], fill=OUTLINE)
    _line(d, [p0, p1], fill, ri * 2)
    for p in (p0, p1):
        d.ellipse([p[0] - ri, p[1] - ri, p[0] + ri, p[1] + ri], fill=fill)
    if hi:
        _line(d, [(p0[0], p0[1] - r * 0.7), (p1[0], p1[1] - r * 0.7)], hi, max(1, ri - 1))


def _ik(origin, angle_deg, l1, l2, bend_deg):
    a = math.radians(angle_deg)
    mid = (origin[0] + math.cos(a) * l1, origin[1] + math.sin(a) * l1)
    b = math.radians(angle_deg + bend_deg)
    end = (mid[0] + math.cos(b) * l2, mid[1] + math.sin(b) * l2)
    return mid, end


def _bezier(p0, p1, p2, n=24):
    pts = []
    for i in range(n):
        t = i / (n - 1)
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    return pts


def _tapered(d, spine, w0, w1, fill, outline=True, glow=None):
    """Полоса переменной толщины вдоль ломаной — лезвие косы."""
    left, right = [], []
    for i, (x, y) in enumerate(spine):
        t = i / (len(spine) - 1)
        w = w0 + (w1 - w0) * t
        if i == 0:
            nx, ny = spine[1][0] - x, spine[1][1] - y
        elif i == len(spine) - 1:
            nx, ny = x - spine[i - 1][0], y - spine[i - 1][1]
        else:
            nx, ny = spine[i + 1][0] - spine[i - 1][0], spine[i + 1][1] - spine[i - 1][1]
        ln = math.hypot(nx, ny) or 1.0
        nx, ny = -ny / ln, nx / ln
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    if outline:
        d.polygon(_p(left + right[::-1]), fill=OUTLINE)
        body = [((x + (lx - x) * 0.75), (y + (ly - y) * 0.75)) for (x, y), (lx, ly) in zip(spine, left)]
        body += [((x + (rx - x) * 0.75), (y + (ry - y) * 0.75))
                 for (x, y), (rx, ry) in zip(spine, right)][::-1]
        d.polygon(_p(body), fill=fill)
        # блик по спинке клинка
        _line(d, [(x + (lx - x) * 0.35, y + (ly - y) * 0.35)
                  for (x, y), (lx, ly) in zip(spine, left)], STEEL_HI, 1)
    else:
        d.polygon(_p(left + right[::-1]), fill=fill)
    if glow:
        _line(d, [(x + (rx - x) * 1.05, y + (ry - y) * 1.05)
                  for (x, y), (rx, ry) in zip(spine, right)], glow, 1)


def _skull(d, hx, hy, jaw_open=0.0):
    """Череп в профиль (лицом вправо). Единый силуэт: свод, короткая морда, челюсть."""
    j = jaw_open
    sil = [
        (hx - 12, hy - 3), (hx - 13, hy - 11), (hx - 7, hy - 16), (hx + 1, hy - 17),
        (hx + 8, hy - 14), (hx + 11, hy - 8), (hx + 12, hy - 2),
        (hx + 13, hy + 3), (hx + 13, hy + 7),
        (hx + 6, hy + 8),                                    # угол рта
        (hx + 10, hy + 11 + j), (hx + 9, hy + 15 + j),
        (hx + 1, hy + 16 + j), (hx - 5, hy + 13 + j), (hx - 9, hy + 7), (hx - 12, hy + 1),
    ]
    d.polygon(_p(sil), fill=OUTLINE)
    cx, cy = hx, hy + 1
    inner = []
    for (x, y) in sil:
        dx, dy = x - cx, y - cy
        ln = math.hypot(dx, dy) or 1.0
        inner.append((x - dx / ln * 1.7, y - dy / ln * 1.7))
    d.polygon(_p(inner), fill=BONE)
    # затылок в тени, свод бликом
    d.polygon(_p([(hx - 10, hy - 6), (hx - 3, hy - 12), (hx - 3, hy - 4), (hx - 10, hy + 1)]), fill=BONE_MID)
    _line(d, [(hx - 8, hy - 9), (hx + 1, hy - 14), (hx + 7, hy - 11)], BONE_HI, 2)
    _line(d, [(hx + 10, hy - 7), (hx + 11, hy - 2)], BONE_HI, 1)
    # скула и висок
    _line(d, [(hx - 1, hy - 3), (hx - 4, hy + 5), (hx - 9, hy + 6)], BONE_DARK, 1)
    # глазница
    d.polygon(_p([(hx - 2, hy - 8), (hx + 10, hy - 9), (hx + 11, hy - 2), (hx + 4, hy + 1), (hx - 2, hy - 1)]),
              fill=VOID)
    d.polygon(_p([(hx + 2, hy - 6), (hx + 9, hy - 7), (hx + 9, hy - 3), (hx + 3, hy - 2)]), fill=GLOW)
    d.rectangle([hx + 5, hy - 5, hx + 6, hy - 4], fill=GLOW_HOT)
    _line(d, [(hx + 2, hy - 7), (hx + 9, hy - 8)], GLOW_HOT, 1)
    # надбровный валик (кость, не металл)
    _line(d, [(hx - 1, hy - 10), (hx + 11, hy - 11)], BONE_HI, 2)
    d.line([(hx - 1, hy - 9), (hx + 11, hy - 10)], fill=BONE_DARK)
    # носовая впадина
    d.polygon(_p([(hx + 6, hy + 1), (hx + 10, hy + 1), (hx + 9, hy + 4)]), fill=VOID)
    # рот: щель + зубы
    d.polygon(_p([(hx + 4, hy + 5), (hx + 13, hy + 5), (hx + 13, hy + 8), (hx + 5, hy + 8)]), fill=VOID)
    for i in range(4):
        d.rectangle([hx + 4 + i * 2.3, hy + 5, hx + 5 + i * 2.3, hy + 7], fill=BONE)
    if j > 0:
        d.polygon(_p([(hx + 4, hy + 8.5), (hx + 13, hy + 8), (hx + 12, hy + 10 + j),
                      (hx + 5, hy + 11 + j)]), fill=VOID)
    # рога
    d.polygon(_p([(hx - 11, hy - 13), (hx - 22, hy - 32), (hx - 1, hy - 16)]), fill=OUTLINE)
    d.polygon(_p([(hx - 10, hy - 13), (hx - 19, hy - 29), (hx - 2, hy - 15)]), fill=ARMOR_MID)
    _line(d, [(hx - 16, hy - 23), (hx - 5, hy - 15)], STEEL, 2)
    d.polygon(_p([(hx + 5, hy - 14), (hx + 16, hy - 26), (hx + 12, hy - 9)]), fill=OUTLINE)
    d.polygon(_p([(hx + 6, hy - 14), (hx + 14, hy - 24), (hx + 11, hy - 9)]), fill=ARMOR)
    _line(d, [(hx + 10, hy - 20), (hx + 10, hy - 11)], STEEL, 2)


def _elbow(sh, hand, k=9.0):
    """Локоть: середина плечо-кисть, смещённая вниз (естественный изгиб)."""
    mx, my = (sh[0] + hand[0]) / 2, (sh[1] + hand[1]) / 2
    dx, dy = hand[0] - sh[0], hand[1] - sh[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    if ny < 0:
        nx, ny = -nx, -ny
    return (mx + nx * k, my + ny * k)


def _palm(d, c, r=3):
    d.ellipse([c[0] - r - 1, c[1] - r - 1, c[0] + r + 1, c[1] + r + 1], fill=OUTLINE)
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=BONE)
    d.point((c[0], c[1] - 1), fill=BONE_HI)


def draw_skeleton(pose: dict) -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    lean = pose.get("lean", 0.0)
    jaw_open = pose.get("jaw", 0.0)
    hip = (54 + lean * 4, 114)
    spine_top = (52 + lean * 7, 76)
    shoulder = (52 + lean * 8, 74)
    head = (66 + lean * 10, 50)

    # ---------------- геометрия косы ----------------
    sa = math.radians(pose.get("shaft", -84))
    u = (math.cos(sa), math.sin(sa))       # от рукояти к пятке клинка
    v = (-u[1], u[0])                       # «вперёд-вниз»: куда уходит серп
    hdx, hdy = pose.get("hand", (0, 0))
    hand = (86 + hdx + lean * 3, 90 + hdy)
    grip = (hand[0] - u[0] * 18, hand[1] - u[1] * 18)
    butt = (hand[0] - u[0] * 34, hand[1] - u[1] * 34)
    tip = (hand[0] + u[0] * 50, hand[1] + u[1] * 50)

    # ---------------- плащ ----------------
    sway = pose.get("cloak", 0) * 4
    cloak = [
        (spine_top[0] + 4, spine_top[1] - 4),
        (spine_top[0] - 4, spine_top[1] - 5),
        (spine_top[0] - 18 + sway, hip[1] + 12),
        (spine_top[0] - 33 + sway * 1.5, GROUND + 2),
        (spine_top[0] - 16 + sway, GROUND + 2),
        (spine_top[0] - 10, hip[1] + 20),
        (hip[0] + 1, hip[1] + 2),
    ]
    d.polygon(_p(cloak, 1), fill=OUTLINE)
    inner = [(spine_top[0] + 3, spine_top[1] - 3), (spine_top[0] - 3, spine_top[1] - 4),
             (spine_top[0] - 16 + sway, hip[1] + 12), (spine_top[0] - 30 + sway * 1.5, GROUND),
             (spine_top[0] - 15 + sway, GROUND), (spine_top[0] - 9, hip[1] + 18),
             (hip[0], hip[1] + 2)]
    d.polygon(_p(inner, 1), fill=CLOTH)
    for i in range(3):
        x0 = spine_top[0] - 10 - i * 4 + sway * (0.4 + 0.2 * i)
        _line(d, _p([(x0, spine_top[1] + 6), (x0 - 6 - i, GROUND - 10)], 2), CLOTH_MID, 1)
    _line(d, [(spine_top[0] - 4, spine_top[1] - 6),
              (spine_top[0] - 15 + sway, hip[1] + 10)], CLOTH_HI, 1)

    # ---------------- ноги ----------------
    legs = (
        ("back", pose.get("leg_back", 84), pose.get("knee_back", 26), BONE_MID, None),
        ("front", pose.get("leg_front", 98), pose.get("knee_front", -22), BONE, BONE_HI),
    )
    for side, ang, bend, col, hi in legs:
        hip_j = (hip[0] - 5 if side == "back" else hip[0] + 3, hip[1] + 2)
        knee, foot = _ik(hip_j, ang, 27, 25, bend)
        _capsule(d, hip_j, knee, 4, col, hi=hi)
        _capsule(d, knee, foot, 3, col, hi=hi)
        d.ellipse([knee[0] - 5, knee[1] - 5, knee[0] + 5, knee[1] + 5], fill=OUTLINE)
        d.ellipse([knee[0] - 4, knee[1] - 4, knee[0] + 4, knee[1] + 4], fill=col)
        d.arc([knee[0] - 4, knee[1] - 4, knee[0] + 4, knee[1] + 4], 190, 330, fill=BONE_HI)
        fx, fy = foot
        d.rectangle([fx - 6, fy - 2, fx + 13, fy + 5], fill=OUTLINE)
        d.rectangle([fx - 5, fy - 1, fx + 12, fy + 4], fill=ARMOR)
        d.line([(fx - 5, fy + 3), (fx + 11, fy + 3)], fill=ARMOR_MID)
        d.line([(fx - 4, fy - 1), (fx + 10, fy - 1)], fill=ARMOR_HI)
        d.line([(fx + 12, fy - 1), (fx + 12, fy + 4)], fill=STEEL)

    # ---------------- таз ----------------
    pelvis = [(hip[0] - 11, hip[1] - 7), (hip[0] + 8, hip[1] - 8),
              (hip[0] + 12, hip[1] + 1), (hip[0] + 5, hip[1] + 9),
              (hip[0] - 5, hip[1] + 8), (hip[0] - 11, hip[1] + 2)]
    d.polygon(_p(pelvis), fill=OUTLINE)
    pelvis_in = [(hip[0] - 9, hip[1] - 5), (hip[0] + 7, hip[1] - 6),
                 (hip[0] + 10, hip[1] + 1), (hip[0] + 4, hip[1] + 7),
                 (hip[0] - 4, hip[1] + 6), (hip[0] - 9, hip[1] + 1)]
    d.polygon(_p(pelvis_in), fill=BONE_DARK)
    d.polygon(_p([(hip[0] - 8, hip[1] - 4), (hip[0] + 7, hip[1] - 5),
                  (hip[0] + 6, hip[1] + 1), (hip[0] - 7, hip[1] + 2)]), fill=BONE_MID)
    _line(d, [(hip[0] - 12, hip[1]), (hip[0] + 11, hip[1] - 1), (hip[0] + 5, hip[1] + 8)], OUTLINE, 5)
    _line(d, [(hip[0] - 11, hip[1]), (hip[0] + 10, hip[1] - 1), (hip[0] + 4, hip[1] + 7)], ARMOR_MID, 3)
    _line(d, [(hip[0] - 10, hip[1] - 1), (hip[0] + 9, hip[1] - 2)], STEEL, 1)
    for i in range(3):
        d.point((hip[0] - 8 + i * 6, hip[1] + 2), fill=ARMOR_HI)

    # ---------------- задняя рука (за торсом) ----------------
    sh_b = (spine_top[0] - 3, spine_top[1] + 10)
    el_b = _elbow(sh_b, grip, 11)
    _capsule(d, sh_b, el_b, 3, BONE_DARK, hi=BONE_MID)
    _capsule(d, el_b, grip, 2, BONE_DARK, hi=BONE_MID)

    # ---------------- позвоночник + грудная клетка ----------------
    _line(d, [(hip[0] - 1, hip[1] - 6), (spine_top[0] - 1, spine_top[1] + 2)], OUTLINE, 5)
    _line(d, [(hip[0] - 1, hip[1] - 7), (spine_top[0] - 1, spine_top[1] + 1)], BONE_MID, 3)
    rib_front = [16, 16, 14, 11, 8]
    for i, fx in enumerate(rib_front):
        y0 = spine_top[1] + 5 + i * 5.5
        p0 = (spine_top[0] + 1, y0)
        p1 = (spine_top[0] + fx * 0.75, y0 - 2.5)
        p2 = (spine_top[0] + fx, y0 + 6 + i * 0.8)
        pts = _bezier(p0, p1, p2, 14)
        _tapered(d, pts, 2.6, 1.6, BONE_MID, outline=True)
        _line(d, [(x - 0.6, y - 0.6) for x, y in pts[:8]], BONE_HI, 1)
    # грудина
    st_x = spine_top[0] + 14
    _line(d, [(st_x, spine_top[1] + 6), (st_x - 2, spine_top[1] + 26)], OUTLINE, 5)
    _line(d, [(st_x - 1, spine_top[1] + 7), (st_x - 2, spine_top[1] + 24)], BONE, 3)
    _line(d, [(st_x - 2, spine_top[1] + 8), (st_x - 3, spine_top[1] + 22)], BONE_HI, 1)

    # ---------------- плечевой пояс + наплечники ----------------
    _line(d, [(spine_top[0] - 9, spine_top[1] + 2), (spine_top[0] + 10, spine_top[1] + 1)], OUTLINE, 7)
    _line(d, [(spine_top[0] - 8, spine_top[1] + 2), (spine_top[0] + 9, spine_top[1] + 1)], BONE_MID, 4)
    for ox, oy, bw, bh, fill, spikes in (
        (-11, 8, 10, 8, ARMOR_MID, 1),
        (7, 9, 14, 12, ARMOR, 2),
    ):
        cx, cy = shoulder[0] + ox, shoulder[1] + oy
        pad = [(cx - bw, cy + bh * 0.15), (cx - bw * 0.9, cy - bh * 0.75),
               (cx - bw * 0.1, cy - bh), (cx + bw * 0.85, cy - bh * 0.6),
               (cx + bw, cy + bh * 0.15), (cx + bw * 0.55, cy + bh * 0.8),
               (cx - bw * 0.4, cy + bh * 0.85)]
        d.polygon(_p(pad), fill=OUTLINE)
        pad_in = [(cx - bw + 2, cy + bh * 0.1), (cx - bw * 0.82, cy - bh * 0.62),
                  (cx - bw * 0.1, cy - bh + 2), (cx + bw * 0.78, cy - bh * 0.5),
                  (cx + bw - 2, cy + bh * 0.1), (cx + bw * 0.48, cy + bh * 0.68),
                  (cx - bw * 0.35, cy + bh * 0.72)]
        d.polygon(_p(pad_in), fill=fill)
        _line(d, [(cx - bw * 0.8, cy - bh * 0.1), (cx - bw * 0.15, cy - bh * 0.72),
                  (cx + bw * 0.6, cy - bh * 0.45)], STEEL, 2)
        _line(d, [(cx - bw * 0.85, cy + bh * 0.35), (cx - bw * 0.1, cy + bh * 0.68),
                  (cx + bw * 0.55, cy + bh * 0.5)], STEEL, 1)
        for k in range(spikes):
            bx = cx - bw * 0.55 + k * bw * 0.9
            by = cy - bh * 0.4
            d.polygon(_p([(bx - 5, by + 5), (bx - 2, by - 13), (bx + 6, by + 6)]), fill=OUTLINE)
            d.polygon(_p([(bx - 2, by + 4), (bx - 1, by - 10), (bx + 4, by + 5)]), fill=STEEL)
            _line(d, [(bx - 1, by + 1), (bx - 1, by - 7)], STEEL_HI)
        d.ellipse([cx - 3, cy - 1, cx + 2, cy + 4], fill=OUTLINE)

    # ---------------- коса ----------------
    _line(d, [butt, tip], OUTLINE, 6)
    _line(d, [butt, tip], WOOD, 4)
    _line(d, [(butt[0] - v[0] * 1.5, butt[1] - v[1] * 1.5),
              (tip[0] - v[0] * 1.5, tip[1] - v[1] * 1.5)], WOOD_HI, 1)
    for t in (0.30, 0.40, 0.50):
        cx = butt[0] + (tip[0] - butt[0]) * t
        cy = butt[1] + (tip[1] - butt[1]) * t
        d.line([(cx - v[0] * 4 - u[0] * 1.5, cy - v[1] * 4 - u[1] * 1.5),
                (cx + v[0] * 4 + u[0] * 1.5, cy + v[1] * 4 + u[1] * 1.5)], fill=ARMOR_MID, width=2)
    b0 = tip
    b1 = (tip[0] + v[0] * 52 + u[0] * 10, tip[1] + v[1] * 52 + u[1] * 10)
    b2 = (tip[0] + v[0] * 74 - u[0] * 16, tip[1] + v[1] * 74 - u[1] * 16)
    spine = _bezier(b0, b1, b2, 30)
    _tapered(d, spine, 8.0, 0.5, STEEL, outline=True, glow=GLOW)
    d.ellipse([tip[0] - 6, tip[1] - 6, tip[0] + 6, tip[1] + 6], fill=OUTLINE)
    d.ellipse([tip[0] - 4, tip[1] - 4, tip[0] + 4, tip[1] + 4], fill=ARMOR_MID)
    d.ellipse([tip[0] - 2, tip[1] - 2, tip[0] + 2, tip[1] + 2], fill=GLOW)
    d.ellipse([butt[0] - 3, butt[1] - 3, butt[0] + 3, butt[1] + 3], fill=OUTLINE)
    d.ellipse([butt[0] - 2, butt[1] - 2, butt[0] + 2, butt[1] + 2], fill=ARMOR_MID)

    # ---------------- передняя рука + кисти ----------------
    sh_f = (shoulder[0] + 7, shoulder[1] + 9)
    el_f = _elbow(sh_f, hand, 7)
    _capsule(d, sh_f, el_f, 4, BONE_MID, hi=BONE_HI)
    _capsule(d, el_f, hand, 3, BONE_MID, hi=BONE_HI)
    d.ellipse([el_f[0] - 5, el_f[1] - 5, el_f[0] + 5, el_f[1] + 5], fill=OUTLINE)
    d.ellipse([el_f[0] - 4, el_f[1] - 4, el_f[0] + 4, el_f[1] + 4], fill=BONE)
    d.arc([el_f[0] - 4, el_f[1] - 4, el_f[0] + 4, el_f[1] + 4], 190, 330, fill=BONE_HI)
    _palm(d, hand, 3)
    _palm(d, grip, 3)

    # ---------------- шея ----------------
    for i in range(2):
        ny = head[1] + 16 + i * 3
        nx = head[0] - 10 - i
        d.ellipse([nx - 3, ny - 3, nx + 3, ny + 3], fill=OUTLINE)
        d.ellipse([nx - 2, ny - 2, nx + 2, ny + 2], fill=BONE_MID)

    # ---------------- череп ----------------
    _skull(d, head[0], head[1], jaw_open)

    return img


POSES = [
    ("idle_0", dict(leg_front=96, leg_back=82, knee_front=-18, knee_back=22, cloak=0, shaft=-84)),
    ("idle_1", dict(leg_front=98, leg_back=80, knee_front=-20, knee_back=24, cloak=1, shaft=-81, hand=(0, -2))),
    ("walk_0", dict(leg_front=112, leg_back=70, knee_front=-30, knee_back=34, cloak=-1, shaft=-79, hand=(-2, 0))),
    ("walk_1", dict(leg_front=100, leg_back=78, knee_front=-14, knee_back=16, cloak=0, shaft=-84)),
    ("walk_2", dict(leg_front=70, leg_back=112, knee_front=-34, knee_back=18, cloak=1, shaft=-88, hand=(2, -1))),
    ("walk_3", dict(leg_front=92, leg_back=86, knee_front=-10, knee_back=12, cloak=0, shaft=-82)),
    ("atk_0", dict(leg_front=112, leg_back=68, knee_front=-26, knee_back=30, cloak=-2,
                   shaft=-46, hand=(6, -8), lean=-1, jaw=2)),
    ("atk_1", dict(leg_front=106, leg_back=74, knee_front=-20, knee_back=24, cloak=1,
                   shaft=-6, hand=(6, 4), lean=1, jaw=3)),
    ("atk_2", dict(leg_front=100, leg_back=80, knee_front=-14, knee_back=18, cloak=2,
                   shaft=30, hand=(2, 6), lean=2, jaw=2)),
    ("cast_0", dict(leg_front=96, leg_back=82, knee_front=-18, knee_back=22, cloak=-1, shaft=-96, hand=(6, -16))),
    ("cast_1", dict(leg_front=96, leg_back=82, knee_front=-18, knee_back=22, cloak=1, shaft=-100,
                    hand=(6, -14), jaw=2)),
    ("cast_2", dict(leg_front=102, leg_back=78, knee_front=-20, knee_back=22, cloak=0, shaft=-70, hand=(6, -8))),
]


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "zoom":
        name = argv[1] if len(argv) > 1 else "idle_0"
        pose = dict(POSES)[name]
        img = draw_skeleton(pose)
        big = img.resize((W * 6, H * 6), Image.NEAREST)
        bg = Image.new("RGB", big.size, (26, 28, 34))
        bg.paste(big, (0, 0), big)
        OUT_DOCS.mkdir(parents=True, exist_ok=True)
        out = OUT_DOCS / f"zoom_{name}.png"
        bg.save(out)
        bbox = img.getbbox()
        print(f"{out} bbox={bbox}")
        return 0

    OUT_SPRITES.mkdir(parents=True, exist_ok=True)
    OUT_DOCS.mkdir(parents=True, exist_ok=True)

    frames = []
    clipped = []
    for name, pose in POSES:
        img = draw_skeleton(pose)
        img.save(OUT_SPRITES / f"skeleton_{name}.png")
        bbox = img.getbbox()
        if bbox and (bbox[0] <= 0 or bbox[1] <= 0 or bbox[2] >= W or bbox[3] >= H):
            clipped.append((name, bbox))
        frames.append((name, img))

    cols, scale, pad, label_h = 4, 3, 8, 16
    cell_w, cell_h = W * scale + pad * 2, H * scale + pad * 2 + label_h
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (16, 17, 21))
    d = ImageDraw.Draw(sheet)
    for i, (name, img) in enumerate(frames):
        cx, cy = (i % cols) * cell_w, (i // cols) * cell_h
        oy = cy + label_h + pad
        d.rectangle([cx + pad, oy, cx + pad + W * scale, oy + H * scale], fill=(24, 26, 31))
        d.rectangle([cx + pad, oy + GROUND * scale - 2, cx + pad + W * scale, oy + GROUND * scale + 2],
                    fill=(30, 32, 39))
        big = img.resize((W * scale, H * scale), Image.NEAREST)
        sheet.paste(big, (cx + pad, oy), big)
        d.text((cx + pad + 2, cy + 3), name, fill=(176, 198, 186))
    out = OUT_DOCS / "preview_skeleton.png"
    sheet.save(out)
    print(f"спрайты: {len(frames)} шт → {OUT_SPRITES}")
    print(f"лист: {out} ({sheet.width}x{sheet.height})")
    if clipped:
        print("ВНИМАНИЕ, кадры обрезаны по краю полотна:")
        for name, bbox in clipped:
            print(f"  {name}: bbox={bbox}")
    else:
        print("проверка кадра: все 12 умещаются в полотно")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
