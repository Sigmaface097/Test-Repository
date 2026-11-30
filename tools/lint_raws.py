#!/usr/bin/env python3
"""Проверка raws-мода Dwarf Fortress до запуска игры.

Зачем: DF при ошибке в raws не грузит мод (а иногда и весь мир),
и понять причину по логу тяжело. Этот линтер ловит 90% таких ошибок
за секунду: структуру файла, скобки, обязательные токены info.txt.

Использование:
    python3 tools/lint_raws.py games/dwarf-fortress/autonomy-dwarves
    python3 tools/lint_raws.py games/dwarf-fortress      # все моды в папке

Код возврата: 0 — чисто, 1 — есть ошибки.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REQUIRED_INFO = [
    "ID",
    "NUMERIC_VERSION",
    "DISPLAYED_VERSION",
    "EARLIEST_COMPATIBLE_NUMERIC_VERSION",
    "EARLIEST_COMPATIBLE_DISPLAYED_VERSION",
    "AUTHOR",
]

# Токены, которые мы используем или точно знаем.
# Всё остальное — предупреждение "проверь на вики", а не ошибка.
KNOWN_TOKENS = {
    "OBJECT", "SELECT_CREATURE", "CUT_CREATURE", "SELECT_CASTE", "SELECT_ENTITY",
    "CUT_ENTITY", "SELECT_ITEM", "CUT_ITEM", "SELECT_PLANT", "CUT_PLANT",
    "SELECT_REACTION", "CUT_REACTION", "SELECT_INORGANIC", "SELECT_MATERIAL",
    "LOG_CURRENT_ENTRY",
    # creature tokens, которые мы ставим
    "NO_EAT", "NO_DRINK", "NO_SLEEP", "NOPAIN", "NOSTUN", "NONAUSEA", "NOFEAR",
    "NOEXERT", "NOBREATHE", "NO_DIZZINESS", "NO_FEVERS", "PARALYZEIMMUNE",
    "WEBIMMUNE", "EXTRAVISION", "NOEMOTION",
}

TOKEN_RE = re.compile(r"\[([^\[\]]*)\]")
INFO_RE = re.compile(r"\[([A-Z_0-9]+):([^\]\n]*)\]")


def lint_info(mod: Path, errors: list[str]) -> None:
    info = mod / "info.txt"
    if not info.is_file():
        errors.append(f"{mod.name}: нет info.txt (без него игра не увидит мод)")
        return
    raw_info = info.read_bytes()
    try:
        raw_info.decode("ascii")
    except UnicodeDecodeError:
        errors.append(f"{mod.name}/info.txt: не-ASCII символы — в игре поедут кракозябры")
    text = raw_info.decode("ascii", errors="replace")
    present = {m.group(1) for m in INFO_RE.finditer(text)}
    for key in REQUIRED_INFO:
        if key not in present:
            errors.append(f"{mod.name}/info.txt: нет обязательного [{key}:...]")
    if "ID" in present and "vanilla_" in text.split("[ID:")[1][:20]:
        errors.append(f"{mod.name}/info.txt: ID не должен начинаться с 'vanilla_'")
    for m in re.finditer(r"\[NUMERIC_VERSION:([^\]]*)\]", text):
        if not re.fullmatch(r"-?\d+", m.group(1).strip()):
            errors.append(
                f"{mod.name}/info.txt: NUMERIC_VERSION должен быть целым числом, "
                f"а не '{m.group(1)}'"
            )


def lint_objects(mod: Path, errors: list[str], warnings: list[str]) -> int:
    obj_dir = mod / "objects"
    if not obj_dir.is_dir():
        errors.append(f"{mod.name}: нет папки objects/")
        return 0

    files = sorted(obj_dir.glob("*.txt"))
    if not files:
        errors.append(f"{mod.name}/objects: пусто")

    for path in files:
        raw = path.read_bytes()
        try:
            raw.decode("ascii")
        except UnicodeDecodeError:
            errors.append(f"{path.name}: не-ASCII символы (кириллица в комментариях недопустима)")
        text = raw.decode("ascii", errors="replace")

        if "[" in text and text.count("[") != text.count("]"):
            errors.append(f"{path.name}: несбалансированные скобки ([ {text.count('[')}, ] {text.count(']')})")
        if "[[" in text or "]]" in text:
            errors.append(f"{path.name}: двойные скобки")
        if "[]" in text:
            errors.append(f"{path.name}: пустой токен []")

        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not lines:
            errors.append(f"{path.name}: пустой файл")
            continue

        # Первая строка — имя файла без расширения, про это часто забывают.
        if lines[0].startswith("["):
            errors.append(
                f"{path.name}: первая строка должна быть именем файла "
                f"('{path.stem}'), а не токеном"
            )
        elif lines[0] != path.stem:
            warnings.append(f"{path.name}: первая строка '{lines[0]}' != имени файла '{path.stem}'")

        if not any(ln.upper().startswith("[OBJECT:") for ln in lines[:5]):
            errors.append(f"{path.name}: нет [OBJECT:...] в начале файла")

        tokens = TOKEN_RE.findall(text)
        for tok in tokens:
            name = tok.split(":")[0].strip()
            if not name:
                continue
            if name not in KNOWN_TOKENS:
                warnings.append(f"{path.name}: незнакомый токен [{name}] — проверь на вики")

        # Патч обязан что-то выбирать, иначе он просто ничего не делает.
        if "[OBJECT:" in text and not any(t.startswith(("SELECT_", "CUT_")) for t in tokens):
            warnings.append(f"{path.name}: нет ни SELECT_*, ни CUT_* — патч ничего не изменит")

    return len(files)


def main() -> int:
    ap = argparse.ArgumentParser(description="Линтер raws-модов Dwarf Fortress")
    ap.add_argument("path", type=Path, help="папка мода или папка с модами")
    args = ap.parse_args()

    root = args.path
    if not root.is_dir():
        print(f"нет такой папки: {root}", file=sys.stderr)
        return 1

    mods = [root] if (root / "info.txt").is_file() else sorted(
        p for p in root.iterdir() if p.is_dir() and ((p / "info.txt").is_file() or (p / "objects").is_dir())
    )
    if not mods:
        print(f"в {root} не нашёл ни одного мода", file=sys.stderr)
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    total_files = 0
    for mod in mods:
        lint_info(mod, errors)
        total_files += lint_objects(mod, errors, warnings)

    for w in warnings:
        print(f"  предупреждение: {w}")
    for e in errors:
        print(f"  ОШИБКА: {e}")

    print()
    if errors:
        print(f"ПРОВАЛ: {len(errors)} ошибок, {len(warnings)} предупреждений, модов: {len(mods)}")
        return 1
    print(f"OK: модов {len(mods)}, файлов raws {total_files}, предупреждений {len(warnings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
