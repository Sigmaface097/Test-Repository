#!/usr/bin/env python3
"""Генерация схем (.msch) для Mindustry.

Формат файла (из Schematics.java, v160.8):
    b"msch" + byte(version=1) + zlib-поток, внутри big-endian:
        short width, short height
        byte tagsCount, [writeUTF(key), writeUTF(value)]*
        byte blockCount, [writeUTF(blockName)]*
        int totalTiles
        [byte blockIndex, int pack(x,y), object config, byte rotation]*

Блоки в схеме хранятся под РАНТАЙМ-именем — у модовых это `<мод>-<имя>`,
например `geltin-industry-gel-turret` (ContentParser делает `mod + "-" + name`).

В схемах ниже нет блоков с направлением (конвейеров): только турели, роутеры
и стены. Роутеры раздают патроны сами, поворот им не нужен — значит схема
не может «поехать» из-за неверной ориентации.

Использование: python3 tools/gen_mindustry_schematics.py
"""

from __future__ import annotations

import struct
import sys
import zlib
from collections import Counter, deque
from pathlib import Path

OUT = Path("games/mindustry/schematics")
TURRET = "geltin-industry-gel-turret"
WALL = "geltin-industry-gel-wall"
ROUTER = "router"

KILN = "geltin-industry-gel-kiln"
PRESS = "geltin-industry-gel-press"
GENERATOR = "combustion-generator"

# ожидаемые габариты многоклеточных блоков — для самопроверки
SIZES = {TURRET: (3, 3), KILN: (2, 2), PRESS: (2, 2), GENERATOR: (2, 2)}

OBJECT_NONE = b"\x00"  # TypeIO.nullType


def write_utf(text: str) -> bytes:
    data = text.encode("utf-8")
    return struct.pack(">H", len(data)) + data


def pack_point(x: int, y: int) -> int:
    return (x & 0xFFFF) | ((y & 0xFFFF) << 16)


class Schematic:
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.tiles: list[tuple[str, int, int]] = []  # (block, x, y)

    # --- наполнение -------------------------------------------------

    def fill(self, block: str, x0: int, y0: int, w: int, h: int) -> None:
        for x in range(x0, x0 + w):
            for y in range(y0, y0 + h):
                self.tiles.append((block, x, y))

    def put(self, block: str, x: int, y: int) -> None:
        self.tiles.append((block, x, y))

    def wall_ring(self, w: int, h: int, gap: tuple[int, int] | None = None) -> None:
        for x in range(w):
            for y in range(h):
                if x in (0, w - 1) or y in (0, h - 1):
                    if gap and (x, y) == gap:
                        continue
                    self.put(WALL, x, y)

    # --- проверки ---------------------------------------------------

    def bounds(self) -> tuple[int, int]:
        return (
            max(t[1] for t in self.tiles) + 1,
            max(t[2] for t in self.tiles) + 1,
        )

    def check(self) -> list[str]:
        """Проверить геометрию до записи файла."""
        problems = []
        cells = {(x, y): b for b, x, y in self.tiles}
        if len(cells) != len(self.tiles):
            problems.append("две постройки в одной клетке")

        w, h = self.bounds()
        if w > 128 or h > 128:
            problems.append(f"слишком большая схема {w}x{h} (лимит 128)")

        # многоклеточные блоки: каждая группа должна быть ровным прямоугольником нужного размера
        origins: dict[str, list[tuple[int, int]]] = {}
        for block, (ew, eh) in SIZES.items():
            cells_of = {p for p, b in cells.items() if b == block}
            left = set(cells_of)
            origins[block] = []
            while left:
                seed = min(left, key=lambda p: (p[1], p[0]))
                comp, queue = set(), deque([seed])
                while queue:
                    x, y = queue.popleft()
                    if (x, y) in comp:
                        continue
                    comp.add((x, y))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nb = (x + dx, y + dy)
                        if nb in cells_of and nb not in comp:
                            queue.append(nb)
                left -= comp
                ox, oy = min(x for x, _ in comp), min(y for _, y in comp)
                want = {(ox + dx, oy + dy) for dx in range(ew) for dy in range(eh)}
                if comp != want:
                    problems.append(f"{block} в ({ox},{oy}): ожидался прямоугольник "
                                    f"{ew}x{eh}, а клеток {len(comp)}")
                origins[block].append((ox, oy))

        # достижимость патронов: роутеры граничат друг с другом,
        # а турель «достаёт» до сети, если роутер стоит вплотную к любой её клетке
        routers = {p for p, b in cells.items() if b == ROUTER}
        if not routers:
            problems.append("в схеме нет роутеров — патроны некуда подавать")
            return problems

        seen = set()
        start = min(routers, key=lambda p: (p[1], p[0]))
        queue = deque([start])
        while queue:
            x, y = queue.popleft()
            if (x, y) in seen:
                continue
            seen.add((x, y))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = (x + dx, y + dy)
                if nb in routers and nb not in seen:
                    queue.append(nb)

        if seen != routers:
            problems.append(f"сеть роутеров разорвана: связно {len(seen)} из {len(routers)}")

        for block, places in origins.items():
            ew, eh = SIZES[block]
            for ox, oy in places:
                touches = any(
                    (ox + dx + ex, oy + dy + ey) in seen
                    for dx in range(ew) for dy in range(eh)
                    for ex, ey in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                if not touches:
                    problems.append(f"{block} в ({ox},{oy}) не граничит ни с одним роутером")
        return problems

        seen = set()
        start = min(routers, key=lambda p: (p[1], p[0]))
        queue = deque([start])
        seen.add(start)
        while queue:
            x, y = queue.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                np_ = (x + dx, y + dy)
                if np_ in routers and np_ not in seen:
                    seen.add(np_)
                    queue.append(np_)

        for t_origin in turret_origins:
            ox, oy = t_origin
            touch = any(
                (ox + dx, oy + dy) in seen
                for dx in range(-1, 4)
                for dy in range(-1, 4)
                if 0 <= dx < 3 or 0 <= dy < 3
            )
            if not touch:
                problems.append(f"турель в ({ox},{oy}) не достаёт до сети роутеров")
        return problems

    # --- запись -----------------------------------------------------

    def to_bytes(self) -> bytes:
        w, h = self.bounds()
        blocks = list(dict.fromkeys(b for b, _, _ in self.tiles))
        index = {b: i for i, b in enumerate(blocks)}

        payload = bytearray()
        payload += struct.pack(">hh", w, h)

        tags = {
            "name": self.name,
            "description": self.description,
            "labels": '["defense"]',
        }
        payload += struct.pack(">B", len(tags))
        for key, value in tags.items():
            payload += write_utf(key) + write_utf(value)

        payload += struct.pack(">B", len(blocks))
        for name in blocks:
            payload += write_utf(name)

        payload += struct.pack(">i", len(self.tiles))
        for block, x, y in self.tiles:
            payload += struct.pack(">b", index[block])
            payload += struct.pack(">i", pack_point(x, y))
            payload += OBJECT_NONE          # config = null
            payload += struct.pack(">b", 0)  # rotation = 0
        return b"msch" + b"\x01" + zlib.compress(bytes(payload), 9)


def read_back(data: bytes) -> dict:
    """Прочитать свой же файл по правилам Schematics.read — самопроверка."""
    assert data[:4] == b"msch", "нет заголовка"
    assert data[4] == 1, "неизвестная версия"
    raw = zlib.decompress(data[5:])
    pos = 0

    def take(n: int) -> bytes:
        nonlocal pos
        chunk = raw[pos:pos + n]
        pos += n
        return chunk

    def read_utf() -> str:
        length = struct.unpack(">H", take(2))[0]
        return take(length).decode("utf-8")

    width, height = struct.unpack(">hh", take(4))
    tags = {}
    for _ in range(struct.unpack(">B", take(1))[0]):
        key = read_utf()
        tags[key] = read_utf()
    blocks = [read_utf() for _ in range(struct.unpack(">B", take(1))[0])]
    total = struct.unpack(">i", take(4))[0]

    tiles = []
    for _ in range(total):
        block = blocks[struct.unpack(">b", take(1))[0]]
        packed = struct.unpack(">i", take(4))[0]
        x, y = packed & 0xFFFF, (packed >> 16) & 0xFFFF
        config_tag = take(1)[0]
        assert config_tag == 0, "ожидался null-config"
        take(1)  # rotation
        tiles.append((block, x, y))
    assert pos == len(raw), "остались непрочитанные байты"
    return {"width": width, "height": height, "tags": tags, "tiles": tiles}


def build_trio() -> Schematic:
    """Gel Trio: три турели в ряд, роутеры между ними, стена спереди."""
    s = Schematic(
        "Gel Trio",
        "Три гелевые пушки с роутерной раздачей патронов и гелевой стеной спереди. "
        "Подведи кристаллы к любому роутеру.",
    )
    for x0 in (1, 5, 9):
        s.fill(TURRET, x0, 1, 3, 3)
    # сплошная роутерная дорожка под турелями: каждый роутер вплотную к своей турели,
    # и вся цепочка связна — патроны доходят до всех трёх
    for x in range(1, 12):
        s.put(ROUTER, x, 4)
    for x in range(1, 12):
        s.put(WALL, x, 5)
    return s


def build_bulwark() -> Schematic:
    """Gel Bulwark: четыре турели по углам, роутерная колонна, стены по кругу."""
    s = Schematic(
        "Gel Bulwark",
        "Бастион: четыре гелевые пушки, окружённые гелевыми стенами. "
        "Раздача через колонну роутеров, вход патронов — слева посередине.",
    )
    for x0 in (1, 5):
        for y0 in (1, 5):
            s.fill(TURRET, x0, y0, 3, 3)
    for y in range(2, 7):
        s.put(ROUTER, 4, y)
    s.wall_ring(9, 9, gap=(0, 4))
    return s


def build_works() -> Schematic:
    """Gel Works: печи, пресс и генераторы на общей роутерной сети."""
    s = Schematic(
        "Gel Works",
        "Производство: две гелевые печи, пресс и два генератора на общей роутерной "
        "сети. Подведи песок и уголь к любому роутеру — дальше всё разойдётся само.",
    )
    for x0 in (1, 4, 7):
        s.fill(KILN if x0 != 7 else PRESS, x0, 1, 2, 2)
    s.fill(GENERATOR, 9, 1, 2, 2)
    s.fill(GENERATOR, 12, 1, 2, 2)
    for x in range(1, 13):
        s.put(ROUTER, x, 3)
    return s


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    made = 0
    for builder in (build_trio, build_bulwark, build_works):
        s = builder()
        problems = s.check()
        if problems:
            print(f"ПРОВАЛ {s.name}:")
            for p in problems:
                print(f"  - {p}")
            return 1

        data = s.to_bytes()
        info = read_back(data)
        assert len(info["tiles"]) == len(s.tiles), "число клеток не совпало"

        slug = s.name.lower().replace(" ", "-")
        path = OUT / f"{slug}.msch"
        path.write_bytes(data)

        counts = Counter(b for b, _, _ in info["tiles"])
        print(f"{path}  {info['width']}x{info['height']}  "
              f"клеток {len(info['tiles'])}  {len(data) / 1024:.1f} КБ")
        for block, n in sorted(counts.items()):
            print(f"    {block}: {n}")
        made += 1

    print(f"\nготово схем: {made}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
