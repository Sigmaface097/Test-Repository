#!/usr/bin/env python3
"""Тесты самого проверяльщика: он должен ловить поломки мода.

Запуск: python3 -m unittest discover -s tests -q
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT / "tools"))

import check_mod  # noqa: E402

MOD = ROOT / "factorio-vanta-defense"


class CheckerCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.mod = pathlib.Path(self.tmp) / "mod"
        shutil.copytree(MOD, self.mod)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, relative, before, after):
        path = self.mod / relative
        text = path.read_text(encoding="utf-8")
        self.assertIn(before, text)
        path.write_text(text.replace(before, after, 1), encoding="utf-8")

    def test_clean_mod_passes(self):
        self.assertEqual(check_mod.run(self.mod), [])

    def test_bad_version_detected(self):
        self.edit("info.json", '"version": "0.1.0"', '"version": "0.1"')
        errors = check_mod.run(self.mod)
        self.assertTrue(any("версия" in e for e in errors), errors)

    def test_bad_factorio_version_detected(self):
        self.edit("info.json", '"factorio_version": "2.0"',
                  '"factorio_version": "1.1"')
        errors = check_mod.run(self.mod)
        self.assertTrue(any("factorio_version" in e for e in errors), errors)

    def test_missing_base_dependency_detected(self):
        path = self.mod / "info.json"
        info = json.loads(path.read_text(encoding="utf-8"))
        info["dependencies"] = []
        path.write_text(json.dumps(info), encoding="utf-8")
        errors = check_mod.run(self.mod)
        self.assertTrue(any("base" in e for e in errors), errors)

    def test_global_instead_of_storage_detected(self):
        self.edit("control.lua", "storage.wave = 0", "global.wave = 0")
        errors = check_mod.run(self.mod)
        self.assertTrue(any("global" in e for e in errors), errors)

    def test_syntax_error_detected(self):
        self.edit("control.lua", "local MAX_WAVES = 20",
                  "local MAX_WAVES = 20\nlocal function broken(")
        errors = check_mod.run(self.mod)
        self.assertTrue(any("синтаксическая" in e for e in errors), errors)

    def test_unknown_unit_detected(self):
        self.edit("control.lua", '"small-biter"', '"ultra-biter"')
        errors = check_mod.run(self.mod)
        self.assertTrue(any("ultra-biter" in e for e in errors), errors)

    def test_key_mismatch_detected(self):
        self.edit("data.lua", '"vanta-toggle-waves"', '"vanta-pause"')
        errors = check_mod.run(self.mod)
        self.assertTrue(any("vanta-toggle-waves" in e for e in errors), errors)

    def test_missing_locale_detected(self):
        shutil.rmtree(self.mod / "locale" / "ru")
        errors = check_mod.run(self.mod)
        self.assertTrue(any("locale/ru" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main(verbosity=2)
