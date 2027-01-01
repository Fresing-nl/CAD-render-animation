"""What the buses are made with (task 0888b; no Blender). How to go from photos to a bus: ``tasks/0888/BUS-WAY.md``.

A bus is laid out from tiles (``bus_space.py``). Its **ends** – front and rear – are curved: ``End`` = the skin of a van (``van_kit.Form`` and its
``Sheet``), cut off where the sides begin, so all the van's words work on it: panes, sunk lamps, pressings, joints. Its **sides** are flat: ``Tile`` =
a bench that lays pieces of sheet with a turned edge, a real joint between them and something dark behind it. The roof's edge is worked out by the same rule
as the ends' (``shoulder``), so the three meet without a step.

Metres; x forward, y left, z up from the road. A tile is drawn on the left: its front end x = 0, back to ``-v.length``, its face y = ``v.half``.
The rear is drawn as if it were a front (x = 0 where the sides end, +x backwards) and turned round at the end (``End.done(turn=True)``).
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .bus_parts._kit import Wall, flat                                                  # noqa: F401
from .kit import (LEVEL, Door, Model, Part, add_lips, bar, circle, cross, cutter, loops, m3, part, plate, rbox, rect, revolve, rounded, smoothstep, tube, weld, FRONT, SIDE, TOP)      # noqa: F401
from .modular import swapped
from .parts import bowl, dress, fr_badge, lamp_box, lamp_over, number_plate, opened, piece, resample, round_lamp, tagged                                        # noqa: F401
from .van_kit import Cut, Form, Pressed, Sheet, Van, curve, fewer, grown, grown_cut, halves, less, poly_sd, sym, through        # noqa: F401

LOW = .685                              # the line between skirt and side of a city bus, metres above the road
SKIRT = "bumper"                        # what the skirt, the arches and the bumpers are painted with (the second colour)
JOINT = .005                            # a joint between two pieces of sheet
GLUED = .010                            # … between two panes
BEHIND = .024                           # how far behind the face the dark of a joint lies
ROUND = 1.24                            # as ``van_kit._round``: a corner of radius r begins this much earlier


# --------------------------------------------------------------------------------------------- what all pieces of one bus share
def tuck(z, skirt=.29):
    """How far the side goes in at its lower edge."""
    return -.018 * np.clip((skirt + .11 - np.asarray(z, float)) / .11, 0, 1.1) ** 2


def shoulder(half, top, r=.30, fall=.012, n=9, inner=None):
    """The roof's edge from the side up to ``inner`` (metres from the middle) as (y, z): the same line ``Form`` has with these numbers."""
    R = r * ROUND
    t = np.linspace(0, math.pi / 2, 60)
    y, z = half - R + R * np.cos(t) ** .8, top - R + R * np.sin(t) ** .8
    P = np.stack([y, z - fall * y * y], 1)
    if inner is not None and inner < P[-1, 0]:
        P = np.concatenate([P, [(inner, top - fall * inner * inner)]])
    elif inner is not None:
        k = int(np.argmax(P[:, 0] < inner))
        s = (P[k - 1, 0] - inner) / (P[k - 1, 0] - P[k, 0])
        P = np.concatenate([P[:k], [P[k - 1] + s * (P[k] - P[k - 1])]])
    a = np.concatenate([[0], np.cumsum(np.abs(np.diff(np.unwrap(np.arctan2(*np.gradient(P, axis=0).T)))))])
    a = a + np.linspace(0, .25 * max(a[-1], .1), len(a))                                      # even in angle, a little in length
    q = np.linspace(0, a[-1], n)
    return np.stack([np.interp(q, a, P[:, 0]), np.interp(q, a, P[:, 1])], 1)


# --------------------------------------------------------------------------------------------- the sides
class Tile(Wall):
    """A bay, a door, a post, an arch: pieces of flat sheet in the bus's side."""
    def sheet(self, name, mat, outline, out=0.0, holes=(), gap=JOINT, r=.003, depth=.016, node="body", lip=True, low=False, look=1, bow=0.0):
        """A piece of sheet: ``outline`` (x, z) less ``holes``, half the joint left free all round, its edge turned in. ``out`` = metres outside the bus's
        face; ``low`` = its lower edge goes in as the skirt does; ``look`` -1: it is seen from inside;
        ``bow`` = metres it bulges in the middle of the bay: only its shine shows it, as on every real pane."""
        c = cross(outline)
        for h in holes:
            c = c - (h if isinstance(h, m3.CrossSection) else cross(h))
        near = self.near
        lip = lip and near
        if near and gap:
            c = c.offset(-(gap / 2 + (r if lip else 0)), m3.JoinType.Miter, 2.0)
        if not near:
            c = c.simplify(.006)
        if c.is_empty():
            return None
        y, rows = self.v.half + out, [c]
        if low and near:
            z0 = self.v.skirt
            cuts = [z0 - .05, z0 + .02, z0 + .05, z0 + .11, 9.0] if self.v.close else [z0 - .05, z0 + .04, z0 + .11, 9.0]
            rows = [q for a, b in zip(cuts, cuts[1:]) if not (q := c ^ cross(rect(-9, a, 9, b, 0, 1))).is_empty()]
        V, T, n = [], [], 0
        for q in rows:
            polys = q.to_polygons()
            V.append(np.concatenate([np.asarray(p, float) for p in polys]))
            T.append(np.asarray(m3.triangulate(polys), int) + n)
            n += len(V[-1])
        U, T = np.concatenate(V), np.concatenate(T)
        P = np.stack([U[:, 0], np.full(len(U), y), U[:, 1]], 1)
        N = np.tile([0, 1.0, 0], (len(P), 1))
        if low:
            z = U[:, 1]
            P[:, 1] += tuck(z, self.v.skirt)
            s = (tuck(z + 1e-3, self.v.skirt) - tuck(z - 1e-3, self.v.skirt)) / 2e-3
            N = np.stack([0 * s, np.ones(len(s)), -s], 1) / np.sqrt(1 + s * s)[:, None]
        if len(rows) > 1:
            key = np.round(P / 1e-5).astype(np.int64)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            P, N, T = P[first], N[first], inv.reshape(-1)[T]
        f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        T = T[np.abs(f[:, 1]) > 1e-12]
        if f[:, 1].sum() * look < 0:
            T = T[:, ::-1]
        p = Part(name, mat, P, T, N * look, node)
        if lip:
            add_lips(p, r, depth, 2 if self.v.close else 1)
        if bow and (self.v.close or near and bow >= .003):
            self.bowed(p, bow)
        self.add(p)
        return p

    def bowed(self, p, deep):
        """The shine of a sheet that is not flat: a bulge, a little lean and a ripple of its own for every size of bay. No point is moved."""
        v = self.v
        p.V, p.T, p.N = finer(p.V, p.T, p.N, .40 if v.close else .90)
        q = v.length * 7.31 + v.z0 * 3.7
        x, z = np.clip(1 + 2 * p.V[:, 0] / v.length, -1, 1), np.clip(2 * (p.V[:, 2] - v.z0) / (v.z1 - v.z0) - 1, -1, 1)
        k = deep / .003
        sx = -4 * deep * x * (1 - .7 * z * z) / v.length + .0016 * k * math.sin(5 * q) + .0014 * k * np.sin(9 * x + 3 * z + q) * x * x
        sz = -4 * deep * z * (1 - .7 * x * x) / (v.z1 - v.z0) + .0022 * k * math.sin(9 * q) + .0014 * k * np.sin(7 * z - 4 * x + 2 * q) * z * z
        on = np.abs(p.N[:, 1]) > .98
        s = np.sign(p.N[on, 1])
        N = p.N[on] - np.stack([sx, 0 * sx, sz], 1)[on] * s[:, None]
        p.N[on] = N / np.linalg.norm(N, axis=1, keepdims=True)

    def behind(self, x0, x1, z0, z1, holes=(), deep=BEHIND, mat="dark", node="body"):
        """The dark behind the joints."""
        if self.near:
            self.sheet("JOINT BACK", mat, rect(x1, z0, x0, z1, 0, 1), -deep, holes, 0, lip=False, node=node)

    def glazed(self, name, outline, clear, out=0.0, node="body", gap=GLUED, edge="frit", mat="pane", bow=.003):
        """A pane glued on: clear inside ``clear`` (one or more outlines), black round it."""
        clear = [clear] if np.ndim(clear[0][0]) == 0 else clear
        for c in clear:
            self.sheet(name, mat, c, out, gap=0, lip=False, node=node, bow=bow)
        self.sheet(name + " EDGE", edge, outline, out, clear, gap, .0015, .006, node, bow=bow)

    def strip(self, name, mat, pts, section, node="body", closed=False, angle=35):
        """A moulding along points (x, z) on the face; ``section`` = [(out, across)]."""
        P = np.array([(x, self.v.half, z) for x, z in pts])
        self.add(bar(name, mat, P, section, [0, 1.0, 0], node, closed, angle))

    def ring(self, name, mat, outline, section, node="body", n=60):
        """A moulding all along an outline."""
        o = np.asarray(outline, float)
        self.strip(name, mat, resample(o, n) if n else o, section, node, True)


def box(x0, x1, z0, z1, r=.05, seg=4):
    """An outline from x0 back to x1."""
    return rect(x1, z0, x0, z1, r, seg if LEVEL[0] == "close" else max(2, seg // 2) if LEVEL[0] == "near" else 1)


# --------------------------------------------------------------------------------------------- the ends
class End(Van):
    """The front (or the rear, drawn as a front) of a bus while it is made."""
    def sheet(self, form: Form, pressed=None) -> Sheet:
        self.even_ones = []
        return Sheet(self, form, pressed, 0.0)

    def meet(self, half, top, name, reach=.24):
        """The roof's line at x = 0 made exactly the one the roof tiles have (``shoulder``), eased out over ``reach``: the pieces meet without a step."""
        line, c = resample(np.pad(shoulder(half, top, n=120, inner=0.0), ((0, 0), (0, 1))), 400, False)[:, :2], np.array([half - .50, top - .70])
        a = lambda y, z: np.arctan2(z - c[1], np.abs(y) - c[0])                                                 # noqa: E731
        V = np.concatenate([p.V for p in self.out if p.name == name])
        V = V[(np.abs(V[:, 0]) < .006) & (V[:, 2] > top - .40)]
        if len(V) < 4:
            return
        q, r = a(V[:, 1], V[:, 2]), np.hypot(np.abs(V[:, 1]) - c[0], V[:, 2] - c[1])
        i = np.digitize(q, np.linspace(q.min(), q.max(), 24))
        own = np.array([(q[k], r[k]) for b in np.unique(i) for k in [np.flatnonzero(i == b)[np.argmax(r[i == b])]]])      # the outermost: a turned edge lies further in
        own = own[np.argsort(own[:, 0])]
        t = a(*line.T)
        far = np.hypot(line[:, 0] - c[0], line[:, 1] - c[1])
        o = np.argsort(t)
        for p in self.out:
            on = (p.V[:, 0] < reach) & (p.V[:, 2] > top - .40)
            if on.any() and not p.name.endswith("BACK"):
                W, w = p.V[on], 1 - smoothstep(np.clip(p.V[on][:, 0] / reach, 0, 1))
                b = a(W[:, 1], W[:, 2])
                d = (np.interp(b, t[o], far[o]) - np.interp(b, *own.T)) * w * smoothstep(np.clip((W[:, 2] - top + .40) / .06, 0, 1))
                W[:, 1] += np.sign(W[:, 1]) * np.cos(b) * d
                W[:, 2] += np.sin(b) * d
                p.V = p.V.copy()
                p.V[on] = W

    def calm(self, form, names, low, high, wide=1.06, top=0.0):
        """These panes mirror as one even bend: the shine of polished glass, whatever the triangles are. The bend is read from the form between the heights
        ``low`` and ``high`` and |y| < ``wide``; round the corner, and above ``top``, the form's own takes over. Done in ``finish``, after the thinning."""
        y, z = (q.ravel() for q in np.meshgrid(np.linspace(-wide, wide, 41), np.linspace(low, high, 9)))
        P = form.onto(np.stack([form.front - form.gone(y, z), y, z], 1), 12)
        N = form.normals(P)
        a, b = (np.linalg.lstsq(f(P), N[:, k] / N[:, 0], rcond=None)[0] for f, k in ((_across, 1), (_up, 2)))
        self.even_ones.append((form, names, top or high, wide, a, b))

    even_ones: list
    fine = ()                              # names of painted parts that are no "body" and still keep their shape at Normal (a bumper in the second colour)
    quick = ()                                                         # (where thinning begins, how fast it goes on): ``van_kit.fewer``; two decks have twice as many pieces to thin

    def _calmed(self, p: Part) -> Part:
        for form, names, high, wide, a, b in self.even_ones:
            if p.name in names:
                V, T, N = finer(p.V, p.T, p.N, .13 if self.close else .26) if self.near else (p.V, p.T, p.N.copy())
                own = form.normals(V)
                on = np.einsum("ij,ij->i", own, N) > .95
                M = np.stack([np.ones(len(V)), _across(V) @ a, _up(V) @ b], 1)
                M /= np.linalg.norm(M, axis=1, keepdims=True)
                w = ((1 - smoothstep(np.clip((np.abs(V[:, 1]) - wide + .06) / .10, 0, 1))) * (1 - smoothstep(np.clip((V[:, 2] - high) / .06, 0, 1))))[:, None]
                M = M * w + own * (1 - w)
                N[on] = (M / np.linalg.norm(M, axis=1, keepdims=True))[on]
                return replace(p, V=V, T=T, N=N)
        return p

    def finish(self, limits, turn=False, shares=None) -> Model:
        """``limits`` = triangles (close, near, light); ``turn`` = it is the rear: turned half round; ``shares`` = how far what moves stands open (``self.doors``)."""
        if any((shares or {}).values()):
            self.out = opened(self.out, self.doors, shares)
        most = limits[("close", "near", "light").index(self.level)]
        parts, lamps = [self._calmed(p) for p in fewer(self.out, self.level, most - (900 if self.near and self.even_ones else 0), [n for q in self.even_ones for n in q[1]] + list(self.fine), self.quick)], self.lamps
        if turn:
            R = np.diag([-1.0, -1.0, 1.0])
            self.doors = {n: replace(d, pivot=(-d.pivot[0], -d.pivot[1], d.pivot[2]), far=(-d.far[0], -d.far[1], d.far[2]) if d.how == "slide" else d.far if d.how == "z" else -d.far) for n, d in self.doors.items()}
            parts = [replace(p.moved(R), lamp=":".join((swapped(p.lamp.rpartition(":")[0]), p.lamp.rpartition(":")[2])) if p.lamp else "") for p in parts]
            other = {"left": "right", "right": "left"}
            lamps = [replace(q, name=swapped(q.name), at=(-q.at[0], -q.at[1], q.at[2]), aim=(-q.aim[0], -q.aim[1], q.aim[2]), function=other.get(q.function, q.function)) for q in lamps]
        return Model(parts, None, lamps, doors=self.doors)

    def flap(self, s, node, name, c, hinge, mat="body", holes=None, **kw):
        """A flap in the skin (``s`` = its sheet): the piece, its inner side, its hinge, and the way free behind it. ``holes`` = a ``Cut`` left out of the inner side. -> the piece"""
        p = s.cut(name, c, mat, node=node, **kw)
        s.holes.append(c(0))
        if self.near:
            inner = c if holes is None else Cut(lambda off=0.0: c(off) - holes(-off))
            for q in s.inset(name + " BACK", "dark", inner, BEHIND + .004, .020, "black"):
                q.node = node
        self.doors[node] = hinge
        return p


def _across(P):
    """How a pane's bend across the bus may go: odd in y."""
    y, z = P[:, 1], P[:, 2] - 2
    return np.stack([y, y ** 3, y ** 5, y * z, y ** 3 * z], 1)


def _up(P):
    y, z = P[:, 1], P[:, 2] - 2
    return np.stack([np.ones(len(P)), y ** 2, y ** 4, z, y ** 2 * z], 1)


def finer(V, T, N, longest):
    """The same surface with no edge longer than ``longest`` (points halfway; none is moved)."""
    for _ in range(14):
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
        U, inv = np.unique(E, axis=0, return_inverse=True)
        cut = np.linalg.norm(V[U[:, 0]] - V[U[:, 1]], axis=1) > longest
        if not cut.any():
            break
        new = np.full(len(U), -1)
        new[cut] = len(V) + np.arange(cut.sum())
        m = new[inv.reshape(3, -1).T]                                                            # (triangle, edge): the point halfway, -1 = none
        n = N[U[cut, 0]] + N[U[cut, 1]]
        V, N = np.concatenate([V, (V[U[cut, 0]] + V[U[cut, 1]]) / 2]), np.concatenate([N, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)])
        out = [T[(m < 0).all(1)]]
        for k in range(3):                                                                       # turned until edge 0 is the first cut one
            t, q = np.roll(T, -k, 1), np.roll(m, -k, 1)
            one = (q[:, 0] >= 0) & (q[:, 1] < 0) & (q[:, 2] < 0)
            two = (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 2] < 0)
            a, b, c, d, f = t[:, 0], t[:, 1], t[:, 2], q[:, 0], q[:, 1]
            out += [np.stack(x, 1)[one] for x in ((a, d, c), (d, b, c))] + [np.stack(x, 1)[two] for x in ((d, b, f), (a, d, f), (a, f, c))]
        all_ = (m >= 0).all(1)
        a, b, c, d, f, g = *T.T, *m.T
        out += [np.stack(x, 1)[all_] for x in ((a, d, g), (d, b, f), (g, f, c), (d, f, g))]
        T = np.concatenate(out)
    return V, T, N


def seen(outline, lo=-3.0, hi=3.0):
    """What lies in an outline (x, z) seen from the side, right through the bus."""
    return Cut(cutter(np.asarray(outline, float), SIDE, lo, hi))


def both(a: Cut, b: Cut) -> Cut:
    """What lies in both."""
    return Cut(lambda off=0.0: a(off) ^ b(off))


def nose(deep, top, points, skirt=.29):
    """The outline of an end's middle (x, z, corner radius, softness): ``points`` = [(metres behind the foremost, height, radius[, soft])] from the lower edge up to
    where the roof is flat; closed far behind the cut."""
    out = [(deep - q[0], *q[1:]) for q in points]
    return [*out, (-.35, top, .30), (-1.30, top, .30), (-1.50, top - .30, .30), (-1.50, skirt + .20, .10), (-1.35, skirt - .005, .08), (-.4, skirt - .005, .08)]


def sides(half, skirt=.29):
    """The half width up the height, as the tiles beside it have it."""
    z = np.linspace(skirt - .01, skirt + .13, 8)
    return [*((float(q), half + float(tuck(q, skirt))) for q in z), (skirt + .6, half), (9.0, half)]


# --------------------------------------------------------------------------------------------- what opens (``bus_open.py``)
def swing(b, shares: dict) -> None:
    """The bench's moving pieces put where they are now (in parts they are drawn shut: every share is 0)."""
    if any(shares.values()):
        b.out = opened(b.out, b.doors, shares)


def cover(b, node, name, mat, outline, hinge: Door, holes=(), gap=JOINT, out=0.0, **kw):
    """A flap in a side: the sheet, its dark inner side, its hinge. Cut the same outline out of what lies round it."""
    p = b.sheet(name, mat, outline, out, holes, gap, node=node, **kw)
    if b.near:
        b.sheet(name + " BACK", "dark", outline, out - BEHIND, holes, 0, lip=False, node=node, low=kw.get("low", False))
        b.sheet(name + " BACK", "black", outline, out - BEHIND - .001, holes, .02, lip=False, node=node, look=-1, low=kw.get("low", False))
    b.doors[node] = hinge
    return p


def hollow(p: Part, thick=.014) -> list:
    """A lid from a box: without its underside, with an inner side."""
    lo = p.V[:, 2].min()
    keep = ~((p.V[p.T][:, :, 2] < lo + .002).all(1))
    c = (p.V.max(0) + p.V.min(0)) / 2
    h = (p.V.max(0) - p.V.min(0)) / 2
    c[2], h[2] = lo, 2 * h[2]
    T = p.T[keep]
    inner = replace(p, name=p.name + " BACK", mat="black", V=c + (p.V - c) * (1 - thick / np.maximum(h, .05)), T=T[:, ::-1], N=-p.N)
    return [replace(p, T=T), inner]


def nook(name, mat, room, away, case="", node="body"):
    """The five inner sides of a room (x0, x1, y0, y1, z0, z1), open towards ``away`` ("+x", "-x", "+y", "+z"); ``case`` = the look of the same box from outside."""
    x0, x1, y0, y1, z0, z1 = room
    sides = {"-x": [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], "+x": [(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], "-y": [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)],
             "+y": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], "-z": [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], "+z": [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)]}
    out, c = [], np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    for s, q in sides.items():
        if s == away:
            continue
        q = np.array(q, float)
        n = np.cross(q[1] - q[0], q[2] - q[0])
        if n @ (q.mean(0) - c) > 0:                                    # it looks into the room
            q = q[::-1]
        out.append(flat(name, mat, q, node))
        if case:
            n = q.mean(0) - c
            out.append(flat(name, case, q[::-1] + n / np.linalg.norm(n) * .002, node))
    return out


# --------------------------------------------------------------------------------------------- small signs
def stroke(points, w):
    """A line with round ends, ``w`` wide, as a flat shape."""
    c = [cross(circle(x, y, w / 2, 14)) for x, y in points]
    return m3.CrossSection.batch_boolean([m3.CrossSection.batch_hull([a, b]) for a, b in zip(c, c[1:])], m3.OpType.Add)


def arc(x, y, r, a, b, n=16):
    return [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.radians(np.linspace(a, b, n))]


def _signs():
    """What stands on the signs, in a square from -1 to 1 (drawn here, no maker's)."""
    chair = [stroke([(-.18, .62), (-.12, .06), (.34, .06), (.50, -.56), (.68, -.52)], .15), stroke([(-.15, .32), (.26, .32)], .12), cross(circle(-.20, .78, .125, 18)), stroke(arc(-.02, -.30, .43, 118, 345), .12)]
    pram = [cross([(-.52, .18), *arc(-.02, .18, .50, 180, 90), (-.02, .18)]), cross([*arc(-.02, .10, .50, 180, 360)]), stroke([(.46, .12), (.66, .46), (.80, .46)], .10), cross(circle(-.32, -.62, .17, 20)), cross(circle(.28, -.62, .17, 20))]
    way = [stroke([(-.62, 0), (.55, 0)], .20), stroke([(.12, .46), (.60, 0), (.12, -.46)], .20)]
    return {"chair": chair, "pram": pram, "way": way}


def sticker(what, P, N, size=.14, up=(0, 0, 1.0), mat="sign_blue"):
    """A small square sign stuck on at ``P``, looking along ``N``."""
    N, up = np.asarray(N, float), np.asarray(up, float)
    x = np.cross(up, N)
    x = x / np.linalg.norm(x)
    R, h = np.stack([x, np.cross(N, x), N], 1), size / 2
    top = m3.CrossSection.batch_boolean(_signs()[what], m3.OpType.Add).scale((h, h))
    out = []
    for m, c, z in ((mat, cross(rect(-h, -h, h, h, .12 * h, 4)), .0006), ("sign_white", top, .0011)):
        polys = c.to_polygons()
        U, T = np.concatenate([np.asarray(q, float) for q in polys]), np.asarray(m3.triangulate(polys), int)
        out.append(Part("STICKER", m, np.stack([U[:, 0], U[:, 1], np.full(len(U), z)], 1), T, np.tile([0, 0, 1.0], (len(U), 1))).moved(R, np.asarray(P, float)))
    return out


# --------------------------------------------------------------------------------------------- lamps that write (the letters: ``bus_letters.py``)
def sign(name, Q, P, N, up, pitch=.0165, mat="lens_amber", size=.78):
    """Lamps on a plane: ``Q`` = their middles (to the right, up), ``P`` the plane's middle, ``N`` where it looks, ``up``."""
    N, up = np.asarray(N, float), np.asarray(up, float)
    N = N / np.linalg.norm(N)
    x = np.cross(up, N)
    x = x / np.linalg.norm(x)
    z = np.cross(N, x)
    if LEVEL[0] == "light":                                                                    # from far: one lit line
        w, h = Q.max(0) + pitch / 2
        V = np.asarray(P, float) + np.array([(-w, -.3 * h), (w, -.3 * h), (w, .3 * h), (-w, .3 * h)]) @ np.stack([x, z])
        return Part(name, mat, V, np.array([[0, 1, 2], [0, 2, 3]]), np.tile(N, (4, 1)))
    h = pitch * size / 2
    c = np.array([(-h, -h), (h, -h), (h, h), (-h, h)])
    U = (Q[:, None] + c[None]).reshape(-1, 2)
    V = np.asarray(P, float) + U[:, :1] * x + U[:, 1:] * z
    i = 4 * np.arange(len(Q))
    T = np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i, i + 2, i + 3], 1)])
    return Part(name, mat, V, T, np.tile(N, (len(V), 1)))
