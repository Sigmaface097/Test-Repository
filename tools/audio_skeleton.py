"""Синтез звуков и «голоса» Чёрного Скелета (без внешних сэмплов).

Всё генерируется кодом: шум, формантные резонаторы, глоттальный источник.
Голос — формантный синтезатор с рычащим источником (субгармоника, джиттер,
перегруз, реверберация), поэтому звучит как говор скелета, а не как человек.

Запуск: python3 tools/audio_skeleton.py
Выход:  VantaSkeleton.rte/Sounds/*.wav  (PCM 16 бит, 44100 Гц, моно)
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "mods" / "VantaSkeleton" / "VantaSkeleton.rte" / "Sounds"
SR = 44100
RNG = np.random.default_rng(20261130)


# ---------------------------------------------------------------- утилиты
def t_axis(dur: float) -> np.ndarray:
    return np.arange(int(SR * dur)) / SR


def env_ad(n: int, attack: float, decay: float, curve: float = 2.0) -> np.ndarray:
    a = max(1, int(attack * SR))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a) ** 0.6
    tail = np.linspace(0, 1, max(1, n - a))
    e[a:] = (1 - tail) ** curve * (1 - decay * tail)
    return np.clip(e, 0, 1)


def noise(n: int) -> np.ndarray:
    return RNG.normal(0, 1, n)


def lowpass(x: np.ndarray, fc: float, order: int = 2) -> np.ndarray:
    """Простой каскад однополюсных ФНЧ."""
    a = math.exp(-2 * math.pi * fc / SR)
    y = x.astype(np.float64).copy()
    for _ in range(order):
        out = np.empty_like(y)
        acc = 0.0
        for i in range(y.size):
            acc = (1 - a) * y[i] + a * acc
            out[i] = acc
        y = out
    return y


def lowpass_fast(x: np.ndarray, fc: float, order: int = 2) -> np.ndarray:
    """ФНЧ через FFT (быстро, без циклов)."""
    n = x.size
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spec = np.fft.rfft(x)
    spec /= (1 + (freqs / max(1.0, fc)) ** (2 * order)) ** 0.5
    return np.fft.irfft(spec, n)


def highpass_fast(x: np.ndarray, fc: float, order: int = 2) -> np.ndarray:
    n = x.size
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spec = np.fft.rfft(x)
    spec *= (1 - 1 / (1 + (freqs / max(1.0, fc)) ** (2 * order)) ** 0.5)
    return np.fft.irfft(spec, n)


def resonator(x: np.ndarray, f: float, bw: float, gain: float = 1.0) -> np.ndarray:
    """Двухполюсный резонатор (формант)."""
    r = math.exp(-math.pi * bw / SR)
    theta = 2 * math.pi * f / SR
    a1 = 2 * r * math.cos(theta)
    a2 = -r * r
    b0 = (1 - r) * math.sqrt(1 + r * r - 2 * r * math.cos(2 * theta))
    y = np.zeros_like(x)
    y1 = y2 = 0.0
    for i in range(x.size):
        v = b0 * x[i] + a1 * y1 + a2 * y2
        y[i] = v
        y2, y1 = y1, v
    return y * gain


def resonator_fast(x: np.ndarray, f: float, bw: float, gain: float = 1.0) -> np.ndarray:
    """Резонанс через FFT-маску — без потерь на циклах Python."""
    n = x.size
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spec = np.fft.rfft(x)
    mask = 1.0 / (1.0 + ((freqs - f) / (bw * 0.5)) ** 2)
    return np.fft.irfft(spec * mask * gain, n)


def soft_clip(x: np.ndarray, drive: float = 3.0) -> np.ndarray:
    return np.tanh(x * drive) / math.tanh(drive)


def reverb(x: np.ndarray, mix: float = 0.25, decay: float = 0.6) -> np.ndarray:
    """Дешёвая реверберация: несколько затухающих задержек."""
    out = x.copy()
    for delay_ms, g in ((37, 0.42), (61, 0.34), (89, 0.26), (127, 0.2), (173, 0.14)):
        d = int(SR * delay_ms / 1000)
        if d >= x.size:
            continue
        buf = np.zeros_like(x)
        buf[d:] = x[:-d] * g * decay
        out += buf
    return out * (1 - mix) + x * mix


def fade(x: np.ndarray, ms: float = 4.0) -> np.ndarray:
    n = max(1, int(SR * ms / 1000))
    x = x.copy()
    n = min(n, x.size // 2)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def save(name: str, x: np.ndarray, peak: float = 0.92) -> None:
    x = np.asarray(x, dtype=np.float64)
    m = np.max(np.abs(x))
    if m > 0:
        x = x / m * peak
    x = fade(x)
    OUT.mkdir(parents=True, exist_ok=True)
    sf.write(OUT / f"{name}.wav", x.astype(np.float32), SR, subtype="PCM_16")


# ---------------------------------------------------------------- SFX
def sfx_swing(seed: int, dur: float = 0.55, lo: float = 180, hi: float = 2600) -> np.ndarray:
    """Взмах: шум через бегущую полосу + низкий «гуд» от смещения воздуха."""
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    sweep = lo * (hi / lo) ** (t / dur)
    bands = np.geomspace(lo, hi, 9)
    shape = np.exp(-((np.log(t / dur + 0.02) - math.log(0.45)) ** 2) / 0.35)
    # шум через набор полос, «ползущих» по частоте — эффект пролёта клинка
    out = np.zeros(n)
    seg = 8
    for i in range(seg):
        f0 = bands[i]
        band = resonator_fast(x, f0, f0 * 1.6, 1.0)
        w = np.clip(1 - np.abs(np.linspace(0, seg - 1, n) - i) / 1.4, 0, 1)
        out += band * w
    out *= shape
    body = np.sin(2 * np.pi * np.cumsum(90 + 60 * np.sin(np.pi * t / dur)) / SR) * 0.25 * shape
    y = out + body
    y = highpass_fast(y, 90)
    return soft_clip(y * 1.4, 1.8)


def sfx_hit_flesh(dur: float = 0.42) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (70 - 40 * t / dur) * t) * np.exp(-t * 26)
    squelch = lowpass_fast(noise(n), 1400) * np.exp(-t * 12) * 0.8
    crackle = highpass_fast(noise(n), 2500) * np.exp(-t * 45) * 0.5
    return soft_clip(thump * 1.2 + squelch + crackle, 2.0)


def sfx_hit_bone(dur: float = 0.38) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for k, (f, g, dcy) in enumerate(((190, 1.0, 22), (410, 0.8, 30), (870, 0.55, 40), (1600, 0.3, 60))):
        y += np.sin(2 * np.pi * f * t + k) * g * np.exp(-t * dcy)
    y += highpass_fast(noise(n), 1800) * np.exp(-t * 90) * 1.1
    return soft_clip(y, 1.6)


def sfx_hit_metal(dur: float = 0.6) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, g, dcy in ((640, 1.0, 9), (1180, 0.7, 12), (1870, 0.5, 16), (2960, 0.35, 22), (4210, 0.2, 28)):
        y += np.sin(2 * np.pi * f * t + RNG.uniform(0, 6)) * g * np.exp(-t * dcy)
    y += highpass_fast(noise(n), 3000) * np.exp(-t * 70) * 0.6
    return soft_clip(y, 1.5)


def sfx_footstep(dur: float = 0.3) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * (120 - 50 * t / dur) * t) * np.exp(-t * 30)
    y += lowpass_fast(noise(n), 900) * np.exp(-t * 55) * 0.6
    y += highpass_fast(noise(n), 2600) * np.exp(-t * 120) * 0.35
    return soft_clip(y, 1.4)


def sfx_soul_wisp(dur: float = 1.4) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    air = highpass_fast(noise(n), 1200) * 0.5
    air *= np.exp(-((t - dur * 0.4) ** 2) / (dur * 0.06))
    tones = np.zeros(n)
    for k, f in enumerate((330, 494, 660, 988)):
        tones += np.sin(2 * np.pi * f * t + 0.5 * np.sin(2 * np.pi * 5.5 * t + k)) * 0.18
    tones *= np.exp(-t * 1.6)
    return soft_clip(air + tones, 1.3)


def sfx_death_bell(dur: float = 2.2) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, g, dcy in ((98, 1.0, 1.1), (196, 0.55, 1.5), (294, 0.35, 1.9), (413, 0.25, 2.4), (588, 0.15, 3.0)):
        y += np.sin(2 * np.pi * f * t) * g * np.exp(-t * dcy)
    y += lowpass_fast(noise(n), 400) * np.exp(-t * 6) * 0.25
    return soft_clip(y * 1.1, 1.2)


# ---------------------------------------------------------------- голос
VOWELS = {
    # F1, F2, F3, длительность (мс)
    "a": (720, 1180, 2500, 190),
    "o": (500, 880, 2400, 180),
    "u": (320, 760, 2300, 170),
    "e": (560, 1750, 2480, 170),
    "i": (300, 2150, 2950, 160),
    "y": (400, 1350, 2400, 170),
    "aa": (760, 1120, 2450, 220),
    "oo": (460, 820, 2350, 200),
}

CONSONANTS = {
    # тип, шум/тон, длительность мс
    "s": ("fric", 2600, 95),
    "sh": ("fric", 1900, 105),
    "h": ("fric", 1200, 70),
    "f": ("fric", 1500, 75),
    "t": ("stop", 3200, 45),
    "k": ("stop", 2000, 45),
    "p": ("stop", 1200, 40),
    "b": ("stop", 900, 40),
    "d": ("stop", 1600, 42),
    "g": ("stop", 1400, 45),
    "m": ("nasal", 220, 75),
    "n": ("nasal", 260, 70),
    "r": ("roll", 380, 85),
    "v": ("approx", 1400, 55),
    "z": ("approx", 2200, 60),
    "l": ("approx", 1100, 60),
}


def _glottal(n: int, f0_curve: np.ndarray, growl: float = 1.0) -> np.ndarray:
    """Импульсный источник с джиттером и субгармоникой — «рычащий» голос."""
    phase = np.cumsum(f0_curve / SR)
    src = np.zeros(n)
    idx = np.where(np.diff(np.floor(phase)) > 0)[0]
    jitter = RNG.normal(0, 0.3, idx.size)
    for k, i in enumerate(idx):
        if i + 4 < n:
            amp = 1.0 - 0.3 * abs(jitter[k])
            src[i] = amp
            src[i + 1] = -0.55 * amp
            src[i + 2] = 0.3 * amp
    # спектральный наклон вниз, как у голосового источника: гармоники у формант слышнее
    src = lowpass_fast(src, 2600, 3)
    src = src / (np.max(np.abs(src)) + 1e-9)
    sub = np.sin(2 * np.pi * np.cumsum(f0_curve * 0.5) / SR) * 0.22 * growl
    return src + sub


def _segment(kind: str, dur: float, f1: float, f2: float, f3: float,
             f0: np.ndarray, noise_amp: float) -> np.ndarray:
    n = int(SR * dur)
    if n < 32:
        n = 32
    f0s = np.interp(np.arange(n), np.linspace(0, n - 1, f0.size), f0) if f0.size != n else f0
    src = _glottal(n, f0s, 1.0)
    if kind == "stop":
        src = src * np.linspace(0.15, 1.0, n) ** 2
    if kind == "nasal":
        src = lowpass_fast(src, 900, 2)
    y = (resonator(src, f1, 80, 1.0)
         + resonator(src, f2, 110, 0.85)
         + resonator(src, f3, 160, 0.45))
    y = lowpass_fast(y, 6500, 2)
    y = y / (np.max(np.abs(y)) + 1e-9)          # нормируем тон, чтобы шум был тише
    if noise_amp > 0:
        nz = RNG.normal(0, 1, n)
        nz = highpass_fast(nz, max(1200.0, f2 * 0.6), 2)
        nz = nz / (np.max(np.abs(nz)) + 1e-9)
        y = y * 0.85 + nz * noise_amp
    return y


def _xfade(a: np.ndarray, b: np.ndarray, ms: float = 12.0) -> np.ndarray:
    k = min(int(SR * ms / 1000), a.size // 3, b.size // 3)
    if k < 4:
        return np.concatenate([a, b])
    w = np.linspace(0, 1, k)
    out = np.concatenate([a[:-k], a[-k:] * (1 - w) + b[:k] * w, b[k:]])
    return out


def say(phonemes: list[str], base_f0: float = 78.0, growl: float = 1.0,
        drive: float = 3.4, breath: float = 0.18) -> np.ndarray:
    """Формантный синтез: фонемы -> сегменты с резонаторами -> склейка."""
    plan = []
    for ph in phonemes:
        if ph in VOWELS:
            F1, F2, F3, ms = VOWELS[ph]
            plan.append(("vowel", ms / 1000, F1, F2, F3, 0.02 + breath * 0.12))
        elif ph in CONSONANTS:
            kind, freq, ms = CONSONANTS[ph]
            if kind == "fric":
                plan.append(("fric", ms / 1000, 460.0, freq * 0.55, freq, 0.45 + breath * 0.5))
            elif kind == "stop":
                plan.append(("stop", ms / 1000, 320.0, freq * 0.5, freq, 0.6 + breath * 0.5))
            elif kind == "nasal":
                plan.append(("nasal", ms / 1000, freq, 1100.0, 2400.0, 0.02))
            elif kind == "roll":
                plan.append(("roll", ms / 1000, freq, 1250.0, 2500.0, 0.15))
            else:
                plan.append(("approx", ms / 1000, 380.0, freq * 0.7, 2500.0, 0.1))
        else:
            plan.append(("gap", 0.05, 400.0, 1200.0, 2400.0, 0.0))

    total = sum(p[1] for p in plan)
    n_total = int(SR * (total + 0.05))
    t = np.arange(n_total) / SR
    f0 = base_f0 * np.linspace(1.14, 0.84, n_total) * (1 + 0.05 * np.sin(2 * np.pi * 0.6 * t))
    f0 = f0 + RNG.normal(0, 0.8, n_total)

    out = None
    pos = 0
    for kind, dur, f1, f2, f3, namp in plan:
        n = int(SR * dur)
        seg_f0 = f0[pos:pos + n]
        if seg_f0.size < n:
            seg_f0 = np.pad(seg_f0, (0, n - seg_f0.size), mode="edge")
        # плавный переход формантов: подмешиваем предыдущие 20% сегмента
        seg = _segment(kind, dur, f1, f2, f3, seg_f0, namp)
        out = seg if out is None else _xfade(out, seg)
        pos += n

    out = out[: int(SR * (total + 0.02))]
    out = highpass_fast(out, 70, 2)
    out = soft_clip(out * drive, 1.1)
    out = lowpass_fast(out, 7200, 2)
    out = reverb(out, mix=0.3, decay=0.8)
    return out


# ---------------------------------------------------------------- сборка
def main() -> int:
    save("scythe_swing_1", sfx_swing(1, 0.5, 160, 2400))
    save("scythe_swing_2", sfx_swing(2, 0.6, 140, 2900))
    save("scythe_swing_3", sfx_swing(3, 0.44, 200, 2100))
    save("scythe_hit_flesh", sfx_hit_flesh())
    save("scythe_hit_bone", sfx_hit_bone())
    save("scythe_hit_metal", sfx_hit_metal())
    save("scythe_footstep", sfx_footstep())
    save("soul_wisp", sfx_soul_wisp())
    save("death_bell", sfx_death_bell())

    # Голос: «СМЕРТЬ» — короткий рык при замахе
    save("voice_smert", say(["s", "m", "e", "r", "t"], base_f0=72, growl=1.2, drive=3.6))
    # «ТВОЯ ДУША — МОЯ» — при убийстве
    save("voice_dusha", say(
        ["t", "v", "a", "y", "d", "u", "sh", "a", "m", "o", "y", "a"],
        base_f0=74, growl=1.0, drive=3.2, breath=0.22))
    # «Я ИДУ ЗА ТОБОЙ» — при первом появлении
    save("voice_idu", say(
        ["y", "a", "i", "d", "u", "z", "a", "t", "o", "b", "o", "y"],
        base_f0=70, growl=1.3, drive=3.8, breath=0.26))

    files = sorted(p.name for p in OUT.glob("*.wav"))
    print(f"звуки: {len(files)} → {OUT}")
    for f in files:
        size = (OUT / f).stat().st_size
        print(f"  {f:24s} {size // 1024:4d} КБ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
