"""Писатель и читатель SND (звуковой архив MUGEN / Ikemen GO).

Формат сверен с Ikemen GO v1.0.0 (src/sound.go: LoadSndFiltered, readSound).

    [0..11]  "ElecbyteSnd\\0"
    [12]     u16 ver
    [14]     u16 ver2
    [16]     u32 количество звуков
    [20]     u32 смещение первого суб-заголовка (32)
    ...
    суб-заголовок (24 байта): u32 next, u32 length, i32 group, i32 sample
    далее length байт WAV.

Ikemen декодирует WAV стандартным Go-декодером, поэтому пишем обычный
PCM 16-bit little-endian.
"""

from __future__ import annotations

import io
import struct
import wave
from dataclasses import dataclass
from typing import Iterable

SIGNATURE = b"ElecbyteSnd\x00"
SUB_HEADER_SIZE = 32
SUBFILE_HEADER = 16   # u32 next, u32 length, i32 group, i32 sample


@dataclass
class SndSound:
    group: int
    number: int
    wav: bytes

    def key(self) -> tuple[int, int]:
        return (self.group, self.number)


def encode_wav(samples: Iterable[float], samplerate: int = 22050) -> bytes:
    """Кодирует моно-сигнал из float [-1..1] в WAV 16-bit PCM."""
    frames = bytearray()
    for value in samples:
        clipped = max(-1.0, min(1.0, float(value)))
        frames += struct.pack("<h", int(round(clipped * 32767)))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(samplerate)
        w.writeframes(bytes(frames))
    return buf.getvalue()


def write_snd(path: str, sounds: Iterable[SndSound]) -> None:
    sounds = list(sounds)
    seen: set[tuple[int, int]] = set()
    for s in sounds:
        if s.key() in seen:
            raise ValueError(f"дубликат звука {s.group},{s.number}")
        seen.add(s.key())
        if len(s.wav) < 128:
            raise ValueError(f"звук {s.group},{s.number}: WAV меньше 128 байт, Ikemen его отбросит")

    # Сначала считаем смещения суб-заголовков.
    offsets: list[int] = []
    cursor = SUB_HEADER_SIZE
    for s in sounds:
        offsets.append(cursor)
        cursor += SUBFILE_HEADER + len(s.wav)
        cursor += (-cursor) % 4  # выравнивание по 4 байта

    total = cursor

    header = bytearray(SUB_HEADER_SIZE)
    header[0:12] = SIGNATURE
    struct.pack_into("<HH", header, 12, 0, 1)
    struct.pack_into("<II", header, 16, len(sounds), 32 if sounds else 0)

    body = bytearray()
    for i, s in enumerate(sounds):
        next_offset = offsets[i + 1] if i + 1 < len(sounds) else 0
        chunk = struct.pack("<IIii", next_offset, len(s.wav), s.group, s.number) + s.wav
        chunk += b"\x00" * ((-len(chunk)) % 4)
        body += chunk

    out = bytes(header) + bytes(body)
    if len(out) != total:
        raise AssertionError(f"ошибка сборки SND: {len(out)} != {total}")
    with open(path, "wb") as f:
        f.write(out)


# --------------------------------------------------------------------------


@dataclass
class ReadSnd:
    sounds: dict[tuple[int, int], bytes]


def read_snd(path: str) -> ReadSnd:
    """Независимый читатель SND — для тестов и линтера."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:12] != SIGNATURE:
        raise ValueError("плохая сигнатура SND")
    count, offset = struct.unpack_from("<II", data, 16)

    sounds: dict[tuple[int, int], bytes] = {}
    for _ in range(count):
        next_offset, length, group, number = struct.unpack_from("<IIii", data, offset)
        blob = data[offset + SUBFILE_HEADER : offset + SUBFILE_HEADER + length]
        if len(blob) != length:
            raise ValueError(f"звук {group},{number}: усечённые данные")
        with wave.open(io.BytesIO(blob), "rb") as w:
            if w.getsampwidth() != 2:
                raise ValueError(f"звук {group},{number}: не 16-bit")
        sounds[(group, number)] = blob
        if next_offset == 0:
            break
        offset = next_offset
    return ReadSnd(sounds=sounds)
