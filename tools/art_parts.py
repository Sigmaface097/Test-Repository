"""Части актора «Чёрный Скелет» для Cortex Command (CCCP).

В CC актор AHuman — это отдельные MO: торс, голова, две руки, две ноги,
две ступни и кисти. Поэтому промо-лист (tools/art_skeleton.py) режется
не картинкой, а перерисовывается по частям в «позе покоя»: конечности
вертикальные, суставы сверху.

Скрипт пишет PNG в VantaSkeleton.rte/Actors/Reaper и раскладку суставов
в tools/parts_layout.json — из неё tools/build_mod.py собирает INI.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageDraw  # noqa: E402

from cc_palette import load_cc, save_cc  # noqa: E402

from art_skeleton import (  # noqa: E402
    ARMOR, ARMOR_HI, ARMOR_MID, BONE, BONE_DARK, BONE_HI, BONE_MID, CLOTH, CLOTH_HI,
    CLOTH_MID, GLOW, GLOW_HOT, OUTLINE, STEEL, STEEL_HI, VOID, WOOD, WOOD_HI,
    _bezier, _capsule, _line, _p, _skull, _tapered,
)

ROOT = Path(__file__).resolve().parents[1]
RTE = ROOT / "mods" / "VantaSkeleton" / "VantaSkeleton.rte"
OUT_ACTOR = RTE / "Actors" / "Reaper"
OUT_DEV = RTE / "Devices" / "Weapons" / "Scythe"
OUT_DOCS = ROOT / "docs"

# --- опорные точки в системе координат «позы покоя» (y вниз) ---------------
TC = (110, 118)      # центр торса
NECK = (110, 79)
SHOULDER_F = (116, 96)
SHOULDER_B = (104, 94)
HIP_F = (114, 152)
HIP_B = (106, 151)
LEG_LEN = 46
ANKLE_F = (HIP_F[0] + 1, HIP_F[1] + LEG_LEN)
ANKLE_B = (HIP_B[0] + 1, HIP_B[1] + LEG_LEN)
ARM_LEN = 44

CANVAS = (240, 230)


def _canvas():
    img = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _crop(img, pad=2):
    box = img.getbbox()
    if not box:
        raise RuntimeError("пустая часть — проверь рисование")
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(img.width, x1 + pad), min(img.height, y1 + pad)
    return img.crop((x0, y0, x1, y1)), (x0, y0)


def _ctr(box_origin, img):
    return (box_origin[0] + img.width / 2.0, box_origin[1] + img.height / 2.0)


# --------------------------------------------------------------------------
def draw_torso():
    img, d = _canvas()
    cx, cy = TC

    # плащ: от плеч до уровня бёдер, рваный низ
    cloak = [(cx - 10, cy - 34), (cx + 4, cy - 36), (cx + 12, cy - 20),
             (cx - 18, cy + 34), (cx - 30, cy + 30), (cx - 26, cy - 6)]
    d.polygon(_p(cloak), fill=OUTLINE)
    inner = [(cx - 9, cy - 32), (cx + 3, cy - 34), (cx + 10, cy - 20),
             (cx - 16, cy + 28), (cx - 26, cy + 26), (cx - 24, cy - 6)]
    d.polygon(_p(inner), fill=CLOTH)
    for i in range(3):
        _line(d, [(cx - 12 - i * 4, cy - 24), (cx - 22 - i * 3, cy + 24 - i * 3)], CLOTH_MID, 1)
    _line(d, [(cx + 2, cy - 32), (cx - 20, cy + 24)], CLOTH_HI, 1)

    # позвоночник
    _capsule(d, (cx - 1, cy + 16), (cx - 1, cy - 30), 3.5, BONE_MID, hi=BONE_HI)

    # рёбра
    fronts = [19, 19, 17, 14, 10]
    for i, fx in enumerate(fronts):
        y0 = cy - 30 + i * 7
        pts = _bezier((cx + 1, y0), (cx + fx * 0.75, y0 - 3), (cx + fx, y0 + 8 + i), 14)
        _tapered(d, pts, 3.0, 1.8, BONE_MID, outline=True)
        _line(d, [(x - 0.7, y - 0.7) for x, y in pts[:8]], BONE_HI, 1)

    # грудина
    sx = cx + 16
    _line(d, [(sx, cy - 22), (sx - 3, cy + 6)], OUTLINE, 6)
    _line(d, [(sx - 1, cy - 21), (sx - 3, cy + 4)], BONE, 4)
    _line(d, [(sx - 2, cy - 19), (sx - 4, cy + 1)], BONE_HI, 1)

    # ключицы + плечевой пояс
    _line(d, [(cx - 12, cy - 33), (cx + 12, cy - 35)], OUTLINE, 8)
    _line(d, [(cx - 11, cy - 33), (cx + 11, cy - 35)], BONE_MID, 5)

    # наплечники
    for ox, oy, bw, bh, fill, spikes in ((-16, -32, 11, 9, ARMOR_MID, 1), (10, -31, 16, 13, ARMOR, 2)):
        bx, by = cx + ox, cy + oy
        pad = [(bx - bw, by + bh * 0.15), (bx - bw * 0.9, by - bh * 0.75),
               (bx - bw * 0.1, by - bh), (bx + bw * 0.85, by - bh * 0.6),
               (bx + bw, by + bh * 0.15), (bx + bw * 0.55, by + bh * 0.8),
               (bx - bw * 0.4, by + bh * 0.85)]
        d.polygon(_p(pad), fill=OUTLINE)
        pad_in = [(bx - bw + 2, by + bh * 0.1), (bx - bw * 0.82, by - bh * 0.62),
                  (bx - bw * 0.1, by - bh + 2), (bx + bw * 0.78, by - bh * 0.5),
                  (bx + bw - 2, by + bh * 0.1), (bx + bw * 0.48, by + bh * 0.68),
                  (bx - bw * 0.35, by + bh * 0.72)]
        d.polygon(_p(pad_in), fill=fill)
        _line(d, [(bx - bw * 0.8, by - bh * 0.1), (bx - bw * 0.15, by - bh * 0.72),
                  (bx + bw * 0.6, by - bh * 0.45)], STEEL, 2)
        _line(d, [(bx - bw * 0.85, by + bh * 0.35), (bx - bw * 0.1, by + bh * 0.68),
                  (bx + bw * 0.55, by + bh * 0.5)], STEEL, 1)
        for k in range(spikes):
            px = bx - bw * 0.55 + k * bw * 0.95
            py = by - bh * 0.4
            d.polygon(_p([(px - 6, py + 6), (px - 2, py - 15), (px + 7, py + 7)]), fill=OUTLINE)
            d.polygon(_p([(px - 2, py + 5), (px - 1, py - 11), (px + 4, py + 6)]), fill=STEEL)
            _line(d, [(px - 1, py + 2), (px - 1, py - 8)], STEEL_HI)

    # таз
    pelvis = [(cx - 17, cy + 22), (cx + 12, cy + 21), (cx + 18, cy + 32),
              (cx + 8, cy + 42), (cx - 8, cy + 41), (cx - 17, cy + 31)]
    d.polygon(_p(pelvis), fill=OUTLINE)
    inner_p = [(cx - 14, cy + 24), (cx + 10, cy + 23), (cx + 15, cy + 31),
               (cx + 6, cy + 39), (cx - 7, cy + 38), (cx - 14, cy + 30)]
    d.polygon(_p(inner_p), fill=BONE_DARK)
    d.polygon(_p([(cx - 11, cy + 25), (cx + 9, cy + 24), (cx + 8, cy + 30), (cx - 10, cy + 31)]),
              fill=BONE_MID)
    _line(d, [(cx - 18, cy + 30), (cx + 17, cy + 29), (cx + 7, cy + 40)], OUTLINE, 6)
    _line(d, [(cx - 16, cy + 30), (cx + 15, cy + 29), (cx + 6, cy + 38)], ARMOR_MID, 4)
    _line(d, [(cx - 14, cy + 29), (cx + 13, cy + 28)], STEEL, 1)
    # шипы на тазовых пластинах
    for k in (-1, 1):
        d.polygon(_p([(cx + k * 15, cy + 30), (cx + k * 24, cy + 34), (cx + k * 15, cy + 37)]), fill=OUTLINE)
        d.polygon(_p([(cx + k * 16, cy + 31), (cx + k * 22, cy + 34), (cx + k * 16, cy + 36)]), fill=STEEL)

    # шея
    for i in range(2):
        ny = cy - 40 + i * 4
        d.ellipse([cx - 4, ny - 3, cx + 4, ny + 3], fill=OUTLINE)
        d.ellipse([cx - 3, ny - 2, cx + 3, ny + 2], fill=BONE_MID)

    img, origin = _crop(img)
    return img, origin


def draw_head():
    img, d = _canvas()
    hx, hy = 60, 74
    _skull(d, hx, hy, 0)
    img, origin = _crop(img)
    return img, origin


def draw_arm():
    img, d = _canvas()
    x, y0, y1 = 40, 30, 30 + ARM_LEN
    _capsule(d, (x, y0), (x, y1), 5, BONE_MID, hi=BONE_HI)
    # локтевой сустав и наплечная чашка
    d.ellipse([x - 7, y0 + 20 - 7, x + 7, y0 + 20 + 7], fill=OUTLINE)
    d.ellipse([x - 6, y0 + 20 - 6, x + 6, y0 + 20 + 6], fill=BONE)
    d.arc([x - 6, y0 + 20 - 6, x + 6, y0 + 20 + 6], 190, 330, fill=BONE_HI)
    d.ellipse([x - 8, y0 - 8, x + 8, y0 + 8], fill=OUTLINE)
    d.ellipse([x - 7, y0 - 7, x + 7, y0 + 7], fill=BONE_MID)
    d.arc([x - 7, y0 - 7, x + 7, y0 + 7], 190, 330, fill=BONE_HI)
    # костяные наросты
    for k in range(2):
        d.polygon(_p([(x - 4, y0 + 8 + k * 8), (x - 8, y0 + 4 + k * 8), (x - 2, y0 + 10 + k * 8)]),
                  fill=BONE_DARK)
    img, origin = _crop(img)
    return img, origin


def draw_leg():
    img, d = _canvas()
    x, y0 = 40, 30
    y1 = y0 + LEG_LEN
    _capsule(d, (x, y0), (x, y1), 6.5, BONE, hi=BONE_HI)
    d.ellipse([x - 9, y0 + 24 - 9, x + 9, y0 + 24 + 9], fill=OUTLINE)
    d.ellipse([x - 8, y0 + 24 - 8, x + 8, y0 + 24 + 8], fill=BONE_MID)
    d.arc([x - 8, y0 + 24 - 8, x + 8, y0 + 24 + 8], 190, 330, fill=BONE_HI)
    d.ellipse([x - 9, y0 - 9, x + 9, y0 + 9], fill=OUTLINE)
    d.ellipse([x - 8, y0 - 8, x + 8, y0 + 8], fill=BONE_MID)
    d.arc([x - 8, y0 - 8, x + 8, y0 + 8], 190, 330, fill=BONE_HI)
    # берцовая пластина
    d.polygon(_p([(x + 2, y0 + 12), (x + 7, y0 + 16), (x + 6, y0 + 34), (x + 1, y0 + 30)]), fill=BONE_MID)
    img, origin = _crop(img)
    return img, origin


def draw_foot():
    """Тяжёлый сабатон: тёмный низ, светлый верх, шипы и стальной носок."""
    img, d = _canvas()
    ax, ay = 24, 26  # точка «лодыжки» внутри полотна ступни
    boot = [(ax - 11, ay - 10), (ax + 4, ay - 11), (ax + 16, ay - 5), (ax + 24, ay + 3),
            (ax + 23, ay + 11), (ax - 11, ay + 12), (ax - 13, ay + 2)]
    d.polygon(_p(boot), fill=OUTLINE)
    inner = [(ax - 9, ay - 8), (ax + 3, ay - 9), (ax + 14, ay - 4), (ax + 21, ay + 3),
             (ax + 20, ay + 9), (ax - 9, ay + 10), (ax - 11, ay + 2)]
    d.polygon(_p(inner), fill=ARMOR_MID)
    # верхняя пластина
    d.polygon(_p([(ax - 9, ay - 8), (ax + 3, ay - 9), (ax + 14, ay - 4), (ax + 2, ay - 2),
                  (ax - 8, ay - 1)]), fill=ARMOR_HI)
    d.line([(ax - 8, ay - 7), (ax + 2, ay - 8), (ax + 12, ay - 4)], fill=STEEL_HI, width=2)
    # металлическая окантовка по низу
    d.line([(ax - 10, ay + 9), (ax + 20, ay + 8)], fill=STEEL, width=2)
    d.line([(ax - 11, ay + 2), (ax - 9, ay + 9)], fill=STEEL, width=1)
    # стальной носок
    d.polygon(_p([(ax + 18, ay + 1), (ax + 25, ay + 5), (ax + 20, ay + 10)]), fill=STEEL)
    d.polygon(_p([(ax + 19, ay + 3), (ax + 23, ay + 5), (ax + 20, ay + 8)]), fill=STEEL_HI)
    # каблук
    d.polygon(_p([(ax - 13, ay + 1), (ax - 9, ay + 11), (ax - 14, ay + 11)]), fill=ARMOR)
    d.line([(ax - 12, ay + 3), (ax - 10, ay + 10)], fill=STEEL, width=1)
    # шипы на подъёме
    for k in range(2):
        px = ax + 5 + k * 7
        d.polygon(_p([(px, ay - 5), (px + 6, ay - 12), (px + 6, ay - 4)]), fill=OUTLINE)
        d.polygon(_p([(px + 1, ay - 5), (px + 5, ay - 10), (px + 5, ay - 4)]), fill=STEEL_HI)
    # костяная пряжка
    d.ellipse([ax - 6, ay - 4, ax - 1, ay + 1], fill=OUTLINE)
    d.ellipse([ax - 5, ay - 3, ax - 2, ay], fill=BONE)
    img, origin = _crop(img)
    return img, origin, (ax, ay)


def draw_hand():
    img, d = _canvas()
    cx, cy = 16, 16
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=OUTLINE)
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=BONE)
    d.arc([cx - 5, cy - 5, cx + 5, cy + 5], 190, 330, fill=BONE_HI)
    for k in range(3):
        d.point((cx - 1, cy - 2 + k * 3), fill=BONE_DARK)
    img, origin = _crop(img)
    return img, origin


def draw_scythe(grip=(95, 60), angle=-56.0, blade_scale=1.0, canvas=(190, 120)):
    """Коса: рукоять в точке grip (центр спрайта), пятка внизу, серп вверху."""
    img = Image.new("RGBA", canvas, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    sx, sy = grip
    sa = math.radians(angle)
    u = (math.cos(sa), math.sin(sa))
    v = (-u[1], u[0])
    butt = (sx - u[0] * 34, sy - u[1] * 34)
    tip = (sx + u[0] * 50, sy + u[1] * 50)

    _line(d, [butt, tip], OUTLINE, 7)
    _line(d, [butt, tip], WOOD, 5)
    _line(d, [(butt[0] - v[0] * 1.5, butt[1] - v[1] * 1.5),
              (tip[0] - v[0] * 1.5, tip[1] - v[1] * 1.5)], WOOD_HI, 1)
    for t in (0.26, 0.36, 0.46):
        px = butt[0] + (tip[0] - butt[0]) * t
        py = butt[1] + (tip[1] - butt[1]) * t
        d.line([(px - v[0] * 5 - u[0] * 2, py - v[1] * 5 - u[1] * 2),
                (px + v[0] * 5 + u[0] * 2, py + v[1] * 5 + u[1] * 2)], fill=ARMOR_MID, width=2)
        d.line([(px - v[0] * 5 - u[0] * 2, py - v[1] * 5 - u[1] * 2),
                (px + v[0] * 5 + u[0] * 2, py + v[1] * 5 + u[1] * 2)], fill=STEEL, width=1)

    b1 = (tip[0] + v[0] * 52 * blade_scale + u[0] * 10, tip[1] + v[1] * 52 * blade_scale + u[1] * 10)
    b2 = (tip[0] + v[0] * 74 * blade_scale - u[0] * 16, tip[1] + v[1] * 74 * blade_scale - u[1] * 16)
    spine = _bezier(tip, b1, b2, 30)
    _tapered(d, spine, 8.0, 0.5, STEEL, outline=True, glow=GLOW)
    d.ellipse([tip[0] - 7, tip[1] - 7, tip[0] + 7, tip[1] + 7], fill=OUTLINE)
    d.ellipse([tip[0] - 5, tip[1] - 5, tip[0] + 5, tip[1] + 5], fill=ARMOR_MID)
    d.ellipse([tip[0] - 3, tip[1] - 3, tip[0] + 3, tip[1] + 3], fill=GLOW)
    d.ellipse([butt[0] - 4, butt[1] - 4, butt[0] + 4, butt[1] + 4], fill=OUTLINE)
    d.ellipse([butt[0] - 3, butt[1] - 3, butt[0] + 3, butt[1] + 3], fill=ARMOR_MID)
    # рукоять: обмотка
    for k in range(3):
        px = sx - u[0] * (6 + k * 5)
        py = sy - u[1] * (6 + k * 5)
        d.line([(px - v[0] * 5, py - v[1] * 5), (px + v[0] * 5, py + v[1] * 5)], fill=CLOTH_MID, width=2)
    return img


def assemble_preview(layout: dict, path: Path) -> None:
    """Собирает актора строго по числам раскладки — проверка offsets до запуска игры."""
    parts = {}
    for key, fname in (("torso", "Torso.png"), ("head", "Head.png"), ("arm_fg", "ArmFG.png"),
                       ("arm_bg", "ArmBG.png"), ("leg_fg", "LegFG.png"), ("leg_bg", "LegBG.png"),
                       ("foot_fg", "FootFG.png"), ("foot_bg", "FootBG.png"),
                       ("hand_fg", "HandFG.png"), ("hand_bg", "HandBG.png")):
        folder = OUT_ACTOR
        parts[key] = load_cc(folder / fname)
    parts["scythe"] = load_cc(OUT_DEV / "Scythe.png")

    W, H = 420, 340
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ox, oy = 200, 120  # центр торса на полотне

    def put(spr, center, extra=(0, 0)):
        cx = ox + center[0] + extra[0]
        cy = oy + center[1] + extra[1]
        img.paste(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)), spr)

    L = layout
    put(parts["torso"], (0, 0))

    head_c = (L["head"]["parent_offset"][0] - L["head"]["joint_offset"][0],
              L["head"]["parent_offset"][1] - L["head"]["joint_offset"][1])
    put(parts["head"], head_c)

    for side in ("fg", "bg"):
        sh = L["arm"]["parent_offset_" + side]
        arm_c = (sh[0] - L["arm"]["joint_offset"][0], sh[1] - L["arm"]["joint_offset"][1])
        put(parts["arm_" + side], arm_c)
        hand_c = (arm_c[0] + L["arm"]["hand_offset"][0], arm_c[1] + L["arm"]["hand_offset"][1])
        put(parts["hand_" + side], hand_c)

    for side in ("fg", "bg"):
        hp = L["leg"]["parent_offset_" + side]
        leg_c = (hp[0] - L["leg"]["joint_offset"][0], hp[1] - L["leg"]["joint_offset"][1])
        put(parts["leg_" + side], leg_c)
        ank = (leg_c[0] + L["leg"]["ankle_from_center"][0], leg_c[1] + L["leg"]["ankle_from_center"][1])
        fo = L["foot"]["sprite_offset"]
        foot_c = (ank[0] + fo[0], ank[1] + fo[1])
        put(parts["foot_" + side], foot_c)

    # коса в передней руке
    sh = L["arm"]["parent_offset_fg"]
    arm_c = (sh[0] - L["arm"]["joint_offset"][0], sh[1] - L["arm"]["joint_offset"][1])
    hand_c = (arm_c[0] + L["arm"]["hand_offset"][0], arm_c[1] + L["arm"]["hand_offset"][1])
    grip_off = (L["scythe"]["grip"][0] - L["scythe"]["size"][0] / 2,
                L["scythe"]["grip"][1] - L["scythe"]["size"][1] / 2)
    put(parts["scythe"], (hand_c[0] - grip_off[0], hand_c[1] - grip_off[1]))

    bg = Image.new("RGB", (W * 2, H * 2), (22, 24, 30))
    bg.paste(img.resize((W * 2, H * 2), Image.NEAREST), (0, 0), img.resize((W * 2, H * 2), Image.NEAREST))
    ImageDraw.Draw(bg).line([(0, (oy + 214) * 2), (W * 2, (oy + 214) * 2)], fill=(40, 44, 52), width=2)
    bg.save(path)



def draw_soul_wisp_frames():
    """4 кадра призрачного огонька (горизонтальная полоса кадров)."""
    fw, fh, frames = 12, 12, 4
    strip = Image.new("RGBA", (fw * frames, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(strip)
    for i in range(frames):
        ox = i * fw
        cx, cy = ox + 6, 6 + (0.6 if i in (1, 3) else -0.4)
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(60, 120, 90, 140))
        d.ellipse([cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5], fill=GLOW)
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=GLOW_HOT)
        d.point((cx - 1, cy - 3 + i * 0.2), fill=(255, 255, 255, 255))
    return strip


def draw_wound():
    img = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon(_p([(2, 6), (6, 2), (9, 5), (12, 3), (11, 9), (6, 12), (3, 9)]), fill=(8, 10, 9, 255))
    d.line([(3, 7), (6, 4), (9, 6), (11, 5)], fill=GLOW, width=1)
    d.point((6, 7), fill=GLOW_HOT)
    return img


def draw_lantern():
    """Череп-фонарь: небольшой череп с огоньком внутри."""
    img = Image.new("RGBA", (30, 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # ручка
    d.arc([9, 1, 21, 13], 190, 350, fill=STEEL, width=2)
    # корпус-череп
    d.polygon(_p([(6, 10), (22, 9), (25, 16), (21, 26), (8, 26), (4, 17)]), fill=OUTLINE)
    d.polygon(_p([(8, 12), (21, 11), (23, 17), (19, 24), (9, 24), (6, 17)]), fill=BONE)
    d.polygon(_p([(9, 17), (15, 16), (15, 21), (9, 21)]), fill=VOID)
    d.polygon(_p([(16, 16), (21, 16), (20, 21), (16, 20)]), fill=VOID)
    d.ellipse([11, 18, 14, 21], fill=GLOW)
    d.ellipse([17, 18, 19, 20], fill=GLOW)
    d.point((12, 19), fill=GLOW_HOT)
    for k in range(3):
        d.line([(10 + k * 4, 22), (10 + k * 4, 24)], fill=BONE_DARK)
    d.line([(7, 13), (20, 12)], fill=BONE_HI)
    return img


def draw_module_icon():
    """Иконка модуля: рогатый череп на фоне косы."""
    icon = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(icon)
    d.rectangle([0, 0, 127, 127], fill=(12, 14, 18, 255))
    d.rectangle([2, 2, 125, 125], fill=(26, 29, 36, 255))
    # лёгкая виньетка
    for i in range(12):
        a = int(16 * (1 - i / 12))
        d.rectangle([3 + i, 3 + i, 124 - i, 124 - i], outline=(8, 9, 12, a))

    # серп косы полумесяцем по низу иконки
    spine = _bezier((10, 96), (60, 122), (120, 92), 26)
    _tapered(d, spine, 5.0, 1.0, STEEL, outline=True, glow=GLOW)
    d.ellipse([117, 88, 125, 96], fill=OUTLINE)
    d.ellipse([119, 90, 123, 94], fill=GLOW)

    # череп крупно: рисуем на слое и увеличиваем
    layer = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    _skull(ld, 64, 58, 2)
    layer = layer.resize((int(128 * 1.55), int(128 * 1.55)), Image.NEAREST)
    ox = (layer.width - 128) // 2
    oy = (layer.height - 128) // 2 - 16
    icon.paste(layer, (-ox, -oy), layer)
    return icon


def main() -> int:
    for p in (OUT_ACTOR, OUT_DEV, OUT_DOCS):
        p.mkdir(parents=True, exist_ok=True)

    layout = {}

    t, t_org = draw_torso()
    save_cc(t, OUT_ACTOR / "Torso.png")
    t_ctr = _ctr(t_org, t)
    layout["torso"] = {"file": "Torso.png", "size": list(t.size), "center": list(t_ctr),
                       "sprite_offset": [0, 0]}

    h, h_org = draw_head()
    save_cc(h, OUT_ACTOR / "Head.png")
    h_ctr = _ctr(h_org, h)
    # шея: низ черепа, ~6 px ниже подбородка
    head_joint_canvas = (60, 74 + 22)
    layout["head"] = {
        "file": "Head.png", "size": list(h.size), "center": list(h_ctr),
        "parent_offset": [round(NECK[0] - t_ctr[0], 2), round(NECK[1] - t_ctr[1], 2)],
        "joint_offset": [round(head_joint_canvas[0] - h_ctr[0], 2),
                         round(head_joint_canvas[1] - h_ctr[1], 2)],
    }

    a, a_org = draw_arm()
    save_cc(a, OUT_ACTOR / "ArmFG.png")
    (OUT_ACTOR / "ArmFG.png").replace(OUT_ACTOR / "ArmFG.png")
    a2 = a.transpose(Image.FLIP_LEFT_RIGHT)
    save_cc(a2, OUT_ACTOR / "ArmBG.png")
    a_ctr = _ctr(a_org, a)
    arm_joint_canvas = (40, 30)  # плечо в полотне руки
    layout["arm"] = {
        "size": list(a.size),
        "parent_offset_fg": [round(SHOULDER_F[0] - t_ctr[0], 2), round(SHOULDER_F[1] - t_ctr[1], 2)],
        "parent_offset_bg": [round(SHOULDER_B[0] - t_ctr[0], 2), round(SHOULDER_B[1] - t_ctr[1], 2)],
        "joint_offset": [round(arm_joint_canvas[0] - a_ctr[0], 2),
                         round(arm_joint_canvas[1] - a_ctr[1], 2)],
        "max_length": ARM_LEN - 4,
        "hand_offset": [0, round(a.size[1] / 2.0, 2)],
    }

    l, l_org = draw_leg()
    save_cc(l, OUT_ACTOR / "LegFG.png")
    save_cc(l.transpose(Image.FLIP_LEFT_RIGHT), OUT_ACTOR / "LegBG.png")
    l_ctr = _ctr(l_org, l)
    leg_joint_canvas = (40, 30)
    layout["leg"] = {
        "size": list(l.size),
        "parent_offset_fg": [round(HIP_F[0] - t_ctr[0], 2), round(HIP_F[1] - t_ctr[1], 2)],
        "parent_offset_bg": [round(HIP_B[0] - t_ctr[0], 2), round(HIP_B[1] - t_ctr[1], 2)],
        "joint_offset": [round(leg_joint_canvas[0] - l_ctr[0], 2),
                         round(leg_joint_canvas[1] - l_ctr[1], 2)],
        "ankle_in_canvas": [40, 30 + LEG_LEN],
        "ankle_from_center": [round(40 - l_ctr[0], 2), round(30 + LEG_LEN - l_ctr[1], 2)],
        "length": LEG_LEN,
    }

    f, f_org, f_ankle = draw_foot()
    save_cc(f, OUT_ACTOR / "FootFG.png")
    save_cc(f, OUT_ACTOR / "FootBG.png")   # задняя ступня смотрит туда же — как в Base.rte
    f_ctr = _ctr(f_org, f)
    layout["foot"] = {
        "size": list(f.size),
        # в INI SpriteOffset = position(MO) - lodyzhka:v_sprajte, поэтому знак обратный
        "sprite_offset": [round(f_ctr[0] - f_ankle[0], 2), round(f_ctr[1] - f_ankle[1], 2)],
    }

    hd, hd_org = draw_hand()
    save_cc(hd, OUT_ACTOR / "HandFG.png")
    save_cc(hd.transpose(Image.FLIP_LEFT_RIGHT), OUT_ACTOR / "HandBG.png")
    layout["hand"] = {"size": list(hd.size)}

    sc = draw_scythe()
    save_cc(sc, OUT_DEV / "Scythe.png")
    icon = sc.resize((64, 40), Image.LANCZOS)
    canvas_icon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    canvas_icon.paste(icon, (0, 12), icon)
    save_cc(canvas_icon, OUT_DEV / "ScytheIcon.png")
    layout["scythe"] = {"size": list(sc.size), "grip": [95, 60]}

    # --- вспомогательные спрайты ---
    (RTE / "Effects").mkdir(parents=True, exist_ok=True)
    save_cc(draw_soul_wisp_frames(), RTE / "Effects" / "SoulWisp.png")
    save_cc(draw_wound(), RTE / "Effects" / "Wound.png")
    lan = draw_lantern()
    save_cc(lan, OUT_DEV / "Lantern.png")
    lic = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    lic.paste(lan.resize((28, 28), Image.LANCZOS), (2, 2), lan.resize((28, 28), Image.LANCZOS))
    save_cc(lic, OUT_DEV / "LanternIcon.png")
    save_cc(draw_module_icon(), RTE / "ModuleIcon.png")

    (ROOT / "tools" / "parts_layout.json").write_text(
        json.dumps(layout, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # контактный лист частей
    names = ["Torso.png", "Head.png", "ArmFG.png", "ArmBG.png", "LegFG.png", "LegBG.png",
             "FootFG.png", "FootBG.png", "HandFG.png"]
    imgs = [(n, load_cc(OUT_ACTOR / n)) for n in names]
    imgs.append(("Scythe.png", load_cc(OUT_DEV / "Scythe.png")))
    scale = 3
    pad = 10
    cols = 5
    cells = [(n, im.resize((im.width * scale, im.height * scale), Image.NEAREST)) for n, im in imgs]
    cell_w = max(c.width for _, c in cells) + pad * 2
    cell_h = max(c.height for _, c in cells) + pad * 2 + 14
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (22, 24, 29))
    dd = ImageDraw.Draw(sheet)
    for i, (n, c) in enumerate(cells):
        x = (i % cols) * cell_w + pad
        y = (i // cols) * cell_h + 14 + pad
        sheet.paste(c, (x, y), c)
        dd.text(((i % cols) * cell_w + pad, (i // cols) * cell_h + 2), n, fill=(170, 200, 185))
    out = OUT_DOCS / "preview_parts.png"
    sheet.save(out)
    assemble_preview(layout, OUT_DOCS / "preview_assembled.png")

    print(f"части → {OUT_ACTOR}")
    print(f"коса  → {OUT_DEV}")
    print(f"лист  → {out} ({sheet.width}x{sheet.height})")
    print(f"сборка → {OUT_DOCS / 'preview_assembled.png'}")
    print("раскладка → tools/parts_layout.json")
    print(json.dumps(layout, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
