"""What the special bodies are drawn with (task 0883i): the body's own frame on the truck's, lockers with real doors, tanks, rams, reels, slanting stripes.

Every place is ``(d, y, z)``: ``d`` metres back from the body's front wall (so x = -d), z from the frame's upper edge. The depth rule of 0885 is built in: a
door stands in an opening with 6 mm all round and the dark inside behind it, its handle lies in a bowl, frames stand proud of what they hold.

``with b.move("lid", (d, y, z), "x", far, now):`` = what is added inside moves together: it is drawn at ``now`` (degrees; metres for a slide) and written down
as a ``kit.Door``. Axes: "x" along the truck, "y" across, "z" upright, a direction (x, y, z) for a slanting one (a mixer's drum), "slide" with ``far`` =
(x, y, z) in metres and ``now`` = 0 … 1 of it.
"""
from __future__ import annotations

import contextlib
import math
from dataclasses import replace

import manifold3d as m3
import numpy as np

from ..chassis._kit import Bench, markers
from ..kit import FRONT, SIDE, TOP, Door, bar, circle, cross, plate, prism, rbox, rect, revolve, rounded, solid, tube
from ..parts import lamp_box, round_lamp, tagged
from ..trailer_parts import loft

SUB = .10                                       # the body's own frame on the truck's
REAR = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
BARE = {"rear": ("lamps", "underrun")}
AXES = {"x": (1.0, 0, 0), "y": (0, 1.0, 0), "z": (0, 0, 1.0)}
FRAMES = {"side": SIDE, "front": FRONT, "top": TOP}


def turn(axis, degrees):
    """The turn about a direction, right-handed."""
    a = np.asarray(AXES[axis] if isinstance(axis, str) else axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(degrees)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def onto(way):
    """The turn that lays the x-axis along ``way`` and keeps y level."""
    a = np.asarray(way, float) / np.linalg.norm(way)
    y = np.cross([0, 0, 1.0], a)
    y = np.array([0, 1.0, 0]) if np.linalg.norm(y) < 1e-6 else y / np.linalg.norm(y)
    return np.column_stack([a, y, np.cross(a, y)])


def bent(pts, r, n=4):
    """A line with its corners rounded: a pipe is bent, never broken."""
    P = [np.asarray(p, float) for p in pts]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = a - b, c - b
        k = min(r, .45 * np.linalg.norm(u), .45 * np.linalg.norm(w))
        p, q = b + u / np.linalg.norm(u) * k, b + w / np.linalg.norm(w) * k
        out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in np.linspace(0, 1, n + 1)]
    return out + [P[-1]]


class Shop(Bench):
    def __init__(self, v):
        super().__init__(v)
        self.close, self.L = v.close, getattr(v, "length", 0.0) if "length" in v._got else 0.0

    def edge(self, r, seg=1):
        """How round an edge is drawn: from 5 m off one of less than 20 mm is a line."""
        return (seg if r > 0 else 0) if self.close else (min(seg, 1) if r >= .02 else 0)

    @staticmethod
    def sides(r, n, share):
        """The corners of something round seen from 5 m: a pin of a few centimetres needs no more than six."""
        return max(5, min(round(share * n), 6 if r < .05 else 8 if r < .10 else 12 if r < .20 else 14 if r < .35 else 99))

    def done(self, zone=0):
        """The model; from further off the small pieces with the most triangles go first, never a lamp and never what a whole side is made of."""
        self.out = [p for p in self.out if len(p.T)]
        most, size = ({"near": (1150, .16), "light": (150, .9)} if self.v._module.role == "thing" else {"near": (8600, .16), "light": (860, .75)}).get(self.v.level, (0, 0))
        n = sum(len(p.T) for p in self.out)
        if most and n > most:
            span = [float(np.ptp(p.V, axis=0).max()) for p in self.out]
            gone = set()
            for k in sorted(range(len(self.out)), key=lambda k: span[k] / len(self.out[k].T)):
                if n <= most:
                    break
                if span[k] <= size and not self.out[k].lamp:
                    gone.add(k)
                    n -= len(self.out[k].T)
            self.out = [p for k, p in enumerate(self.out) if k not in gone]
        return super().done(zone)

    def block(self, name, mat, size, at, r=.01, seg=1, far=False):
        self.add(rbox(name, mat, size, at, r, self.edge(r, seg)))
        if far:
            self.boxes.append((size, at))

    # ------------------------------------------------------------------ simple shapes; places are (d, y, z)
    def box(self, name, mat, d, y, z, r=.006, seg=1, both=False, far=False):
        size = (abs(d[1] - d[0]), abs(y[1] - y[0]), abs(z[1] - z[0]))
        at = (-(d[0] + d[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2)
        p = rbox(name, mat, size, at, r, self.edge(r, seg))
        self.pair([p]) if both else self.add(p)
        if far:
            self.boxes += [(size, at)] + ([(size, (at[0], -at[1], at[2]))] if both else [])

    def beam(self, name, mat, p, q, w, h, r=.008, both=False, wall=0.0):
        """A rectangular bar from p to q, ``w`` across and ``h`` high; ``wall`` > 0: an open end one can look into."""
        p, q = np.array([-p[0], *p[1:]], float), np.array([-q[0], *q[1:]], float)
        L = float(np.linalg.norm(q - p))
        if wall and self.near:
            n = 3 if self.close else 1
            o = rounded(rect(-w / 2, -h / 2, w / 2, h / 2, 0), r, n)
            s = plate(name, mat, o, FRONT, -L / 2, L / 2, 0, holes=[rounded(rect(-w / 2 + wall, -h / 2 + wall, w / 2 - wall, h / 2 - wall, 0), max(.001, r - wall), n)])
        else:
            s = rbox(name, mat, (L, w, h), (0, 0, 0), r, self.edge(r))
        s = s.moved(onto(q - p), (p + q) / 2)
        self.pair([s]) if both else self.add(s)

    def pipe(self, name, mat, pts, r, n=10, both=False, bend=0.0, **kw):
        P = [(-d, y, z) for d, y, z in pts]
        P = bent(P, bend, 6 if self.close else 3 if self.near else 1) if bend else P
        s = tube(name, mat, P, r, n + 6 if self.close else self.sides(np.max(r), n, .7) if self.near else 4, **kw)
        self.pair([s]) if both else self.add(s)

    def lathe(self, name, mat, prof, at, axis="x", n=24, both=False, angle=35):
        """``prof`` = [(radius, along)] turned round an axis through ``at``; in any order of the list."""
        s = revolve(name, mat, prof, 2 * n if self.close else self.sides(max(q[0] for q in prof), n, .8) if self.near else 6, axis if isinstance(axis, str) else "x", angle)
        if np.einsum("ij,ij->i", s.V[s.T[:, 0]], np.cross(s.V[s.T[:, 1]] - s.V[s.T[:, 0]], s.V[s.T[:, 2]] - s.V[s.T[:, 0]])).sum() < 0:
            s = replace(s, T=s.T[:, ::-1], N=-s.N)
        s = s.moved(None if isinstance(axis, str) else onto(axis), (-at[0], at[1], at[2]))
        self.pair([s]) if both else self.add(s)

    def sheet(self, name, mat, outline, face, w0, w1, bevel=0.0, both=False, holes=()):
        """A plate cut to an outline: "side" (d, z) between two y, "front" (y, z) between two d, "top" (d, y) between two z."""
        f = (lambda o: [(-a, b) for a, b in o]) if face != "front" else list
        w0, w1 = (-w1, -w0) if face == "front" else (w0, w1)
        s = plate(name, mat, f(outline), FRAMES[face], min(w0, w1), max(w0, w1), bevel if self.close or self.near and bevel >= .01 else 0, holes=[f(h) for h in holes] if self.near else ())
        self.pair([s]) if both else self.add(s)

    def bolts(self, places, look="y", r=.011, mat="steel", both=False):
        """Bolt heads, seen from a hand's distance only."""
        if self.close:
            a = np.linspace(0, 2 * math.pi, 7)[:-1]
            for p in places:
                q = [(r * math.cos(t), r * math.sin(t)) for t in a]
                k = {"y": SIDE, "x": FRONT, "z": TOP}[look]
                s = plate("BOLT", mat, q, k, -.002, r * .8).moved(t=(-p[0], p[1], p[2]))
                self.pair([s]) if both else self.add(s)

    # ------------------------------------------------------------------ what moves
    @contextlib.contextmanager
    def move(self, node, pivot, axis, far, now=0.0):
        p, n0, l0 = np.array([-pivot[0], pivot[1], pivot[2]], float), len(self.out), len(self.lamps)
        yield
        if axis == "slide":
            R, t = np.eye(3), np.asarray(far, float) * now
        else:
            R = turn(axis, now)
            t = p - R @ p
        for q in range(n0, len(self.out)):
            s = self.out[q]
            self.out[q] = s.moved(R, t, node=s.node if s.node != "body" else node)
        for q in range(l0, len(self.lamps)):
            s = self.lamps[q]
            self.lamps[q] = replace(s, at=tuple(float(c) for c in R @ np.asarray(s.at) + t), aim=tuple(float(c) for c in R @ np.asarray(s.aim)))
        for k, h in list(self.doors.items()):
            if any(s.node == k for s in self.out[n0:]):                 # what hangs on it goes along
                self.doors[k] = replace(h, pivot=tuple(float(c) for c in R @ np.asarray(h.pivot) + t))
        self.doors[node] = Door(tuple(float(c) for c in p), axis, far)

    @contextlib.contextmanager
    def set_at(self, at, R=None):
        """What is added inside is drawn round 0 and put at ``at``."""
        n0, l0 = len(self.out), len(self.lamps)
        before = set(self.doors)
        yield
        R, t = np.eye(3) if R is None else R, np.array([-at[0], at[1], at[2]], float)
        # A hinge drawn in this local frame (the folding chute end) travels with its parts.
        for node in self.doors.keys() - before:
            h = self.doors[node]
            self.doors[node] = replace(h, pivot=tuple(R @ h.pivot + t))
        self.out[n0:] = [s.moved(R, t) for s in self.out[n0:]]
        self.lamps[l0:] = [replace(s, at=tuple(float(c) for c in R @ np.asarray(s.at) + t), aim=tuple(float(c) for c in R @ np.asarray(s.aim))) for s in self.lamps[l0:]]

    # ------------------------------------------------------------------ what every body stands on
    def subframe(self, d0=0.0, d1=None, step=.75, mat="chassis", y=.425):
        """Two channels on the truck's rails, cross members between them, and the brackets that hold them to the rails."""
        d1 = self.L if d1 is None else d1
        c, t = .075, .008
        sec = [(0, 0), (c, 0), (c, t), (t, t), (t, SUB - t), (c, SUB - t), (c, SUB), (0, SUB)]
        if self.near:
            for s in (1, -1):
                o = [(s * (y + .035 - a), b) for a, b in sec]
                self.add(plate("SUBFRAME", mat, o, FRONT, -d1, -d0))
        else:
            self.box("SUBFRAME", mat, (d0, d1), (y - .04, y + .035), (0, SUB), 0, both=True)
        if self.near:
            for d in np.arange(d0 + .25, d1 - .1, step):
                self.box("SUBFRAME CROSS", mat, (d - .03, d + .03), (-y, y), (.012, SUB - .012), 0)
            for d in np.linspace(d0 + .35, d1 - .35, max(2, round((d1 - d0) / 1.2))):
                self.sheet("SUBFRAME BRACKET", mat, rounded([(d - .09, -.19), (d + .09, -.19), (d + .07, .075), (d - .07, .075)], .015, 2), "side", y + .036, y + .046, both=True)
                self.bolts([(d + a, y + .046, z) for a in (-.05, .05) for z in (-.15, -.08)] + [(d, y + .046, .045)], both=True)

    def side_markers(self, y, z, d0=.5, d1=None, first=4, step=3.0):
        d1 = self.L - .6 if d1 is None else d1
        markers(self, np.linspace(-d0, -d1, max(2, math.ceil((d1 - d0) / step) + 1)), y, z, first)

    def tape(self, d0, d1, y, z, w=.05):
        """The reflecting line along both sides."""
        p, q = lamp_box("CONTOUR TAPE", "tape_side.L", "tape_white", (d1 - d0, .002, w), (-(d0 + d1) / 2, y, z), (0, 1, 0), 0, "lens_white")
        self.pair([p], [q])

    def tape_rear(self, d, y0, y1, z, w=.05):
        p, q = lamp_box("CONTOUR TAPE", "tape_rear.L", "tape_red", (.002, y1 - y0, w), (-d, (y0 + y1) / 2, z), (-1, 0, 0), 0, "lens_red")
        self.pair([p], [q])

    def end_lamps(self, d, y, z, front=None):
        """The outline markers, high up at the rear (and at the front)."""
        self.lamp("END MARKER", "outline_rear.L", "outline_rear", (.03, .05, .10), (-d, y, z), (-1, 0, 0), .008, "lens_red", both=True)
        if front is not None:
            self.lamp("END MARKER", "outline_box.L", "outline_front", (.03, .05, .10), (-front, y, z), (1, 0, 0), .008, "lens_white", both=True)

    def work_lamp(self, d, y, z, name, look=(-1, 0, 0), both=False, size=.11):
        """A square work light on its foot; looks along x or y."""
        a = np.asarray(look, float)
        n0, l0 = len(self.out), len(self.lamps)
        self.block("WORK LAMP", "black", (.06, size + .02, size), (0, 0, 0), .014, 1)
        self.lamp("WORK LAMP", name, "work", (.012, size - .01, size - .03), (.034, 0, 0), (1, 0, 0), .004, "lens_white")
        self.block("WORK LAMP FOOT", "black", (.02, .03, .07), (-.01, 0, -size / 2 - .03), .004, 1)
        R = onto(a)
        parts, lamps = [s.moved(R, (-d, y, z)) for s in self.out[n0:]], self.lamps[l0:]
        del self.out[n0:], self.lamps[l0:]
        lamps = [replace(s, name=s.name + (".L" if both else ""), at=tuple(float(c) for c in R @ np.asarray(s.at) + (-d, y, z)), aim=tuple(float(c) for c in R @ np.asarray(s.aim))) for s in lamps]
        if both:
            for s in parts:
                s.lamp = s.lamp.replace(":", ".L:", 1) if s.lamp else s.lamp
            self.pair(parts, lamps)
        else:
            self.add(*parts)
            self.lamps += lamps

    def beacon(self, d, y, z, name, both=False):
        """A turning light on its foot."""
        from ...lamps import Lamp
        n = 24 if self.close else 12 if self.near else 4
        nm = name + (".L" if both else "")
        parts = [revolve("BEACON", "black", [(0, 0), (.075, 0), (.075, .035), (0, .035)][::-1], n, "z"),
                 tagged(revolve("BEACON", "lens_amber", [(0, .15), (.05, .145), (.066, .12), (.07, .035)], n, "z"), nm, "lens" if self.near else "face")]
        if self.near:
            parts.append(tagged(revolve("BEACON", "white_lamp", [(0, .11), (.022, .11), (.022, .04)], 10, "z"), nm, "source"))
        parts = [p.moved(t=(-d, y, z)) for p in parts]
        q = Lamp(nm, "beacon", (-d, y, z + .09), (1.0, 0.0, 0.0), .14, .12)
        self.pair(parts, [q]) if both else (self.add(*parts), self.lamps.append(q))

    # ------------------------------------------------------------------ lockers
    def leaf(self, name, mat, d0, d1, z0, z1, y, thick=.022, handle="low", rim=.035, r=.018):
        """A door leaf on the left, its outer face at ``y``: an edge turned in, a field pressed 6 mm deep, the handle in a bowl."""
        n = 5 if self.close else 2
        o = rounded(rect(d0, z0, d1, z1, 0), r, n)
        dc, hz = (d0 + d1) / 2, {"low": z0 + .085, "mid": (z0 + z1) / 2, "high": z1 - .085}.get(handle)
        if not self.near:
            self.sheet(name, mat, o, "side", y - thick, y)
            return
        if not self.close:                                                      # from 5 m: the edge, the field pressed in, the black bowl
            m = [(d0 + rim, z0 + rim), (d1 - rim, z0 + rim), (d1 - rim, z1 - rim), (d0 + rim, z1 - rim)]
            big = (d1 - d0) > .3 and (z1 - z0) > .34
            q = rect(d0, z0, d1, z1, 0)
            self.sheet(name, mat, q, "side", y - .008, y, holes=[m] if big else ())
            self.box(name, mat, (d0, d1), (y - thick, y - .008), (z0, z1), 0)
            if handle:
                self.box("HANDLE BOWL", "black", (dc - .075, dc + .075), (y - .008, y + .0015 - (.008 if big and handle == "mid" else 0)), (hz - .035, hz + .035), 0)
            return
        field = rounded(rect(d0 + rim, z0 + rim + (.10 if handle == "low" else 0), d1 - rim, z1 - rim - (.10 if handle == "high" else 0), 0), .02, n)
        big = (d1 - d0) > .3 and (z1 - z0) > .34
        bowl = rounded(rect(dc - .075, hz - .035, dc + .075, hz + .035, 0), .02, n) if handle else None
        self.sheet(name, mat, o, "side", y - .008, y, .003 if self.close else 0, holes=[h for h in (field if big else None, bowl) if h is not None])
        self.sheet(name, mat, o, "side", y - thick, y - .008, holes=[bowl] if bowl is not None else ())
        if bowl is not None:
            self.box("HANDLE BOWL", "black", (dc - .08, dc + .08), (y - thick - .012, y - thick + .002), (hz - .04, hz + .04), 0)
            self.box("HANDLE LEVER", "steel", (dc - .055, dc + .055), (y - .014, y - .004), (hz - .004, hz + .020), .004)
            if self.close:
                self.lathe("LOCK", "steel", [(0, .004), (.010, .003), (.011, 0), (.011, -.01), (0, -.01)], (dc, y - .012, hz - .020), "y", 10)

    def lockers(self, name, mat, d0, d1, z0, z1, y, deep=.55, n=None, side=1, open_=False, node="locker", inside=None, hinge="top", post=.045, back=True, frame=None, shut="flap"):
        """A row of lockers on one side: walls, posts, floor and roof of their own, a door in every opening. ``open_``: all doors up."""
        n = n or max(1, round((d1 - d0) / .95))
        n0, f, h0 = len(self.out), frame or mat, dict(self.doors)
        yi = y - deep
        if back:
            self.box(name + " BACK", "interior", (d0, d1), (yi, yi + .012), (z0, z1), 0)
        for z in ((z0, z0 + .035), (z1 - .035, z1)):
            if self.near or open_:
                self.box(name + " RAIL", f, (d0, d1), (yi, y), z, .008)
        w = (d1 - d0) / n
        for k in range(n + 1):
            c = min(max(d0 + k * w, d0 + post / 2), d1 - post / 2)
            if self.near or k in (0, n):
                self.box(name + " POST", f, (c - post / 2, c + post / 2), (y - .06, y), (z0 + .03, z1 - .03), .006)
            if self.near or k in (0, n) and open_:
                self.box(name + " WALL", f if k in (0, n) else "interior", (c - .008, c + .008), (yi, y - .05), (z0 + .03, z1 - .03), 0)
        g, eps = .006, .5 * post
        for k in range(n):
            a, e = d0 + k * w + eps + g, d0 + (k + 1) * w - eps - g
            if k == 0:
                a = d0 + post + g
            if k == n - 1:
                e = d1 - post - g
            lo, hi = z0 + .035 + g, z1 - .035 - g
            if inside and (self.close or self.near and open_):
                inside(self, k, a, e, lo, hi, yi, y - .05)
            nm = f"{node}_{k + 1}" + (".L" if side > 0 else ".R")
            if shut == "roller":
                self.roller(name, a, e, lo, hi, y - .012, open_)
                continue
            turned = "x" if hinge == "top" else "z"
            piv = ((a + e) / 2, y - .010, hi) if hinge == "top" else (a, y - .010, (lo + hi) / 2)
            far = 100.0 if hinge == "top" else -90.0                       # not into the cab in front
            with self.move(nm, piv, turned, far, (90.0 if hinge == "top" else -88.0) if open_ else 0.0):
                self.leaf(name + " DOOR", mat, a, e, lo, hi, y - .003, handle="low" if hinge == "top" else "mid")
            if self.near:
                for t in (a + .12, e - .12):
                    if hinge == "top":
                        self.pipe("DOOR HINGE", "steel", [(t - .035, y + .001, hi + .002), (t + .035, y + .001, hi + .002)], .008, 6)
                for t in (lo + .12, hi - .12) if hinge != "top" else ():
                    self.pipe("DOOR HINGE", "steel", [(a - .003, y + .001, t - .035), (a - .003, y + .001, t + .035)], .008, 6)
                if open_ and hinge == "top":
                    for t in (a + .03, e - .03):
                        self.pipe("GAS SPRING", "black", [(t, y - .05, hi - .30), (t, y + .13, hi - .10)], .010, 6)
                        self.pipe("GAS SPRING", "steel", [(t, y + .13, hi - .10), (t, y + .20, hi - .022)], .005, 5)
        if self.near:                                                          # the gutter that keeps the rain out
            self.sheet(name + " GUTTER", f, [(d0, z1 - .004), (d1, z1 - .004), (d1, z1 + .014), (d0, z1 + .014)], "side", y - .01, y + .022)
        if side < 0:
            self.flip(n0, h0)

    def flip(self, n0, had=()):
        """Everything since ``n0`` goes to the right-hand side."""
        self.out[n0:] = [p.mirrored(node=p.node, name=p.name) for p in self.out[n0:]]
        for k, h in self.doors.items():
            if k not in had:
                self.doors[k] = replace(h, pivot=(h.pivot[0], -h.pivot[1], h.pivot[2]), far=-h.far if h.how in ("x", "z") else h.far)

    def roller(self, name, d0, d1, z0, z1, y, open_=False, mat="alu"):
        """A roller shutter: slats one by one in its guides, the box it winds into at the top."""
        top = z1 - .12
        self.box(name + " SHUTTER BOX", mat, (d0, d1), (y - .13, y), (top, z1), .012)
        self.box(name + " GUIDE", mat, (d0, d0 + .025), (y - .03, y + .004), (z0, top), 0)
        self.box(name + " GUIDE", mat, (d1 - .025, d1), (y - .03, y + .004), (z0, top), 0)
        lo = top - .10 if open_ else z0
        step = .040 if self.close else .080 if self.near else 9.0
        zs = np.arange(lo + .05, top, step)
        if not self.near:
            self.box(name + " SHUTTER", mat, (d0 + .02, d1 - .02), (y - .022, y - .010), (lo, top), 0)
        for z in zs if self.near else ():
            e = min(z + step, top)
            if e - z < .02:
                continue
            self.sheet(name + " SLAT", mat, [(d0 + .02, z + .004), (d1 - .02, z + .004), (d1 - .02, e), (d0 + .02, e)], "side", y - .022, y - .010, .003)
        if self.near:
            self.box(name + " SHUTTER BACK", "dark", (d0 + .02, d1 - .02), (y - .030, y - .024), (lo, top), 0)
            self.box(name + " SHUTTER BAR", mat, (d0 + .02, d1 - .02), (y - .026, y + .004), (lo, lo + .05), .006)
            self.pipe(name + " BAR HANDLE", "black", [(d0 + .12, y + .002, lo + .025), (d0 + .12, y + .026, lo + .025), (d1 - .12, y + .026, lo + .025), (d1 - .12, y + .002, lo + .025)], .008, 6)

    # ------------------------------------------------------------------ tanks
    def shell(self, name, mat, stations, dish=.20, front=None):
        """A tank over outlines [(d, (n, 2) of y, z)], closed by dished ends (``front``: another depth for the front one)."""
        t = np.linspace(1, 0, 8 if self.close else 5 if self.near else 3)[:-1]
        ring = lambda d, o: np.column_stack([np.full(len(o), -d), o])                    # noqa: E731
        dome = lambda d, o, s, k: [ring(d + s * k * math.sin(u * math.pi / 2), o.mean(0) + (o - o.mean(0)) * max(.02, math.cos(u * math.pi / 2) ** .8)) for u in t]     # noqa: E731
        (a, oa), (e, oe) = stations[0], stations[-1]
        self.add(loft(name, mat, [*dome(a, oa, -1, dish if front is None else front), *(ring(d, o) for d, o in stations), *dome(e, oe, 1, dish)[::-1]], True, 40))

    def hoop(self, name, mat, d, o, thick=.010, wide=.05):
        P = np.column_stack([np.full(len(o), -d), o])
        up = np.column_stack([np.zeros(len(o)), o - o.mean(0)])
        self.add(bar(name, mat, P, [(-.004, -wide / 2), (thick * .6, -wide / 2), (thick, -wide * .32), (thick, wide * .32), (thick * .6, wide / 2), (-.004, wide / 2)] if self.close
                     else [(-.004, -wide / 2), (thick, -wide / 2), (thick, wide / 2), (-.004, wide / 2)], up, closed=True, angle=30))

    def manhole(self, d, z, r=.25, y=0.0, mat="alu", open_=False, node="lid_1", clamps=6):
        """A round lid on its neck, wing nuts round it; it hinges at its front edge."""
        self.lathe("MANHOLE NECK", mat, [(r, -.08), (r, .035), (r * 1.10, .035), (r * 1.10, .055), (r * .86, .055), (r * .86, -.08)], (d, y, z), "z", 24)
        self.lathe("MANHOLE INSIDE", "dark", [(0, .008), (r * .87, .008), (r * .87, 0), (0, 0)], (d, y, z - .04), "z", 16)
        with self.move(node, (d - r * 1.12, y, z + .062), "y", 110.0, 110.0 if open_ else 0.0):
            self.lathe("MANHOLE LID", mat, [(0, .100), (r * .55, .094), (r * .85, .078), (r * 1.08, .070), (r * 1.10, .064), (r * 1.10, .058), (0, .058)], (d, y, z), "z", 24)
            if self.near:
                self.pipe("LID GRIP", "steel", [(d - .06, y, z + .09), (d - .06, y, z + .125), (d + .06, y, z + .125), (d + .06, y, z + .09)], .007, 6)
        if self.near:
            self.pipe("LID HINGE", "steel", [(d - r * 1.12, y - .05, z + .06), (d - r * 1.12, y + .05, z + .06)], .012, 6)
            for q in range(1, clamps):
                a = math.pi + 2 * math.pi * q / clamps
                p = (d + r * 1.05 * math.cos(a), y + r * 1.05 * math.sin(a))
                self.box("LID CLAMP", "steel", (p[0] - .014, p[0] + .014), (p[1] - .014, p[1] + .014), (z + .02, z + .105), .004)
                if self.close:
                    self.box("LID CLAMP", "steel", (p[0] - .008, p[0] + .008), (p[1] - .035, p[1] + .035), (z + .100, z + .112), .004)

    # ------------------------------------------------------------------ steps, rails, floors
    def ladder(self, d, y, z0, z1, w=.36, face="rear", mat="alu", lean=0.0, off=.0):
        """``face`` "rear": the rungs across; "side": along the truck. ``lean`` = how far its foot stands out."""
        def at(q, z, k=0.0):
            f = lean * (1 - (z - z0) / (z1 - z0))
            return (d + f + k, y + q, z) if face == "rear" else (d + q, y + f + k, z)
        for q in (-w / 2, w / 2):
            self.pipe("LADDER", mat, [at(q, z0), at(q, z1)], .017, 8)
        for z in np.arange(z0 + .10, z1 - .04, .28):
            self.pipe("LADDER RUNG", mat, [at(-w / 2, z), at(w / 2, z)], .014, 6)
        if self.near:
            for q in (-w / 2, w / 2):
                for z in (z0 + .22, z1 - .20):
                    self.pipe("LADDER STAY", mat, [at(q, z), at(q, z, -.10 - off)], .010, 5)

    def grating(self, d, y, z, step=.045, mat="galv", rim=.035, both=False):
        """An open walkway one can look through: bearing bars, cross bars, an edge round it."""
        n0 = len(self.out)
        if not self.near:
            self.box("GRATING", mat, d, y, (z - .02, z), 0)
        else:
            for a, e in (((d[0], d[1]), (y[0], y[0] + .006)), ((d[0], d[1]), (y[1] - .006, y[1])), ((d[0], d[0] + .006), y), ((d[1] - .006, d[1]), y)):
                self.box("GRATING EDGE", mat, a, e, (z - rim, z), 0)
            step = step if self.close else 2.2 * step
            along = d[1] - d[0] > y[1] - y[0]
            for q in np.arange((y if along else d)[0] + step, (y if along else d)[1] - .02, step):
                t = (q - .003, q + .003)
                self.box("GRATING BAR", mat, d if along else t, t if along else y, (z - .028, z), 0)
            for q in np.arange((d if along else y)[0] + .10, (d if along else y)[1] - .03, .10 if self.close else .30):
                t = (q - .004, q + .004)
                self.box("GRATING BAR", mat, t if along else d, y if along else t, (z - .010, z - .002), 0)
        if both:
            self.out += [p.mirrored() for p in self.out[n0:]]

    def handrail(self, pts, z, high=1.0, mat="galv", r=.019, mid=True, both=False, posts=1.2):
        """A rail along points (d, y): posts on their feet, a hand rail, a knee rail."""
        P = [np.asarray(p, float) for p in pts]
        self.pipe("HAND RAIL", mat, [(p[0], p[1], z + high) for p in P], r, 8, both, bend=.06 if len(P) > 2 else 0)
        if mid and self.near:
            self.pipe("KNEE RAIL", mat, [(p[0], p[1], z + high * .52) for p in P], r * .75, 6, both)
        feet = []
        for a, e in zip(P, P[1:]):
            n = max(1, round(np.linalg.norm(e - a) / posts))
            feet += [a + (e - a) * k / n for k in range(n + 1)]
        seen = set()
        for p in feet:
            k = tuple(np.round(p, 2))
            if k in seen:
                continue
            seen.add(k)
            self.pipe("RAIL POST", mat, [(p[0], p[1], z), (p[0], p[1], z + high)], r, 8, both)
            if self.near:
                self.box("RAIL FOOT", mat, (p[0] - .04, p[0] + .04), (p[1] - .04, p[1] + .04), (z, z + .010), 0, both=both)

    # ------------------------------------------------------------------ machinery
    def ram(self, p, q, r=.05, out=.45, mat="body", both=False):
        """A hydraulic ram from p to q: the barrel, its gland, the bright rod, an eye at each end."""
        a, e = np.asarray(p, float), np.asarray(q, float)
        m = e + (a - e) * out
        u = (e - a) / np.linalg.norm(e - a)
        self.pipe("RAM BARREL", mat, [a, m], r, 14, both)
        self.pipe("RAM ROD", "chrome", [m, e], r * .52, 12, both)
        if self.near:
            self.pipe("RAM GLAND", "steel", [m - u * .05, m + u * .012], r * 1.10, 14, both)
            side = np.array([0, 1.0, 0]) if abs(u[1]) < .7 else np.array([1.0, 0, 0])
            for c in (a, e):
                self.pipe("RAM EYE", "steel", [c - side * r * .75, c + side * r * .75], r * .85, 12, both)
            if self.close:
                v = np.cross(u, side)
                for t in (.12, .92):
                    c = a + (m - a) * t + v * r
                    self.pipe("RAM PORT", "steel", [c - v * .01, c + v * .03], .014, 8, both)

    def hose(self, pts, r=.012, mat="rubber", n=8, both=False, k=8):
        """A hose hanging through points."""
        if self.near:
            self.pipe("HOSE", mat, pts, r, n, both, spline=k if self.close else 4)

    def flange(self, at, axis="x", r=.09, wide=.03, mat="steel", bolts=6):
        self.lathe("PIPE FLANGE", mat, [(0, -wide / 2), (r, -wide / 2), (r, wide / 2), (0, wide / 2)], at, axis, 20)
        if self.close:
            i = {"x": 0, "y": 1, "z": 2}[axis]
            for q in range(bolts):
                a = 2 * math.pi * q / bolts
                o = np.insert([r * .8 * math.cos(a), r * .8 * math.sin(a)], i, 0.0)
                e = np.eye(3)[i] * (wide / 2 + .012)
                c = np.asarray(at) + o
                self.pipe("FLANGE BOLT", "steel", [c - e, c + e], .010, 6)

    def valve(self, at, axis="y", r=.055, mat="alu", lever="red_hose"):
        """A quick coupling with its cap, and the lever that opens it."""
        d, y, z = at
        s = 1 if y >= 0 else -1
        if axis == "y":
            prof = [(0, .10 * s), (r * 1.15, .10 * s), (r * 1.15, .055 * s), (r, .05 * s), (r, -.10 * s), (0, -.10 * s)]
        else:
            prof = [(0, -.10), (r * 1.15, -.10), (r * 1.15, -.055), (r, -.05), (r, .10), (0, .10)]
        self.lathe("VALVE", mat, prof, at, axis, 16)
        if self.near:
            for q in (-1, 1):
                a = (d + q * r * 1.25, y + .075 * s, z) if axis == "y" else (d + .075, y + q * r * 1.25, z)
                self.box("CAM LEVER", "steel", (a[0] - .008, a[0] + .008), (a[1] - .035, a[1] + .035), (z - .012, z + .012), .003)
            self.box("VALVE LEVER", lever, (d - .010, d + .010), (y - .05 * s - .010, y - .05 * s + .010), (z + r * .8, z + r + .12), .004)

    def panel(self, d, y, z, look="y", w=.34, h=.42, mat="dark"):
        """A control panel: a box with its lid's edge, knobs, gauges and levers on it."""
        n0 = len(self.out)
        self.block("CONTROL BOX", mat, (.12, w, h), (-.06, 0, 0), .012, 1)
        self.block("CONTROL FACE", "alu", (.006, w - .04, h - .04), (.003, 0, 0), .002, 1)
        if self.near and not self.close:
            for k in range(3):
                self.block("GAUGE", "black", (.02, .05, .05), (.012, -w / 4 + k * w / 4, h * .28), 0)
            for k in range(5):
                self.block("LEVER", "red_hose" if k == 2 else "black", (.06, .014, .014), (.03, -w * .34 + k * w * .17, -h * .02), 0)
        if self.close:
            for k in range(3):
                self.add(revolve("GAUGE", "black", [(0, .018), (.030, .018), (.032, 0)], 14, "x").moved(np.diag([-1., -1, 1]), (.006, -w / 4 + k * w / 4, h * .28)))
                self.add(revolve("GAUGE FACE", "plate_white", [(0, .0195), (.024, .0195), (.024, .015)], 14, "x").moved(np.diag([-1., -1, 1]), (.006, -w / 4 + k * w / 4, h * .28)))
            for k in range(5):
                self.block("LEVER", "black", (.05, .008, .008), (.03, -w * .34 + k * w * .17, -h * .02), .003, 1)
                self.block("LEVER KNOB", "red_hose" if k == 2 else "black", (.022, .022, .022), (.058, -w * .34 + k * w * .17, -h * .02), .010, 2)
            for k in range(4):
                for q in range(2):
                    self.block("SWITCH", ("mark_green", "red_hose", "yellow_hose", "black")[k], (.014, .020, .020), (.010, -w * .3 + k * w * .2, -h * (.20 + .13 * q)), .004, 1)
        R = {"y": np.array([[0, -1., 0], [1., 0, 0], [0, 0, 1.]]), "-y": np.array([[0, 1., 0], [-1., 0, 0], [0, 0, 1.]]), "-x": np.diag([-1., -1, 1]), "x": np.eye(3)}[look]
        self.out[n0:] = [s.moved(R, (-d, y, z)) for s in self.out[n0:]]

    def reel(self, at, D, core, wide, rope=.0, full=.7, flange="plywood", mat="rubber", axis="y", spokes=False, thick=.05, node=None, steel=.0, tilt=0.0):
        """A drum: two flanges, its core, and the cable on it lying turn beside turn in layers. ``rope`` = the cable's thickness, ``full`` = 0 … 1 wound."""
        n0 = len(self.out)
        R, c = D / 2, core / 2
        for s in (-1, 1):
            y0, y1 = s * wide / 2, s * (wide / 2 + thick)
            b0, b1 = min(y0, y1), max(y0, y1)
            if spokes and self.near:
                seg = 48 if self.close else 24
                f = plate("DRUM FLANGE", flange, circle(0, 0, R, seg), SIDE, b0, b1, .004 if self.close else 0, holes=[circle(0, 0, R * .86, seg), ])
                self.add(f, plate("DRUM FLANGE", flange, circle(0, 0, c * 1.15, 24 if self.close else 14), SIDE, b0, b1, .003 if self.close else 0, holes=[circle(0, 0, .055, 12)] if self.close else []))
                for q in range(8):
                    a = 2 * math.pi * q / 8
                    e = np.array([math.cos(a), 0, math.sin(a)])
                    p = rbox("DRUM SPOKE", flange, (R * .90 - c, .06, thick * .8), (0, 0, 0), .006, 1 if self.close else 0)
                    self.add(p.moved(np.column_stack([e, np.cross([0, 1., 0], e), [0, 1., 0]]), e * (c + (R * .90 - c) / 2) + [0, (y0 + y1) / 2, 0]))
            elif flange in ("plywood", "wood") and self.near:                      # boards laid side by side, two layers crossed
                m = 11 if self.close else 7
                hole = circle(0, 0, .055, 12)
                for lay, (f0, f1) in enumerate(((b0, (b0 + b1) / 2), ((b0 + b1) / 2, b1))):
                    if lay == (0 if s > 0 else 1) or self.close:
                        disk = cross(circle(0, 0, R, 64 if self.close else 36)) - cross(hole)
                        w = 2 * R / m
                        for k in range(m):
                            o = rect(-R - .01, -R + k * w + .002, R + .01, -R + (k + 1) * w - .002, 0)
                            o = o if lay == (1 if s > 0 else 0) else [(b, a) for a, b in o]
                            cs = disk ^ cross(o)
                            if cs.area() > 1e-4:
                                self.add(solid("DRUM BOARD", flange, prism(cs, SIDE, f0, f1), 40))
                    else:
                        self.add(plate("DRUM FLANGE", flange, circle(0, 0, R - .002, 36), SIDE, f0, f1, holes=[hole]))
            else:
                self.add(plate("DRUM FLANGE", flange, circle(0, 0, R, 40 if self.close else 28 if self.near else 12), SIDE, b0, b1, .003 if self.close else 0, holes=[circle(0, 0, .055, 12)] if self.near else []))
            if self.near:                                                          # the hub's plate, the bolts through both flanges
                o = s * (wide / 2 + thick)
                self.add(plate("DRUM HUB", "galv", circle(0, 0, .13, 20), SIDE, min(o, o + s * .010), max(o, o + s * .010), holes=[circle(0, 0, .055, 12)]))
                for q in range(8):
                    a = 2 * math.pi * q / 8 + .2
                    self.add(tube("DRUM BOLT", "steel", [(c * .86 * math.cos(a), o - s * .01, c * .86 * math.sin(a)), (c * .86 * math.cos(a), o + s * .022, c * .86 * math.sin(a))], .013, 6))
                if self.close and steel:
                    self.add(revolve("DRUM TYRE", "steel", [(R, -steel / 2), (R + .008, -steel / 2), (R + .008, steel / 2), (R, steel / 2)][::1], 64, "y").moved(t=(0, (y0 + y1) / 2, 0)))
        r = c + (R - .05 - c) * full if rope else c
        w = wide - .002
        if rope and self.near:
            m = max(4, int(w / rope))
            if not self.close and m > 10:
                m = 10
            e, k = w / m, 4 if self.close else 2
            prof = [(c * .5, -w / 2)]
            for q in range(m):
                for t in np.linspace(0, math.pi, k + 1)[:-1] if self.close else np.array([.0, .5]) * math.pi:
                    prof.append((r - e / 2 + e / 2 * math.sin(t), -w / 2 + q * e + e / 2 * (1 - math.cos(t))))
            prof += [(r - e / 2, w / 2), (c * .5, w / 2)]
            s = revolve("DRUM CABLE", mat, prof, 64 if self.close else 24, "y", 60)
        else:
            s = revolve("DRUM CABLE" if rope else "DRUM CORE", mat if rope else flange, [(c * .5, -w / 2), (r, -w / 2), (r, w / 2), (c * .5, w / 2)], 32 if self.near else 12, "y", 40)
        if np.einsum("ij,ij->i", s.V[s.T[:, 0]], np.cross(s.V[s.T[:, 1]] - s.V[s.T[:, 0]], s.V[s.T[:, 2]] - s.V[s.T[:, 0]])).sum() < 0:
            s = replace(s, T=s.T[:, ::-1], N=-s.N)
        self.add(s)
        Q = {"y": np.eye(3), "x": turn("z", 90), "z": turn("x", 90)}[axis]
        t = np.array([-at[0], at[1], at[2]], float)
        self.out[n0:] = [p.moved(Q, t, node=node or p.node) for p in self.out[n0:]]
        if node:
            self.doors[node] = Door(tuple(float(x) for x in t), axis, 360.0)

    # ------------------------------------------------------------------ signs
    def stripes(self, face, u, v, w, mats=("lens_red", "plate_white"), step=.14, lean=1, name="WARNING BOARD", thick=.0015, out=1):
        """Slanting stripes (45 degrees) on a plate: ``u`` across, ``v`` up, their face at ``w`` looking ``out``."""
        flat = cross(rounded(rect(u[0], v[0], u[1], v[1], 0), .004, 1))
        s = step * math.sqrt(2)
        a, z = u[0] - (v[1] - v[0]), u[1] + (v[1] - v[0])
        f = (lambda p: (-p[0], p[1])) if face != "front" else (lambda p: p)
        w = -w if face == "front" else w
        h = v[1] - v[0]
        lanes = [[], []]
        for k, q in enumerate(np.arange(math.floor(a / s) * s, z + s, s)):
            o = [(q, v[0] - .001), (q + s, v[0] - .001), (q + s + lean * h, v[1] + .001), (q + lean * h, v[1] + .001)]
            lanes[k % 2].append(cross(o))
        for mat, got in zip(mats, lanes):
            cs = m3.CrossSection.batch_boolean(got, m3.OpType.Add) ^ flat
            if mat and cs.area() > 1e-5:
                me = [[f(p) for p in poly] for poly in cs.to_polygons()]
                M = m3.CrossSection(me, m3.FillRule.EvenOdd)
                self.add(solid(name, mat, prism(M, FRAMES[face], min(w, w + out * thick), max(w, w + out * thick)), 30))

    def board(self, d, y, z, w=.42, h=.42, look=-1, lean=1, mats=("lens_red", "plate_white")):
        """A square board with slanting red and white stripes on a plate with a turned edge."""
        e = (d, d + .012) if look < 0 else (d - .012, d)
        self.box("BOARD PLATE", "alu", e, (y - w / 2 - .008, y + w / 2 + .008), (z - h / 2 - .008, z + h / 2 + .008), .003)
        self.stripes("front", (y - w / 2, y + w / 2), (z - h / 2, z + h / 2), e[1] if look < 0 else e[0], mats, lean=lean, out=look)

    def hazard(self, d, y, z, look=-1, w=.40, h=.30):
        """The orange plate of dangerous goods."""
        e = (d, d + .010) if look < 0 else (d - .010, d)
        self.box("DANGER PLATE", "black", e, (y - w / 2, y + w / 2), (z - h / 2, z + h / 2), .004)
        q = e[1] if look < 0 else e[0]
        self.box("DANGER PLATE", "orange_plate", (q - .001, q + .002), (y - w / 2 + .015, y + w / 2 - .015), (z - h / 2 + .015, z + h / 2 - .015), 0)
        self.box("DANGER PLATE", "black", (q - .001, q + .003), (y - w / 2 + .015, y + w / 2 - .015), (z - .006, z + .006), 0)

    def extinguisher(self, d, y, z):
        self.lathe("EXTINGUISHER", "red_hose", [(0, 0), (.070, 0), (.075, .02), (.075, .36), (.05, .42), (.02, .44), (.02, .47), (0, .47)], (d, y, z), "z", 16)
        if self.near:
            self.box("EXTINGUISHER HEAD", "black", (d - .05, d + .03), (y - .015, y + .015), (z + .46, z + .51), .006)

    def cone(self, d, y, z, high=.75, n=1):
        """Traffic cones, ``n`` stacked."""
        for k in range(n if self.near else 1):
            q = z + k * .09
            self.box("CONE FOOT", "orange_plate", (d - .20, d + .20), (y - .20, y + .20), (q, q + .035), .012)
            h = high if k == n - 1 or not self.near else .16
            r = lambda t: .145 * (1 - t / (high * 1.10)) + .012                              # noqa: E731
            self.lathe("CONE", "orange_plate", [(r(0), .03), (r(h), h), (0, h)], (d, y, q), "z", 20 if self.close else 12)
            if k == n - 1 and self.near:
                for a in (.30, .52):
                    self.lathe("CONE BAND", "plate_white", [(r(high * a) + .010, high * a), (r(high * (a + .13)) + .010, high * (a + .13)), (r(high * (a + .13)) - .01, high * (a + .13))], (d, y, q), "z", 20 if self.close else 12)

    def wrapped(self, name, mat, d0, d1, y, z, prof, w, round_=.18):
        """Something under a tight cover (a car on its way to the dealer): the outline (0 … 1 along, height) carried across, its shoulders round."""
        L = d1 - d0
        n = 7 if self.close else 5 if self.near else 2
        rows = []
        top = np.array([(d0 + L * u, h) for u, h in prof], float)
        if self.near:
            f = np.linspace(0, len(top) - 1, 3 * (len(top) - 1) + 1)
            top = np.column_stack([np.interp(f, range(len(top)), top[:, k]) for k in (0, 1)])
            for _ in range(2):
                top[1:-1] = top[:-2] * .25 + top[1:-1] * .5 + top[2:] * .25
        for q in np.linspace(-1, 1, 2 * n + 1):
            s = abs(q)
            yy = np.sign(q) * w / 2 * (1 - (1 - s) ** 1.0) if s < .72 else np.sign(q) * w / 2 * (.72 + .28 * math.sin((s - .72) / .28 * math.pi / 2))
            fall = 0 if s < .60 else (1 - math.cos((s - .60) / .40 * math.pi / 2))
            rows.append([(-d, y + yy * (1 - .06 * max(0, h - .75) * (s > .5)), z + h - fall * (h - .32)) for d, h in top])
        R = np.array(rows).transpose(1, 0, 2)
        low = R.copy()
        low[:, :, 2] = z + .30
        self.add(loft(name, mat, np.concatenate([R, low[:, ::-1]], 1), True, 50))


def tagged_lamp(b, name, lamp, r, at, on=True, kind="beacon"):
    """A round lamp of a warning sign, looking to the rear: a flat dome in its rim. Off, it is dark glass."""
    from ...lamps import Lamp
    n = 20 if b.close else 10 if b.near else 6
    d, y, z = at
    p = revolve(name, "lens_amber", [(0, .022), (r * .6, .018), (r * .9, .008), (r, 0)][::-1], n, "x", 60).moved(np.diag([-1., -1, 1]), (-d, y, z))
    if np.cross(p.V[p.T[0, 1]] - p.V[p.T[0, 0]], p.V[p.T[0, 2]] - p.V[p.T[0, 0]])[0] > 0:
        p = replace(p, T=p.T[:, ::-1], N=-p.N)
    if on:
        p = tagged(p, lamp, "face")
        b.lamps.append(Lamp(lamp, kind, (-d - .025, y, z), (-1.0, 0.0, 0.0), 2 * r, 2 * r))
    b.add(p)
    if b.close:
        b.lathe(name + " RIM", "black", [(r, -.004), (r + .010, -.004), (r + .010, .012), (r, .012)], at, "x", 12)


# --------------------------------------------------------------------------------------------- floors
def floor(z, d0, d1, wide, strong, least=0.0):
    """What a body says of the floor something can be set on: its height over the truck's frame, from where to where (metres behind the body's front), how wide,
    and its strongest places [(d, y, tonnes)]."""
    return {"z": round(z, 3), "from": round(d0, 3), "to": round(d1, 3), "wide": round(wide, 3), "strong": [(round(d, 3), round(y, 3), t) for d, y, t in strong], "lashing": round(least, 1)}


def rails_strong(d0, d1, tonnes, y=.40):
    """Over the truck's own rails, front and rear: where a machine's feet should stand."""
    return [(d, s * y, tonnes) for d in (d0 + .2 * (d1 - d0), d0 + .8 * (d1 - d0)) for s in (1, -1)]


def oval(w, z0, z1, n=44, e=2.6):
    """A tank's outline: ``e`` 2 = an ellipse, 4 = nearly a box -> (n, 2) of y, z."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    return np.stack([w / 2 * np.sign(c) * np.abs(c) ** (2 / e), (z0 + z1) / 2 + (z1 - z0) / 2 * np.sign(s) * np.abs(s) ** (2 / e)], 1)


__all__ = ["Shop", "SUB", "REAR", "BARE", "floor", "rails_strong", "oval", "turn", "onto", "bent", "round_lamp", "tube", "loft", "rounded", "rect", "circle", "plate", "rbox", "revolve", "replace",
           "tagged_lamp", "math", "np", "FRONT", "SIDE", "TOP", "Door", "cross", "prism", "solid"]
