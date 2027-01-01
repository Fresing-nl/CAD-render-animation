"""What a car park looks like as meshes (task 0895c): slab, kerbs, paint, barriers, lamps, a multi-storey's floors, ramps and facade.

No Blender. ``mesh(plan)`` → ``Mesh`` in the plan's own frame: points, faces of any number of corners, a kind of surface per face
(``KINDS``; ``blender/maker_car_park.py`` has the materials) and UVs in metres.
"""

from __future__ import annotations

import math

import numpy as np

from . import car_parks as C

KINDS = ("surface", "kerb", "soil", "white", "blue", "green", "steel", "dark", "red", "concrete", "deck", "fin", "glow",
         "paint", "panel", "glass", "tyre", "rim", "lamp", "plate")
SKIRT = 0.35                      # m the slab goes down at its edge
PAINT = 0.010                     # m the paint lies over the surface


class Mesh:
    def __init__(self):
        self.co, self.loops, self.sizes, self.mat, self.uv, self.smooth, self.n = [], [], [], [], [], [], 0

    def face(self, pts, kind: str, smooth: bool = False, uv=None) -> None:
        P = np.asarray(pts, float)
        k = len(P)
        if uv is None:
            n = np.abs(np.cross(P[1] - P[0], P[2] - P[0]))
            ax = int(np.argmax(n))
            uv = P[:, [q for q in range(3) if q != ax]]
        self.co.append(P)
        self.loops.append(np.arange(self.n, self.n + k))
        self.sizes.append(k)
        self.mat.append(KINDS.index(kind))
        self.uv.append(np.asarray(uv, float))
        self.smooth.append(smooth)
        self.n += k

    poly = face

    def ring(self, a, b, kind, flip=False, smooth=False) -> None:
        """Two closed rings of as many points joined."""
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            q = [a[i], a[j], b[j], b[i]]
            self.face(q[::-1] if flip else q, kind, smooth)

    def box(self, c, size, kind, turn: float = 0.0, bottom: bool = True) -> None:
        c, h = np.asarray(c, float), np.asarray(size, float) / 2
        s = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]) * h
        if turn:
            k, d = math.cos(turn), math.sin(turn)
            s = np.column_stack([k * s[:, 0] - d * s[:, 1], d * s[:, 0] + k * s[:, 1], s[:, 2]])
        s = s + c
        for q in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0))[:6 if bottom else 5]:
            self.face(s[list(q)], kind)

    def bar(self, a, b, wide, high, kind) -> None:
        """A straight piece from a to b (its middle line)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        s = np.cross(d, (0, 0, 1.0))
        s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-6 else np.array([1.0, 0, 0])
        u = np.cross(s, d)
        o = [(-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)]
        p, q = ([e + s * x + u * z for x, z in o] for e in (a, b))
        self.ring(p, q, kind)
        self.face(p[::-1], kind), self.face(q, kind)

    def tube(self, a, b, r0, r1, kind, n=8) -> None:
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        s = np.cross(d, (0, 0, 1.0)) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
        s = s / np.linalg.norm(s)
        u = np.cross(d, s)
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        p, q = (e + r * (np.outer(np.cos(t), s) + np.outer(np.sin(t), u)) for e, r in ((a, r0), (b, r1)))
        self.ring(p, q, kind, smooth=True)
        self.face(q, kind), self.face(p[::-1], kind)

    def slab(self, q, n, thick, kind) -> None:
        """A thin plate: the outline q pushed out along n."""
        q, n = np.asarray(q, float), np.asarray(n, float)
        n = n / np.linalg.norm(n)
        if np.cross(q[1] - q[0], q[2] - q[0]) @ n < 0:
            q = q[::-1]
        p = q + n * thick
        self.face(p, kind)
        self.ring(q, p, kind)

    def disc(self, c, r, side, kind, n) -> None:
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        p = np.column_stack([c[0] + r * np.cos(t), np.full(n, c[1]), np.maximum(c[2] + r * np.sin(t), 0.9 * c[2])])      # above the sill only
        self.face(p if side < 0 else p[::-1], kind)

    def prism(self, outline, z0, z1, side, top=None, bottom=None) -> None:
        p = np.asarray(outline, float)
        if C.area(p) < 0:
            p = p[::-1]
        a, b = (np.column_stack([p, np.full(len(p), z)]) for z in (z0, z1))
        for i in range(len(p)):
            j = (i + 1) % len(p)
            self.face([a[i], a[j], b[j], b[i]], side)
        if top:
            self.face(b, top, uv=p)
        if bottom:
            self.face(a[::-1], bottom, uv=p[::-1])

    def arrays(self) -> dict:
        return {"co": np.vstack(self.co), "loops": np.concatenate(self.loops), "sizes": np.array(self.sizes), "mat": np.array(self.mat),
                "uv": np.vstack(self.uv), "smooth": np.array(self.smooth, bool)}


# ---- signs drawn flat, in a square of -0.5 … 0.5 (x right, y up) -------------------------------------------------------

def _arc(cx, cy, r, w, a0, a1, n=10) -> list:
    out = []
    t = np.linspace(math.radians(a0), math.radians(a1), n + 1)
    for a, b in zip(t[:-1], t[1:]):
        out.append([(cx + q * math.cos(v), cy + q * math.sin(v)) for q, v in ((r - w / 2, a), (r + w / 2, a), (r + w / 2, b), (r - w / 2, b))])
    return out


def _stroke(a, b, w) -> list:
    return [[tuple(q) for q in C.band(a, b, w / 2)]]


def _disc(cx, cy, r, n=12) -> list:
    return [[(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]]


SIGNS = {
    "accessible": _disc(-0.06, 0.36, 0.075) + _stroke((-0.05, 0.27), (-0.02, 0.0), 0.10) + _stroke((-0.04, 0.12), (0.18, 0.12), 0.06)
    + _stroke((-0.02, 0.0), (0.20, 0.0), 0.09) + _stroke((0.19, 0.03), (0.29, -0.27), 0.08) + _stroke((0.27, -0.26), (0.38, -0.23), 0.07)
    + _arc(0.0, -0.13, 0.22, 0.065, 140, 335, 14),
    "charging": [[(0.10, 0.42), (-0.22, -0.06), (-0.02, -0.06)], [(0.10, 0.42), (-0.02, -0.06), (0.05, 0.08)],
                 [(-0.10, -0.42), (0.22, 0.06), (0.02, 0.06)], [(-0.10, -0.42), (0.02, 0.06), (-0.05, -0.08)]],
    "P": _stroke((-0.18, -0.36), (-0.18, 0.36), 0.13) + _stroke((-0.18, 0.30), (0.05, 0.30), 0.12) + _stroke((-0.18, 0.0), (0.05, 0.0), 0.12)
    + _arc(0.05, 0.15, 0.15, 0.12, -90, 90),
}
_SEG = {"a": ((-0.2, 0.4), (0.2, 0.4)), "b": ((0.2, 0.4), (0.2, 0.0)), "c": ((0.2, 0.0), (0.2, -0.4)), "d": ((-0.2, -0.4), (0.2, -0.4)),
        "e": ((-0.2, 0.0), (-0.2, -0.4)), "f": ((-0.2, 0.4), (-0.2, 0.0)), "g": ((-0.2, 0.0), (0.2, 0.0))}
DIGITS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abfgcd"}


def _text(word: str) -> list:
    """Digits, a point and an m, one unit high: [(polygon)], from x = 0."""
    out, x = [], 0.25
    for ch in word:
        if ch == ".":
            out += [[(p[0] + x - 0.17, p[1]) for p in _stroke((0, -0.45), (0, -0.33), 0.12)[0]]]
            x += 0.22
            continue
        if ch == "m":
            for a, b in (((-0.24, 0.1), (-0.24, -0.45)), ((0.0, 0.05), (0.0, -0.45)), ((0.24, 0.05), (0.24, -0.45)), ((-0.24, 0.05), (0.24, 0.05))):
                out += [[(p[0] + x + 0.1, p[1]) for p in _stroke(a, b, 0.12)[0]]]
            x += 0.75
            continue
        if ch == " ":
            x += 0.25
            continue
        for g in DIGITS[ch]:
            a, b = (np.array(q) for q in _SEG[g])
            d = (b - a) / np.hypot(*(b - a)) * 0.06
            out += [[(p[0] + x, p[1]) for p in _stroke(a - d, b + d, 0.12)[0]]]
        x += 0.62
    return [[(p[0] - x / 2 + 0.05, p[1]) for p in q] for q in out]


def _flat(m: Mesh, polys, at, up: float, size: float, kind: str) -> None:
    """A sign painted on the ground at (x, y, z), its top towards ``up``."""
    c, s = math.cos(up - math.pi / 2), math.sin(up - math.pi / 2)
    for q in polys:
        p = np.array(q) * size
        p = np.column_stack([at[0] + c * p[:, 0] - s * p[:, 1], at[1] + s * p[:, 0] + c * p[:, 1], np.full(len(p), at[2])])
        if C.area(p[:, :2]) < 0:
            p = p[::-1]
        m.face(p, kind)


def _upright(m: Mesh, polys, at, face: float, size: float, kind: str) -> None:
    """A sign on a plate that looks towards ``face``."""
    n, r = np.array([math.cos(face), math.sin(face), 0]), np.array([-math.sin(face), math.cos(face), 0])
    for q in polys:
        p = np.array(q) * size
        p = np.asarray(at) + p[:, :1] * r + p[:, 1:] * np.array([0, 0, 1.0])
        if np.cross(p[1] - p[0], p[2] - p[0]) @ n < 0:
            p = p[::-1]
        m.face(p, kind)


def _arrow(m, at, h, size, z) -> None:
    for q in ([(-1.6, -0.07), (0.6, -0.07), (0.6, 0.07), (-1.6, 0.07)], [(0.55, -0.30), (1.6, 0.0), (0.55, 0.30)]):
        p = np.array(q) * size
        c, s = math.cos(h), math.sin(h)
        m.face(np.column_stack([at[0] + c * p[:, 0] - s * p[:, 1], at[1] + s * p[:, 0] + c * p[:, 1], np.full(len(p), z)]), "white")


def _paint(m: Mesh, plan) -> None:
    for kind, q, z in plan.paint:
        z += PAINT
        if kind == "arrow":
            _arrow(m, *q, z)
        elif kind == "white":
            m.face(np.column_stack([np.array(q), np.full(4, z)]), "white")
        else:                                               # a mark in the bay, read from the lane
            c = np.array(q)
            d = (c[2] - c[1]) / np.hypot(*(c[2] - c[1]))
            at = (c[0] + c[1]) / 2 + (c.mean(0) - (c[0] + c[1]) / 2) * 0.62
            up, h = math.atan2(d[1], d[0]), 0.72
            _flat(m, [[(-1, -1), (1, -1), (1, 1), (-1, 1)]], (*at, z + 0.001), up, h, "blue" if kind == "accessible" else "green")
            _flat(m, SIGNS[kind], (*at, z + 0.003), up, 1.35, "white")


def _lamp(m: Mesh, x, y, z, h, ways) -> None:
    m.tube((x, y, z - 0.05), (x, y, z + 0.5), 0.085, 0.085, "steel", 12)
    m.tube((x, y, z + 0.5), (x, y, z + h), 0.06, 0.04, "steel", 12)
    for a in ways:
        d = np.array([math.cos(a), math.sin(a), 0])
        e = np.array([x, y, z + h])
        m.bar(e, e + d * 0.55 + [0, 0, 0.05], 0.05, 0.05, "steel")
        c = e + d * 0.85 + [0, 0, 0.07]
        m.box(c, (0.62, 0.28, 0.07), "dark", a)
        m.box(c - [0, 0, 0.040], (0.50, 0.20, 0.012), "glow", a)


def lights(plan) -> list:
    """Where lamps give light: (x, y, z, W)."""
    out = [(x + 0.85 * math.cos(a), y + 0.85 * math.sin(a), z + h - 0.05, 260.0 if h < 7 else 600.0) for x, y, z, h, ways in plan.posts for a in ways]
    return out + [(x, y, z - 0.10, 110.0) for x, y, z in plan.tubes]


def _gate(m: Mesh, g) -> None:
    m.prism(C.gate_island(g), -0.05, C.KERB, "kerb", "kerb")
    for k, (x, y, a) in enumerate(C.barrier_posts(g)):
        d = np.array([math.cos(a), math.sin(a), 0])
        m.box((x, y, C.KERB + 0.50), (0.30, 0.34, 1.0), "steel", a), m.box((x, y, C.KERB + 1.02), (0.33, 0.37, 0.05), "dark", a)
        p = np.array([x, y, C.KERB + 0.88]) + d * 0.18
        up = d * math.cos(1.30) + np.array([0, 0, math.sin(1.30)])     # raised: open
        for i in range(8):
            m.bar(p + up * 0.34 * i, p + up * 0.34 * (i + 1), 0.045, 0.09, "red" if i % 2 else "white")
        i = np.array([*g["in"], 0.0]) * (1 if k == 0 else -1)          # where one takes a ticket, before the arm
        q = np.array([x, y, 0.0]) - i * 0.85
        if k == 0:
            m.box(q + [0, 0, C.KERB + 0.58], (0.26, 0.26, 1.16), "blue", a), m.box(q + d * 0.135 + [0, 0, C.KERB + 0.95], (0.012, 0.16, 0.16), "dark", a)


def _things(m: Mesh, plan) -> None:
    for x, y, z, h in plan.chargers:
        d = np.array([math.cos(h), math.sin(h), 0.0])
        m.box((x, y, z + 0.70), (0.20, 0.30, 1.40), "white", h), m.box((x, y, z + 1.42), (0.22, 0.32, 0.04), "dark", h)
        at = np.array([x, y, z])
        m.box(at + d * 0.103 + [0, 0, 1.15], (0.012, 0.20, 0.22), "dark", h), m.box(at + d * 0.103 + [0, 0, 0.80], (0.02, 0.10, 0.10), "dark", h)
        _upright(m, SIGNS["charging"], at + d * 0.103 + [0, 0, 0.45], h, 0.24, "green")
    for x, y, z, h in plan.signs:
        d = np.array([math.cos(h), math.sin(h), 0.0])
        m.tube((x, y, z - 0.05), (x, y, z + 2.25), 0.025, 0.025, "steel")
        at = np.array([x, y, z + 1.95]) + d * 0.035
        m.box(at, (0.012, 0.42, 0.42), "blue", h)
        _upright(m, SIGNS["accessible"], at + d * 0.009, h, 0.36, "white")


def yard(plan) -> Mesh:
    m = Mesh()
    own = plan.spec["kind"] == "own"
    if plan.spec["surface"] == "gravel" and not own:            # task 0860h: the ground itself, a low edging of
        for a, b in C.kerb_line(plan):                          # sleepers round it, its lamps and signs
            m.prism(C.band(a, b, 0.11), -0.05, C.KERB, "kerb", "kerb")
        for x, y, z, h, ways in plan.posts:
            _lamp(m, x, y, z, h, ways)
        _things(m, plan)
        return m
    if not own:
        m.prism(plan.outline, -SKIRT, 0.0, "kerb", "surface")
        for a, b in C.kerb_line(plan):
            m.prism(C.band(a, b, 0.075), -0.05, C.KERB, "kerb", "kerb")
        for q in plan.islands:
            inner = C._inset(q, 0.13)
            m.prism(q, -0.05, C.KERB, "kerb")
            a, b = (np.column_stack([p if C.area(p) > 0 else p[::-1], np.full(len(p), C.KERB)]) for p in (np.array(q), inner))
            m.ring(a, b, "kerb")
            m.face(b - [0, 0, 0.02], "soil", uv=b[:, :2])
        if plan.gate["barriers"]:
            _gate(m, plan.gate)
        for x, y, z, h, ways in plan.posts:
            _lamp(m, x, y, z, h, ways)
    _paint(m, plan)
    if not own:
        _things(m, plan)
    return m


def _ramp(m: Mesh, r) -> None:
    P = np.array(r["line"], float)
    t = np.gradient(P[:, :2], axis=0)
    t = t / np.hypot(*t.T)[:, None]
    n = np.column_stack([-t[:, 1], t[:, 0], np.zeros(len(t))])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
    h = r["half"]
    walls = (-1, 1) if r["kind"] == "round" else (1,)
    A, B = P + n * h, P - n * h                             # left and right edge
    dn = np.array([0, 0, C.PLATE])
    for i in range(len(P) - 1):
        j = i + 1
        uv = [(s[i], -h), (s[j], -h), (s[j], h), (s[i], h)]
        m.face([B[i], B[j], A[j], A[i]], "deck", True, uv)
        m.face([A[i] - dn, A[j] - dn, B[j] - dn, B[i] - dn], "concrete", True, uv[::-1])
        m.face([A[i], A[j], A[j] - dn, A[i] - dn][::1], "concrete", True), m.face([B[i] - dn, B[j] - dn, B[j], B[i]], "concrete", True)
        for w in walls:
            e, o = (A, 1) if w > 0 else (B, -1)
            q = [e[i], e[j], e[j] + n[j] * o * 0.16, e[i] + n[i] * o * 0.16]
            up = np.array([0, 0, 1.0])
            lo = [p - dn for p in q]
            hi = [p + up for p in q]
            m.face(hi if w > 0 else hi[::-1], "concrete", True)
            for a, b in ((0, 1), (2, 3)):
                f = [lo[a], lo[b], hi[b], hi[a]]
                m.face(f if (w < 0) == (a == 0) else f[::-1], "concrete", True)
    if r["kind"] == "straight":                            # the line between up and down
        for i in range(len(P) - 1):
            z = np.array([0, 0, PAINT])
            m.face([P[i] - n[i] * 0.05 + z, P[i + 1] - n[i + 1] * 0.05 + z, P[i + 1] + n[i + 1] * 0.05 + z, P[i] + n[i] * 0.05 + z], "white")
    else:
        for k in (6, 12, 18):                              # it stands on posts at its outer edge
            for e in (A, B):
                q = e[k] + n[k] * (0.08 if e is A else -0.08)
                m.box((q[0], q[1], (q[2] - C.PLATE) / 2), (0.32, 0.32, q[2] - C.PLATE), "concrete", math.atan2(n[k][1], n[k][0]))


def _loops(m: Mesh, outline, z, kind, down=False) -> None:
    from .road_junctions import _tri
    p = np.asarray(outline, float)
    if C.area(p) < 0:
        p = p[::-1]
    for t in _tri([p]):
        q = p[t]
        if C.area(q) < 0:
            q = q[::-1]
        q = q[::-1] if down else q
        m.face(np.column_stack([q, np.full(3, z)]), kind, uv=q)


def storeys(plan) -> Mesh:
    m = Mesh()
    b, s = plan.build, plan.spec
    hu, v0, top_v, nf = b["half_u"], b["v0"], b["v1"] + b["strip"], b["floors"]
    H = C.STOREY
    m.prism(plan.outline, -SKIRT, 0.0, "kerb", "deck")
    if s["ramp"] == "round":                               # the ground under the round ramps
        R = C.MODULE / 2 + C.TURN_W / 2 + 0.6
        y = b["mids"][0] + C.MODULE / 2
        for side in (-1, 1):
            t = np.linspace(-math.pi / 2, math.pi / 2, 25)
            p = [(side * (hu + 1.0 + R * math.cos(q)), y + R * math.sin(q)) for q in t]
            m.prism([(side * (hu - 0.01), y - R), *p, (side * (hu - 0.01), y + R)], -SKIRT, -0.002, "kerb", "deck")
    for f in range(1, nf):
        o, z = C.floor_outline(b, f), f * H
        m.prism(o, z - C.PLATE, z, "concrete")
        _loops(m, o, z, "deck"), _loops(m, o, z - C.PLATE, "concrete", True)
    xs = sorted({x for x, _y in b["columns"]})
    for f in range(nf - 1):
        z = f * H
        for x, y in b["columns"]:
            m.box((x, y, z + (H - C.PLATE) / 2), (C.COLUMN, C.COLUMN, H - C.PLATE), "concrete", bottom=False)
            m.box((x, y, z + 0.35), (C.COLUMN + 0.02, C.COLUMN + 0.02, 0.7), "dark", bottom=False)
        for x in xs:
            m.box((x, (v0 + b["v1"]) / 2, z + H - (C.PLATE + C.BEAM) / 2), (0.34, b["v1"] - v0 - 0.02, C.BEAM - C.PLATE + 0.0), "concrete")
    for f in range(nf):
        for (p, q) in C.parapets(plan, f):
            m.prism(C.band(p, q, 0.08), f * H - 0.01, f * H + 1.0, "concrete", "concrete")
    for r in b["ramps"]:
        _ramp(m, r)
    # fins before the storeys, from over the ground floor to the parapet's top
    z0, z1 = H - 0.45, (nf - 1) * H + 1.12
    links = [(e, y) for e, y, _k in b["links"]]

    def fins(p, q, n):
        p, q, n = np.array(p), np.array(q), np.array(n)
        ln = float(np.hypot(*(q - p)))
        c = max(int(ln / 0.55), 1)
        for k in range(c + 1):
            x, y = p + (q - p) * k / c + n * 0.18
            if any(e * x > 0 and abs(y - yy) < C.TURN_W / 2 + 0.25 for e, yy in links) and abs(n[0]) > 0.5:
                continue
            m.box((x, y, (z0 + z1) / 2), (0.05, 0.22, z1 - z0) if abs(n[1]) > 0.5 else (0.22, 0.05, z1 - z0), "fin")
        for z in [z0 + 0.1] + [f * H + 0.8 for f in range(1, nf)]:
            a, e = p + n * 0.05, q + n * 0.05
            if not links or abs(n[1]) > 0.5:
                m.bar((*a, z), (*e, z), 0.06, 0.08, "steel")
    fins((-hu, v0), (hu, v0), (0, -1)), fins((-hu, top_v), (hu, top_v), (0, 1))
    fins((-hu, v0), (-hu, top_v), (-1, 0)), fins((hu, v0), (hu, top_v), (1, 0))
    for x, y, z in plan.tubes:
        m.box((x, y, z), (1.3, 0.11, 0.07), "steel"), m.box((x, y, z - 0.037), (1.2, 0.08, 0.012), "glow")
    g = plan.gate
    if g["barriers"]:
        _gate(m, g)
    x, w = g["at"][0], g["half"]                           # the height bar with its number, and a P
    for e in (-1, 1):
        m.tube((x + e * (w - 0.3), v0 - 1.4, C.CLEAR + 0.09), (x + e * (w - 0.3), v0 - 1.4, H + 0.15), 0.012, 0.012, "steel", 6)
        m.bar((x + e * (w - 0.3), v0 - 1.4, H + 0.15), (x + e * (w - 0.3), v0, H + 0.15), 0.08, 0.10, "steel")
    n = 10
    for i in range(n):
        a, e = (x - w + 0.15 + (2 * w - 0.3) * q / n for q in (i, i + 1))
        m.tube((a, v0 - 1.4, C.CLEAR + 0.055), (e, v0 - 1.4, C.CLEAR + 0.055), 0.055, 0.055, "red" if i % 2 else "white", 10)
    m.box((x, v0 - 1.44, C.CLEAR + 0.42), (1.15, 0.03, 0.42), "white"), _upright(m, _text(f"{C.CLEAR:.1f} m"), (x, v0 - 1.457, C.CLEAR + 0.42), -math.pi / 2, 0.30, "dark")
    m.box((x + w + 1.3, v0 - 0.36, H + 0.55), (1.6, 0.08, 1.6), "blue"), _upright(m, SIGNS["P"], (x + w + 1.3, v0 - 0.402, H + 0.55), -math.pi / 2, 1.6, "white")
    for x, y, z, h, ways in plan.posts:
        _lamp(m, x, y, z, h, ways)
    _paint(m, plan)
    return m


def mesh(plan) -> Mesh:
    return storeys(plan) if plan.spec["kind"] == "storeys" else yard(plan)
