"""Pictures of a lot of grains, made on the graphics card with Warp: every grain a small lit ball, one shadow light.

Task 0795 (study). Only for the kit's clips: the app's own pictures are Blender's."""

from __future__ import annotations

import numpy as np
import warp as wp

FAR = wp.uint64(0xFFFFFFFFFFFFFFFF)


@wp.struct
class Cam:
    eye: wp.vec3
    x: wp.vec3
    y: wp.vec3
    z: wp.vec3          # looking direction
    f: float            # focal length in pixels (perspective) or pixels per metre (ortho)
    ortho: int
    w: int
    h: int


def look(eye, at, w, h, f, ortho=False):
    eye, at = np.asarray(eye, float), np.asarray(at, float)
    z = at - eye
    z /= np.linalg.norm(z)
    x = np.cross(z, (0, 0, 1.0))
    x /= np.linalg.norm(x)
    y = np.cross(x, z)
    c = Cam()
    c.eye, c.x, c.y, c.z = wp.vec3(*eye), wp.vec3(*x), wp.vec3(*y), wp.vec3(*z)
    c.f, c.ortho, c.w, c.h = float(f), int(ortho), int(w), int(h)
    return c


@wp.func
def project(c: Cam, p: wp.vec3):
    d = p - c.eye
    z = wp.dot(d, c.z)
    s = c.f
    if c.ortho == 0:
        s = c.f / wp.max(z, 1.0e-3)
    return wp.vec4(float(c.w) * 0.5 + wp.dot(d, c.x) * s, float(c.h) * 0.5 - wp.dot(d, c.y) * s, z, s)


@wp.func
def unproject(c: Cam, px: float, py: float, z: float):
    a = px - float(c.w) * 0.5
    b = float(c.h) * 0.5 - py
    s = 1.0 / c.f
    if c.ortho == 0:
        s = z / c.f
    return c.eye + c.x * (a * s) + c.y * (b * s) + c.z * z


@wp.kernel
def splat(p: wp.array(dtype=wp.vec3), r: float, c: Cam, buf: wp.array(dtype=wp.uint64), near_cut: float):
    i = wp.tid()
    q = project(c, p[i])
    if q[2] < near_cut:
        return
    rp = wp.max(r * q[3], 0.6)
    n = int(wp.min(wp.ceil(rp), 12.0))
    cx = int(wp.floor(q[0]))
    cy = int(wp.floor(q[1]))
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            x = cx + dx
            y = cy + dy
            if x < 0 or y < 0 or x >= c.w or y >= c.h:
                continue
            ex = (float(x) + 0.5 - q[0]) / rp
            ey = (float(y) + 0.5 - q[1]) / rp
            e2 = ex * ex + ey * ey
            if e2 > 1.0 and (dx != 0 or dy != 0):
                continue
            z = q[2] - r * wp.sqrt(wp.max(1.0 - e2, 0.0))
            key = (wp.uint64(int(z * 20000.0)) << wp.uint64(32)) | wp.uint64(i)
            wp.atomic_min(buf, y * c.w + x, key)


@wp.kernel
def shade(p: wp.array(dtype=wp.vec3), r: float, c: Cam, buf: wp.array(dtype=wp.uint64), lc: Cam,
          lbuf: wp.array(dtype=wp.uint64), mesh: wp.uint64, tool: wp.transform, base: wp.vec3,
          out: wp.array(dtype=wp.vec3)):
    k = wp.tid()
    x = k % c.w
    y = k // c.w
    key = buf[k]
    px = float(x) + 0.5
    py = float(y) + 0.5
    far = unproject(c, px, py, 1.0)
    d = wp.normalize(far - c.eye)
    zc = wp.dot(d, c.z)
    t = 1.0e6
    col = wp.vec3(0.75, 0.80, 0.86) * (1.0 - 0.35 * float(y) / float(c.h))
    n = wp.vec3(0.0, 0.0, 1.0)
    alb = base
    hit = 0
    if key != wp.uint64(0xFFFFFFFFFFFFFFFF):
        z = float(int(key >> wp.uint64(32))) / 20000.0
        i = int(key & wp.uint64(0xFFFFFFFF))
        t = z / zc
        pos = c.eye + d * t
        n = wp.normalize(wp.normalize(pos - p[i]) + wp.vec3(0.0, 0.0, 0.35))
        rnd = wp.rand_init(17, i)
        alb = base * (0.72 + 0.5 * wp.randf(rnd))
        hit = 1
    inv = wp.transform_inverse(tool)
    q = wp.mesh_query_ray(mesh, wp.transform_point(inv, c.eye), wp.transform_vector(inv, d), wp.min(t, 1.0e3))
    if q.result:
        t = q.t
        n = wp.transform_vector(tool, q.normal)
        if wp.dot(n, d) > 0.0:
            n = -n
        alb = wp.vec3(0.85, 0.42, 0.08)
        hit = 1
    if hit == 1:
        pos = c.eye + d * t
        light = -lc.z
        s = project(lc, pos)
        lit = 0.0
        for a in range(-1, 2):
            for b in range(-1, 2):
                sx = int(s[0]) + a
                sy = int(s[1]) + b
                if sx >= 0 and sy >= 0 and sx < lc.w and sy < lc.h:
                    lk = lbuf[sy * lc.w + sx]
                    lz = float(int(lk >> wp.uint64(32))) / 20000.0
                    if lk == wp.uint64(0xFFFFFFFFFFFFFFFF) or lz > s[2] - 2.5 * r - 0.01:
                        lit += 1.0 / 9.0
                else:
                    lit += 1.0 / 9.0
        ts = wp.mesh_query_ray(mesh, wp.transform_point(inv, pos + light * 0.01 + n * 0.01),
                               wp.transform_vector(inv, light), 20.0)
        if ts.result:
            lit = 0.0
        diff = wp.max(wp.dot(n, light), 0.0) * lit
        sky = 0.5 + 0.5 * n[2]
        col = wp.cw_mul(alb, wp.vec3(1.0, 0.94, 0.84) * (1.15 * diff) + wp.vec3(0.36, 0.42, 0.50) * sky)
    g = 1.0 / 2.2
    out[k] = wp.vec3(wp.pow(wp.min(col[0], 1.0), g), wp.pow(wp.min(col[1], 1.0), g), wp.pow(wp.min(col[2], 1.0), g))


class Picture:
    def __init__(self, w, h, tool, device=None, base=(0.62, 0.49, 0.32)):
        self.w, self.h, self.dev = w, h, device
        self.buf = wp.empty(w * h, dtype=wp.uint64, device=device)
        self.lw = 1400
        self.lbuf = wp.empty(self.lw * self.lw, dtype=wp.uint64, device=device)
        self.out = wp.empty(w * h, dtype=wp.vec3, device=device)
        self.mesh = wp.Mesh(points=wp.array(tool[0], dtype=wp.vec3, device=device),
                            indices=wp.array(tool[1].reshape(-1), dtype=wp.int32, device=device))
        self.base = wp.vec3(*base)

    def draw(self, points, radius, place, eye, at, f=None, centre=(3.0, 1.5, 0.5), span=8.0):
        cam = look(eye, at, self.w, self.h, f or 1.25 * self.w)
        c = np.asarray(centre, float)
        light = look(c + np.array([-3.5, -5.0, 6.0]), c, self.lw, self.lw, self.lw / span, ortho=True)
        for buf, cm in ((self.buf, cam), (self.lbuf, light)):
            buf.fill_(FAR)
            wp.launch(splat, len(points), [points, radius, cm, buf, 0.3], device=self.dev)
        wp.launch(shade, self.w * self.h, [points, radius, cam, self.buf, light, self.lbuf, self.mesh.id,
                                           wp.transform(*[float(v) for v in place]), self.base, self.out],
                  device=self.dev)
        return self.out

    def bytes(self):
        a = self.out.numpy().reshape(self.h, self.w, 3)
        return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def save_png(path, a):
    import struct
    import zlib
    h, w, _ = a.shape
    raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
