from PIL import Image, ImageDraw, ImageFilter
import os, math, random

W, H = 320, 240
OUT = "/tmp/g2/mod/data/bgs"
os.makedirs(OUT, exist_ok=True)

SKY_TOP = (86, 190, 246)
SKY_BOT = (176, 232, 250)
HILL_F  = (72, 196, 78)
HILL_FD = (44, 150, 56)
HILL_B  = (120, 214, 126)
HILL_BD = (88, 186, 104)
DIRT    = (196, 148, 88)
DIRT_D  = (160, 112, 60)
GRASS   = (86, 210, 92)
SUN     = (255, 244, 176)
CLOUD   = (255, 255, 255)
WATER   = (96, 208, 246)
WATER_D = (52, 160, 214)

def sky(d, top=SKY_TOP, bot=SKY_BOT):
    for y in range(0, 176):
        t = y/176
        c = tuple(int(top[i] + (bot[i]-top[i])*t) for i in range(3))
        d.line([(0,y),(W,y)], fill=c)

def cloud(d, x, y, s=1.0):
    for (dx, dy, r) in ((-18,4,12), (0,-4,16), (18,3,13), (34,6,10)):
        d.ellipse([x+dx*s-r*s, y+dy*s-r*s*0.8, x+dx*s+r*s, y+dy*s+r*s*0.8], fill=CLOUD)

def hills(d, base_y, col, col_d, amp=26, seed=0, step=40):
    random.seed(seed)
    pts = []
    x = -20
    while x < W + 40:
        pts.append((x, base_y - abs(math.sin(x/90.0 + seed)) * amp))
        x += step
    pts += [(W+40, H), (-20, H)]
    d.polygon(pts, fill=col)
    # shading band
    d.line([(p[0], p[1]+10) for p in pts[:-2]], fill=col_d, width=8)

def checker(d, y0, y1, c1, c2, cell=16, offset=0):
    for row, y in enumerate(range(y0, y1, cell)):
        for col, x in enumerate(range(-cell, W+cell, cell)):
            c = c1 if (row + col + offset) % 2 == 0 else c2
            d.rectangle([x, y, x+cell-1, y+cell-1], fill=c)

def palm(d, x, y, h=70, flip=False):
    s = -1 if flip else 1
    # trunk with segments
    for i in range(0, h, 5):
        w = 7 - int(i * 0.04)
        d.rectangle([x - w//2 - int(i*0.06*s), y - i - 5, x + w//2 - int(i*0.06*s), y - i], fill=(126, 88, 50))
        d.rectangle([x - w//2 - int(i*0.06*s), y - i - 2, x - w//2 + 2 - int(i*0.06*s), y - i], fill=(162, 118, 70))
    tx = x - int(h*0.06*s); ty = y - h
    # fronds
    for a_deg in (-160, -120, -85, -50, -20, 200):
        a = math.radians(a_deg)
        ex = tx + math.cos(a) * 30; ey = ty + math.sin(a) * 20 + 10
        mx = tx + math.cos(a) * 16; my = ty + math.sin(a) * 8 - 5
        d.line([(tx, ty), (mx, my), (ex, ey)], fill=(44, 150, 62), width=6, joint="curve")
        d.line([(tx, ty), (mx, my), (ex, ey)], fill=(72, 194, 80), width=3, joint="curve")
    # coconuts
    for dx in (-4, 4):
        d.ellipse([tx+dx-3, ty+2, tx+dx+3, ty+8], fill=(120, 78, 40))

def flowers(d, y, seed=0):
    random.seed(seed)
    for i in range(9):
        x = random.randint(6, W-8); yy = y + random.randint(-4, 5)
        col = random.choice([(255, 120, 150), (255, 220, 90), (255, 255, 255)])
        d.ellipse([x-2, yy-2, x+2, yy+2], fill=col)

def waterfall(d, x, y0, y1, w=34):
    d.rectangle([x, y0, x+w, y1], fill=WATER)
    d.rectangle([x+4, y0, x+9, y1], fill=(200, 244, 255))
    d.rectangle([x+w-10, y0, x+w-4, y1], fill=WATER_D)
    d.ellipse([x-6, y1-8, x+w+6, y1+6], fill=WATER)

def panel(idx):
    img = Image.new("RGB", (W,H), SKY_TOP); d = ImageDraw.Draw(img)
    sky(d)
    d.ellipse([250, 18, 296, 64], fill=SUN)
    cloud(d, 60 + idx*6 % 40, 40, 1.0)
    cloud(d, 210, 66, 0.8)
    hills(d, 150, HILL_B, HILL_BD, amp=18, seed=idx)
    hills(d, 168, HILL_F, HILL_FD, amp=24, seed=idx+2)
    # ground
    d.rectangle([0, 172, W, 182], fill=GRASS)
    checker(d, 182, H, DIRT, DIRT_D, cell=16, offset=idx % 2)
    flowers(d, 176, seed=idx)
    if idx in (1, 4):
        waterfall(d, 40 + idx*30, 120, 182)
    if idx in (0, 2, 5):
        palm(d, 260 - idx*10, 176, 64, flip=(idx % 2 == 0))
    if idx == 3:
        # floating platform
        d.rounded_rectangle([120, 120, 200, 134], radius=6, fill=(198, 152, 96))
        d.rounded_rectangle([120, 120, 200, 126], radius=5, fill=GRASS)
    return img

for i in range(6):
    panel(i).save(f"{OUT}/p{i+1}.png")

# ---------- menu screens ----------
def base_menu(dim=0.0, art=None):
    im = panel(0).resize((W,H))
    if art is not None:
        im = art
    if dim:
        ov = Image.new("RGB", (W,H), (8, 18, 46))
        im = Image.blend(im, ov, dim)
    return im

def F(sz):
    from PIL import ImageFont
    return ImageFont.load_default(size=sz)

def center(d, text, y, size, fill, shadow=(10,20,50)):
    f = F(size); w = d.textlength(text, font=f)
    d.text(((W-w)/2+2, y+2), text, font=f, fill=shadow)
    d.text(((W-w)/2, y), text, font=f, fill=fill)

# logo / studio splash
im = Image.new("RGB", (W,H), (10, 14, 34)); d = ImageDraw.Draw(im)
for i in range(60):
    y = 20 + i*3
    d.line([(0,y),(W,y)], fill=(12+int(i*0.5), 18+int(i*0.6), 48+int(i*0.8)))
d.ellipse([130, 60, 190, 120], outline=(120, 200, 255), width=4)
d.ellipse([146, 76, 174, 104], fill=(60, 150, 230))
d.polygon([(150, 96), (188, 74), (176, 104)], fill=(255, 210, 90))
center(d, "ARENA PIXEL WORKS", 150, 17, (238, 244, 255))
center(d, "presents", 174, 12, (140, 170, 220))
im.save(f"{OUT}/logo.png")

# title
im = base_menu(0.35)
d = ImageDraw.Draw(im)
bolt = [(34,34),(78,34),(58,74),(86,74),(42,128),(58,82),(32,82)]
d.polygon([(x+3,y+3) for x,y in bolt], fill=(20, 40, 90))
d.polygon(bolt, fill=(255, 216, 74))
d.polygon([(40,40),(72,40),(55,74),(80,74),(48,118),(60,82),(38,82)], fill=(255, 250, 200))
d.text((100, 28), "VOLT", font=F(46), fill=(255,255,255))
d.text((102, 30), "VOLT", font=F(46), fill=(12, 30, 70))
d.text((100, 28), "VOLT", font=F(46), fill=(255,255,255))
d.rectangle([102, 86, 250, 90], fill=(255, 216, 74))
center(d, "S P E E D   Z O N E", 100, 16, (255, 236, 150))
d.rectangle([0, 152, W, 158], fill=(20, 60, 120))
center(d, "PRESS  ENTER", 180, 16, (255, 255, 255))
center(d, "ARROWS move   A punch   S jump   A,A combo   D dash", 208, 9, (222, 236, 252))
im.save(f"{OUT}/title.png")

# menu bg
im = base_menu(0.62)
d = ImageDraw.Draw(im)
d.rectangle([36, 26, W-36, 214], fill=(12, 26, 62))
d.rectangle([40, 30, W-40, 210], outline=(90, 170, 240), width=2)
center(d, "VOLT  -  SPEED ZONE", 40, 15, (255, 236, 150))
im.save(f"{OUT}/titleb.png")

for name, label in (("loading", "LOADING"), ("loading2", "LOADING")):
    im = base_menu(0.75)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 90, W, 150], fill=(10, 22, 54))
    center(d, label, 104, 20, (240, 246, 255))
    d.rectangle([56, 136, 264, 146], fill=(30, 50, 96))
    d.rectangle([56, 136, 200, 146], fill=(90, 210, 250))
    im.save(f"{OUT}/{name}.png")

im = base_menu(0.85); d = ImageDraw.Draw(im)
center(d, "HIGH SCORE", 24, 20, (255, 230, 120))
for i,(rank, sc) in enumerate((("1ST","0128500"),("2ND","0084200"),("3RD","0051300"))):
    center(d, f"{rank}   {sc}", 80+i*30, 15, (238, 244, 255))
im.save(f"{OUT}/hiscore.png")

im = base_menu(0.8); d = ImageDraw.Draw(im)
center(d, "ZONE CLEAR", 62, 26, (255, 236, 130))
center(d, "SPEED ZONE  -  ACT 1", 112, 13, (226, 238, 255))
im.save(f"{OUT}/complete.png")

im = base_menu(0.82); d = ImageDraw.Draw(im)
center(d, "SELECT HERO", 34, 18, (240, 246, 255))
im.save(f"{OUT}/select.png")

im = base_menu(0.9); d = ImageDraw.Draw(im)
center(d, "NEW RECORD", 100, 22, (255, 236, 150))
im.save(f"{OUT}/unlockbg.png")

# favicon-ish icon for chars handled elsewhere
print("panels + menus:", sorted(os.listdir(OUT)))
