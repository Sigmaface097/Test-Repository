from PIL import Image, ImageDraw
import os, math

S = 4
OW, OH = 104, 104

def new(w=OW, h=OH): return Image.new("RGBA", (w*S, h*S), (0,0,0,0))
def save(img, path, w=OW, h=OH):
    img.resize((w,h), Image.LANCZOS).save(path)

STEEL  = (108, 116, 134, 255)
STEEL_D= (62, 68, 84, 255)
STEEL_L= (158, 168, 186, 255)
YELLOW = (250, 196, 44, 255)
YEL_D  = (196, 138, 16, 255)
CYAN   = (60, 232, 240, 255)
CYAN_D = (18, 138, 158, 255)
RED    = (226, 62, 52, 255)
RED_D  = (150, 30, 26, 255)
OUTL   = (18, 18, 28, 255)
BLACK  = (18, 18, 24, 255)
WHITE  = (245, 250, 255, 255)
GOLD   = (255, 206, 62, 255)
GOLD_D = (198, 140, 24, 255)

def blob(d, box, fill, shade=None, ol=OUTL, ow=1.2):
    x0,y0,x1,y1 = box
    d.ellipse([(x0-ow)*S,(y0-ow)*S,(x1+ow)*S,(y1+ow)*S], fill=ol)
    d.ellipse([x0*S,y0*S,x1*S,y1*S], fill=fill)
    if shade:
        d.ellipse([(x0+2)*S,(y0+3)*S,(x1+1)*S,(y1+1)*S], fill=shade)
        d.ellipse([x0*S,y0*S,(x1-3)*S,(y1-4)*S], fill=fill)

def box(d, b, x0,y0,x1,y1, fill, ol=OUTL, ow=1.2, r=0):
    if r:
        d.rounded_rectangle([(x0-ow)*S,(y0-ow)*S,(x1+ow)*S,(y1+ow)*S], radius=(r+ow)*S, fill=ol)
        d.rounded_rectangle([x0*S,y0*S,x1*S,y1*S], radius=r*S, fill=fill)
    else:
        d.rectangle([(x0-ow)*S,(y0-ow)*S,(x1+ow)*S,(y1+ow)*S], fill=ol)
        d.rectangle([x0*S,y0*S,x1*S,y1*S], fill=fill)

def lin(d, p1, p2, w, fill, ol=OUTL, ow=1.6):
    d.line([p1[0]*S,p1[1]*S,p2[0]*S,p2[1]*S], fill=ol, width=int((w+ow)*S))
    for p in (p1,p2):
        d.ellipse([(p[0]-w/2-ow/2)*S,(p[1]-w/2-ow/2)*S,(p[0]+w/2+ow/2)*S,(p[1]+w/2+ow/2)*S], fill=ol)
    d.line([p1[0]*S,p1[1]*S,p2[0]*S,p2[1]*S], fill=fill, width=int(w*S))
    for p in (p1,p2):
        d.ellipse([(p[0]-w/2)*S,(p[1]-w/2)*S,(p[0]+w/2)*S,(p[1]+w/2)*S], fill=fill)

def poly(d, pts, fill, ol=OUTL, shrink=0.9):
    d.polygon([(x*S,y*S) for x,y in pts], fill=ol)
    cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
    d.polygon([((cx+(x-cx)*shrink)*S,(cy+(y-cy)*shrink)*S) for x,y in pts], fill=fill)

# ---------------- BUZZ : hover wasp bot ----------------
def buzz(p):
    img = new(); d = ImageDraw.Draw(img)
    b = p.get("bob", 0); wing = p.get("wing", 0)
    cx, cy = 52, 48 + b
    # wings
    for side in (-1, 1):
        wy = cy - 16 + wing*4
        poly(d, [(cx+side*4, wy), (cx+side*30, wy-10+wing*6), (cx+side*26, wy+8)], (150, 232, 245, 210), shrink=0.95)
        poly(d, [(cx+side*4, wy+4), (cx+side*22, wy+2+wing*4), (cx+side*20, wy+12)], (210, 246, 252, 170), shrink=0.95)
    # thruster flame
    poly(d, [(cx-8, cy+26), (cx, cy+38+b), (cx+8, cy+26)], (255, 170, 50, 255))
    poly(d, [(cx-4, cy+27), (cx, cy+34+b), (cx+4, cy+27)], (255, 232, 150, 255))
    # body
    blob(d, (cx-20, cy-16, cx+20, cy+24), YELLOW, shade=YEL_D)
    for i, yy in enumerate((cy-4, cy+6, cy+16)):
        d.rectangle([(cx-19+i)*S, yy*S, (cx+19-i)*S, (yy+5)*S], fill=BLACK)
    # head
    blob(d, (cx-14, cy-26, cx+14, cy-6), STEEL, shade=STEEL_D)
    # visor
    blob(d, (cx-10, cy-22, cx+10, cy-13), CYAN, shade=CYAN_D, ow=0.8)
    d.ellipse([(cx-6)*S,(cy-20)*S,(cx-2)*S,(cy-16)*S], fill=WHITE)
    # antennae
    lin(d, (cx-8, cy-25), (cx-14, cy-36), 2, STEEL_L)
    lin(d, (cx+8, cy-25), (cx+14, cy-36), 2, STEEL_L)
    d.ellipse([(cx-16)*S,(cy-38)*S,(cx-12)*S,(cy-34)*S], fill=RED)
    d.ellipse([(cx+12)*S,(cy-38)*S,(cx+16)*S,(cy-34)*S], fill=RED)
    # side legs
    for side in (-1, 1):
        lin(d, (cx+side*18, cy+2), (cx+side*28, cy+10), 3, STEEL_D)
        lin(d, (cx+side*18, cy+12), (cx+side*27, cy+18), 3, STEEL_D)
    # stinger
    poly(d, [(cx-5, cy+24), (cx, cy+34), (cx+5, cy+24)], STEEL_L)
    return img

# ---------------- CRAB : heavy walker ----------------
def crab(p):
    img = new(); d = ImageDraw.Draw(img)
    b = p.get("bob", 0); claw = p.get("claw", 0); step = p.get("step", 0)
    cx, cy = 52, 56 + b
    # legs
    for side in (-1, 1):
        for i, off in enumerate(((0, 8), (-3, 16))):
            kx = cx + side*(18 + off[0]) + (step*2 if (i % 2 == 0) else -step*2)*side
            lin(d, (cx+side*14, cy+8), (kx, cy+off[1]+6), 4, STEEL_D)
            lin(d, (kx, cy+off[1]+6), (kx+side*3, cy+off[1]+18), 3, STEEL)
    # shell
    blob(d, (cx-24, cy-18, cx+24, cy+18), RED, shade=RED_D)
    d.arc([(cx-22)*S,(cy-14)*S,(cx+22)*S,(cy+18)*S], start=200, end=340, fill=(255,140,120,255), width=int(2*S))
    for rx, ry in ((-12, -6), (2, -9), (14, -3), (-4, 6), (10, 8)):
        d.ellipse([(cx+rx-2)*S,(cy+ry-2)*S,(cx+rx+2)*S,(cy+ry+2)*S], fill=(255,168,150,255))
    # visor
    box(d, None, cx-14, cy-10, cx+14, cy-2, BLACK, r=3)
    d.rectangle([(cx-11)*S,(cy-8)*S,(cx+11)*S,(cy-4)*S], fill=CYAN)
    d.rectangle([(cx-11)*S,(cy-8)*S,(cx-4)*S,(cy-6)*S], fill=WHITE)
    # claws
    for side in (-1, 1):
        op = claw if side > 0 else -claw
        sx = cx + side*24
        lin(d, (sx, cy+2), (sx + side*10, cy-4 + op*2), 6, STEEL)
        px, py = sx + side*12, cy - 6 + op*2
        blob(d, (px-8, py-8, px+8, py+6), STEEL, shade=STEEL_D)
        poly(d, [(px-6, py-6), (px-2, py-14-op*3), (px+2, py-6)], STEEL_L)
        poly(d, [(px-2, py-2), (px+2, py-10+op*3), (px+6, py-2)], STEEL_L)
    # antenna
    lin(d, (cx, cy-18), (cx, cy-30), 2, STEEL_L)
    d.ellipse([(cx-3)*S,(cy-34)*S,(cx+3)*S,(cy-28)*S], fill=YELLOW)
    return img

# ---------------- RING : pickup ----------------
def ring(phase):
    w = 40; img = Image.new("RGBA", (w*S, w*S), (0,0,0,0)); d = ImageDraw.Draw(img)
    cx = cy = w/2
    rx = 6 + 9*abs(math.cos(phase)); ry = 15
    n = 24
    for i in range(n):
        a0 = 2*math.pi*i/n; a1 = 2*math.pi*(i+1)/n
        p0 = (cx + rx*math.cos(a0), cy + ry*math.sin(a0)); p1 = (cx + rx*math.cos(a1), cy + ry*math.sin(a1))
        d.line([p0[0]*S,p0[1]*S,p1[0]*S,p1[1]*S], fill=GOLD, width=int(5*S))
        d.line([p0[0]*S,(p0[1]+1.5)*S,p1[0]*S,(p1[1]+1.5)*S], fill=GOLD_D, width=int(2*S))
    d.ellipse([(cx-rx*0.4)*S,(cy-ry*0.7)*S,(cx+rx*0.2)*S,(cy-ry*0.2)*S], fill=(255,250,210,255))
    return img

sets = {
 "buzz":  {"idle1": dict(), "idle2": dict(bob=1, wing=1),
           "walk1": dict(bob=0, wing=0), "walk2": dict(bob=1, wing=1),
           "walk3": dict(bob=0, wing=1), "walk4": dict(bob=1, wing=0),
           "atk1": dict(bob=-2, wing=1), "atk2": dict(bob=1, wing=0),
           "pain": dict(bob=2, wing=1), "fall1": dict(bob=4, wing=1), "fall2": dict(bob=6, wing=0),
           "rise1": dict(bob=3), "rise2": dict(bob=1),
           "death1": dict(bob=5, wing=1), "death2": dict(bob=8, wing=0), "death3": dict(bob=10, wing=0)},
 "crab":  {"idle1": dict(), "idle2": dict(bob=1),
           "walk1": dict(step=1), "walk2": dict(step=-1, bob=1),
           "walk3": dict(step=1, claw=1), "walk4": dict(step=-1, claw=1, bob=1),
           "atk1": dict(claw=1), "atk2": dict(claw=2, bob=-1),
           "pain": dict(bob=2, claw=1), "fall1": dict(bob=4, claw=1), "fall2": dict(bob=7, claw=1),
           "rise1": dict(bob=3), "rise2": dict(bob=1),
           "death1": dict(bob=6, claw=2), "death2": dict(bob=9, claw=2), "death3": dict(bob=11, claw=2)},
}
for name, frames in sets.items():
    out = f"/tmp/g2/mod/data/chars/{name}"
    os.makedirs(out, exist_ok=True)
    fn = buzz if name == "buzz" else crab
    for f, params in frames.items():
        save(fn(params), f"{out}/{f}.png")

out = "/tmp/g2/mod/data/chars/ring"; os.makedirs(out, exist_ok=True)
for i in range(4):
    img = ring(i*math.pi/4)
    img.resize((40,40), Image.LANCZOS).save(f"{out}/spin{i+1}.png")

# preview sheet
sheet = Image.new("RGBA", (OW*8, OH*2), (30,34,44,255))
for i, f in enumerate(["idle1","walk1","walk3","atk1","pain","death1","death3","idle2"]):
    sheet.alpha_composite(Image.open(f"/tmp/g2/mod/data/chars/buzz/{f}.png"), (i*OW, 0))
for i, f in enumerate(["idle1","walk1","walk3","atk1","atk2","pain","death2","death3"]):
    sheet.alpha_composite(Image.open(f"/tmp/g2/mod/data/chars/crab/{f}.png"), (i*OW, OH))
sheet.convert("RGB").save("/tmp/g2/enemies.png")
print("enemies ok")
