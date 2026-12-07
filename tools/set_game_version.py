"""Сменить версию игры, под которую собран мод, и пересобрать Index.ini.

CCCP отказывается грузить мод (и падает), если в Index.ini нет
SupportedGameVersion или если не совпадает major/minor.

    python3 tools/set_game_version.py 6.2     # стабильный CCCP v6.2.x
    python3 tools/set_game_version.py 7.0     # ночные сборки (development)

Версию видно в главном меню игры (внизу) и в первой строке Log.txt.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "tools" / "mod_config.json"
SEMVER = re.compile(r"^\d+\.\d+(\.\d+)?$")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    if not argv:
        print(f"сейчас в моде: SupportedGameVersion = {cfg['supported_game_version']}")
        print("укажи версию: python3 tools/set_game_version.py 6.2")
        return 0
    ver = argv[0].strip()
    if not SEMVER.match(ver):
        print(f"«{ver}» не похоже на версию. Нужен формат 6.2.2 или 7.0.0")
        return 2
    parts = ver.split(".")
    if len(parts) == 2:
        # движок разбирает только major.minor.patch — «6.2» он отвергает
        ver += ".0"
        print(f"дописал патч: {ver} (CCCP требует три числа)")
    cfg["supported_game_version"] = ver
    CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"SupportedGameVersion = {ver}")
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_mod.py")], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
