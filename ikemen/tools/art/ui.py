"""Экранные элементы, которые тоже рисуются кодом.

Пока это панель MOVELIST: спрайт 9000,5, который персонаж показывает
поверх боя по нажатию a+b+c. Шрифт берётся системный (DejaVu), при его
отсутствии используется встроенный минимальный шрифт Pillow.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .render import COLORS

CYAN = COLORS["cyan"]
CYAN_DIM = COLORS["cyan_dim"]
VOID = COLORS["void"]

PANEL_W = 320
PANEL_H = 200

# (название приёма, ввод) — порядок важен: строки идут сверху вниз.
MOVES: list[tuple[str, str]] = [
    ("LIGHT BLADE", "x"),
    ("HEAVY BLADE", "y"),
    ("LOW KICK", "a"),
    ("HIGH KICK", "b / c"),
    ("VOID LANCE", "QCF + x"),
    ("NULL COLLAPSE", "QCF + z"),
    ("GUARD", "hold B"),
    ("JUMP", "U"),
]

_FONT_DIRS = (
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/usr/share/fonts/dejavu"),
    Path("/usr/share/fonts/TTF"),
    Path("/Library/Fonts"),
    Path("C:/Windows/Fonts"),
)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """DejaVu, если он есть в системе, иначе встроенный шрифт Pillow."""
    names = ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf") if bold else ("DejaVuSans.ttf",)
    for directory in _FONT_DIRS:
        for name in names:
            path = directory / name
            if path.exists():
                try:
                    return ImageFont.truetype(str(path), size)
                except OSError:
                    continue
    return ImageFont.load_default()


def movelist_panel() -> Image.Image:
    """Панель MOVELIST 320x200 (под localcoord персонажа 320x240)."""
    img = Image.new("RGBA", (PANEL_W, PANEL_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Подложка: почти непрозрачный void с полосой сверху.
    d.rectangle([0, 0, PANEL_W - 1, PANEL_H - 1], fill=(6, 8, 14, 236))
    d.rectangle([0, 0, PANEL_W - 1, 17], fill=(10, 15, 24, 248))
    d.rectangle([0, 0, PANEL_W - 1, PANEL_H - 1], outline=(58, 244, 228, 150))
    d.rectangle([0, 0, PANEL_W - 1, 17], outline=(58, 244, 228, 90))
    # Уголки.
    for x, y, dx, dy in ((0, 0, 1, 1), (PANEL_W - 8, 0, -1, 1), (0, PANEL_H - 8, 1, -1),
                         (PANEL_W - 8, PANEL_H - 8, -1, -1)):
        d.line([(x, y), (x + 7 * dx, y)], fill=CYAN)
        d.line([(x, y), (x, y + 7 * dy)], fill=CYAN)

    title_font = _font(12, bold=True)
    name_font = _font(11, bold=True)
    cmd_font = _font(11)

    d.text((9, 3), "VANTA", font=title_font, fill=CYAN)
    d.text((62, 4), "/ MOVE LIST", font=name_font, fill=(150, 170, 190))

    top = 26
    row_h = 20
    for index, (name, command) in enumerate(MOVES):
        y = top + index * row_h
        if index % 2 == 0:
            d.rectangle([6, y - 2, PANEL_W - 7, y + 14], fill=(16, 22, 34, 150))
        d.rectangle([6, y - 2, 8, y + 14], fill=CYAN_DIM)
        d.text((14, y), name, font=name_font, fill=(226, 236, 246))
        width = d.textlength(command, font=cmd_font)
        d.text((PANEL_W - 14 - width, y), command, font=cmd_font, fill=CYAN)

    footer_font = _font(9)
    footer = "a+b+c hides this panel"
    width = d.textlength(footer, font=footer_font)
    d.text(((PANEL_W - width) / 2, PANEL_H - 15), footer, font=footer_font,
           fill=(96, 116, 138))
    return img


def movelist_text() -> str:
    """Текст для [Files] movelist.

    Формат движка (external/script/menu.lua, f_commandlistParse):
      * строки разделяются \n;
      * колонки — символом табуляции (второй столбец выравнивается мотивом);
      * токены кнопок (x, y, a, b, c, D, U...) мотив заменяет на глифы;
      * строки с ';' не комментируются, поэтому служебных комментариев нет.
    """
    rows: list[tuple[str, str]] = [
        ("NORMALS", ""),
        ("LIGHT BLADE", "x"),
        ("HEAVY BLADE", "y"),
        ("LOW KICK", "a"),
        ("HIGH KICK", "b / c"),
        ("", ""),
        ("SPECIALS", ""),
        ("VOID LANCE", "QCF + x"),
        ("NULL COLLAPSE", "QCF + z"),
        ("  needs 1000 power", ""),
        ("", ""),
        ("MOVEMENT", ""),
        ("GUARD", "hold B"),
        ("JUMP", "U"),
        ("", ""),
        ("IN BATTLE", "a+b+c shows the panel"),
    ]
    lines = ["	".join(part for part in row).rstrip() for row in rows]
    return "\n".join(lines) + "\n"
