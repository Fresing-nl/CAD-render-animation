"""What engines and gearboxes are drawn with (task 0896a): castings with ribs, pulleys and their belts, a fan, filters, pipes with clamps, looms in clips.

All in the module's own coordinates, in metres: x = 0 the joint between engine and gearbox, x forward, y left, z = 0 the crankshaft's middle.
``b`` = the ``Bench``. What turns has a name (``node``) and a ``Door`` with ``how`` "spin": ``far`` = (turns per turn of the crankshaft,
the line it turns about as x, y, z).
"""
from __future__ import annotations

import math

import numpy as np

from .. import kit
from ..chassis import _steel as S
from ..chassis._kit import Bench
from ..chassis._steel import rbox
from ..kit import Door, Part, SIDE, part, plate, rounded, tube

ACROSS = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])                  # an outline in (y, z), its thickness along x
FLAT = np.eye(3)                                                       # an outline in (x, y), its thickness upwards
PAINTS = {"grey": "cast_grey", "blue": "cast_blue", "green": "cast_green", "bare": "cast_alu"}
R_BELT = .0032


class Drive(Bench):
    """A bench that knows its paint and its condition, and how far the driveline leans (``tilt``, degrees: the gearbox lies lower than the fan)."""
    def __init__(self, v):
        super().__init__(v)
        self.c = v.close
        got = v._got
        self.ports, self.tilt = {}, got.get("tilt", 0.0)
        self.paint, self.state = PAINTS[got.get("colour", "grey")], got.get("condition", "clean")

    def sides(self, close, near):
        """How many sides a round piece has; by itself, on a stand, one looks from nearer than at a truck."""
        return close if self.c else near * 2 if self.v._got.get("lever") else near

    def spin(self, node, at, ratio=1.0):
        self.doors[node] = Door(tuple(float(q) for q in at), "spin", (float(ratio), 1.0, 0.0, 0.0))
        return node

    def mouths(self):
        """By itself, with nothing on its pipes, one looks into them: the closed end goes, a wall and a dark inside come."""
        new = []
        for name, p in self.ports.items():
            if name not in ("charge_in", "charge_out", "water_in", "water_out", "air"):
                continue
            p = np.asarray(p, float)
            for k, q in enumerate(self.out):
                if "PIPE" not in q.name or np.linalg.norm(q.V - p, axis=1).min() > .002:       # (its end has a point in its middle)
                    continue
                M = q.V[q.T].mean(1)
                N = np.cross(q.V[q.T[:, 1]] - q.V[q.T[:, 0]], q.V[q.T[:, 2]] - q.V[q.T[:, 0]])
                N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
                near = np.linalg.norm(q.V[q.T] - p, axis=2).max(1) < .09
                if not near.any():
                    continue
                u = max((N[i] for i in np.flatnonzero(near & (np.abs(((M - p) * N).sum(1)) < .0015))), key=lambda n: (near & (N @ n > .999) & (np.abs((M - p) @ n) < .0015)).sum(), default=None)
                if u is None:
                    continue
                lid = near & (N @ u > .999) & (np.abs((M - p) @ u) < .0015)
                if lid.sum() < 4:
                    continue
                r = float(np.linalg.norm(q.V[q.T[lid]].reshape(-1, 3) - p, axis=1).max())
                self.out[k] = kit.part(q.name, q.mat, q.V, q.T[~lid], 40, q.node)
                new += [S.turned(q.name, q.mat, [(r, 0), (r - .0040, 0), (r - .0040, .030)], p, p - u, 22), S.turned("PIPE INSIDE", "dark", [(r - .0040, .030), (r - .0044, .085), (0, .086)], p, p - u, 22)]
        self.out += new

    def done(self, zone=0):
        if self.c and self.v._got.get("lever"):
            self.mouths()
        worn = {"used": USED, "oily": OILY}.get(self.state, {})
        for p in self.out:
            p.mat = worn.get(p.mat, p.mat)
        if self.tilt:
            R = lean(self.tilt)
            self.out = [p.moved(R) for p in self.out]
            for k, d in self.doors.items():
                self.doors[k] = Door(tuple(float(q) for q in R @ np.array(d.pivot)), d.how, (d.far[0], *(float(q) for q in R @ np.array(d.far[1:]))))
        return super().done(zone)


def lean(deg) -> np.ndarray:
    """Turned about the line across the joint of engine and gearbox: the front goes up."""
    c, q = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, -q], [0, 1.0, 0], [q, 0, c]])


USED = {"cast_alu": "used_alu", "alu": "used_alu", "hot": "rust", "zinc": "steel"}
OILY = {"cast_alu": "oily_alu", "alu": "oily_alu", "cast_grey": "oily_grey", "cast_blue": "oily_blue", "cast_green": "oily_green", "castiron": "oily_iron", "hot": "rust", "zinc": "steel"}


# --------------------------------------------------------------------------------------------- castings
def skin(name, mat, xs, section, node="body", angle=38) -> Part:
    """A casting along x: ``section(x)`` -> its (y, z) outline, always as many points."""
    return S.loft(name, mat, [(x, section(x)) for x in xs], "x", angle, node)


def ribs_x(name, mat, xs, y, side, z0, z1, h=.010, t=.007) -> list:
    """Upright ribs on a side wall."""
    return [rbox(name, mat, (t, h * 2, z1 - z0), (x, side * y, (z0 + z1) / 2), .003, 1) for x in xs]


def ribs_z(name, mat, zs, y, side, x0, x1, h=.010, t=.007) -> list:
    """Ribs lengthwise on a side wall."""
    return [rbox(name, mat, (abs(x1 - x0), h * 2, t), ((x0 + x1) / 2, side * y, z), .003, 1) for z in zs]


def lattice(name, mat, x0, x1, z0, z1, y, side, step=.075, h=.012, t=.008) -> Part:
    """Crossing ribs, as on the sides of a light gearbox: one web of diamonds on a wall at ``y``."""
    segs = []
    W, H = x1 - x0, z1 - z0
    for sgn in (1, -1):
        for k in range(-int(H / step) - 1, int(W / step) + 2):
            a = np.array([x0 + k * step, z0 if sgn > 0 else z1])       # a line at 45 degrees, cut to the rectangle
            d = np.array([1.0, float(sgn)])
            lo = max((x0 - a[0]) / d[0], 0.0)
            hi = min((x1 - a[0]) / d[0], H)
            if hi - lo > step * .25:
                segs.append((a + d * lo, a + d * hi, sgn))
    V, T = [], []
    for a, e, sgn in segs:
        u = (e - a) / np.linalg.norm(e - a)
        n = np.array([-u[1], u[0]]) * t / 2
        q = [a - n * 1.5, a - n * .7, a + n * .7, a + n * 1.5]
        r = [e - n * 1.5, e - n * .7, e + n * .7, e + n * 1.5]
        tall = h if sgn > 0 else h * .93                               # (two of one height would lie in one plane where they cross)
        up = [0, tall, tall, 0]
        k = 8 * len(V)
        V.append([(p[0], side * (y + w), p[1]) for p, w in zip([*q, *r], up * 2)])
        for i in range(3):
            T += [(k + i, k + i + 1, k + 5 + i), (k + i, k + 5 + i, k + 4 + i)]
        T += [(k, k + 2, k + 1), (k, k + 3, k + 2), (k + 4, k + 5, k + 6), (k + 4, k + 6, k + 7)]
    T = np.array(T)
    return part(name, mat, np.array(V).reshape(-1, 3), T[:, ::-1] if side > 0 else T, 25)


def cover(b, name, mat, outline, frame, w0, w1, bolt=True, bevel=.004, af=.013, inset=.012, mat2="steel", step=.09) -> None:
    """A lid: a plate with broken edges and bolts all along its rim. ``w1`` = its outer face."""
    lo, hi = min(w0, w1), max(w0, w1)
    b.add(plate(name, mat, outline, frame, lo, hi, bevel if b.c else 0))
    if bolt and b.c:
        pts = along(shrink(outline, inset), step)
        d = frame[:, 2] * (1 if w1 > w0 else -1)
        b.add(S.bolts(name + " BOLT", mat2, [frame @ np.array([u, w, w1]) for u, w in pts], d, af, .008))


def shrink(outline, by):
    """The outline drawn in by ``by``."""
    q = kit.cross(outline).offset(-by, kit.m3.JoinType.Round, 2.0, 16).to_polygons()
    return np.asarray(max(q, key=len)) if q else np.asarray(outline)


def along(P, step):
    """Points about ``step`` apart along a closed outline."""
    P = np.asarray(P, float)
    Q = np.r_[P, P[:1]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    n = max(3, round(s[-1] / step))
    t = np.arange(n) * s[-1] / n
    return np.stack([np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])], 1)


def flange_bolts(b, name, x, cy, cz, r, n, look, a0=0.0, a1=360.0, af=.015, mat="steel"):
    if b.c:
        a = np.radians(np.linspace(a0, a1, n, endpoint=abs(a1 - a0) < 359))
        b.add(S.bolts(name, mat, np.stack([np.full(len(a), x), cy + r * np.cos(a), cz + r * np.sin(a)], 1), (look, 0, 0), af, .010))


# --------------------------------------------------------------------------------------------- pipes, hoses, looms
def pipe(b, name, mat, pts, r, n=12, spline=5, ends=False, node="body") -> None:
    """A pipe; ``ends`` = a bead and a clamp where a hose or the next pipe begins."""
    b.add(tube(name, mat, pts, r, n if b.c else 6, node, spline=spline if b.c else 2 if b.near else 0))
    if ends and b.c:
        P = np.asarray(pts, float)
        for a, e in ((P[0], P[1]), (P[-1], P[-2])):
            clamp(b, a + (e - a) / np.linalg.norm(e - a) * .018, e - a, r if np.isscalar(r) else r[0])


def clamp(b, at, d, r, w=.011) -> None:
    """A band round a hose with its screw."""
    at, d = np.asarray(at, float), np.asarray(d, float) / np.linalg.norm(d)
    b.add(S.turned("HOSE CLAMP", "stainless", [(r, 0), (r + .0028, 0), (r + .0028, w), (r, w)], at - d * w / 2, at + d, 14),
          rbox("HOSE CLAMP", "stainless", (.009, w * .9, .018), (0, 0, 0), .002, 1).moved(S.turn_to(d), at + S.turn_to(d)[:, 0] * (r + .005)))


def loom(b, pts, r=.008, mat="black", clip=True, every=.16, out=None) -> None:
    """Wires in a ribbed tube, held by clips every ``every`` metres; ``out`` = which way the clips' feet point."""
    if not b.near:
        return
    b.add(tube("LOOM", mat, pts, r, 7 if b.c else 4, spline=5 if b.c else 1))
    if not (b.c and clip):
        return
    P = np.asarray(pts, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for t in np.arange(every * .6, s[-1], every):
        k = min(int(np.searchsorted(s, t)) - 1, len(P) - 2)
        d = (P[k + 1] - P[k]) / np.linalg.norm(P[k + 1] - P[k])
        f = (t - s[k]) / (s[k + 1] - s[k])
        if .25 < f < .75 or len(P) == 2:                               # (between the bends: the drawn line is rounder than its points)
            continue
        q = P[k + (1 if f > .5 else 0)]
        b.add(S.turned("LOOM CLIP", "black", [(r, 0), (r + .003, 0), (r + .003, .012), (r, .012)], q - d * .006, q + d, 9))


def plug(b, at, look, size=(.030, .034, .022), mat="black") -> None:
    """An electric plug with its coloured lock."""
    R = S.turn_to(look)
    b.add(rbox("PLUG", mat, size, (0, size[1] / 2, 0), .004, 1).moved(R, at), rbox("PLUG LOCK", "yellow_hose", (size[0] * .7, .006, size[2] * 1.12), (0, size[1] * .55, 0), 0, 0).moved(R, at))


def filters(b, name, at, h=.24, r=.054, mat="plate_white", cap="black", down=True) -> None:
    """A spin-on cartridge: it hangs from (or stands on) its head at ``at``."""
    s = -1 if down else 1
    at = np.asarray(at, float)
    n = 24 if b.c else 8
    p = [(0, 0), (r * .92, 0), (r, .008), (r, h - .030), (r * .985, h - .022), (r * .94, h - .010), (r * .80, h - .002), (0, h)]
    b.add(S.turned(name, mat, p, at, at + [0, 0, s], n),
          S.turned(name + " HEAD", cap, [(0, 0), (r * 1.05, 0), (r * 1.08, .006), (r * 1.08, .024), (r * .8, .034), (0, .034)], at, at - [0, 0, s], n))
    if b.c:                                                           # the grip at its end, a label band
        a = np.arange(12) * math.pi / 6
        b.add(*[rbox(name + " GRIP", mat, (.006, .010, .024), (r * .955, 0, 0), 0, 0).moved(np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.]]), at + [0, 0, s * (h - .026)]) for t in a],
              S.turned(name + " LABEL", "mark_blue", [(r + .0005, 0), (r + .0008, 0), (r + .0008, .045), (r + .0005, .045)], at + [0, 0, s * h * .38], at + [0, 0, s * 9], n))


# --------------------------------------------------------------------------------------------- the belt drive
def pulley(b, node, x, y, z, r, w=.030, holes=0, mat="black", hub="steel", ratio=1.0, damper=False) -> None:
    """A belt pulley whose belt runs at x … x + w. ``damper`` = the heavy one on the crankshaft, with a rubber ring."""
    c, n = b.c, (40 if r > .12 else 28) if b.c else 10
    b.spin(node, (x, y, z), ratio)
    p = [(r * .45, .004), (r - .012, .004), (r - .002, 0), (r + .003, 0), (r + .003, .003), (r - .001, .004), (r - .001, w - .004), (r + .003, w - .003), (r + .003, w), (r - .008, w), (r - .012, w * .55), (r * .45, w * .50), (r * .42, w * .95), (0, w * .95)]
    b.add(S.turned("PULLEY", mat, p, (x, y, z), (x + 1, y, z), n, node=node))
    if not c:
        return
    if damper:
        b.add(S.turned("VIBRATION DAMPER", "castiron", [(r * .60, 0), (r * 1.10, 0), (r * 1.13, .006), (r * 1.13, .034), (r * 1.10, .040), (r * .60, .040)], (x - .046, y, z), (x, y, z), n, node=node),
              S.turned("DAMPER RING", "rubber", [(r * .80, 0), (r * .88, 0), (r * .88, .003), (r * .80, .003)], (x - .0065, y, z), (x, y, z), n, node=node))
    k = 6 if r > .05 else 1
    if k > 1:
        a = np.radians(np.arange(k) * 60 + 20)
        b.add(S.bolts("PULLEY BOLT", hub, [(x + w * .95, y + r * .27 * math.cos(t), z + r * .27 * math.sin(t)) for t in a], (1, 0, 0), .014, .010, node))
    else:
        b.add(S.bolts("PULLEY BOLT", hub, [(x + w * .95, y, z)], (1, 0, 0), .019, .012, node))
    for t in np.radians(np.arange(holes) * 360 / holes) if holes else ():
        b.add(S.turned("PULLEY HOLE", "dark", [(0, 0), (r * .13, 0), (r * .13, .0006), (0, .0006)], (x + w * .535, y + r * .66 * math.cos(t), z + r * .66 * math.sin(t)), (x + 1, y + r * .66 * math.cos(t), z + r * .66 * math.sin(t)), 12, node=node))


def belt_path(wheels, t=0.0, step=14.0) -> np.ndarray:
    """The closed line of a belt in (y, z) round ``wheels`` = [(y, z, r, way)]: ``way`` 1 = the belt runs round it anticlockwise, −1 clockwise
    (its back lies on that wheel). In the order the belt meets them. ``t`` = how far outside the wheels the line runs."""
    n, legs = len(wheels), []
    for k in range(n):                                                # the tangent from each wheel to the next
        (y0, z0, r0, s0), (y1, z1, r1, s1) = wheels[k], wheels[(k + 1) % n]
        r0, r1 = r0 + t, r1 + t
        d = np.array([y1 - y0, z1 - z0])
        L = np.linalg.norm(d)
        u = d / L
        v = np.array([u[1], -u[0]])                                   # to the right of the way: anticlockwise wheels lie left of the belt
        q = (s0 * r0 - s1 * r1) / L
        nrm = v * math.sqrt(max(0.0, 1 - q * q)) + u * q              # the direction from the middle to the belt, for way 1
        legs.append((np.array([y0, z0]) + nrm * r0 * s0, np.array([y1, z1]) + nrm * r1 * s1))
    out = []
    for k in range(n):
        y, z, r, s = wheels[k]
        a, e = legs[k - 1][1] - (y, z), legs[k][0] - (y, z)
        a0, a1 = math.atan2(a[1], a[0]), math.atan2(e[1], e[0])
        turn = (a1 - a0) % (2 * math.pi) if s > 0 else -((a0 - a1) % (2 * math.pi))
        if abs(turn) > 2 * math.pi - .05:
            turn = 0.0
        m = max(1, math.ceil(abs(math.degrees(turn)) / step))
        for q in range(m + 1):
            w = a0 + turn * q / m
            out.append((y + (r + t) * math.cos(w), z + (r + t) * math.sin(w)))
    return np.array(out)


def belt(b, x, w, wheels, thick=.006) -> None:
    """A ribbed belt from x to x + w round the wheels: a band with a thickness."""
    P = belt_path(wheels, R_BELT, 14 if b.c else 40)
    n = len(P)
    d = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    m = np.stack([d[:, 1], -d[:, 0]], 1)
    o, i = P + m * thick / 2, P - m * thick / 2
    V = np.concatenate([np.c_[np.full(n, a), q] for a, q in ((x, i), (x, o), (x + w, o), (x + w, i))])
    k, j, T = np.arange(n), (np.arange(n) + 1) % n, []
    for a in range(4):
        e = (a + 1) % 4
        T += [np.stack([a * n + k, a * n + j, e * n + j], 1), np.stack([a * n + k, e * n + j, e * n + k], 1)]
    b.add(part("BELT", "rubber", V, np.concatenate(T)[:, ::-1], 40))


# --------------------------------------------------------------------------------------------- the fan
def fan(b, node, x, y, z, r, blades=11, ring=False, ratio=1.0, mat="fan", hub=.125) -> None:
    """The cooling fan: curved blades on a drum, the viscous clutch with its fins, on request a ring round the tips. Blows backwards."""
    b.spin(node, (x, y, z), ratio)
    c = b.c
    n = 32 if c else 12
    b.add(S.turned("FAN HUB", mat, [(0, 0), (hub, 0), (hub + .006, .006), (hub + .006, .062), (hub, .068), (hub * .86, .068), (hub * .86, .050), (0, .050)], (x - .034, y, z), (x + 1, y, z), n, node=node),
          S.turned("FAN CLUTCH", "used_alu", [(0, 0), (hub * .80, 0), (hub * .84, .006), (hub * .84, .016), (hub * .70, .022), (hub * .24, .024), (hub * .22, .040), (hub * .10, .044), (0, .044)], (x + .016, y, z), (x + 1, y, z), n, node=node))
    if c:                                                             # the clutch's cooling fins
        a = np.radians(np.arange(40) * 9)
        F = [rbox("FAN CLUTCH FIN", "used_alu", (.020, hub * .56, .0035), (0, hub * .53, 0), 0, 0, node) for _ in a]
        b.add(kit.join([q.moved(np.array([[1., 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]), (x + .045, y, z)) for q, t in zip(F, a)]),
              S.bolts("FAN CLUTCH BOLT", "steel", [(x + .035, y + hub * .77 * math.cos(t), z + hub * .77 * math.sin(t)) for t in np.radians(np.arange(6) * 60 + 6)], (1, 0, 0), .013, .008, node))
    m, k = (9, 7) if c else (3, 3)
    R = np.linspace(hub * .98, r * (.985 if ring else 1.0), m)
    out = []
    for q in range(blades):
        th0 = 2 * math.pi * q / blades
        f = np.linspace(0, 1, m)
        chord = np.radians(360 / blades) * (.80 + .22 * np.sin(math.pi * f)) * R * np.linspace(1.0, .74, m)
        pitch = np.radians(np.linspace(46, 24, m))
        sweep = np.radians(-10) * f ** 1.6
        rows = []
        for i in range(m):
            s = np.linspace(-.5, .5, k)
            bow = .085 * chord[i] * (1 - (2 * s) ** 2)
            ax = s * chord[i] * math.sin(pitch[i]) + bow * math.cos(pitch[i])
            ta = s * chord[i] * math.cos(pitch[i]) - bow * math.sin(pitch[i])
            th = th0 + sweep[i] + ta / R[i]
            rows.append(np.stack([x + ax, y + R[i] * np.cos(th), z + R[i] * np.sin(th)], 1))
        front = np.array(rows)
        nr = np.cross(np.gradient(front, axis=0), np.gradient(front, axis=1))
        nr /= np.linalg.norm(nr, axis=2, keepdims=True)
        thick = .0045 * np.sin(np.linspace(.12, math.pi - .12, k))[None, :, None]
        A, B = (front + nr * thick / 2).reshape(-1, 3), (front - nr * thick / 2).reshape(-1, 3)
        g = lambda i, j: i * k + j                                                                     # noqa: E731
        T, off = [], m * k
        for i in range(m - 1):
            for j in range(k - 1):
                T += [(g(i, j), g(i + 1, j), g(i + 1, j + 1)), (g(i, j), g(i + 1, j + 1), g(i, j + 1))]
                T += [(off + g(i, j), off + g(i + 1, j + 1), off + g(i + 1, j)), (off + g(i, j), off + g(i, j + 1), off + g(i + 1, j + 1))]
        rim = [g(i, 0) for i in range(m)] + [g(m - 1, j) for j in range(1, k)] + [g(i, k - 1) for i in range(m - 2, -1, -1)]
        for u, w in zip(rim[:-1], rim[1:]):
            T += [(u, off + u, w), (w, off + u, off + w)]
        V, T = np.concatenate([A, B]), np.array(T)
        e = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        if np.einsum("ij,ij->", V[T].mean(1) - V.mean(0), e) < 0:
            T = T[:, ::-1]
        out.append(part("FAN BLADE", mat, V, T, 50, node))
    b.add(kit.join(out))
    if ring:
        b.add(S.turned("FAN RING", mat, [(r - .004, 0), (r + .004, 0), (r + .006, .004), (r + .004, .064), (r + .012, .070), (r + .012, .074), (r - .002, .072), (r - .004, .066)], (x - .036, y, z), (x + 1, y, z), 56 if c else 16, node=node))


# --------------------------------------------------------------------------------------------- what is bolted on
def alternator(b, x, y, z, side=1, k=1.0) -> None:
    """Behind its pulley at x: an aluminium drum with slots, the copper behind them."""
    n = 24 if b.c else 8
    r, L = .073 * k, .155 * k
    b.add(S.turned("ALTERNATOR", "cast_alu", [(0, 0), (r * .8, 0), (r, .012), (r, .044), (r * .97, .046), (r * .97, L - .046), (r, L - .044), (r, L - .014), (r * .82, L), (0, L)], (x, y, z), (x - 1, y, z), n))
    if b.c:
        for x0 in (x - .030, x - L + .030):
            b.add(*[rbox("ALTERNATOR SLOT", "copper", (.026, .003, .008), (x0, y + (r - .0008) * math.cos(t), z + (r - .0008) * math.sin(t)), 0, 0).moved(np.eye(3)) if abs(math.cos(t)) > .7 else
                    rbox("ALTERNATOR SLOT", "copper", (.026, .008, .003), (x0, y + (r - .0008) * math.cos(t), z + (r - .0008) * math.sin(t)), 0, 0) for t in np.radians(np.arange(14) * 360 / 14)])
        b.add(rbox("ALTERNATOR FOOT", "cast_alu", (.030, .05, .05), (x - .055, y - side * .045, z - r * .8), .006, 1), rbox("ALTERNATOR REGULATOR", "black", (.022, .070, .050), (x - L - .008, y, z + .01), .005, 1))
        S_ = S.turned("ALTERNATOR POST", "zinc", [(0, 0), (.007, 0), (.007, .022), (0, .022)], (x - L - .018, y + side * .03, z - .03), (x - L - 1, y + side * .03, z - .03), 6)
        b.add(S_)


def starter(b, x, y, z, k=1.0) -> None:
    """Its nose in the flywheel's housing at x, the motor lying forward beside the block, the solenoid on it."""
    n, L = 20 if b.c else 8, .30 * k
    b.add(S.turned("STARTER", "black", [(0, 0), (.046, 0), (.046, .05), (.058, .058), (.058, L - .03), (.050, L - .012), (.024, L), (0, L)], (x, y, z), (x + 1, y, z), n),
          S.turned("STARTER SOLENOID", "black", [(0, 0), (.030, 0), (.030, .115), (.024, .122), (0, .122)], (x + .05, y, z + .078), (x + 1, y, z + .078), max(8, n - 6)))
    if b.c:
        b.add(S.turned("STARTER BAND", "zinc", [(.058, 0), (.0596, 0), (.0596, .012), (.058, .012)], (x + .10, y, z), (x + 1, y, z), n), S.turned("STARTER POST", "copper", [(0, 0), (.006, 0), (.006, .024), (0, .024)], (x + .172, y, z + .09), (x + 1, y, z + .09), 6),
              rbox("STARTER FLANGE", "castiron", (.014, .150, .060), (x + .008, y, z), .010, 1))


def compressor(b, x, y, z, side=1, cyl=1) -> None:
    """The air compressor: a ribbed crankcase, a finned head with its pipes. x = its rear face (on the timing case), y = its middle."""
    n = 20 if b.c else 8
    L = .20 if cyl == 1 else .30
    b.add(rbox("COMPRESSOR", "cast_alu", (L, .165, .20), (x + L / 2, y, z), .018, 2 if b.c else 0), rbox("COMPRESSOR", "cast_alu", (L - .03, .150, .10), (x + L / 2, y, z + .145), .010, 1),
          rbox("COMPRESSOR HEAD", "alu", (L - .01, .166, .036), (x + L / 2, y, z + .214), .008, 1))
    if not b.c:
        return
    b.add(*[rbox("COMPRESSOR FIN", "cast_alu", (L - .015, .164, .005), (x + L / 2, y, z + q), 0, 0) for q in np.linspace(.108, .186, 6)],
          *ribs_x("COMPRESSOR RIB", "cast_alu", np.linspace(x + .035, x + L - .035, 4), y * side + .0825, side, z - .085, z + .085, .009), *ribs_z("COMPRESSOR RIB", "cast_alu", (z - .035, z + .035), y * side + .0825, side, x + .01, x + L - .01, .008),
          S.bolts("COMPRESSOR BOLT", "steel", [(x + p, y + q, z + .232) for p in (.022, L / 2, L - .022) for q in (-.066, .066)], (0, 0, 1), .014, .010),
          S.turned("COMPRESSOR END", "cast_alu", [(0, 0), (.060, 0), (.060, .012), (.045, .020), (0, .020)], (x + L, y, z), (x + 9, y, z), n), S.bolts("COMPRESSOR BOLT", "steel", [(x + L + .012, y + .048 * math.cos(t), z + .048 * math.sin(t)) for t in np.radians(np.arange(5) * 72)], (1, 0, 0), .012, .008))


def turbo(b, x, y, z, k=1.0, side=-1, oil=True) -> dict:
    """A turbocharger lying lengthwise at x: the compressor's snail in front, bearing in the middle, the turbine's snail behind. -> where its
    pipes go: air in (front), air out, exhaust in, exhaust out (behind)."""
    c, n = b.c, 28 if b.c else 10

    def snail(name, mat, x0, w, R, r, a0, way):
        """A volute: a tube that gets thicker on its way round."""
        a = np.linspace(0, 1, 19 if c else 8)
        t = a0 + way * a * 1.86 * math.pi
        rr = r * (.34 + .66 * a)
        P = np.stack([np.full(len(a), x0), y + (R + rr * .35) * np.cos(t), z + (R + rr * .35) * np.sin(t)], 1)
        end = P[-1] + np.array([0, -math.sin(t[-1]), math.cos(t[-1])]) * way * r * 1.5
        b.add(tube(name, mat, np.r_[P, end[None]], np.r_[rr, r], 12 if c else 6))
        return end
    air_out = snail("TURBO COMPRESSOR", "cast_alu", x + .070 * k, .05, .052 * k, .034 * k, math.radians(100), 1)
    gas_in = snail("TURBO TURBINE", "hot", x - .085 * k, .06, .050 * k, .036 * k, math.radians(-60), 1)
    A = lambda name, mat, prof, x0, d=1: b.add(S.turned(name, mat, [(p * k, q * k) for p, q in prof], (x0, y, z), (x0 + d, y, z), n))       # noqa: E731
    A("TURBO COMPRESSOR", "cast_alu", [(0, 0), (.074, 0), (.080, .010), (.076, .040), (.052, .060), (.050, .092), (.054, .094), (.054, .106), (.046, .106), (.040, .060), (0, .058)], x + .036 * k)
    A("TURBO BEARING", "castiron", [(.034, 0), (.044, .004), (.040, .030), (.040, .062), (.052, .072), (.052, .080), (0, .080)], x - .044 * k)
    A("TURBO TURBINE", "hot", [(0, 0), (.072, 0), (.078, .008), (.074, .046), (.056, .066), (.054, .090), (.064, .092), (.064, .104), (.050, .104), (.044, .066), (0, .064)], x - .044 * k, -1)
    if c:
        A("TURBO BAND", "stainless", [(.078, 0), (.083, 0), (.083, .009), (.078, .009)], x + .030 * k)
        A("TURBO BAND", "stainless", [(.076, 0), (.081, 0), (.081, .009), (.076, .009)], x - .052 * k)
        A("TURBO WHEEL", "alu", [(0, 0), (.020, 0), (.012, .020), (0, .024)], x + .092 * k)
        for q in range(8):                                            # the wheel one sees in its mouth
            t = q * math.pi / 4
            b.add(rbox("TURBO WHEEL", "alu", (.012 * k, .030 * k, .002), (0, .024 * k, 0), 0, 0).moved(np.array([[1., 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]), (x + .096 * k, y, z)))
        if oil:
            b.add(tube("OIL PIPE", "steel", [(x - .004, y, z + .040 * k), (x - .004, y, z + .11 * k), (x + .02, y - side * .07, z + .16 * k), (x + .03, y - side * .13, z + .16 * k)], .006, 7, spline=4))
        b.add(tube("OIL PIPE", "steel", [(x - .004, y, z - .038 * k), (x - .004, y - side * .02, z - .075 * k), (x, y - side * .10, z - .11 * k), (x, y - side * .13, z - .22 * k)], .011, 8, spline=4),
              S.turned("WASTEGATE", "zinc", [(0, 0), (.030, 0), (.036, .006), (.036, .018), (.034, .036), (.012, .044), (0, .044)], (x - .01, y + side * .10 * k, z + .085 * k), (x + 1, y + side * .10 * k, z + .085 * k), 16),
              tube("WASTEGATE", "steel", [(x - .01, y + side * .10 * k, z + .085 * k), (x - .10 * k, y + side * .09 * k, z + .05 * k)], .004, 6))
    return {"air_in": np.array([x + .142 * k, y, z]), "air_out": air_out, "gas_in": gas_in, "gas_out": np.array([x - .148 * k, y, z]), "r_in": .050 * k, "r_out": .034 * k, "r_gas": .058 * k}


def foot(b, name, x, s, y0, rise=.030, high=.060) -> None:
    """A cast arm from the case at y0 out to a rubber block; that stands on the lower flange of the frame's rail, wherever the driveline leans."""
    c, P = b.c, "castiron"
    z = .036 - x * math.sin(math.radians(b.tilt))                 # the block's upper face (``truck_drive.AT``: the joint lies .235 below the frame's upper edge)
    y1, n = .358, 14 if c else 8
    b.ports[f"foot_{1 + sum(k.startswith('foot') for k in b.ports)}"] = (x, s * y1, z - .060)
    R = lambda hx, hz, q: S.ring(hx, hz, 5, n, x, q)                                                   # noqa: E731
    b.add(S.loft(name + " FOOT", P, [(s * y0, R(.058, high, z + rise)), (s * (y0 + .03), R(.048, high * .77, z + rise * .93)), (s * (y1 - .040), R(.043, .020, z + .020)), (s * (y1 + .046), R(.043, .014, z + .014))], "y", 36))
    if b.near:
        b.add(S.turned(name + " MOUNT", "rubber", [(0, 0), (.040, 0), (.048, .010), (.048, .042), (.040, .052), (0, .052)], (x, s * y1, z), (x, s * y1, -9), 18 if c else 8))
    if c:
        b.add(S.turned(name + " MOUNT PLATE", P, [(0, 0), (.052, 0), (.052, .008), (0, .008)], (x, s * y1, z - .052), (x, s * y1, -9), 18), S.bolts(name + " MOUNT BOLT", "zinc", [(x, s * y1, z + .029)], (0, 0, 1), .026, .016),
              S.bolts(name + " FOOT BOLT", "steel", [(x + dx, s * (y0 + .012), z + rise + dz) for dx in (-.038, .038) for dz in (high * .67, -high * .67)], (0, s, 0), .018, .012), rbox(name + " FOOT RIB", P, (.010, max(.03, y1 - y0 - .07), .040), (x, s * (y0 + y1 - .03) / 2, z + .015 + rise), .004, 1))


def lifting_eye(b, x, y, z, mat="black") -> None:
    b.ports[f"eye_{1 + sum(k.startswith('eye') for k in b.ports)}"] = (x, y, z + .055)
    b.add(plate("LIFTING EYE", mat, rounded([(x - .045, z), (x + .045, z), (x + .032, z + .085), (x - .032, z + .085)], [.004, .004, .030, .030], 4 if b.c else 2), SIDE, y - .006, y + .006, .002 if b.c else 0, holes=[kit.circle(x, z + .055, .016, 12 if b.c else 6)]))
    if b.c:
        b.add(S.bolts("LIFTING EYE BOLT", "steel", [(x - .028, y + .006, z + .014), (x + .028, y + .006, z + .014)], (0, 1, 0), .016, .010))


def badge(b, x, z, y, side, w=.20, h=.040, mat="black", letters="FR") -> None:
    """A raised field with our own mark: two slanting bars."""
    b.add(rbox("BADGE", mat, (w, .008, h), (x, side * y, z), .003, 1))
    for k in range(3):
        o = [(x - .040 + .030 * k, z - h * .30), (x - .022 + .030 * k, z - h * .30), (x - .008 + .030 * k, z + h * .30), (x - .026 + .030 * k, z + h * .30)]
        b.add(plate("BADGE", "stainless", o, SIDE, *sorted((side * (y + .004), side * (y + .0055)))))
