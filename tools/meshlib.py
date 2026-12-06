"""Процедурные 3D-модели юнитов + офлайн-рендер для визуальной проверки.

Оси: Y вверх, +X вперёд, +Z вправо.
UV считаются в мировых единицах: одна плитка текстуры = TILE метров,
поэтому панели на всех деталях одного размера.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TILE = 3.0  # метров на одну плитку текстуры

# имя: (цвет, тип)  тип: metal | glow | rubber | flat | grid | glass
MATERIALS: dict[str, tuple[tuple[float, float, float], str]] = {
    "hull": ((0.47, 0.48, 0.49), "metal"),
    "hull_light": ((0.60, 0.61, 0.62), "metal"),
    "hull_dark": ((0.28, 0.30, 0.34), "metal"),
    "tread": ((0.15, 0.16, 0.18), "rubber"),
    "wheel": ((0.115, 0.120, 0.130), "rubber"),
    "metal": ((0.68, 0.70, 0.74), "metal"),
    "barrel": ((0.34, 0.36, 0.40), "metal"),
    "gun": ((0.33, 0.345, 0.365), "smooth"),
    "team": ((0.16, 0.80, 0.66), "glow"),
    "team_dark": ((0.09, 0.34, 0.30), "metal"),
    "glass": ((0.30, 0.72, 0.90), "glass"),
    "warn": ((0.86, 0.64, 0.16), "metal"),
    "ground": ((0.165, 0.172, 0.195), "grid"),
    "shadow": ((0.140, 0.148, 0.166), "flat"),
    "shadow_soft": ((0.156, 0.164, 0.184), "flat"),
}


@dataclass
class Mesh:
    verts: list[tuple[float, float, float]] = field(default_factory=list)
    faces: list[tuple[tuple[int, int, int], str]] = field(default_factory=list)
    uvs: list[tuple[float, float]] = field(default_factory=list)

    def add(self, other: "Mesh", mat: str | None = None) -> "Mesh":
        base = len(self.verts)
        self.verts.extend(other.verts)
        self.uvs.extend(other.uvs)
        for (a, b, c), m in other.faces:
            self.faces.append(((a + base, b + base, c + base), mat or m))
        return self

    def translated(self, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> "Mesh":
        return Mesh([(x + dx, y + dy, z + dz) for x, y, z in self.verts],
                    list(self.faces), list(self.uvs))

    def mirrored_z(self) -> "Mesh":
        return Mesh([(x, y, -z) for x, y, z in self.verts],
                    [(tuple(reversed(idx)), m) for idx, m in self.faces],
                    list(self.uvs))


# --------------------------------------------------------------------------
# примитивы
# --------------------------------------------------------------------------

def _norm(v):
    x, y, z = v
    ln = math.sqrt(x * x + y * y + z * z) or 1.0
    return (x / ln, y / ln, z / ln)


def _quad(mesh: Mesh, p0, p1, p2, p3, mat: str) -> None:
    """Квад с UV по фактическим размерам сторон (мировые единицы)."""
    base = len(mesh.verts)
    mesh.verts.extend([p0, p1, p2, p3])
    du = math.dist(p0, p1) / TILE
    dv = math.dist(p0, p3) / TILE
    mesh.uvs.extend([(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)])
    mesh.faces.append(((base, base + 1, base + 2), mat))
    mesh.faces.append(((base, base + 2, base + 3), mat))


def box(sx: float, sy: float, sz: float, mat: str = "hull") -> Mesh:
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    m = Mesh()
    # верх, низ (обход против часовой, если смотреть сверху)
    _quad(m, (-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), mat)
    _quad(m, (-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz), mat)
    # перед, корма
    _quad(m, (hx, -hy, -hz), (hx, -hy, hz), (hx, hy, hz), (hx, hy, -hz), mat)
    _quad(m, (-hx, -hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (-hx, -hy, hz), mat)
    # борта
    _quad(m, (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), mat)
    _quad(m, (-hx, -hy, hz), (-hx, hy, hz), (hx, hy, hz), (hx, -hy, hz), mat)
    return m


def frustum(back_w: float, back_h: float, front_w: float, front_h: float,
            length: float, mat: str = "hull", front_drop: float = 0.0,
            back_drop: float = 0.0) -> Mesh:
    """Усечённая пирамида вдоль X: лобовая броня/скошенная деталь.

    Собирается из 8 вершин — без пересекающихся граней, как было с "клином".
    """
    bx, fx = -length / 2, length / 2
    by0, by1 = -back_h / 2 + back_drop, back_h / 2 + back_drop
    fy0, fy1 = -front_h / 2 + front_drop, front_h / 2 + front_drop
    bw, fw = back_w / 2, front_w / 2
    # 0..3 — задняя плоскость, 4..7 — передняя
    v = [
        (bx, by0, -bw), (bx, by0, bw), (bx, by1, bw), (bx, by1, -bw),
        (fx, fy0, -fw), (fx, fy0, fw), (fx, fy1, fw), (fx, fy1, -fw),
    ]
    m = Mesh()
    m.verts.extend(v)
    m.uvs.extend([(0.0, 0.0)] * 8)
    quads = [
        ((3, 2, 1, 0), mat),  # корма
        ((4, 5, 6, 7), mat),  # лоб
        ((0, 1, 5, 4), mat),  # низ
        ((3, 7, 6, 2), mat),  # верх
        ((0, 4, 7, 3), mat),  # левый борт
        ((1, 2, 6, 5), mat),  # правый борт
    ]
    for idx, mm in quads:
        a, b, c, d = idx
        du = math.dist(v[a], v[b]) / TILE
        dv = math.dist(v[a], v[d]) / TILE
        base = len(m.verts)
        m.verts.extend([v[a], v[b], v[c], v[d]])
        m.uvs.extend([(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)])
        m.faces.append(((base, base + 1, base + 2), mm))
        m.faces.append(((base, base + 2, base + 3), mm))
    return m


def cyl(radius: float, length: float, segments: int = 12, axis: str = "x",
        mat: str = "metal") -> Mesh:
    m = Mesh()
    rings = []
    for end in (-1, 1):
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            u, v = radius * math.cos(a), radius * math.sin(a)
            p = {"x": (end * length / 2, u, v),
                 "y": (u, end * length / 2, v),
                 "z": (u, v, end * length / 2)}[axis]
            ring.append(len(m.verts))
            m.verts.append(p)
            m.uvs.append((i / segments * 2 * math.pi * radius / TILE, 0.0))
        rings.append(ring)
    for i in range(segments):
        j = (i + 1) % segments
        a, b = rings[0][i], rings[1][i]
        c, d = rings[1][j], rings[0][j]
        _quad(m, m.verts[a], m.verts[b], m.verts[c], m.verts[d], mat)
    for ring, sgn in ((rings[0], -1), (rings[1], 1)):
        center = len(m.verts)
        m.verts.append({"x": (sgn * length / 2, 0, 0),
                        "y": (0, sgn * length / 2, 0),
                        "z": (0, 0, sgn * length / 2)}[axis])
        m.uvs.append((0.5, 0.5))
        for i in range(segments):
            j = (i + 1) % segments
            if sgn > 0:
                m.faces.append(((center, ring[i], ring[j]), mat))
            else:
                m.faces.append(((center, ring[j], ring[i]), mat))
    return m


def prism(radius: float, height: float, sides: int = 6, mat: str = "hull",
          phase: float = 0.0) -> Mesh:
    m = Mesh()
    ang = [phase + 2 * math.pi * i / sides for i in range(sides)]
    bot = [(radius * math.cos(a), -height / 2, radius * math.sin(a)) for a in ang]
    top = [(radius * math.cos(a), height / 2, radius * math.sin(a)) for a in ang]
    for i in range(sides):
        j = (i + 1) % sides
        _quad(m, bot[i], bot[j], top[j], top[i], mat)
    cb = len(m.verts)
    m.verts.append((0, -height / 2, 0))
    m.uvs.append((0.5, 0.5))
    ct = len(m.verts)
    m.verts.append((0, height / 2, 0))
    m.uvs.append((0.5, 0.5))
    for i in range(sides):
        j = (i + 1) % sides
        base = len(m.verts)
        m.verts.extend([(0, height / 2, 0), top[i], top[j]])
        m.uvs.extend([(0.5, 0.5), (0, 0), (1, 0)])
        m.faces.append(((base, base + 1, base + 2), mat))
    return m


def ground_disc(r: float = 40.0, seg: int = 48, y: float = 0.0,
                mat: str = "ground") -> Mesh:
    """Пол: веер из мелких треугольников (большой квад отсекался у камеры)."""
    m = Mesh()
    verts = [(0.0, y, 0.0)]
    for i in range(seg):
        a = 2 * math.pi * i / seg
        verts.append((math.cos(a) * r, y, math.sin(a) * r))
    m.verts.extend(verts)
    m.uvs.extend([(0.0, 0.0)] + [(math.cos(2 * math.pi * i / seg) * r / TILE,
                                  math.sin(2 * math.pi * i / seg) * r / TILE)
                                 for i in range(seg)])
    for i in range(seg):
        m.faces.append(((0, 1 + i, 1 + (i + 1) % seg), mat))
    return m


def plane(w: float, d: float, y: float = 0.0, mat: str = "ground") -> Mesh:
    m = Mesh()
    _quad(m, (-w / 2, y, -d / 2), (w / 2, y, -d / 2),
          (w / 2, y, d / 2), (-w / 2, y, d / 2), mat)
    return m


# --------------------------------------------------------------------------
# текстура
# --------------------------------------------------------------------------

def make_texture(size: int = 512, seed: int = 5) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = np.empty((size, size, 3), dtype=np.float32)
    base[..., 0] = 0.62
    base[..., 1] = 0.645
    base[..., 2] = 0.68
    base += rng.normal(0.0, 0.008, (size, size, 1)).astype(np.float32)

    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)

    # крупные панели: 2x2 плитки на текстуру
    for x in (0, size // 2):
        d.line([(x, 0), (x, size)], fill=(96, 100, 108), width=3)
    for y in (0, size // 2):
        d.line([(0, y), (size, y)], fill=(96, 100, 108), width=3)
    # мелкие швы
    for x in (size // 4, 3 * size // 4):
        d.line([(x, 0), (x, size)], fill=(120, 124, 132), width=1)
    for y in (size // 4, 3 * size // 4):
        d.line([(0, y), (size, y)], fill=(120, 124, 132), width=1)

    # заклёпки вдоль швов
    for x in (0, size // 2, size - 1):
        for y in range(10, size, 26):
            d.ellipse([x - 3, y - 3, x + 2, y + 2], fill=(150, 154, 160))
    for y in (0, size // 2, size - 1):
        for x in range(10, size, 26):
            d.ellipse([x - 3, y - 3, x + 2, y + 2], fill=(142, 146, 152))

    # царапины
    for _ in range(90):
        x0, y0 = int(rng.integers(0, size)), int(rng.integers(0, size))
        ln = int(rng.integers(6, 30))
        val = int(rng.integers(165, 225))
        d.line([(x0, y0), (x0 + ln, y0 + int(rng.integers(-2, 3)))],
               fill=(val, val, val), width=1)

    # едва заметные пятна камуфляжа-«запылённости»
    overlay = Image.new("RGB", (size, size), (0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for _ in range(7):
        x0, y0 = int(rng.integers(0, size)), int(rng.integers(0, size))
        r = int(rng.integers(40, 80))
        od.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=(14, 14, 12))
    overlay = overlay.filter(ImageFilter.GaussianBlur(18))
    arr = np.asarray(img, dtype=np.float32)
    ov = np.asarray(overlay, dtype=np.float32)
    arr = np.clip(arr - ov, 0, 255)
    img = Image.fromarray(arr.astype(np.uint8), "RGB")

    return img.filter(ImageFilter.GaussianBlur(0.5))


# --------------------------------------------------------------------------
# рендер
# --------------------------------------------------------------------------

def look_at(eye, target, up=(0.0, 1.0, 0.0)) -> np.ndarray:
    eye = np.asarray(eye, dtype=np.float32)
    target = np.asarray(target, dtype=np.float32)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.asarray(up, dtype=np.float32))
    right /= np.linalg.norm(right)
    true_up = np.cross(right, fwd)
    return np.stack([right, true_up, fwd])


LIGHTS = [np.array([-0.38, 0.78, 0.48], dtype=np.float32),
          np.array([0.66, 0.38, -0.50], dtype=np.float32)]


def _grid_shade(uv: np.ndarray) -> np.ndarray:
    """Тонкие линии каждую плитку — пол."""
    f = uv - np.floor(uv)
    line = np.minimum(f, 1.0 - f)
    edge = (line < 0.03).astype(np.float32).max(axis=-1)
    return 1.0 - edge * 0.42


def render(pieces, tex: Image.Image, size=(560, 420), yaw: float = 34.0,
           pitch: float = 17.0, dist: float = 9.0, fov: float = 30.0,
           center=(0.2, 1.1, 0.0), background=(16, 18, 24),
           ground: bool = True, ss: int = 2) -> Image.Image:
    W, H = size[0] * ss, size[1] * ss
    color = np.empty((H, W, 3), dtype=np.float32)
    color[:] = np.array(background, dtype=np.float32) / 255.0
    # мягкий градиент фона
    grad = np.linspace(1.55, 0.85, H, dtype=np.float32)[:, None, None]
    color *= grad
    zbuf = np.full((H, W), np.inf, dtype=np.float32)

    tex_np = np.asarray(tex.convert("RGB"), dtype=np.float32) / 255.0
    th, tw = tex_np.shape[:2]

    yaw_r, pitch_r = math.radians(yaw), math.radians(pitch)
    eye = np.array([
        center[0] + dist * math.cos(pitch_r) * math.cos(yaw_r),
        center[1] + dist * math.sin(pitch_r),
        center[2] + dist * math.cos(pitch_r) * math.sin(yaw_r),
    ], dtype=np.float32)
    cam = look_at(eye, center)
    f = 1.0 / math.tan(math.radians(fov) / 2)

    scene = []
    if ground:
        scene.append(("ground", ground_disc(40.0, 48, 0.0, "ground"), None))

    scene.extend(pieces)

    tris = []
    for item in scene:
        mesh, mat4 = item[-2], item[-1]
        v = np.asarray(mesh.verts, dtype=np.float32)
        if mat4 is not None:
            vh = np.concatenate([v, np.ones((len(v), 1), dtype=np.float32)], axis=1)
            v = (vh @ np.asarray(mat4, dtype=np.float32).T)[:, :3]
        uv = np.asarray(mesh.uvs, dtype=np.float32)
        for (a, b, c), mat in mesh.faces:
            tris.append((v[a], v[b], v[c], uv[a], uv[b], uv[c], mat))

    for (p0, p1, p2, uv0, uv1, uv2, mat) in tris:
        n = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            continue
        n /= ln
        base_color, kind = MATERIALS.get(mat, ((0.5, 0.5, 0.5), "metal"))
        base_color = np.asarray(base_color, dtype=np.float32)

        view_dir = p0 - eye
        view_dir /= np.linalg.norm(view_dir)
        if float(np.dot(n, view_dir)) > 0:  # нормаль к камере
            n = -n

        shade = 0.30
        for i, l in enumerate(LIGHTS):
            d = float(np.dot(n, l / np.linalg.norm(l)))
            shade += max(0.0, d) * (0.72 if i == 0 else 0.34)
        shade = min(1.55, shade)

        pts = []
        bad = False
        for p in (p0, p1, p2):
            rel = p - eye
            cx, cy, cz = rel @ cam.T
            if cz <= 0.05:
                bad = True
                break
            pts.append(((f * cx / cz) * (H / 2) * 0.9 + W / 2,
                        -(f * cy / cz) * (H / 2) * 0.9 + H / 2, cz))
        if bad:
            continue

        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = pts
        minx = int(max(0, min(x0, x1, x2)))
        maxx = int(min(W - 1, max(x0, x1, x2)))
        miny = int(max(0, min(y0, y1, y2)))
        maxy = int(min(H - 1, max(y0, y1, y2)))
        if minx > maxx or miny > maxy:
            continue
        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(denom) < 1e-9:
            continue

        X, Y = np.meshgrid(np.arange(minx, maxx + 1, dtype=np.float32) + 0.5,
                           np.arange(miny, maxy + 1, dtype=np.float32) + 0.5)
        w0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / denom
        w1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / denom
        w2 = 1.0 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not inside.any():
            continue
        z = w0 * z0 + w1 * z1 + w2 * z2
        sub_z = zbuf[miny:maxy + 1, minx:maxx + 1]
        mask = inside & (z < sub_z)
        if not mask.any():
            continue

        U = w0 * uv0[0] + w1 * uv1[0] + w2 * uv2[0]
        V = w0 * uv0[1] + w1 * uv1[1] + w2 * uv2[1]

        if kind == "glow":
            col = base_color[None, None, :] * (0.95 + 0.12 * np.sin(X[..., None] * 0.08))
        elif kind == "flat":
            col = base_color[None, None, :] * 1.0
        elif kind in ("rubber", "smooth"):
            col = base_color[None, None, :] * shade
        elif kind == "glass":
            col = (base_color + 0.25 * (1.0 - shade))[None, None, :]
        elif kind == "grid":
            g = _grid_shade(np.stack([U, V], axis=-1))
            col = base_color[None, None, :] * shade * g[..., None]
        else:
            tx = (np.clip(U, 0, 0.999) * (tw - 1)).astype(np.int32)
            ty = (np.clip(V, 0, 0.999) * (th - 1)).astype(np.int32)
            texcol = tex_np[ty, tx]
            col = texcol * base_color[None, None, :] * 1.45 * shade

        col = np.broadcast_to(col, mask.shape + (3,))
        sub = color[miny:maxy + 1, minx:maxx + 1]
        sub[mask] = np.clip(col[mask], 0, 1)
        sub_z[mask] = z[mask]

    if ground:
        color = _blob_shadow(color, eye, cam, f, W, H, center)

    img = Image.fromarray((np.clip(color, 0, 1) * 255).astype(np.uint8), "RGB")
    if ss != 1:
        img = img.resize(size, Image.LANCZOS)
    return img


def _blob_shadow(color: np.ndarray, eye, cam, f: float, W: int, H: int,
                 center) -> np.ndarray:
    """Мягкая тень: круг на земле, спроецированный в экран."""
    cx, _, cz = center
    ring = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        p = np.array([cx + math.cos(a) * 3.1, 0.01, cz + math.sin(a) * 1.7],
                     dtype=np.float32)
        rel = p - eye
        sx_, sy_, sz_ = rel @ cam.T
        if sz_ <= 0.05:
            return color
        ring.append(((f * sx_ / sz_) * (H / 2) * 0.9 + W / 2,
                     -(f * sy_ / sz_) * (H / 2) * 0.9 + H / 2))

    mask_img = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask_img).polygon(ring, fill=255)
    mask = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(max(2, W // 90))),
                      dtype=np.float32) / 255.0
    if mask.max() <= 0:
        return color
    # центр тени -> ярче затемнение
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    mx = sum(p[0] for p in ring) / len(ring)
    my = sum(p[1] for p in ring) / len(ring)
    rad = max(8.0, (max(p[0] for p in ring) - min(p[0] for p in ring)) / 2)
    dist = np.sqrt((xs - mx) ** 2 + ((ys - my) * 1.6) ** 2) / rad
    falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 0.7
    darken = 1.0 - 0.72 * (mask * falloff)
    return color * darken[..., None]


def tile(images, labels=None, pad: int = 8, cols: int = 2,
         background=(11, 12, 16)) -> Image.Image:
    rows = (len(images) + cols - 1) // cols
    w, h = images[0].size
    canvas = Image.new("RGB", (cols * w + pad * (cols + 1),
                               rows * h + pad * (rows + 1)), background)
    for i, img in enumerate(images):
        r, c = divmod(i, cols)
        canvas.paste(img, (pad + c * (w + pad), pad + r * (h + pad)))
    if labels:
        d = ImageDraw.Draw(canvas)
        for i, text in enumerate(labels):
            r, c = divmod(i, cols)
            d.text((pad + c * (w + pad) + 6, pad + r * (h + pad) + 4),
                   text, fill=(140, 200, 255))
    return canvas


def export_obj(pieces, path: str) -> None:
    lines = ["# generated by tools/meshlib.py"]
    off = 1
    for item in pieces:
        name, mesh, mat4 = item[0], item[1], item[2]
        lines.append(f"o {name}")
        v = np.asarray(mesh.verts, dtype=np.float32)
        if mat4 is not None:
            vh = np.concatenate([v, np.ones((len(v), 1), dtype=np.float32)], axis=1)
            v = (vh @ np.asarray(mat4, dtype=np.float32).T)[:, :3]
        lines += [f"v {x:.4f} {y:.4f} {z:.4f}" for x, y, z in v]
        lines += [f"vt {u:.4f} {w:.4f}" for u, w in mesh.uvs]
        for (a, b, c), mat in mesh.faces:
            lines.append(f"usemtl {mat}")
            lines.append(f"f {a+off}/{a+off} {b+off}/{b+off} {c+off}/{c+off}")
        off += len(mesh.verts)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
