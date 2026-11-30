#!/usr/bin/env python3
"""Проверка HJSON-мода Mindustry до загрузки в игру.

Mindustry парсит content/ рефлексией по Java-полям: опечатка в имени поля,
неизвестный эффект или ссылка на несуществующий предмет — это не «странное
поведение», а отказ загрузить мод целиком. Линтер ловит:

  * mod.hjson: обязательные поля, kebab-case, minGameVersion
  * content/**: HJSON-синтаксис, известный type, обязательные поля типа
  * ссылки на предметы (requirements, consumes, ammoTypes, outputItem)
  * имена эффектов Fx.* и звуков (ванильные из tools/mindustry_names.json
    либо файл в sounds/)
  * спрайты: наличие и размер (size*32 для блоков, отдельно для юнитов)

HJSON разбирается собственным парсером tools/hjson_lite.py — python-пакет
hjson не умеет конструкцию `consumes: { items: [ sand/2, coal/1 ] }`.

Использование:
    python3 tools/mindustry_lint.py games/mindustry/geltin-industry
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hjson_lite  # noqa: E402
from PIL import Image  # noqa: E402

TILE = 32
NAMES_FILE = Path(__file__).resolve().parent / "mindustry_names.json"

# Ванильные предметы/жидкости, на которые мод может ссылаться.
VANILLA_ITEMS = {
    "copper", "lead", "metaglass", "graphite", "sand", "coal", "titanium", "thorium",
    "scrap", "silicon", "plastanium", "phase-fabric", "surge-alloy", "spore-pod",
    "blast-compound", "pyratite", "beryllium", "tungsten", "oxide", "carbide",
    "fissile-matter", "dormant-cyst", "water", "slag", "oil", "cryofluid", "neoplasm",
    "arkycite", "gallium", "ozone", "hydrogen", "nitrogen", "cyanogen", "nitrate",
}

REQUIRED = {
    "GenericCrafter": ["craftTime"],
    "OreBlock": ["itemDrop"],
    "ItemTurret": ["ammoTypes"],
    "Wall": [],
    "UnitFactory": [],
}

KNOWN_TYPES = {
    "Block", "Floor", "OreBlock", "StaticWall", "Wall", "GenericCrafter", "GenericSmelter",
    "Drill", "Conveyor", "Junction", "Router", "Sorter", "ItemTurret", "PowerTurret",
    "LaserTurret", "Battery", "ConsumeGenerator", "SolarGenerator", "ThermalGenerator",
    "ItemSource", "LiquidSource", "CoreBlock", "StorageBlock", "Unloader", "Mender",
    "OverdriveProjector", "ForceProjector", "PayloadConveyor", "PayloadRouter",
    "UnitFactory", "Reconstructor", "UnitCargoLoader",
}

UNIT_TEMPLATES = {"flying", "mech", "legs", "naval", "tank", "hover", "crawl", "omni"}

EFFECT_FIELDS = ("shootEffect", "smokeEffect", "hitEffect", "despawnEffect", "trailEffect",
                 "ammoUseEffect", "craftEffect", "generateEffect", "breakEffect", "destroyEffect")
SOUND_FIELDS = ("shootSound", "hitSound", "despawnSound", "ambientSound", "chargeSound")


def load_names() -> tuple[set[str], set[str]]:
    if not NAMES_FILE.is_file():
        return set(), set()
    data = json.loads(NAMES_FILE.read_text(encoding="utf-8"))
    return set(data.get("effects", [])), set(data.get("sounds", []))


class Checker:
    def __init__(self, mod: Path):
        self.mod = mod
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.effects, self.sounds = load_names()
        self.mod_items: set[str] = set()
        self.mod_blocks: set[str] = set()
        self.entries: list[tuple[Path, dict, str]] = []

    def err(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    # ---------------------------------------------------------------- meta

    def check_meta(self) -> str:
        meta_path = self.mod / "mod.hjson"
        if not meta_path.is_file():
            self.err("нет mod.hjson в корне мода — игра его не увидит")
            return ""
        meta = self.read(meta_path) or {}
        for key in ("name", "displayName", "author", "version", "minGameVersion"):
            if key not in meta:
                self.err(f"mod.hjson: нет обязательного поля '{key}'")
        name = str(meta.get("name", ""))
        if name and (name != name.lower() or " " in name):
            self.err(f"mod.hjson: name '{name}' должен быть kebab-case")
        return name

    def read(self, path: Path) -> dict | None:
        try:
            data = hjson_lite.parse_file(path)
        except Exception as e:  # noqa: BLE001
            self.err(f"{path.name}: HJSON не парсится — {e}")
            return None
        if not isinstance(data, dict):
            self.err(f"{path.name}: ожидался объект")
            return None
        return data

    # ---------------------------------------------------------------- content

    def collect(self) -> None:
        content = self.mod / "content"
        if not content.is_dir():
            self.err("нет папки content/ — мод ничего не добавляет")
            return
        for path in sorted(content.glob("*/*.hjson")) + sorted(content.glob("*/*.json")):
            data = self.read(path)
            if data is None:
                continue
            kind = path.parent.name
            if kind == "items":
                self.mod_items.add(path.stem)
            if kind == "blocks":
                self.mod_blocks.add(path.stem)
            self.entries.append((path, data, kind))

    # ---------------------------------------------------------------- ссылки

    def item_ok(self, token: object) -> bool:
        item = str(token).split("/")[0].strip()
        return not item or item in VANILLA_ITEMS or item in self.mod_items

    def check_refs(self, path: Path, data: dict) -> None:
        for key in ("outputItem", "itemDrop", "item"):
            if key in data and not self.item_ok(data[key]):
                self.err(f"{path.name}: {key} ссылается на несуществующий предмет '{data[key]}'")
        for key in ("outputItems", "requirements", "consumes"):
            value = data.get(key)
            if isinstance(value, list):
                for v in value:
                    if not self.item_ok(v):
                        self.err(f"{path.name}: {key} ссылается на несуществующий предмет '{v}'")
            elif isinstance(value, dict) and key == "consumes":
                for v in value.get("items", []) or []:
                    if not self.item_ok(v):
                        self.err(f"{path.name}: consumes.items — нет предмета '{v}'")

        for item, bullet in (data.get("ammoTypes") or {}).items():
            if not self.item_ok(item):
                self.err(f"{path.name}: ammoTypes — нет предмета '{item}'")
            if isinstance(bullet, dict):
                self.check_effects_sounds(path, bullet)

        for weapon in data.get("weapons", []) or []:
            if isinstance(weapon, dict):
                self.check_effects_sounds(path, weapon)
                if isinstance(weapon.get("bullet"), dict):
                    self.check_effects_sounds(path, weapon["bullet"])

        req = data.get("requirements")
        if isinstance(req, dict) and "block" in req:
            block = str(req["block"])
            if block not in self.mod_blocks:
                self.warn(f"{path.name}: requirements.block '{block}' не найден среди блоков мода")

    def check_effects_sounds(self, path: Path, data: dict) -> None:
        for key in EFFECT_FIELDS:
            value = data.get(key)
            if isinstance(value, str) and value != "none" and self.effects and value not in self.effects:
                self.err(f"{path.name}: {key} — неизвестный эффект Fx.{value}")
        for key in SOUND_FIELDS:
            value = data.get(key)
            if not isinstance(value, str) or not value:
                continue
            if self.sounds and value in self.sounds:
                continue
            if (self.mod / "sounds" / f"{value}.ogg").is_file() or \
               (self.mod / "sounds" / f"{value}.mp3").is_file():
                continue
            self.warn(f"{path.name}: {key} '{value}' — нет ни в Sounds, ни в sounds/{value}.ogg")

    # ---------------------------------------------------------------- спрайты

    def check_sprites(self, path: Path, data: dict, kind: str) -> None:
        stem = path.stem
        sprites = self.mod / "sprites"

        if kind == "units":
            spr = sprites / "units" / f"{stem}.png"
            if not spr.is_file():
                self.err(f"{path.name}: нет спрайта sprites/units/{stem}.png")
                return
            w, h = Image.open(spr).size
            if w != h:
                self.err(f"{path.name}: спрайт юнита должен быть квадратным, а он {w}x{h}")
            elif w % 2:
                self.warn(f"{path.name}: нечётная сторона спрайта {w}px — юнит будет «дрожать»")
            return

        size = int(data.get("size", 1))
        if not 1 <= size <= 16:
            self.err(f"{path.name}: size={size} вне диапазона 1..16")
            return
        variants = int(data.get("variants", 0) or 0)
        if variants:
            wanted = [(sprites / "blocks" / f"{stem}{i}.png", TILE) for i in range(1, variants + 1)]
        else:
            wanted = [(sprites / "blocks" / f"{stem}.png", size * TILE)]

        for spr, expect in wanted:
            if not spr.is_file():
                self.err(f"{path.name}: нет спрайта sprites/blocks/{spr.name}")
                continue
            w, h = Image.open(spr).size
            if (w, h) != (expect, expect):
                self.err(f"{path.name}: спрайт {spr.name} {w}x{h}, а нужен {expect}x{expect}")

        if data.get("type") == "ItemTurret" and not (sprites / "blocks" / f"{stem}-base.png").is_file():
            self.warn(f"{path.name}: нет {stem}-base.png — турель возьмёт ванильное основание")

    # ---------------------------------------------------------------- прогон

    def run(self) -> int:
        name = self.check_meta()
        self.collect()
        known_items = VANILLA_ITEMS | self.mod_items

        for path, data, kind in self.entries:
            ctype = data.get("type")
            if kind == "units":
                if ctype and ctype not in UNIT_TEMPLATES:
                    self.warn(f"{path.name}: неизвестный шаблон юнита '{ctype}'")
            elif kind == "items":
                pass
            else:
                if not ctype:
                    self.err(f"{path.name}: нет поля 'type'")
                elif ctype not in KNOWN_TYPES:
                    self.warn(f"{path.name}: неизвестный type '{ctype}' — проверь имя класса")
                for field in REQUIRED.get(str(ctype), []):
                    if field not in data:
                        self.err(f"{path.name}: для {ctype} обязательно поле '{field}'")
                self.check_sprites(path, data, kind)

            if kind == "units":
                self.check_sprites(path, data, kind)
            self.check_effects_sounds(path, data)
            self.check_refs(path, data)

        for w in self.warnings:
            print(f"  предупреждение: {w}")
        for e in self.errors:
            print(f"  ОШИБКА: {e}")
        print()
        if self.errors:
            print(f"ПРОВАЛ: {len(self.errors)} ошибок, {len(self.warnings)} предупреждений")
            return 1
        print(f"OK: мод '{name}', объектов {len(self.entries)}, "
              f"предметов {len(known_items)}, предупреждений {len(self.warnings)}")
        return 0


def main() -> int:
    if len(sys.argv) != 2:
        print("использование: mindustry_lint.py <папка мода>", file=sys.stderr)
        return 1
    return Checker(Path(sys.argv[1])).run()


if __name__ == "__main__":
    raise SystemExit(main())
