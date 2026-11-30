#!/usr/bin/env python3
"""Генерация звуков мода geltin-industry.

Mindustry грузит звуки из <мод>/sounds/ как data-ассеты: имя поля в hjson
(shootSound: gel-cannon) ищется как sprites-аналог — `sounds/gel-cannon.ogg`.
Формат: .ogg (Vorbis) или .mp3. Здесь синтезируем WAV и жмём в OGG.

Нужен ffmpeg. Если его нет в системе, берём бинарник из пакета imageio-ffmpeg:
    pip install --break-system-packages imageio-ffmpeg

Использование: python3 tools/gen_mindustry_sounds.py
"""

from __future__ import annotations

import math
import random
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

RATE = 44100
MOD = Path("games/mindustry/geltin-industry")


def write_wav(path: Path, samples: list[float], rate: int = RATE) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = b"".join(
            struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples
        )
        w.writeframes(frames)


def normalize(samples: list[float], peak: float = 0.85) -> list[float]:
    top = max((abs(s) for s in samples), default=0.0) or 1.0
    return [s / top * peak for s in samples]


def fade_tail(samples: list[float], ms: int = 25) -> list[float]:
    n = int(RATE * ms / 1000)
    out = samples[:]
    for i in range(max(0, len(out) - n), len(out)):
        out[i] *= (len(out) - i) / n
    return out


def lowpass(samples: list[float], cut: float) -> list[float]:
    """Однополюсный ФНЧ: cut — доля 0..1, меньше = глуше."""
    y = 0.0
    out = []
    for s in samples:
        y += (s - y) * cut
        out.append(y)
    return out


def highpass(samples: list[float], cut: float) -> list[float]:
    y = 0.0
    prev = 0.0
    out = []
    for s in samples:
        y = cut * (y + s - prev)
        prev = s
        out.append(y)
    return out


def cannon(dur: float = 0.55, loud: float = 1.0) -> list[float]:
    """Выстрел пушки: щелчок, шумовой удар, падение тона, хвост."""
    rnd = random.Random(7)
    n = int(RATE * dur)
    raw = [rnd.uniform(-1, 1) for _ in range(n)]
    body = lowpass(raw, 0.18)
    thump: list[float] = []
    phase = 0.0
    for i in range(n):
        t = i / RATE
        freq = 190 * math.exp(-9 * t) + 42
        phase += 2 * math.pi * freq / RATE
        thump.append(math.sin(phase) * math.exp(-7 * t))

    out = []
    for i in range(n):
        t = i / RATE
        click = math.exp(-450 * t) * rnd.uniform(-1, 1)
        noise_env = math.exp(-11 * t)
        out.append((body[i] * noise_env * 2.4 + thump[i] * 0.9 + click * 0.7) * loud)

    # короткое эхо «в броне»
    delay = int(RATE * 0.045)
    for i in range(delay, n):
        out[i] += out[i - delay] * 0.22
    return fade_tail(normalize(out))


def drone_shot(dur: float = 0.17) -> list[float]:
    """Выстрел дрона: выше и короче."""
    rnd = random.Random(11)
    n = int(RATE * dur)
    raw = [rnd.uniform(-1, 1) for _ in range(n)]
    body = highpass(lowpass(raw, 0.5), 0.6)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / RATE
        freq = 520 * math.exp(-18 * t) + 150
        phase += 2 * math.pi * freq / RATE
        out.append((body[i] * math.exp(-20 * t) * 1.8 + math.sin(phase) * math.exp(-16 * t) * 0.5))
    return fade_tail(normalize(out))


def impact(dur: float = 0.34) -> list[float]:
    """Попадание: влажный шлепок с пузырями."""
    rnd = random.Random(23)
    n = int(RATE * dur)
    raw = [rnd.uniform(-1, 1) for _ in range(n)]
    wet = lowpass(raw, 0.09)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / RATE
        bubble = 0.5 + 0.5 * math.sin(2 * math.pi * (70 - 40 * t) * t)
        phase += 2 * math.pi * (120 * math.exp(-6 * t) + 55) / RATE
        out.append(wet[i] * math.exp(-10 * t) * 2.2 * (0.6 + 0.4 * bubble)
                   + math.sin(phase) * math.exp(-9 * t) * 0.55)
    return fade_tail(normalize(out))


def ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        pass
    from shutil import which
    exe = which("ffmpeg")
    if not exe:
        raise SystemExit(
            "нет ffmpeg. Установи: pip install --break-system-packages imageio-ffmpeg"
        )
    return exe


def to_ogg(samples: list[float], out: Path, exe: str) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / (out.stem + ".wav")
        write_wav(wav, samples)
        subprocess.run(
            [exe, "-y", "-loglevel", "error", "-i", str(wav),
             "-c:a", "libvorbis", "-q:a", "4", str(out)],
            check=True,
        )


def main() -> int:
    exe = ffmpeg()
    target = MOD / "sounds"
    jobs = {
        "gel-cannon": cannon(),
        "gel-drone-shot": drone_shot(),
        "gel-impact": impact(),
    }
    for name, samples in jobs.items():
        out = target / f"{name}.ogg"
        to_ogg(samples, out, exe)
        print(f"{out}  {out.stat().st_size / 1024:.1f} КБ  {len(samples) / RATE:.2f} с")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
