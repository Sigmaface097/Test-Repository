#!/usr/bin/env python3
"""Статическая проверка Lua-файлов: синтаксис + совместимость с LuaJIT 5.1.

LÖVE работает на LuaJIT 5.1, поэтому предупреждаем о конструкциях,
которых там нет: `//`, побитовые операторы, goto, <const> и т.п.
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

BAD_PATTERNS = [
    (re.compile(r"(?<![<>=~])//(?!=)"), "целочисленное деление // (нет в Lua 5.1)"),
    (re.compile(r"\bgoto\b"), "goto (нет в Lua 5.1)"),
    (re.compile(r"<<|>>"), "побитовый сдвиг (нет в Lua 5.1)"),
    (re.compile(r"[^~=<>]&[^&]"), "побитовое И (нет в Lua 5.1)"),
    (re.compile(r"\|"), "побитовое ИЛИ (нет в Lua 5.1)"),
    (re.compile(r"<const>|<close>"), "атрибуты переменных (Lua 5.4)"),
    (re.compile(r"\btable\.unpack\b"), "table.unpack (в 5.1 — unpack)"),
]


def main() -> int:
    try:
        from luaparser import ast
        from luaparser.astnodes import Node  # noqa: F401
    except Exception:  # noqa: BLE001
        print("luaparser не установлен: pip install luaparser")
        return 2

    files = sorted(p for p in ROOT.rglob("*.lua") if ".git" not in p.parts)
    errors = 0
    warnings = 0
    for path in files:
        src = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT)
        try:
            ast.parse(src)
        except Exception as exc:  # noqa: BLE001
            errors += 1
            print(f"СИНТАКСИС {rel}: {exc}")
            continue
        code = re.sub(r"--\[\[.*?\]\]", "", src, flags=re.S)
        code = re.sub(r"--[^\n]*", "", code)
        # строковые литералы тоже вырезаем: в них бывают "//" (URL) и "|"
        code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
        code = re.sub(r"'(?:\\.|[^'\\])*'", "''", code)
        for pattern, message in BAD_PATTERNS:
            for m in pattern.finditer(code):
                line = code[: m.start()].count("\n") + 1
                warnings += 1
                print(f"ВНИМАНИЕ {rel}:{line}: {message}")
                break
    print(f"\nфайлов: {len(files)}, ошибок: {errors}, предупреждений: {warnings}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
