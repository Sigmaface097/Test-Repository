#!/usr/bin/env python3
"""Работа с ассетами Unity без Unity Editor.

Читает и правит файлы игры на чистом Python (библиотека UnityPy).
Unity нужен только в одном случае — собрать совершенно новый 3D-ассет
с нуля; для правки уже существующего контента он не нужен.

  # отчёт по установке: версия Unity, Mono/IL2CPP, StreamingAssets, .assets
  python tools/bp_assets.py report "C:\\Program Files\\Bad Piggies"

  # проверить окружение (ничего не ставит, только смотрит)
  python tools/bp_assets.py doctor

  # что вообще лежит в папке игры (только stdlib, ничего не пишет)
  python tools/bp_assets.py scan "C:\\Program Files\\Bad Piggies\\BadPiggies_Data"

  # сводка: что вообще внутри файла (короткий вывод)
  python tools/bp_assets.py summary resources.assets

  # список объектов внутри одного файла
  python tools/bp_assets.py list resources.assets

  # выгрузить содержимое в папку (текст, картинки, json-структуры)
  python tools/bp_assets.py extract resources.assets out/

  # прочитать TextAsset целиком в консоль
  python tools/bp_assets.py text-get resources.assets level_1

  # заменить текст в TextAsset и пересобрать файл рядом
  python tools/bp_assets.py text-set resources.assets level_1 new.json --out modded/

  # подменить файл в игре, оставив резервную копию
  python tools/bp_assets.py apply out/resources.assets --to "<...>\\BadPiggies_Data"

  # дамп внутренней структуры объекта — по нему ищем, что патчить
  python tools/bp_assets.py dump resources.assets --name level_1 --out level_1.json

Зависимости: pip install -r requirements.txt  (UnityPy, lz4)
Всё, кроме `scan`, требует UnityPy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path

BUNDLE_SIGNATURES = (b"UnityFS", b"UnityWeb", b"UnityRaw")

SKIP_DIRS = {".git", "__pycache__", "node_modules"}


# ---------------------------------------------------------------- stdlib scan


def _cstr(buf: bytes, pos: int, limit: int = 256) -> tuple[str, int]:
    end = buf.find(b"\0", pos, pos + limit)
    if end < 0:
        return "", pos
    return buf[pos:end].decode("utf-8", "replace"), end + 1


def read_bundle_header(buf: bytes) -> dict:
    """Заголовок ассет-бандла (UnityFS / UnityWeb / UnityRaw)."""
    sig, pos = _cstr(buf, 0, 32)
    out = {"kind": "bundle", "signature": sig}
    (version,) = struct.unpack_from(">I", buf, pos)
    pos += 4
    player, pos = _cstr(buf, pos)
    engine, pos = _cstr(buf, pos)
    out["format_version"] = version
    out["unity_version"] = engine or player
    out["player_version"] = player
    return out


def read_serialized_header(buf: bytes) -> dict:
    """Заголовок SerializedFile (*.assets, level*, внутренности бандла)."""
    meta_size, file_size, version, data_offset = struct.unpack_from(">IIII", buf, 0)
    if not 1 <= version <= 40 or meta_size > len(buf) + (1 << 20):
        raise ValueError("not a serialized file")
    pos = 16
    endian = "<"
    if version >= 9:
        endian = ">" if buf[pos] else "<"
        pos += 1
        reserved = buf[pos:pos + 3]
        pos += 3
        if version >= 22:
            (meta_size,) = struct.unpack_from(endian + "I", buf, pos)
            file_size, data_offset = struct.unpack_from(endian + "qq", buf, pos + 4)
            pos += 20
        elif len(reserved) != 3:
            raise ValueError("truncated header")
        else:
            pass
    unity_version = ""
    if version >= 7:
        unity_version, pos = _cstr(buf, pos)
    return {
        "kind": "serialized",
        "format_version": version,
        "unity_version": unity_version,
        "target_platform": struct.unpack_from(
            endian + "i", buf, pos
        )[0] if version >= 8 and len(buf) >= pos + 4 else None,
        "metadata_size": meta_size,
        "file_size": file_size,
        "data_offset": data_offset,
    }


def sniff(path: Path) -> dict:
    """Определить тип файла по первым байтам."""
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            head = fh.read(4096)
    except OSError as exc:
        return {"path": str(path), "kind": "error", "error": str(exc)}

    info: dict = {"path": str(path), "size": size}
    try:
        if head.startswith(BUNDLE_SIGNATURES):
            info.update(read_bundle_header(head))
        elif head[:2] == b"MZ":
            info.update(kind="pe", detail="Mono/IL2CPP DLL или сам exe")
        else:
            info.update(read_serialized_header(head))
    except Exception as exc:  # noqa: BLE001 - любой мусорный файл
        info.update(kind="unknown", error=str(exc))
    return info


def sha256(path: Path, limit: int = 512 << 20) -> str | None:
    if path.stat().st_size > limit:
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_scan(args: argparse.Namespace) -> int:
    root = Path(args.path).expanduser()
    if not root.exists():
        print(f"нет такого пути: {root}", file=sys.stderr)
        return 2

    files = [root] if root.is_file() else [
        p for p in sorted(root.rglob("*"))
        if p.is_file() and not (set(p.parts) & SKIP_DIRS)
    ]

    rows = []
    for path in files:
        info = sniff(path)
        if info["kind"] == "unknown":
            continue
        if args.hash:
            info["sha256"] = sha256(path)
        info["rel"] = str(path.relative_to(root.parent if root.is_file() else root))
        rows.append(info)

    rows.sort(key=lambda r: (r["kind"], -r["size"]))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    if not rows:
        print("файлов Unity не найдено — проверь путь")
        return 1

    print(f"{'файл':52} {'тип':10} {'fmt':>4}  {'Unity':12} {'размер':>12}")
    print("-" * 96)
    for r in rows:
        size = r["size"]
        human = f"{size / 1048576:.1f} MB" if size >= 1048576 else f"{size / 1024:.0f} KB"
        print(
            f"{r['rel'][:52]:52} {r['kind']:10} {r.get('format_version', ''):>4}  "
            f"{str(r.get('unity_version', ''))[:12]:12} {human:>12}"
        )

    versions = sorted({r.get("unity_version") for r in rows if r.get("unity_version")})
    pe = [r for r in rows if r["kind"] == "pe"]
    print()
    print(f"файлов Unity: {len(rows)}   версии Unity: {', '.join(versions) or '—'}")
    if pe:
        names = ", ".join(Path(r["path"]).name for r in pe)
        print(f"исполняемые модули: {names}  → код можно править (см. README)")
    return 0


# ------------------------------------------------- отчёт по установке игры

UNITY_VERSION_RE = re.compile(rb"\b(20\d{2}|[45])\.\d{1,2}\.\d{1,2}[abfp]\d+\b")
MAX_READ = 200_000


def _find_data_dir(root: Path) -> Path | None:
    """Папка <Игра>_Data — там лежит вся начинка Unity."""
    if root.name.lower().endswith("_data") and root.is_dir():
        return root
    for item in sorted(root.iterdir()):
        if item.is_dir() and item.name.lower().endswith("_data"):
            return item
    return None


def _unity_version_from(data_dir: Path) -> tuple[str | None, str | None]:
    """Версия Unity лежит в заголовке globalgamemanagers / mainData / data.unity3d."""
    for name in ("globalgamemanagers", "mainData", "data.unity3d"):
        path = data_dir / name
        if not path.is_file():
            continue
        with path.open("rb") as fh:
            head = fh.read(MAX_READ)
        match = UNITY_VERSION_RE.search(head)
        if match:
            return match.group().decode("ascii", "replace"), name
    return None, None


def collect_report(root: Path) -> dict:
    report: dict = {
        "root": str(root),
        "problems": [],
        "exe": None,
        "data_dir": None,
        "unity_version": None,
        "unity_version_source": None,
        "scripting": None,
        "managed_dlls": 0,
        "streaming_assets": [],
        "asset_files": [],
        "level_files": [],
        "biggest": [],
    }
    if not root.is_dir():
        report["problems"].append("папка не найдена — проверь путь")
        return report

    exes = sorted(root.glob("*.exe"))
    if exes:
        exe = exes[0]
        report["exe"] = {
            "name": exe.name,
            "size_mb": round(exe.stat().st_size / 1048576, 2),
            "sha256": sha256(exe),
        }
    else:
        report["problems"].append("в папке нет ни одного .exe")

    data_dir = _find_data_dir(root)
    if data_dir is None:
        report["problems"].append("нет папки *_Data — это не Unity-игра или указан не корень установки")
        return report
    report["data_dir"] = data_dir.name

    version, source = _unity_version_from(data_dir)
    report["unity_version"], report["unity_version_source"] = version, source
    if not version:
        report["problems"].append("версию Unity определить не удалось")

    managed = data_dir / "Managed"
    if managed.is_dir():
        report["managed_dlls"] = len(list(managed.glob("*.dll")))
        report["scripting"] = "mono" if (managed / "Assembly-CSharp.dll").is_file() else "mono (без Assembly-CSharp.dll)"
    if (root / "GameAssembly.dll").is_file() or (data_dir / "il2cpp_data").is_dir():
        report["scripting"] = "il2cpp"
    if not report["scripting"]:
        report["scripting"] = "неизвестно"

    streaming = data_dir / "StreamingAssets"
    if streaming.is_dir():
        report["streaming_assets"] = [
            f"{f.relative_to(data_dir)}  {f.stat().st_size / 1024:.1f} КБ"
            for f in sorted(streaming.rglob("*")) if f.is_file()
        ]

    for pattern, key in (("*.assets", "asset_files"), ("level*", "level_files")):
        for f in sorted(data_dir.glob(pattern)):
            entry = {"name": f.name, "size_mb": round(f.stat().st_size / 1048576, 2),
                     "sha256": sha256(f)}
            try:
                with f.open("rb") as fh:
                    entry["format_version"] = read_serialized_header(fh.read(4096))["format_version"]
            except Exception:  # noqa: BLE001 - не наш формат, не страшно
                entry["format_version"] = None
            report[key].append(entry)

    everything = [p for p in data_dir.rglob("*") if p.is_file()]
    everything.sort(key=lambda p: p.stat().st_size, reverse=True)
    report["biggest"] = [
        f"{f.relative_to(data_dir)}  {f.stat().st_size / 1048576:.1f} МБ" for f in everything[:8]
    ]
    return report


def cmd_report(args: argparse.Namespace) -> int:
    root = Path(args.path).expanduser()
    report = collect_report(root)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if not report["problems"] or root.is_dir() else 1

    print("=" * 70)
    print("ОТЧЁТ ПО УСТАНОВКЕ")
    print("=" * 70)
    print(f"путь:            {report['root']}")
    if report["exe"]:
        print(f"exe:             {report['exe']['name']}  {report['exe']['size_mb']} МБ")
        print(f"  sha256:        {report['exe']['sha256']}")
    if report["data_dir"]:
        print(f"папка данных:    {report['data_dir']}")
    print(f"версия Unity:    {report['unity_version'] or 'не определена'}"
          f"  (из {report['unity_version_source'] or '—'})")
    print(f"скриптинг:       {report['scripting']}")
    if report["managed_dlls"]:
        print(f"Managed DLL:     {report['managed_dlls']} шт.")

    print(f"StreamingAssets: {len(report['streaming_assets'])} файлов")
    for line in report["streaming_assets"][:12]:
        print(f"    {line}")

    print(f"*.assets:        {len(report['asset_files'])} файлов")
    for item in report["asset_files"]:
        fmt = f"v{item['format_version']}" if item.get("format_version") else "v?"
        print(f"    {item['name']}  {item['size_mb']} МБ  формат {fmt}  {item['sha256'][:16]}…")

    if report["level_files"]:
        names = ", ".join(x["name"] for x in report["level_files"][:6])
        print(f"level*:          {len(report['level_files'])} файлов, первые: {names}")

    if report["biggest"]:
        print("самые большие файлы:")
        for line in report["biggest"]:
            print(f"    {line}")

    if report["problems"]:
        print("\nвнимание:")
        for problem in report["problems"]:
            print(f"  - {problem}")
    print("=" * 70)
    return 0 if root.is_dir() else 1


# ------------------------------------------------------------------- UnityPy


def cmd_doctor(args: argparse.Namespace) -> int:
    """Проверка окружения: что установлено и что делать дальше."""
    from importlib import metadata

    failures: list[str] = []
    print(f"{'компонент':12} {'версия':10} {'статус':18} зачем")
    print("-" * 88)

    def report(name: str, version: str, installed: bool, required: bool, why: str) -> None:
        if installed:
            status = "ок"
        elif required:
            status = "НЕТ"
            failures.append(name)
        else:
            status = "необязательно"
        print(f"{name:12} {version:10} {status:18} {why}")

    report("Python", sys.version.split()[0], sys.version_info >= (3, 9), True, "нужен 3.9 или новее")

    for package, module, why, required in (
        ("UnityPy", "UnityPy", "чтение и пересборка ассетов", True),
        ("lz4", "lz4", "распаковка бандлов", True),
        ("Pillow", "PIL", "PNG при extract текстур", False),
    ):
        version, installed = "—", False
        try:
            version = metadata.version(package)
            installed = True
        except Exception:  # noqa: BLE001 - пакет может стоять без метаданных
            try:
                __import__(module)
                installed, version = True, "есть"
            except Exception:  # noqa: BLE001
                pass
        report(package, str(version), installed, required, why)

    print()
    if failures:
        print("поставить недостающее:")
        print("  python -m pip install -r requirements.txt")
        print("если pip ругается на «externally-managed-environment»:")
        print("  python -m pip install --break-system-packages -r requirements.txt")
        return 1

    print("всё на месте. Дальше:")
    print('  python tools/bp_assets.py report "<папка игры>"')
    print("порядок действий по шагам: games/bad-piggies/START-HERE.md")
    print()
    print("проверить тулчейн целиком (на синтетических файлах, без игры):")
    print("  python tests/test_bp_assets.py")
    return 0


def _unitypy():
    try:
        import UnityPy  # noqa: PLC0415
    except ImportError:
        print(
            "нужна библиотека UnityPy:\n"
            "  pip install -r requirements.txt\n"
            "или, если pip ругается на системный Python:\n"
            "  pip install --break-system-packages -r requirements.txt",
            file=sys.stderr,
        )
        raise SystemExit(3) from None
    UnityPy.config.FALLBACK_UNITY_VERSION = "5.3.4f1"
    return UnityPy


def _load(path: str):
    env = _unitypy().load(path)
    if not env.objects:
        raise SystemExit(f"в {path} не нашлось объектов — не Unity-файл или нестандартное шифрование")
    return env


def cmd_list(args: argparse.Namespace) -> int:
    env = _load(args.file)
    rows = []
    for obj in env.objects:
        if args.type and obj.type.name != args.type:
            continue
        try:
            name = obj.peek_name()
        except Exception:  # noqa: BLE001 - не у всех классов есть имя
            name = None
        if args.grep and (name is None or args.grep.lower() not in str(name).lower()):
            continue
        rows.append({
            "path_id": obj.path_id,
            "type": obj.type.name,
            "name": name,
            "class_id": obj.class_id,
            "size": obj.byte_size,
        })
    rows.sort(key=lambda r: (r["type"], r["name"] or ""))

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    print(f"{'id':>8}  {'класс':26} {'размер':>9}  имя")
    print("-" * 78)
    for r in rows:
        print(f"{r['path_id']:>8}  {r['type'][:26]:26} {r['size']:>9}  {r['name'] or ''}")
    print(f"\nвсего объектов: {len(rows)}")
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    """Компактная сводка по файлу: что за объекты и сколько их."""
    env = _load(args.file)
    groups: dict[str, dict] = {}
    total = 0
    for obj in env.objects:
        total += 1
        try:
            name = obj.peek_name()
        except Exception:  # noqa: BLE001 - у части классов имени нет
            name = None
        group = groups.setdefault(obj.type.name, {"count": 0, "names": []})
        group["count"] += 1
        if name and len(group["names"]) < args.names:
            group["names"].append(str(name))

    rows = sorted(groups.items(), key=lambda item: -item[1]["count"])
    if args.json:
        print(json.dumps({"objects": total, "types": {
            name: data for name, data in rows}}, ensure_ascii=False, indent=2))
        return 0

    print(f"файл:      {args.file}")
    print(f"объектов:  {total},  типов: {len(rows)}")
    print()
    print(f"{'класс':28} {'штук':>6}  примеры имён")
    print("-" * 88)
    for name, data in rows:
        samples = ", ".join(data["names"][:args.names])
        print(f"{name[:28]:28} {data['count']:>6}  {samples[:52]}")
    return 0


def _dump_typetree(obj) -> dict:
    return obj.read_typetree()


def cmd_dump(args: argparse.Namespace) -> int:
    env = _load(args.file)
    result = {}
    for obj in env.objects:
        if args.name and obj.peek_name() != args.name:
            continue
        try:
            result[str(obj.path_id)] = {
                "type": obj.type.name,
                "name": obj.peek_name(),
                "typetree": _dump_typetree(obj),
            }
        except Exception as exc:  # noqa: BLE001 - неизвестный класс
            result[str(obj.path_id)] = {"type": obj.type.name, "error": str(exc)}
    if not result:
        print(f"объект с именем {args.name} не найден", file=sys.stderr)
        return 1

    text = json.dumps(result, ensure_ascii=False, indent=2, default=str)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"записано: {args.out}  ({len(result)} объектов)")
    else:
        print(text)
    return 0


def cmd_extract(args: argparse.Namespace) -> int:
    env = _load(args.file)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    for obj in env.objects:
        name = (obj.peek_name() or f"{obj.type.name}_{obj.path_id}").replace("/", "_")
        try:
            if obj.type.name == "TextAsset":
                data = obj.read()
                (out / f"{name}.txt").write_bytes(
                    data.m_Script.encode("utf-8", "surrogateescape")
                    if isinstance(data.m_Script, str) else data.m_Script
                )
                count += 1
            elif obj.type.name in {"Texture2D", "Sprite"}:
                image = obj.read().image
                image.save(out / f"{name}.png")
                count += 1
            else:
                (out / f"{name}.json").write_text(
                    json.dumps(_dump_typetree(obj), ensure_ascii=False, indent=2, default=str),
                    encoding="utf-8",
                )
                count += 1
        except Exception as exc:  # noqa: BLE001 - пропускаем то, что не разобралось
            print(f"  пропущено {name} ({obj.type.name}): {exc}", file=sys.stderr)
    print(f"выгружено файлов: {count} → {out}")
    return 0


def _find_text_asset(env, name: str):
    """Точное совпадение имени, иначе — единственное вхождение подстроки."""
    candidates = []
    for obj in env.objects:
        if obj.type.name != "TextAsset":
            continue
        try:
            candidate = obj.peek_name()
        except Exception:  # noqa: BLE001
            continue
        if candidate == name:
            return obj
        if candidate and name.lower() in str(candidate).lower():
            candidates.append((candidate, obj))
    if len(candidates) == 1:
        return candidates[0][1]
    if len(candidates) > 1:
        names = ", ".join(str(c) for c, _ in candidates[:15])
        print(f"под «{name}» подходит несколько TextAsset: {names}", file=sys.stderr)
        print("уточни имя целиком", file=sys.stderr)
    return None


def cmd_text_get(args: argparse.Namespace) -> int:
    env = _load(args.file)
    obj = _find_text_asset(env, args.name)
    if obj is None:
        print(f"TextAsset «{args.name}» не найден", file=sys.stderr)
        return 1
    data = obj.read()
    text = data.m_Script
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("utf-8", "replace")
    if args.head:
        total = len(text)
        print(text[:args.head])
        print(f"\n… показаны первые {min(args.head, total)} из {total} символов")
        return 0
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"записано: {args.out} ({len(text)} символов)")
    else:
        print(text)
    return 0


def cmd_text_set(args: argparse.Namespace) -> int:
    payload = Path(args.text_file).read_text(encoding="utf-8")
    env = _load(args.file)
    obj = _find_text_asset(env, args.name)
    if obj is None:
        print(f"TextAsset «{args.name}» не найден", file=sys.stderr)
        return 1

    data = obj.read()
    data.m_Script = payload
    data.save()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for item in env.files.values():
        item.is_changed = True
    env.save(pack=args.pack, out_path=str(out))

    written = sorted(p.name for p in out.iterdir() if p.is_file())
    print(f"пересобрано: {', '.join(written)} → {out}")
    print(f"TextAsset «{args.name}»: {len(payload)} символов, упаковка {args.pack}")

    # сразу проверяем результат, чтобы не тащить битый файл в игру
    produced = out / Path(args.file).name
    if not produced.is_file():
        print("проверка: НЕ НАЙДЕН пересобранный файл", file=sys.stderr)
        return 1
    try:
        env2 = _load(str(produced))
        objects_after = len(list(env2.objects))
        obj2 = _find_text_asset(env2, args.name)
        text_after = obj2.read().m_Script if obj2 else None
        if isinstance(text_after, (bytes, bytearray)):
            text_after = bytes(text_after).decode("utf-8", "replace")
        if text_after == payload:
            print(f"проверка: OK — объектов {objects_after}, текст совпал")
            return 0
        print("проверка: текст после пересборки не совпал", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - битый файл надо увидеть, а не уронить скрипт
        print(f"проверка: НЕ УДАЛОСЬ прочитать пересобранный файл — {exc}", file=sys.stderr)
        return 1


def cmd_apply(args: argparse.Namespace) -> int:
    """Подменить файл в игре, сделав резервную копию оригинала."""
    src = Path(args.file)
    data_dir = Path(args.to)
    if not src.is_file():
        print(f"нет файла: {src}", file=sys.stderr)
        return 1
    if not data_dir.is_dir():
        print(f"нет папки: {data_dir}", file=sys.stderr)
        return 1
    target = data_dir / src.name
    if not target.is_file():
        print(f"в игре нет {src.name} — проверь путь к *_Data", file=sys.stderr)
        return 1

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = target.with_name(f"{target.name}.bak-{stamp}")
    try:
        shutil.copy2(target, backup)
        shutil.copy2(src, target)
    except PermissionError:
        print(
            "нет прав на запись. Игра лежит в Program Files — запусти терминал от имени\n"
            "администратора или, что надёжнее, скопируй папку игры в доступное место\n"
            "(например на рабочий стол) и правь копию.",
            file=sys.stderr,
        )
        return 1

    print(f"подменено: {target}")
    print(f"бэкап:     {backup}")
    print("откат: вернуть бэкап на место оригинала (переименовать, убрав .bak-…)")
    return 0


# ---------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bp_assets",
        description="Инспекция и правка ассетов Unity без Unity Editor.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("report", help="отчёт по установке игры (Mono/IL2CPP, Unity, бандлы)")
    p.add_argument("path", help="папка, где лежит игра (с .exe)")
    p.add_argument("--json", action="store_true", help="машинный вывод")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("doctor", help="проверить, всё ли установлено")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("scan", help="обзор установки/папки: версия Unity, бандлы, .assets")
    p.add_argument("path")
    p.add_argument("--hash", action="store_true", help="считать sha256 каждого файла")
    p.add_argument("--json", action="store_true", help="машинный вывод")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("list", help="объекты внутри файла")
    p.add_argument("file")
    p.add_argument("--type", help="показать только этот класс, например TextAsset")
    p.add_argument("--grep", help="фильтр по части имени")
    p.add_argument("--json", action="store_true", help="машинный вывод")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("summary", help="сводка: какие объекты и сколько (компактно)")
    p.add_argument("file")
    p.add_argument("--names", type=int, default=3, help="сколько примеров имён показывать (по умолчанию 3)")
    p.add_argument("--json", action="store_true", help="машинный вывод")
    p.set_defaults(func=cmd_summary)

    p = sub.add_parser("extract", help="выгрузить содержимое в папку")
    p.add_argument("file")
    p.add_argument("out")
    p.set_defaults(func=cmd_extract)

    p = sub.add_parser("dump", help="дамп внутренней структуры объекта (json)")
    p.add_argument("file")
    p.add_argument("--name", help="имя объекта; без него — все")
    p.add_argument("--out")
    p.set_defaults(func=cmd_dump)

    p = sub.add_parser("text-get", help="прочитать TextAsset")
    p.add_argument("file")
    p.add_argument("name")
    p.add_argument("--out", help="сохранить в файл")
    p.add_argument("--head", type=int, help="показать только первые N символов")
    p.set_defaults(func=cmd_text_get)

    p = sub.add_parser("text-set", help="заменить TextAsset и пересобрать файл")
    p.add_argument("file")
    p.add_argument("name")
    p.add_argument("text_file")
    p.add_argument("--out", default="out")
    p.add_argument("--pack", default="lz4",
                   choices=["none", "lz4", "lz4hc", "lzma", "original"])
    p.set_defaults(func=cmd_text_set)

    p = sub.add_parser("apply", help="подменить файл в игре (с резервной копией)")
    p.add_argument("file", help="наш пересобранный файл")
    p.add_argument("--to", required=True, help="папка *_Data игры")
    p.set_defaults(func=cmd_apply)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
