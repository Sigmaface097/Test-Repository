#!/usr/bin/env python3
"""Генератор мода «ГРОЗА-7» для Rusted Warfare.

Всё содержимое мода создаётся кодом: спрайты (PNG), звуки (WAV) и описания
юнита (.ini). Ручных файлов нет — запустил скрипт, получил готовый мод.

    pip install -r requirements.txt
    python mods/rw-storm/build.py

Результат: mods/rw-storm/units/storm/ — папка, которую нужно положить
в <Rusted Warfare>/mods/units/.
"""

from __future__ import annotations

import math
import random
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

ROOT = Path(__file__).resolve().parent
UNIT_DIR = ROOT / "units" / "storm"

SS = 4                      # суперсэмплинг: рисуем крупнее, потом уменьшаем
FRAME = 96                  # размер кадра спрайта, пикселей
SAMPLE_RATE = 44100

# ----------------------------------------------------------------- палитра

STEEL_DARK = (34, 40, 52)
STEEL = (74, 86, 104)
STEEL_LIGHT = (126, 142, 164)
EDGE = (18, 22, 30)
ACCENT = (232, 152, 40)      # янтарные акценты
ACCENT_HOT = (255, 214, 120)
ENERGY = (96, 214, 255)      # холодное свечение двигателей
RUST = (120, 74, 48)


# ------------------------------------------------------------------- утилиты

def new_layer(size: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def downscale(image: Image.Image, size: int) -> Image.Image:
    return image.resize((size, size), Image.LANCZOS)


def glow(image: Image.Image, radius: float, strength: float) -> Image.Image:
    """Мягкое свечение: размытая копия ярких пикселей поверх оригинала."""
    blurred = image.filter(ImageFilter.GaussianBlur(radius))
    alpha = blurred.split()[3].point(lambda value: int(value * strength))
    blurred.putalpha(alpha)
    result = Image.new("RGBA", image.size, (0, 0, 0, 0))
    result.alpha_composite(blurred)
    result.alpha_composite(image)
    return result


def soft_layer(image: Image.Image, blur: float = 0.0) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Отдельный слой: перекрывающиеся полупрозрачные фигуры смешиваются, а не затирают."""
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    if blur:
        layer._blur = blur  # noqa: SLF001 - запомним радиус для composite
    return layer, draw


def composite(image: Image.Image, layer: Image.Image, blur: float = 0.0) -> Image.Image:
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    result = image.copy()
    result.alpha_composite(layer)
    return result


def panel(draw: ImageDraw.ImageDraw, box, color, light=42, bevel=2) -> None:
    """Металлическая панель: основа, светлая верхняя кромка, тёмный контур."""
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=color, outline=EDGE, width=max(1, bevel // 2))
    top = tuple(min(255, channel + light) for channel in color)
    bottom = tuple(max(0, channel - light // 2) for channel in color)
    draw.line([(x0, y0), (x1, y0)], fill=top, width=bevel)
    draw.line([(x0, y1), (x1, y1)], fill=bottom, width=bevel)


def poly(draw: ImageDraw.ImageDraw, points, color, outline=EDGE, width=1) -> None:
    draw.polygon(points, fill=color)
    draw.line(points[0] + points[-1:][0:1], fill=outline) if False else None
    draw.line([*points, points[0]], fill=outline, width=width, joint="curve")


def rivets(draw: ImageDraw.ImageDraw, positions, color=STEEL_LIGHT) -> None:
    for x, y in positions:
        draw.ellipse([x - 1, y - 1, x + 1, y + 1], fill=color)


# ------------------------------------------------------------- спрайт корпуса

def draw_body_frame(index: int, total: int) -> Image.Image:
    """Шагающий корпус-платформа. Фаза анимации гоняет ноги и свечение."""
    size = FRAME * SS
    image, draw = new_layer(size)
    phase = (index / total) * math.tau

    cx, cy = size // 2, size // 2 + int(4 * SS)

    # ноги: две опоры, качаются в противофазе
    for side, offset in ((1, math.sin(phase)), (-1, math.sin(phase + math.pi))):
        hip_x = cx + side * int(26 * SS)
        knee_y = cy + int((16 + 7 * offset) * SS)
        foot_x = hip_x + side * int((8 + 12 * offset) * SS)
        foot_y = cy + int((34 + 7 * offset) * SS)
        draw.line([(hip_x, cy + int(8 * SS)), (hip_x, knee_y)],
                  fill=STEEL_DARK, width=int(7 * SS))
        draw.line([(hip_x, knee_y), (foot_x, foot_y)],
                  fill=STEEL, width=int(6 * SS))
        draw.ellipse([foot_x - 8 * SS, foot_y - 3 * SS, foot_x + 8 * SS, foot_y + 4 * SS],
                     fill=STEEL_DARK, outline=EDGE, width=SS)

    # нижняя плита с двигателями
    panel(draw, [cx - 30 * SS, cy + 6 * SS, cx + 30 * SS, cy + 18 * SS], STEEL_DARK)
    for offset in (-18, 0, 18):
        flicker = 0.55 + 0.45 * abs(math.sin(phase * 2 + offset))
        color = tuple(int(channel * flicker) for channel in ENERGY)
        draw.ellipse([cx + (offset - 6) * SS, cy + 10 * SS,
                      cx + (offset + 6) * SS, cy + 17 * SS], fill=color)

    # основной корпус
    body = [(cx - 30 * SS, cy - 10 * SS), (cx - 20 * SS, cy - 24 * SS),
            (cx + 20 * SS, cy - 24 * SS), (cx + 30 * SS, cy - 10 * SS),
            (cx + 24 * SS, cy + 8 * SS), (cx - 24 * SS, cy + 8 * SS)]
    poly(draw, body, STEEL)
    poly(draw, [(cx - 22 * SS, cy - 20 * SS), (cx + 22 * SS, cy - 20 * SS),
                (cx + 16 * SS, cy - 12 * SS), (cx - 16 * SS, cy - 12 * SS)], STEEL_LIGHT)
    rivets(draw, [(cx - 24 * SS, cy - 6 * SS), (cx + 24 * SS, cy - 6 * SS),
                  (cx - 18 * SS, cy + 2 * SS), (cx + 18 * SS, cy + 2 * SS)])

    # кабина
    panel(draw, [cx - 10 * SS, cy - 22 * SS, cx + 10 * SS, cy - 14 * SS], (46, 56, 74), light=26)
    draw.line([(cx - 8 * SS, cy - 20 * SS), (cx + 8 * SS, cy - 20 * SS)], fill=ACCENT, width=SS)

    # энергетические полосы по бокам
    for side in (-1, 1):
        draw.line([(cx + side * 26 * SS, cy - 8 * SS), (cx + side * 26 * SS, cy + 4 * SS)],
                  fill=ENERGY, width=2 * SS)

    image = downscale(image, FRAME)
    return glow(image, 2.0, 0.55)


def draw_turret() -> Image.Image:
    """Спаренная пушка с барабанами: крупный силуэт, читаемые стволы."""
    size = FRAME * SS
    image, draw = new_layer(size)
    cx = size // 2

    barrel_top = int(6 * SS)
    barrel_bottom = int(44 * SS)
    for offset in (-9, 9):
        x = cx + offset * SS
        draw.rectangle([x - 5 * SS, barrel_top, x + 5 * SS, barrel_bottom],
                       fill=STEEL_DARK, outline=EDGE, width=SS)
        draw.line([(x - 3 * SS, barrel_top + SS), (x - 3 * SS, barrel_bottom - SS)],
                  fill=STEEL_LIGHT, width=2 * SS)
        # дульный тормоз
        draw.rectangle([x - 8 * SS, barrel_top, x + 8 * SS, barrel_top + 7 * SS],
                       fill=STEEL, outline=EDGE, width=SS)
        draw.rectangle([x - 8 * SS, barrel_top + 12 * SS, x + 8 * SS, barrel_top + 18 * SS],
                       fill=STEEL_DARK, outline=EDGE, width=SS)
        draw.ellipse([x - 5 * SS, barrel_top + 2 * SS, x + 5 * SS, barrel_top + 6 * SS],
                     fill=(16, 18, 24))

    # корпус башни
    turret_body = [(cx - 26 * SS, 44 * SS), (cx - 20 * SS, 30 * SS),
                   (cx + 20 * SS, 30 * SS), (cx + 26 * SS, 44 * SS),
                   (cx + 22 * SS, 70 * SS), (cx - 22 * SS, 70 * SS)]
    poly(draw, turret_body, STEEL)
    poly(draw, [(cx - 17 * SS, 34 * SS), (cx + 17 * SS, 34 * SS),
                (cx + 13 * SS, 42 * SS), (cx - 13 * SS, 42 * SS)], STEEL_LIGHT)

    # барабаны боеприпасов
    for side in (-1, 1):
        x = cx + side * 20 * SS
        draw.ellipse([x - 7 * SS, 50 * SS, x + 7 * SS, 64 * SS],
                     fill=STEEL_DARK, outline=EDGE, width=SS)
        draw.ellipse([x - 3 * SS, 54 * SS, x + 3 * SS, 60 * SS], fill=ACCENT)

    # оптика и подсветка
    draw.ellipse([cx - 4 * SS, 36 * SS, cx + 4 * SS, 44 * SS], fill=ENERGY)
    draw.line([(cx - 20 * SS, 68 * SS), (cx + 20 * SS, 68 * SS)], fill=ACCENT, width=2 * SS)
    rivets(draw, [(cx - 18 * SS, 62 * SS), (cx + 18 * SS, 62 * SS),
                  (cx - 14 * SS, 46 * SS), (cx + 14 * SS, 46 * SS)])

    # центрируем башню по пивоту кадра: игра вращает её вокруг центра картинки
    shifted = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shifted.alpha_composite(image, (0, 10 * SS))
    image = downscale(shifted, FRAME)
    return glow(image, 1.8, 0.5)


def draw_wreck() -> Image.Image:
    """Обломки: обгоревший корпус без свечения."""
    size = FRAME * SS
    image, draw = new_layer(size)
    cx, cy = size // 2, size // 2
    random.seed(4)
    for _ in range(9):
        x = cx + random.randint(-26, 18) * SS
        y = cy + random.randint(-18, 22) * SS
        w = random.randint(4, 11) * SS
        h = random.randint(3, 8) * SS
        shade = random.choice([RUST, STEEL_DARK, (58, 50, 44)])
        draw.rectangle([x, y, x + w, y + h], fill=shade, outline=EDGE, width=SS)
    draw.ellipse([cx - 20 * SS, cy + 6 * SS, cx + 20 * SS, cy + 20 * SS], fill=(26, 24, 24))
    return downscale(image, FRAME)


# ---------------------------------------------------------------- эффекты

def fx_muzzle(frame: int = 0, frames: int = 4) -> Image.Image:
    """Вспышка дульного среза: яркое ядро и расходящиеся лучи."""
    size = FRAME * SS
    image, draw = new_layer(size)
    cx, cy = size // 2, size // 2
    progress = frame / max(1, frames - 1)
    radius = (10 + 16 * progress) * SS
    core = int(255 * (1 - 0.35 * progress))
    fade = max(0.0, 1.0 - progress)
    layer, ldraw = soft_layer(image)
    ldraw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                  fill=(255, core, 150, int(220 * fade)))
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        length = radius * (1.5 if angle % 90 == 0 else 1.0)
        ldraw.line([(cx, cy), (cx + math.cos(rad) * length, cy + math.sin(rad) * length)],
                   fill=(255, 240, 190, int(190 * fade)), width=2 * SS)
    image = composite(image, layer, blur=1.5)
    return glow(downscale(image, FRAME), 2.6, 0.85)


def fx_explosion(frame: int, frames: int = 8) -> Image.Image:
    """Взрыв: растущее огненное ядро, ударное кольцо, дым и осколки."""
    size = FRAME * SS
    image, draw = new_layer(size)
    cx = cy = size // 2
    progress = frame / max(1, frames - 1)

    # дым — на отдельном слое, чтобы не затирать огонь
    smoke = Image.new("RGBA", image.size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(smoke)
    radius = (16 + 32 * progress) * SS
    sdraw.ellipse([cx - radius * 1.1, cy - radius * 1.1,
                   cx + radius * 1.1, cy + radius * 1.1],
                  fill=(78, 72, 68, int(38 + 42 * progress)))
    image = composite(image, smoke, blur=7.0)
    draw = ImageDraw.Draw(image)

    outer = (12 + 32 * progress) * SS
    for factor, color in ((1.0, (236, 110, 44, int(200 * (1 - progress * 0.65)))),
                          (0.72, (255, 176, 78, int(230 * (1 - progress * 0.55)))),
                          (0.44, (255, 238, 186, int(250 * (1 - progress * 0.4)))),
                          (0.22, (255, 255, 245, int(255 * (1 - progress * 0.25))))):
        colour = color[:3] + (max(0, min(255, color[3])),)
        layer, ldraw = soft_layer(image)
        ldraw.ellipse([cx - outer * factor, cy - outer * factor,
                       cx + outer * factor, cy + outer * factor], fill=colour)
        image = composite(image, layer)
    draw = ImageDraw.Draw(image)

    # ударное кольцо
    if progress < 0.8:
        ring = outer * (1.05 + 0.5 * progress)
        draw.ellipse([cx - ring, cy - ring, cx + ring, cy + ring],
                     outline=(255, 226, 176, int(160 * (1 - progress))), width=2 * SS)

    # осколки
    random.seed(11 + frame)
    sparks, spark_draw = soft_layer(image)
    for _ in range(12):
        angle = random.uniform(0, math.tau)
        distance = outer * random.uniform(0.9, 1.7)
        x = cx + math.cos(angle) * distance
        y = cy + math.sin(angle) * distance
        spark_draw.ellipse([x - 2 * SS, y - 2 * SS, x + 2 * SS, y + 2 * SS],
                           fill=(255, 214, 150, int(230 * (1 - progress))))
    image = composite(image, sparks, blur=1.0)

    return glow(downscale(image, FRAME), 2.2, 0.7)


def fx_smoke(frame: int, frames: int = 6) -> Image.Image:
    size = FRAME * SS
    image, draw = new_layer(size)
    cx, cy = size // 2, size // 2
    progress = frame / max(1, frames - 1)
    random.seed(21 + frame)
    for _ in range(7):
        x = cx + random.randint(-14, 14) * SS
        y = cy + random.randint(-14, 14) * SS
        radius = (4 + 10 * progress) * SS
        alpha = int(150 * (1 - progress))
        draw.ellipse([x - radius, y - radius, x + radius, y + radius],
                     fill=(96, 92, 88, alpha))
    return downscale(image, FRAME).filter(ImageFilter.GaussianBlur(1.6))


def fx_spark(frame: int, frames: int = 4) -> Image.Image:
    size = FRAME * SS
    image, draw = new_layer(size)
    cx, cy = size // 2, size // 2
    progress = frame / max(1, frames - 1)
    random.seed(31 + frame)
    for _ in range(14):
        angle = random.uniform(0, math.tau)
        distance = random.uniform(6, 26) * SS * (0.4 + progress)
        x = cx + math.cos(angle) * distance
        y = cy + math.sin(angle) * distance
        draw.line([(cx, cy), (x, y)],
                  fill=(255, 232, 170, int(220 * (1 - progress))), width=SS)
    return glow(downscale(image, FRAME), 2.0, 0.9)


def fx_dust(frame: int, frames: int = 5) -> Image.Image:
    size = FRAME * SS
    image, draw = new_layer(size)
    cx, cy = size // 2, size // 2
    progress = frame / max(1, frames - 1)
    radius = (6 + 16 * progress) * SS
    draw.ellipse([cx - radius, cy - radius * 0.55, cx + radius, cy + radius * 0.55],
                 fill=(150, 132, 108, int(110 * (1 - progress))))
    return downscale(image, FRAME).filter(ImageFilter.GaussianBlur(2.0))


def fx_glow() -> Image.Image:
    size = 32 * SS
    image, draw = new_layer(size)
    cx = cy = size // 2
    draw.ellipse([cx - 9 * SS, cy - 9 * SS, cx + 9 * SS, cy + 9 * SS],
                 fill=(150, 236, 255, 220))
    return glow(downscale(image, 32), 3.0, 1.0)


# ------------------------------------------------------------------- звуки

def _sine(freq: float, seconds: float, sample_rate: int = SAMPLE_RATE):
    t = np.arange(int(sample_rate * seconds)) / sample_rate
    return np.sin(2 * math.pi * freq * t)


def _noise(seconds: float, sample_rate: int = SAMPLE_RATE, seed: int = 0):
    rng = np.random.default_rng(seed)
    return rng.normal(0, 1, int(sample_rate * seconds))


def _envelope(signal, attack=0.005, decay=1.0, power=3.0):
    length = len(signal)
    t = np.linspace(0, 1, length)
    env = np.exp(-power * t / max(decay, 1e-6))
    rise = np.clip(t / max(attack, 1e-6), 0, 1)
    return signal * env * rise


def _lowpass(signal, cutoff: float, sample_rate: int = SAMPLE_RATE):
    """Простой однополюсный фильтр — убирает «цифровую» резкость."""
    alpha = math.exp(-2 * math.pi * cutoff / sample_rate)
    output = np.zeros_like(signal)
    previous = 0.0
    for index, value in enumerate(signal):
        previous = alpha * previous + (1 - alpha) * value
        output[index] = previous
    return output


def _finish(signal, peak=0.85):
    signal = signal / (np.max(np.abs(signal)) + 1e-9) * peak
    return (signal * 32767).astype(np.int16)


def sound_cannon() -> np.ndarray:
    """Выстрел: низкий удар, щелчок и металлический звон."""
    body = _envelope(_sine(70, 0.75) + 0.6 * _sine(45, 0.75), decay=0.35, power=4)
    crack = _envelope(_noise(0.75, seed=3), decay=0.12, power=6) * 0.8
    ring = _envelope(_sine(880, 0.75) * 0.15, decay=0.25, power=5)
    mix = body + _lowpass(crack, 4200) + ring
    return _finish(np.nan_to_num(mix), 0.92)


def sound_explosion() -> np.ndarray:
    """Взрыв: широкополосный шум, сабовый гул и хвост обломков."""
    rumble = _envelope(_sine(38, 2.4), decay=0.9, power=2) * 1.0
    blast = _envelope(_noise(2.4, seed=7), decay=0.5, power=2.5)
    blast = _lowpass(blast, 2600)
    debris = _envelope(_noise(2.4, seed=9), decay=1.4, power=6) * 0.35
    debris = _lowpass(debris, 7000)
    return _finish(np.nan_to_num(rumble + blast + debris), 0.95)


def sound_select() -> np.ndarray:
    """Отклик на выбор: два коротких чистых тона."""
    a = _envelope(_sine(880, 0.08) * 0.5, decay=0.05, power=2)
    b = _envelope(_sine(1320, 0.16) * 0.4, decay=0.12, power=3)
    mix = np.concatenate([a, b])
    return _finish(np.nan_to_num(mix), 0.55)


def sound_move_order() -> np.ndarray:
    """Приказ идти: короткий восходящий сигнал."""
    total = np.zeros(int(SAMPLE_RATE * 0.28))
    for index, freq in enumerate((520, 700, 900)):
        start = int(index * 0.07 * SAMPLE_RATE)
        tone = _envelope(_sine(freq, 0.09) * 0.4, decay=0.05, power=2)
        total[start:start + len(tone)] += tone
    return _finish(np.nan_to_num(total), 0.5)


def sound_attack_order() -> np.ndarray:
    """Приказ атаковать: две нисходящие частоты, злее."""
    total = np.zeros(int(SAMPLE_RATE * 0.3))
    for index, freq in enumerate((740, 560)):
        start = int(index * 0.09 * SAMPLE_RATE)
        tone = _envelope(_sine(freq, 0.12) * 0.5, decay=0.06, power=2)
        tone += _envelope(_noise(0.12, seed=5 + index), decay=0.05, power=4) * 0.25
        total[start:start + len(tone)] += tone
    return _finish(np.nan_to_num(total), 0.6)


def write_wav(path: Path, samples: np.ndarray) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(samples.tobytes())


# --------------------------------------------------------------- изображения

def sheet(frames: list[Image.Image], path: Path) -> None:
    """Горизонтальная лента кадров — так Rusted Warfare читает анимации."""
    width = FRAME * len(frames)
    canvas = Image.new("RGBA", (width, FRAME), (0, 0, 0, 0))
    for index, frame in enumerate(frames):
        canvas.paste(frame, (index * FRAME, 0))
    canvas.save(path)


def require_numpy() -> None:
    if np is None:
        raise SystemExit("нужен numpy: python -m pip install -r requirements.txt")


# --------------------------------------------------------------------- ini

INI = """\
# ГРОЗА-7 — тяжёлая осадная платформа. Сгенерировано build.py, руками не правим.

[core]
name: stormWalker
displayText: ГРОЗА-7
displayText_en: STORM-7
displayDescription: -Тяжёлая осадная платформа\\n -Дальний залп, большой урон по площади\\n -Медленная, но живучая\\n -Дорогая в содержании
displayDescription_en: -Heavy siege platform\\n -Long range, heavy area damage\\n -Slow but tough\\n -Expensive to field
class: CustomUnitMetadata
price: 4200
maxHp: 4600
mass: 12000
armour: 12
techLevel: 2
buildSpeed: 26s
radius: 26
displayRadius: 26
energyMax: 120
energyRegen: 2.2
energyNeedsToRechargeToFull: true
isBio: false
softCollisionOnAll: 6
fogOfWarSightRange: 24
numBitsOnDeath: 8
explodeOnDeath: true
soundOnDeath: storm_death.wav
soundOnNewSelection: storm_select.wav
soundOnMoveOrder: storm_move.wav
soundOnAttackOrder: storm_attack.wav
builtFrom_1_name: landFactory
builtFrom_1_pos: 6

[graphics]
total_frames: {total_frames}
frame_width: {frame}
frame_height: {frame}
image: storm_body.png
image_wreak: storm_wreck.png
image_turret: storm_turret.png
image_shadow: AUTO
shadowOffsetX: 3
shadowOffsetY: 3
scaleImagesTo: 42
scaleTurretImagesTo: 36
animation_idle_start: 0
animation_idle_end: {idle_end}
animation_idle_speed: 9
animation_idle_pingPong: true
animation_moving_start: {move_start}
animation_moving_end: {move_end}
animation_moving_speed: 7
movementEffect: CUSTOM:stormDust
movementEffectRate: 0.28
dustEffect: false

[attack]
canAttack: true
canAttackFlyingUnits: true
canAttackLandUnits: true
canAttackUnderwaterUnits: false
turretSize: 26
turretTurnSpeed: 1.7
maxAttackRange: 215
shootDelay: 2.6s
isFixedFiring: false
turretMultiTargeting: false

[turret_1]
x: 0
y: -3
idleDir: 270
projectile: 1
energyUsage: 14
turnSpeed: 2.2
turnSpeedAcceleration: 1.1
shoot_sound: storm_cannon.wav
shoot_sound_vol: 0.55
shoot_flame: small
shoot_light: #FFD8A0CC
recoilOffset: -4
recoilOutTime: 6
recoilReturnTime: 14
canShoot: true

[projectile_1]
directDamage: 150
areaDamage: 95
areaRadius: 34
life: 150
speed: 7.5
drawSize: 0.9
image: storm_shell.png
targetGround: true
targetGroundSpread: 6
effectOnCreate: CUSTOM:stormMuzzle, CUSTOM:stormSpark
explodeEffect: CUSTOM:stormBoom

[effect_stormMuzzle]
life: 12
attachedToUnit: true
image: fx_muzzle.png
total_frames: 4
animateFrameStart: 0
animateFrameEnd: 3
animateFrameSpeed: 1.4
scaleFrom: 0.55
scaleTo: 0.85
drawUnderUnits: false
priority: high

[effect_stormSpark]
life: 16
attachedToUnit: true
image: fx_spark.png
total_frames: 4
animateFrameStart: 0
animateFrameEnd: 3
animateFrameSpeed: 2.0
scaleFrom: 0.4
scaleTo: 0.6
dirOffsetRandom: 180
priority: high

[effect_stormBoom]
life: 46
attachedToUnit: false
image: fx_explosion.png
total_frames: 8
animateFrameStart: 0
animateFrameEnd: 7
animateFrameSpeed: 1.1
scaleFrom: 0.5
scaleTo: 1.5
drawUnderUnits: false
priority: high

[effect_stormSmoke]
life: 70
attachedToUnit: false
image: fx_smoke.png
total_frames: 6
animateFrameStart: 0
animateFrameEnd: 5
animateFrameSpeed: 0.5
scaleFrom: 0.6
scaleTo: 1.2
alpha: 0.7
drawUnderUnits: true
priority: low

[effect_stormDust]
life: 26
attachedToUnit: false
image: fx_dust.png
total_frames: 5
animateFrameStart: 0
animateFrameEnd: 4
animateFrameSpeed: 0.8
scaleFrom: 0.5
scaleTo: 1.0
alpha: 0.5
drawUnderUnits: true
priority: low

[effect_stormGlow]
life: 0.4
attachedToUnit: true
image: fx_glow.png
scaleFrom: 0.7
scaleTo: 0.7
alpha: 0.6
drawUnderUnits: false

[movement]
movementType: LAND
moveSpeed: 0.55
maxTurnSpeed: 1.8
moveAccelerationSpeed: 0.08
moveDecelerationSpeed: 0.12

[ai]
useAsBuilder: false
buildPriority: 0.05
"""

MOD_INFO = """\
[mod]
title: ГРОЗА-7 — осадная платформа
description: Один новый юнит: тяжёлая осадная платформа «ГРОЗА-7». Все спрайты и звуки сгенерированы кодом (build.py). Собирается на landFactory, 2-й технологический уровень.
"""


# -------------------------------------------------------------------- сборка

def build_preview() -> None:
    """Картинка-превью мода: юнит на фоне поля, рядом эффекты. Только для README."""
    width, height = 480, 260
    canvas = Image.new("RGBA", (width, height), (26, 30, 38, 255))
    draw = ImageDraw.Draw(canvas)
    for y in range(height):
        shade = 34 - int(12 * y / height)
        draw.line([(0, y), (width, y)], fill=(shade, shade + 4, shade + 10, 255))
    for x in range(0, width, 40):
        draw.line([(x, 0), (x, height)], fill=(38, 42, 52, 120))

    body = Image.open(UNIT_DIR / "storm_body.png").crop((0, 0, FRAME, FRAME))
    turret = Image.open(UNIT_DIR / "storm_turret.png")
    shell = Image.open(UNIT_DIR / "storm_shell.png")
    boom = Image.open(UNIT_DIR / "fx_explosion.png")
    muzzle = Image.open(UNIT_DIR / "fx_muzzle.png")

    def frame_at(sheet_path_worth, index, frame_w):
        return index * frame_w

    scale = 2
    body = body.resize((FRAME * scale, FRAME * scale), Image.NEAREST)
    turret = turret.resize((FRAME * scale, FRAME * scale), Image.NEAREST)

    canvas.alpha_composite(body, (40, 60))
    canvas.alpha_composite(turret, (40, 60))
    canvas.alpha_composite(body, (180, 60))
    canvas.alpha_composite(turret, (180, 60))

    for index in range(4):
        flash = muzzle.crop((index * FRAME, 0, (index + 1) * FRAME, FRAME))
        flash = flash.resize((FRAME * scale, FRAME * scale), Image.NEAREST)
        canvas.alpha_composite(flash, (180 - 40 + index * 4, 8 + index * 4))

    boom_frame = boom.crop((5 * FRAME, 0, 6 * FRAME, FRAME)).resize((FRAME * scale * 2,) * 2, Image.NEAREST)
    canvas.alpha_composite(boom_frame, (290, 30))

    shell = shell.resize((32, 32), Image.NEAREST)
    canvas.alpha_composite(shell, (300, 200))

    canvas.convert("RGB").save(ROOT / "preview.png")
    notes = (ROOT / "units" / "storm" / "storm.ini").read_text(encoding="utf-8")
    assert "[core]" in notes


def build_art() -> dict[str, int]:
    idle_frames = 8
    move_frames = 4
    body_frames = [draw_body_frame(index, idle_frames) for index in range(idle_frames)]
    body_frames += [draw_body_frame(index, move_frames) for index in range(move_frames)]
    sheet(body_frames, UNIT_DIR / "storm_body.png")

    draw_turret().save(UNIT_DIR / "storm_turret.png")
    draw_wreck().save(UNIT_DIR / "storm_wreck.png")

    sheet([fx_muzzle(frame) for frame in range(4)], UNIT_DIR / "fx_muzzle.png")
    sheet([fx_explosion(frame) for frame in range(8)], UNIT_DIR / "fx_explosion.png")
    sheet([fx_smoke(frame) for frame in range(6)], UNIT_DIR / "fx_smoke.png")
    sheet([fx_spark(frame) for frame in range(4)], UNIT_DIR / "fx_spark.png")
    sheet([fx_dust(frame) for frame in range(5)], UNIT_DIR / "fx_dust.png")
    fx_glow().save(UNIT_DIR / "fx_glow.png")

    shell = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    pen = ImageDraw.Draw(shell)
    pen.ellipse([2, 4, 14, 12], fill=(255, 200, 120, 240))
    pen.ellipse([5, 6, 11, 10], fill=(255, 250, 220, 255))
    glow(shell, 2.0, 0.9).save(UNIT_DIR / "storm_shell.png")

    return {"всего кадров корпуса": len(body_frames),
            "idle_end": idle_frames - 1,
            "move_start": idle_frames,
            "move_end": idle_frames + move_frames - 1}


def build_audio() -> None:
    write_wav(UNIT_DIR / "storm_cannon.wav", sound_cannon())
    write_wav(UNIT_DIR / "storm_death.wav", sound_explosion())
    write_wav(UNIT_DIR / "storm_select.wav", sound_select())
    write_wav(UNIT_DIR / "storm_move.wav", sound_move_order())
    write_wav(UNIT_DIR / "storm_attack.wav", sound_attack_order())


def main() -> int:
    UNIT_DIR.mkdir(parents=True, exist_ok=True)
    require_numpy()

    frames = build_art()
    build_audio()

    (UNIT_DIR / "storm.ini").write_text(
        INI.format(total_frames=frames["всего кадров корпуса"], frame=FRAME,
                   idle_end=frames["idle_end"], move_start=frames["move_start"],
                   move_end=frames["move_end"]),
        encoding="utf-8",
    )
    (ROOT / "mod-info.txt").write_text(MOD_INFO, encoding="utf-8")
    build_preview()

    files = sorted(path.name for path in UNIT_DIR.iterdir() if path.is_file())
    print(f"мод собран: {UNIT_DIR}")
    print(f"файлов: {len(files)}")
    for name in files:
        print(f"  {name}")
    print("\nдальше: python tools/rw_lint.py mods/rw-storm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
