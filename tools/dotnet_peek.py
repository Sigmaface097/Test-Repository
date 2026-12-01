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


ELEMENT_TYPES = {
    0x02: ("bool", "<?", 1), 0x03: ("char", "<H", 2),
    0x04: ("i1", "<b", 1), 0x05: ("u1", "<B", 1),
    0x06: ("i2", "<h", 2), 0x07: ("u2", "<H", 2),
    0x08: ("i4", "<i", 4), 0x09: ("u4", "<I", 4),
    0x0A: ("i8", "<q", 8), 0x0B: ("u8", "<Q", 8),
    0x0C: ("r4", "<f", 4), 0x0D: ("r8", "<d", 8),
}


def _decode_constant(type_code: int, heap_item) -> str:
    """Значение константы: первый байт записи — код элемента, дальше данные."""
    try:
        raw = bytes(heap_item.raw_data)
    except Exception:  # noqa: BLE001
        return "?"
    if not raw:
        return "?"
    code, data = raw[0], raw[1:]
    if code == 0x0E:
        return data.decode("utf-16-le", "replace")
    spec = ELEMENT_TYPES.get(code) or ELEMENT_TYPES.get(type_code)
    if not spec:
        return data.hex()
    _, fmt, size = spec
    if len(data) < size:
        return "?"
    value = struct.unpack(fmt, data[:size])[0]
    return f"{value:g}" if isinstance(value, float) else str(value)


def _field_constants(pe) -> dict[int, str]:
    """Значения литеральных полей (константы enum) по индексу строки Field."""
    result: dict[int, str] = {}
    try:
        for row in pe.net.mdtables.Constant.rows:
            parent = row.Parent
            table = getattr(parent, "table", None)
            if table is None or getattr(table, "name", "") != "Field":
                continue
            result[parent.row_index] = _decode_constant(int(row.Type), row.Value)
    except Exception:  # noqa: BLE001
        return result
    return result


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
    parser.add_argument("--exact", action="store_true", help="для --type: имя типа целиком")
    parser.add_argument("--full", action="store_true", help="не обрезать список методов")
    parser.add_argument("--parts", action="store_true",
                        help="дамп всех типов про детали (Part*), с методами и полями")
    parser.add_argument("--pack", action="store_true",
                        help="дамп ключевых типов для мода с деталью (Type, LevelManager, SpriteData…)")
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

    if args.parts:
        constants = _field_constants(pe)
        rows = [row for row in _types(pe) if "part" in str(row.TypeName).lower()]
        if not rows:
            print("типы со словом Part не найдены", file=sys.stderr)
            return 1
        for row in rows:
            methods, fields = _members(row)
            values = [f"{index.row.Name} = {constants[index.row_index]}"
                      for index in row.FieldList
                      if index.row is not None and index.row_index in constants]
            print(f"=== {_full_name(row)}")
            if values:
                print("  значения: " + ", ".join(values[:60]))
            if fields:
                print("  поля:     " + ", ".join(fields[:24]))
            if methods:
                limit = None if args.full else 30
                print("  методы:   " + ", ".join(methods[:limit]))
        return 0

    if args.pack:
        names = ["Type", "LevelManager", "GameData", "PartCount", "PartPlacedEvent",
                 "SpriteData", "SpriteAnimation", "AudioManager", "EffectManager",
                 "ParticleManager", "Contraption"]
        constants = _field_constants(pe)
        shown = 0
        for name in names:
            for row in _types(pe):
                if str(row.TypeName) != name:
                    continue
                methods, fields = _members(row)
                values = [f"{index.row.Name} = {constants[index.row_index]}"
                          for index in row.FieldList
                          if index.row is not None and index.row_index in constants]
                print(f"=== {_full_name(row)}")
                if values:
                    print("  значения: " + ", ".join(values[:40]))
                if fields:
                    print("  поля:     " + ", ".join(fields[:20]))
                if methods:
                    print("  методы:   " + ", ".join(methods[:30]))
                shown += 1
        if not shown:
            print("ни один из ожидаемых типов не найден — пришли вывод --hunt", file=sys.stderr)
            return 1
        return 0

    if args.type:
        needle = args.type.lower()
        if args.exact:
            matched = [row for row in _types(pe) if str(row.TypeName).lower() == needle]
        else:
            matched = [row for row in _types(pe) if needle in _full_name(row).lower()]
        if not matched:
            print(f"типы с «{args.type}» не найдены", file=sys.stderr)
            return 1
        constants = _field_constants(pe)
        for row in matched[:args.limit]:
            print(f"=== {_full_name(row)}")
            values = []
            for index in row.FieldList:
                field_row = index.row
                if field_row is None:
                    continue
                value = constants.get(index.row_index)
                if value is not None:
                    values.append(f"{field_row.Name} = {value}")
            if values:
                print("  значения: " + ", ".join(values[:40]))
            methods, fields = _members(row)
            plain_fields = [f for f in fields if f not in {v.split(" = ")[0] for v in values}]
            if plain_fields:
                print("  поля:     " + ", ".join(plain_fields[:24]))
            if methods:
                print("  методы:   " + ", ".join(methods[:30]))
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
