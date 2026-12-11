"""Director: builds every frame of the episode and pipes it into ffmpeg."""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from engine.render import Camera, Item, Lights, Renderer
from engine import post, sky
from engine.core import T, Rx, Ry, Rz, S as Sc
from world import city, toilet, hand

FPS = 24
W, H = int(os.environ.get('PW', 960)), int(os.environ.get('PH', 540))
SS = 2  # sky is rendered at 1/SS resolution

L = Lights(fog_density=0.0075, sun_dir=(-0.42, 0.72, -0.38), sun=(1.45, 1.30, 1.06),
           amb=0.62, sky=(0.30, 0.42, 0.66), ground=(0.16, 0.13, 0.11),
           fog=(0.64, 0.70, 0.78), rim=(0.55, 0.72, 1.0), rim_power=0.28,
           fill_dir=(0.55, 0.30, -0.75), fill=(0.30, 0.40, 0.60))

R = Renderer(W, H, fov=62)

CITY = city.build()
TOILET = [toilet.build(1.0, sing=s / 6.0) for s in range(7)]

# ------------------------------------------------------------------ timeline
T_BOOT = 0.0
T_WALK = 2.6
T_SPOT = 9.0        # toilet spotted far down the street
T_CHARGE = 13.0     # it starts running at the camera
T_HIT = 21.0        # it slams into the camera
T_PUNCH = [22.3, 24.1, 25.9]
T_DEATH = 27.4
T_FALL = 28.2
T_END = 33.0
DUR = 38.0


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 3


def nsin(t, seed=0.0, a=1.0, b=2.3, c=4.7):
    return (math.sin(t * a + seed) * 0.6 + math.sin(t * b + seed * 1.7) * 0.3
            + math.sin(t * c + seed * 2.9) * 0.1)


# --------------------------------------------------------------- camera path
def cam_state(t):
    """-> eye, yaw, pitch, roll, fov, shake amplitude."""
    # walking forward along the street
    walk = smooth((t - T_WALK) / (T_CHARGE - T_WALK))
    z = -7.5 + 9.4 * walk
    x = 0.55 - 0.35 * walk
    eye_y = 1.62

    # step bob (two steps per second)
    step_rate = 2.05
    bob = math.sin(t * step_rate * 2 * math.pi) * 0.022 * (1 - smooth((t - T_CHARGE) / 2))
    sway = nsin(t * 0.9, 1.3) * 0.012

    yaw = 1.50 + math.sin(t * 0.41) * 0.045 + nsin(t * 1.7, 0.4) * 0.006
    pitch = -0.055 + math.sin(t * 0.53 + 1.0) * 0.022
    roll = nsin(t * 0.7, 2.1) * 0.012

    shake = 0.0
    # spotted: the camera leans in a little
    if t > T_SPOT:
        k = smooth((t - T_SPOT) / 1.4)
        pitch += 0.012 * k

    # charge: backpedal + nervous wobble
    if t > T_CHARGE:
        c = smooth((t - T_CHARGE) / 3.0)
        z -= 0.55 * c
        shake += 0.35 * c

    # impact: hard jolt, then the cameraman settles into a combat stance
    if t > T_HIT:
        d = t - T_HIT
        kick = math.exp(-d * 4.0)
        pitch = -0.245 + kick * (0.30 + math.sin(d * 33.0) * 0.10)
        eye_y = 1.46 - kick * 0.16
        roll += kick * 0.14
        z += math.exp(-d * 3.2) * 0.30
        shake += kick * 1.3

    # punches: sharp kicks timed with each blow
    for i, tp in enumerate(T_PUNCH):
        d = t - (tp + 0.14)
        if d > 0:
            k = math.exp(-d * 7.0)
            pitch -= k * 0.045
            roll += k * (0.05 if i % 2 == 0 else -0.05)
            shake += k * 0.55

    # death: step back, breathe, then lower the camera
    if t > T_DEATH:
        d = t - T_DEATH
        z -= smooth(d / 2.6) * 0.85
        pitch -= smooth((d - 1.6) / 2.0) * 0.10
        eye_y -= smooth((d - 1.2) / 2.6) * 0.10

    if t > T_END - 1.0:
        pitch -= smooth((t - (T_END - 1.0)) / 1.0) * 0.05

    # slow zoom while the thing is spotted at the end of the street
    zoom = 0.0
    if T_SPOT - 0.5 < t < T_CHARGE + 1.0:
        zoom = smooth((t - (T_SPOT - 0.5)) / 2.0) * (1 - smooth((t - T_CHARGE) / 1.2))
    shake_active = shake
    eye = np.array([x + sway, eye_y + bob, z], np.float32)
    return eye, yaw, pitch, roll, 62.0 - 9.0 * zoom, shake_active


def apply_shake(eye, yaw, pitch, roll, amp, t):
    if amp <= 0.001:
        return eye, yaw, pitch, roll
    a = amp * 0.022
    eye = eye + np.array([nsin(t * 11, 0.7) * a * 0.5,
                          nsin(t * 13, 2.2) * a * 0.4,
                          nsin(t * 9, 4.1) * a * 0.2], np.float32)
    yaw += nsin(t * 12, 1.1) * a * 0.9
    pitch += nsin(t * 14, 3.3) * a * 0.7
    roll += nsin(t * 10, 5.0) * a * 0.6
    return eye, yaw, pitch, roll


# --------------------------------------------------------------- toilet path
def toilet_state(t):
    """-> world matrix, sing amount, dead flag."""
    # idle far away, then charges at the camera
    if t < T_CHARGE:
        z = 34.0
        x = -0.2
        hop = 0.0
    elif t < T_HIT:
        u = (t - T_CHARGE) / (T_HIT - T_CHARGE)
        e = u ** 1.55
        z = 34.0 - (34.0 - 3.35) * e
        x = -0.2 + 0.10 * math.sin(t * 3.0)
        hop = abs(math.sin(t * 7.5)) * 0.30 * min(1.0, u * 3)
    else:
        z = 3.35
        x = 0.05
        hop = 0.0

    sing = 0.55 + 0.45 * abs(math.sin(t * 4.4))
    if t < T_SPOT:
        sing = 0.15
    if t > T_DEATH:
        sing = max(0.0, 0.6 * (1 - smooth((t - T_DEATH) / 0.7)))

    tilt = [0.0, 0.0, 0.0]
    # recoil on each punch
    for i, tp in enumerate(T_PUNCH):
        d = t - (tp + 0.14)
        if d > 0:
            k = math.exp(-d * 4.2)
            tilt[0] += k * (0.42 if i < 2 else 0.30)
            tilt[2] += k * (0.16 if i % 2 == 0 else -0.16)
            tilt[1] += k * 0.10
    # death: limp head, then the whole thing tips over
    fall = 0.0
    if t > T_DEATH:
        tilt[0] += smooth((t - T_DEATH) / 0.9) * 0.45
        tilt[2] += smooth((t - T_DEATH) / 1.1) * 0.30
    if t > T_FALL:
        fall = ease_out(clamp((t - T_FALL) / 1.35)) * 0.11
        if t > T_FALL + 1.35:
            fall += math.exp(-(t - T_FALL - 1.35) * 5.0) * math.sin((t - T_FALL - 1.35) * 21) * 0.015
    return z, x, hop, sing, tilt, fall


def toilet_items(t):
    z, x, hop, sing, tilt, fall = toilet_state(t)
    vi = int(round(sing * 6))
    vi = max(0, min(6, vi))
    base = np.matmul(T(x, hop, z), np.matmul(Ry(math.pi + 0.04), Sc(1.45)))
    # tip over around the base
    if fall:
        base = np.matmul(base, np.matmul(Rx(-fall * 0.75), Rz(fall * 0.45)))
    head = np.matmul(T(0, 0.66, 0), np.matmul(Rz(tilt[2]), Rx(-tilt[0])))
    head = np.matmul(head, T(0, -0.66, 0))
    items = []
    for mesh, mat, m in TOILET[vi]:
        mm = np.matmul(head, m) if True else m
        items.append(Item(mesh, np.matmul(base, mm), mat))
    return items


# ------------------------------------------------------------- cameraman arm
def cam_world_matrix(cam):
    """Maps camera-local (x right, y up, z forward) into world space."""
    v = cam.matrix()
    m = np.eye(4, dtype=np.float32)
    m[:3, 0] = v[0, :3]
    m[:3, 1] = v[1, :3]
    m[:3, 2] = -v[2, :3]
    m[:3, 3] = cam.eye
    return m


def punch_pose(t):
    """Camera-space wrist position + direction for the gloved fist."""
    idle = (np.array([0.34, -0.40, 0.60], np.float32), np.array([-0.30, 0.05, 1.0], np.float32))
    wind = (np.array([0.40, -0.18, 0.36], np.float32), np.array([-0.55, 0.30, 0.6], np.float32))
    hit = (np.array([0.03, -0.11, 0.94], np.float32), np.array([-0.08, 0.06, 1.0], np.float32))
    ret = (np.array([0.26, -0.30, 0.66], np.float32), np.array([-0.35, 0.10, 1.0], np.float32))
    pos, aim = idle[0].copy(), idle[1].copy()
    pos[0] += 0.010 * math.sin(t * 1.7)
    pos[1] += 0.010 * math.sin(t * 2.3)
    for tp in T_PUNCH:
        d = t - tp
        if not (-0.62 < d < 1.10):
            continue
        if d < -0.12:
            u = ease_out((d + 0.62) / 0.50)
            pos = idle[0] * (1 - u) + wind[0] * u
            aim = idle[1] * (1 - u) + wind[1] * u
        elif d < 0.10:
            u = ease_in((d + 0.12) / 0.22)
            pos = wind[0] * (1 - u) + hit[0] * u
            aim = wind[1] * (1 - u) + hit[1] * u
        elif d < 0.26:
            u = smooth((d - 0.10) / 0.16)
            pos = hit[0] * (1 - u * 0.12) + ret[0] * (u * 0.12)
            aim = hit[1] * (1 - u * 0.12) + ret[1] * (u * 0.12)
        else:
            u = smooth((d - 0.26) / 0.84)
            pos = (hit[0] * 0.88 + ret[0] * 0.12) * (1 - u) + ret[0] * u
            aim = (hit[1] * 0.88 + ret[1] * 0.12) * (1 - u) + ret[1] * u
    return pos, aim


# ------------------------------------------------------------------- effects
_rng = np.random.default_rng(11)
DUST = [(_rng.random(), _rng.random(), _rng.random()) for _ in range(90)]


def effects(t, cam):
    sprites = []
    decals = []
    flash = 0.0

    # toilet contact shadow
    z, x, hop, sing, tilt, fall = toilet_state(t)
    d = 0.85
    decals.append({"quad": [(x - d, 0.012, z - d), (x + d, 0.012, z - d),
                            (x + d, 0.012, z + d), (x - d, 0.012, z + d)],
                   "strength": 0.55})
    if t > T_FALL:
        decals.append({"quad": [(x - 1.6, 0.010, z - 0.9), (x + 1.6, 0.010, z - 0.9),
                                (x + 1.6, 0.010, z + 1.9), (x - 1.6, 0.010, z + 1.9)],
                       "strength": 0.35})

    # dust from footsteps / charge
    if T_CHARGE < t < T_HIT + 0.3:
        for (a, b, c) in DUST[:40]:
            ph = (t * (0.7 + c) + a * 10) % 1.0
            px = x + (a - 0.5) * 1.2
            pz = z + (b - 0.5) * 1.2
            sprites.append({"pos": (px, 0.12 + ph * 0.5, pz), "size": 0.16 + ph * 0.3,
                            "color": (0.72, 0.66, 0.56), "alpha": (1 - ph) * 0.30, "gain": 1.0})

    # impact dust at the camera
    for i, tp in enumerate(T_PUNCH):
        d2 = t - (tp + 0.14)
        if 0 < d2 < 1.1:
            k = math.exp(-d2 * 3.0)
            for (a, b, c) in DUST[:26]:
                sprites.append({"pos": (x + (a - 0.5) * 0.9, 1.15 + (b - 0.5) * 0.5,
                                        z + 1.15 + (c - 0.5) * 0.5),
                                "size": 0.05 + a * 0.10, "color": (1.0, 0.97, 0.92),
                                "alpha": k * 0.32, "gain": 1.1})
            flash += k * 0.10

    # impact flash when the toilet slams in
    if t > T_HIT:
        flash += math.exp(-(t - T_HIT) * 6.0) * 0.35

    # ceramic shards after the death
    if t > T_FALL:
        for (a, b, c) in DUST[:30]:
            ph = (t - T_FALL) * (0.6 + c)
            sprites.append({"pos": (x + (a - 0.5) * 2.2, 0.35 + (b * 0.8), z + 1.0 + (c - 0.5) * 1.6),
                            "size": 0.045, "color": (1.0, 1.0, 1.0),
                            "alpha": max(0.0, 0.5 - ph * 0.25), "gain": 1.2})
    return sprites, decals, flash


# ------------------------------------------------------------------- picture
def hud(draw, t, state):
    if t < T_WALK - 0.3:
        return
    w, h = W, H
    green = (150, 255, 170)
    f = post._font(15)
    fs = post._font(12)
    # recording dot
    blink = (int(t * 2) % 2) == 0
    draw.ellipse([26, 22, 38, 34], fill=(255, 60, 50) if blink else (110, 30, 25))
    draw.text((46, 20), "REC", font=f, fill=(255, 255, 255))
    tc = int(t * FPS)
    draw.text((26, 42), f"{tc // (FPS * 60):02d}:{(tc // FPS) % 60:02d}:{tc % FPS:02d}",
              font=fs, fill=green)
    # battery
    draw.rectangle([w - 74, 22, w - 30, 38], outline=(210, 220, 210), width=2)
    draw.rectangle([w - 28, 27, w - 24, 33], fill=(210, 220, 210))
    draw.rectangle([w - 71, 25, w - 71 + int(38 * clamp(0.82 - t * 0.004)), 35],
                   fill=(150, 255, 170))
    draw.text((w - 96, 20), "CAM 01", font=fs, fill=green)
    # focus brackets
    cx, cy, r = w // 2, int(h * 0.46), 44
    col = (235, 245, 235)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, y0 = cx + sx * r, cy + sy * r
            draw.line([x0, y0, x0 - sx * 12, y0], fill=col, width=2)
            draw.line([x0, y0, x0, y0 - sy * 12], fill=col, width=2)
    locked = T_CHARGE - 1.0 < t < T_HIT + 0.5
    if locked:
        draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 80, 70))
        draw.text((cx + 12, cy - 9), "AF", font=fs, fill=(255, 120, 100))
    draw.text((26, h - 34), "POV CAMERAMAN", font=fs, fill=green)


def frame(t, out_img=None):
    eye, yaw, pitch, roll, fov, shake = cam_state(t)
    eye, yaw, pitch, roll = apply_shake(eye, yaw, pitch, roll, shake, t)
    cam = Camera(eye, yaw, pitch, roll, fov)
    R.fov = fov
    R.fx = (W * 0.5) / np.tan(np.radians(fov) * 0.5)
    R.fy = R.fx

    bg = sky.render(cam, W // SS, H // SS, L, seed=3,
                    sun_dir=tuple(L.sun_dir), zeniths=(0.11, 0.24, 0.46),
                    horizon=(0.68, 0.72, 0.78), sun_col=(1.0, 0.86, 0.62), sun_gain=7.0,
                    cloud_col=(0.92, 0.90, 0.88), cloud_cov=0.42)
    bg = np.asarray(Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)).resize(
        (W, H), Image.BILINEAR), np.float32) / 255.0

    items = CITY + toilet_items(t)
    sprites, decals, flash = effects(t, cam)

    # the cameraman's fist only exists when he punches
    cmat = cam_world_matrix(cam)
    for tp in T_PUNCH:
        if tp - 0.55 < t < tp + 1.05:
            pos, aim = punch_pose(t)
            items = items + hand.items(cmat, pos, aim=aim, scale=1.55)

    img = R.render(items, cam, L, sprites=sprites, decals=decals, bg=bg)
    img = post.bloom(img, 0.78, 0.42, 10)
    img = post.tonemap(img, exposure=1.18, contrast=1.16, sat=1.10)
    img *= post.vignette_mask(H, W, 2.0, 0.52)
    img = post.chroma(img, 0.0016 + 0.004 * clamp(shake))

    # flash on hits
    if flash > 0.001:
        img = img * (1 + flash) + np.array([0.08, 0.06, 0.05], np.float32) * flash

    # fade in / out
    if t < T_WALK:
        img *= smooth(t / T_WALK)
    if t > T_END - 2.0:
        img *= 1.0 - smooth((t - (T_END - 2.0)) / 2.0)

    img += post.film_grain(H, W, int(t * FPS) % 7) * 0.026

    # HUD + titles
    def _hud(draw, pl):
        hud(draw, t, None)

    img = post.overlay(img, _hud)

    if t > T_END:
        # title card
        img *= 0.06
        img = post.overlay(img, None, [
            {"text": "SKIBIDI TOILET", "x": W // 2, "y": int(H * 0.38), "size": 46,
             "anchor": "mm", "fill": (240, 240, 240), "stroke": 2,
             "stroke_fill": (200, 60, 50)},
            {"text": "EPISODE 1", "x": W // 2, "y": int(H * 0.48), "size": 26,
             "anchor": "mm", "fill": (200, 200, 200)},
            {"text": "a fan episode rendered 100% in code", "x": W // 2,
             "y": int(H * 0.62), "size": 14, "anchor": "mm", "fill": (150, 150, 150)},
        ])
    if out_img is not None:
        out_img[...] = img
    return img


def main():
    step = int(os.environ.get('STEP', 1))
    seg_a = float(os.environ.get('T_START', 0))
    seg_b = float(os.environ.get('T_END', DUR))
    n_frames = int(DUR * FPS)
    out = sys.argv[1] if len(sys.argv) > 1 else "frames/episode.mp4"
    ffmpeg = None
    try:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ffmpeg = "ffmpeg"
    cmd = [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS // step if step > 1 else FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    import time
    t0 = time.time()
    for i in range(int(seg_a * FPS), min(n_frames, int(seg_b * FPS)), step):
        t = i / FPS
        img = frame(t)
        proc.stdin.write((np.clip(img, 0, 1) * 255).astype(np.uint8).tobytes())
        if i % 12 == 0:
            el = time.time() - t0
            eta = el / (i + 1) * (n_frames - i - 1)
            print(f"frame {i}/{n_frames}  {el:.0f}s  eta {eta/60:.1f} min", flush=True)
    proc.stdin.close()
    proc.wait()
    print("done", out)


if __name__ == "__main__":
    main()
