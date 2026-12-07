"""Запись спрайтов в формате, который понимает Cortex Command.

CC рисует 8-битными индексированными PNG: пиксели — индексы палитры
`Data/Base.rte/palette.bmp`, и индекс 0 (маджента 255,0,255) означает
прозрачность. Если отдать движку RGBA-картинку, он конвертирует её
в текущую палитру «на глаз»: прозрачный фон станет чёрным, а цвета уедут.

Поэтому все спрайты мода проходят через `save_cc()`.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
_PALETTE_JSON = ROOT / "tools" / "cc_palette.json"
TRANSPARENT_INDEX = 0
ALPHA_CUTOFF = 128


def load_palette() -> list[tuple[int, int, int]]:
    data = json.loads(_PALETTE_JSON.read_text(encoding="utf-8"))
    return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in data["colors"]]


PALETTE = load_palette()


def _palette_image() -> Image.Image:
    pal = Image.new("P", (1, 1))
    flat: list[int] = []
    for r, g, b in PALETTE[:256]:
        flat += [r, g, b]
    flat += [0] * (768 - len(flat))
    pal.putpalette(flat)
    return pal


_PAL_IMG = _palette_image()


def to_cc_indexed(img: Image.Image) -> Image.Image:
    """RGBA/RGB -> 8-битный индексированный кадр в палитре CC."""
    rgba = img.convert("RGBA")
    alpha = rgba.getchannel("A")
    indexed = rgba.convert("RGB").quantize(palette=_PAL_IMG, dither=Image.Dither.NONE)
    indexed = indexed.convert("P")
    indexed.putpalette(_PAL_IMG.getpalette()[:768])
    # всё, что было прозрачным, — индекс 0 (маджента)
    mask = alpha.point(lambda a: 255 if a < ALPHA_CUTOFF else 0)
    indexed.paste(TRANSPARENT_INDEX, mask=mask)
    return indexed


def save_cc(img: Image.Image, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    to_cc_indexed(img).save(path, optimize=True)
    return path


def load_cc(path: Path) -> Image.Image:
    """Прочитать спрайт CC обратно в RGBA (индекс 0 -> прозрачность)."""
    img = Image.open(path)
    if img.mode != "P":
        return img.convert("RGBA")
    rgba = img.convert("RGBA")
    idx = np.asarray(img)
    alpha = np.where(idx == TRANSPARENT_INDEX, 0, 255).astype("uint8")
    rgba.putalpha(Image.fromarray(alpha, mode="L"))
    return rgba
