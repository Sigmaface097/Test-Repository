"""Синтез всех звуков и музыки кодом (numpy), без сэмплов.

Звуковые группы SND:
    S0,* — движение и приёмы
    S1,* — попадания
    S2,* — блок
Музыка арены пишется отдельным WAV-файлом.
"""

from __future__ import annotations

import math

import numpy as np

from ..mugen.snd import encode_wav

SR = 22050


def _t(dur: float) -> np.ndarray:
    return np.arange(int(SR * dur)) / SR


def _env(n: int, attack: float, decay: float, power: float = 1.6) -> np.ndarray:
    """Простая AD-огибающая: быстрый вход и степенное затухание."""
    env = np.ones(n)
    a = max(1, int(attack * SR))
    env[:a] = np.linspace(0, 1, a)
    d = max(1, int(decay * SR))
    tail = np.linspace(1, 0, min(d, n)) ** power
    env[a : a + len(tail)] = tail
    if a + len(tail) < n:
        env[a + len(tail) :] = 0.0
    return env


def _noise(n: int, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.uniform(-1, 1, n)


def _lowpass(x: np.ndarray, alpha: float) -> np.ndarray:
    """Однополюсный ФНЧ — сглаживает шум в «воздух»."""
    out = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (v - acc)
        out[i] = acc
    return out


def _highpass(x: np.ndarray, alpha: float) -> np.ndarray:
    return x - _lowpass(x, alpha)


def _sweep(f0: float, f1: float, dur: float, wave: str = "sine") -> np.ndarray:
    t = _t(dur)
    freq = np.linspace(f0, f1, len(t))
    phase = np.cumsum(2 * math.pi * freq / SR)
    if wave == "square":
        return np.sign(np.sin(phase))
    if wave == "saw":
        return 2 * ((phase / (2 * math.pi)) % 1.0) - 1
    return np.sin(phase)


def _mix(*parts: tuple[np.ndarray, float]) -> np.ndarray:
    length = max(len(p[0]) for p in parts)
    out = np.zeros(length)
    for sig, gain in parts:
        out[: len(sig)] += sig * gain
    return out


def _norm(x: np.ndarray, peak: float = 0.92) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return x / m * peak


# --- Отдельные звуки -----------------------------------------------------

def whoosh(bright: float = 1.0, dur: float = 0.22) -> np.ndarray:
    n = int(SR * dur)
    nz = _noise(n, seed=int(bright * 100))
    body = _lowpass(nz, 0.22 * bright)
    band = _highpass(body, 0.06)
    env = _env(n, 0.01, dur * 0.9, 1.8)
    tone = _sweep(500 * bright, 180 * bright, dur) * 0.15
    return _norm((band * env * 0.9 + tone * env))


def impact(heavy: bool) -> np.ndarray:
    dur = 0.42 if heavy else 0.22
    n = int(SR * dur)
    low = _sweep(180 if heavy else 260, 50 if heavy else 90, dur) * _env(n, 0.002, dur * 0.8, 2.4)
    nz = _lowpass(_noise(n, seed=7 if heavy else 3), 0.5) * _env(n, 0.001, dur * 0.5, 2.0)
    click = _highpass(_noise(n, seed=11), 0.5) * _env(n, 0.0005, 0.03, 3.0)
    return _norm(_mix((low, 0.9), (nz, 0.55), (click, 0.35)))


def block_clank() -> np.ndarray:
    dur = 0.3
    n = int(SR * dur)
    metal = (
        _sweep(1450, 1180, dur) * 0.5
        + _sweep(2130, 1900, dur) * 0.3
        + _sweep(890, 760, dur) * 0.35
    ) * _env(n, 0.002, dur * 0.7, 2.6)
    nz = _highpass(_noise(n, seed=23), 0.4) * _env(n, 0.001, 0.05, 3.0) * 0.5
    return _norm(_mix((metal, 0.8), (nz, 0.5)))


def charge(big: bool = False) -> np.ndarray:
    dur = 0.9 if big else 0.5
    n = int(SR * dur)
    rise = _sweep(120 if big else 220, 900 if big else 700, dur, "saw") * _env(n, dur * 0.5, dur * 0.5, 1.4)
    shimmer = _sweep(1200, 2400, dur) * 0.25 * _env(n, dur * 0.6, dur * 0.4, 1.2)
    nz = _highpass(_noise(n, seed=31), 0.3) * 0.2 * _env(n, dur * 0.5, dur * 0.5, 1.2)
    return _norm(_mix((rise, 0.6), (shimmer, 0.5), (nz, 0.4)))


def zap() -> np.ndarray:
    dur = 0.28
    n = int(SR * dur)
    body = _sweep(1600, 260, dur, "square") * _env(n, 0.001, dur * 0.6, 2.2)
    nz = _highpass(_noise(n, seed=41), 0.55) * _env(n, 0.001, 0.12, 2.0) * 0.6
    return _norm(_mix((body, 0.55), (nz, 0.5)))


def ko_boom() -> np.ndarray:
    dur = 1.1
    n = int(SR * dur)
    low = _sweep(120, 32, dur) * _env(n, 0.003, dur * 0.9, 2.0)
    nz = _lowpass(_noise(n, seed=53), 0.12) * _env(n, 0.002, dur * 0.7, 1.8)
    return _norm(_mix((low, 1.0), (nz, 0.6)))


def materialize() -> np.ndarray:
    dur = 0.7
    n = int(SR * dur)
    gliss = _sweep(400, 2600, dur) * _env(n, dur * 0.55, dur * 0.45, 1.3) * 0.5
    sparkle = _sweep(2600, 1200, dur) * 0.2 * _env(n, dur * 0.6, dur * 0.4, 1.1)
    nz = _highpass(_noise(n, seed=67), 0.2) * 0.25 * _env(n, dur * 0.6, dur * 0.4, 1.2)
    return _norm(_mix((gliss, 0.8), (sparkle, 0.5), (nz, 0.5)))


# --- Музыка --------------------------------------------------------------

NOTE = {
    "A2": 110.0, "C3": 130.81, "D3": 146.83, "E3": 164.81, "F3": 174.61,
    "G3": 196.0, "A3": 220.0, "B3": 246.94, "C4": 261.63, "D4": 293.66,
    "E4": 329.63, "F4": 349.23, "G4": 392.0, "A4": 440.0, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99,
    "A5": 880.0,
}


def _note(freq: float, dur: float, wave: str = "saw", detune: float = 0.0) -> np.ndarray:
    t = _t(dur)
    def one(f):
        phase = 2 * math.pi * f * t
        if wave == "square":
            return np.sign(np.sin(phase)) * 0.7
        if wave == "saw":
            return 2 * ((phase / (2 * math.pi)) % 1.0) - 1
        if wave == "tri":
            return 2 * np.abs(2 * ((phase / (2 * math.pi)) % 1.0) - 1) - 1
        return np.sin(phase)

    sig = one(freq)
    if detune:
        sig = 0.5 * sig + 0.5 * one(freq * (1 + detune))
    return sig


def _place(buf: np.ndarray, sig: np.ndarray, at: float, gain: float = 1.0) -> None:
    start = int(at * SR)
    end = min(len(buf), start + len(sig))
    if start >= len(buf):
        return
    buf[start:end] += sig[: end - start] * gain


def _kick(dur: float = 0.32) -> np.ndarray:
    n = int(SR * dur)
    body = _sweep(150, 44, dur) * _env(n, 0.001, dur * 0.7, 2.2)
    click = _highpass(_noise(n, seed=71), 0.6) * _env(n, 0.0005, 0.02, 3.0) * 0.4
    return _norm(body + click, 0.95)


def _snare(dur: float = 0.2) -> np.ndarray:
    n = int(SR * dur)
    nz = _highpass(_noise(n, seed=73), 0.35) * _env(n, 0.001, dur * 0.7, 2.2)
    tone = _sweep(240, 160, dur) * _env(n, 0.001, dur * 0.5, 2.0) * 0.5
    return _norm(nz + tone, 0.9)


def _hat(dur: float = 0.06) -> np.ndarray:
    n = int(SR * dur)
    nz = _highpass(_noise(n, seed=79), 0.75) * _env(n, 0.0005, dur * 0.5, 2.6)
    return _norm(nz, 0.75)


def music_loop(bars: int = 8, bpm: float = 104.0) -> bytes:
    """Тёмный синт-луп: A-минор, i–VI–III–VII, бас + пэд + арп + барабаны."""
    beat = 60.0 / bpm
    bar = beat * 4
    total = bar * bars
    buf = np.zeros(int(total * SR))

    progression = [
        ("A2", ["A3", "C4", "E4"]),
        ("F3", ["F3", "A3", "C4"]),
        ("C3", ["C3", "E3", "G3"]),
        ("G3", ["G3", "B3", "D4"]),
    ]

    kick = _kick()
    snare = _snare()
    hat = _hat()

    for b in range(bars):
        chord_root, chord = progression[b % len(progression)]
        start = b * bar

        # Пэд: аккорд на весь такт.
        for note in chord:
            pad = _note(NOTE[note], bar, "saw", detune=0.004) * 0.16
            env = np.ones(len(pad))
            fade = int(0.25 * SR)
            env[:fade] = np.linspace(0, 1, fade)
            env[-fade:] = np.linspace(1, 0, fade)
            _place(buf, pad * env, start, 1.0)

        # Бас: восьмые с акцентом.
        root = NOTE[chord_root]
        for i in range(8):
            freq = root * (2 if i % 4 == 3 else 1)
            sig = _note(freq, beat * 0.45, "square") * _env(int(beat * 0.45 * SR), 0.004, beat * 0.3, 1.8)
            _place(buf, sig, start + i * beat * 0.5, 0.30)

        # Арпеджио: шестнадцатые по аккорду с задержкой.
        arp_notes = [NOTE[n] * 2 for n in chord]
        for i in range(16):
            freq = arp_notes[i % len(arp_notes)]
            dur = beat * 0.22
            sig = _note(freq, dur, "tri") * _env(int(dur * SR), 0.002, dur * 0.8, 1.9)
            gain = 0.13 if i % 4 else 0.18
            _place(buf, sig, start + i * beat * 0.25, gain)
            _place(buf, sig * 0.4, start + i * beat * 0.25 + beat * 0.75, gain * 0.5)  # эхо

        # Барабаны.
        for i in range(4):
            _place(buf, kick, start + i * beat, 0.85)
            if i % 2 == 1:
                _place(buf, snare, start + i * beat, 0.5)
        for i in range(8):
            _place(buf, hat, start + i * beat * 0.5, 0.22 if i % 2 else 0.3)

    # Мягкая компрессия и нормализация.
    buf = np.tanh(buf * 1.4) * 0.85
    buf = _norm(buf, 0.88)
    return encode_wav(buf.tolist(), SR)


def build_sfx() -> dict[tuple[int, int], bytes]:
    """Набор звуков для SND-архива персонажа."""
    return {
        (0, 0): encode_wav(whoosh(1.0, 0.18).tolist(), SR),     # лёгкий замах
        (0, 1): encode_wav(whoosh(0.8, 0.3).tolist(), SR),      # тяжёлый замах
        (0, 2): encode_wav(charge(False).tolist(), SR),         # заряд спецприёма
        (0, 3): encode_wav(charge(True).tolist(), SR),          # заряд супера
        (0, 4): encode_wav(ko_boom().tolist(), SR),             # KO
        (0, 5): encode_wav(materialize().tolist(), SR),         # появление
        (0, 6): encode_wav(zap().tolist(), SR),                 # выстрел снарядом
        (1, 0): encode_wav(impact(False).tolist(), SR),         # попадание лёгкое
        (1, 1): encode_wav(impact(True).tolist(), SR),          # попадание тяжёлое
        (2, 0): encode_wav(block_clank().tolist(), SR),         # блок
    }
