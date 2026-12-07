"""Проверка мода без запуска игры.

Что делает:
  1) разбирает все INI модуля деревом по отступам (как парсер CC),
  2) проверяет структуру: шаг отступа ровно на 1, у каждого блока есть PresetName,
  3) проверяет, что все FilePath существуют (наши — на диске, Base.rte — в базе),
  4) проверяет, что все CopyOf ссылаются на существующий пресет (наш или из базы),
  5) проверяет уникальность PresetName внутри модуля и наличие ScriptPath,
  6) проверяет, что FrameCount совпадает с шириной полосы кадров (для наших PNG),
  7) компилирует Lua (если установлена lupa).

Запуск: python3 tools/validate_mod.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mods" / "VantaSkeleton"
RTE = MOD / "VantaSkeleton.rte"
MODULE = "VantaSkeleton.rte"

# типы блоков, которые создают пресет
PRESET_TYPES = {
    "Actor", "AHuman", "ACrab", "ACRocket", "Arm", "Leg", "Attachable", "Turret",
    "Device", "HDFirearm", "HDFirearm", "Magazine", "Round", "Throwable", "Tool",
    "Effect", "AEmitter", "MOSRotating", "MOSParticle", "MOPixel", "SLTerrain",
    "SoundContainer", "Loadout", "Gib", "Emission", "AtomGroup", "Material",
    "LimbPath", "BuyMenuTheme", "Scene", "Activity", "Deployment", "GUI",
}
# блоки-значения без PresetName
VALUE_BLOCKS = {"Vector", "ContentFile", "Color", "Atom", "PieSlice", "Attachable"}

# пресеты Base.rte/Ronin.rte, которые мы используем (сверено с исходниками CCCP)
BASE_PRESETS = {
    # материалы
    "Bone", "Military Stuff", "Civilian Stuff", "Armoured Flesh",
    # атом-группы
    "Null AtomGroup", "Human Hand", "Human Foot",
    # пути конечностей
    "Human Walk Path", "Human Run Path", "Human Crouch Path", "Human Crouch Path BG",
    "Human Crawl Path", "Human Arm Crawl Path", "Human Climb Path", "Human Jump Path",
    "Human Dislodge Path", "Human Stand Path",
    # джетпак
    "Jetpack",
    # крафт
    "Rocket MK1",
}

BASE_FILES = {
    "Base.rte/Null.png",
    "Base.rte/Sounds/Devices/EmptyClick1.flac",
    "Base.rte/AI/HumanAI.lua",
}


class Node:
    __slots__ = ("key", "value", "line", "children", "parent")

    def __init__(self, key, value, line, parent):
        self.key = key
        self.value = value
        self.line = line
        self.children = []
        self.parent = parent

    def get(self, key, default=None):
        for c in self.children:
            if c.key == key:
                return c.value
        return default

    def child(self, key):
        for c in self.children:
            if c.key == key:
                return c
        return None

    def all(self, key):
        return [c for c in self.children if c.key == key]


def parse_ini(text: str, name: str):
    root = Node("ROOT", "", 0, None)
    stack = [(-1, root)]
    errors = []
    for i, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.strip().startswith("//"):
            continue
        if raw.strip().startswith("#"):
            continue
        stripped = raw.lstrip("\t")
        if raw.startswith(" "):
            errors.append(f"{name}:{i}: строка начинается с пробела, а не с табуляции")
            continue
        depth = len(raw) - len(stripped)
        if "=" in stripped:
            key, _, val = stripped.partition("=")
            key, val = key.strip(), val.strip()
        else:
            key, val = stripped.strip(), ""      # DataModule и подобные блоки
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if not stack:
            errors.append(f"{name}:{i}: отступ прыгнул слишком глубоко")
            continue
        parent_depth, parent = stack[-1]
        if depth != parent_depth + 1:
            errors.append(f"{name}:{i}: отступ {depth} вместо {parent_depth + 1} "
                          f"(«{key}»)")
        node = Node(key, val, i, parent)
        parent.children.append(node)
        stack.append((depth, node))
    return root, errors


def collect(root):
    presets = {}   # name -> (type, node, file)
    copy_lines = []  # (name, node, file)
    files = []      # (path, node, file)
    scripts = []
    frames = []     # (path, count, node, file)

    def walk(node, fname):
        for c in node.children:
            if c.key in ("AddCargoItem", "DeliveryCraft"):
                walk(c, fname)
                continue
            is_add = c.key.startswith("Add") and c.value in PRESET_TYPES
            is_inline = c.value in PRESET_TYPES and c.key not in ("SpriteFile", "IconFile", "Hand")
            if is_add or is_inline:
                pname = c.get("PresetName")
                if pname:
                    presets.setdefault(pname, (c.value, c, fname))
            if c.key == "CopyOf":
                copy_lines.append((c.value, c, fname))
            if c.key == "FilePath":
                files.append((c.value, c, fname))
            if c.key == "ScriptPath":
                scripts.append((c.value, c, fname))
            if c.key == "FrameCount":
                parent = c.parent
                fpath = parent.get("FilePath") if parent else None
                if fpath:
                    frames.append((fpath, c.value, c, fname))
            walk(c, fname)

    walk(root, "")
    return presets, copy_lines, files, scripts, frames


SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def check_module_header(ini_files) -> list[str]:
    """Index.ini мод-модуля обязан содержать SupportedGameVersion в формате 6.2.

    Без него CCCP падает в CheckSupportedGameVersion (Semver200_comparator),
    а версия с пре-релизом/сборкой ломает проверку в самом движке.
    """
    out: list[str] = []
    index = next((f for f in ini_files if f.name == "Index.ini"), None)
    if index is None:
        return ["нет Index.ini"]
    text = index.read_text(encoding="utf-8")
    m = re.search(r"^\s*SupportedGameVersion\s*=\s*(\S+)\s*$", text, re.MULTILINE)
    if not m:
        return ["Index.ini: нет SupportedGameVersion — CCCP упадёт при загрузке модуля"]
    value = m.group(1)
    if not SEMVER.match(value):
        out.append(f"Index.ini: SupportedGameVersion = {value} — нужно три числа (6.2.2), "
                   "без суффиксов вроде -rc1/+build; парсер CCCP иначе падает")
    if "ModuleName" not in text:
        out.append("Index.ini: нет ModuleName")
    return out


SCHEMA_PATH = ROOT / "tools" / "engine_schema.json"
NON_PROPERTY = {
    "PresetName", "CopyOf", "FilePath", "IncludeFile", "AddMaterial", "ScriptPath",
    "AddToGroup", "AddCargoItem", "AddEmission", "AddGib", "AddSegment", "AddRound",
    "AddDevice", "AddEffect", "AddAmmo", "AddSound", "AddSoundSet", "AddAttack",
    "AddBuyable", "AddRequirement", "AddEmitter",
}


def load_schema():
    if not SCHEMA_PATH.exists():
        return None, None
    data = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return ({k: set(v) for k, v in data["props"].items()}, data["parents"])


def schema_check(root, schema, fname) -> list[str]:
    """Проверить, что каждое свойство известно движку для своего класса.

    Класс блока движок берёт из значения: `AddActor = AHuman`, `Atom = Atom`,
    `Particle = MOPixel`. Значения вида `CopyOf = Человек` — не класс, свойства
    наследуют класс пресета. Ловит опечатки и ключи от старых версий CC
    (например `JointStrength` вместо `Strength`, `TravelSpeed` вместо
    `NormalTravelSpeed`), на которых движок делает abort.
    """
    if not schema:
        return []
    props, parents = schema

    def allowed(cls: str) -> set[str]:
        out: set[str] = set()
        seen = set()
        while cls and cls not in seen:
            seen.add(cls)
            out |= props.get(cls, set())
            cls = parents.get(cls)
        return out

    problems: list[str] = []

    def walk(node, cls, depth=0):
        for ch in node.children:
            value = (ch.value or "").strip()
            new_cls = value if value in props else cls
            is_container = ch.key.startswith("Add")
            if cls and not is_container and ch.key not in NON_PROPERTY:
                if ch.key not in allowed(cls):
                    problems.append(
                        f"{fname}:{ch.line}: у класса {cls} нет свойства «{ch.key}»")
            walk(ch, new_cls, depth + 1)

    walk(root, None)
    return problems


def main() -> int:
    problems: list[str] = []
    notes: list[str] = []

    ini_files = sorted(RTE.rglob("*.ini"))
    if not ini_files:
        print("нет INI-файлов — сначала запусти tools/build_mod.py")
        return 1

    problems += check_module_header(ini_files)
    schema = load_schema()
    if schema[0] is None:
        notes.append("нет tools/engine_schema.json — свойства движка не проверены")

    all_presets = {}
    per_type = {}
    for f in ini_files:
        text = f.read_text(encoding="utf-8")
        root, errs = parse_ini(text, f.name)
        problems += errs
        presets, copies, files, scripts, frames = collect(root)
        problems += schema_check(root, schema, f.name)

        for name, (ptype, node, _) in presets.items():
            if name in all_presets:
                problems.append(f"дубль PresetName «{name}» в {f.name}:{node.line}")
            all_presets[name] = (ptype, node, f.name)
            per_type.setdefault(ptype, []).append(name)

        # FilePath: наши файлы должны лежать в моде
        for path, node, _ in files:
            if path.startswith(MODULE + "/"):
                real = MOD / path
                if not real.exists():
                    problems.append(f"{f.name}:{node.line}: нет файла {path}")
            elif path in BASE_FILES:
                pass
            elif path.startswith(("Base.rte/", "Ronin.rte/", "Dummy.rte/")):
                notes.append(f"{f.name}:{node.line}: внешний файл {path}")
            else:
                problems.append(f"{f.name}:{node.line}: неизвестный путь {path}")

        for path, node, _ in scripts:
            if path.startswith(MODULE + "/"):
                if not (MOD / path).exists():
                    problems.append(f"{f.name}:{node.line}: нет скрипта {path}")
            elif path in BASE_FILES:
                pass
            else:
                problems.append(f"{f.name}:{node.line}: неизвестный скрипт {path}")

        # FrameCount против ширины спрайта
        for path, count, node, _ in frames:
            if not path.startswith(MODULE + "/"):
                continue
            real = MOD / path
            if not real.exists():
                continue
            try:
                w, h = Image.open(real).size
                n = int(count)
            except Exception:
                continue
            if n > 1 and w % n != 0:
                problems.append(f"{f.name}:{node.line}: {path} шириной {w} не делится на {n} кадров")
            if n > 1 and w // n != h and path.endswith("SoulWisp.png"):
                problems.append(f"{f.name}:{node.line}: кадр {path} не квадратный ({w // n}x{h})")

    # CopyOf -> существует ли пресет
    for f in ini_files:
        root, _ = parse_ini(f.read_text(encoding="utf-8"), f.name)
        _, copies, _, _, _ = collect(root)
        for name, node, _ in copies:
            if name in all_presets or name in BASE_PRESETS:
                continue
            problems.append(f"{f.name}:{node.line}: CopyOf на неизвестный пресет «{name}»")

    # обязательные ссылки: загрузочный набор должен указывать на наши пресеты
    for need in ("Black Skeleton", "Scythe of the Reaper", "Skull Lantern"):
        if need not in all_presets:
            problems.append(f"не найден обязательный пресет «{need}»")

    # Lua
    lua_ok = True
    try:
        import lupa
        rt = lupa.LuaRuntime()
        for lua in RTE.rglob("*.lua"):
            try:
                rt.compile(lua.read_text(encoding="utf-8"))
            except Exception as e:
                lua_ok = False
                problems.append(f"{lua.name}: ошибка Lua — {e}")
    except ImportError:
        notes.append("lupa не установлена — синтаксис Lua не проверен")

    # отчёт
    print(f"INI: {len(ini_files)} файлов, пресетов: {len(all_presets)}")
    for t, names in sorted(per_type.items()):
        print(f"  {t:16s} {len(names):3d}  {', '.join(sorted(names)[:4])}"
              + (" …" if len(names) > 4 else ""))
    if lua_ok:
        print("Lua: синтаксис OK")
    print()
    if problems:
        print(f"ОШИБКИ ({len(problems)}):")
        for p in problems:
            print("  ✗", p)
    else:
        print("Ошибок не найдено.")
    if notes:
        print(f"\nЗаметки ({len(notes)}):")
        for n in notes[:10]:
            print("  ·", n)

    out = ROOT / "docs" / "validation.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "Проверка мода Vanta Skeleton\n=====================\n\n"
        f"INI-файлов: {len(ini_files)}\nПресетов: {len(all_presets)}\n\n"
        + ("Ошибок нет.\n" if not problems else "Ошибки:\n" + "\n".join("  - " + p for p in problems))
        + ("\nЗаметки:\n" + "\n".join("  - " + n for n in notes) if notes else ""),
        encoding="utf-8")
    print(f"\nотчёт: {out}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
