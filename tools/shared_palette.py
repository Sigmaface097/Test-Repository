"""Rebuild every character sprite on ONE shared 256-colour palette.

OpenBOR keeps 8-bit sprites in a palette table; a sprite whose palette is not
the same as its neighbours can end up drawn with a foreign palette, which shows
up as rainbow noise/halftone on the sprite.  The engine convention is: all
sprites of the game share a single palette, with index 0 reserved as the
transparent colour key.

Usage:
    python tools/shared_palette.py <data_dir>

It rewrites every PNG under <data_dir>/chars in place (index 0 = transparent).
"""
import glob
import os
import sys

from PIL import Image

KEY = (0, 0, 0)
COLORS = 255          # 255 colours + the transparent key


def collect(data_dir):
    """Histogram of every opaque colour used by the character sprites."""
    hist = {}
    for path in glob.glob(os.path.join(data_dir, "chars", "**", "*.png"), recursive=True):
        im = Image.open(path).convert("RGBA")
        for r, g, b, a in im.getdata():
            if a < 128:
                continue
            k = (r & 0xF8, g & 0xF8, b & 0xF8)      # 5-bit buckets, keeps the set small
            hist[k] = hist.get(k, 0) + 1
    return hist


def build_palette(hist):
    """Pick the most used colours, then pad with evenly spread buckets."""
    ranked = sorted(hist.items(), key=lambda kv: -kv[1])
    chosen = [c for c, _ in ranked[:COLORS]]
    if len(chosen) < COLORS:                        # fill the ramp with greys/primaries
        for v in range(0, 256, 8):
            for c in ((v, v, v), (v, 0, 0), (0, v, 0), (0, 0, v)):
                if len(chosen) >= COLORS:
                    break
                if c not in chosen:
                    chosen.append(c)
    return chosen[:COLORS]


def quantize_one(path, pal_img, lut):
    im = Image.open(path).convert("RGBA")
    rgb = im.convert("RGB")
    # nearest entry of the shared palette for every pixel
    q = rgb.quantize(palette=pal_img, dither=Image.NONE)
    src = list(q.getdata())
    alpha = im.getchannel("A")
    a = list(alpha.getdata())
    out = Image.new("P", im.size, 0)
    out.putpalette(lut)
    out.putdata([(src[i] + 1) if a[i] >= 128 else 0 for i in range(len(src))])
    out.save(path, transparency=0, optimize=False)


def main():
    data_dir = sys.argv[1] if len(sys.argv) > 1 else "data"
    hist = collect(data_dir)
    colors = build_palette(hist)
    lut = list(KEY) + [c for col in colors for c in col]
    lut += [0] * (768 - len(lut))
    pal_img = Image.new("P", (len(colors), 1))
    pal_img.putpalette([c for col in colors for c in col] + [0] * (768 - 3 * len(colors)))

    paths = sorted(glob.glob(os.path.join(data_dir, "chars", "**", "*.png"), recursive=True))
    for p in paths:
        quantize_one(p, pal_img, lut)
    print("shared palette: %d colours, %d sprites rewritten" % (len(colors), len(paths)))


if __name__ == "__main__":
    main()
