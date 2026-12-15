from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, math, shutil, sys
sys.path.insert(0, "/tmp/g2")
from gen_enemies import crab, save, new, OUTL, STEEL, STEEL_D, RED, RED_D, CYAN, YELLOW

D = "/tmp/g2/mod/data"

# ---------- icons (32x32 portraits) ----------
def icon_volt():
    im = Image.open(f"{D}/chars/volt/idle1.png").convert("RGBA")
    # crop head region
    box = im.getbbox()
    head = im.crop((34, 22, 94, 82)).resize((32,32), Image.LANCZOS)
    bg = Image.new("RGBA", (32,32), (18, 22, 40, 255))
    for y in range(32):
        for x in range(32):
            if (x//4 + y//4) % 2 == 0:
                bg.putpixel((x,y), (26, 32, 56, 255))
    bg.alpha_composite(head)
    return bg
icon_volt().resize((32,32), Image.LANCZOS).save(f"{D}/chars/volt/icon.png")

def icon_from(path, box, out):
    im = Image.open(path).convert("RGBA")
    head = im.crop(box).resize((32,32), Image.LANCZOS)
    bg = Image.new("RGBA", (32,32), (18, 22, 40, 255))
    for y in range(32):
        for x in range(32):
            if (x//4 + y//4) % 2 == 0:
                bg.putpixel((x,y), (26, 32, 56, 255))
    bg.alpha_composite(head)
    bg.save(out)
icon_from(f"{D}/chars/buzz/idle1.png", (30, 16, 82, 68), f"{D}/chars/buzz/icon.png")
icon_from(f"{D}/chars/crab/idle1.png", (26, 30, 78, 82), f"{D}/chars/crab/icon.png")
icon_from(f"{D}/chars/crab/idle1.png", (26, 30, 78, 82), f"{D}/chars/king/icon.png") if os.path.isdir(f"{D}/chars/king") else None

# ---------- boss crab (recolored, bigger presence) ----------
KING_SHELL, KING_D = (128, 84, 214, 255), (78, 40, 150, 255)
import gen_enemies
gen_enemies.RED = KING_SHELL
gen_enemies.RED_D = KING_D
gen_enemies.STEEL = (176, 176, 196, 255)
gen_enemies.STEEL_D = (104, 104, 128, 255)
gen_enemies.STEEL_L = (226, 226, 240, 255)
gen_enemies.YELLOW = (255, 214, 84, 255)
out = f"{D}/chars/king"; os.makedirs(out, exist_ok=True)
import importlib
importlib.reload(gen_enemies)
gen_enemies.RED = KING_SHELL; gen_enemies.RED_D = KING_D
gen_enemies.STEEL = (176,176,196,255); gen_enemies.STEEL_D=(104,104,128,255); gen_enemies.STEEL_L=(226,226,240,255)
frames = {"idle1": dict(), "idle2": dict(bob=1),
          "walk1": dict(step=1), "walk2": dict(step=-1, bob=1),
          "walk3": dict(step=1, claw=1), "walk4": dict(step=-1, claw=1, bob=1),
          "atk1": dict(claw=1), "atk2": dict(claw=2, bob=-1),
          "pain": dict(bob=2, claw=1), "fall1": dict(bob=4, claw=1), "fall2": dict(bob=7, claw=1),
          "rise1": dict(bob=3), "rise2": dict(bob=1),
          "death1": dict(bob=6, claw=2), "death2": dict(bob=9, claw=2), "death3": dict(bob=11, claw=2)}
for f, pr in frames.items():
    gen_enemies.save(gen_enemies.crab(pr), f"{out}/{f}.png")
icon_from(f"{out}/idle1.png", (26, 30, 78, 82), f"{out}/icon.png")

# ---------- shout bubble: GOTTA GO FAST! ----------
os.makedirs(f"{D}/chars/shout", exist_ok=True)
W2, H2 = 208, 64
font = ImageFont.load_default(size=13)
for i in range(3):
    im = Image.new("RGBA", (W2*2, H2*2), (0,0,0,0))
    d = ImageDraw.Draw(im)
    col = (255, 255, 255, 255) if i < 2 else (255, 246, 176, 255)
    d.rounded_rectangle([4, 4, W2-6, H2-18], radius=12, fill=col, outline=(28, 20, 60, 255), width=3)
    d.polygon([(36, H2-20), (54, H2-20), (30, H2-4)], fill=col, outline=(28, 20, 60, 255))
    d.polygon([(38, H2-20), (52, H2-20), (34, H2-7)], fill=col)
    txt = "GOTTA GO FAST!"
    f = ImageFont.load_default(size=22)
    tw = d.textlength(txt, font=f)
    d.text(((W2-tw)/2, 12), txt, font=f, fill=(24, 18, 56, 255))
    # Sprites are drawn facing right and the engine mirrors them for a
    # left-facing entity, so store the bubble pre-mirrored: otherwise the text
    # and the tail come out flipped in game.
    im.resize((W2, H2), Image.LANCZOS).transpose(Image.FLIP_LEFT_RIGHT).save(
        f"{D}/chars/shout/shout{i+1}.png")

# ---------- dusk panels for boss stage ----------
for i, src in enumerate(["p1", "p3", "p6", "p2"]):
    im = Image.open(f"{D}/bgs/{src}.png").convert("RGB")
    px = im.load()
    for y in range(im.height):
        t = y / im.height
        for x in range(im.width):
            r, g, b = px[x, y]
            px[x, y] = (int(r*0.55 + 90*t), int(g*0.45 + 40*t), int(b*0.6 + 70*(1-t)))
    im.save(f"{D}/bgs/d{i+1}.png")

print("extra ok", len(os.listdir(f"{D}/chars/king")), "king frames")
