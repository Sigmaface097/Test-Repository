#!/usr/bin/env python3
"""Проверки генератора летописей: структура, причинность, грамматика, вывод.

Запуск:  python3 -m unittest discover -s tests -q
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import chronicle  # noqa: E402


class TestStructure(unittest.TestCase):
    def test_five_sultans(self) -> None:
        world = chronicle.make_world(1)
        self.assertEqual(len(world["sultans"]), 5)

    def test_event_count_range(self) -> None:
        for seed in range(40):
            for sultan in chronicle.make_world(seed)["sultans"]:
                self.assertGreaterEqual(len(sultan.events), 10, seed)
                self.assertLessEqual(len(sultan.events), 22, seed)

    def test_ascension_exists(self) -> None:
        for seed in range(40):
            for sultan in chronicle.make_world(seed)["sultans"]:
                kinds = {e["kind"] for e in sultan.events}
                self.assertTrue(
                    kinds & {"challenge", "army", "power_shift"}, seed)

    def test_death_is_last(self) -> None:
        for seed in range(40):
            for sultan in chronicle.make_world(seed)["sultans"]:
                self.assertEqual(sultan.events[-1]["kind"], "natural_death")

    def test_three_favored_factions(self) -> None:
        for seed in range(40):
            for sultan in chronicle.make_world(seed)["sultans"]:
                self.assertGreaterEqual(len(sultan.favored), 3)

    def test_two_versions_differ(self) -> None:
        world = chronicle.make_world(3)
        for sultan in world["sultans"]:
            for entry in sultan.events:
                self.assertTrue(entry["gospel"].strip())
                self.assertTrue(entry["tomb"].strip())
                self.assertNotEqual(entry["gospel"], entry["tomb"])


class TestCausality(unittest.TestCase):
    def test_relics_are_lost_only_after_gain(self) -> None:
        for seed in range(120):
            for sultan in chronicle.make_world(seed)["sultans"]:
                gained = []
                for entry in sultan.events:
                    if entry["kind"] in ("crafted", "marriage"):
                        gained.append(entry["facts"]["X"])
                    if entry["kind"] in ("tavern", "bloody"):
                        relic = entry["facts"].get("X")
                        if relic:
                            self.assertIn(relic, gained,
                                          "{} {}".format(seed, relic))

    def test_tavern_needs_relic(self) -> None:
        for seed in range(60):
            for sultan in chronicle.make_world(seed)["sultans"]:
                for entry in sultan.events:
                    if entry["kind"] == "tavern":
                        self.assertNotEqual(entry["facts"]["X"], "«ничто»")

    def test_years_are_ordered(self) -> None:
        for seed in range(60):
            for sultan in chronicle.make_world(seed)["sultans"]:
                years = [e["year"] for e in sultan.events]
                self.assertEqual(years, sorted(years))

    def test_world_chronology_is_sequential(self) -> None:
        for seed in range(60):
            previous_end = -1
            for sultan in chronicle.make_world(seed)["sultans"]:
                self.assertGreater(sultan.events[0]["year"], previous_end)
                previous_end = sultan.events[-1]["year"]

    def test_regions_are_covered(self) -> None:
        world = chronicle.make_world(11)
        for sultan in world["sultans"]:
            used = {e["facts"]["R"] for e in sultan.events}
            self.assertTrue(used)


class TestLanguage(unittest.TestCase):
    BAD = (" в в ", " в во ", " в на ", " на на ", " у у ", " к к ", "над у",
           "с крабы", "с моли", "о соль", "Tgen", "Tnom", "Tpre")

    def test_no_placeholders_left(self) -> None:
        for seed in range(80):
            for sultan in chronicle.make_world(seed)["sultans"]:
                for entry in sultan.events:
                    for field in ("gospel", "tomb"):
                        text = entry[field]
                        self.assertNotIn("{", text)
                        self.assertNotIn("}", text)

    def test_no_double_prepositions(self) -> None:
        for seed in range(80):
            for sultan in chronicle.make_world(seed)["sultans"]:
                for entry in sultan.events:
                    for field in ("gospel", "tomb"):
                        for bad in self.BAD:
                            self.assertNotIn(bad, entry[field],
                                             "{} / {} / {}".format(
                                                 bad, seed, entry[field]))

    def test_year_prefix_stripped(self) -> None:
        world = chronicle.make_world(5)
        entry = world["sultans"][0].events[0]
        stripped = chronicle.strip_year(entry["gospel"], entry["year"])
        self.assertFalse(stripped.startswith("В {} году".format(entry["year"])))
        self.assertTrue(stripped[0].isupper())


class TestDeterminism(unittest.TestCase):
    def test_same_seed_same_world(self) -> None:
        def dump(seed: int) -> str:
            world = chronicle.make_world(seed)
            return json.dumps(
                [[(e["kind"], e["year"], e["gospel"], e["tomb"])
                  for e in s.events] for s in world["sultans"]],
                ensure_ascii=False)

        self.assertEqual(dump(7), dump(7))

    def test_different_seeds_differ(self) -> None:
        a = chronicle.make_world(7)["sultans"][0].events[0]["gospel"]
        b = chronicle.make_world(8)["sultans"][0].events[0]["gospel"]
        self.assertNotEqual(a, b)


class TestStats(unittest.TestCase):
    def test_combinatorics(self) -> None:
        result = chronicle.stats(120)
        self.assertEqual(result["worlds"], 120)
        self.assertGreater(result["skeletons"], 100)
        self.assertGreater(result["detailed"], 100)
        self.assertGreater(result["prose_lines"], 2000)
        self.assertGreater(result["avg_events"], 10)
        self.assertLess(result["avg_events"], 22)


class TestExport(unittest.TestCase):
    def test_json_roundtrip(self) -> None:
        world = chronicle.make_world(21)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "world.json")
            chronicle.export_json(world, path)
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        self.assertEqual(data["seed"], 21)
        self.assertEqual(len(data["sultans"]), 5)
        self.assertTrue(data["sultans"][0]["events"])

    def test_html_contains_all_sultans(self) -> None:
        world = chronicle.make_world(22)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "world.html")
            chronicle.export_html(world, path)
            with open(path, encoding="utf-8") as fh:
                doc = fh.read()
        self.assertIn("<!doctype html>", doc)
        for sultan in world["sultans"]:
            self.assertIn(sultan.name, doc)
        self.assertIn(sultan.events[0]["tomb"], doc)

    def test_cli_writes_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            json_path = os.path.join(tmp, "w.json")
            html_path = os.path.join(tmp, "w.html")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = chronicle.main(["--seed", "33", "--json", json_path,
                                       "--html", html_path, "--no-color"])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.exists(json_path))
            self.assertTrue(os.path.exists(html_path))


if __name__ == "__main__":
    unittest.main(verbosity=2)
