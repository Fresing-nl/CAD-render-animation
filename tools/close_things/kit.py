"""1034a - the shared tools: how real parts are formed, as shapes.

Everything is written in millimetres; ``add`` turns it into metres. A shape is a ``Geo``: points, faces and ``rest`` - the
place of each point in the flat piece it was made from (mm; x along the grain, the tube or the web), which the materials read,
so the grain runs along a part and has a true scale. ``level`` 0 = close by (30 cm), 1 = 3 m, 2 = 15 m: the same script, fewer
points and no part that cannot be seen from there.
"""
import math

import bpy  # first: with bpy as a module, bmesh comes with it
import bmesh
import numpy as np
from mathutils import Matrix, Vector

LEVEL = 0


def level(close, middle, far):
    return (close, middle, far)[LEVEL]


def ring(n):
    """Points round a circle at this level."""
    return max(level(4, 4, 3), int(round(n * level(1, .45, .2))))


# ---------------------------------------------------------------- shapes
class Geo:
    def __init__(self, v, f, rest=None):
        self.v = np.asarray(v, float).reshape(-1, 3)
        self.f = [tuple(int(i) for i in p) for p in f]
        self.r = self.v.copy() if rest is None else np.asarray(rest, float).reshape(-1, 3)

    def copy(self):
        return Geo(self.v.copy(), list(self.f), self.r.copy())

    def move(self, x=0, y=0, z=0):
        return Geo(self.v + (x, y, z), self.f, self.r)

    def at(self, matrix):
        m = np.array(matrix)
        g = Geo(self.v @ m[:3, :3].T + (m[:3, 3] if m.shape[0] == 4 else 0), self.f, self.r)
        if np.linalg.det(m[:3, :3]) < 0:
            g.f = [p[::-1] for p in g.f]
        return g

    def turn(self, axis, degrees, about=(0, 0, 0)):
        m = np.array(Matrix.Rotation(math.radians(degrees), 3, axis if isinstance(axis, str) else Vector(axis)))
        return Geo((self.v - about) @ m.T + about, self.f, self.r)

    def scale(self, x=1, y=1, z=1):
        g = Geo(self.v * (x, y, z), self.f, self.r)
        if x * y * z < 0:
            g.f = [p[::-1] for p in g.f]
        return g

    def shift(self, seed):
        """Another place in the plank or the hide: no two pieces with the same grain."""
        rng = np.random.default_rng(seed)
        return Geo(self.v, self.f, self.r + rng.uniform(-900, 900, 3))

    def grain(self, order):
        """Which axes of the shape are the grain's x, y, z."""
        return Geo(self.v, self.f, self.v[:, list(order)])

    def __add__(self, o):
        n = len(self.v)
        return Geo(np.vstack((self.v, o.v)), self.f + [tuple(i + n for i in p) for p in o.f], np.vstack((self.r, o.r)))


def join(geos):
    v, f, r, n = [], [], [], 0
    for g in geos:
        v.append(g.v), r.append(g.r)
        f += [tuple(i + n for i in p) for p in g.f]
        n += len(g.v)
    return Geo(np.vstack(v), f, np.vstack(r)) if v else Geo(np.zeros((0, 3)), [])


def many(geo, places):
    """The same small part at every (matrix or (x, y, z))."""
    out = []
    for p in places:
        a = np.array(p, float)
        out.append(geo.move(*a) if a.shape == (3,) else geo.at(a))
    return join(out)


# ---------------------------------------------------------------- lines
def fillet(points, radii, step=None):
    """A line with true bends: each corner is an arc of its radius, as a bender makes it."""
    p = np.asarray(points, float)
    if p.shape[1] == 2:
        p = np.c_[p, np.zeros(len(p))]
        flat = True
    else:
        flat = False
    step = step or level(9, 20, 45)
    radii = [radii] * len(p) if np.isscalar(radii) else list(radii)
    out = [p[0]]
    for i in range(1, len(p) - 1):
        out += _corner(p[i - 1], p[i], p[i + 1], radii[i], step)
    out.append(p[-1])
    out = np.array(out)
    return out[:, :2] if flat else out


def loop(points, radii, step=None):
    """The same for a closed outline."""
    p = np.asarray(points, float)
    flat = p.shape[1] == 2
    if flat:
        p = np.c_[p, np.zeros(len(p))]
    step = step or level(9, 20, 45)
    radii = [radii] * len(p) if np.isscalar(radii) else list(radii)
    out = []
    for i in range(len(p)):
        out += _corner(p[i - 1], p[i], p[(i + 1) % len(p)], radii[i], step)
    out = np.array(out)
    return out[:, :2] if flat else out


def _corner(a, b, c, r, step):
    u, w = a - b, c - b
    lu, lw = np.linalg.norm(u), np.linalg.norm(w)
    u, w = u / lu, w / lw
    angle = math.acos(max(-1, min(1, float(u @ w))))
    if r <= 0 or angle > math.pi - 1e-3:
        return [b]
    cut = min(r / math.tan(angle / 2), .499 * lu, .499 * lw)
    r = cut * math.tan(angle / 2)
    mid = (u + w) / np.linalg.norm(u + w)
    centre = b + mid * (r / math.sin(angle / 2))
    s, e = b + u * cut - centre, b + w * cut - centre
    turn = math.pi - angle
    n = max(1, int(math.ceil(math.degrees(turn) / step)))
    return [centre + (s * math.sin((1 - k / n) * turn) + e * math.sin(k / n * turn)) / math.sin(turn) for k in range(n + 1)]


def curve(points, n, closed=False):
    """A smooth line through points (Catmull-Rom, centripetal), n points long, evenly spaced."""
    p = np.asarray(points, float)
    q = np.vstack((p[-1], p, p[0], p[1])) if closed else np.vstack((2 * p[0] - p[1], p, 2 * p[-1] - p[-2]))
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t0 = 0.
        t1 = t0 + max(1e-6, np.linalg.norm(b - a)) ** .5
        t2 = t1 + max(1e-6, np.linalg.norm(c - b)) ** .5
        t3 = t2 + max(1e-6, np.linalg.norm(d - c)) ** .5
        for t in np.linspace(t1, t2, 24, endpoint=False):
            x = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
            y = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
            z = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            x, y = (t2 - t) / (t2 - t0) * x + (t - t0) / (t2 - t0) * y, (t3 - t) / (t3 - t1) * y + (t - t1) / (t3 - t1) * z
            out.append((t2 - t) / (t2 - t1) * x + (t - t1) / (t2 - t1) * y)
    out.append(q[-2])
    return even(np.array(out), n, closed)


def lengths(p):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def even(p, n, closed=False):
    s = lengths(p)
    t = np.linspace(0, s[-1], n + 1)[:-1] if closed else np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)


def frames(path, closed=False, up=None):
    """Direction, side and up along a line, without a twist (or held to ``up``)."""
    p = np.asarray(path, float)
    if closed:
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        t = np.gradient(p, axis=0)
        d = np.diff(p, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
        t[1:-1] = d[1:] + d[:-1]
        t[0], t[-1] = d[0], d[-1]
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    if up is not None:
        w = np.broadcast_to(np.asarray(up, float), p.shape)
        s = np.cross(w, t)
        s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-12)
        return t, s, np.cross(t, s)
    s = np.zeros_like(p)
    a = np.array((0, 0, 1.)) if abs(t[0][2]) < .9 else np.array((1., 0, 0))
    s[0] = np.cross(a, t[0])
    s[0] /= np.linalg.norm(s[0])
    for i in range(1, len(p)):
        b = p[i] - p[i - 1]
        c = b @ b
        if c < 1e-18:
            s[i] = s[i - 1]
            continue
        r = s[i - 1] - 2 / c * (b @ s[i - 1]) * b
        tl = t[i - 1] - 2 / c * (b @ t[i - 1]) * b
        k = t[i] - tl
        kk = k @ k
        s[i] = r if kk < 1e-18 else r - 2 / kk * (k @ r) * k
    if closed:                                   # spread the leftover twist over the loop
        u = np.cross(t[0], s[0])
        b = p[0] - p[-1]
        c = max(b @ b, 1e-18)
        r = s[-1] - 2 / c * (b @ s[-1]) * b
        tl = t[-1] - 2 / c * (b @ t[-1]) * b
        k = t[0] - tl
        kk = k @ k
        r = r if kk < 1e-18 else r - 2 / kk * (k @ r) * k
        off = math.atan2(r @ u, r @ s[0])
        a = -off * np.arange(len(p)) / len(p)
        w = np.cross(t, s)
        s = s * np.cos(a)[:, None] + w * np.sin(a)[:, None]
    return t, s, np.cross(t, s)


# ---------------------------------------------------------------- sections
def circle(r, n=16):
    n = ring(n)
    a = np.arange(n) * 2 * math.pi / n
    return np.c_[r * np.cos(a), r * np.sin(a)]


def oval(a, b, n=16):
    return circle(1, n) * (a, b)


def rect(w, h, r=0, step=None):
    p = [(w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2)]
    return loop(p, r, step or level(30, 90, 90)) if r else np.array(p, float)


def sweep(path, section, closed=False, up=None, size=None, roll=0, caps=True, along=0):
    """A section drawn along a line: tube, bar, wire, web. ``size`` = a factor (or two) at every point."""
    p = np.asarray(path, float)
    s = np.asarray(section, float)
    t, a, b = frames(p, closed, up)
    n, m = len(p), len(s)
    k = np.ones((n, 2)) if size is None else np.broadcast_to(np.asarray(size, float).reshape(n, -1), (n, 2))
    if np.any(roll):
        c = np.radians(np.broadcast_to(roll, n))[:, None]
        a, b = a * np.cos(c) + b * np.sin(c), b * np.cos(c) - a * np.sin(c)
    v = p[:, None] + a[:, None] * (s[None, :, :1] * k[:, None, :1]) + b[:, None] * (s[None, :, 1:] * k[:, None, 1:])
    round_ = lengths(np.vstack((s, s[:1])))[:-1]
    run = lengths(p) + along
    r = np.zeros((n, m, 3))
    r[..., 0], r[..., 1] = run[:, None], round_[None]
    f = []
    for i in range(n if closed else n - 1):
        i2 = (i + 1) % n
        for j in range(m):
            j2 = (j + 1) % m
            f.append((i * m + j, i * m + j2, i2 * m + j2, i2 * m + j))
    if caps and not closed:
        f += [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
    return Geo(v.reshape(-1, 3), f, r.reshape(-1, 3))


def tube(path, r, n=16, **k):
    """Round tube or wire; r one number or one per point."""
    if np.isscalar(r):
        return sweep(path, circle(r, n), **k)
    return sweep(path, circle(1, n), size=np.asarray(r)[:, None], **k)


def wire_end(path, r, n=10):
    """A wire with rounded ends."""
    p = np.asarray(path, float)
    a, b = p[0] - p[1], p[-1] - p[-2]
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    p = np.vstack((p[0] + a * r, p[0] + a * r * .7, p, p[-1] + b * r * .7, p[-1] + b * r))
    q = np.r_[r * .25, r * .72, np.full(len(p) - 4, r), r * .72, r * .25]
    return tube(p, q, n)


def lathe(profile, n=48, part=360, start=0, cap=False):
    """Turned, spun or pressed round: (radius, height) line round z. Rest: x round, y along the line."""
    p = np.asarray(profile, float)
    whole = part >= 360
    n = ring(n)
    k = n if whole else n + 1
    a = np.radians(start + np.arange(k) * part / n)
    m = len(p)
    v = np.stack((np.outer(np.cos(a), p[:, 0]), np.outer(np.sin(a), p[:, 0]), np.broadcast_to(p[:, 1], (k, m))), -1)
    s = lengths(p)
    r = np.zeros((k, m, 3))
    r[..., 0] = a[:, None] * max(1e-3, p[:, 0].max())
    r[..., 1] = s
    r[..., 2] = 0
    f = []
    for i in range(n):
        i2 = (i + 1) % k
        for j in range(m - 1):
            q = (i * m + j, i2 * m + j, i2 * m + j + 1, i * m + j + 1)
            if p[j, 0] < 1e-6:
                q = (i * m + j, i2 * m + j + 1, i * m + j + 1)
            elif p[j + 1, 0] < 1e-6:
                q = (i * m + j, i2 * m + j, i * m + j + 1)
            f.append(q)
    g = Geo(v.reshape(-1, 3), f, r.reshape(-1, 3))
    return g


def from_mesh(me, scale=1.):
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    return Geo(v.reshape(-1, 3) * scale, [tuple(p.vertices) for p in me.polygons])


def plate(outlines, t, bevel=0, seg=2, z=0):
    """Cut from sheet or moulded flat: the first outline with the others as holes, t thick, edges broken by ``bevel``."""
    cu = bpy.data.curves.new("plate", "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = max(0, t / 2 - bevel), bevel, level(seg, 0, 0), -bevel
    for o in outlines:
        o = np.asarray(o, float)
        s = cu.splines.new("POLY")
        s.points.add(len(o) - 1)
        s.points.foreach_set("co", np.c_[o, np.zeros(len(o)), np.ones(len(o))].ravel())
        s.use_cyclic_u = True
    return _curve_geo(cu).move(z=z)


def _curve_geo(cu):
    ob = bpy.data.objects.new("tmp", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    g = from_mesh(me)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.curves.remove(cu)
    return g


FONTS = {}


def letters(text, size, t=.05, font="Inter", bold=0, align="CENTER", spacing=1.):
    """Letters from the fonts the app has, printed or pressed ``t`` high; size = height of a capital."""
    if font not in FONTS:
        import glob
        import os
        places = [os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "fonts")]
        places += glob.glob(os.path.expanduser("~/blender-5.2.3/*/5.2/datafiles/fonts"))
        FONTS[font] = next(bpy.data.fonts.load(f) for p in places for f in sorted(glob.glob(p + "/*")) if font in f)
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.font, cu.size, cu.extrude, cu.offset = text, FONTS[font], size / .727, t / 2, bold
    cu.align_x, cu.align_y, cu.resolution_u, cu.space_character = align, "CENTER", level(3, 1, 1), spacing
    return _curve_geo(cu)


def block(x, y, z, r=0, seg=3, taper=None):
    """A solid block with rounded edges, its middle at 0. ``taper`` = (x, y) factors of the top."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = taper if taper and v.co.z > 0 else (1, 1)
        v.co = (v.co.x * x * k[0], v.co.y * y * k[1], v.co.z * z)
    if r:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, .49 * min(x, y, z)), segments=level(seg, 1, 1), profile=.5, affect="EDGES")
    return bm_geo(bm)


def bm_geo(bm):
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    g = Geo([v.co[:] for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    return g


def geo_bm(g):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in g.v]
    for f in g.f:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass
    return bm


def outward(g):
    """A closed body with every face looking out."""
    bm = geo_bm(g)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    f = [[v.index for v in p.verts] for p in bm.faces]
    bm.free()
    return Geo(g.v, f, g.r)


def grid(fn, nu, nv, closed_u=False):
    """A pressed or cut sheet: fn(u, v arrays in 0..1) -> points; rest is filled by fn when it gives a pair."""
    u = np.linspace(0, 1, nu + 1)[:nu if closed_u else None]
    v = np.linspace(0, 1, nv + 1)
    uu, vv = np.meshgrid(u, v, indexing="ij")
    p = fn(uu, vv)
    p, r = p if isinstance(p, tuple) else (p, None)
    a, b = uu.shape
    f = [(i * b + j, (i + 1) % a * b + j, (i + 1) % a * b + j + 1, i * b + j + 1) for i in range(a if closed_u else a - 1) for j in range(b - 1)]
    return Geo(p.reshape(-1, 3), f, None if r is None else r.reshape(-1, 3))


# ---------------------------------------------------------------- what holds things together
def look(direction, at=(0, 0, 0), spin=0):
    """Matrix that lays z along ``direction``."""
    d = Vector(direction).normalized()
    q = d.to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(spin), 3, "Z")
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = np.array(q), at
    return m


def hexa(af, t, r=.6, hole=0):
    """A nut or a bolt's head, across flats ``af``, its corners turned off."""
    a = np.radians(np.arange(6) * 60 + 30)
    o = np.c_[np.cos(a), np.sin(a)] * af / math.sqrt(3)
    n = level(24, 6, 6)
    rings = []
    for z, k in ((0, .96), (t * .12, 1), (t * .86, 1), (t, .9)):
        e = even(np.vstack((o, o[:1])), n, True)
        lim = af / math.sqrt(3) * (k if k < 1 else 1)
        ln = np.linalg.norm(e, axis=1, keepdims=True)
        rings.append(np.c_[e * np.minimum(1, lim / ln), np.full(n, z)])
    v = np.vstack(rings)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)]
    return Geo(v, f + [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))])


def washer(r, hole, t):
    return lathe([(hole, 0), (r, 0), (r, t), (hole, t), (hole, 0)], 32)


def nut_on(d, turns=1.5, dome=False):
    """Washer, nut and the end of the thread: standing on z = 0."""
    af = {3: 5.5, 4: 7, 5: 8, 6: 10, 8: 13, 9: 15, 10: 17}.get(round(d), 1.7 * d)
    g = washer(d * 1.05, d / 2, d * .16) + hexa(af, d * .8).move(z=d * .16)
    if dome:
        z = d * .9
        prof = [(af * .47, z), (af * .47, z + d * .25)] + [(af * .47 * math.cos(a), z + d * .25 + af * .45 * math.sin(a)) for a in np.linspace(.2, math.pi / 2, 7)]
        prof[-1] = (0, prof[-1][1])
        return g + lathe(prof, 24)
    return g + thread(d, d * turns * .5).move(z=d * .9)


def thread(d, length, pitch=None):
    """The end of a bolt with its thread, up from z = 0."""
    if LEVEL:
        return lathe([(d / 2, 0), (d / 2, length), (0, length)], 10)
    pitch = pitch or {3: .5, 4: .7, 5: .8, 6: 1, 8: 1.25}.get(round(d), 1.)
    n, h = 16, pitch * .54
    turns = int(length / pitch) + 1
    pts, rr = [], []
    for i in range(turns * n + 1):
        a = i / n * 2 * math.pi
        for k, (dr, dz) in enumerate(((-h, 0), (0, .5))):
            z = min(length, (i / n + dz) * pitch)
            pts.append(((d / 2 + dr) * math.cos(a), (d / 2 + dr) * math.sin(a), z))
    v = np.array(pts)
    f = []
    for i in range(turns * n):
        f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        if i + n < turns * n:
            f.append((2 * i + 1, 2 * i + 3, 2 * (i + n) + 2, 2 * (i + n)))
    return Geo(v, f) + lathe([(0, length), (d / 2 - h * .6, length)], n)


def screw(d, head="pan", drive="cross"):
    """A screw's head lying on z = 0, with its drive really cut in."""
    r = d * (.95 if head == "pan" else .9)
    h = d * (.6 if head == "pan" else .28)
    if LEVEL:
        return lathe([(r, 0), (r * .8, h * .8), (0, h)], 12)
    n = 32
    m = 9
    rr = np.linspace(1, 0, m)
    v, f = [], []
    a = np.arange(n) * 2 * math.pi / n
    for q in rr:
        z = h * (1 - q ** 2.6 * .97)
        x, y = r * q * np.cos(a), r * q * np.sin(a)
        zz = np.full(n, z)
        if drive == "cross":
            w = d * .13 + .02
            inside = ((abs(x) < w) & (abs(y) < d * .52)) | ((abs(y) < w) & (abs(x) < d * .52))
        elif drive == "slot":
            inside = abs(x) < d * .13
        else:
            inside = np.zeros(n, bool)
        zz = np.where(inside, z - h * .62, zz)
        v.append(np.c_[x, y, zz])
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    return Geo(np.vstack(v), f)


def rivet(r, h=None):
    h = h or r * .55
    return lathe([(r, 0), (r * .97, h * .3), (r * .8, h * .68), (r * .45, h * .93), (0, h)], 24)


def coil(path, radius, wire, pitch, n=10, per=14, start=0, uneven=0.):
    """A wire wound round a line: a coiled cord or a spring. ``radius`` to the wire's middle, one number or one per point."""
    p = np.asarray(path, float)
    s = lengths(p)
    turns = s[-1] / pitch if np.isscalar(pitch) else None
    per = level(per, 7, 4)
    k = int(turns * per) + 1
    q = np.linspace(0, s[-1], k)
    t, a, b = frames(p)
    c, a, b = (np.stack([np.interp(q, s, w[:, i]) for i in range(3)], 1) for w in (p, a, b))
    ang = start + (q + uneven * (7. * np.sin(q / 7. + 1.) * .55 + 23. * np.sin(q / 23.) * .45)) / pitch * 2 * math.pi       # some turns are pulled open, others lie close
    rad = np.interp(q, s, np.broadcast_to(radius, len(p)))[:, None]
    line = c + (a * np.cos(ang)[:, None] + b * np.sin(ang)[:, None]) * rad
    return line


def stitches(line, normal, pitch=3.2, length=2.5, r=.3, lift=.15, seed=1, sag=1.):
    """A sewn seam: single stitches that dip into the holes, each a little different. ``normal`` one or one per point."""
    if LEVEL:
        return Geo(np.zeros((0, 3)), [])
    p = np.asarray(line, float)
    s = lengths(p)
    n = max(1, int(s[-1] / pitch))
    nn = np.broadcast_to(np.asarray(normal, float), p.shape)
    rng = np.random.default_rng(seed)
    out = []
    sec = np.array(((1, 0), (0, 1), (-1, 0), (0, -1.)))
    for i in range(n):
        m = (i + .5) * s[-1] / n + rng.normal(0, pitch * .02)
        le = length * rng.uniform(.95, 1.04)
        q = m + le * np.array((-.5, -.32, .32, .5))
        c = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1)
        w = np.array([np.interp(m, s, nn[:, k]) for k in range(3)])
        w /= np.linalg.norm(w)
        c = c + w * (np.array((-1.5 * sag, .75, .75, -1.5 * sag)) * r + lift)[:, None]
        g = sweep(c, sec * r, caps=False)
        g.r = g.r + (i * 7.3, 0, 0)
        out.append(g)
    return join(out)


def bead(line, r, normal=None, ripple=1.4, seed=0, n=10):
    """A weld or brazing bead: a fillet with the welder's ripples."""
    p = np.asarray(line, float)
    s = lengths(p)
    if not LEVEL:
        p = even(p, max(6, int(s[-1] / (ripple / 2.6))))
    rng = np.random.default_rng(seed)
    x = lengths(p)
    k = 1 + (0 if LEVEL else .06) * np.sin(x / ripple * 2 * math.pi) + rng.normal(0, .015, len(p))
    return tube(p, r * k, n)


# ---------------------------------------------------------------- into Blender
ROOT = None


def begin(name):
    """A new thing: an empty that all its parts hang on."""
    global ROOT
    ROOT = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ROOT)
    return ROOT


def add(name, geo, mat, smooth=35, bevel=None, sub=0, solid=None, parent=None, weld=False, touch=None, fold=None, keep=None):
    """One real part as an object, in metres. bevel = (mm, segments[, angle]); solid = (mm, offset); sub = subdivisions."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(geo.v * .001, [], geo.f)
    a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", geo.r.ravel())
    if touch is not None:
        me.attributes.new("touch", "FLOAT", "POINT").data.foreach_set("value", np.asarray(touch, float))
    if fold is not None:
        me.attributes.new("fold", "FLOAT", "POINT").data.foreach_set("value", np.asarray(fold, float))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if weld:
        ob.modifiers.new("w", "WELD").merge_threshold = 2e-6
    if solid:
        m = ob.modifiers.new("s", "SOLIDIFY")
        m.thickness, m.offset, m.use_even_offset = solid[0] * .001, solid[1], len(solid) < 3
    if bevel and level(1, 0, 0):
        m = ob.modifiers.new("b", "BEVEL")
        m.width, m.segments = bevel[0] * .001, bevel[1]
        m.limit_method, m.angle_limit = "ANGLE", math.radians(bevel[2] if len(bevel) > 2 else 30)
        m.harden_normals = False
    if sub:
        n = level(sub, max(0, sub - 1), 0)
        if n:
            m = ob.modifiers.new("u", "SUBSURF")
            m.levels = m.render_levels = n
    if ob.modifiers:
        bake(ob)
        me = ob.data
    if keep and LEVEL:
        m = ob.modifiers.new("d", "DECIMATE")
        m.ratio = keep[LEVEL - 1]
        bake(ob)
        me = ob.data
    if smooth >= 180:
        me.shade_smooth()
    elif smooth > 0:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth))
    me.materials.clear()
    me.materials.append(mat)
    ob.parent = parent or ROOT
    return ob


def bake(ob):
    """What the modifiers make becomes the mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    return ob


def _straight(me, most=6.):
    """place -> rest as one matrix, for a part that is not bent (else None)."""
    a = me.attributes.get("rest")
    if a is None:
        return None
    p, r = np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", p)
    a.data.foreach_get("vector", r)
    p, r = np.c_[p.reshape(-1, 3), np.ones(len(me.vertices))], r.reshape(-1, 3)
    m = np.linalg.lstsq(p, r, rcond=None)[0]
    return m if np.abs(p @ m - r).max() < most else None


def cut(ob, cutter, mode="DIFFERENCE"):
    """Drilled or milled away: the cutter is a Geo (mm)."""
    c = add("cutter", cutter, None, smooth=0)
    c.parent = None
    bpy.context.view_layer.update()
    c.matrix_world = ob.matrix_world.copy()          # drawn in the part's own place
    fit = _straight(ob.data)
    m = ob.modifiers.new("c", "BOOLEAN")
    m.object, m.operation, m.solver = c, mode, "EXACT"
    mats = list(ob.data.materials)
    bake(ob)
    ob.data.materials.clear()
    for x in mats:
        ob.data.materials.append(x)
    if fit is not None:                              # Blender does not carry ``rest`` to the cut's new points: the grain would swirl there
        me = ob.data
        p = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", p)
        r = np.c_[p.reshape(-1, 3), np.ones(len(me.vertices))] @ fit
        a = me.attributes.get("rest") or me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", r.ravel())
    bpy.data.objects.remove(c)
    return ob


def pivot(name, at, parent=None):
    """An empty at a hinge (mm)."""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = Vector(at) * .001
    e.parent = parent or ROOT
    return e


def triangles(root=None):
    n = 0
    for ob in (root or ROOT).children_recursive:
        if ob.type == "MESH":
            n += sum(len(p.vertices) - 2 for p in ob.data.polygons)
    return n
