"""Everything you hear is synthesised from sine waves and noise.

Score, drums, impacts, ambience and the skibidi chant itself.
"""
import math
import numpy as np

SR = 44100
DUR = 38.0
N = int(SR * DUR)
rng = np.random.default_rng(7)

# timeline (seconds) - must match make.py
T_WALK = 2.6
T_SPOT = 9.0
T_CHARGE = 13.0
T_HIT = 21.0
T_PUNCH = [22.3, 24.1, 25.9]
T_DEATH = 27.4
T_FALL = 28.2
T_END = 33.0


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def silence(sec):
    return np.zeros(int(SR * sec), np.float64)


def place(buf, sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0:
        return
    n = min(len(sig), len(buf) - i)
    gl = gain * np.sqrt(0.5 * (1 - pan))
    gr = gain * np.sqrt(0.5 * (1 + pan))
    buf[i:i + n, 0] += sig[:n] * gl
    buf[i:i + n, 1] += sig[:n] * gr


def adsr(n, a=0.005, d=0.1, s=0.5, r=0.1):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    e = np.ones(n) * s
    a_n = min(a_n, n)
    e[:a_n] = np.linspace(0, 1, a_n) if a_n else 1
    dn = min(d_n, n - a_n)
    if dn > 0:
        e[a_n:a_n + dn] = np.linspace(1, s, dn)
    if r_n > 0:
        rn = min(r_n, n)
        e[n - rn:] *= np.linspace(1, 0, rn)
    return e


def fft_filter(x, lo=None, hi=None, slope=2.0, gate=None):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1.0 / (1.0 + (lo / np.maximum(f, 1e-6)) ** (2 * slope))
    if hi:
        g *= 1.0 / (1.0 + (f / hi) ** (2 * slope))
    if gate:
        g = gate(f)
    return np.fft.irfft(X * g, n)


def saw(freq, n, detune=0.0, phase=0.0):
    t = np.arange(n) / SR
    k = 12
    out = np.zeros(n)
    for i in range(1, k + 1):
        out += np.sin(2 * np.pi * freq * i * t * (1 + detune) + phase * i) / i
    return out * 0.5


def sine(freq, n, phase=0.0):
    return np.sin(2 * np.pi * freq * np.arange(n) / SR + phase)


def noise(n):
    return rng.normal(0, 1, n)


def sweep(f0, f1, n, curve=1.0):
    t = np.arange(n) / SR
    T = n / SR
    k = (f1 / f0) ** (1 / max(T, 1e-6))
    # integrable exponential sweep
    ph = 2 * np.pi * f0 * (k ** t - 1) / np.log(k) if abs(k - 1) > 1e-9 else 2 * np.pi * f0 * t
    return np.sin(ph)


# ------------------------------------------------------------------ the drums
def kick(gain=1.0):
    n = int(0.42 * SR)
    body = sine(58, n) * np.exp(-np.arange(n) / (0.085 * SR))
    body += sweep(150, 45, n) * np.exp(-np.arange(n) / (0.045 * SR)) * 0.6
    click = noise(int(0.012 * SR)) * np.exp(-np.arange(int(0.012 * SR)) / (0.002 * SR))
    out = body
    out[:len(click)] += click * 0.5
    return np.tanh(out * 1.6) * gain


def snare(gain=1.0, tone=210):
    n = int(0.30 * SR)
    t = np.arange(n) / SR
    body = sine(tone, n) * np.exp(-t / schema if False else -t / 0.055) * 0.5 if False else \
        np.sin(2 * np.pi * tone * t) * np.exp(-t / 0.055) * 0.5
    nz = fft_filter(noise(n), lo=900, hi=7200) * np.exp(-t / 0.09)
    return np.tanh((body + nz * 0.85) * 1.2) * gain


def hat(gain=1.0, open_=False):
    n = int((0.22 if open_ else 0.055) * SR)
    t = np.arange(n) / SR
    nz = fft_filter(noise(n), lo=6500, hi=15000)
    return nz * np.exp(-t / (0.09 if open_ else 0.016)) * gain


def tom(f0=150, gain=1.0):
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    s = sweep(f0, f0 * 0.55, n) * np.exp(-t / 0.14)
    s += noise(n) * np.exp(-t / 0.02) * 0.25
    return np.tanh(s * 1.3) * gain


def crash(gain=1.0):
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    nz = fft_filter(noise(n), lo=3000, hi=14000)
    return nz * np.exp(-t / 0.5) * gain


def impact(gain=1.0):
    """Punch / slam: sub thump + ceramic crack."""
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    sub = sweep(95, 32, n) * np.exp(-t / 0.16)
    crack = fft_filter(noise(n), lo=1400, hi=9000) * np.exp(-t / 0.05) * 0.9
    ring = np.sin(2 * np.pi * 3200 * t) * np.exp(-t / 0.06) * 0.25
    return np.tanh((sub + crack + ring) * 1.4) * gain


# --------------------------------------------------------------- instruments
def bass_note(freq, dur, gain=1.0):
    n = int(dur * SR)
    s = saw(freq, n) * 0.55 + sine(freq, n) * 0.75 + sine(freq * 0.5, n) * 0.35
    s = fft_filter(s, hi=650, slope=2.0)
    s *= adsr(n, 0.006, 0.09, 0.55, 0.10)
    return np.tanh(s * 1.4) * gain


def pad_note(freq, dur, gain=1.0):
    n = int(dur * SR)
    s = (saw(freq, n, 0.004) + saw(freq * 1.005, n, -0.003) + saw(freq * 2.0, n) * 0.4)
    s = fft_filter(s, lo=120, hi=2600)
    s *= adsr(n, 0.35, 0.6, 0.65, 0.9)
    return s * 0.35 * gain


def stab(notes, dur=0.5, gain=1.0):
    n = int(dur * SR)
    s = np.zeros(n)
    for f in notes:
        s += saw(f, n, 0.003) + saw(f * 1.004, n, -0.002)
    s = fft_filter(s, lo=180, hi=4200)
    s *= adsr(n, 0.004, 0.10, 0.35, 0.28)
    return s * 0.22 * gain


def riser(dur, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = noise(n)
    out = np.zeros(n)
    bands = [(200, 800), (600, 2000), (1500, 5000), (4000, 12000)]
    for i, (lo, hi) in enumerate(bands):
        w = np.clip(1.0 - abs(t / dur - (i + 1) / 5.0) * 2.2, 0, 1)
        out += fft_filter(nz, lo=lo, hi=hi) * w
    tone = sweep(180, 1400, n) * (t / dur) ** 1.5
    return (out * 0.5 + tone * 0.35) * (t / dur) ** 1.2 * gain


def heartbeat(t_gain=1.0):
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    a = np.sin(2 * np.pi * 48 * t) * np.exp(-t / 0.08)
    b = np.sin(2 * np.pi * 42 * (t - 0.22)) * np.exp(-np.maximum(t - 0.22, 0) / 0.07)
    b[t < 0.22] = 0
    return (a + b * 0.8) * t_gain


def reverb(x, decay=1.6, mix=0.35, pre=0.02):
    n_ir = int(decay * SR)
    t = np.arange(n_ir) / SR
    ir = rng.normal(0, 1, n_ir) * np.exp(-t / (decay * 0.35))
    ir = fft_filter(ir, lo=200, hi=8000)
    ir[:int(pre * SR)] = 0
    ir /= np.abs(ir).max() + 1e-9
    size = len(x) + n_ir
    nfft = 1 << (size - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]
    return x * (1 - mix) + wet * mix * 2.0


# ------------------------------------------------------------------- the song
CH = {
    "Dm": [146.83, 174.61, 220.00],
    "Bb": [116.54, 146.83, 174.61],
    "F": [174.61, 220.00, 261.63],
    "C": [130.81, 164.81, 196.00],
    "A": [110.00, 138.59, 164.81],
    "Gm": [98.00, 116.54, 146.83],
}
ROOT = {"Dm": 73.42, "Bb": 58.27, "F": 87.31, "C": 65.41, "A": 55.0, "Gm": 49.0}
PROG = ["Dm", "Dm", "Bb", "C", "Dm", "Dm", "Gm", "A"]


def build_music(buf):
    beat = 0.6  # 100 bpm

    # ---- ambience: wind, distant traffic, mains hum
    n = int(DUR * SR)
    amb = fft_filter(noise(n), lo=40, hi=700) * 0.05
    amb += np.sin(2 * np.pi * 50 * np.arange(n) / SR) * 0.004
    for k in range(6):
        t0 = 1.0 + k * 5.4
        car = fft_filter(noise(int(2.6 * SR)), lo=180, hi=1400)
        car *= np.hanning(len(car)) * 0.05
        place(buf, car, t0, 1.0, pan=(-0.6 if k % 2 else 0.6))
    buf[:, 0] += amb * 0.9
    buf[:, 1] += amb * 0.9

    # ---- drone from the very start
    for k, f in enumerate([36.71, 55.0, 73.42]):
        d = sine(f, int(DUR * SR)) * (0.035 - k * 0.008)
        d *= np.clip(np.linspace(0, 1, len(d)) * 3, 0, 1)
        buf[:, 0] += d
        buf[:, 1] += d

    # ---- tension bed from the spotting
    t = T_SPOT - 0.5
    bar = 0.0
    i = 0
    while t < T_HIT:
        ch = PROG[int(t / (beat * 4)) % len(PROG)]
        for f in CH[ch]:
            place(buf, pad_note(f, beat * 4.2, 1.0), t, 0.16)
        # pulsing bass
        place(buf, bass_note(ROOT[ch], beat * 0.9, 1.0), t, 0.55)
        place(buf, bass_note(ROOT[ch], beat * 0.55, 1.0), t + beat * 0.75, 0.35)
        # tick pattern
        for k in range(8):
            place(buf, hat(1.0), t + k * beat / 2, 0.10 + 0.05 * (k % 2))
        if t > T_CHARGE:
            for k in (0, 2):
                place(buf, kick(1.0), t + k * beat, 0.75)
        i += 1
        t += beat * 4

    # ---- riser into the impact
    place(buf, riser(T_HIT - (T_CHARGE + 1.2), 1.0), T_CHARGE + 1.2, 0.5)
    # heartbeat while it charges
    ht = T_CHARGE
    while ht < T_HIT - 0.4:
        place(buf, heartbeat(1.0), ht, 0.5)
        ht += 1.05 - 0.55 * (ht - T_CHARGE) / (T_HIT - T_CHARGE)

    # ---- the hit
    place(buf, impact(1.6), T_HIT, 1.0)
    place(buf, crash(1.0), T_HIT, 0.5)
    place(buf, tom(90, 1.0), T_HIT + 0.18, 0.6)

    # ---- fight groove
    t = T_HIT
    k = 0
    while t < T_DEATH:
        ch = PROG[(k // 2) % len(PROG)]
        place(buf, kick(1.0), t, 0.85)
        place(buf, snare(1.0), t + beat * 0.5, 0.55)
        place(buf, hat(1.0), t + beat * 0.25, 0.16)
        place(buf, hat(1.0), t + beat * 0.75, 0.16)
        place(buf, bass_note(ROOT[ch], beat * 0.45, 1.0), t, 0.6)
        place(buf, bass_note(ROOT[ch], beat * 0.3, 1.0), t + beat * 0.5, 0.45)
        if k % 4 == 0:
            place(buf, stab(CH[ch], 0.7, 1.0), t, 0.55)
        k += 1
        t += beat

    # ---- a blow for every punch
    for i, tp in enumerate(T_PUNCH):
        place(buf, impact(1.0 + 0.15 * i), tp + 0.14, 0.95)
        place(buf, tom(120 - i * 12, 1.0), tp + 0.18, 0.5)
        place(buf, hat(1.0, open_=True), tp + 0.14, 0.22)
        place(buf, kick(1.0), tp + 0.14, 0.7)

    # ---- death: everything collapses
    place(buf, tom(70, 1.2), T_DEATH, 0.8)
    place(buf, tom(58, 1.2), T_DEATH + 0.42, 0.7)
    place(buf, tom(46, 1.2), T_DEATH + 0.86, 0.6)
    place(buf, crash(1.0), T_FALL, 0.45)
    place(buf, impact(1.3), T_FALL + 1.25, 0.9)

    # ---- title card: a low sad chord
    for f in [73.42, 87.31, 110.0, 146.83]:
        place(buf, pad_note(f, 4.6, 1.0), T_END + 0.4, 0.30)
    place(buf, sine(36.71, int(4.0 * SR)) * adsr(int(4.0 * SR), 0.6, 1.0, 0.6, 1.6), T_END + 0.4, 0.30)
    return buf


# -------------------------------------------------------------- skibidi chant
VOWELS = {
    "i": [(320, 90, 1.0), (2300, 220, 0.55), (3000, 300, 0.3)],
    "e": [(500, 120, 1.0), (1900, 260, 0.55), (2600, 340, 0.25)],
    "o": [(450, 110, 1.0), (820, 200, 0.6), (2500, 320, 0.15)],
    "a": [(730, 130, 1.0), (1100, 220, 0.55), (2500, 340, 0.2)],
    "u": [(320, 100, 1.0), (700, 180, 0.45), (2400, 320, 0.1)],
    "y": [(280, 95, 1.0), (2100, 250, 0.6), (2800, 320, 0.3)],
}
CONS = {"s": (4500, 9000, 0.05), "k": (1800, 4200, 0.025), "b": (200, 900, 0.02),
        "d": (400, 2600, 0.02), "p": (300, 1500, 0.02), "t": (1200, 5000, 0.02),
        "y": (1600, 3200, 0.04), "m": (150, 600, 0.03)}


def syllable(vowel="i", cons=None, dur=0.16, f0=250.0, gain=1.0, bend=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # glottal source with vibrato and a slight downward bend
    f = f0 * (1 + 0.012 * np.sin(2 * np.pi * 5.4 * t)) * (1 - (bend - 1) * t / max(dur, 1e-6))
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = np.zeros(n)
    for k in range(1, 24):
        src += np.sin(k * ph) / k
    src = np.tanh(src * 1.2)
    # formant shaping in the frequency domain
    X = np.fft.rfft(src * np.hanning(n))
    fr = np.fft.rfftfreq(n, 1 / SR)
    env = np.zeros_like(fr)
    for (fc, bw, amp) in VOWELS[vowel]:
        env += amp / (1 + ((fr - fc) / bw) ** 2)
    for (fc, bw, amp) in VOWELS[vowel]:
        pass
    head = np.fft.irfft(X * env, n)
    head /= (np.abs(head).max() + 1e-9)
    head *= adsr(n, 0.008, 0.04, 0.8, 0.05)
    if cons:
        lo, hi, cdur = CONS[cons]
        cn = int(cdur * SR)
        c = fft_filter(rng.normal(0, 1, cn), lo=lo, hi=hi)
        c *= np.linspace(1, 0, cn) ** 1.5
        c /= (np.abs(c).max() + 1e-9)
        head[:cn] += c * 0.55
    return head * gain


def chant_phrase(sylls, f0=250.0, gain=1.0):
    out = []
    for (v, c, d) in sylls:
        out.append(syllable(v, c, d, f0))
        out.append(silence(0.012))
    return np.concatenate(out) if out else silence(0.01)


def _load(path):
    import wave
    w = wave.open(path)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32767.0
    if w.getnchannels() == 2:
        x = x.reshape(-1, 2).mean(axis=1)
    return x


def _trim(x, dur, fade=0.35):
    n = int(dur * SR)
    y = x[:n].copy()
    if len(y) < n:
        y = np.pad(y, (0, n - len(y)))
    f = int(fade * SR)
    if f > 0 and len(y) > f:
        y[-f:] *= np.linspace(1, 0, f)
    e = int(0.01 * SR)
    y[:e] *= np.linspace(0, 1, e)
    return y


def footstep(gain=1.0):
    n = int(0.26 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (70 + 40 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.045)
    gravel = fft_filter(noise(n), lo=900, hi=6000) * np.exp(-t / 0.035) * 0.55
    scuff = fft_filter(noise(n), lo=200, hi=1200) * np.exp(-t / 0.07) * 0.30
    return np.tanh((thump * 0.9 + gravel + scuff) * 1.3) * gain


def ceramic_clack(gain=1.0):
    n = int(0.34 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 520 * t) * np.exp(-t / 0.05) * 0.7
    ring = (np.sin(2 * np.pi * 2350 * t) + 0.6 * np.sin(2 * np.pi * 3700 * t)) * np.exp(-t / 0.06) * 0.35
    thud = np.sin(2 * np.pi * 62 * t) * np.exp(-t / 0.09)
    hit = fft_filter(noise(n), lo=1500, hi=9000) * np.exp(-t / 0.012) * 0.5
    return np.tanh((thud + body + ring + hit) * 1.2) * gain


def flush(gain=1.0):
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    nz = fft_filter(noise(n), lo=300, hi=5200)
    mod = 0.35 + 0.65 * np.abs(np.sin(2 * np.pi * (1.5 + 4 * t) * t))
    rumble = np.sin(2 * np.pi * 90 * t) * 0.25 * np.exp(-t / 0.9)
    return (nz * mod * np.exp(-t / 1.1) * 0.5 + rumble) * gain


def beep(freq=1200, dur=0.06, gain=1.0):
    n = int(dur * SR)
    e = np.exp(-np.arange(n) / (0.02 * SR))
    return np.sin(2 * np.pi * freq * np.arange(n) / SR) * e * gain


def build_foley(buf):
    # camcorder powers on: electronics hiss + REC beep
    hiss = fft_filter(noise(int(1.6 * SR)), lo=2000, hi=12000)
    hiss *= np.linspace(0, 1, len(hiss)) * 0.05
    place(buf, hiss, 0.05, 1.0)
    place(buf, beep(1350, 0.07, 1.0), T_WALK - 0.35, 0.16)

    # footsteps while walking
    t = T_WALK + 0.15
    k = 0
    while t < T_HIT - 0.2:
        slow = 1.0 - 0.35 * clamp((t - T_CHARGE) / (T_HIT - T_CHARGE))
        place(buf, footstep(1.0), t, 0.30 * slow, 0.12 if k % 2 else -0.12)
        t += 0.49 * (1.0 - 0.25 * clamp((t - T_CHARGE) / 8.0))
        k += 1

    # ceramic hops while it charges
    t = T_CHARGE + 0.2
    k = 0
    while t < T_HIT - 0.15:
        dist = max(0.25, 1.0 - (t - T_CHARGE) / (T_HIT - T_CHARGE) * 0.55)
        place(buf, ceramic_clack(1.0), t, 0.34 * dist, 0.16 * math.sin(k * 1.3))
        t += 0.42
        k += 1

    # autofocus lock chirp
    place(buf, beep(2400, 0.035, 1.0), T_CHARGE - 1.05, 0.10)
    place(buf, beep(3100, 0.035, 1.0), T_CHARGE - 0.98, 0.08)

    # the toilet dies: flush + water
    place(buf, flush(1.0), T_DEATH + 0.6, 0.42, -0.15)
    place(buf, flush(1.0), T_FALL + 1.2, 0.30, 0.20)

    # cameraman breathing, close to the mic
    t = T_HIT + 0.4
    while t < T_END - 1.0:
        n = int(0.55 * SR)
        br = fft_filter(noise(n), lo=250, hi=1800) * np.hanning(n) * 0.05
        place(buf, br, t, 0.5, -0.05)
        t += 3.1
    return buf


def build_tts(buf):
    """The chosen TTS performance, pitched up into a skibidi voice."""
    import os
    need = ["voice/v1a.wav", "voice/v1b.wav", "voice/v2x.wav", "voice/v3x.wav", "voice/v4x.wav"]
    if not all(os.path.exists(p) for p in need):
        return buf
    v1a = _load("voice/v1a.wav")
    v1b = _load("voice/v1b.wav")
    v2x = _load("voice/v2x.wav")
    v3x = _load("voice/v3x.wav")
    v4x = _load("voice/v4x.wav")

    # the charge: he sings all the way in
    place(buf, v1a, T_CHARGE + 0.30, 0.62, -0.12)
    place(buf, v1b, T_CHARGE + 3.20, 0.62, 0.10)
    place(buf, v1a, T_CHARGE + 5.95, 0.66, -0.06)
    place(buf, _trim(v2x, 3.2, 0.4), T_CHARGE + 2.20, 0.30, 0.20)

    # yelps when the fists land
    for i, tp in enumerate(T_PUNCH):
        place(buf, _trim(v3x, 0.95, 0.30), tp + 0.15, 0.55, 0.05 * (1 if i % 2 else -1))

    # dying line
    place(buf, v4x, T_DEATH + 0.05, 0.55, -0.08)
    return buf


def build_vocals(buf):
    """The toilet sings 'skibidi dop dop dop yes yes' - all formants, no samples."""
    # charging: an accelerating chant
    t = T_CHARGE + 0.35
    k = 0
    while t < T_HIT - 0.25:
        prog = (t - T_CHARGE) / (T_HIT - T_CHARGE)
        f0 = 235 + 45 * prog
        d = 0.15 - 0.045 * prog
        phrase = [("i", "s", d), ("i", "k", d * 0.8), ("i", "b", d), ("i", "d", d * 0.8),
                  ("o", "d", d), ("o", "p", d * 0.75), ("o", "d", d), ("o", "p", d * 0.75),
                  ("e", "y", d * 1.1), ("e", "s", d)]
        if k % 2 == 1:
            phrase = [("i", "s", d), ("i", "k", d * 0.8), ("i", "b", d), ("i", "d", d * 0.8),
                      ("a", "d", d * 1.2), ("a", "p", d * 0.9), ("y", "y", d * 1.4)]
        sig = chant_phrase(phrase, f0, 1.0)
        pan = 0.15 * np.sin(k * 1.7)
        place(buf, sig, t, 0.16 + 0.06 * prog, pan)
        t += len(sig) / SR + 0.02
        k += 1

    # pain yelps on every punch
    for i, tp in enumerate(T_PUNCH):
        yelp = chant_phrase([("a", "y", 0.16), ("o", None, 0.13)], 300 - i * 25, 1.0)
        place(buf, yelp, tp + 0.16, 0.14, 0.1)

    # death: a long falling note
    dying = chant_phrase([("i", "s", 0.20), ("i", "b", 0.22), ("i", "d", 0.26),
                          ("o", "d", 0.34), ("o", None, 0.42), ("u", None, 0.55)], 250, 1.0)
    # slow it down with a falling pitch by re-rendering with bend
    dying = np.concatenate([syllable("i", "s", 0.20, 240),
                            syllable("i", "b", 0.24, 225),
                            syllable("i", "d", 0.30, 210),
                            syllable("o", "d", 0.40, 190, bend=0.82),
                            syllable("o", None, 0.55, 165, bend=0.7),
                            syllable("u", None, 0.80, 140, bend=0.6)])
    place(buf, dying, T_DEATH + 0.15, 0.16, -0.1)
    buf_size = len(buf)
    return buf


def _smooth(x, win):
    k = np.ones(int(win)) / max(int(win), 1)
    return np.convolve(x, k, mode="same")


def master(buf, target=0.16):
    """Slow compressor so quiet ambience and the fight sit at the same level."""
    mono = np.abs(buf).mean(axis=1)
    env = _smooth(mono, SR * 0.05) + 1e-4
    g = np.clip((target / env) ** 0.75, 0.10, 4.0)
    g = _smooth(g, SR * 0.18)
    buf = buf * g[:, None]
    buf = np.tanh(buf * 1.05) * 0.94
    peak = np.abs(buf).max()
    if peak > 0:
        buf *= 0.95 / peak
    return buf


def main(out="audio.wav"):
    buf = np.zeros((N, 2), np.float64)
    build_music(buf)
    build_vocals(buf)
    build_tts(buf)
    build_foley(buf)

    # fades
    fi = int(T_WALK * SR)
    buf[:fi] *= np.linspace(0, 1, fi)[:, None] ** 0.6
    fo = int(2.6 * SR)
    buf[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.2

    # vocal reverb send for the whole chant region
    a, b = int((T_CHARGE - 0.5) * SR), int((T_DEATH + 2.5) * SR)
    rev = reverb(buf[a:b, 0], 2.2, 0.30)
    buf[a:b, 0] = rev
    rev = reverb(buf[a:b, 1], 2.2, 0.30)
    buf[a:b, 1] = rev

    buf = master(buf)
    # 16 bit wav
    import wave
    pcm = (np.clip(buf, -1, 1) * 32767).astype("<i2")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    rms = float(np.sqrt((buf ** 2).mean()))
    print(f"wrote {out}  dur {DUR}s  rms {rms:.3f}  peak {np.abs(buf).max():.3f}")


if __name__ == "__main__":
    main()
