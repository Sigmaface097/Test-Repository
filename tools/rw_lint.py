#!/usr/bin/env python3
"""Проверка мода Rusted Warfare до запуска игры.

Ловит самые обидные ошибки: опечатки в путях к спрайтам и звукам, отсутствующие
файлы, несовпадение кадров анимации с шириной картинки, забытый `[core]name`.

    python tools/rw_lint.py mods/rw-storm
    python tools/rw_lint.py mods/rw-storm --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

# ключи, значения которых — имя файла в папке юнита
IMAGE_KEYS = {
    "image", "image_wreak", "image_turret", "image_shield", "image_back",
    "image_shadow", "icon_build", "icon_zoomed_out",
    "chargeeffectimage", "image_end", "image_foot", "image_leg", "image_middle",
    "chargeeffectimage_zoomedout",
}
EFFECT_KEYFRAME = re.compile(r"name:\s*([A-Za-z0-9_]+)")

# официальный список ключей по разделам (A…U) из справочника API
KEYS_FILE = Path(__file__).with_name("rw_keys.json")
SECTION_MAP = [
    (r"^core$", "A"), (r"^canBuild_", "B"), (r"^graphics$", "C"), (r"^attack$", "D"),
    (r"^turret", "E"), (r"^projectile", "F"), (r"^movement$", "G"), (r"^ai$", "H"),
    (r"^(leg|arm)_", "I"), (r"^attachment", "J"), (r"^effect", "K"), (r"^animation", "L"),
    (r"^(action|hiddenAction)", "M"), (r"^placementRule", "N"), (r"^global_resource", "O"),
    (r"^resource", "P"), (r"^decal", "Q"), (r"^template", "R"), (r"^comment", "S"),
    (r"^mod$", "T"), (r"^music$", "U"),
]
# поля, без которых игра отказывается читать секцию
REQUIRED = {"turret": ("x", "y"), "arm": ("x", "y"), "leg": ("x", "y")}


def load_key_table() -> dict[str, list[re.Pattern]]:
    if not KEYS_FILE.is_file():
        return {}
    raw = json.loads(KEYS_FILE.read_text(encoding="utf-8"))
    table: dict[str, list[re.Pattern]] = {}
    for letter, items in raw.items():
        patterns = []
        for item in items:
            expr = re.escape(item)
            expr = expr.replace(r"\#", "[A-Za-z0-9_]*")
            expr = expr.replace(r"\[time\]", "[0-9.]+s?")
            expr = expr.replace(r"\[language\]", "[A-Za-z_]+")
            expr = expr.replace(r"\[animationkey\]", "[A-Za-z0-9_]+")
            expr = expr.replace(r"\[actionkey\]", "[A-Za-z0-9_]+")
            expr = expr.replace("TYPE", "[A-Za-z0-9_]+")
            patterns.append(re.compile("^" + expr + "$", re.I))
        table[letter] = patterns
    return table


KEY_TABLE = load_key_table()
TYPES_FILE = Path(__file__).with_name("rw_types.json")
VALUE_TYPES = json.loads(TYPES_FILE.read_text(encoding="utf-8")) if TYPES_FILE.is_file() else {}
# значения-перечисления, которые движок принимает вместо чисел
ENUM_VALUES = {"priority": {"high", "low", "medium", "highest", "lowest", "normal"}}


def section_letter(name: str) -> str | None:
    for pattern, letter in SECTION_MAP:
        if re.search(pattern, name):
            return letter
    return None
SOUND_KEYS_PREFIX = ("sound", "shoot_sound", "alsoPlaySound", "hitSound")
SPECIAL_VALUES = {"AUTO", "NONE", "SHARED", "ROOT", "true", "false", ""}

# ключи, которые принимают только true/false — логика сюда не пишется
BOOLEAN_KEYS = {
    "canshoot", "canattack", "canattackflyingunits", "canattacklandunits",
    "canattackunderwaterunits", "canattacknottouchingwaterunits", "isfixedfiring",
    "invisible", "slave", "turretmultitargeting", "dusteffect", "explodeondeath",
    "explodeondeathgroundcollosion", "isbio", "isbug", "isbuilder", "showineditor",
    "drawunderunits", "attachedtounit", "pingpong", "isvisible", "lockdir",
    "image_applyteamcolors", "image_end_teamcolors", "canbeattackedanddamaged",
}


def parse_ini(path: Path, duplicates: list[str] | None = None) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1].strip()
            current = sections.setdefault(name, {})
            continue
        if current is None or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        if key in current and duplicates is not None:
            duplicates.append(f"{path.name}: повтор ключа {key} в секции "
                              f"[{name_of(sections, current)}]")
        current[key] = value.strip()
    return sections


def name_of(sections: dict, target: dict) -> str:
    for name, values in sections.items():
        if values is target:
            return name
    return "?"


def image_size(path: Path) -> tuple[int, int] | None:
    if Image is None:
        return None
    try:
        with Image.open(path) as handle:
            return handle.size
    except Exception:  # noqa: BLE001
        return None


def check_mod(root: Path) -> dict:
    problems: list[str] = []
    notes: list[str] = []
    units: list[str] = []
    ini_files = sorted(root.rglob("*.ini"))

    if not ini_files:
        problems.append("в моде нет ни одного .ini")
    if not (root / "mod-info.txt").is_file():
        problems.append("нет mod-info.txt — игра не покажет название мода")
    else:
        info = (root / "mod-info.txt").read_text(encoding="utf-8", errors="replace")
        if "[mod]" not in info:
            problems.append("в mod-info.txt нет секции [mod]")
        if "title:" not in info:
            problems.append("в mod-info.txt нет строки title:")

    for ini in ini_files:
        rel = ini.relative_to(root)
        repeated: list[str] = []
        sections = parse_ini(ini, repeated)
        for message in repeated:
            problems.append(f"{rel}: {message} — вторая строка не читается")
        folder = ini.parent

        core = sections.get("core")
        if core is None:
            problems.append(f"{rel}: нет секции [core]")
        else:
            if "name" not in core:
                problems.append(f"{rel}: в [core] нет name")
            elif core["name"] in units:
                problems.append(f"{rel}: имя юнита {core['name']} уже занято")
            else:
                units.append(core["name"])

        # все файлы, на которые ссылается ini
        referenced: set[str] = set()
        for section, values in sections.items():
            for key, value in values.items():
                lowered = key.lower()
                if lowered in IMAGE_KEYS or lowered.startswith("image"):
                    referenced.add(value)
                elif (lowered.startswith(SOUND_KEYS_PREFIX) or lowered.endswith("_sound")) \
                        and not lowered.endswith("_vol"):
                    for piece in value.split(","):
                        referenced.add(piece.split(":")[0].strip())
                elif lowered in {"effectoncreate", "explodeeffect", "movementeffect",
                                 "effectondeath", "effectondeathgroundcollosion"}:
                    for piece in value.split(","):
                        token = piece.strip().replace("CUSTOM:", "")
                        token = token.split("*")[0].strip()
                        if not token:
                            continue
                        expected = f"effect_{token}"
                        if expected not in sections:
                            problems.append(
                                f"{rel}: ссылка на эффект {token} из [{section}], "
                                f"но секции [{expected}] нет"
                            )

        for value in referenced:
            if value in SPECIAL_VALUES or not value:
                continue
            if re.fullmatch(r"[-+]?\d*\.?\d+", value):
                continue  # это число, а не файл (например, громкость)
            if ":" in value:
                continue
            if value.startswith("ROOT:") or value.startswith("SHARED:"):
                continue
            if re.match(r"^[a-z]+$", value) and "." not in value:
                continue  # встроенный ассет игры по имени, например tank_firing
            candidate = folder / value
            if not candidate.is_file():
                problems.append(f"{rel}: нет файла {value} (ссылка из {rel.name})")

        # имена эффектов в ключевых кадрах анимаций
        for section, values in sections.items():
            if not section.startswith("animation"):
                continue
            for key, value in values.items():
                if not key.startswith("effect"):
                    continue
                match = EFFECT_KEYFRAME.search(value)
                if match and f"effect_{match.group(1)}" not in sections:
                    problems.append(
                        f"{rel}: [{section}] {key} вызывает эффект {match.group(1)}, "
                        f"но секции [effect_{match.group(1)}] нет"
                    )

        # кадры против ширины картинки
        graphics = sections.get("graphics", {})
        total = graphics.get("total_frames")
        image_name = graphics.get("image")
        if total and image_name and (folder / image_name).is_file():
            try:
                count = int(total)
            except ValueError:
                problems.append(f"{rel}: total_frames не число ({total})")
                count = 0
            size = image_size(folder / image_name)
            if count and size:
                width, height = size
                if width % count != 0:
                    problems.append(
                        f"{rel}: {image_name} шириной {width}px не делится на {count} кадров"
                    )
                declared = graphics.get("frame_width")
                if declared and int(declared) != width // count:
                    problems.append(
                        f"{rel}: frame_width={declared}, а по картинке {width // count}"
                    )
        for section, values in sections.items():
            frames = values.get("total_frames")
            picture = values.get("image")
            if frames and picture and section.startswith("effect") and (folder / picture).is_file():
                size = image_size(folder / picture)
                if size and size[0] % int(frames) != 0:
                    problems.append(
                        f"{rel}: в [{section}] {picture} не делится на {frames} кадров"
                    )
        # сверка ключей с официальным справочником
        for section, values in sections.items():
            letter = section_letter(section)
            if letter is None or letter not in KEY_TABLE:
                continue
            for key in values:
                if not any(pattern.match(key) for pattern in KEY_TABLE[letter]):
                    problems.append(
                        f"{rel}: [{section}] ключа «{key}» нет в справочнике "
                        f"(раздел {letter}) — игра может не загрузить юнит"
                    )

        # типы значений по официальной таблице
        for section, values in sections.items():
            for key, value in values.items():
                expected = VALUE_TYPES.get(key.lower())
                if not expected:
                    continue
                raw = value.strip()
                options = ENUM_VALUES.get(key.lower())
                if options and raw.lower() in options:
                    continue
                if expected == "boolean":
                    if raw.lower() not in {"true", "false"}:
                        problems.append(
                            f"{rel}: [{section}] {key} = «{raw}» — нужен true/false"
                        )
                elif expected in {"float", "integer"}:
                    # время с суффиксом s движок принимает в числовых полях
                    if not re.fullmatch(r"[-+]?\d*\.?\d+s?", raw):
                        problems.append(
                            f"{rel}: [{section}] {key} = «{raw}» — нужно число"
                        )
                elif expected == "time":
                    if not re.fullmatch(r"[-+]?\d*\.?\d+s?", raw):
                        problems.append(
                            f"{rel}: [{section}] {key} = «{raw}» — нужно время (2 или 1.5s)"
                        )

        # обязательные поля
        for section, values in sections.items():
            for prefix, required in REQUIRED.items():
                if not section.startswith(prefix + "_"):
                    continue
                for key in required:
                    if key not in values:
                        problems.append(
                            f"{rel}: в [{section}] нет обязательного поля {key}"
                        )
                if "copyFrom" in values:
                    notes.append(
                        f"{rel}: [{section}] использует copyFrom — он не подставляет "
                        f"обязательные поля, лучше выписать значения целиком"
                    )

        # известные ключи секций [arm_*]/[leg_*] — остальные игра может не понять
        limb_keys = {
            "x", "y", "alpha", "copyfrom", "attach_x", "attach_y", "rotatespeed",
            "enddiroffset", "lockmovement", "heightspeed", "movespeed", "movewarmup",
            "holddismin", "holddismax", "holddismin_maxmovinglegs", "hold_moveonlyiffurthest",
            "holddismin_checkneighbours", "hardlimit", "estimatingpositionmultiplier",
            "hidden", "image_end", "image_end_shadow", "image_end_teamcolors", "image_foot",
            "image_foot_shadow", "image_middle", "image_leg", "liftingheightoffset",
            "targetheight", "targetheightrelative", "image_middle_teamcolors",
            "draw_foot_on_top", "drawoverbody", "drawunderallunits", "drawdiroffset",
            "dust_effect", "spinrate", "favourOppositesideneighbours".lower(),
            "drawlegwhenzoomedout", "drawfootwhenzoomedout", "explodeondeath", "resetangle",
        }
        for section, values in sections.items():
            if not (section.startswith("arm_") or section.startswith("leg_")):
                continue
            for key in values:
                if key.lower() not in limb_keys:
                    problems.append(
                        f"{rel}: [{section}] ключ «{key}» не описан для рук/ног — "
                        f"игра может отказаться грузить юнит"
                    )

        # логические выражения в булевых ключах
        for section, values in sections.items():
            for key, value in values.items():
                if VALUE_TYPES.get(key.lower()) == "boolean":
                    continue  # такую же проверку уже сделала таблица типов
                if key.lower() in BOOLEAN_KEYS and value.strip().lower().startswith("if"):
                    problems.append(
                        f"{rel}: [{section}] {key} принимает только true/false, "
                        f"а не условие «{value}»"
                    )

        # конфликт двух синтаксисов анимации: старый (graphics) и новый (секции)
        reported: set[str] = set()
        for key in graphics:
            match = re.fullmatch(r"animation_([a-zA-Z]+)_(start|end|speed|pingPong)", key)
            if not match:
                continue
            action = match.group(1)
            if action in reported:
                continue
            if f"animation_{action}" in sections:
                reported.add(action)
                problems.append(
                    f"{rel}: анимация «{action}» задана дважды — ключом {key} в [graphics] "
                    f"и секцией [animation_{action}]. Игра такое не грузит: оставь "
                    f"что-то одно"
                )

        # анимации не должны выходить за пределы кадров
        if total:
            for key in ("animation_idle_end", "animation_moving_end"):
                value = graphics.get(key)
                if value and int(value) >= int(total):
                    problems.append(f"{rel}: {key}={value} выходит за total_frames={total}")

    # файлы, на которые никто не ссылается
    used = set()
    for ini in ini_files:
        text = ini.read_text(encoding="utf-8", errors="replace")
        used.update(re.findall(r"[A-Za-z0-9_.\-]+\.(?:png|wav|ogg)", text))
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix in {".png", ".wav", ".ogg"}:
            if path.name not in used and path.name not in {"preview.png", "thumb.png"}:
                notes.append(f"{path.relative_to(root)} нигде не используется")

    return {
        "mod": str(root),
        "units": units,
        "ini": [str(path.relative_to(root)) for path in ini_files],
        "problems": problems,
        "notes": sorted(set(notes)),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Проверка мода Rusted Warfare")
    parser.add_argument("path")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    root = Path(args.path)
    if not root.is_dir():
        print(f"нет папки: {root}", file=sys.stderr)
        return 2

    report = check_mod(root)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if not report["problems"] else 1

    print(f"мод:    {report['mod']}")
    print(f"юнитов: {len(report['units'])}  ({', '.join(report['units']) or '—'})")
    print(f".ini:   {len(report['ini'])}")
    if report["notes"]:
        print("\nна заметку:")
        for note in report["notes"][:10]:
            print(f"  · {note}")
    print()
    if report["problems"]:
        print(f"проблем: {len(report['problems'])}")
        for problem in report["problems"]:
            print(f"  ✗ {problem}")
        return 1
    print("проблем нет — мод выглядит целым")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
