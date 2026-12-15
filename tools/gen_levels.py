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
    # No trailing "wait at 9999": such a spawn point is only consumed when
    # level->pos crawls up to 9999, which happens *after* the camera hits the
    # end of the stage - the level would never hand over to the next act.
    open(f"{D}/levels/{name}", "w", newline="\n").write("\n".join(b))

def R(x, z): return ("Ring", x, z)
def B(x, z): return ("Buzz", x, z)
def C(x, z): return ("Crab", x, z)
def K(x, z): return ("King", x, z)

# NOTE on coordinates: in BoR level files `coords x z` are SCREEN relative,
# i.e. the entity appears at world x = camera_position + x. Everything below
# stays inside 95..290 so each wave spawns inside the visible 320px screen.
z1 = [
    (4,    [("Shout", 150, 150)]),
    (40,   [R(130,190), R(190,180), R(250,200)]),
    (300,  [B(150,185), B(215,205), B(275,172)]),
    (320,  None),
    (700,  [C(200,192), B(140,172), B(260,205), R(95,196)]),
    (740,  None),
    (1100, [C(200,192), B(130,176), B(280,212)]),
    (1140, None),
    (1500, [R(180,190), R(240,200)]),
    (1560, [K(240,196)]),
    (1600, None),
]
build("zone1.txt", "VOLT - SPEED ZONE / ACT 1", "data/music/stage",
      [f"data/bgs/p{i}.png" for i in range(1,7)], "abcdef", z1)

z2 = [
    (4,    [("Shout", 150, 150)]),
    (40,   [R(140,190), R(210,180)]),
    (300,  [K(210,190), B(140,172), B(280,206)]),
    (340,  None),
    (620,  [K(230,186), C(160,202), R(110,196)]),
    (660,  None),
    (900,  [K(200,190), K(260,180)]),
    (960,  None),
]
build("zone2.txt", "VOLT - SPEED ZONE / ACT 2 - IRON HORDE", "data/music/boss",
      [f"data/bgs/d{i}.png" for i in range(1,5)], "abcd", z2)
print(open(f"{D}/levels/zone1.txt").read()[:1200])
