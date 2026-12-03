#!/usr/bin/env python3
"""Запуск стенда main.lua через lupa (Lua 5.4) без Balatro."""
import os
import sys
import lupa

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.chdir(ROOT)
lua = lupa.LuaRuntime(unpack_returned_tuples=True, register_eval=False)
sys.exit(lua.execute(open(os.path.join("mods", "grey_reversal", "tools", "test_main.lua"), encoding="utf-8").read()) or 0)
