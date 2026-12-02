#!/usr/bin/env python3
"""Что лежит в _local: размеры, типы, похоже ли на игру/мод.

    python tools/local_scan.py
"""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "_local"
SIGNS = {
    b"MZ": "Windows DLL/EXE",
    b"PK\x03\x04": "ZIP-архив (или .apk/.unity3d)",
    b"UnityWeb": "Unity Web bundle",
    b"UnityFS": "Unity bundle",
    b"\x00\x00\x00\x00Unity": "Unity asset",
    b"UnityRaw": "Unity raw bundle",
}


def guess(path: Path) -> str:
    try:
        head = path.open("rb").read(16)
    except OSError:
        return "?"
    for sign, label in SIGNS.items():
        if head.startswith(sign) or sign in head:
            return label
    if path.suffix.lower() in {".assets", ".ress", ".resource"}:
        return "Unity assets (возможно)"
    if path.suffix.lower() in {".lvl", ".json", ".txt", ".ini", ".xml"}:
        return "текстовые данные"
    return "неизвестно"


def main() -> int:
    if not ROOT.is_dir():
        print("нет папки _local — создай её в корне репозитория")
        return 1
    total = 0
    for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
        files = sorted(f for f in folder.rglob("*") if f.is_file())
        size = sum(f.stat().st_size for f in files)
        total += size
        print(f"\n{folder.name}/  ({len(files)} файлов, {size / 1024 / 1024:.1f} МБ)")
        for path in files[:25]:
            print(f"  {path.relative_to(folder)}  {path.stat().st_size / 1024:.0f} КБ  — {guess(path)}")
        if len(files) > 25:
            print(f"  … ещё {len(files) - 25}")
    print(f"\nвсего: {total / 1024 / 1024:.1f} МБ")

    for archive in sorted(ROOT.rglob("*.zip")):
        try:
            with zipfile.ZipFile(archive) as handle:
                names = handle.namelist()
            print(f"\n{archive.name}: {len(names)} файлов внутри, первые:")
            for name in names[:10]:
                print(f"  {name}")
        except zipfile.BadZipFile:
            print(f"\n{archive.name}: не читается как zip (возможно .apk — это тоже zip)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
