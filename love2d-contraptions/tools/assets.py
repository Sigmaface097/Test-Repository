#!/usr/bin/env python3
"""Генератор всех ассетов игры: PNG-спрайты, шрифт, WAV-звуки, музыка.

Ничего не скачивается: всё рисуется и синтезируется кодом.
Запуск: python3 tools/assets.py
"""
from __future__ import annotations

import math
import pathlib
import random
import struct
import wave

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = ROOT / "assets"
PARTS = A / "parts"
SFX = A / "sfx"
MUS = A / "music"

INK = (10, 13, 23, 255)
WOOD = (190, 136, 74, 255)
WOOD_D = (126, 84, 42, 255)
METAL = (146, 158, 176, 255)
METAL_D = (74, 84, 104, 255)
STEEL = (196, 206, 220, 255)
CYAN = (33, 211, 238, 255)
MAGENTA = (227, 59, 161, 255)
LIME = (158, 242, 89, 255)
AMBER = (255, 190, 60, 255)
RED = (226, 74, 92, 255)
GLASS = (170, 236, 250, 255)
WHITE = (255, 255, 255, 255)
BLACK = (26, 26, 32, 255)

S = 64  # размер спрайта в пикселях


def canvas():
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def rbox(d, box, r, fill, outline=None, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


# ------------------------------------------------------------------ рамы ----
def frame_wood(d):
    rbox(d, (6, 10, 58, 54), 6, WOOD, WOOD_D, 3)
    for y in (22, 32, 42):
        d.line((9, y, 55, y), fill=WOOD_D, width=2)
    for x, y in ((12, 14), (52, 14), (12, 50), (52, 50)):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=METAL_D)


def frame_metal(d):
    rbox(d, (5, 9, 59, 55), 5, METAL, METAL_D, 3)
    d.rectangle((9, 13, 55, 51), outline=METAL_D, width=2)
    for x in range(13, 56, 10):
        for y in (17, 47):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=STEEL)
    d.line((12, 44, 52, 18), fill=AMBER, width=4)


def seat(d):
    rbox(d, (8, 10, 56, 54), 12, CYAN, INK, 3)
    for dx in (-9, 9):
        d.ellipse((32 + dx - 7, 26 - 7, 32 + dx + 7, 26 + 7), fill=WHITE)
        d.ellipse((32 + dx - 3, 26 - 2, 32 + dx + 3, 26 + 4), fill=INK)
    d.arc((18, 32, 46, 50), 200, 340, fill=INK, width=3)


# ---------------------------------------------------------------- колёса ----
def wheel(d, radius, tread, hub):
    cx = cy = 32
    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=BLACK, outline=INK, width=2)
    for i in range(12):
        a = i * math.pi / 6
        d.line((cx + math.cos(a) * (radius - 2), cy + math.sin(a) * (radius - 2),
                cx + math.cos(a) * (radius - 7), cy + math.sin(a) * (radius - 7)), fill=tread, width=2)
    d.ellipse((cx - radius * 0.5, cy - radius * 0.5, cx + radius * 0.5, cy + radius * 0.5), fill=hub)
    for i in range(4):
        a = i * math.pi / 2 + 0.3
        d.line((cx, cy, cx + math.cos(a) * radius * 0.45, cy + math.sin(a) * radius * 0.45), fill=METAL_D, width=3)
    d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=INK)


def track(d):
    rbox(d, (4, 16, 60, 48), 14, BLACK, INK, 3)
    for x in range(10, 58, 7):
        d.line((x, 18, x, 46), fill=METAL_D, width=2)
    for cx in (16, 32, 48):
        d.ellipse((cx - 9, 23, cx + 9, 41), fill=METAL, outline=METAL_D, width=2)
        d.ellipse((cx - 3, 29, cx + 3, 35), fill=INK)


# -------------------------------------------------------------- двигатели ----
def engine(d, power):
    body = {1: (86, 96, 116, 255), 2: (110, 122, 146, 255), 3: (146, 158, 176, 255)}[power]
    accent = {1: CYAN, 2: AMBER, 3: MAGENTA}[power]
    rbox(d, (8, 14, 50, 52), 6, body, INK, 3)
    d.rectangle((12, 18, 46, 30), fill=accent, outline=INK, width=2)   # головка
    for x in range(15, 45, 8):
        d.line((x, 18, x, 30), fill=INK, width=2)
    d.ellipse((24, 36, 40, 52), fill=METAL_D, outline=INK, width=2)    # маховик
    d.ellipse((29, 41, 35, 47), fill=accent)
    d.line((50, 20, 60, 14), fill=METAL_D, width=5)                    # выхлоп
    if power == 3:
        d.ellipse((14, 34, 26, 46), fill=RED)
        d.text((16, 36), "V8", font=ImageFont.truetype("DejaVuSans.ttf", 9), fill=WHITE)


def fan(d):
    d.ellipse((6, 6, 58, 58), fill=METAL_D, outline=INK, width=3)
    d.ellipse((12, 12, 52, 52), fill=(30, 34, 48, 255))
    for i in range(3):
        a = i * 2 * math.pi / 3
        d.polygon([(32, 32),
                   (32 + math.cos(a) * 19, 32 + math.sin(a) * 19),
                   (32 + math.cos(a + 0.6) * 15, 32 + math.sin(a + 0.6) * 15)], fill=CYAN)
    d.ellipse((27, 27, 37, 37), fill=STEEL, outline=INK)


def propeller(d):
    d.polygon([(30, 6), (34, 8), (34, 56), (30, 58)], fill=WOOD, outline=WOOD_D)
    d.line((24, 10, 24, 54), fill=WOOD_D, width=2)
    d.ellipse((25, 25, 39, 39), fill=METAL, outline=INK, width=2)
    d.ellipse((29, 29, 35, 35), fill=AMBER)


def rotor(d):
    for i in range(4):
        a = i * math.pi / 2
        d.line((32, 32, 32 + math.cos(a) * 26, 32 + math.sin(a) * 26), fill=STEEL, width=6)
    d.ellipse((23, 23, 41, 41), fill=METAL_D, outline=INK, width=2)
    d.ellipse((28, 28, 36, 36), fill=CYAN)


# ----------------------------------------------------------------- аэро ----
def wing(d):
    d.polygon([(4, 40), (60, 28), (60, 38), (4, 50)], fill=(236, 226, 206, 255), outline=WOOD_D)
    for x in range(10, 60, 10):
        d.line((x, 39, x, 49), fill=WOOD_D, width=2)
    d.line((6, 44, 58, 33), fill=WOOD, width=2)
    d.ellipse((30, 36, 34, 46), fill=METAL)


def tail(d):
    d.polygon([(30, 56), (40, 56), (52, 12), (40, 12)], fill=(236, 226, 206, 255), outline=WOOD_D)
    d.line((34, 52, 46, 16), fill=WOOD_D, width=2)
    d.line((30, 56, 52, 56), fill=WOOD, width=4)


def umbrella(d, color):
    d.pieslice((6, 8, 58, 60), 180, 360, fill=color, outline=INK, width=2)
    for a in (210, 240, 270, 300, 330):
        rad = math.radians(a)
        d.line((32, 32, 32 + math.cos(rad) * 25, 32 + math.sin(rad) * 25), fill=INK, width=1)
    d.line((32, 32, 32, 56), fill=WOOD_D, width=3)
    d.arc((24, 48, 34, 58), 0, 120, fill=WOOD_D, width=3)


# ------------------------------------------------------------- механика ----
def spring(d):
    for i, y in enumerate(range(10, 54, 7)):
        x = 18 if i % 2 == 0 else 46
        d.line((x, y, 64 - x, y + 7), fill=STEEL, width=5)
    d.rectangle((12, 4, 52, 10), fill=METAL, outline=INK)
    d.rectangle((12, 52, 52, 60), fill=METAL, outline=INK)


def piston(d):
    d.rectangle((14, 10, 50, 34), fill=METAL, outline=INK, width=2)
    d.rectangle((20, 14, 44, 30), fill=STEEL)
    d.rectangle((28, 34, 36, 58), fill=STEEL, outline=INK, width=2)
    d.ellipse((20, 44, 44, 56), fill=METAL_D, outline=INK, width=2)
    for x in range(18, 46, 8):
        d.line((x, 10, x, 34), fill=METAL_D, width=2)


def balloon(d):
    d.ellipse((10, 2, 54, 44), fill=RED, outline=INK, width=2)
    d.ellipse((18, 8, 34, 22), fill=(255, 200, 200, 255))
    d.polygon([(30, 44), (34, 44), (33, 50), (31, 50)], fill=RED)
    d.line((32, 50, 32, 60), fill=INK, width=2)


SPRITES = {
    "frame_wood": frame_wood,
    "frame_metal": frame_metal,
    "seat": seat,
    "wheel_small": lambda d: wheel(d, 15, METAL_D, METAL),
    "wheel_med": lambda d: wheel(d, 19, METAL_D, METAL),
    "wheel_off": lambda d: wheel(d, 22, AMBER, METAL_D),
    "track": track,
    "engine_small": lambda d: engine(d, 1),
    "engine_med": lambda d: engine(d, 2),
    "engine_big": lambda d: engine(d, 3),
    "fan": fan,
    "propeller": propeller,
    "rotor": rotor,
    "wing_wood": wing,
    "tail": tail,
    "umbrella_y": lambda d: umbrella(d, AMBER),
    "umbrella_b": lambda d: umbrella(d, BLACK),
    "spring": spring,
    "piston": piston,
    "balloon": balloon,
}


def make_sprites() -> None:
    PARTS.mkdir(parents=True, exist_ok=True)
    for name, fn in SPRITES.items():
        img, d = canvas()
        fn(d)
        img.save(PARTS / f"{name}.png")
    print(f"спрайтов: {len(SPRITES)} -> {PARTS.relative_to(ROOT)}")


# ------------------------------------------------------------------ шрифт ----
GLYPHS = (
    " !\"#$%&'()*+,-./0123456789:;<=>?@"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_"
    "abcdefghijklmnopqrstuvwxyz{|}~"
    "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
    "«»—…№"
)
FONT_H = 24
MARK = (255, 255, 255, 1)   # почти невидимая «метка» ширины глифа


def make_font() -> None:
    """LÖVE определяет границы глифов по ПЕРВОЙ строке картинки: цвет пикселя
    (0,0) — разделитель, а каждый непрозрачный отрезок в верхней строке — глиф.
    Поэтому сверху кладём почти невидимую метку нужной ширины, под ней рисуем
    букву. Так работают все ImageFont в LÖVE."""
    font = ImageFont.truetype("DejaVuSans.ttf", 18)
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    glyphs = list(GLYPHS)
    gap = 2

    widths = []
    for ch in glyphs:
        if ch == " ":
            widths.append(6)
        else:
            bbox = probe.textbbox((0, 0), ch, font=font)
            widths.append(max(1, bbox[2] - bbox[0] + 2))

    total = 2 + sum(w + gap for w in widths) + 2
    img = Image.new("RGBA", (total, FONT_H + 1), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    x = 2
    for ch, w in zip(glyphs, widths):
        d.rectangle((x, 0, x + w - 1, 0), fill=MARK)      # метка ширины
        if ch != " ":
            d.text((x, 1), ch, font=font, fill=WHITE)
        x += w + gap

    img.save(A / "font.png")
    (A / "font_chars.txt").write_text("".join(glyphs), encoding="utf-8")

    # проверка тем же алгоритмом, что и в LÖVE: пробеги не-(0,0,0,0) в первой строке
    px = img.load()
    spacer = px[0, 0]
    runs, i = 0, 0
    while i < total:
        while i < total and px[i, 0] == spacer:
            i += 1
        if i >= total:
            break
        while i < total and px[i, 0] != spacer:
            i += 1
        runs += 1
    print(f"шрифт: {len(glyphs)} глифов, полоса {total}x{FONT_H + 1}, пробегов: {runs}")
    if runs != len(glyphs):
        print("  ВНИМАНИЕ: число пробегов не совпадает с числом глифов!")


# ------------------------------------------------------------------- звук ----
RATE = 22050


def write_wav(path: pathlib.Path, samples: list[float], rate: int = RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray()
    for s in samples:
        v = int(max(-1.0, min(1.0, s)) * 32000)
        frames += struct.pack("<h", v)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))


def sq(t: float, f: float, duty: float = 0.5) -> float:
    return 1.0 if (t * f) % 1.0 < duty else -1.0


def saw(t: float, f: float) -> float:
    return 2.0 * ((t * f) % 1.0) - 1.0


def env(u: float, attack: float = 0.01, decay: float = 1.0) -> float:
    if u < attack:
        return u / attack
    return max(0.0, (1.0 - (u - attack) / max(0.001, decay - attack)))


def tone_wav(path, dur, fn) -> None:
    n = int(RATE * dur)
    write_wav(path, [fn(i / RATE, i / n) for i in range(n)])


def make_sounds() -> None:
    tone_wav(SFX / "click.wav", 0.06, lambda t, u: sq(t, 900, 0.3) * 0.3 * env(u, 0.005, 0.06))
    tone_wav(SFX / "place.wav", 0.09, lambda t, u: sq(t, 520, 0.4) * 0.32 * env(u, 0.005, 0.09))
    tone_wav(SFX / "remove.wav", 0.09, lambda t, u: sq(t, 300, 0.4) * 0.3 * env(u, 0.005, 0.09))
    tone_wav(SFX / "thud.wav", 0.35, lambda t, u: (
        (random.random() * 2 - 1) * 0.35 + math.sin(2 * math.pi * (90 - 40 * u) * t) * 0.55
    ) * env(u, 0.002, 0.35) * 0.9)
    tone_wav(SFX / "spring.wav", 0.3, lambda t, u: (
        math.sin(2 * math.pi * (220 + 700 * u) * t) * 0.5 + (random.random() * 2 - 1) * 0.06
    ) * env(u, 0.005, 0.3))
    tone_wav(SFX / "launch.wav", 0.5, lambda t, u: (
        saw(t, 40 + 90 * u) * 0.35 + (random.random() * 2 - 1) * 0.2
    ) * env(u, 0.01, 0.5))
    tone_wav(SFX / "win.wav", 0.7, lambda t, u: 0.34 * env(u, 0.01, 0.7) * (
        math.sin(2 * math.pi * [523, 659, 784, 1046][min(3, int(u * 4))] * t)
    ))
    tone_wav(SFX / "lose.wav", 0.7, lambda t, u: 0.32 * env(u, 0.01, 0.7) * (
        math.sin(2 * math.pi * [392, 330, 262, 196][min(3, int(u * 4))] * t)
    ))

    # петля двигателя (0.5 с)
    tone_wav(SFX / "engine.wav", 0.5, lambda t, u: (
        saw(t, 68) * 0.28 + sq(t, 34, 0.35) * 0.22 + (random.random() * 2 - 1) * 0.05
    ) * 0.9)


def make_music() -> None:
    """Чиптюн-петля ~12 секунд: бас, арпеджио, хэты."""
    bpm = 116.0
    beat = 60.0 / bpm
    bars = 8
    total = beat * 4 * bars
    n = int(RATE * total)
    prog = [
        [220.0, 261.6, 329.6], [174.6, 220.0, 261.6],
        [196.0, 246.9, 293.7], [164.8, 207.7, 246.9],
    ]
    samples = []
    for i in range(n):
        t = i / RATE
        bar = int(t / (beat * 4)) % bars
        chord = prog[bar % len(prog)]
        local = t % (beat * 4)
        # бас
        bass = saw(t, chord[0] / 2) * 0.22 * (1.0 if (local % beat) < beat * 0.75 else 0.0)
        # арпеджио
        step = int((t / (beat / 2)) % 3)
        arp = sq(t, chord[step] * 2, 0.25) * 0.10
        # хэт
        hat = 0.0
        if (t % (beat / 2)) < 0.03:
            hat = (random.random() * 2 - 1) * 0.05
        # мягкая обёртка, чтобы петля не щёлкала
        fade = min(1.0, t / 0.05) * min(1.0, (total - t) / 0.05)
        samples.append((bass + arp + hat) * fade)
    write_wav(MUS / "loop.wav", samples)


def main() -> None:
    A.mkdir(parents=True, exist_ok=True)
    make_sprites()
    make_font()
    make_sounds()
    make_music()
    print("ассеты готовы")


if __name__ == "__main__":
    random.seed(7)
    main()
