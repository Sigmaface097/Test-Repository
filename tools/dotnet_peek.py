#!/usr/bin/env python3
"""Чтение .NET-сборки игры без дизассемблера и без Visual Studio.

Разбирает `Assembly-CSharp.dll` (и любые другие managed DLL): классы, методы,
поля, строковые литералы. Этого достаточно, чтобы понять, как устроены детали,
как они регистрируются в редакторе и где живут звуки и лимиты.

Сборка игры никуда не отправляется — скрипт только печатает отчёт,
а ты решаешь, что из него показывать.

  # сводка: сколько типов, какое пространство имён, где искать
  python tools/dotnet_peek.py "<...>\\BadPiggies_Data\\Managed\\Assembly-CSharp.dll"

  # целевой поиск всего, что связано с деталями и двигателями
  python tools/dotnet_peek.py Assembly-CSharp.dll --hunt

  # члены конкретного типа
  python tools/dotnet_peek.py Assembly-CSharp.dll --type Part

  # поиск по именам типов/методов/полей
  python tools/dotnet_peek.py Assembly-CSharp.dll --grep Motor

  # поиск по текстовым строкам внутри кода
  python tools/dotnet_peek.py Assembly-CSharp.dll --strings sound

Зависимость: pip install dnfile
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

HUNT_KEYWORDS = [
    "Part", "Engine", "Motor", "Rocket", "Bottle", "Sandbox", "Contraption",
    "Workshop", "Editor", "Sound", "Audio", "Sprite", "Texture", "Animation",
]


def _load(path: Path):
    try:
        import dnfile  # noqa: PLC0415
    except ImportError:
        print("нужна библиотека dnfile:\n  python -m pip install dnfile", file=sys.stderr)
        raise SystemExit(3) from None
    try:
        pe = dnfile.dnPE(str(path))
    except Exception as exc:  # noqa: BLE001
        print(f"не удалось прочитать {path}: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
    if getattr(pe, "net", None) is None or not getattr(pe.net, "mdtables", None):
        print(f"{path} — не .NET-сборка", file=sys.stderr)
        raise SystemExit(2)
    return pe


def _types(pe):
    return pe.net.mdtables.TypeDef.rows


def _members(type_row) -> tuple[list[str], list[str]]:
    methods = [str(index.row.Name) for index in type_row.MethodList if index.row is not None]
    fields = [str(index.row.Name) for index in type_row.FieldList if index.row is not None]
    return methods, fields


def _full_name(row) -> str:
    namespace = str(row.TypeNamespace or "")
    name = str(row.TypeName)
    return f"{namespace}.{name}" if namespace else name


def _user_strings(pe) -> list[str]:
    """Разбор кучи #US: length-prefixed UTF-16 строки."""
    try:
        raw = pe.net.user_strings.__data__
    except Exception:  # noqa: BLE001
        return []
    result: list[str] = []
    pos = 0
    size = len(raw)
    while pos < size:
        first = raw[pos]
        if first == 0:
            pos += 1
            continue
        if first & 0x80 == 0:
            length, pos = first, pos + 1
        elif first & 0xC0 == 0x80:
            if pos + 1 >= size:
                break
            length, pos = ((first & 0x3F) << 8) | raw[pos + 1], pos + 2
        else:
            if pos + 3 >= size:
                break
            length = ((first & 0x1F) << 24) | (raw[pos + 1] << 16) | (raw[pos + 2] << 8) | raw[pos + 3]
            pos += 4
        if length <= 0 or pos + length > size:
            break
        text = raw[pos:pos + length - 1].decode("utf-16-le", "replace")
        pos += length
        if text:
            result.append(text)
    return result


def _net_version(pe) -> str:
    """Версия рантайма по ссылкам на mscorlib / netstandard."""
    fallback = None
    try:
        for ref in pe.net.mdtables.AssemblyRef.rows:
            name = str(ref.Name).lower()
            version = f"{ref.MajorVersion}.{ref.MinorVersion}"
            if "mscorlib" in name:
                return version
            if "netstandard" in name:
                fallback = f"netstandard {version}"
    except Exception:  # noqa: BLE001
        pass
    return fallback or "?"


def collect(pe) -> dict:
    types = _types(pe)
    namespaces: dict[str, int] = {}
    for row in types:
        key = str(row.TypeNamespace or "").strip() or "(глобальное)"
        namespaces[key] = namespaces.get(key, 0) + 1
    return {
        "types": len(types),
        "methods": len(pe.net.mdtables.MethodDef.rows),
        "fields": len(pe.net.mdtables.Field.rows),
        "mscorlib": _net_version(pe),
        "namespaces": dict(sorted(namespaces.items(), key=lambda kv: -kv[1])),
    }


def hunt(pe, keywords: list[str]) -> list[dict]:
    found = []
    for row in _types(pe):
        methods, fields = _members(row)
        name = str(row.TypeName)
        full = _full_name(row)
        hits = [k for k in keywords if k.lower() in name.lower()]
        hits += [k for k in keywords if any(k.lower() in f.lower() for f in fields)]
        if hits or methods:
            found.append({
                "name": full,
                "methods": len(methods),
                "fields": fields[:12],
                "hit": bool(hits),
                "keywords": sorted(set(hits)),
            })
    return [item for item in found if item["hit"]]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="dotnet_peek",
        description="Разбор .NET-сборки игры: классы, методы, поля, строки.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("dll")
    parser.add_argument("--hunt", action="store_true",
                        help="найти всё про детали, двигатели, звук, спрайты")
    parser.add_argument("--type", help="показать члены типа (по части имени)")
    parser.add_argument("--grep", help="фильтр по имени типа")
    parser.add_argument("--strings", help="поиск по строковым литералам")
    parser.add_argument("--limit", type=int, default=60, help="максимум строк в выводе")
    parser.add_argument("--json", action="store_true", help="машинный вывод")
    args = parser.parse_args(argv)

    path = Path(args.dll)
    if not path.is_file():
        print(f"нет файла: {path}", file=sys.stderr)
        return 1
    pe = _load(path)
    info = collect(pe)
    info["file"] = str(path)
    info["size_mb"] = round(path.stat().st_size / 1048576, 2)

    if args.strings is not None:
        needle = args.strings.lower()
        hits = [s for s in _user_strings(pe) if needle in s.lower()]
        if args.json:
            print(json.dumps({"strings": hits[:500]}, ensure_ascii=False, indent=2))
            return 0
        print(f"строк с «{args.strings}»: {len(hits)}")
        for text in hits[:args.limit]:
            print(f"  {text[:110]}")
        return 0

    if args.type:
        needle = args.type.lower()
        matched = [row for row in _types(pe) if needle in _full_name(row).lower()]
        if not matched:
            print(f"типы с «{args.type}» не найдены", file=sys.stderr)
            return 1
        for row in matched[:args.limit]:
            methods, fields = _members(row)
            print(f"=== {_full_name(row)}")
            if fields:
                print("  поля:   " + ", ".join(fields[:24]))
            if methods:
                print("  методы: " + ", ".join(methods[:24]))
        return 0

    if args.hunt:
        found = hunt(pe, HUNT_KEYWORDS)
        if args.json:
            print(json.dumps(found, ensure_ascii=False, indent=2))
            return 0
        print(f"типов всего: {info['types']}, .NET {info['mscorlib']}")
        print(f"совпадений по темам моддинга: {len(found)}\n")
        for item in found[:args.limit]:
            mark = ", ".join(item["keywords"]) or "—"
            print(f"{item['name']}")
            print(f"    тем: {mark}   полей: {len(item['fields'])}")
        return 0

    if args.grep:
        needle = args.grep.lower()
        rows = [row for row in _types(pe) if needle in _full_name(row).lower()]
        if args.json:
            print(json.dumps([_full_name(r) for r in rows], ensure_ascii=False, indent=2))
            return 0
        print(f"типов с «{args.grep}»: {len(rows)}")
        for row in rows[:args.limit]:
            print(f"  {_full_name(row)}")
        return 0

    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    print(f"файл:      {info['file']}  ({info['size_mb']} МБ)")
    print(f".NET:      {info['mscorlib']} (по ссылке на mscorlib)")
    print(f"типов:     {info['types']},  методов: {info['methods']},  полей: {info['fields']}")
    print("\nпространства имён:")
    for namespace, count in list(info["namespaces"].items())[:12]:
        print(f"  {count:>5}  {namespace}")
    print("\nдальше: --hunt (что искать), --type <имя>, --strings <текст>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
