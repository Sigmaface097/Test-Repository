import os
D = "/tmp/g2/mod/data"
def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # The engine's sample loader only decodes WAV; every reference must be .wav
    text = text.replace(".ogg", ".wav")
    open(path, "w", newline="\n").write(text)

T = "\t"
def line(*a): return T.join(str(x) for x in a)

# ---------------- VOLT ----------------
v = []
v += [line("name","Volt"), line("type","player"), line("health","220"), line("mp","100"),
      line("speed","14"), line("jumpheight","7"), line("jumpspeed","12"),
      line("grabdistance","45"), line("atchain","1 1 2 2 1"), line("gfxshadow","0"),
      line("icon","data/chars/volt/icon.png"), line("diesound","data/sounds/hurt.ogg"), ""]
S = "data/chars/volt/"
def anim(name, frames, delay=8, loop=None, off="64 120", bbox=None, extra=None):
    out = [line("anim", name)]
    if loop is not None: out.append(line("\tloop", loop))
    for f in frames:
        out.append(line("\tdelay", delay))
        if off: out.append(line("\toffset", off))
        if bbox: out.append(line("\tbbox", bbox))
        for e in f.get("cmd", []):
            out.append("\t" + e)
        if extra and f is frames[0]:
            for e in extra: out.append("\t" + e)
        out.append(line("\tframe", S + f["n"]))
    return out + [""]

def fr(n, cmd=None): return {"n": n, "cmd": cmd or []}

v += anim("idle", [fr("idle1.png"), fr("idle2.png"), fr("idle3.png")], delay=10, loop=1, bbox="42 26 44 94")
v += anim("walk", [fr("run1.png"), fr("run2.png"), fr("run3.png"), fr("run4.png")], delay=6, loop=1, bbox="42 26 44 94")
v += anim("run", [fr("run1.png"), fr("run2.png"), fr("run3.png"), fr("run4.png")], delay=4, loop=1, bbox="42 26 44 94")
v += anim("jump", [fr("jump.png", ["sound\tdata/sounds/jump.ogg"])], delay=12, bbox="42 26 44 94")
v += anim("jumpattack", [fr("jumpatk.png", ["attack\t92 54 34 30 9 2"]), fr("jump.png", ["attack\t0 0 0 0 0"])], delay=8, bbox="42 26 44 94")
v += anim("attack1", [fr("atk1a.png", ["sound\tdata/sounds/spin.ogg"]),
                      fr("atk1b.png", ["attack\t40 46 66 38 14 1"]),
                      fr("atk1a.png", ["attack\t0 0 0 0 0"])], delay=6, bbox="42 26 44 94")
v += anim("attack2", [fr("atk2a.png", ["sound\tdata/sounds/spin.ogg"]),
                      fr("atk2b.png", ["attack\t84 58 36 34 13 3"]),
                      fr("atk1a.png", ["attack\t0 0 0 0 0"])], delay=7, bbox="42 26 44 94")
v += anim("attack3", [fr("spin1.png", ["attack\t40 30 88 84 15 4", "sound\tdata/sounds/spin.ogg"]),
                      fr("spin1.png", ["attack\t0 0 0 0 0"])], delay=9, bbox="42 26 44 94")
v += anim("special", [fr("dash1.png", ["attack\t92 50 42 36 12 3", "sound\tdata/sounds/dash.ogg"]),
                      fr("dash2.png", ["attack\t92 50 42 36 12 3"]),
                      fr("dash1.png", ["attack\t0 0 0 0 0"])], delay=6, bbox="42 26 44 94")
v += anim("pain", [fr("hurt.png", ["sound\tdata/sounds/hurt.ogg"])], delay=9, bbox="42 26 44 94")
v += anim("fall", [fr("fall1.png", ["attack\t0 0 0 0 0"]), fr("fall2.png")], delay=12, bbox="30 62 68 58")
v += anim("rise", [fr("rise1.png"), fr("rise2.png")], delay=11, bbox="42 26 44 94")
v += anim("death", [fr("death1.png"), fr("death2.png"), fr("death3.png")], delay=13, bbox="30 62 68 58")
v += anim("victory", [fr("victory.png")], delay=14, loop=0, bbox="42 26 44 94")
v += anim("spawn", [fr("idle1.png"), fr("idle2.png")], delay=6, bbox="42 26 44 94")
v += anim("select", [fr("idle1.png")], delay=12, loop=1, bbox="42 26 44 94")
w(f"{D}/chars/volt/volt.txt", "\n".join(v))

# ---------------- generic enemy builder ----------------
def enemy(name, folder, typ, sz, extra_header, anims):
    b = [line("name", name), line("type", typ)]
    b += extra_header
    b.append("")
    for a in anims:
        b.append(line("anim", a["name"]))
        if a.get("loop") is not None: b.append(line("\tloop", a["loop"]))
        for f in a["frames"]:
            b.append(line("\tdelay", f.get("delay", a.get("delay", 9))))
            b.append(line("\toffset", a.get("off", sz)))
            b.append(line("\tbbox", a.get("bbox")))
            for c in f.get("cmd", []): b.append("\t" + c)
            b.append(line("\tframe", f"data/chars/{folder}/" + f["n"]))
        b.append("")
    w(f"{D}/chars/{folder}/{folder}.txt", "\n".join(b))

def F(n, cmd=None, delay=None):
    d = {"n": n, "cmd": cmd or []}
    if delay: d["delay"] = delay
    return d

def std_anims(off, bbox, atkbox, atk2box=None, atk_sound=None, hp_sound=None, walk_frames=None, atkp=None, atk_delays=(7, 7, 11)):
    walk_frames = walk_frames or ["walk1.png", "walk2.png", "walk3.png", "walk4.png"]
    a = []
    a.append({"name": "idle", "loop": 1, "delay": 9, "off": off, "bbox": bbox,
              "frames": [F("idle1.png"), F("idle2.png")]})
    a.append({"name": "walk", "loop": 1, "delay": 7, "off": off, "bbox": bbox,
              "frames": [F(f) for f in walk_frames]})
    a.append({"name": "attack1", "delay": atk_delays[0], "off": off, "bbox": bbox,
              "frames": [F("atk1.png", ["sound\t" + (atk_sound or "data/sounds/spin.ogg")]),
                         F("atk2.png", ["attack\t" + atkbox], delay=atk_delays[1]),
                         F("idle1.png", ["attack\t0 0 0 0 0"], delay=atk_delays[2])]})
    a.append({"name": "pain", "delay": 9, "off": off, "bbox": bbox,
              "frames": [F("pain.png", ["sound\t" + (hp_sound or "data/sounds/hit.ogg")])]})
    a.append({"name": "fall", "delay": 11, "off": off, "bbox": bbox,
              "frames": [F("fall1.png", ["attack\t0 0 0 0 0"]), F("fall2.png")]})
    a.append({"name": "rise", "delay": 11, "off": off, "bbox": bbox,
              "frames": [F("rise1.png"), F("rise2.png")]})
    a.append({"name": "death", "delay": 12, "off": off, "bbox": bbox,
              "frames": [F("death1.png"), F("death2.png"), F("death3.png")]})
    return a

enemy("Buzz", "buzz", "enemy", "52 88", [
    line("subtype", "chase"), line("health", "20"), line("speed", "11"), line("aggression", "4"),
    line("gfxshadow", "0"), line("score", "200"), line("diesound", "data/sounds/pop.ogg"),
    line("icon", "data/chars/buzz/icon.png"), line("offscreenkill", "240"),
], std_anims("52 88", "24 16 56 72", "40 40 44 34 4 0", atk_sound="data/sounds/spin.ogg", atk_delays=(7, 10, 18)))

enemy("Crab", "crab", "enemy", "52 88", [
    line("subtype", "chase"), line("health", "40"), line("speed", "6"), line("aggression", "3"),
    line("gfxshadow", "0"), line("score", "300"), line("diesound", "data/sounds/pop.ogg"),
    line("icon", "data/chars/crab/icon.png"), line("offscreenkill", "240"),
], std_anims("52 88", "22 24 60 64", "40 46 60 34 8 0", atk_sound="data/sounds/hit2.ogg", hp_sound="data/sounds/hit2.ogg"))

enemy("King", "king", "enemy", "52 88", [
    line("subtype", "chase"), line("health", "180"), line("speed", "7"), line("aggression", "5"),
    line("gfxshadow", "0"), line("score", "2000"), line("diesound", "data/sounds/pop.ogg"),
    line("icon", "data/chars/king/icon.png"), line("offscreenkill", "240"),
], std_anims("52 88", "20 20 64 68", "40 40 66 40 12 0", atk_sound="data/sounds/hit2.ogg", hp_sound="data/sounds/hit2.ogg"))

# ---------------- ring pickup ----------------
w(f"{D}/chars/ring/ring.txt", "\n".join([
    line("name", "Ring"), line("type", "item"), line("subtype", "touch"),
    line("health", "1"), line("score", "50"), line("gfxshadow", "0"),
    line("icon", "data/chars/ring/icon.png"), "",
    line("anim", "idle"), line("\tloop", "1"), line("\tdelay", "5"),
    line("\toffset", "20 30"), line("\tbbox", "10 10 20 20"),
    line("\tframe", "data/chars/ring/spin1.png"),
    line("\tframe", "data/chars/ring/spin2.png"),
    line("\tframe", "data/chars/ring/spin3.png"),
    line("\tframe", "data/chars/ring/spin4.png"), "",
    line("anim", "spawn"), line("\tdelay", "6"), line("\toffset", "20 30"),
    line("\tbbox", "10 10 20 20"), line("\tframe", "data/chars/ring/spin1.png"), "",
]))

# ---------------- shout bubble ----------------
w(f"{D}/chars/shout/shout.txt", "\n".join([
    line("name", "Shout"), line("type", "none"), line("subtype", "notgrab"),
    line("lifespan", "2.2"), line("offscreenkill", "0"), "",
    line("anim", "idle"), line("\tloop", "1"), line("\tdelay", "7"),
    line("\toffset", "104 60"), line("\tbbox", "1 1 1 1"),
    line("\tsound", "data/sounds/go.ogg"),
    line("\tframe", "data/chars/shout/shout1.png"),
    line("\tframe", "data/chars/shout/shout2.png"),
    line("\tframe", "data/chars/shout/shout3.png"), "",
]))

# ---------------- levels ----------------
def level(path, music, panels, order, waves, name_comment):
    b = [f"# {name_comment}", "", line("music", music), line("settime", "200"), line("notime"), line("noslow", "1"), ""]
    for p in panels: b.append(line("panel", p))
    b.append(line("order", order)); b += ["", "# --- waves ---"]
    for (model, x, y, at) in waves:
        b += [line("spawn", model), line("coords", x, y), line("at", at), ""]
    b.append(line("wait")); b.append(line("at", "99999"))
    w(f"{D}/levels/{path}", "\n".join(b))

z1 = [
    ("Shout", 150, 150, 4),
    ("Buzz", 250, 190, 60), ("Buzz", 300, 175, 80),
    ("Ring", 200, 195, 30), ("Ring", 230, 185, 34), ("Ring", 260, 200, 38),
    ("Crab", 320, 185, 460), ("Buzz", 260, 200, 470), ("Buzz", 300, 178, 500),
    ("Ring", 180, 190, 430),
    ("Crab", 220, 195, 860), ("Crab", 300, 180, 870), ("Buzz", 250, 170, 900),
    ("Buzz", 280, 200, 950), ("King", 320, 190, 1100),
]
level("zone1.txt", "data/music/stage", [f"data/bgs/p{i}.png" for i in range(1,7)], "abcdef", z1,
      "VOLT - SPEED ZONE / ACT 1")

z2 = [
    ("Shout", 150, 150, 4),
    ("King", 300, 190, 90),
    ("Buzz", 250, 180, 120), ("Buzz", 320, 200, 150),
    ("Ring", 200, 195, 60), ("Ring", 240, 185, 64),
    ("King", 300, 180, 500), ("Crab", 250, 200, 520),
    ("Crab", 300, 175, 860), ("Buzz", 200, 195, 880), ("Buzz", 330, 185, 900),
    ("King", 320, 190, 1200), ("King", 280, 180, 1250),
]
level("zone2.txt", "data/music/boss", [f"data/bgs/d{i}.png" for i in range(1,5)], "abcd", z2,
      "VOLT - SPEED ZONE / ACT 2 : IRON HORDE")

w(f"{D}/levels.txt", "\n".join([
    "# VOLT - Speed Zone", line("set", "Volt - Speed Zone"), "",
    line("file", "data/levels/zone1.txt"),
    line("file", "data/levels/zone2.txt"),
    # `end` marks the previous entry as "game over on completion" (gonext = 2):
    # after Act 2 the engine goes to the hall of fame instead of looping back
    # to Act 1 through the level list.
    line("end"), "",
]))

w(f"{D}/models.txt", "\n".join([
    "# VOLT - model list", "",
    line("load", "Volt", "data/chars/volt/volt.txt"), "",
    line("know", "Buzz", "data/chars/buzz/buzz.txt"),
    line("know", "Crab", "data/chars/crab/crab.txt"),
    line("know", "King", "data/chars/king/king.txt"),
    line("know", "Ring", "data/chars/ring/ring.txt"),
    line("know", "Shout", "data/chars/shout/shout.txt"), "",
]))
print("text files written")
