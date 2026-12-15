from PIL import Image
import sys, os, glob

# Font must stay true-colour (RGB). The engine draws text with the PIXEL_32
# path and a paletted font ends up with a NULL palette -> SIGSEGV inside
# putsprite_x8p32() the first time a letter is drawn.
NO_CONVERT = ("sprites/font.png",)

def convert(path):
    if path.replace("\\", "/").endswith(NO_CONVERT):
        return "kept"
    im = Image.open(path)
    if im.mode == "P" and im.info.get("transparency") == 0:
        return "kept"
    rgba = im.convert("RGBA")
    alpha = rgba.getchannel("A")
    rgb = rgba.convert("RGB")
    q = rgb.quantize(colors=255, method=Image.FASTOCTREE, dither=Image.NONE)
    pal = q.getpalette()[:255*3]
    while len(pal) < 765: pal.append(0)
    newpal = [0,0,0] + pal[:765]
    newpal = newpal[:768] + [0]*(768-len(newpal))
    q2 = q.point(lambda v: v + 1)
    q2.putpalette(newpal)
    mask = alpha.point(lambda a: 255 if a < 128 else 0)
    q2.paste(0, mask=mask)
    q2.save(path, transparency=0, optimize=False)
    return "converted"

if __name__ == "__main__":
    targets = sys.argv[1:] or [glob.glob("/tmp/g2/mod/data/**/*.png", recursive=True)]
    files = []
    for t in targets:
        files += [t] if isinstance(t, str) else t
    counts = {}
    for f in files:
        r = convert(f)
        counts[r] = counts.get(r, 0) + 1
    print(counts, "total", len(files))
