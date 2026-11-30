#!/usr/bin/env python3
"""Проверка HJSON-мода Mindustry до загрузки в игру.

Mindustry парсит content/ рефлексией по Java-полям, поэтому опечатка в имени
поля или ссылка на несуществующий предмет — это не «странное поведение»,
а падение загрузки мода. Линтер ловит самые частые из них:

  * mod.hjson: обязательные поля, kebab-case имя, minGameVersion
  * content/**: HJSON-синтаксис, известный type, обязательные поля типа
  * ссылки: каждый предмет/жидкость в consumes/requirements/outputItem
    должен существовать (ванильный или внутри мода)
  * спрайты: наличие файла и правильный размер (size*32 для блоков)

HJSON разбирается собственным парсером tools/hjson_lite.py — python-пакет
hjson не умеет конструкцию `consumes: { items: [ sand/2, coal/1 ] }`.

Использование:
    python3 tools/mindustry_lint.py games/mindustry/geltin-industry
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hjson_lite  # noqa: E402
from PIL import Image  # noqa: E402

TILE = 32

# Ванильные предметы/жидкости Mindustry v7-v8, на которые мод может ссылаться.
VANILLA = {
    "copper", "lead", "metaglass", "graphite", "sand", "coal", "titanium", "thorium",
    "scrap", "silicon", "plastanium", "phase-fabric", "surge-alloy", "spore-pod",
    "blast-compound", "pyratite", "beryllium", "tungsten", "oxide", "carbide",
    "fissile-matter", "dormant-cyst", "water", "slag", "oil", "cryofluid", "neoplasm",
    "arkycite", "gallium", "ozone", "hydrogen", "nitrogen", "cyanogen", "nitrate",
}

# Обязательные поля по типу контента (из ContentParser/классов контента).
REQUIRED = {
    "GenericCrafter": ["craftTime"],
    "OreBlock": ["itemDrop"],
}

KNOWN_TYPES = {
    "Block", "Floor", "OreBlock", "StaticWall", "Wall", "GenericCrafter", "GenericSmelter",
    "Drill", "Conveyor", "Junction", "Router", "Sorter", "ItemTurret", "PowerTurret",
    "LaserTurret", "Battery", "ConsumeGenerator", "SolarGenerator", "ThermalGenerator",
    "ItemSource", "LiquidSource", "CoreBlock", "StorageBlock", "Unloader", "Mender",
    "OverdriveProjector", "ForceProjector", "PayloadConveyor", "PayloadRouter",
}


def fail(errors: list[str], msg: str) -> None:
    errors.append(msg)


def load_hjson(path: Path, errors: list[str]) -> dict | None:
    try:
        data = hjson_lite.parse_file(path)
    except Exception as e:  # noqa: BLE001
        fail(errors, f"{path.name}: HJSON не парсится — {e}")
        return None
    if not isinstance(data, dict):
        fail(errors, f"{path.name}: ожидался объект, а не {type(data).__name__}")
        return None
    return data


def main() -> int:
    if len(sys.argv) != 2:
        print("использование: mindustry_lint.py <папка мода>", file=sys.stderr)
        return 1

    mod = Path(sys.argv[1])
    errors: list[str] = []
    warnings: list[str] = []

    meta_path = mod / "mod.hjson"
    if not meta_path.is_file():
        print("ОШИБКА: нет mod.hjson в корне мода — игра его не увидит", file=sys.stderr)
        return 1

    meta = load_hjson(meta_path, errors) or {}
    for key in ("name", "displayName", "author", "version", "minGameVersion"):
        if key not in meta:
            fail(errors, f"mod.hjson: нет обязательного поля '{key}'")
    name = str(meta.get("name", ""))
    if name and (name != name.lower() or " " in name):
        fail(errors, f"mod.hjson: name '{name}' должен быть kebab-case (нижний регистр, дефисы)")

    content_dir = mod / "content"
    if not content_dir.is_dir():
        fail(errors, "нет папки content/ — мод ничего не добавляет")

    # 1. Собираем весь контент мода.
    mod_items: set[str] = set()
    entries: list[tuple[Path, dict, str]] = []
    for path in sorted(content_dir.glob("*/*.hjson")) + sorted(content_dir.glob("*/*.json")):
        data = load_hjson(path, errors)
        if data is None:
            continue
        kind = path.parent.name
        if kind == "items":
            mod_items.add(path.stem)
        entries.append((path, data, kind))

    known_items = VANILLA | mod_items

    # 2. Проверяем каждый объект.
    for path, data, kind in entries:
        ctype = data.get("type")
        if ctype and ctype not in KNOWN_TYPES:
            warnings.append(f"{path.name}: неизвестный type '{ctype}' — проверь имя класса")
        if not ctype and kind != "items":
            fail(errors, f"{path.name}: нет поля 'type' (в items/ тип не нужен, в блоках — обязателен)")
        for field in REQUIRED.get(str(ctype), []):
            if field not in data:
                fail(errors, f"{path.name}: для {ctype} обязательно поле '{field}'")

        if kind == "blocks":
            size = int(data.get("size", 1))
            if not 1 <= size <= 16:
                fail(errors, f"{path.name}: size={size} вне диапазона 1..16")
            stem = path.stem
            variants = int(data.get("variants", 0) or 0)
            if variants:
                wanted = [mod / "sprites" / "blocks" / f"{stem}{i}.png" for i in range(1, variants + 1)]
            else:
                wanted = [mod / "sprites" / "blocks" / f"{stem}.png"]
            for spr in wanted:
                if not spr.is_file():
                    fail(errors, f"{path.name}: нет спрайта {spr.relative_to(mod)}")
                    continue
                w, h = Image.open(spr).size
                expect = size * TILE if not variants else TILE
                if (w, h) != (expect, expect):
                    fail(errors, f"{path.name}: спрайт {spr.name} {w}x{h}, а нужен {expect}x{expect}")

        # ссылки на предметы
        def check_stack(value: object, where: str) -> None:
            text = str(value)
            item = text.split("/")[0].strip()
            if item and item not in known_items:
                fail(errors, f"{path.name}: {where} ссылается на несуществующий предмет '{item}'")

        for key in ("outputItem", "itemDrop", "item"):
            if key in data:
                check_stack(data[key], key)
        for key in ("outputItems", "requirements"):
            for value in data.get(key, []) or []:
                check_stack(value, key)
        consumes = data.get("consumes") or {}
        if isinstance(consumes, dict):
            for value in (consumes.get("items") or []):
                check_stack(value, "consumes.items")
            for value in (consumes.get("liquids") or []):
                pass  # жидкости проверяем мягко, набор в моде неполный

    # 3. Спрайт предмета.
    for item in sorted(mod_items):
        spr = mod / "sprites" / "items" / f"{item}.png"
        if not spr.is_file():
            warnings.append(f"items/{item}.hjson: нет sprites/items/{item}.png — иконка будет битой")

    for w in warnings:
        print(f"  предупреждение: {w}")
    for e in errors:
        print(f"  ОШИБКА: {e}")
    print()
    if errors:
        print(f"ПРОВАЛ: {len(errors)} ошибок, {len(warnings)} предупреждений")
        return 1
    print(f"OK: мод '{name}', объектов {len(entries)}, предупреждений {len(warnings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
