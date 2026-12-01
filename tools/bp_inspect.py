#!/usr/bin/env python3
"""Разведка установки Bad Piggies (ПК) перед моддингом.

Скрипт ТОЛЬКО читает файлы и печатает отчёт. Ничего не меняет и ничего
никуда не отправляет: вывод копируешь в чат сам.

Зачем: от этих данных зависит вся стратегия моддинга.
  * версия Unity   -> какие AssetBundles вообще можно собрать;
  * Mono/IL2CPP    -> можно ли править Assembly-CSharp.dll (dnSpy/Mono.Cecil);
  * StreamingAssets -> грузит ли игра внешние бандлы (путь для контент-модов);
  * resources.assets -> можно ли править ассеты побайтово (путь без Unity);
  * хеши и размеры  -> понять, какая у тебя сборка (1.3.0 / 1.5.1 / DVD).

Использование:
    python tools/bp_inspect.py "C:\\Program Files\\Bad Piggies"
    python tools/bp_inspect.py /mnt/c/Program\\ Files/Bad\\ Piggies --json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

UNITY_VERSION_RE = re.compile(rb"\b(20\d{2}|[45])\.\d{1,2}\.\d{1,2}[abfp]\d+\b")
MAX_READ = 200_000  # сколько байт заголовка смотрим


def sha256(path: Path, limit: int | None = None) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        remaining = limit
        while True:
            chunk = fh.read(1 << 20)
            if not chunk:
                break
            if remaining is not None:
                chunk = chunk[:remaining]
                remaining -= len(chunk)
            h.update(chunk)
            if remaining is not None and remaining <= 0:
                break
    return h.hexdigest()


def find_data_dir(root: Path) -> Path | None:
    """Папка <Игра>_Data — в ней лежит вся начинка Unity."""
    candidates = [p for p in root.iterdir() if p.is_dir() and p.name.lower().endswith("_data")]
    return candidates[0] if candidates else None


def find_unity_version(data_dir: Path) -> tuple[str | None, str | None]:
    """Версия Unity лежит в заголовке globalgamemanagers / mainData."""
    for name in ("globalgamemanagers", "mainData", "data.unity3d"):
        path = data_dir / name
        if not path.is_file():
            continue
        with open(path, "rb") as fh:
            head = fh.read(MAX_READ)
        match = UNITY_VERSION_RE.search(head)
        if match:
            return match.group().decode("ascii", "replace"), name
    return None, None


def collect(root: Path) -> dict:
    report: dict = {
        "root": str(root),
        "root_exists": root.is_dir(),
        "problems": [],
        "exe": None,
        "data_dir": None,
        "unity_version": None,
        "scripting": None,
        "managed_dlls": [],
        "streaming_assets": [],
        "big_assets": [],
        "resource_files": [],
        "level_files": [],
    }

    if not root.is_dir():
        report["problems"].append("папка не найдена — проверь путь")
        return report

    exes = sorted(root.glob("*.exe"))
    if exes:
        exe = exes[0]
        report["exe"] = {
            "name": exe.name,
            "size_mb": round(exe.stat().st_size / 1048576, 2),
            "sha256": sha256(exe),
        }
    else:
        report["problems"].append("в папке нет ни одного .exe")

    data_dir = find_data_dir(root)
    if not data_dir:
        report["problems"].append("нет папки *_Data — это не Unity-игра или не корень установки")
        return report
    report["data_dir"] = str(data_dir.name)

    version, source = find_unity_version(data_dir)
    report["unity_version"] = version
    report["unity_version_source"] = source
    if not version:
        report["problems"].append("версию Unity определить не удалось")

    # Mono или IL2CPP
    managed = data_dir / "Managed"
    if managed.is_dir():
        report["managed_dlls"] = sorted(p.name for p in managed.glob("*.dll"))
        report["scripting"] = "mono" if (managed / "Assembly-CSharp.dll").is_file() else "mono (нет Assembly-CSharp.dll)"
    if (root / "GameAssembly.dll").is_file() or (data_dir / "il2cpp_data").is_dir():
        report["scripting"] = "il2cpp"

    # внешние бандлы: то, что игра может грузить из StreamingAssets
    streaming = data_dir / "StreamingAssets"
    if streaming.is_dir():
        for f in sorted(streaming.rglob("*")):
            if f.is_file():
                report["streaming_assets"].append(
                    f"{f.relative_to(data_dir)}  {f.stat().st_size / 1024:.1f} КБ"
                )

    # главные файлы ассетов
    for f in sorted(data_dir.glob("*.assets")):
        report["resource_files"].append(
            {"name": f.name, "size_mb": round(f.stat().st_size / 1048576, 2),
             "sha256": sha256(f)}
        )
    for f in sorted(data_dir.glob("level*")):
        report["level_files"].append({"name": f.name, "size_mb": round(f.stat().st_size / 1048576, 2)})

    # самые большие файлы вообще — чтобы понять, где контент
    everything = [p for p in data_dir.rglob("*") if p.is_file()]
    everything.sort(key=lambda p: p.stat().st_size, reverse=True)
    for f in everything[:8]:
        report["big_assets"].append(
            f"{f.relative_to(data_dir)}  {f.stat().st_size / 1048576:.1f} МБ"
        )
    return report


def print_report(r: dict) -> None:
    print("=" * 68)
    print("ОТЧЁТ ПО УСТАНОВКЕ BAD PIGGIES")
    print("=" * 68)
    print(f"путь:            {r['root']}")

    if r["exe"]:
        print(f"exe:             {r['exe']['name']}  {r['exe']['size_mb']} МБ")
        print(f"  sha256:        {r['exe']['sha256']}")
    if r["data_dir"]:
        print(f"папка данных:    {r['data_dir']}")
    print(f"версия Unity:    {r['unity_version'] or 'не определена'}"
          f"  (из {r.get('unity_version_source') or '—'})")
    print(f"скриптинг:       {r['scripting'] or 'неизвестно'}")

    if r["managed_dlls"]:
        print(f"Managed DLL:     {len(r['managed_dlls'])} шт.")
        for name in r["managed_dlls"][:12]:
            print(f"    {name}")

    print(f"StreamingAssets: {len(r['streaming_assets'])} файлов")
    for line in r["streaming_assets"][:12]:
        print(f"    {line}")

    print(f"*.assets:        {len(r['resource_files'])} файлов")
    for f in r["resource_files"]:
        print(f"    {f['name']}  {f['size_mb']} МБ  {f['sha256'][:16]}…")

    if r["level_files"]:
        print(f"level*:          {len(r['level_files'])} файлов, "
              f"первые: {', '.join(x['name'] for x in r['level_files'][:6])}")

    if r["big_assets"]:
        print("самые большие:")
        for line in r["big_assets"]:
            print(f"    {line}")

    if r["problems"]:
        print("\nВНИМАНИЕ:")
        for p in r["problems"]:
            print(f"  - {p}")
    print("=" * 68)


def main() -> int:
    ap = argparse.ArgumentParser(description="Разведка установки Bad Piggies")
    ap.add_argument("path", type=Path, help="папка, где лежит BadPiggies.exe")
    ap.add_argument("--json", action="store_true", help="напечатать JSON вместо отчёта")
    args = ap.parse_args()

    report = collect(args.path)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_report(report)
    return 0 if not report["problems"] or report["root_exists"] else 1


if __name__ == "__main__":
    sys.exit(main())
