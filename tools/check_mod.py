#!/usr/bin/env python3
"""Проверка мода Factorio без запуска игры: манифест, синтаксис Lua, API.

Коды возврата: 0 — всё хорошо, 1 — есть ошибки.
Запуск: python3 tools/check_mod.py [путь_к_моду]
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import List, Tuple

try:
    from luaparser import ast as lua_ast
except ImportError:  # pragma: no cover
    lua_ast = None

MOD_DIR = pathlib.Path(__file__).resolve().parent.parent / "factorio-vanta-defense"

REQUIRED_INFO = ("name", "version", "title", "author", "factorio_version",
                 "dependencies")

# прототипы врагов, которые точно есть в ванильном Factorio 2.0
VANILLA_UNITS = {
    "small-biter", "small-spitter",
    "medium-biter", "medium-spitter",
    "big-biter", "big-spitter",
    "behemoth-biter", "behemoth-spitter",
}

REQUIRED_HANDLERS = ("script.on_init", "script.on_nth_tick",
                     "script.on_event")


def read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def check_info(mod: pathlib.Path, errors: List[str]) -> None:
    path = mod / "info.json"
    if not path.exists():
        errors.append("нет info.json")
        return
    try:
        info = json.loads(read(path))
    except json.JSONDecodeError as exc:
        errors.append("info.json не разбирается: {}".format(exc))
        return

    for key in REQUIRED_INFO:
        if key not in info:
            errors.append("info.json: нет поля {}".format(key))

    name = info.get("name", "")
    if not re.fullmatch(r"[a-z0-9_-]+", name):
        errors.append("info.json: имя '{}' должно быть в нижнем регистре "
                      "без пробелов".format(name))

    if not re.fullmatch(r"\d+\.\d+\.\d+", str(info.get("version", ""))):
        errors.append("info.json: версия должна быть вида 1.2.3")

    if str(info.get("factorio_version", "")) != "2.0":
        errors.append("info.json: factorio_version должен быть '2.0'")

    deps = info.get("dependencies") or []
    if not any(str(d).startswith("base") for d in deps):
        errors.append("info.json: не указана зависимость base")


def check_lua(mod: pathlib.Path, errors: List[str]) -> Tuple[str, str]:
    control_path = mod / "control.lua"
    data_path = mod / "data.lua"
    if not control_path.exists():
        errors.append("нет control.lua")
        return "", ""
    control = read(control_path)
    data = read(data_path) if data_path.exists() else ""
    if not data:
        errors.append("нет data.lua")

    if lua_ast is not None:
        for name, source in (("control.lua", control), ("data.lua", data)):
            if not source:
                continue
            try:
                lua_ast.parse(source)
            except Exception as exc:  # noqa: BLE001 - парсер бросает разное
                errors.append("{}: синтаксическая ошибка: {}".format(name, exc))
    else:
        errors.append("luaparser не установлен — синтаксис Lua не проверен")

    for handler in REQUIRED_HANDLERS:
        if handler not in control:
            errors.append("control.lua: не зарегистрирован {}".format(handler))

    if re.search(r"(?<![.\w])global\s*[.\[]", control):
        errors.append("control.lua: используется global, нужно storage")

    if "storage" not in control:
        errors.append("control.lua: состояние должно жить в storage")

    return control, data


def check_units(control: str, errors: List[str]) -> None:
    if "create_entity" not in control:
        errors.append("control.lua: нет вызова create_entity — враги не спавнятся")

    names = set(re.findall(r'"([a-z]+-(?:biter|spitter|worm))"', control))
    for name in sorted(names):
        if name not in VANILLA_UNITS:
            errors.append("control.lua: неизвестный прототип врага '{}'".format(name))
    if not names:
        errors.append("control.lua: не найдено ни одного прототипа врага")


def check_custom_input(data: str, control: str, errors: List[str]) -> None:
    declared = set(re.findall(r'type\s*=\s*"custom-input"[^}]*?name\s*=\s*"([\w-]+)"',
                              data, re.S))
    declared |= set(re.findall(r'name\s*=\s*"([\w-]+)"\s*,\s*key_sequence', data))
    handled = set(re.findall(r'script\.on_event\(\s*"([\w-]+)"', control))

    for name in sorted(declared):
        if name not in handled:
            errors.append("data.lua: клавиша '{}' объявлена, но не обработана"
                          .format(name))
    for name in sorted(handled - declared):
        errors.append("control.lua: обработчик '{}' не объявлен в data.lua"
                      .format(name))
    if not declared:
        errors.append("data.lua: не объявлен custom-input")


def check_locale(mod: pathlib.Path, errors: List[str]) -> None:
    for lang in ("en", "ru"):
        path = mod / "locale" / lang / "locale.cfg"
        if not path.exists():
            errors.append("нет locale/{}/locale.cfg".format(lang))
            continue
        text = read(path)
        if "[controls]" not in text:
            errors.append("locale/{}: нет секции [controls]".format(lang))


def run(mod: pathlib.Path = MOD_DIR) -> List[str]:
    errors: List[str] = []
    if not mod.exists():
        return ["нет папки мода: {}".format(mod)]
    check_info(mod, errors)
    control, data = check_lua(mod, errors)
    check_units(control, errors)
    check_custom_input(data, control, errors)
    check_locale(mod, errors)
    return errors


def main(argv: List[str]) -> int:
    mod = pathlib.Path(argv[1]) if len(argv) > 1 else MOD_DIR
    errors = run(mod)
    if errors:
        print("ОШИБКИ ({}):".format(len(errors)))
        for error in errors:
            print("  - " + error)
        return 1
    print("мод OK: манифест, Lua, прототипы, клавиши и локали в порядке")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
