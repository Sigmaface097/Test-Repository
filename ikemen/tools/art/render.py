"""Процедурный рендер персонажа VANTA в пиксель-арт (без внешних спрайтов).

Всё рисуется кодом: скелет задаётся позой (углы + положение таза),
кадр собирается из полигонов, затем автоматически добавляются
контур (дилатация альфы) и рим-лайт (граница со стороны света),
а свечение рисуется отдельным слоем и накладывается аддитивно.

Стиль: обсидиановые пластины, циановые швы, фиолетовый акцент,
один светящийся визор.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# --- Палитра -------------------------------------------------------------

COLORS: dict[str, tuple[int, int, int]] = {
    "void": (6, 7, 11),
    "obsidian": (27, 33, 45),
    "plate": (44, 52, 70),
    "plate_lt": (62, 74, 96),
    "edge": (84, 104, 134),
    "edge_lt": (126, 152, 182),
    "cyan": (58, 244, 228),
    "cyan_dim": (20, 112, 110),
    "violet": (162, 96, 255),
    "violet_dim": (84, 46, 148),
    "white": (236, 248, 255),
    "steel": (74, 90, 116),
}

PALETTE_LIST = list(COLORS.values())

# --- Пропорции -----------------------------------------------------------

CANVAS = (112, 140)
AXIS = (56, 128)          # точка привязки: подошвы, центр по горизонтали

THIGH, SHIN, FOOT = 26.0, 24.0, 9.0
TORSO = 32.0
PELVIS_Y = THIGH + SHIN   # таз на такой высоте, чтобы ступни были на y = 0
SHOULDER_W = 11.0
UPPER_ARM, FORE_ARM = 17.0, 15.0
HIP_W = 7.0
NECK = 6.0
HEAD_R = 13.0

BOOT_LIFT = 8.0           # высота оси ступни над полом (толщина ботинка)
STAND_Y = PELVIS_Y + BOOT_LIFT


def unit(deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    return (math.cos(rad), math.sin(rad))


def add(p, d, length=1.0):
    return (p[0] + d[0] * length, p[1] + d[1] * length)


def lerp(a, b, t: float) -> float:
    return a + (b - a) * t


@dataclass
class Pose:
    """Поза в «арт-пространстве»: x вправо, y вверх, начало — между ступнями."""

    root: tuple[float, float] = (0.0, STAND_Y)
    lean: float = 0.0                 # наклон корпуса, + = вперёд (вправо)
    head_tilt: float = 0.0
    arm_r: tuple[float, float] = (-72.0, -18.0)   # (плечо, локоть)
    arm_l: tuple[float, float] = (-108.0, 18.0)
    leg_r: tuple[float, float] = (-88.0, 2.0)     # (бедро, колено)
    leg_l: tuple[float, float] = (-92.0, 4.0)
    halo: float = 0.0                 # фаза вращения осколков
    shards: float = 1.0               # сколько осколков видно (интро/сборка)
    glow: float = 1.0                 # яркость свечения
    squash: float = 1.0               # сжатие по вертикали

    def mix(self, other: "Pose", t: float) -> "Pose":
        return Pose(
            root=(lerp(self.root[0], other.root[0], t), lerp(self.root[1], other.root[1], t)),
            lean=lerp(self.lean, other.lean, t),
            head_tilt=lerp(self.head_tilt, other.head_tilt, t),
            arm_r=(lerp(self.arm_r[0], other.arm_r[0], t), lerp(self.arm_r[1], other.arm_r[1], t)),
            arm_l=(lerp(self.arm_l[0], other.arm_l[0], t), lerp(self.arm_l[1], other.arm_l[1], t)),
            leg_r=(lerp(self.leg_r[0], other.leg_r[0], t), lerp(self.leg_r[1], other.leg_r[1], t)),
            leg_l=(lerp(self.leg_l[0], other.leg_l[0], t), lerp(self.leg_l[1], other.leg_l[1], t)),
            halo=lerp(self.halo, other.halo, t),
            shards=lerp(self.shards, other.shards, t),
            glow=lerp(self.glow, other.glow, t),
            squash=lerp(self.squash, other.squash, t),
        )


def joints(pose: Pose) -> dict[str, tuple[float, float]]:
    """Прямая кинематика: суставы в арт-пространстве."""
    px, py = pose.root
    py *= pose.squash
    pelvis = (px, py)

    torso_dir = unit(90 + pose.lean)
    chest = add(pelvis, torso_dir, TORSO)
    neck = add(chest, unit(90 + pose.lean + pose.head_tilt * 0.4), NECK)
    head = add(neck, unit(90 + pose.lean + pose.head_tilt), HEAD_R * 0.5)

    perp = unit(pose.lean)
    sh_r = add(chest, perp, SHOULDER_W)
    sh_l = add(chest, perp, -SHOULDER_W)

    def arm(shoulder, angles):
        elbow = add(shoulder, unit(angles[0]), UPPER_ARM)
        hand = add(elbow, unit(angles[0] + angles[1]), FORE_ARM)
        return elbow, hand

    el_r, hand_r = arm(sh_r, pose.arm_r)
    el_l, hand_l = arm(sh_l, pose.arm_l)

    hip_r = add(pelvis, perp, HIP_W)
    hip_l = add(pelvis, perp, -HIP_W)

    def leg(hip, angles):
        knee = add(hip, unit(angles[0]), THIGH)
        shin_angle = angles[0] + angles[1]
        ankle = add(knee, unit(shin_angle), SHIN)
        # Стопа: при вертикальной голени смотрит вперёд (0°), при ударе — за ней.
        toe = add(ankle, unit((shin_angle + 90.0) * 0.35), FOOT)
        return knee, ankle, toe

    knee_r, ankle_r, toe_r = leg(hip_r, pose.leg_r)
    knee_l, ankle_l, toe_l = leg(hip_l, pose.leg_l)

    return {
        "pelvis": pelvis, "chest": chest, "neck": neck, "head": head,
        "sh_r": sh_r, "sh_l": sh_l, "el_r": el_r, "el_l": el_l,
        "hand_r": hand_r, "hand_l": hand_l,
        "hip_r": hip_r, "hip_l": hip_l,
        "knee_r": knee_r, "knee_l": knee_l,
        "ankle_r": ankle_r, "ankle_l": ankle_l,
        "toe_r": toe_r, "toe_l": toe_l,
    }


# --- Растеризация --------------------------------------------------------

def to_px(point) -> tuple[float, float]:
    return (AXIS[0] + point[0], AXIS[1] - point[1])


def _limb(draw, p1, p2, w1, w2, fill):
    """Трапеция от p1 к p2 с шириной w1→w2."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    pts = [
        to_px((p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2)),
        to_px((p2[0] + nx * w2 / 2, p2[1] + ny * w2 / 2)),
        to_px((p2[0] - nx * w2 / 2, p2[1] - ny * w2 / 2)),
        to_px((p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2)),
    ]
    draw.polygon(pts, fill=fill)


def _poly(draw, points, fill):
    draw.polygon([to_px(p) for p in points], fill=fill)


def _plate(draw, center, r, fill, sides: int = 6, rot: float = 90.0):
    pts = []
    for k in range(sides):
        ang = rot + k * (360.0 / sides)
        pts.append((center[0] + math.cos(math.radians(ang)) * r,
                    center[1] + math.sin(math.radians(ang)) * r))
    _poly(draw, pts, fill)


def _blade(draw, base, tip, half_w, fill):
    """Клинок: ромб от base к tip."""
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    mid = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2)
    _poly(draw, [
        tip,
        (mid[0] + nx * half_w, mid[1] + ny * half_w),
        base,
        (mid[0] - nx * half_w, mid[1] - ny * half_w),
    ], fill)


def draw_body(pose: Pose) -> tuple[Image.Image, Image.Image]:
    """Рисует тело. Возвращает (картинка, маска тела для хёртбоксов)."""
    img = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    j = joints(pose)
    C = COLORS

    # --- Дальняя рука ---
    _limb(draw, j["sh_l"], j["el_l"], 10, 8, C["obsidian"])
    _limb(draw, j["el_l"], j["hand_l"], 8, 6, C["obsidian"])
    _plate(draw, j["el_l"], 5, C["plate"])
    _blade(draw, j["hand_l"], add(j["hand_l"], unit(pose.arm_l[0] + pose.arm_l[1]), 9), 3, C["steel"])

    # --- Дальняя нога ---
    _limb(draw, j["hip_l"], j["knee_l"], 14, 11, C["obsidian"])
    _limb(draw, j["knee_l"], j["ankle_l"], 11, 8, C["obsidian"])
    _plate(draw, j["knee_l"], 6, C["plate"])
    _limb(draw, j["ankle_l"], j["toe_l"], 11, 5, C["obsidian"])
    _plate(draw, j["ankle_l"], 5, C["plate"])

    # --- Таз ---
    pelvis = j["pelvis"]
    _poly(draw, [
        (pelvis[0] - 9, pelvis[1] + 4),
        (pelvis[0] + 9, pelvis[1] + 4),
        (pelvis[0] + 7, pelvis[1] - 8),
        (pelvis[0] - 7, pelvis[1] - 8),
    ], C["plate"])

    # --- Корпус: широкая грудь, узкая талия ---
    chest = j["chest"]
    _limb(draw, pelvis, chest, 18, 27, C["plate"])
    # Грудная пластина-осколок.
    _poly(draw, [
        (chest[0] + 11, chest[1] + 2),
        (chest[0] + 14, chest[1] - 8),
        (chest[0] + 3, chest[1] - 15),
        (chest[0] - 6, chest[1] - 6),
        (chest[0] - 3, chest[1] + 6),
    ], C["plate_lt"])

    # --- Задние шипы (силуэт) ---
    back_base = add(chest, unit(pose.lean - 90), 1)
    for k, (ang, ln) in enumerate(((150, 16), (168, 21))):
        tip = add(back_base, unit(pose.lean + ang), ln)
        _blade(draw, back_base, tip, 3, C["obsidian"])

    # --- Плечи ---
    for side, sh in ((1, j["sh_r"]), (-1, j["sh_l"])):
        _poly(draw, [
            (sh[0] + 7 * side, sh[1] + 6),
            (sh[0] + 13 * side, sh[1] - 3),
            (sh[0] + 4 * side, sh[1] - 11),
            (sh[0] - 5 * side, sh[1] + 2),
        ], C["plate"])

    # --- Ближняя нога ---
    _limb(draw, j["hip_r"], j["knee_r"], 16, 13, C["plate_lt"])
    _limb(draw, j["knee_r"], j["ankle_r"], 13, 9, C["plate"])
    _plate(draw, j["knee_r"], 6, C["plate_lt"])
    _limb(draw, j["ankle_r"], j["toe_r"], 12, 6, C["plate"])
    _plate(draw, j["ankle_r"], 5, C["plate_lt"])

    # --- Ближняя рука ---
    _limb(draw, j["sh_r"], j["el_r"], 12, 10, C["plate_lt"])
    _limb(draw, j["el_r"], j["hand_r"], 10, 8, C["plate_lt"])
    _plate(draw, j["el_r"], 5, C["plate_lt"])
    arm_ang = pose.arm_r[0] + pose.arm_r[1]
    fist = add(j["hand_r"], unit(arm_ang), 3)
    _plate(draw, fist, 6, C["steel"])
    for k in (-1, 1):
        claw = add(fist, unit(arm_ang + 26 * k), 8)
        _blade(draw, fist, claw, 2.2, C["edge_lt"])

    # --- Голова ---
    hx, hy = j["head"]
    tilt = pose.lean + pose.head_tilt
    mask = []
    for ang, r in ((-160, 10), (-115, 12), (-60, 12), (-10, 11),
                   (45, 9), (100, 10), (150, 11), (190, 9)):
        a = math.radians(ang + tilt)
        mask.append((hx + math.cos(a) * r, hy + math.sin(a) * r))
    _poly(draw, mask, C["obsidian"])
    # Гребень-плавник: узкий, смотрит назад.
    fin_dir = unit(90 + tilt + 128)
    fin_tip = (hx + fin_dir[0] * 12, hy + fin_dir[1] * 12)
    _poly(draw, [
        (hx - 2, hy + HEAD_R - 7),
        fin_tip,
        (hx + 5, hy + HEAD_R - 8),
    ], C["violet_dim"])
    # Челюстная пластина.
    _poly(draw, [
        (hx + 3, hy - 4),
        (hx + 10, hy - 1),
        (hx + 6, hy - 8),
    ], C["plate_lt"])

    # Визор: тёмная полоса поперёк лица.
    d = ImageDraw.Draw(img)
    d.rectangle([AXIS[0] + hx - 9, AXIS[1] - hy - 4, AXIS[0] + hx + 10, AXIS[1] - hy + 2],
                fill=C["void"])

    # --- Автоматические контур и рим-лайт ---
    img = _outline_and_rim(img)

    # --- Светящиеся элементы (чёткие, поверх) ---
    d = ImageDraw.Draw(img)
    eye_y = hy + 1
    d.line([(AXIS[0] + hx - 8, AXIS[1] - eye_y), (AXIS[0] + hx + 8, AXIS[1] - eye_y)],
           fill=C["cyan"])
    d.point([(AXIS[0] + hx + 6, AXIS[1] - eye_y - 1)], fill=C["white"])
    # Ядро в груди.
    core = (chest[0] + 4, chest[1] - 5)
    cx, cy = to_px(core)
    d.polygon([(cx, cy - 5), (cx + 3, cy), (cx, cy + 5), (cx - 3, cy)], fill=C["cyan"])
    d.point([(cx, cy)], fill=C["white"])
    # Швы на конечностях.
    for a, b in ((j["hip_r"], j["knee_r"]), (j["knee_r"], j["ankle_r"]),
                 (j["sh_r"], j["el_r"]), (j["el_r"], j["hand_r"])):
        d.line([to_px(a), to_px(b)], fill=C["cyan_dim"])
    # Шов по корпусу.
    d.line([to_px(add(pelvis, unit(90 + pose.lean), 3)), to_px(add(chest, unit(90 + pose.lean), -4))],
           fill=C["cyan_dim"])
    # Кончики шипов.
    for ang, ln in ((150, 16), (168, 21)):
        tip = add(back_base, unit(pose.lean + ang), ln)
        d.point([to_px(tip)], fill=C["violet"])

    mask_img = Image.new("L", CANVAS, 0)
    mask_img.paste(img.split()[3])
    return img, mask_img


def _outline_and_rim(img: Image.Image) -> Image.Image:
    """Тёмный контур в 1 px по силуэту + холодный рим-лайт сверху-слева."""
    arr = np.array(img)
    alpha = arr[:, :, 3]
    body = alpha > 24

    dilated = np.zeros_like(body)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            dilated |= np.roll(np.roll(body, dy, 0), dx, 1)
    outline = dilated & ~body

    up_left = np.roll(np.roll(body, -1, 0), -1, 1)
    rim = body & ~up_left

    down_right = np.roll(np.roll(body, 1, 0), 1, 1)
    rim2 = body & ~down_right & ~rim

    arr[:, :, 0][outline] = COLORS["void"][0]
    arr[:, :, 1][outline] = COLORS["void"][1]
    arr[:, :, 2][outline] = COLORS["void"][2]
    arr[:, :, 3][outline] = 255

    edge = np.array(COLORS["edge_lt"], dtype=np.int16)
    mixed = (arr[:, :, :3].astype(np.int16) * 0.35 + edge * 0.65).astype(np.uint8)
    arr[:, :, 0][rim] = mixed[:, :, 0][rim]
    arr[:, :, 1][rim] = mixed[:, :, 1][rim]
    arr[:, :, 2][rim] = mixed[:, :, 2][rim]

    # Обратная кромка — приглушённый циан (эффект «подсветки изнутри»).
    cyan_dim = np.array(COLORS["cyan_dim"], dtype=np.int16)
    mixed2 = (arr[:, :, :3].astype(np.int16) * 0.45 + cyan_dim * 0.55).astype(np.uint8)
    arr[:, :, 0][rim2] = mixed2[:, :, 0][rim2]
    arr[:, :, 1][rim2] = mixed2[:, :, 1][rim2]
    arr[:, :, 2][rim2] = mixed2[:, :, 2][rim2]

    return Image.fromarray(arr, "RGBA")


def draw_halo(pose: Pose) -> Image.Image:
    """Осколки, вращающиеся вокруг корпуса."""
    layer = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    j = joints(pose)
    chest = j["chest"]
    for i in range(3):
        if i / 3 >= max(0.0, min(1.0, pose.shards)):
            continue
        ang = pose.halo + i * 120
        radius = 26 + (i % 2) * 3
        cx = chest[0] + math.cos(math.radians(ang)) * radius
        cy = chest[1] + math.sin(math.radians(ang)) * radius * 0.5 - 8
        size = 3.0 + (i % 2) * 1.0
        pts = []
        for k in range(3):
            a = math.radians(ang * 1.6 + k * 120)
            pts.append(to_px((cx + math.cos(a) * size, cy + math.sin(a) * size)))
        d.polygon(pts, fill=(*(COLORS["cyan"] if i % 2 == 0 else COLORS["violet"]), 235))
    return layer


def _glow_layer(pose: Pose) -> Image.Image:
    """Слой свечения: ядро, визор, кромки осколков."""
    layer = Image.new("RGB", CANVAS, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    j = joints(pose)
    chest = j["chest"]
    head = j["head"]
    strength = max(0.0, min(1.6, pose.glow))

    def blob(point, radius, color, alpha):
        x, y = to_px(point)
        c = tuple(int(ch * alpha * strength) for ch in color)
        d.ellipse([x - radius, y - radius, x + radius, y + radius], fill=c)

    blob((chest[0] + 5, chest[1] - 7), 3.5, COLORS["cyan"], 0.5)
    blob((head[0] + 4, head[1] + 1), 3.0, COLORS["cyan"], 0.45)
    for i in range(3):
        ang = pose.halo + i * 120
        radius = 26 + (i % 2) * 3
        cx = chest[0] + math.cos(math.radians(ang)) * radius
        cy = chest[1] + math.sin(math.radians(ang)) * radius * 0.5 - 8
        blob((cx, cy), 2.5, COLORS["cyan"] if i % 2 == 0 else COLORS["violet"], 0.4)
    return layer


def render(pose: Pose) -> tuple[Image.Image, Image.Image]:
    """Полный кадр: тело + осколки + свечение. Возвращает (кадр, маска тела)."""
    body, mask = draw_body(pose)
    halo = draw_halo(pose)
    img = Image.alpha_composite(halo, body)   # осколки всегда позади тела

    glow = _glow_layer(pose).filter(ImageFilter.GaussianBlur(1.8))
    base = np.asarray(img.convert("RGB")).astype(np.int16)
    glow_arr = np.asarray(glow).astype(np.int16)
    summed = np.clip(base + glow_arr, 0, 255).astype(np.uint8)
    out = Image.fromarray(summed, "RGB").convert("RGBA")
    out.putalpha(img.split()[3])
    return out, mask


def bbox_of_mask(mask: Image.Image, threshold: int = 24) -> tuple[int, int, int, int] | None:
    arr = np.asarray(mask)
    ys, xs = np.where(arr > threshold)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def clsn_of_mask(mask: Image.Image, inset: int = 1) -> list[tuple[int, int, int, int]]:
    """Хёртбокс в координатах MUGEN (относительно axis, y вниз)."""
    box = bbox_of_mask(mask)
    if box is None:
        return []
    x1, y1, x2, y2 = box
    return [(
        x1 - AXIS[0] + inset,
        y1 - AXIS[1] + inset,
        x2 - AXIS[0] - inset + 1,
        y2 - AXIS[1] - inset,
    )]
