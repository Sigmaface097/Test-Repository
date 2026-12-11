"""Software 3D engine on numpy: perspective rasterizer, textures, lights, fog.

No GPU, no OpenGL, no Blender. Everything is computed on the CPU with numpy:
vertices -> camera space -> near clip -> screen -> z-buffered fill with
perspective-correct UVs and per-pixel Blinn-Phong shading.
"""
import numpy as np

F = np.float32


# ---------------------------------------------------------------- matrix math
def T(x, y, z):
    m = np.eye(4, dtype=F)
    m[0, 3], m[1, 3], m[2, 3] = x, y, z
    return m


def S(x, y=None, z=None):
    if y is None:
        y = z = x
    m = np.eye(4, dtype=F)
    m[0, 0], m[1, 1], m[2, 2] = x, y, z
    return m


def Rx(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4, dtype=F)
    m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c
    return m


def Ry(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4, dtype=F)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    return m


def Rz(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4, dtype=F)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    return m


def look_at(eye, target, up=(0, 1, 0)):
    """Right-handed view matrix, camera looks down -Z."""
    eye = np.asarray(eye, F)
    target = np.asarray(target, F)
    up = np.asarray(up, F)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd) + 1e-9
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right) + 1e-9
    tup = np.cross(right, fwd)
    m = np.eye(4, dtype=F)
    m[0, :3], m[1, :3], m[2, :3] = right, tup, -fwd
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def cam_from_angles(eye, yaw, pitch, roll=0.0):
    cp, sp = np.cos(pitch), np.sin(pitch)
    d = np.array([np.cos(yaw) * cp, sp, np.sin(yaw) * cp], F)
    m = look_at(eye, np.asarray(eye, F) + d)
    if roll:
        m = Rz(roll) @ m
    return m


def normal_matrix(model):
    r = model[:3, :3]
    return np.linalg.inv(r).astype(F)


# ------------------------------------------------------------------- geometry
class Mesh:
    """Triangle soup with shared vertices, UVs and smooth normals."""

    def __init__(self, v, f, uv=None):
        self.v = np.asarray(v, dtype=F).reshape(-1, 3)
        self.f = np.asarray(f, dtype=np.int32).reshape(-1, 3)
        n = len(self.v)
        self.uv = np.zeros((n, 2), F) if uv is None else np.asarray(uv, dtype=F).reshape(-1, 2)
        self._n = None

    def normals(self):
        if self._n is not None:
            return self._n
        a = self.v[self.f[:, 1]] - self.v[self.f[:, 0]]
        b = self.v[self.f[:, 2]] - self.v[self.f[:, 0]]
        fn = np.cross(a, b)
        acc = np.zeros_like(self.v)
        for k in range(3):
            np.add.at(acc, self.f[:, k], fn)
        ln = np.linalg.norm(acc, axis=1, keepdims=True) + 1e-9
        self._n = (acc / ln).astype(F)
        return self._n

    def scaled_uv(self, s):
        self.uv = self.uv * s
        return self

    def transformed(self, model):
        m = Mesh(self.v, self.f, self.uv)
        m.v = (self.v @ model[:3, :3].T + model[:3, 3]).astype(F)
        return m


def plane(x0, z0, x1, z1, y=0.0, tiles=1.0):
    v = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    f = [(0, 2, 1), (0, 3, 2)]
    uv = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return Mesh(v, f, np.asarray(uv, F) * tiles)


def box(sx, sy, sz, tile=1.0, center=(0, 0, 0), skip=()):
    """Axis aligned box. `tile` = world units per texture repeat."""
    cx, cy, cz = center
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    verts, faces, uvs = [], [], []

    def quad(p, n, uw, vh):
        i = len(verts)
        verts.extend(p)
        uvs.extend([(0, 0), (uw, 0), (uw, vh), (0, vh)])
        faces.extend([(i, i + 1, i + 2), (i, i + 2, i + 3)])

    s = 1.0 / tile
    if "front" not in skip:  # -Z
        quad([(cx - hx, cy - hy, cz - hz), (cx - hx, cy + hy, cz - hz),
              (cx + hx, cy + hy, cz - hz), (cx + hx, cy - hy, cz - hz)], (0, 0, -1), sx * s, sy * s)
    if "back" not in skip:  # +Z
        quad([(cx + hx, cy - hy, cz + hz), (cx + hx, cy + hy, cz + hz),
              (cx - hx, cy + hy, cz + hz), (cx - hx, cy - hy, cz + hz)], (0, 0, 1), sx * s, sy * s)
    if "left" not in skip:  # -X
        quad([(cx - hx, cy - hy, cz + hz), (cx - hx, cy + hy, cz + hz),
              (cx - hx, cy + hy, cz - hz), (cx - hx, cy - hy, cz - hz)], (-1, 0, 0), sz * s, sy * s)
    if "right" not in skip:  # +X
        quad([(cx + hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz - hz),
              (cx + hx, cy + hy, cz + hz), (cx + hx, cy - hy, cz + hz)], (1, 0, 0), sz * s, sy * s)
    if "bottom" not in skip:  # -Y
        quad([(cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
              (cx + hx, cy - hy, cz + hz), (cx - hx, cy - hy, cz + hz)], (0, -1, 0), sx * s, sz * s)
    if "top" not in skip:  # +Y
        quad([(cx - hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz + hz),
              (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz)], (0, 1, 0), sx * s, sz * s)
    return Mesh(verts, faces, uvs)


def lathe(profile, segs=32, tile=1.0, close_bottom=True, close_top=True, v_start=0.0):
    """Revolve a (radius, y) profile around Y. UVs in world units."""
    verts, uvs, faces = [], [], []
    n = len(profile)
    circ = 2 * np.pi * max(max(p[0] for p in profile), 1e-4)
    # arc length along profile for V
    vs = [v_start]
    for i in range(1, n):
        dr = profile[i][0] - profile[i - 1][0]
        dy = profile[i][1] - profile[i - 1][1]
        vs.append(vs[-1] + float(np.hypot(dr, dy)))
    for i in range(n):
        r, y = profile[i]
        for j in range(segs + 1):
            a = 2 * np.pi * j / segs
            verts.append((r * np.cos(a), y, r * np.sin(a)))
            uvs.append((circ * j / segs / tile, vs[i] / tile))
    for i in range(n - 1):
        for j in range(segs):
            a = i * (segs + 1) + j
            b = a + segs + 1
            faces.append((a, b, b + 1))
            faces.append((a, b + 1, a + 1))
    if close_bottom:
        c = len(verts)
        verts.append((0, profile[0][1], 0))
        uvs.append((0, 0))
        for j in range(segs):
            a = j
            faces.append((a, c, a + 1))
    if close_top:
        c = len(verts)
        verts.append((0, profile[-1][1], 0))
        uvs.append((0, 0))
        base = (n - 1) * (segs + 1)
        for j in range(segs):
            a = base + j
            faces.append((a + 1, c, a))
    return Mesh(verts, faces, uvs)


def sphere(radius=1.0, segs=24, rings=16, tile=1.0, squash=(1, 1, 1)):
    verts, uvs, faces = [], [], []
    for i in range(rings + 1):
        v = i / rings
        phi = v * np.pi
        for j in range(segs + 1):
            u = j / segs
            th = u * 2 * np.pi
            x = np.sin(phi) * np.cos(th) * radius * squash[0]
            y = np.cos(phi) * radius * squash[1]
            z = np.sin(phi) * np.sin(th) * radius * squash[2]
            verts.append((x, y, z))
            uvs.append((u * 2 * np.pi * radius / tile, v * np.pi * radius / tile))
    for i in range(rings):
        for j in range(segs):
            a = i * (segs + 1) + j
            b = a + segs + 1
            faces.append((a, a + 1, b + 1))
            faces.append((a, b + 1, b))
    return Mesh(verts, faces, uvs)


def cylinder(r0, r1, h, segs=24, tile=1.0, caps=True):
    prof = [(r0, 0.0), (r1, h)]
    return lathe(prof, segs, tile, close_bottom=caps, close_top=caps)


# ------------------------------------------------------------------ materials
class Mat:
    def __init__(self, tex, spec=0.15, shin=24.0, emis=0.0, rim=0.0,
                 tint=(1, 1, 1), texscale=1.0, wrap=0.35, fresnel=0.0):
        self.tex = tex
        self.spec = spec
        self.shin = shin
        self.emis = emis
        self.rim = rim
        self.tint = np.asarray(tint, F)
        self.texscale = texscale
        self.wrap = wrap
        self.fresnel = fresnel


def solid(rgb, size=8):
    a = np.empty((size, size, 3), F)
    a[:] = np.asarray(rgb, F)
    return a


def clip_mesh(mesh, keep):
    """Keep only faces whose centroid satisfies `keep(centroid) -> bool`."""
    cen = mesh.v[mesh.f].mean(axis=1)
    sel = np.array([bool(keep(c)) for c in cen])
    m = Mesh(mesh.v, mesh.f[sel], mesh.uv)
    return m


def ring(r_in, r_out, y, segs=40, tile=1.0):
    """Flat annulus in the XZ plane (for seat rings, water surface, etc.)."""
    verts, uvs, faces = [], [], []
    for j in range(segs + 1):
        a = 2 * np.pi * j / segs
        c, s = np.cos(a), np.sin(a)
        verts.append((r_in * c, y, r_in * s))
        verts.append((r_out * c, y, r_out * s))
        uvs.append((r_in * a / tile, 0))
        uvs.append((r_out * a / tile, 1))
    for j in range(segs):
        a = j * 2
        faces.append((a, a + 3, a + 1))
        faces.append((a, a + 2, a + 3))
    return Mesh(verts, faces, uvs)
