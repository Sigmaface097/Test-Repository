#!/usr/bin/env python3
"""Запуск стенда main.lua мода Radioactive через lupa (Lua 5.4) без Balatro
плюс линт: теги локализации, обязательные ассеты и запрещённые вызовы."""
import os
import re
import sys

import lupa

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.chdir(ROOT)
MOD = os.path.join("mods", "radioactive")
MAIN = os.path.join(MOD, "main.lua")

# Теги, которые точно есть в ванили и Steamodded.
ALLOWED_TAGS = {
    "X:mult", "C:white", "C:mult", "C:inactive", "C:chips", "C:money",
    "C:attention", "C:green", "C:purple", "C:dark_edition", "C:edition",
    "C:spectral", "C:tarot", "C:planet", "C:legendary", "C:common",
    "C:uncommon", "C:rare", "C:blind", "C:joker",
}


def strip_comments(text):
    """Убираем комментарии, чтобы линт не ругался на упоминания в тексте."""
    text = re.sub(r"--\[\[.*?\]\]", "", text, flags=re.S)
    text = re.sub(r"--[^\n]*", "", text)
    return text


problems = []
src = open(MAIN, encoding="utf-8").read()
code = strip_comments(src)

for tag in sorted(set(re.findall(r"\{(X?[A-Za-z_]+:[a-z_]+)", code))):
    if tag not in ALLOWED_TAGS:
        problems.append(f"main.lua: неизвестный тег локализации {{{tag}}}")

# Ассеты и звуки должны существовать в обоих масштабах, где это нужно игре.
for rel in (
    "assets/1x/enhancement.png",
    "assets/2x/enhancement.png",
    "assets/1x/jokers.png",
    "assets/2x/jokers.png",
    "assets/1x/icon.png",
    "assets/2x/icon.png",
    "assets/sounds/rad_hit.wav",
    "assets/sounds/rad_open.wav",
    "assets/sounds/rad_close.wav",
    "assets/sounds/rad_irradiate.wav",
    "assets/sounds/radioactive_loop.wav",
    "manifest.json",
):
    if not os.path.exists(os.path.join(MOD, rel)):
        problems.append(f"нет файла {rel}")

# Манифест: обязательные поля Steamodded и совпадение префикса с кодом.
import json

manifest = json.load(open(os.path.join(MOD, "manifest.json"), encoding="utf-8"))
for field in ("id", "name", "author", "description", "prefix", "main_file"):
    if not manifest.get(field):
        problems.append(f"manifest.json: нет поля {field}")
if manifest.get("prefix") != "rad":
    problems.append("manifest.json: префикс должен быть rad (ключи в коде начинаются с rad_)")
if manifest.get("main_file") != "main.lua":
    problems.append("manifest.json: main_file должен быть main.lua")

# Опасные вызовы, которых в моде быть не должно.
for pattern, why in (
    (r"\berror\s*\(", "явный error() в моде"),
    (r"\bassert\s*\(", "assert() в моде"),
    # play_sound без источника в SMODS_Sounds уходит в ресурсы игры и роняет её.
    (r"\bplay_sound\s*\(", "вызов play_sound (риск краша в звуковом менеджере)"),
    (r"SMODS\.Sound\s*[{(]", "SMODS.Sound (нужен собственный звуковой слой)"),
    (r"resources/sounds", "обращение к ванильным звукам"),
):
    for m in re.finditer(pattern, code):
        line = code[: m.start()].count("\n") + 1
        problems.append(f"main.lua:{line}: {why}")

for needed, why in (
    ("love.audio.newSource", "нет собственной загрузки звука"),
    ("SMODS.Gradient", "нет анимированного градиента для бейджа редкости"),
    ("SMODS.Rarity", "нет регистрации редкости"),
    ("SMODS.Enhancement", "нет регистрации энхансмента"),
    ("SMODS.Joker", "нет регистрации джокеров"),
    ("set_ability", "колода не превращается в радиоактивную"),
    ("radioactive_loop.wav", "нет музыкальной петли"),
):
    if needed not in code:
        problems.append(f"main.lua: {why} ({needed})")

if problems:
    print("\n".join("  ЛИНТ " + p for p in problems))
    print(f"\nлинт: {len(problems)} проблем")
    sys.exit(1)
print("  ok   линт: теги локализации, манифест, ассеты и опасные вызовы")
print(f"       main.lua: {src.count(chr(10)) + 1} строк")

lua = lupa.LuaRuntime(unpack_returned_tuples=True, register_eval=False)
test_code = open(os.path.join(MOD, "tools", "test_main.lua"), encoding="utf-8").read()
sys.exit(lua.execute(test_code) or 0)
