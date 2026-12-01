#!/usr/bin/env python3
"""Мод №1: приблизить камеру на уровне 04.

Что делает: в текстовом дампе сцены (`Level_04_data`) меняет
`orthographic size = 9.43…` на своё значение. Чем меньше число, тем ближе камера.

Это самый безопасный первый мод: не трогает физику, детали и логику —
только масштаб картинки. Откатывается одной командой.

Использование:

    # 1. выгрузить оригинал
    python tools/bp_assets.py text-get "<...>\\resources.assets" Level_04_data --out level04.txt

    # 2. сделать мод
    python mods/level04-zoom/make.py level04.txt level04_mod.txt --size 6.5

    # 3. собрать файл
    python tools/bp_assets.py text-set "<...>\\resources.assets" Level_04_data level04_mod.txt --out out/

    # 4. подменить в игре (с бэкапом)
    python tools/bp_assets.py apply out/resources.assets --to "<...>\\BadPiggies_Data"
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CAMERA_RE = re.compile(r"(orthographic size\s*=\s*)([-+]?\d*\.?\d+)")


def patch(text: str, size: float) -> tuple[str, list[str]]:
    """Меняет размер ортокамеры. Возвращает новый текст и список правок."""
    changes: list[str] = []

    def replace(match: re.Match[str]) -> str:
        old = match.group(2)
        new = f"{size:g}"
        if old == new:
            return match.group(0)
        changes.append(f"orthographic size: {old} -> {new}")
        return match.group(1) + new

    return CAMERA_RE.sub(replace, text), changes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Приблизить камеру на уровне 04")
    parser.add_argument("source", help="выгруженный Level_04_data.txt")
    parser.add_argument("target", help="куда записать изменённый текст")
    parser.add_argument("--size", type=float, default=6.5,
                        help="новый orthographic size (по умолчанию 6.5, в оригинале ~9.43)")
    args = parser.parse_args(argv)

    source = Path(args.source)
    if not source.is_file():
        print(f"нет файла: {source}", file=sys.stderr)
        return 1

    text = source.read_text(encoding="utf-8", errors="surrogateescape")
    patched, changes = patch(text, args.size)

    if not changes:
        print("не нашёл ни одного `orthographic size` — это точно Level_04_data?", file=sys.stderr)
        return 1
    if patched == text:
        print(f"камера уже с size = {args.size:g}, менять нечего", file=sys.stderr)
        return 1

    Path(args.target).write_text(patched, encoding="utf-8", errors="surrogateescape")
    print(f"правок: {len(changes)}")
    for change in changes:
        print(f"  {change}")
    print(f"записано: {args.target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
