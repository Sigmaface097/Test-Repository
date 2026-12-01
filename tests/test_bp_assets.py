#!/usr/bin/env python3
"""Самопроверка тулчейна на синтетических Unity-файлах.

  python tests/test_bp_assets.py

Проверяет, что без Unity Editor работает вся цепочка:
заголовок файла → список объектов → чтение текста → замена текста
и пересборка бандла → повторное чтение уже нового файла.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import make_fixture  # noqa: E402

TOOL = ROOT / "tools" / "bp_assets.py"
failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    print(f"{'OK  ' if condition else 'FAIL'} {name}{(' — ' + detail) if detail and not condition else ''}")
    if not condition:
        failures.append(name)


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        capture_output=True, text=True, check=False,
    )


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        assets = tmp_path / "game.assets"
        bundle = tmp_path / "levels.bundle"
        serialized = make_fixture.build_serialized(text="original text")
        assets.write_bytes(serialized)
        bundle.write_bytes(make_fixture.build_bundle(serialized))

        # 1. scan видит версию Unity без Unity Editor
        result = run("scan", str(tmp_path), "--json")
        rows = json.loads(result.stdout)
        kinds = {row["kind"] for row in rows}
        check("scan: без UnityPy находит файлы", result.returncode == 0, result.stderr[-300:])
        check("scan: различает bundle и serialized", kinds == {"bundle", "serialized"}, str(kinds))
        versions = {row.get("unity_version") for row in rows}
        check("scan: версия Unity прочитана", versions == {make_fixture.UNITY_VERSION}, str(versions))

        # 2. list объектов
        result = run("list", str(bundle), "--json")
        objects = json.loads(result.stdout) if result.returncode == 0 else []
        check("list: объект найден", result.returncode == 0 and len(objects) == 1, result.stderr[-300:])
        check(
            "list: это TextAsset с именем",
            bool(objects) and objects[0]["type"] == "TextAsset" and objects[0]["name"] == "test_text",
            str(objects),
        )

        # 3. чтение текста
        result = run("text-get", str(assets), "test_text")
        check("text-get: читает содержимое", result.returncode == 0 and "original text" in result.stdout,
              result.stderr[-300:])

        # 4. замена текста + пересборка
        new_text = tmp_path / "new.json"
        new_text.write_text('{"mod": "added level"}', encoding="utf-8")
        out_dir = tmp_path / "modded"
        result = run("text-set", str(bundle), "test_text", str(new_text), "--out", str(out_dir))
        rebuilt = out_dir / "levels.bundle"
        check("text-set: файл пересобран", result.returncode == 0 and rebuilt.is_file(), result.stderr[-400:])
        check("text-set: размер не нулевой", rebuilt.is_file() and rebuilt.stat().st_size > 0)

        # 5. пересобранный файл читается заново и содержит новый текст
        result = run("text-get", str(rebuilt), "test_text")
        check("повторное чтение: новый текст на месте",
              result.returncode == 0 and "added level" in result.stdout, result.stderr[-300:])

        # 6. отчёт по установке — на правдоподобной копии установки
        install = tmp_path / "Bad Piggies"
        data_dir = install / "BadPiggies_Data"
        (data_dir / "Managed").mkdir(parents=True)
        (data_dir / "StreamingAssets" / "Bundles").mkdir(parents=True)
        (install / "BadPiggies.exe").write_bytes(b"MZ" + b"\0" * 512)
        (data_dir / "globalgamemanagers").write_bytes(b"\0" * 32 + b"5.3.4f1\0" + b"\0" * 64)
        (data_dir / "Managed" / "Assembly-CSharp.dll").write_bytes(b"MZ" + b"\0" * 128)
        (data_dir / "resources.assets").write_bytes(serialized)
        (data_dir / "level0").write_bytes(b"\0" * 256)
        (data_dir / "StreamingAssets" / "Bundles" / "levels.unity3d").write_bytes(serialized)

        result = run("report", str(install), "--json")
        report = json.loads(result.stdout) if result.returncode == 0 else {}
        check("report: запускается без ошибок", result.returncode == 0, result.stderr[-400:])
        check("report: версия Unity", report.get("unity_version") == make_fixture.UNITY_VERSION,
              str(report.get("unity_version")))
        check("report: определил Mono", report.get("scripting") == "mono", str(report.get("scripting")))
        check("report: перечислил *.assets", len(report.get("asset_files", [])) == 1,
              str(report.get("asset_files")))
        check("report: нашёл StreamingAssets", len(report.get("streaming_assets", [])) == 1,
              str(report.get("streaming_assets")))
        check("report: без предупреждений на верном пути", report.get("problems") == [],
              str(report.get("problems")))

        # 7. путь на *_Data — работает, но предупреждает про exe (пользователь просил именно так)
        result = run("report", str(data_dir), "--json")
        report = json.loads(result.stdout) if result.returncode == 0 else {}
        problems = " ".join(report.get("problems", []))
        check("report: на *_Data предупреждает про exe", ".exe" in problems, problems)

        # 8. дамп структуры пригоден для поиска полей
        result = run("dump", str(assets), "--name", "test_text")
        dumped = json.loads(result.stdout) if result.returncode == 0 else {}
        fields = json.dumps(dumped)
        check("dump: структура объекта выгружена", "m_Script" in fields, result.stderr[-300:])

        # 9. мод-скрипт level04-zoom: правит только камеру
        sample = tmp_path / "level_data.txt"
        sample.write_text(
            "Component UnityEngine.Camera\n\tFloat orthographic size = 9.430499\n"
            "\tFloat near clip plane = 0.3\n", encoding="utf-8")
        patched = tmp_path / "level_data_mod.txt"
        result = subprocess.run(
            [sys.executable, str(ROOT / "mods" / "level04-zoom" / "make.py"),
             str(sample), str(patched), "--size", "6.5"],
            capture_output=True, text=True, check=False)
        text_out = patched.read_text(encoding="utf-8") if patched.is_file() else ""
        check("мод камеры: скрипт отработал", result.returncode == 0, result.stderr[-300:])
        check("мод камеры: size заменён", "orthographic size = 6.5" in text_out, text_out[:120])
        check("мод камеры: остальное не тронуто", "near clip plane = 0.3" in text_out, text_out[:120])

        # 10. apply: подмена с бэкапом
        game_data = tmp_path / "game_Data"
        game_data.mkdir()
        (game_data / "levels.bundle").write_bytes(serialized)
        modded_file = out_dir / "levels.bundle"
        result = run("apply", str(modded_file), "--to", str(game_data))
        backups = list(game_data.glob("levels.bundle.bak-*"))
        check("apply: подменил файл", result.returncode == 0, result.stderr[-300:])
        check("apply: сделал бэкап", len(backups) == 1, str(backups))

    print()
    if failures:
        print(f"провалено: {len(failures)}")
        return 1
    print("все проверки пройдены")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
