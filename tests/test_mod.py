#!/usr/bin/env python3
"""Тесты логики мода VANTA: Defense на макете Factorio API (lupa).

Запуск: python3 -m unittest discover -s tests -q
"""

from __future__ import annotations

import os
import pathlib
import sys
import unittest

try:
    import lupa
except ImportError:  # pragma: no cover
    lupa = None

ROOT = pathlib.Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MOD = ROOT / "factorio-vanta-defense"
MOCK_SRC = (ROOT / "tests" / "mock_factorio.lua").read_text(encoding="utf-8")
CONTROL_SRC = (MOD / "control.lua").read_text(encoding="utf-8")

FIRST_DELAY = 90
WAVE_INTERVAL = 90


@unittest.skipIf(lupa is None, "lupa не установлена")
class DefenseCase(unittest.TestCase):
    def make_world(self):
        lua = lupa.LuaRuntime(unpack_returned_tuples=True)
        lua.execute(MOCK_SRC)
        lua.execute(CONTROL_SRC)
        mock = lua.globals().MOCK
        mock.start()
        return lua, mock

    def test_init_announces_rules(self):
        _, mock = self.make_world()
        self.assertIn("Оборона началась", mock.text())
        self.assertIn("20 волн", mock.text())

    def test_hud_starts_at_wave_zero(self):
        _, mock = self.make_world()
        self.assertIn("Волна 0/20", mock.hud())

    def test_first_wave_comes_after_90_seconds(self):
        _, mock = self.make_world()
        mock.run_ticks(FIRST_DELAY - 1)
        self.assertEqual(mock.unit_count(), 0)
        mock.run_ticks(2)
        self.assertGreater(mock.unit_count(), 0)
        self.assertIn("Волна 1/20", mock.text())

    def test_waves_grow(self):
        _, mock = self.make_world()
        mock.run_ticks(FIRST_DELAY + 1)
        first = mock.unit_count()
        mock.clear_units()
        mock.run_ticks(WAVE_INTERVAL)
        second = mock.unit_count()
        self.assertGreater(second, first)
        self.assertIn("Волна 2/20", mock.text())

    def test_enemies_receive_attack_command(self):
        _, mock = self.make_world()
        mock.run_ticks(FIRST_DELAY + 1)
        self.assertGreater(mock.commands, 0)

    def test_evolution_grows(self):
        _, mock = self.make_world()
        self.assertEqual(mock.evolution(), 0)
        mock.run_ticks(FIRST_DELAY + 1)
        self.assertGreater(mock.evolution(), 0)

    def test_pause_stops_waves(self):
        _, mock = self.make_world()
        mock.run_ticks(FIRST_DELAY + 1)
        units_before = mock.unit_count()
        mock.toggle()
        self.assertIn("Пауза", mock.text())
        mock.run_ticks(WAVE_INTERVAL * 2)
        self.assertEqual(mock.unit_count(), units_before)

    def test_kills_are_counted_and_rewarded(self):
        _, mock = self.make_world()
        mock.run_ticks(FIRST_DELAY + 1)
        mock.run_ticks(WAVE_INTERVAL)
        mock.run_ticks(WAVE_INTERVAL)
        killed = mock.kill_units(15)
        self.assertEqual(killed, 15)
        self.assertEqual(mock.inserted, 5)
        self.assertIn("+5 магазинов", mock.text())
        self.assertIn("убито 15", mock.hud())

    def test_victory_after_last_wave(self):
        _, mock = self.make_world()
        mock.run_ticks(FIRST_DELAY + 1)
        for _ in range(19):
            mock.clear_units()
            mock.run_ticks(WAVE_INTERVAL)
        self.assertIn("Волна 20/20", mock.text())
        mock.clear_units()
        mock.run_ticks(1)
        self.assertIn("Победа", mock.text())
        self.assertIn("Победа", mock.hud())

    def test_no_waves_after_victory(self):
        _, mock = self.make_world()
        mock.run_ticks(FIRST_DELAY + 1)
        for _ in range(19):
            mock.clear_units()
            mock.run_ticks(WAVE_INTERVAL)
        mock.clear_units()
        mock.run_ticks(1)
        mock.run_ticks(WAVE_INTERVAL * 3)
        self.assertEqual(mock.unit_count(), 0)

    def test_requires_on_init(self):
        lua = lupa.LuaRuntime(unpack_returned_tuples=True)
        lua.execute(MOCK_SRC)
        lua.execute(CONTROL_SRC)
        self.assertTrue(lua.globals().MOCK.init)


if __name__ == "__main__":
    unittest.main(verbosity=2)
