#!/usr/bin/env python3
"""Синтез звука и музыки для мода «Radioactive».

Всё кодом: гейгеровские щелчки, тяжёлый «радиационный» удар, звуки меню
и зацикленная эмбиент-тема (дрон + аккорды + щелчки). Петля собирается так,
чтобы стык был бесшовным: все огибающие периодичны по длине петли.

Запуск: python3 mods/radioactive/tools/make_sfx.py
"""
import os
import wave

import numpy as np
from PIL import Image

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(MOD, "assets", "sounds")


# ------------------------------------------------------------------ утилиты
def t_axis(n):
    return np.arange(n) / SR


def fft_band(x, lo, hi, slope=2.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    mask = 1.0 / (1.0 + (lo / f) ** slope) / (1.0 + (f / hi) ** slope)
    return np.fft.irfft(X * mask, n=len(x))


def fft_lowpass(x, hi, slope=3.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    return np.fft.irfft(X / (1.0 + (f / hi) ** slope), n=len(x))


def env_exp(n, tau, attack=0.002):
    t = t_axis(n)
    return np.clip(t / max(attack, 1e-6), 0, 1) * np.exp(-t / tau)


def glide(t, f0, f1, curve=1.0):
    p = (t / t[-1]) ** curve
    return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * p) / SR)


def soft_clip(x, drive=1.8):
    return np.tanh(x * drive) / np.tanh(drive)


def normalize(x, peak=0.9):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def stereo(x, width=0.18, haas_ms=2.0):
    d = int(SR * haas_ms / 1000.0)
    right = np.concatenate([np.zeros(d), x[:-d]]) if d > 0 else x.copy()
    mid = 0.5 * (x + right)
    side = fft_band(0.5 * (x - right), 400, 12000, 2.0)
    side = side / (np.max(np.abs(side)) + 1e-9) * np.max(np.abs(mid))
    return np.stack([mid + side * width, mid - side * width], axis=1)


def save_wav(name, x, peak=0.9):
    os.makedirs(OUT, exist_ok=True)
    data = np.clip(normalize(x, peak), -1, 1)
    pcm = (data * 32767).astype("<i2")
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(2 if pcm.ndim == 2 else 1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def geiger_click(dur=0.05, bright=1.0):
    """Один сухой щелчок счётчика Гейгера."""
    n = int(SR * dur)
    t = t_axis(n)
    noise = np.random.randn(n)
    click = fft_band(noise, 1800 * bright, 11000, 1.1) * env_exp(n, 0.006, 0.0002)
    body = np.sin(2 * np.pi * 2200 * t) * env_exp(n, 0.008, 0.0003)
    thud = np.sin(2 * np.pi * 180 * t) * env_exp(n, 0.02, 0.001)
    return click * 0.85 + body * 0.45 + thud * 0.35


# ------------------------------------------------------------------ звуки
def rad_hit():
    """Тяжёлый «радиационный» удар: суб-дроп, зелёный скрежет, щелчки."""
    dur = 1.0
    n = int(SR * dur)
    t = t_axis(n)

    sub = glide(t, 140, 38, 0.85) * env_exp(n, 0.26, 0.001)
    grit = fft_band(np.random.randn(n), 900, 5200, 1.3) * env_exp(n, 0.10, 0.0005)
    metal = np.zeros(n)
    for ratio, amp, tau in ((1.0, 0.35, 0.42), (3.1, 0.28, 0.26), (6.7, 0.18, 0.15)):
        metal += amp * np.sin(2 * np.pi * 196 * ratio * t) * env_exp(n, tau, 0.001)

    x = sub * 1.2 + grit * 0.55 + metal * 0.6

    # несколько щелчков сразу после удара
    for pos, vol in ((0.02, 0.5), (0.11, 0.35), (0.19, 0.25), (0.28, 0.18)):
        c = geiger_click()
        i = int(SR * pos)
        seg = min(len(c), n - i)
        x[i:i + seg] += c[:seg] * vol

    x = fft_lowpass(x, 11000)
    return stereo(soft_clip(x, 1.7), 0.24)


def rad_ui(open_=True):
    """Звук меню: восходящий (открытие) или нисходящий (закрытие) щелчок-свип."""
    dur = 0.42
    n = int(SR * dur)
    t = t_axis(n)

    f0, f1 = (520, 1180) if open_ else (1180, 520)
    tone = glide(t, f0, f1, 0.7) * env_exp(n, 0.09, 0.002)
    tone2 = glide(t, f0 * 2, f1 * 2, 0.7) * env_exp(n, 0.05, 0.002) * 0.4
    air = fft_band(np.random.randn(n), 2500, 12000, 1.4) * env_exp(n, 0.045, 0.001) * 0.5
    click = geiger_click() * 0.5
    x = tone * 0.8 + tone2 + air
    x[:len(click)] += click
    x = fft_lowpass(x, 13000)
    return stereo(soft_clip(x, 1.5), 0.16)


def rad_irradiate():
    """Карта «заражается»: шипящий всплеск с подъёмом и гейгеровской дробью."""
    dur = 0.85
    n = int(SR * dur)
    t = t_axis(n)

    hiss = fft_band(np.random.randn(n), 1500, 10000, 1.2)
    hiss *= (t / t[-1]) ** 1.6 * np.clip((t[-1] - t) / 0.12, 0, 1)
    tone = glide(t, 900, 300, 1.2) * env_exp(n, 0.25, 0.01) * 0.5

    x = hiss * 0.85 + tone
    rng = np.random.default_rng(11)
    for pos in np.sort(rng.uniform(0.02, dur - 0.08, 9)):
        c = geiger_click()
        i = int(SR * pos)
        seg = min(len(c), n - i)
        x[i:i + seg] += c[:seg] * 0.45

    x = fft_lowpass(x, 12000)
    return stereo(soft_clip(x, 1.5), 0.2)


def crossfade_loop(x, fade=1.2):
    """Бесшовная петля: хвост плавно вклеивается в начало (равномощный кроссфейд).

    x должен быть длиннее нужной петли на `fade` секунд.
    """
    n = int(SR * fade)
    y = x[:len(x) - n].copy()
    tail = x[len(y):len(y) + n]
    ramp = np.linspace(0, 1, n)[:, None]
    up, down = np.sin(ramp * np.pi / 2), np.cos(ramp * np.pi / 2)
    y[:n] = y[:n] * up + tail * down
    return y


def radioactive_loop(seconds=24.0):
    """Бесшовная петля: дрон + аккорды + щелчки + высокий шиммер."""
    fade = 1.2
    n = int(SR * (seconds + fade))
    t = t_axis(n)
    loop_phase = 2 * np.pi * t / seconds  # ровно один оборот за петлю

    # --- дрон (низ) ---
    drone = (
        0.55 * np.sin(2 * np.pi * 55.0 * t)
        + 0.30 * np.sin(2 * np.pi * 82.5 * t + 0.7)
        + 0.16 * np.sin(2 * np.pi * 110.0 * t + 1.9)
    )
    drone *= 0.55 + 0.45 * (0.5 + 0.5 * np.cos(loop_phase))          # медленная пульсация
    drone = fft_lowpass(drone, 320)

    # --- аккорды: A-minor-9, медленные наплывы ---
    chord = np.zeros(n)
    notes = [220.0, 261.63, 329.63, 392.0, 493.88]  # A C E G B
    for i, f0 in enumerate(notes):
        ph = loop_phase * (1 + i % 2) + i * 0.9
        amp = 0.10 + 0.05 * np.sin(ph)
        vib = 1.0 + 0.0025 * np.sin(2 * np.pi * 0.35 * t + i)
        chord += amp * np.sin(2 * np.pi * f0 * vib * t + ph)
    chord = fft_band(chord, 180, 2400, 1.6)

    # --- шиммер: высокий шум с периодической огибающей ---
    shimmer = fft_band(np.random.randn(n), 4500, 14000, 1.2)
    shimmer *= 0.16 * (0.5 + 0.5 * np.cos(loop_phase * 2 + 1.1))

    # --- щелчки Гейгера (только внутрь петли, хвосты не пересекают стык) ---
    clicks = np.zeros(n)
    rng = np.random.default_rng(7)
    for _ in range(26):
        pos = rng.uniform(0.05, seconds - 0.12)
        c = geiger_click()
        i = int(SR * pos)
        seg = min(len(c), n - i)
        clicks[i:i + seg] += c[:seg] * rng.uniform(0.25, 0.8)

    x = drone * 0.5 + chord * 0.75 + shimmer + clicks * 0.5
    x = fft_lowpass(x, 15000)

    # мягкое «дыхание» по стерео
    st = stereo(soft_clip(x, 1.25), 0.3, 3.0)
    return crossfade_loop(st, fade)


# ------------------------------------------------------------------ анализ
def analyze(signals, path):
    width = 560
    rows = []
    for name, x in signals:
        mono = x.mean(axis=1) if x.ndim == 2 else x
        n_fft = 1024
        hop = max(1, len(mono) // width)
        cols = max(1, (len(mono) - n_fft) // hop)
        spec = np.zeros((128, cols))
        for i in range(cols):
            seg = mono[i * hop:i * hop + n_fft] * np.hanning(n_fft)
            spec[:, i] = 20 * np.log10(np.abs(np.fft.rfft(seg))[:128] + 1e-6)
        spec = np.clip((spec + 72) / 72, 0, 1) ** 1.7
        img = Image.fromarray((spec[::-1] * 255).astype("uint8")).resize((width, 110), Image.BILINEAR).convert("RGB")

        env = np.abs(mono)
        k = max(1, len(env) // width)
        env = env[:k * width].reshape(-1, k).max(axis=1)
        env = (env / (env.max() + 1e-9) * 46).astype(int)
        wave = Image.new("RGB", (width, 50), (8, 12, 9))
        wd = wave.load()
        for i, v in enumerate(env[:width]):
            for y in range(50 - 1, 50 - 1 - v, -1):
                wd[i, y] = (150, 240, 150)

        tile = Image.new("RGB", (width, 168), (0, 0, 0))
        tile.paste(img, (0, 0))
        tile.paste(wave, (0, 116))
        rows.append(tile)

    sheet = Image.new("RGB", (width, sum(r.height + 10 for r in rows)), (12, 16, 12))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 10
    sheet.save(path)
    print("анализ:", path)


def main():
    hit = rad_hit()
    open_ = rad_ui(True)
    close = rad_ui(False)
    irr = rad_irradiate()
    music = radioactive_loop(24.0)

    save_wav("rad_hit.wav", hit, 0.92)
    save_wav("rad_open.wav", open_, 0.75)
    save_wav("rad_close.wav", close, 0.70)
    save_wav("rad_irradiate.wav", irr, 0.85)
    save_wav("radioactive_loop.wav", music, 0.82)

    docs = os.path.normpath(os.path.join(MOD, "..", "..", "docs"))
    os.makedirs(docs, exist_ok=True)
    analyze([("hit", hit), ("open", open_), ("irradiate", irr), ("music", music)],
            os.path.join(docs, "radioactive_sfx.png"))

    # проверка стыка петли: разница между последним и первым сэмплом
    mono = music.mean(axis=1)
    seam = np.concatenate([mono[-4000:], mono[:4000]])
    step = np.max(np.abs(np.diff(seam)))
    typical = np.percentile(np.abs(np.diff(mono)), 99.9)
    print(f"петля: {len(mono)/SR:.1f} c, шаг на стыке {step:.4f} против типичного {typical:.4f}")
    for name, x in (("hit", hit), ("open", open_), ("close", close), ("irradiate", irr)):
        m = x.mean(axis=1)
        print(f"{name}: {len(m)/SR:.2f} c, peak {np.max(np.abs(m)):.2f}")


if __name__ == "__main__":
    main()
