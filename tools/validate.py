import os, re, sys, struct, glob

DATA = sys.argv[1] if len(sys.argv) > 1 else "/tmp/g2/mod/data"
errs, warns, info = [], [], []

def E(m): errs.append(m)
def W(m): warns.append(m)

def read(p):
    if not os.path.isabs(p):
        p2 = p[5:] if p.startswith("data/") else p
        p = os.path.join(DATA, p2)
    return open(p, encoding="latin1").read()

_rel = {os.path.relpath(f, DATA).replace(os.sep, "/") for f in glob.glob(DATA + "/**/*", recursive=True) if os.path.isfile(f)}
files = set(_rel) | {"data/" + r for r in _rel}

# ---------- png check ----------
def png_info(rel):
    p = rel if os.path.isabs(rel) else os.path.join(DATA, rel[5:] if rel.startswith("data/") else rel)
    d = open(p, "rb").read(34)
    if d[:8] != b"\x89PNG\r\n\x1a\n": return None
    w, h, bd, ct = struct.unpack(">IIBB", d[16:26])
    return w, h, bd, ct

for rel in sorted(_rel):
    if rel.endswith(".png"):
        i = png_info(rel)
        if not i: E(f"[png] not a png: {rel}"); continue
        w, h, bd, ct = i
        # HUD font is the one deliberate truecolour asset: text goes through the
        # PIXEL_32 draw path where a paletted sprite has no palette (SIGSEGV).
        if rel.endswith("sprites/font.png"):
            if ct != 2: E(f"[png] {rel}: color type {ct} (font must stay RGB/type 2)")
            continue
        if bd != 8: E(f"[png] {rel}: bit depth {bd} (need 8)")
        if ct not in (0, 3): E(f"[png] {rel}: color type {ct} (need 0/3)")
    if rel.endswith(".wav"):
        d = open(os.path.join(DATA, rel), "rb").read(44)
        if d[:4] != b"RIFF" or d[8:12] != b"WAVE":
            E(f"[wav] {rel}: not RIFF/WAVE")

# ---------- required engine sprites ----------
for s in ["arrow.png", "arrowl.png", "font.png"] + [f"shadow{i}.png" for i in range(1, 7)]:
    if f"sprites/{s}" not in files:
        E(f"[engine] missing data/sprites/{s} (crash risk)")

# ---------- models.txt ----------
if "models.txt" not in files: E("[models] missing data/models.txt")
models = {}
for ln in read("models.txt").splitlines():
    ln = ln.split("#")[0].strip()
    if not ln: continue
    parts = re.split(r"\s+", ln)
    if parts[0].lower() in ("load", "know") and len(parts) >= 3:
        models[parts[1]] = parts[2]
        if parts[2] not in files: E(f"[models] {parts[1]}: script missing {parts[2]}")

# ---------- levels.txt ----------
lvl_files = []
for ln in read("levels.txt").splitlines():
    ln = ln.split("#")[0].strip()
    if not ln: continue
    parts = re.split(r"\s+", ln)
    if parts[0].lower() == "file":
        lvl_files.append(parts[1])
        if parts[1] not in files: E(f"[levels] missing {parts[1]}")
    if parts[0].lower() == "set":
        info.append("set: " + " ".join(parts[1:]))
if not lvl_files: E("[levels] no level files listed")
if not any(ln.strip().lower().startswith("set") for ln in read("levels.txt").splitlines()):
    E("[levels] no 'set' line")

# ---------- character models ----------
def parse_model(rel):
    txt = read(rel)
    base = os.path.dirname(rel)
    out = {"anims": {}, "cur": None, "frames": [], "sounds": [], "icons": [], "props": {}}
    for raw in txt.splitlines():
        ln = raw.split("#")[0].strip()
        if not ln: continue
        parts = ln.split()
        cmd = parts[0].lower()
        if cmd == "anim":
            name = parts[1].lower()
            out["cur"] = name
            out["anims"].setdefault(name, {"frames": [], "cmds": []})
            if len(parts) > 2: out["anims"][name]["cmds"].append(" ".join(parts[2:]))
            continue
        if cmd == "frame":
            f = parts[1]
            if f not in files: E(f"[{rel}] frame missing: {f}")
            else:
                i = png_info(f)
                if i: out["anims"][out["cur"]]["frames"].append((f, i[0], i[1]))
        elif cmd == "sound":
            s = parts[1]
            out["sounds"].append(s)
            if s not in files: E(f"[{rel}] sound missing: {s}")
        elif cmd in ("diesound", "icon"):
            p = parts[1] if cmd == "diesound" else parts[1]
            if p not in files: E(f"[{rel}] {cmd} missing: {p}")
        else:
            key = cmd
            val = " ".join(parts[1:])
            if key == "anim":
                pass
            elif out["cur"]:
                if key in ("delay", "offset", "bbox", "attack", "loop", "jumpframe", "move"):
                    out["anims"][out["cur"]]["cmds"].append(key + " " + val)
    return out

model_info = {}
for name, rel in models.items():
    if rel not in files:
        continue
    m = parse_model(rel)
    model_info[name] = m
    if not m["anims"]:
        E(f"[{rel}] no animations")
    for an, d in m["anims"].items():
        if not d["frames"]:
            E(f"[{rel}] anim '{an}' has no frames")
        joined = " ".join(d["cmds"])
        if "offset" not in joined:
            W(f"[{rel}] anim '{an}' has no offset")
        if "bbox" not in joined:
            W(f"[{rel}] anim '{an}' has no bbox")
        # check bbox/offset bounds against sprite size
        sizes = {(w, h) for (_f, w, h) in d["frames"]}
        for cmd in d["cmds"]:
            if cmd.startswith("offset") and sizes:
                x, y = [int(v) for v in cmd.split()[1:3]]
                for (w, h) in sizes:
                    if not (0 <= x <= w and 0 <= y <= h):
                        E(f"[{rel}] anim '{an}' offset {x},{y} outside sprite {w}x{h}")
            if cmd.startswith("bbox") and sizes:
                bx, by, bw, bh = [int(v) for v in cmd.split()[1:5]]
                for (w, h) in sizes:
                    if available := True:
                        if bx < 0 or by < 0 or bx + bw > w or by + bh > h:
                            W(f"[{rel}] anim '{an}' bbox {bx},{by},{bw},{bh} exceeds sprite {w}x{h}")

# player requirements
if "Volt" in model_info:
    need = ["idle", "walk", "jump", "pain", "fall", "rise", "death", "attack1", "jumpattack", "select"]
    for a in need:
        if a not in model_info["Volt"]["anims"]:
            E(f"[volt] missing required anim '{a}'")

# ---------- levels ----------
for lf in lvl_files:
    if lf not in files: continue
    txt = read(lf)
    panels, order, spawns, waits = [], [], [], 0
    for raw in txt.splitlines():
        ln = raw.split("#")[0].strip()
        if not ln: continue
        p = re.split(r"\s+", ln)
        c = p[0].lower()
        if c == "panel":
            panels.append(p[1])
            if p[1] not in files: E(f"[{lf}] panel missing: {p[1]}")
            else:
                i = png_info(p[1])
                if i and (i[0], i[1]) != (320, 240):
                    W(f"[{lf}] panel {p[1]} is {i[0]}x{i[1]} (expected 320x240)")
        elif c == "order":
            order = p[1]
        elif c == "spawn":
            if p[1] not in models: E(f"[{lf}] spawn unknown model: {p[1]}")
            spawns.append(p[1])
        elif c == "wait":
            waits += 1
        elif c == "music":
            if p[1] + ".ogg" not in files and p[1] not in files:
                E(f"[{lf}] music missing: {p[1]}")
    if not panels: E(f"[{lf}] has no panels (fatal: 'level has no panels')")
    if not order: E(f"[{lf}] has no order line (fatal)")
    elif len(order) != len(panels): E(f"[{lf}] order '{order}' length {len(order)} != panels {len(panels)}")
    if not spawns: W(f"[{lf}] no spawns")
    if waits == 0: W(f"[{lf}] no wait entries (no wave gating)")

# ---------- summary ----------
print(f"files: {len(files)}  models: {len(model_info)}  levels: {len(lvl_files)}")
for s in info: print(" ", s)
for e in errs: print("ERROR:", e)
for w in warns: print("WARN :", w)
print(f"\n{len(errs)} errors, {len(warns)} warnings (shallow)")

# ==================== deep checks (engine semantics) ====================
PLAIN = set("""attackbackward attackboth attackdown attackforward attackup backbdie backblockpainb backblockpains
backbpain backburn backedge backgrab backriseattackb backriseattacks backriseb backrises backrun backsdie
backshock backspain bdie block blockpainb blockpains blockrelease blockstart bpain burn cant charge chargeattack
chipdeath dodge duck duckattack ducking duckrise edge faint forwardjump get grab grabattack grabattack2 grabbackwalk
grabbackward grabbackward2 grabbed grabbedbackwalk grabbedturn grabbedwalk grabbedwalkdown grabbedwalkup grabdown
grabdown2 grabforward grabforward2 grabturn grabup grabup2 grabwalk grabwalkdown grabwalkup guardbreak hitobstacle
hitplatform hitwall jump jumpattack jumpattack2 jumpattack3 jumpcant jumpdelay jumpforward jumpland jumpspecial land
lose respawn riseattackb riseattacks riseb rises run runattack runjump runjumpattack runslide sdie select selectin
selectout shock sleep slide spain spawn special special1 special2 special3 throw throwattack turn upper vault vault2
victory waiting walkoff""".split())
NUMS = set("""attack backblockpain backdeath backfall backpain backrise backriseattack backwalk blockpain death down
fall follow freespecial idle pain rise riseattack up walk""".split())
VALID_TYPES = set("enemy item none npc obstacle player projectile trap".split())
VALID_SUBTYPE = set("biker arrow notgrab touch weapon noskip flydie both project follow chase".split())

def valid_anim(n):
    n = n.lower()
    if n in PLAIN: return True
    for fam in NUMS:
        if n == fam: return True
        if n.startswith(fam) and n[len(fam):].isdigit() and n[len(fam)] in "123456789": return True
    return False

deep_errs = []
for name, rel in models.items():
    if rel not in files: continue
    cur = None
    for raw in read(rel).splitlines():
        ln = raw.split("#")[0].strip()
        if not ln: continue
        p = ln.split(); c = p[0].lower()
        if c == "anim":
            cur = p[1]
            if not valid_anim(cur):
                deep_errs.append(f"[{rel}] invalid animation name '{cur}' -> engine shutdown")
        elif c == "type":
            if p[1].lower() not in VALID_TYPES:
                deep_errs.append(f"[{rel}] invalid type '{p[1]}'")
        elif c == "subtype":
            if p[1].lower() not in VALID_SUBTYPE:
                deep_errs.append(f"[{rel}] invalid subtype '{p[1]}'")
        elif c == "attack":
            if len(p) not in (6, 7, 8):
                deep_errs.append(f"[{rel}] '{ln}' -> attack needs 5 args (x y w h dmg) [+knockback]")
            if len(p) >= 5:
                try:
                    v = [int(float(x)) for x in p[1:5]]
                    if any(v) and not (v[2] > 0 and v[3] > 0):
                        deep_errs.append(f"[{rel}] attack box with zero size: '{ln}'")
                except ValueError:
                    pass
        elif c == "loop":
            if len(p) < 2 or p[1] not in ("0", "1"):
                deep_errs.append(f"[{rel}] bad loop: '{ln}'")
        elif c == "delay":
            try:
                if not (1 <= int(p[1]) <= 60): deep_errs.append(f"[{rel}] delay out of range: '{ln}'")
            except (ValueError, IndexError):
                deep_errs.append(f"[{rel}] bad delay: '{ln}'")

# levels: wave positions must ascend
for lf in lvl_files:
    if lf not in files: continue
    poses = []
    npanels = 0
    for raw in read(lf).splitlines():
        ln = raw.split("#")[0].strip()
        if not ln: continue
        p = ln.split(); c = p[0].lower()
        if c == "panel": npanels += 1
        if c == "at":
            try: poses.append(int(float(p[1])))
            except (ValueError, IndexError): deep_errs.append(f"[{lf}] bad at: '{ln}'")
        if c == "coords":
            try:
                x, z = float(p[1]), float(p[2])
                if z < 20 or z > 260: deep_errs.append(f"[{lf}] coords z={z} outside 20..260")
                if x < 0 or x > 320 * max(npanels, 1): deep_errs.append(f"[{lf}] coords x={x} outside stage")
            except (ValueError, IndexError):
                deep_errs.append(f"[{lf}] bad coords: '{ln}'")
    if poses != sorted(poses):
        deep_errs.append(f"[{lf}] 'at' positions not ascending: {poses}")

for e in deep_errs: print("ERROR:", e)
print(f"\nTOTAL: {len(errs)+len(deep_errs)} errors, {len(warns)} warnings")
print("OK: no blocking issues found" if not (errs or deep_errs) else "FAILED")
sys.exit(1 if (errs or deep_errs) else 0)
