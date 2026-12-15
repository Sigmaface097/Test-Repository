import os
D = "/tmp/g2/mod/data"
T = "\t"
def line(*a): return T.join(str(x) for x in a)

def build(name, title, music, panels, order, groups, extra_head=""):
    b = [f"# {title}", ""]
    b += [line("music", music), line("settime", "200"), line("notime"), line("noslow", "1"), ""]
    if extra_head: b += [extra_head, ""]
    for p in panels: b.append(line("panel", p))
    b.append(line("order", order))
    b += ["", "# ==== waves ====", ""]
    for (pos, ents) in groups:
        if ents is None:
            b += [line("wait"), line("at", pos), ""]
            continue
        for (model, x, z) in ents:
            b += [line("spawn", model), line("coords", x, z), line("at", pos)]
        b.append("")
    b += [line("wait"), line("at", 9999), ""]
    open(f"{D}/levels/{name}", "w", newline="\n").write("\n".join(b))

def R(x, z): return ("Ring", x, z)
def B(x, z): return ("Buzz", x, z)
def C(x, z): return ("Crab", x, z)
def K(x, z): return ("King", x, z)

z1 = [
    (4,    [("Shout", 150, 150)]),
    (60,   [R(150,190), R(190,180), R(230,200)]),
    (430,  [B(300,185), B(340,205), B(380,175)]),
    (470,  None),
    (800,  [C(330,190), B(280,175), B(360,205), R(220,195)]),
    (840,  None),
    (1180, [C(300,185), C(350,200), B(260,180), B(320,210)]),
    (1220, None),
    (1520, [R(230,190), R(260,200)]),
    (1620, [K(330,195)]),
    (1660, None),
]
build("zone1.txt", "VOLT - SPEED ZONE / ACT 1", "data/music/stage",
      [f"data/bgs/p{i}.png" for i in range(1,7)], "abcdef", z1)

z2 = [
    (4,    [("Shout", 150, 150)]),
    (60,   [R(160,190), R(200,180)]),
    (330,  [K(320,190), B(270,175), B(330,205)]),
    (370,  None),
    (650,  [K(330,185), C(280,200), B(300,170), R(220,195)]),
    (690,  None),
    (950,  [K(320,190), K(300,180), C(260,200)]),
    (990,  None),
]
build("zone2.txt", "VOLT - SPEED ZONE / ACT 2 - IRON HORDE", "data/music/boss",
      [f"data/bgs/d{i}.png" for i in range(1,5)], "abcd", z2)
print(open(f"{D}/levels/zone1.txt").read()[:1200])
