#!/usr/bin/env python3
"""Прогон Lua-тестов без LÖVE (headless через lupa)."""
import pathlib
import sys

try:
    import lupa.lua54 as lupa  # noqa
except Exception:  # pragma: no cover
    import lupa  # type: ignore

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> int:
    runtime = lupa.LuaRuntime(unpack_returned_tuples=True)
    glb = runtime.globals()
    glb.package.path = f"{ROOT}/?.lua;{ROOT}/?/init.lua;" + glb.package.path
    glb.ROOT = str(ROOT)
    try:
        runtime.execute(f'dofile("{ROOT}/tests/test_logic.lua")')
    except Exception as exc:  # noqa: BLE001
        print("ОШИБКА выполнения:", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
