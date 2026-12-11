"""Rasterizer + camera + lighting."""
import numpy as np

from .core import F, normal_matrix

NEAR = 0.045


class Camera:
    def __init__(self, eye, yaw, pitch, roll=0.0, fov=68.0):
        self.eye = np.asarray(eye, F)
        self.yaw = yaw
        self.pitch = pitch
        self.roll = roll
        self.fov = fov

    def matrix(self):
        cp, sp = np.cos(self.pitch), np.sin(self.pitch)
        d = np.array([np.cos(self.yaw) * cp, sp, np.sin(self.yaw) * cp], F)
        fwd = d / (np.linalg.norm(d) + 1e-9)
        right = np.cross(fwd, np.array([0, 1, 0], F))
        right /= np.linalg.norm(right) + 1e-9
        up = np.cross(right, fwd)
        if self.roll:
            c, s = np.cos(self.roll), np.sin(self.roll)
            right, up = right * c + up * s, -right * s + up * c
        m = np.eye(4, dtype=F)
        m[0, :3], m[1, :3], m[2, :3] = right, up, -fwd
        m[:3, 3] = -m[:3, :3] @ self.eye
        return m


class Item:
    """One mesh instance in the world."""
    __slots__ = ("mesh", "model", "mat", "two_sided", "visible")

    def __init__(self, mesh, model, mat, two_sided=False, visible=True):
        self.mesh = mesh
        self.model = np.asarray(model, F)
        self.mat = mat
        self.two_sided = two_sided
        self.visible = visible


class Lights:
    def __init__(self, sun_dir=(0.4, 0.8, 0.45), sun=(1.0, 0.96, 0.88),
                 sky=(0.30, 0.42, 0.62), ground=(0.16, 0.14, 0.12),
                 fog=(0.55, 0.62, 0.72), fog_density=0.016, amb=0.55,
                 rim=(0.45, 0.65, 1.0), rim_power=0.35,
                 fill_dir=(0.6, 0.35, -0.7), fill=(0.30, 0.42, 0.62)):
        d = np.asarray(sun_dir, F)
        self.sun_dir = d / np.linalg.norm(d)
        self.sun = np.asarray(sun, F)
        self.sky = np.asarray(sky, F)
        self.ground = np.asarray(ground, F)
        self.fog = np.asarray(fog, F)
        self.fog_density = fog_density
        self.amb = amb
        self.rim = np.asarray(rim, F)
        self.rim_power = rim_power
        fd = np.asarray(fill_dir, F)
        self.fill_dir = fd / np.linalg.norm(fd)
        self.fill = np.asarray(fill, F)


class Renderer:
    def __init__(self, w, h, fov=68.0):
        self.w, self.h = w, h
        self.fx = (w * 0.5) / np.tan(np.radians(fov) * 0.5)
        self.fy = self.fx
        self.cx, self.cy = w * 0.5, h * 0.5

    # ------------------------------------------------------------- rendering
    def render(self, items, cam, lights, sprites=(), decals=(), bg=None):
        view = cam.matrix()
        eye = cam.eye
        w, h = self.w, self.h
        color = np.zeros((h, w, 3), F)
        if bg is not None:
            color[:] = bg
        zbuf = np.full((h, w), -1e9, F)
        self._R = view[:3, :3]
        self._t = view[:3, 3]

        tris_v, tris_n, tris_u, tris_m, tris_c = [], [], [], [], []
        mats = []
        # frustum: cull whole meshes behind or far off to the side
        tan_x = (self.w * 0.5) / self.fx * 1.35
        tan_y = (self.h * 0.5) / self.fx * 1.35
        far = getattr(self, "far", 150.0)
        for it in items:
            if not it.visible:
                continue
            m = it.mesh
            vw = m.v @ it.model[:3, :3].T + it.model[:3, 3]
            cw = vw.mean(axis=0)
            rad = float(np.linalg.norm(vw.max(axis=0) - vw.min(axis=0))) * 0.5 + 0.05
            cc = cw @ view[:3, :3].T + view[:3, 3]
            if cc[2] > rad or -cc[2] > far + rad:
                continue
            if abs(cc[0]) > tan_x * -cc[2] + rad * 1.6 or abs(cc[1]) > tan_y * -cc[2] + rad * 1.6:
                continue
            nw = m.normals() @ normal_matrix(it.model)
            vc = vw @ view[:3, :3].T + view[:3, 3]
            f = m.f
            if vc[:, 2].max() < -NEAR:
                cv, cn, cu = vc[f], nw[f], m.uv[f]
            else:
                cv, cn, cu = self._clip(vc, nw, m.uv, f)
            if len(cv) == 0:
                continue
            # world centroid of each (possibly clipped) triangle
            cc = cv.mean(axis=1)
            cw = (cc - view[:3, 3]) @ view[:3, :3]
            mid = len(mats)
            mats.append((it.mat, it.two_sided))
            tris_v.append(cv); tris_n.append(cn); tris_u.append(cu)
            tris_c.append(cw)
            tris_m.append(np.full(len(cv), mid, np.int32))
        if not tris_v:
            return color
        TV = np.concatenate(tris_v)
        TN = np.concatenate(tris_n)
        TU = np.concatenate(tris_u)
        TC = np.concatenate(tris_c)
        TM = np.concatenate(tris_m)

        z = -TV[:, :, 2]
        sx = self.cx + self.fx * TV[:, :, 0] / z
        sy = self.cy - self.fy * TV[:, :, 1] / z

        nmean = TN.mean(axis=1)
        facing = np.einsum("ij,ij->i", nmean, eye[None, :] - TC)
        two = np.array([mats[i][1] for i in TM], bool)
        idx = np.nonzero((facing > 0) | two)[0]

        self._fill_opaque(color, zbuf, sx, sy, TV, TN, TU, TM, idx, mats, lights, eye)
        if decals:
            self._fill_decals(color, zbuf, decals, view)
        if sprites:
            self._fill_sprites(color, zbuf, sprites, view)
        return color

    def _clip(self, v, nw, uv, f):
        out_v, out_n, out_u = [], [], []
        z = v[:, 2]
        keep = z < -NEAR
        for t in f:
            a, b, c = t
            n = keep[a] + keep[b] + keep[c]
            if n == 0:
                continue
            if n == 3:
                out_v.append(v[t]); out_n.append(nw[t]); out_u.append(uv[t])
                continue
            poly = []
            for p, q in ((a, b), (b, c), (c, a)):
                kp, kq = keep[p], keep[q]
                if kp:
                    poly.append((v[p], nw[p], uv[p]))
                if kp != kq:
                    tp = (-NEAR - v[p][2]) / (v[q][2] - v[p][2] + 1e-12)
                    poly.append((v[p] + (v[q] - v[p]) * tp,
                                 nw[p] + (nw[q] - nw[p]) * tp,
                                 uv[p] + (uv[q] - uv[p]) * tp))
            for i in range(1, len(poly) - 1):
                out_v.append(np.array([poly[0][0], poly[i][0], poly[i + 1][0]], F))
                out_n.append(np.array([poly[0][1], poly[i][1], poly[i + 1][1]], F))
                out_u.append(np.array([poly[0][2], poly[i][2], poly[i + 1][2]], F))
        if not out_v:
            return np.zeros((0, 3, 3), F), np.zeros((0, 3, 3), F), np.zeros((0, 3, 2), F)
        return np.array(out_v, F), np.array(out_n, F), np.array(out_u, F)

    def _fill_opaque(self, color, zbuf, sx, sy, TV, TN, TU, TM, idx, mats, L, eye):
        w, h = self.w, self.h
        sun, sunc, sky, grd = L.sun_dir, L.sun, L.sky, L.ground
        fogc, fd, rimc = L.fog, L.fog_density, L.rim
        R, t = self._R, self._t
        for i in idx:
            ax, bx, cx_ = sx[i]
            ay, by, cy_ = sy[i]
            x0 = max(int(np.floor(min(ax, bx, cx_))), 0)
            x1 = min(int(np.ceil(max(ax, bx, cx_))), w - 1)
            y0 = max(int(np.floor(min(ay, by, cy_))), 0)
            y1 = min(int(np.ceil(max(ay, by, cy_))), h - 1)
            if x1 < x0 or y1 < y0:
                continue
            area = (bx - ax) * (cy_ - ay) - (cx_ - ax) * (by - ay)
            if abs(area) < 1e-9:
                continue
            inv = 1.0 / area
            X = (np.arange(x0, x1 + 1, dtype=F) + 0.5)[None, :]
            Y = (np.arange(y0, y1 + 1, dtype=F) + 0.5)[:, None]
            w0 = ((bx - X) * (cy_ - Y) - (cx_ - X) * (by - Y)) * inv
            w1 = ((cx_ - X) * (ay - Y) - (ax - X) * (cy_ - Y)) * inv
            w2 = 1.0 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any():
                continue
            zi = TV[i, :, 2]
            i0, i1, i2 = 1.0 / -zi[0], 1.0 / -zi[1], 1.0 / -zi[2]
            iz = w0 * i0 + w1 * i1 + w2 * i2
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            m &= iz > sub
            if not m.any():
                continue
            mat, two = mats[TM[i]]
            uv = TU[i]
            ci = np.where(m)
            izm = iz[ci]
            u = (w0[ci] * uv[0, 0] * i0 + w1[ci] * uv[1, 0] * i1 + w2[ci] * uv[2, 0] * i2) / izm
            v = (w0[ci] * uv[0, 1] * i0 + w1[ci] * uv[1, 1] * i1 + w2[ci] * uv[2, 1] * i2) / izm
            tex = mat.tex
            th, tw = tex.shape[:2]
            uu = np.mod(u * mat.texscale, 1.0) * (tw - 1)
            vv = np.mod(v * mat.texscale, 1.0) * (th - 1)
            albedo = tex[vv.astype(np.int32), uu.astype(np.int32)].astype(F)
            P = (TV[i, 0] * w0[ci][:, None] + TV[i, 1] * w1[ci][:, None] + TV[i, 2] * w2[ci][:, None])
            if True:
                n = (TN[i, 0] * w0[ci][:, None] + TN[i, 1] * w1[ci][:, None]
                     + TN[i, 2] * w2[ci][:, None])
                n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
                V = eye[None, :] - ((P - t) @ R)
                V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-9
                if two:
                    flip = np.einsum("ij,ij->i", n, V) < 0
                    n[flip] *= -1
                ndl = n @ sun
                diff = np.clip((ndl + mat.wrap) / (1 + mat.wrap), 0, 1)[:, None]
                amb = (0.5 + 0.5 * n[:, 1])[:, None]
                ambc = grd[None, :] * (1 - amb) + sky[None, :] * amb
                Hh = sun[None, :] + V
                Hh /= np.linalg.norm(Hh, axis=1, keepdims=True) + 1e-9
                spec = np.clip(np.einsum("ij,ij->i", n, Hh), 0, 1)[:, None] ** mat.shin
                ndv = np.clip(np.einsum("ij,ij->i", n, V), 0, 1)[:, None]
                rim = (1.0 - ndv) ** 3 * (mat.rim + L.rim_power)
                base = albedo * mat.tint
                fill = np.clip(n @ L.fill_dir, 0, 1)[:, None] * L.fill[None, :]
                rgb = (base * (diff * sunc[None, :] + fill + ambc * L.amb)
                       + spec * mat.spec * sunc[None, :]
                       + rim * rimc[None, :] * base)
                if mat.emis > 0:
                    rgb = rgb + base * mat.emis
            depth = 1.0 / np.maximum(izm, 1e-9)
            f = 1.0 - np.exp(-(depth * fd) ** 2)
            rgb = rgb * (1 - f[:, None]) + fogc[None, :] * f[:, None]
            sub[ci] = izm
            color[y0:y1 + 1, x0:x1 + 1][ci] = rgb.astype(F)

    def _fill_decals(self, color, zbuf, decals, view):
        """Planar radial quads multiplied into the frame (contact shadows)."""
        w, h = self.w, self.h
        for d in decals:
            pts = np.asarray(d["quad"], F)
            vc = pts @ view[:3, :3].T + view[:3, 3]
            if (vc[:, 2] > -NEAR).any():
                continue
            z = -vc[:, 2]
            sx = self.cx + self.fx * vc[:, 0] / z
            sy = self.cy - self.fy * vc[:, 1] / z
            for tri in ((0, 1, 2), (0, 2, 3)):
                ax, bx, cx_ = sx[list(tri)]
                ay, by, cy_ = sy[list(tri)]
                area = (bx - ax) * (cy_ - ay) - (cx_ - ax) * (by - ay)
                if abs(area) < 1e-9:
                    continue
                inv = 1.0 / area
                x0 = max(int(np.floor(min(ax, bx, cx_))), 0)
                x1 = min(int(np.ceil(max(ax, bx, cx_))), w - 1)
                y0 = max(int(np.floor(min(ay, by, cy_))), 0)
                y1 = min(int(np.ceil(max(ay, by, cy_))), h - 1)
                if x1 < x0 or y1 < y0:
                    continue
                X = (np.arange(x0, x1 + 1, dtype=F) + 0.5)[None, :]
                Y = (np.arange(y0, y1 + 1, dtype=F) + 0.5)[:, None]
                w0 = ((bx - X) * (cy_ - Y) - (cx_ - X) * (by - Y)) * inv
                w1 = ((cx_ - X) * (ay - Y) - (ax - X) * (cy_ - Y)) * inv
                w2 = 1.0 - w0 - w1
                m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
                if not m.any():
                    continue
                iz = w0 / z[tri[0]] + w1 / z[tri[1]] + w2 / z[tri[2]]
                m &= iz > zbuf[y0:y1 + 1, x0:x1 + 1] - 1e-3
                if not m.any():
                    continue
                ci = np.where(m)
                u = w1[ci] + w2[ci]
                v = w2[ci]
                r = np.hypot(u - 0.5, v - 0.5) * 2.0
                a = np.clip(1.0 - r, 0, 1) ** 1.6 * d.get("strength", 0.7)
                color[y0:y1 + 1, x0:x1 + 1][ci] *= (1.0 - a)[:, None]

    def _fill_sprites(self, color, zbuf, sprites, view):
        w, h = self.w, self.h
        for s in sprites:
            pos = np.asarray(s["pos"], F)
            vc = view[:3, :3] @ pos + view[:3, 3]
            z = -vc[2]
            if z <= NEAR:
                continue
            if np.array(zbuf[int(np.clip(self.cy - self.fy * vc[1] / z, 0, h - 1)),
                           int(np.clip(self.cx + self.fx * vc[0] / z, 0, w - 1))]) > 1.0 / z + 0.02:
                continue
            rad = s["size"] * self.fx / z
            if rad < 0.6:
                continue
            sx = self.cx + self.fx * vc[0] / z
            sy = self.cy - self.fy * vc[1] / z
            x0 = max(int(sx - rad) - 1, 0)
            x1 = min(int(sx + rad) + 1, w - 1)
            y0 = max(int(sy - rad) - 1, 0)
            y1 = min(int(sy + rad) + 1, h - 1)
            if x1 < x0 or y1 < y0:
                continue
            X = (np.arange(x0, x1 + 1, dtype=F) + 0.5 - sx) / rad
            Y = (np.arange(y0, y1 + 1, dtype=F) + 0.5 - sy) / rad
            r2 = X[None, :] ** 2 + Y[:, None] ** 2
            m = r2 < 1.0
            if not m.any():
                continue
            a = np.clip(1.0 - r2, 0, 1) ** s.get("pow", 1.6) * s.get("alpha", 1.0)
            col = np.asarray(s.get("color", (1, 1, 1)), F)
            color[y0:y1 + 1, x0:x1 + 1] += (a * s.get("gain", 1.0))[:, :, None] * col[None, None, :]
