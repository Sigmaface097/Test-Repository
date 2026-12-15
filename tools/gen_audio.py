import numpy as np, soundfile as sf, math, os

SR = 44100
MUS = "/tmp/g2/mod/data/music"; SFX = "/tmp/g2/mod/data/sounds"
NOTE = {"C":0,"C#":1,"D":2,"D#":3,"E":4,"F":5,"F#":6,"G":7,"G#":8,"A":9,"A#":10,"B":11}

def freq(n):
    name, octv = n[:-1], int(n[-1])
    return 440.0 * 2 ** ((NOTE[name] + (octv - 4) * 12 - 9) / 12)

def env(n, a=0.005, d=0.06, s=0.65, r=0.06):
    e = np.ones(n)
    ai, di, ri = int(a*SR), int(d*SR), int(r*SR)
    ai = min(ai, n); e[:ai] = np.linspace(0, 1, ai)
    di = min(di, max(0, n-ai))
    if di: e[ai:ai+di] = np.linspace(1, s, di)
    if n-ai-di > 0: e[ai+di:] = s
    if ri: e[-ri:] *= np.linspace(1, 0, ri)
    return e

def square(f, dur, duty=0.5, vol=0.3, vib=0.0):
    n = max(1, int(dur*SR)); t = np.arange(n)/SR
    fr = f * (1 + vib*np.sin(2*np.pi*5.5*t))
    ph = (np.cumsum(fr)/SR) % 1.0
    return np.where(ph < duty, 1.0, -1.0) * vol * env(n)

def saw(f, dur, vol=0.25):
    n = max(1, int(dur*SR)); t = np.arange(n)/SR
    ph = (np.cumsum(np.full(n, f))/SR) % 1.0
    return (2*ph - 1) * vol * env(n, 0.004, 0.1, 0.5)

def tri(f, dur, vol=0.35):
    n = max(1, int(dur*SR))
    ph = (np.cumsum(np.full(n, f))/SR) % 1.0
    return (4*np.abs(ph-0.5) - 1) * vol * env(n, 0.003, 0.05, 0.7)

def kick(vol=0.7):
    n = int(0.16*SR); t = np.arange(n)/SR
    f = 150*np.exp(-28*t) + 45
    ph = np.cumsum(f)/SR
    return np.sin(2*np.pi*ph) * np.exp(-9*t) * vol

def snare(vol=0.32, seed=1):
    rng = np.random.default_rng(seed)
    n = int(0.14*SR); t = np.arange(n)/SR
    nz = rng.standard_normal(n)
    nz = np.convolve(nz, np.ones(6)/6, mode="same")
    body = np.sin(2*np.pi*190*t) * np.exp(-26*t) * 0.35
    return (nz*np.exp(-22*t)*0.8 + body) * vol

def hat(vol=0.14, seed=2, dur=0.05):
    rng = np.random.default_rng(seed)
    n = int(dur*SR)
    nz = rng.standard_normal(n); nz = np.diff(nz, prepend=0)
    return nz * np.exp(-np.linspace(0, 7, n)) * vol

def place(buf, sig, t0):
    i = int(t0*SR)
    if i >= len(buf): return
    j = min(len(buf), i+len(sig))
    buf[i:j] += sig[:j-i]

def seq(dur, step=0.125):
    return int(round(dur/step))

def render(bpm, bars, layers, tail=0.5):
    step = 60.0/bpm/4
    total = bars*16*step + tail
    buf = np.zeros(int(total*SR))
    for fn in layers:
        for (st, note, ln, *rest) in fn(step):
            place(buf, note, st*step)
    return buf

# ---------------- theme builder ----------------
CH = {"I": (0,4,7), "V": (7,11,14), "vi": (9,12,16), "IV": (5,9,12), "ii": (2,5,9), "bVI": (8,12,15), "bVII": (10,14,17)}

def chord_notes(root_midi, quality):
    return [root_midi + s for s in CH[quality]]

def midi_to_name(m):
    names = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
    return names[m % 12] + str(m//12 - 1)

def layer_bass(root, prog, step, octave=-2, duty=0.5, vol=0.30):
    out = []
    for bar, q in enumerate(prog):
        notes = chord_notes(root, q)
        r = notes[0]
        for s in range(16):
            if s % 2 == 0:
                out.append((bar*16 + s, tri(freq(midi_to_name(r + octave)), step*1.9, vol), step*1.9))
    return out

def layer_arp(root, prog, step, octave=0, vol=0.15, duty=0.25):
    out = []
    for bar, q in enumerate(prog):
        notes = chord_notes(root, q) + [chord_notes(root, q)[0] + 12]
        for s in range(16):
            nn = notes[s % len(notes)] + octave
            out.append((bar*16 + s, square(freq(midi_to_name(nn)), step*0.9, duty, vol), step))
    return out

def layer_drums(step):
    out = []
    for bar in range(999):
        pass
    return out

def drums(bars, step, intense=False):
    out = []
    for b in range(bars):
        base = b*16
        for s in (0, 6, 8, 14) if intense else (0, 8):
            out.append((base+s, kick(0.62), step))
        for s in (4, 12):
            out.append((base+s, snare(0.30, seed=b*7+s), step))
        for s in range(0, 16, 2):
            out.append((base+s, hat(0.10 if s % 4 else 0.14, seed=b*13+s), step))
        if intense:
            for s in (7, 15):
                out.append((base+s, hat(0.09, seed=5+b+s, dur=0.03), step))
    return out

def melody(pattern, root, step, octave=1, vol=0.20, duty=0.5, transpose=0):
    out = []
    for (bar, s, n, ln) in pattern:
        if n is None: continue
        out.append((bar*16+s, square(freq(n if isinstance(n,str) else midi_to_name(root+transpose+n)), ln*step*0.95, duty, vol, vib=0.004), ln*step))
    return out

# ---------------- STAGE THEME ----------------
def stage_theme(bpm=152, root=54, prog=("I","V","vi","IV","I","V","IV","V"), intense=True, lead=True):
    bars = 16
    p = list(prog)*2
    step = 60.0/bpm/4
    total = bars*16*step + 0.6
    buf = np.zeros(int(total*SR))
    # bass
    for fn in (layer_bass(root, p, step, octave=-2, vol=0.30),
               layer_arp(root, p, step, octave=0, vol=0.13, duty=0.25),
               drums(bars, step, intense=intense)):
        for (st, sig, _ln) in fn:
            place(buf, sig, st*step)
    if lead:
        # catchy original melody: 2 x 8-bar phrase, scale degrees in semitones from root
        mel = [
            (0,0,12,2),(0,2,16,2),(0,4,19,2),(0,6,16,2),(0,8,21,2),(0,10,19,2),(0,12,16,4),
            (1,0,14,2),(1,2,19,2),(1,4,21,2),(1,6,19,2),(1,8,14,2),(1,10,12,2),(1,12,11,4),
            (2,0,12,2),(2,2,16,2),(2,4,21,2),(2,6,23,2),(2,8,21,2),(2,10,19,2),(2,12,16,4),
            (3,0,17,3),(3,4,16,3),(3,8,14,2),(3,10,12,2),(3,12,11,4),
            (4,0,12,2),(4,2,16,2),(4,4,19,2),(4,6,16,2),(4,8,21,2),(4,10,24,2),(4,12,26,4),
            (5,0,24,2),(5,2,21,2),(5,4,19,2),(5,6,21,2),(5,8,19,2),(5,10,16,2),(5,12,14,4),
            (6,0,16,2),(6,2,19,2),(6,4,21,2),(6,6,23,2),(6,8,24,2),(6,10,23,2),(6,12,21,4),
            (7,0,19,2),(7,2,16,2),(7,4,14,2),(7,6,11,2),(7,8,12,6),
        ]
        for (bar, s, nn, ln) in mel:
            for rep in (0, 8):
                st = (bar + rep)*16 + s
                place(buf, square(freq(midi_to_name(root + nn)), ln*step*0.95, 0.5, 0.19, vib=0.006), st*step)
                # harmony a third below on repeat
                place(buf, square(freq(midi_to_name(root + nn - 5)), ln*step*0.95, 0.25, 0.07), st*step)
    # soft master
    buf = np.tanh(buf*1.2)*0.82
    return buf

def boss_theme(bpm=168, root=50):
    bars = 16
    prog = ["I","bVI","bVII","I","I","bVI","V","bVII"]*2
    step = 60.0/bpm/4
    buf = np.zeros(int((bars*16*step+0.6)*SR))
    for fn in (layer_bass(root, prog, step, octave=-1, vol=0.30),
               layer_arp(root, prog, step, octave=0, vol=0.14, duty=0.125),
               drums(bars, step, intense=True)):
        for (st, sig, _l) in fn: place(buf, sig, st*step)
    mel = [(0,0,12,1),(0,1,13,1),(0,2,12,2),(0,4,15,2),(0,6,14,2),(0,8,12,2),(0,10,10,2),(0,12,8,4)]
    for rep in range(8):
        for (bar,s,nn,ln) in mel:
            place(buf, square(freq(midi_to_name(root+nn+12)), ln*step*0.9, 0.5, 0.18, vib=0.008), ((rep*2+bar)*16+s)*step)
    buf = np.tanh(buf*1.3)*0.8
    return buf

def menu_theme(bpm=104, root=57):
    bars = 12
    prog = ["I","IV","I","V","vi","IV","I","V","I","IV","ii","V"]
    step = 60.0/bpm/4
    buf = np.zeros(int((bars*16*step+1.2)*SR))
    for fn in (layer_bass(root, prog, step, octave=-2, vol=0.22),
               layer_arp(root, prog, step, octave=0, vol=0.10, duty=0.5)):
        for (st, sig, _l) in fn: place(buf, sig, st*step)
    for b in range(bars):
        place(buf, kick(0.45), b*16*step); place(buf, snare(0.16, seed=b), (b*16+8)*step)
    mel = [(0,0,12,3),(0,4,16,3),(0,8,19,4),(0,12,16,4),
           (1,0,17,3),(1,4,16,3),(1,8,12,6),
           (2,0,14,3),(2,4,17,3),(2,8,21,4),(2,12,19,4),
           (3,0,14,4),(3,8,11,6)]
    for rep in range(3):
        for (bar,s,nn,ln) in mel:
            place(buf, square(freq(midi_to_name(root+nn)), ln*step*0.9, 0.25, 0.16, vib=0.004), ((rep*4+bar)*16+s)*step)
    return np.tanh(buf*1.1)*0.8

tracks = {
 "stage": stage_theme(),
 "remix": stage_theme(bpm=120, root=52, prog=("I","V","vi","IV","I","V","IV","V"), intense=False, lead=True),
 "boss":  boss_theme(),
 "menu":  menu_theme(),
}
for name, buf in tracks.items():
    sf.write(f"{MUS}/{name}.ogg", buf, SR, format="OGG", subtype="VORBIS")

# ---------------- SFX ----------------
def sfx(name, buf, gain=0.9):
    buf = np.asarray(buf, dtype=np.float64)
    buf = np.tanh(buf*gain)
    sf.write(f"{SFX}/{name}.ogg", buf, SR, format="OGG", subtype="VORBIS")

# jump: rising square
n = int(0.26*SR); t = np.arange(n)/SR
f = 320 + 620*(t/0.26)**0.6
ph = np.cumsum(f)/SR
sfx("jump", np.where((ph%1)<0.5, 1, -1)*np.exp(-3.0*t)*0.35)

# spin: whoosh (noise sweep + tone)
rng = np.random.default_rng(11)
n = int(0.34*SR); t = np.arange(n)/SR
nz = rng.standard_normal(n)
nz = np.convolve(nz, np.ones(10)/10, mode="same")
sweep = np.sin(2*np.pi*np.cumsum(200+2400*(t/0.34))/SR)*0.25
sfx("spin", (nz*np.exp(-6*t)*0.5 + sweep*np.exp(-2.5*t)))

# hit: punch (low thump + noise crack)
n = int(0.2*SR); t = np.arange(n)/SR
thump = np.sin(2*np.pi*np.cumsum(180*np.exp(-18*t)+60)/SR)*np.exp(-12*t)
rng = np.random.default_rng(3)
crack = rng.standard_normal(n)*np.exp(-45*t)*0.6
sfx("hit", thump*0.8 + crack*0.5)

# hit2 heavier
n = int(0.3*SR); t = np.arange(n)/SR
thump = np.sin(2*np.pi*np.cumsum(140*np.exp(-14*t)+40)/SR)*np.exp(-9*t)
rng = np.random.default_rng(7)
crack = rng.standard_normal(n)*np.exp(-30*t)*0.55
sfx("hit2", thump*0.9 + crack*0.5)

# pop: enemy explode
n = int(0.45*SR); t = np.arange(n)/SR
rng = np.random.default_rng(5)
nz = rng.standard_normal(n)*np.exp(-7*t)
f = 900*np.exp(-6*t)+80
tone = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-8*t)*0.5
sfx("pop", nz*0.7 + tone*0.7)

# ring: two-note chime
def bell(f, dur, vol=0.3):
    n = int(dur*SR); t = np.arange(n)/SR
    return (np.sin(2*np.pi*f*t)+0.4*np.sin(2*np.pi*f*2.01*t)+0.2*np.sin(2*np.pi*f*3*t))*np.exp(-6*t)*vol
a = np.zeros(int(0.3*SR)); b = bell(1318, 0.3); a[:len(b)] += b[:len(a)]
bb = bell(1760, 0.32); a[int(0.07*SR):int(0.07*SR)+len(bb)] += bb[:len(a)-int(0.07*SR)]
sfx("ring", a*1.2)

# hurt: descending buzz
n = int(0.35*SR); t = np.arange(n)/SR
f = 520*np.exp(-2.2*t)+110
ph = np.cumsum(f)/SR
sfx("hurt", (np.where((ph%1)<0.35, 1, -1)*np.exp(-5*t)*0.3))

# dash: fast whoosh
rng = np.random.default_rng(21)
n = int(0.22*SR); t = np.arange(n)/SR
nz = rng.standard_normal(n); nz = np.convolve(nz, np.ones(6)/6, mode="same")
sfx("dash", (nz*np.exp(-11*t)*0.6 + np.sin(2*np.pi*np.cumsum(1200-900*t/0.22)/SR)*np.exp(-9*t)*0.2))

# land
n = int(0.16*SR); t = np.arange(n)/SR
sfx("land", np.sin(2*np.pi*np.cumsum(110*np.exp(-20*t)+50)/SR)*np.exp(-16*t)*0.6)

# voice-ish shout "GO!" — formant-ish stacked squares gliding up
n = int(0.5*SR); t = np.arange(n)/SR
def formant(f0, f1, dur, bw=0.5, vol=0.3):
    tt = np.arange(int(dur*SR))/SR
    f = f0 + (f1-f0)*(tt/dur)
    ph = np.cumsum(f)/SR
    return (np.where((ph%1)<bw,1,-1))*np.exp(-4*tt)*vol
v = np.zeros(int(0.55*SR))
for (start, f0, f1, d, g) in ((0.0, 180, 240, 0.22, 0.5), (0.2, 280, 200, 0.3, 0.4)):
    s = formant(f0, f1, d, 0.45, g)
    i = int(start*SR); v[i:i+len(s)] += s[:len(v)-i]
sfx("go", v*1.1)

# select / menu blip
n = int(0.07*SR); t = np.arange(n)/SR
sfx("select", np.where((np.cumsum(np.full(n, 880.0))/SR % 1) < 0.5, 1, -1)*np.exp(-30*t)*0.28)

# start
n = int(0.4*SR); t = np.arange(n)/SR
seq_ = []
for i, fq in enumerate((523, 659, 784, 1047)):
    ss = np.where((np.cumsum(np.full(int(0.1*SR), float(fq)))/SR % 1) < 0.5, 1, -1)*np.exp(-8*np.arange(int(0.1*SR))/SR)*0.26
    seq_.append(ss)
startbuf = np.zeros(int(0.45*SR))
for i, s in enumerate(seq_):
    off = i*int(0.08*SR); startbuf[off:off+len(s)] += s[:len(startbuf)-off]
sfx("start", startbuf)

print("music:", sorted(os.listdir(MUS)))
print("sfx:", sorted(os.listdir(SFX)))
for f in sorted(os.listdir(MUS)):
    d, sr = sf.read(f"{MUS}/{f}"); print(f, round(len(d)/sr,1), "s")
