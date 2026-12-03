#!/usr/bin/env python3
"""Запуск стенда main.lua через lupa (Lua 5.4) без Balatro + линт ассетов/строк."""
import os
import re
import sys

import lupa

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.chdir(ROOT)
MAIN = os.path.join("mods", "grey_reversal", "main.lua")

# Теги, которые точно есть в ванили и Steamodded. Всё остальное — риск
# «Invalid colour» в локализации, поэтому проверяем заранее.
ALLOWED_TAGS = {
    "X:mult", "C:white", "C:mult", "C:inactive", "C:chips", "C:money",
    "C:attention", "C:green", "C:purple", "C:dark_edition", "C:edition",
    "C:spectral", "C:tarot", "C:planet", "C:legendary", "C:common",
    "C:uncommon", "C:rare", "C:blind", "C:joker",
}

problems = []

src = open(MAIN, encoding="utf-8").read()


def strip_comments(text):
    """Убираем комментарии, чтобы линт не ругался на упоминания в тексте."""
    text = re.sub(r"--\[\[.*?\]\]", "", text, flags=re.S)
    text = re.sub(r"--[^\n]*", "", text)
    return text


code = strip_comments(src)
for tag in set(re.findall(r"\{(X?[A-Za-z_]+:[a-z_]+)", code)):
    if tag not in ALLOWED_TAGS:
        problems.append(f"main.lua: неизвестный тег локализации {{{tag}}}")

# Обязательные ассеты на месте
for rel in (
    "assets/1x/jokers.png",
    "assets/2x/jokers.png",
    "assets/1x/icon.png",
    "assets/sounds/grey_up.wav",
    "assets/sounds/grey_hit.wav",
    "assets/sounds/grey_tick.wav",
):
    if not os.path.exists(os.path.join("mods", "grey_reversal", rel)):
        problems.append(f"нет файла {rel}")

# Опасные вызовы, которых в моде быть не должно
for pattern, why in (
    (r"\berror\s*\(", "явный error() в моде"),
    (r"assert\s*\(", "assert() в моде"),
    # Именно play_sound ронял игру: без источника в SMODS_Sounds он уходит
    # в фолбэк resources/sounds/<код>.ogg, которого не существует.
    (r"\bplay_sound\s*\(", "вызов play_sound (риск краша в звуковом менеджере)"),
    (r"SMODS\.Sound\s*[{(]", "регистрация через SMODS.Sound (нужен свой звуковой слой)"),
    (r"resources/sounds", "обращение к ванильным звукам"),
):
    for m in re.finditer(pattern, code):
        line = code[: m.start()].count("\n") + 1
        problems.append(f"main.lua:{line}: {why}")

if problems:
    print("\n".join("  ЛИНТ " + p for p in problems))
    print(f"\nлинт: {len(problems)} проблем")
    sys.exit(1)
if "love.audio.newSource" not in code:
    problems.append("main.lua: нет собственной загрузки звука через love.audio.newSource")

if problems:
    print("\n".join("  ЛИНТ " + p for p in problems))
    print(f"\nлинт: {len(problems)} проблем")
    sys.exit(1)
print("  ok   линт: теги локализации, ассеты и опасные вызовы")

lua = lupa.LuaRuntime(unpack_returned_tuples=True, register_eval=False)
code = open(os.path.join("mods", "grey_reversal", "tools", "test_main.lua"), encoding="utf-8").read()
sys.exit(lua.execute(code) or 0)
