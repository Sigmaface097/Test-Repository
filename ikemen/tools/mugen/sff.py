"""Писатель и читатель SFF v2 (спрайтовый архив MUGEN 1.1 / Ikemen GO).

Формат сверен с исходниками Ikemen GO v1.0.0 (src/image.go:
SffHeader.Read, Sprite.readHeaderV2, Sprite.readV2, loadPalettes).

Структура файла:
    [0..11]   "ElecbyteSpr\\0"
    [12..15]  00 01 00 02  (verlo3, verlo2, verlo1, verhi)
    [16..35]  резерв
    [36]      смещение списка спрайтов
    [40]      количество спрайтов
    [44]      смещение списка палитр
    [48]      количество палитр
    [52]      смещение ldata (локальные данные: палитры + спрайты)
    [56]      длина ldata
    [60]      смещение tdata (внешние данные; у нас пусто)

Узел спрайта — 28 байт:
    u16 group, u16 number, u16 w, u16 h, i16 axis_x, i16 axis_y, u16 link,
    u8 format, u8 coldepth, u32 offset, u32 length, u16 palidx, u16 flags

Данные спрайта: 4 байта (несжатый размер) + PNG. Ikemen и mugen-js
пропускают эти 4 байта (Seek(offset+4) / subarray(4)), поэтому пишем их.
"""

from __future__ import annotations

import io
import struct
from dataclasses import dataclass, field
from typing import Iterable

from PIL import Image

SIGNATURE = b"ElecbyteSpr\x00"
VERSION_BYTES = bytes((0x00, 0x01, 0x00, 0x02))

HEADER_SIZE = 64
SPRITE_NODE_SIZE = 28
PALETTE_NODE_SIZE = 16

FMT_RAW = 0
FMT_RLE8 = 2
FMT_RLE5 = 3
FMT_LZ5 = 4
FMT_PNG8 = 10
FMT_PNG24 = 11
FMT_PNG32 = 12


@dataclass
class SffSprite:
    """Один спрайт: группа/номер, картинка RGBA и точка привязки (axis)."""

    group: int
    number: int
    image: Image.Image
    axis: tuple[int, int] = (0, 0)

    def key(self) -> tuple[int, int]:
        return (self.group, self.number)


@dataclass
class SffPalette:
    group: int = 1
    number: int = 1
    colors: list[tuple[int, int, int]] = field(default_factory=list)


def _png_bytes(image: Image.Image) -> bytes:
    """Сохраняет картинку как RGBA PNG без потерь (оптимизация выключена)."""
    buf = io.BytesIO()
    image.convert("RGBA").save(buf, format="PNG", optimize=False, compress_level=9)
    return buf.getvalue()


def _palette_bytes(colors: list[tuple[int, int, int]]) -> bytes:
    """256 цветов по 4 байта RGBA. Цвет 0 всегда прозрачный."""
    out = bytearray()
    for i in range(256):
        if i == 0:
            out += bytes((0, 0, 0, 0))
        elif i - 1 < len(colors):
            r, g, b = colors[i - 1]
            out += bytes((r, g, b, 255))
        else:
            out += bytes((0, 0, 0, 255))
    return bytes(out)


def write_sff(path: str, sprites: Iterable[SffSprite], palettes: Iterable[SffPalette]) -> None:
    """Собирает SFF v2 и пишет его на диск."""
    sprites = list(sprites)
    palettes = list(palettes)

    seen: set[tuple[int, int]] = set()
    for s in sprites:
        if s.key() in seen:
            raise ValueError(f"дубликат спрайта {s.group},{s.number} — Ikemen проигнорирует второй")
        seen.add(s.key())

    # 1. Данные палитр (идут первыми в ldata).
    pal_data = bytearray()
    pal_entries: list[tuple[int, int, int, bytes]] = []
    for pal in palettes:
        offset = len(pal_data)
        blob = _palette_bytes(pal.colors)
        pal_data += blob
        pal_entries.append((pal.group, pal.number, 256, blob))

    # 2. Данные спрайтов (PNG с 4-байтовым префиксом).
    sprite_data = bytearray()
    sprite_entries: list[tuple[SffSprite, int, int]] = []
    for s in sprites:
        png = _png_bytes(s.image)
        prefix = struct.pack("<I", s.image.width * s.image.height * 4)
        offset = len(sprite_data)
        blob = prefix + png
        sprite_data += blob
        sprite_entries.append((s, offset, len(blob)))

    ldata = bytes(pal_data) + bytes(sprite_data)

    sprite_list_off = HEADER_SIZE
    palette_list_off = sprite_list_off + SPRITE_NODE_SIZE * len(sprites)
    ldata_off = palette_list_off + PALETTE_NODE_SIZE * len(palettes)

    header = bytearray(HEADER_SIZE)
    header[0:12] = SIGNATURE
    header[12:16] = VERSION_BYTES
    struct.pack_into("<I", header, 36, sprite_list_off)
    struct.pack_into("<I", header, 40, len(sprites))
    struct.pack_into("<I", header, 44, palette_list_off)
    struct.pack_into("<I", header, 48, len(palettes))
    struct.pack_into("<I", header, 52, ldata_off)
    struct.pack_into("<I", header, 56, len(ldata))
    struct.pack_into("<I", header, 60, ldata_off + len(ldata))

    body = bytearray()
    for s, offset, length in sprite_entries:
        body += struct.pack(
            "<HHHHhhHBBIIHH",
            s.group & 0xFFFF,
            s.number & 0xFFFF,
            s.image.width,
            s.image.height,
            int(s.axis[0]),
            int(s.axis[1]),
            0,              # link (не используется при len > 0)
            FMT_PNG32,
            32,
            len(pal_data) + offset,  # флаг 0 => смещение от ldata
            length,
            0,              # palidx
            0,              # flags: данные в ldata
        )

    # Палитры идут в ldata подряд, смещение каждой считается от начала ldata.
    pal_offset = 0
    for group, number, count, blob in pal_entries:
        body += struct.pack(
            "<HHHHII",
            group & 0xFFFF,
            number & 0xFFFF,
            count,
            0,          # link (не используется при size > 0)
            pal_offset,
            len(blob),
        )
        pal_offset += len(blob)

    with open(path, "wb") as f:
        f.write(bytes(header))
        f.write(bytes(body))
        f.write(ldata)


# --------------------------------------------------------------------------
# Чтение (нужно для тестов и линтера: проверяем, что движок увидит то же самое)


@dataclass
class ReadSff:
    sprites: dict[tuple[int, int], tuple[Image.Image, tuple[int, int]]]
    palettes: dict[tuple[int, int], bytes]


def read_sff(path: str) -> ReadSff:
    """Минимальный независимый читатель SFF v2 — только для проверок."""
    with open(path, "rb") as f:
        data = f.read()

    if data[:12] != SIGNATURE:
        raise ValueError("плохая сигнатура SFF")
    if data[15] != 2:
        raise ValueError("это не SFF v2")

    sprite_off, sprite_count, pal_off, pal_count, lofs, llen, tofs = struct.unpack_from(
        "<IIIIIII", data, 36
    )

    palettes: dict[tuple[int, int], bytes] = {}
    for i in range(pal_count):
        group, number, count, link, offset, size = struct.unpack_from(
            "<HHHHII", data, pal_off + i * PALETTE_NODE_SIZE
        )
        if size == 0:
            continue
        raw = data[lofs + offset : lofs + offset + size]
        palettes[(group, number)] = raw

    sprites: dict[tuple[int, int], tuple[Image.Image, tuple[int, int]]] = {}
    for i in range(sprite_count):
        (group, number, w, h, ax, ay, _link, fmt, coldepth, offset, length, _pal, flags) = (
            struct.unpack_from("<HHHHhhHBBIIHH", data, sprite_off + i * SPRITE_NODE_SIZE)
        )
        if length == 0:
            continue
        base = tofs if (flags & 1) else lofs
        blob = data[base + offset : base + offset + length]
        if fmt not in (FMT_PNG8, FMT_PNG24, FMT_PNG32):
            raise ValueError(f"спрайт {group},{number}: неожиданный формат {fmt}")
        if coldepth != 32:
            raise ValueError(f"спрайт {group},{number}: глубина цвета {coldepth}")
        img = Image.open(io.BytesIO(blob[4:]))
        img.load()
        if img.width != w or img.height != h:
            raise ValueError(
                f"спрайт {group},{number}: размер в узле {w}x{h} != PNG {img.width}x{img.height}"
            )
        sprites[(group, number)] = (img.convert("RGBA"), (ax, ay))

    return ReadSff(sprites=sprites, palettes=palettes)
