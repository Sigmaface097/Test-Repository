#!/usr/bin/env python3
"""Синтез звуков для джокера «Grey Reversal» — кодом, без чужих сэмплов.

Идея звука: «обратный негатив». Свелл растёт до предела и обрывается,
металлические обертоны едут вниз, а после удара остаётся обратный хвост
(реверберация, играющая задом наперёд) — холодно, серо, жёстко.

Запуск: python3 mods/grey_reversal/tools/make_sfx.py
"""
import os
import wave

import numpy as np
from PIL import Image

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(MOD, "assets", "sounds")


# ---------------------------------------------------------------- утилиты
def t_axis(dur):
    return np.arange(int(SR * dur)) / SR


def env_exp(n, tau, attack=0.002):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-6), 0, 1)
    return a * np.exp(-t / tau)


def fft_band(x, lo, hi, slope=2.0):
    """Мягкий полосовой фильтр через спектр (устойчиво, без биквадов)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    mask = 1.0 / (1.0 + (lo / f) ** slope) / (1.0 + (f / hi) ** slope)
    return np.fft.irfft(X * mask, n=len(x))


def fft_lowpass(x, hi, slope=3.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    mask = 1.0 / (1.0 + (f / hi) ** slope)
    return np.fft.irfft(X * mask, n=len(x))


def glide_sine(t, f0, f1, curve=1.0):
    """Синус с плавным сдвигом частоты (фаза интегрируется — без щелчков)."""
    p = (t / t[-1]) ** curve
    f = f0 + (f1 - f0) * p
    phase = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(phase)


def soft_clip(x, drive=2.0):
    return np.tanh(x * drive) / np.tanh(drive)


def bitcrush(x, bits=9):
    q = 2 ** bits
    return np.round(x * q) / q


def normalize(x, peak=0.92):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * peak


def reverse_reverb(x, decay=0.30, pre=0.0, mix=0.5):
    """Обратный хвост: свёртка с перевёрнутым затухающим шумом."""
    n_ir = int(SR * decay)
    ir = np.random.randn(n_ir) * np.exp(-np.arange(n_ir) / (SR * decay * 0.35))
    ir = fft_lowpass(ir, 5200) * np.hanning(n_ir)
    ir = ir[::-1]
    ir /= np.max(np.abs(ir)) + 1e-9

    wet = np.convolve(x, ir)[:len(x)]
    wet /= np.max(np.abs(wet)) + 1e-9
    wet *= np.max(np.abs(x))

    # хвост должен «подъезжать» к источнику — сдвигаем его назад
    shift = int(SR * pre)
    if shift > 0:
        wet = np.concatenate([np.zeros(shift), wet[:-shift]])

    return x * (1 - mix) + wet * mix


def stereo(x, width=0.18, haas_ms=2.0):
    """Ширина без фазовой каши: в side идёт только верх (низ остаётся в центре)."""
    d = int(SR * haas_ms / 1000.0)
    right = np.concatenate([np.zeros(d), x[:-d]]) if d > 0 else x.copy()
    mid = 0.5 * (x + right)
    side = fft_band(0.5 * (x - right), 400, 12000, slope=2.0)
    side = side / (np.max(np.abs(side)) + 1e-9) * np.max(np.abs(mid))
    return np.stack([mid + side * width, mid - side * width], axis=1)


def save_wav(path, x, peak=0.92):
    x = normalize(x, peak)
    data = np.clip(x, -1.0, 1.0)
    pcm = (data * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2 if pcm.ndim == 2 else 1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ---------------------------------------------------------------- звук 1: апгрейд
def grey_up():
    """Обратный свелл: растёт, гудит вниз по тону и обрывается в пустоту."""
    dur = 1.05
    t = t_axis(dur)
    n = len(t)

    body = glide_sine(t, 1500, 190, curve=1.6)
    body += 0.55 * glide_sine(t, 2250, 285, curve=1.6)
    body += 0.35 * glide_sine(t, 750, 95, curve=1.3)

    # металлический призвук, «вползающий» сверху
    shimmer = np.random.randn(n) * 0.0
    for ratio, amp in ((6.5, 0.22), (8.2, 0.15), (11.0, 0.10)):
        ph = np.cumsum((1500 * ratio) + (190 * ratio - 1500 * ratio) * (t / t[-1]) ** 1.6) * 2 * np.pi / SR
        shimmer += amp * np.sin(ph) * (0.4 + 0.6 * t / t[-1])

    air = fft_band(np.random.randn(n), 1400, 9000, slope=1.5)
    sub = glide_sine(t, 120, 44, curve=1.4)

    x = body * 1.15 + shimmer * 1.35 + air * 0.30 + sub * 0.55

    # обратная огибающая: медленно вверх, резкий обрыв
    rise = (t / t[-1]) ** 3.2
    cut = np.clip((t[-1] - t) / 0.035, 0, 1)
    x *= rise * cut

    # обратный хвост перед обрывом — «всасывание»
    x = reverse_reverb(x, decay=0.45, pre=0.55, mix=0.42)

    # финальный низкий «выдох» после обрыва
    thump_t = t_axis(0.35)
    thump = glide_sine(thump_t, 120, 46, 1.2) * env_exp(len(thump_t), 0.11)
    start = n - int(SR * 0.02)
    x = np.concatenate([x, np.zeros(int(SR * 0.30))])
    seg = np.zeros_like(x)
    seg[start:start + len(thump)] = thump[:len(seg[start:start + len(thump)])]
    x = x + seg * 0.55

    x = fft_lowpass(x, 10500)
    x = bitcrush(x, 10)
    return stereo(soft_clip(x, 1.5), width=0.22)


# ---------------------------------------------------------------- звук 2: удар
def grey_hit():
    """Тяжёлый удар: суб-дроп, металлический звон и обратный «всосанный» хвост."""
    dur = 1.25
    t = t_axis(dur)
    n = len(t)

    # низ
    sub = glide_sine(t, 155, 40, curve=0.8) * env_exp(n, 0.30, attack=0.001)

    # транзиент
    click = fft_band(np.random.randn(n), 300, 9000, slope=1.2) * env_exp(n, 0.035, attack=0.0005)

    # низкая «плита» — даёт вес
    plate = np.zeros(n)
    for f0, amp, tau in ((54, 0.55, 0.55), (82, 0.34, 0.42), (110, 0.22, 0.32)):
        plate += amp * np.sin(2 * np.pi * f0 * t) * env_exp(n, tau, attack=0.004)

    # металл (негармонические обертоны)
    metal = np.zeros(n)
    for ratio, amp, tau in ((1.0, 0.55, 0.60), (2.76, 0.75, 0.45), (5.40, 0.85, 0.30),
                            (8.93, 0.65, 0.20), (13.1, 0.40, 0.14)):
        metal += amp * np.sin(2 * np.pi * 210 * ratio * t) * env_exp(n, tau, attack=0.001)

    # сухой хруст в середине — «кость треснула»
    crack = fft_band(np.random.randn(n), 1200, 4800, slope=1.4) * env_exp(n, 0.045, attack=0.0003)

    # «пустота»: шум, всасываемый в точку удара
    void = fft_band(np.random.randn(n), 400, 5200, slope=1.8)
    void *= (np.exp(-((t - 0.16) ** 2) / (2 * 0.09 ** 2))) * 0.22

    x = sub * 1.30 + plate * 1.00 + click * 0.30 + metal * 0.82 + crack * 0.52 + void * 0.20
    x = reverse_reverb(x, decay=0.38, pre=0.34, mix=0.26)

    x = fft_lowpass(x, 12000)
    x = bitcrush(x, 10)
    return stereo(soft_clip(x, 2.0), width=0.26)


# ---------------------------------------------------------------- звук 3: тик
def grey_tick():
    """Короткий «щелчок пустоты» — когда джокер срабатывает на сбросе."""
    dur = 0.34
    t = t_axis(dur)
    n = len(t)

    tick = fft_band(np.random.randn(n), 2200, 12000, slope=1.2) * env_exp(n, 0.030, attack=0.0003)
    tone = np.sin(2 * np.pi * 880 * t) * env_exp(n, 0.07, attack=0.001)
    tone2 = np.sin(2 * np.pi * 1318 * t) * env_exp(n, 0.045, attack=0.001) * 0.6
    low = glide_sine(t, 327, 150, 1.0) * env_exp(n, 0.10, attack=0.002)

    x = tick * 0.70 + tone * 0.88 + tone2 * 0.55 + low * 0.62
    x = reverse_reverb(x, decay=0.22, pre=0.16, mix=0.25)
    x = fft_lowpass(x, 9000)
    x = bitcrush(x, 10)
    return stereo(soft_clip(x, 1.6), width=0.14)


# ---------------------------------------------------------------- анализ картинкой
def analyze(signals, path):
    """Спектрограмма + огибающая, чтобы глазами проверить структуру звука."""
    pad = 8
    width = 520
    rows = []
    for name, x in signals:
        mono = x.mean(axis=1) if x.ndim == 2 else x
        n_fft = 1024
        hop = max(1, len(mono) // width)
        cols = (len(mono) - n_fft) // hop
        spec = np.zeros((128, cols))
        for i in range(cols):
            seg = mono[i * hop:i * hop + n_fft] * np.hanning(n_fft)
            s = np.abs(np.fft.rfft(seg))[:128]
            spec[:, i] = 20 * np.log10(s + 1e-6)
        spec = np.clip((spec + 72) / 72, 0, 1) ** 1.7
        img = Image.fromarray((spec[::-1] * 255).astype("uint8")).resize((width, 128), Image.BILINEAR).convert("RGB")

        env = np.abs(mono)
        k = max(1, len(env) // width)
        env = env[:k * width].reshape(-1, k).max(axis=1)
        env = (env / (env.max() + 1e-9) * 60).astype(int)
        wave_img = Image.new("RGB", (width, 60), (10, 10, 14))
        wd = wave_img.load()
        for i, v in enumerate(env[:width]):
            for y in range(60 - 1, 60 - 1 - v, -1):
                wd[i, y] = (200, 200, 210)

        tile = Image.new("RGB", (width, 128 + 60 + pad), (0, 0, 0))
        tile.paste(img, (0, 0))
        tile.paste(wave_img, (0, 128 + pad))
        rows.append(tile)

    sheet = Image.new("RGB", (width, sum(r.height + 12 for r in rows)), (18, 16, 22))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 12
    sheet.save(path)
    print("анализ:", path)


def main():
    os.makedirs(OUT, exist_ok=True)
    up = grey_up()
    hit = grey_hit()
    tick = grey_tick()

    save_wav(os.path.join(OUT, "grey_up.wav"), up, 0.88)
    save_wav(os.path.join(OUT, "grey_hit.wav"), hit, 0.94)
    save_wav(os.path.join(OUT, "grey_tick.wav"), tick, 0.80)

    docs = os.path.normpath(os.path.join(MOD, "..", "..", "docs"))
    os.makedirs(docs, exist_ok=True)
    analyze([("up", up), ("hit", hit), ("tick", tick)], os.path.join(docs, "joker_sfx.png"))

    for name, x in (("grey_up", up), ("grey_hit", hit), ("grey_tick", tick)):
        mono = x.mean(axis=1)
        print(f"{name}: {len(mono)/SR:.2f} c, peak {np.max(np.abs(mono)):.2f}, "
              f"RMS {np.sqrt(np.mean(mono**2)):.3f}")


if __name__ == "__main__":
    main()
