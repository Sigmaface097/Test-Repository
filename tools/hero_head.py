from PIL import Image, ImageDraw

S = 4
W, H = 128, 128
FUR    = (108, 62, 214, 255)
FUR_D  = (66, 34, 148, 255)
FUR_L  = (168, 128, 250, 255)
SKIN   = (247, 214, 165, 255)
SKIN_D = (206, 164, 112, 255)
WHITE  = (252, 252, 255, 255)
CYAN   = (44, 218, 224, 255)
CYAN_D = (20, 146, 156, 255)
ORANGE = (255, 146, 42, 255)
OUTL   = (26, 16, 48, 255)
DARK   = (28, 26, 44, 255)
AMBER  = (255, 186, 64, 255)
BLACK  = (16, 14, 24, 255)
GREY   = (198, 204, 216, 255)

def new(): return Image.new("RGBA", (W*S, H*S), (0,0,0,0))
def save(img, path):
    img.resize((W, H), Image.LANCZOS).save(path)

def lin(d, p1, p2, w, fill, ol=OUTL, ow=2.2):
    d.line([p1[0]*S,p1[1]*S,p2[0]*S,p2[1]*S], fill=ol, width=int((w+ow)*S))
    for p in (p1,p2):
        d.ellipse([(p[0]-w/2-ow/2)*S,(p[1]-w/2-ow/2)*S,(p[0]+w/2+ow/2)*S,(p[1]+w/2+ow/2)*S], fill=ol)
    d.line([p1[0]*S,p1[1]*S,p2[0]*S,p2[1]*S], fill=fill, width=int(w*S))
    for p in (p1,p2):
        d.ellipse([(p[0]-w/2)*S,(p[1]-w/2)*S,(p[0]+w/2)*S,(p[1]+w/2)*S], fill=fill)

def blob(d, box, fill, shade=None, ol=OUTL):
    x0,y0,x1,y1 = box
    d.ellipse([(x0-1.2)*S,(y0-1.2)*S,(x1+1.2)*S,(y1+1.2)*S], fill=ol)
    d.ellipse([x0*S,y0*S,x1*S,y1*S], fill=fill)
    if shade:
        d.ellipse([(x0+2)*S,(y0+3)*S,(x1+1)*S,(y1+1)*S], fill=shade)
        d.ellipse([x0*S,y0*S,(x1-3)*S,(y1-4)*S], fill=fill)

def shape(d, pts, fill, shade=None, ol=OUTL, shrink=0.88):
    d.polygon([(x*S,y*S) for x,y in pts], fill=ol)
    cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
    d.polygon([((cx+(x-cx)*shrink)*S, (cy+(y-cy)*shrink)*S) for x,y in pts], fill=fill)
    if shade:
        d.polygon([((cx+(x-cx)*0.5+1)*S, (cy+(y-cy)*0.5+2)*S) for x,y in pts], fill=shade)

def hero(pose):
    img = new(); d = ImageDraw.Draw(img)
    hx, hy = pose.get("head", (64, 44))
    hip    = pose.get("hip", (64, 88))
    sh_l, sh_r = pose.get("sh_l", (54, 72)), pose.get("sh_r", (74, 72))
    el_l, el_r = pose.get("el_l", (46, 84)), pose.get("el_r", (82, 84))
    hd_l, hd_r = pose.get("hd_l", (44, 96)), pose.get("hd_r", (84, 96))
    kn_l, kn_r = pose.get("kn_l", (58, 102)), pose.get("kn_r", (70, 102))
    ft_l, ft_r = pose.get("ft_l", (56, 116)), pose.get("ft_r", (72, 116))
    lean = pose.get("lean", 0)
    crest = pose.get("crest", 1.0)
    scarf = pose.get("scarf", [(74, 66), (92, 60), (104, 66)])
    # scarf trails BEHIND the runner (left), so it never reads as a beak
    scarf = [(128 - x, y + 2) for (x, y) in scarf]

    # ---- scarf (trails behind) ----
    sx, sy = 70 + lean, 66
    shape(d, [scarf[0], scarf[1], scarf[2], (scarf[1][0]-2, scarf[1][1]+12)], ORANGE, shade=(196, 96, 20, 255))

    # ---- tail bolt ----
    shape(d, [(hip[0]-4, hip[1]-4), (hip[0]+16, hip[1]-12), (hip[0]+11, hip[1]-1),
              (hip[0]+21, hip[1]+3), (hip[0]-4, hip[1]+10)], CYAN_D)

    # ---- crest fins (head back) ----
    for k, (ln, dy) in enumerate(((16, 0), (12, 10))):
        tipx = hx - 24 - 14*crest - k*2
        shape(d, [(hx-14, hy-8+dy), (tipx, hy-2+dy-4*k), (hx-10, hy+6+dy)], FUR_D)

    # ---- far arm/leg ----
    lin(d, (sh_l[0]-2, sh_l[1]+2), (el_l[0]-1, el_l[1]+1), 9, FUR_D)
    lin(d, (el_l[0]-1, el_l[1]+1), hd_l, 8, FUR_D)
    blob(d, (hd_l[0]-7, hd_l[1]-6, hd_l[0]+7, hd_l[1]+7), DARK)
    lin(d, (hip[0]-6, hip[1]-2), (kn_l[0]-1, kn_l[1]+1), 10, FUR_D)
    lin(d, (kn_l[0]-1, kn_l[1]+1), ft_l, 9, FUR_D)
    ex, ey = ft_l
    blob(d, (ex-10, ey-6, ex+11, ey+7), CYAN_D)
    d.rectangle([(ex-10)*S,(ey+3)*S,(ex+11)*S,(ey+5)*S], fill=WHITE)
    d.rectangle([(ex-10)*S,(ey+5)*S,(ex+11)*S,(ey+7)*S], fill=GREY)

    # ---- torso ----
    blob(d, (49+lean, 64, 79+lean, 92), FUR, shade=FUR_D)
    d.ellipse([(55+lean)*S, 72*S, (73+lean)*S, 92*S], fill=SKIN)
    d.ellipse([(59+lean)*S, 80*S, (71+lean)*S, 93*S], fill=SKIN_D)
    d.ellipse([(52+lean)*S, 67*S, (60+lean)*S, 76*S], fill=FUR_L)
    # scarf knot
    blob(d, (60+lean, 62, 74+lean, 70), ORANGE, shade=(200, 100, 24, 255))

    # ---- near leg ----
    lin(d, hip, kn_r, 12, FUR)
    lin(d, kn_r, ft_r, 10, FUR)
    ex, ey = ft_r
    blob(d, (ex-11, ey-7, ex+13, ey+8), CYAN)
    d.rectangle([(ex-11)*S,(ey-2)*S,(ex+9)*S,(ey+2)*S], fill=WHITE)
    d.rectangle([(ex-11)*S,(ey+4)*S,(ex+13)*S,(ey+8)*S], fill=GREY)
    d.ellipse([(ex+3)*S,(ey-3)*S,(ex+8)*S,(ey+1)*S], fill=ORANGE)

    # ---- near arm ----
    lin(d, sh_r, el_r, 10, FUR)
    lin(d, el_r, hd_r, 9, FUR)
    blob(d, (hd_r[0]-8, hd_r[1]-7, hd_r[0]+8, hd_r[1]+8), DARK)
    d.ellipse([(hd_r[0]-6)*S,(hd_r[1]-4)*S,(hd_r[0]+6)*S,(hd_r[1]+4)*S], fill=(58,54,84,255))
    d.ellipse([(hd_r[0]-7)*S,(hd_r[1]-9)*S,(hd_r[0]+7)*S,(hd_r[1]-4)*S], fill=FUR_L)

    # ---- head ----
    blob(d, (hx-22, hy-20, hx+18, hy+18), FUR, shade=FUR_D)
    # muzzle
    blob(d, (hx-2, hy+1, hx+20, hy+17), SKIN, shade=SKIN_D)
    d.line([(hx+4)*S,(hy+10)*S,(hx+16)*S,(hy+9)*S], fill=OUTL, width=int(1.1*S))
    blob(d, (hx+15, hy+3, hx+21, hy+9), BLACK)
    # goggles over eyes
    d.ellipse([(hx-16)*S,(hy-13)*S,(hx+15)*S,(hy+5)*S], fill=DARK)
    d.ellipse([(hx-13)*S,(hy-11)*S,(hx+3)*S,(hy+3)*S], fill=AMBER)
    d.ellipse([(hx+5)*S,(hy-11)*S,(hx+15)*S,(hy+3)*S], fill=AMBER)
    d.ellipse([(hx-10)*S,(hy-9)*S,(hx-3)*S,(hy-3)*S], fill=(255,236,180,255))
    d.ellipse([(hx+8)*S,(hy-9)*S,(hx+13)*S,(hy-3)*S], fill=(255,236,180,255))
    d.line([(hx-16)*S,(hy-4)*S,(hx-22)*S,(hy-2)*S], fill=DARK, width=int(3*S))
    # smirk
    d.line([(hx+6)*S,(hy+12)*S,(hx+15)*S,(hy+10)*S], fill=OUTL, width=int(1.2*S))
    # front crest
    shape(d, [(hx-8, hy-18), (hx+2, hy-30), (hx+8, hy-16)], FUR)
    return img

base = dict(head=(64,44), hip=(64,88), sh_l=(54,72), sh_r=(74,72), el_l=(46,84), el_r=(82,84),
            hd_l=(44,96), hd_r=(84,96), kn_l=(58,102), kn_r=(70,102), ft_l=(56,116), ft_r=(72,116))
def P(**kw):
    d = dict(base); d.update(kw); return d

if __name__ == "__main__":
    tests = {
      "t_idle": P(),
      "t_run":  P(head=(66,46), kn_l=(50,100), kn_r=(76,100), ft_l=(40,112), ft_r=(88,110),
                  el_l=(44,76), hd_l=(32,68), el_r=(86,86), hd_r=(96,90), lean=2,
                  scarf=[(74,64),(94,56),(112,62)]),
      "t_atk":  P(head=(66,44), sh_r=(76,70), el_r=(90,70), hd_r=(106,66), lean=2,
                  scarf=[(74,64),(90,58),(100,64)]),
      "t_jump": P(head=(62,38), hip=(62,80), kn_l=(48,92), kn_r=(74,90), ft_l=(42,102), ft_r=(82,100),
                  el_l=(48,60), hd_l=(42,48), el_r=(80,58), hd_r=(86,46), scarf=[(72,60),(88,50),(102,54)]),
    }
    sheet = Image.new("RGBA", (W*4, H), (36,40,52,255))
    for i,(n,p) in enumerate(tests.items()):
        im = hero(p); im.resize((W,H), Image.LANCZOS)
        sheet.alpha_composite(im.resize((W,H), Image.LANCZOS), (i*W, 0))
    sheet.convert("RGB").resize((W*8, H*2), Image.NEAREST).save("/tmp/g2/head_test.png")
    print("ok")
