"""Офлайн-превью модели юнита: несколько ракурсов + кадры анимации.

Запуск: python3 tools/preview.py [имя_модели]
Результат: docs/preview_<имя>.png
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.meshlib import make_texture, render, tile  # noqa: E402


def main() -> int:
    name = sys.argv[1] if len(sys.argv) > 1 else "ballista"
    mod = importlib.import_module(f"models.{name}")
    tex = make_texture(256, seed=7)

    poses = [
        ("3/4 front", dict(elevation=6, traverse=18, recoil=0.0), 38, 20),
        ("side", dict(elevation=4, traverse=0, recoil=0.0), -90, 6),
        ("front", dict(elevation=4, traverse=0, recoil=0.0), 0, 8),
        ("top 3/4", dict(elevation=10, traverse=-25, recoil=0.0), 210, 42),
    ]

    images = []
    labels = []
    for label, pose, yaw, pitch in poses:
        pieces = mod.build(**pose)
        img = render(pieces, tex, size=(520, 400), yaw=yaw, pitch=pitch,
                     dist=9.5, fov=30, center=(0.2, 1.5, 0.0))
        images.append(img)
        labels.append(label)

    sheet = tile(images, labels)
    out = Path(__file__).resolve().parents[1] / "docs" / f"preview_{name}.png"
    sheet.save(out)
    print(f"превью: {out} ({sheet.width}x{sheet.height})")

    # кадры отдачи — проверка анимации
    frames = []
    for i, recoil in enumerate([0.0, 0.22, 0.40, 0.16]):
        pieces = mod.build(elevation=8, traverse=20, recoil=recoil)
        frames.append(render(pieces, tex, size=(340, 280), yaw=24, pitch=15,
                             dist=8.6, fov=31, center=(0.30, 1.30, 0.0)))
    anim = tile(frames, ["recoil 0", "recoil 1", "recoil 2", "return"])
    out2 = Path(__file__).resolve().parents[1] / "docs" / f"anim_{name}.png"
    anim.save(out2)
    print(f"анимация: {out2} ({anim.width}x{anim.height})")

    # крупный «герой»-кадр
    hero = render(mod.build(elevation=7, traverse=22, recoil=0.0), tex,
                  size=(900, 620), yaw=36, pitch=19, dist=8.8, fov=30,
                  center=(0.15, 1.45, 0.0), ss=3)
    out3 = Path(__file__).resolve().parents[1] / "docs" / f"hero_{name}.png"
    hero.save(out3)
    print(f"герой-кадр: {out3} ({hero.width}x{hero.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
