"""Engine service sprites (data/sprites/*).

These four families are loaded by OpenBOR itself, not by a model file, and each
one has a strict format requirement:

* font.png       - truecolour RGB, white glyphs on black. The text renderer runs
                   on the PIXEL_32 path, where an indexed sprite has no palette
                   and the engine dies with SIGSEGV inside putsprite_x8p32().
* arrow.png      - the "go" arrow. Indexed 8-bit; the *whole* background must be
  arrowl.png      palette index 0, because that is the colour key. Leaving the
                   background on some other index paints a solid box behind the
                   arrow (it used to be a magenta rectangle).
* shadow1..6.png - ground shadows. Indexed 8-bit, index 0 = transparent, a dark
                   ellipse for the rest. A sprite that is 100% non-zero indices
                   is drawn as a solid block instead of a shadow.

Run with no arguments to regenerate everything into data/sprites/.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "data/sprites"

KEY = (0, 0, 0)          # palette index 0 -> transparent
ARROW_FILL = (254, 197, 60)
ARROW_EDGE = (119, 58, 8)
SHADOW = (26, 22, 32)


def ensure_dir():
    os.makedirs(os.path.join(OUT, "sprites"), exist_ok=True)


def save_indexed(im, path, extra_colors):
    """Quantise a flat RGB drawing to <=255 colours and give it index 0 = key."""
    cols = []
    for c in extra_colors + list(im.getdata()):
        if c == KEY:          # index 0 is reserved for the colour key
            continue
        if c not in cols:
            cols.append(c)
    cols = cols[:255]
    pal = list(KEY)
    idx = {}
    for i, c in enumerate(cols, start=1):
        pal += list(c)
        idx[c] = i
    pal += [0] * (768 - len(pal))
    out = im.copy().convert("RGB").point(lambda v: v)
    out = Image.new("P", im.size, 0)
    out.putpalette(pal)
    out.putdata([idx.get(c, 0) for c in im.convert("RGB").getdata()])
    out.save(path, transparency=0, optimize=False)


def make_arrow(path, flip=False):
    """48x32 go-arrow, transparent background (palette index 0)."""
    W, H = 48, 32
    im = Image.new("RGB", (W, H), KEY)
    d = ImageDraw.Draw(im)
    shaft = [(6, 13), (28, 13), (28, 5)]
    d.polygon([(5, 12), (29, 12), (29, 4), (43, 16), (29, 28), (29, 20), (5, 20)],
              fill=ARROW_EDGE)
    d.polygon([(7, 14), (28, 14), (28, 7), (40, 16), (28, 25), (28, 18), (7, 18)],
              fill=ARROW_FILL)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    save_indexed(im, path, [ARROW_FILL, ARROW_EDGE])


def make_shadow(path, w, h):
    im = Image.new("RGB", (w, h), KEY)
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, w - 1, h - 1], fill=SHADOW)
    save_indexed(im, path, [SHADOW])


def make_font(path):
    """160x192 RGB atlas: 16x16 cells of 10x12, ASCII 0..255, white on black."""
    cols, rows, cw, ch = 16, 16, 10, 12
    im = Image.new("RGB", (cols * cw, rows * ch), (0, 0, 0))
    try:
        f = ImageFont.load_default(size=32)
    except TypeError:                      # Pillow < 10.1 has no size argument
        f = ImageFont.load_default()
    for code in range(256):
        cx, cy = (code % cols) * cw, (code // cols) * ch
        glyph = Image.new("L", (cw * 4, ch * 4), 0)
        d = ImageDraw.Draw(glyph)
        d.text((0, 0), chr(code), font=f, fill=255)
        bbox = glyph.getbbox()
        if bbox:
            glyph = glyph.crop(bbox)
            if glyph.width > cw * 4 or glyph.height > ch * 4:
                glyph = glyph.resize((cw * 4, ch * 4))
            cell = Image.new("L", (cw * 4, ch * 4), 0)
            cell.paste(glyph, (0, (ch * 4 - glyph.height) // 2))
            glyph = cell.resize((cw, ch), Image.LANCZOS)
        else:
            glyph = Image.new("L", (cw, ch), 0)
        cell_rgb = Image.new("RGB", (cw, ch), (0, 0, 0))
        cell_rgb.paste(Image.new("RGB", (cw, ch), (255, 255, 255)),
                       mask= glyph.point(lambda v: 255 if v > 96 else 0))
        im.paste(cell_rgb, (cx, cy))
    im.save(path)          # stays truecolour on purpose


def main():
    ensure_dir()
    make_font(os.path.join(OUT, "font.png"))
    make_arrow(os.path.join(OUT, "arrow.png"))
    make_arrow(os.path.join(OUT, "arrowl.png"), flip=True)
    for i, (w, h) in enumerate([(18, 6), (28, 10), (38, 12),
                                (48, 16), (58, 18), (68, 22)], start=1):
        make_shadow(os.path.join(OUT, "shadow%d.png" % i), w, h)
    print("wrote font/arrow/arrowl/shadow1..6 into", OUT)


if __name__ == "__main__":
    main()
