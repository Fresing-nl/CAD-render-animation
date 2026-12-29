"""What the machines that look after the track are drawn with (task 0907b): walls with windows cut out of them, a cab's glass and lamps, ladders, rails, gratings, louvres,
warning stripes, hoses, small rail wheels, and ``move`` – what is drawn inside it moves. x to the front, y to the left, z from the rail, metres."""
from __future__ import annotations

import contextlib
import math
from dataclasses import replace

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, Door, Part, circle, cross, prism, rbox, rect, revolve, rounded, solid, tube
from ..parts import tagged
from ...lamps import Lamp
from ..train_frame import LAMPS
from ._look import Look

RAIL_MAT, TREAD = "tap_yellow", "galv"
RAIL_Y = .7535                                  # the middle of a rail's head on normal track


def turned_by(how, deg):
    """The turn a hinge makes, as ``parts._swung`` makes it."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array({"z": [[c, -s, 0], [s, c, 0], [0, 0, 1]], "x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, -s], [0, 1, 0], [s, 0, c]]}[how], float)


def at_side(y, k=1):
    """The drawing plane of a side wall: outlines (x, z) go in through ``side_o``; ``k`` = 1 left, -1 right."""
    return M.plane((0, k * y, 0), (-k, 0, 0), (0, 0, 1))


def side_o(o, k=1):
    return np.asarray(o, float)[:, :2] * [-k, 1]


class Works(Look):
    """``Look`` with parts that move."""
    def put(self, *ps):
        """Parts, or lists of them, however deep."""
        for p in ps:
            if isinstance(p, Part):
                self.out.append(p)
            else:
                self.put(*p)

    def both(self, *ps):
        n = len(self.out)
        self.put(*ps)
        self.out += [p.mirrored() for p in self.out[n:]]

    @contextlib.contextmanager
    def move(self, node, pivot, how, far, now=0.0):
        """What is added inside belongs to ``node``: it turns ``far`` degrees about ``how`` through ``pivot``, or slides ``far`` metres ("slide"), drawn at the share ``now`` of
        that. One inside another goes along with it."""
        p, n0, l0 = np.array(pivot, float), len(self.out), len(self.lamps)
        yield
        R = np.eye(3) if how == "slide" else turned_by(how, far * now)
        t = np.asarray(far, float) * now if how == "slide" else p - R @ p
        for q in range(n0, len(self.out)):
            a = self.out[q]
            self.out[q] = a.moved(R, t, node=a.node if a.node != "body" else node)
        for q in range(l0, len(self.lamps)):
            a = self.lamps[q]
            self.lamps[q] = replace(a, at=tuple(float(c) for c in R @ np.asarray(a.at) + t), aim=tuple(float(c) for c in R @ np.asarray(a.aim)))
        inside = {a.node for a in self.out[n0:]}
        for k, h in list(self.doors.items()):
            if k in inside:
                far_ = tuple(float(c) for c in R @ np.asarray(h.far, float)) if h.how == "slide" else h.far
                self.doors[k] = replace(h, pivot=tuple(float(c) for c in R @ np.asarray(h.pivot) + t), far=far_, on=h.on or node)
        self.doors[node] = Door(tuple(float(c) for c in p + (t if how == "slide" else 0)), how, tuple(map(float, far)) if how == "slide" else float(far))

    @property
    def parts(self):                                                                    # (``machine_kit.work_lamp`` adds to these)
        return self.out

    @parts.setter
    def parts(self, ps):
        self.out[:] = ps

    @contextlib.contextmanager
    def again(self, *others):
        """What is added inside stands there once more for each of ``others``: (R, t) or "mirror"."""
        n0, l0 = len(self.out), len(self.lamps)
        yield
        ps, ls = self.out[n0:], self.lamps[l0:]
        for o in others:
            if o == "mirror":
                self.out += [p.mirrored() for p in ps]
                self.lamps += [replace(q, name=q.name.replace(".L", ".R"), at=(q.at[0], -q.at[1], q.at[2]), aim=(q.aim[0], -q.aim[1], q.aim[2])) for q in ls]
            else:
                R, t = np.eye(3) if o[0] is None else np.asarray(o[0], float), np.asarray(o[1], float)
                self.out += [p.moved(R, t) for p in ps]

    # ---- sheets and walls
    def slab(self, name, mat, o, frame, a, b, r=.003, both=False, node="body", **kw):
        p = M.slab(name, mat, o, frame, min(a, b), max(a, b), r if self.v.close else 0, node, seg=1 if self.v.close else None, **kw)
        self.both(p) if both else self.put(p)

    def bar(self, name, mat, pts, r=.017, both=False, spline=0, n=(10, 6, 4), node="body"):
        p = tube(name, mat, pts, r, self.v.pick(*n), node, spline=self.v.pick(spline, spline // 2, 0))
        self.both(p) if both else self.put(p)

    def shell(self, name, outline, x0, x1, holes=(), mat="body", wall=.05, lining="panel_grey", lines=(), node="body", low=()):
        """A house of sheet: the outline (y, z) pushed from ``x0`` to ``x1``, hollow, its windows and doors cut out. ``holes`` = [(side, (x, z) outline)], side 1 left, -1 right, 0 both;
        ``low`` = the ones that also stay open from afar. ``lines`` = [((x, z), (x, z))]: where two sheets meet."""
        a, b = min(x0, x1), max(x0, x1)
        c = cross(outline)
        light = not self.v.near
        inner = c.offset(-wall, M.m3.JoinType.Miter, 2.0)
        body, top = prism(c, FRONT, a, b), max(abs(np.asarray(outline)[:, 0]))
        gone = []
        for k, o in (low if light else [*holes, *low]):
            q = cross(o)
            gone += [prism(q, SIDE, *((0, top + 1) if s > 0 else (-top - 1, 0))) for s in ((1, -1) if k == 0 else (k,))]
        if not light and self.v.close:
            for (xa, za), (xb, zb) in lines:
                d = np.array([xb - xa, zb - za], float)
                d /= np.linalg.norm(d)
                e = np.array([-d[1], d[0]]) * .004
                q = cross([(xa + e[0], za + e[1]), (xb + e[0], zb + e[1]), (xb - e[0], zb - e[1]), (xa - e[0], za - e[1])])
                gone += [prism(q, SIDE, top - .004, top + 1), prism(q, SIDE, -top - 1, -top + .004)]
        hollow = [prism(inner, FRONT, a - 1, b + 1)] if not light or low else []
        S = M.m3.Manifold.batch_boolean([body, *hollow, *gone], M.m3.OpType.Subtract)
        p = solid(name, mat, S, 30, node)
        self.put(p)
        if lining and not light:
            i2 = c.offset(-wall - .004, M.m3.JoinType.Miter, 2.0)
            L = prism(c.offset(-wall + .001, M.m3.JoinType.Miter, 2.0) - i2, FRONT, a + .004, b - .004)
            self.put(solid(name + " LINING", lining, M.m3.Manifold.batch_boolean([L, *[g for g in gone]], M.m3.OpType.Subtract), 30, node))

    def wall(self, name, mat, outline, x, thick, holes=(), node="body"):
        """A wall across: (y, z)."""
        self.put(solid(name, mat, prism(cross(outline) - sum((cross(h) for h in holes[1:]), cross(holes[0])) if len(holes) else cross(outline), FRONT, x - thick / 2, x + thick / 2), 30, node))

    def glass(self, name, o, y, sides=(1, -1), glass="pane", mat="seal", band=.022, rubber=.015):
        """Panes in their rubber in the side walls: ``o`` = (x, z) of the hole."""
        for k in sides:
            if not self.v.near:
                self.put(M.laid(M.slab(name + " GLASS", "gloss", side_o(o, k), M.FLAT, -.02, .003, 0), at_side(y, k)))
            else:
                self.put(M.pane_in(name, side_o(o, k), at_side(y, k), glass=glass, mat=mat, band=band, rubber=rubber))

    def louvre(self, x0, x1, z0, z1, y, sides=(1, -1), mat="body", pitch=.055, frame=True, back="dark"):
        """Slanting slats in a frame before a dark hole."""
        for k in sides:
            if not self.v.near:
                self.put(M.slab("LOUVRE", "black", rect(x0, z0, x1, z1, 0), SIDE, *sorted((k * (y - .01), k * (y + .004))), 0))
                continue
            self.put(M.slab("LOUVRE BACK", back, rect(x0, z0, x1, z1, 0), SIDE, *sorted((k * (y - .012), k * (y - .002))), 0))
            if frame:
                self.put(M.slab("LOUVRE FRAME", mat, rect(x0 - .025, z0 - .025, x1 + .025, z1 + .025, .012, 2), SIDE, *sorted((k * (y - .004), k * (y + .012))), self.v.pick(.004, 0, 0), holes=[rect(x0, z0, x1, z1, 0)]))
            n = max(3, round((z1 - z0) / pitch / self.v.pick(1, 2, 3)))
            h = (z1 - z0) / n
            for i in range(n):
                a = z0 + i * h
                o = [(k * (y + .010), a), (k * (y + .012), a + .004), (k * (y - .004), a + h * .94), (k * (y - .008), a + h * .94)]
                self.put(M.slab("LOUVRE SLAT", mat, o, FRONT, x0, x1, 0))

    def grille(self, o, y, sides=(1, -1), pitch=.075, mat="black"):
        """An opening with a mesh of bars: ``o`` = (x0, z0, x1, z1)."""
        x0, z0, x1, z1 = o
        for k in sides:
            self.put(M.slab("MESH BACK", "dark", rect(x0, z0, x1, z1, 0), SIDE, *sorted((k * (y - .03), k * (y - .02))), 0))
            if self.v.near:
                p = pitch * self.v.pick(1, 2, 3)
                w = .004 * self.v.pick(1, 2, 2)
                flat = cross(rect(x0, z0, x1, z1, 0)) - M.m3.CrossSection.batch_boolean([cross(rect(a + w, b + w, a + p - w, b + p - w, 0)) for a in np.arange(x0, x1 - .001, p) for b in np.arange(z0, z1 - .001, p)], M.m3.OpType.Add)
                self.put(solid("MESH", mat, prism(flat, SIDE, *sorted((k * (y - .004), k * (y + .000)))), 30))

    # ---- to stand on and to hold
    def ladder(self, x, y, z0, z1, wide=.46, k=1, step=.30, mat=RAIL_MAT, grab=.0, deep=.0, tread=.16):
        """A ladder up a side wall: two flat bars, treads of grating; ``grab`` = metres of handrail above it on both sides. ``k`` = side."""
        for q in (-1, 1):
            u = x + q * wide / 2
            self.slab("LADDER SIDE", mat, rect(u - .006, z0, u + .006, z1, 0), SIDE, k * (y - .03), k * (y + .035), 0)
        n = max(2, round((z1 - z0) / step))
        for i in range(n):
            z = z0 + .02 + i * (z1 - z0) / n
            self.slab("LADDER TREAD", TREAD, rect(x - wide / 2 + .006, z - .025, x + wide / 2 - .006, z, 0), SIDE, k * (y - tread + .05), k * (y + .045), 0)
            if self.v.close:
                self.slab("LADDER NOSE", mat, rect(x - wide / 2 + .006, z - .028, x + wide / 2 - .006, z + .004, 0), SIDE, k * (y + .045), k * (y + .050), 0)
        if grab:
            for q in (-1, 1):
                u = x + q * (wide / 2 + .045)
                self.bar("GRAB RAIL", mat, [(u, k * (y - .02), z1 + .10), (u, k * (y + .065), z1 + .13), (u, k * (y + .065), z1 + grab - .03), (u, k * (y - .02), z1 + grab)], .015, spline=2)

    def rails(self, pts, high=1.05, mid=(.5,), mat=RAIL_MAT, posts=1.1, r=.019, kick=.10, both=False, ends=True):
        """A railing over a line of (x, y) at height z0: ``pts`` = [(x, y, z)]."""
        P = [np.asarray(p, float) for p in pts]
        ps = [tube("RAILING", mat, [p + [0, 0, high] for p in P], r, self.v.pick(10, 6, 4))]
        ps += [tube("RAILING", mat, [p + [0, 0, high * m] for p in P], r * .8, self.v.pick(8, 5, 3)) for m in (mid if self.v.near else mid[:1])]
        for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
            L = np.linalg.norm(b - a)
            n = max(1, round(L / posts))
            for q in range(0 if i == 0 else 1, n + 1):
                p = a + (b - a) * q / n
                ps.append(tube("RAILING POST", mat, [p, p + [0, 0, high]], r, self.v.pick(8, 5, 4)))
                if self.v.close:
                    ps.append(rbox("POST FOOT", mat, (.09, .09, .008), tuple(p + [0, 0, .004]), .003, 1))
            if kick and self.v.near:
                d = (b - a) / L
                f = np.stack([d, [0, 0, 1.0], np.cross(d, [0, 0, 1.0])], 1)
                ps.append(M.slab("KICK PLATE", mat, rect(0, .015, L, kick, 0), f, -.002, .002, 0).moved(t=a))
        self.both(ps) if both else self.put(ps)

    def grating(self, x0, x1, y0, y1, z, mat=TREAD, edge="chassis", pitch=.05):
        """A walkway of open bars in an angle frame, its top at ``z``."""
        if not self.v.near:
            self.box("WALKWAY", mat, (x0, x1), (y0, y1), (z - .035, z), 0, 0)
            return
        for a, b in ((x0, x0 + .006), (x1 - .006, x1)):
            self.box("WALKWAY EDGE", edge, (a, b), (y0, y1), (z - .045, z), 0, 0)
        for a, b in ((y0, y0 + .006), (y1 - .006, y1)):
            self.box("WALKWAY EDGE", edge, (x0, x1), (a, b), (z - .045, z), 0, 0)
        long_ = x1 - x0 > y1 - y0
        p = pitch * self.v.pick(1, 2.5, 4)
        bars = []
        for q in np.arange((y0 if long_ else x0) + p, (y1 if long_ else x1), p):
            bars.append(rbox("GRATING", mat, (x1 - x0, .005, .03) if long_ else (.005, y1 - y0, .03), ((x0 + x1) / 2, q, z - .017) if long_ else (q, (y0 + y1) / 2, z - .017), 0, 0))
        for q in np.arange((x0 if long_ else y0) + p, (x1 if long_ else y1), p * 2.4):
            bars.append(rbox("GRATING", mat, (.006, y1 - y0, .008) if long_ else (x1 - x0, .006, .008), (q, (y0 + y1) / 2, z - .004) if long_ else ((x0 + x1) / 2, q, z - .004), 0, 0))
        from ..kit import join
        self.put(join(bars))
        if not self.v.close:                                                                     # few bars: one does not look through to the ground
            self.box("WALKWAY SHEET", "castiron", (x0, x1), (y0, y1), (z - .034, z - .030), 0, 0)

    def striped(self, o, frame, w, wide=.11, name="HAZARD", lean=.7, thick=.0015, at=None):
        """Black and yellow slanting stripes on a flat face: outline ``o`` in ``frame`` at depth ``w`` (a negative ``w`` looks the other way)."""
        k = 1 if w >= 0 else -1
        c = cross(o)
        lo, hi = np.min(np.asarray(o), 0), np.max(np.asarray(o), 0)
        a, b = sorted((w, w + k * thick))
        ps = [solid(name, "signal", prism(c, frame, a, b), 30)]
        n = int(math.ceil((hi[0] - lo[0] + (hi[1] - lo[1]) * lean) / (2 * wide))) + 1
        rows = [cross([(u, lo[1]), (u + wide, lo[1]), (u + wide + (hi[1] - lo[1]) * lean, hi[1]), (u + (hi[1] - lo[1]) * lean, hi[1])]) for u in lo[0] - (hi[1] - lo[1]) * lean + 2 * wide * np.arange(n)]
        d = c ^ M.m3.CrossSection.batch_boolean(rows, M.m3.OpType.Add)
        a, b = sorted((w, w + k * thick * 1.8))
        if not d.is_empty():
            ps.append(solid(name, "ink", prism(d, frame, a, b), 30))
        ps = [p if at is None else p.moved(t=at) for p in ps]
        for p in ps:                                                                             # (thinned out, slanting stripes become blobs)
            p.even = True
        self.put(ps)

    # ---- lights
    def round_lamp(self, name, colour, at, r=.075, look=(1, 0, 0), kind=None, function=None, deep=.07, bracket=False, both=True, housing="blackpaint"):
        """A round lamp in its own housing. White or red ones of the train know their switch; ``kind`` "work" = a work lamp."""
        end = getattr(self.v, "end", "front") if "end" in self.v._got else "front"
        W = M._turn(look)
        n = self.v.pick(28, 14, 8)
        mat = "lens_red" if colour == "red" else "lens_white"
        side = name + (".L" if both else "")
        ps = []
        if self.v.near:
            ps.append(revolve("LAMP HOUSING", housing, [(0, -deep), (r * .7, -deep), (r + .010, -deep * .45), (r + .014, .0), (r + .012, .012), (r - .002, .012), (r - .004, 0)], n, "z"))
            ps.append(revolve("LAMP BOWL", "reflector", [(0, -.030), (r * .55, -.024), (r * .9, -.006), (r, .002)], n, "z", 60))
            if self.v.close and colour != "red":
                ps.append(tagged(revolve("LAMP BULB", "led", [(0, .004), (.012, -.004), (.014, -.024), (0, -.028)], 10, "z"), side, "source"))
        ps.append(tagged(revolve("LAMP GLASS", mat if colour == "red" or not self.v.near else "clear", [(0, .010), (r * .6, .008), (r, .003)], n, "z", 60), side, "face" if colour == "red" or not self.v.near else "lens"))
        ps = [p.moved(W, at) for p in ps]
        l = Lamp(side, kind or ("front_position" if colour == "white" else "tail"), tuple(float(c) for c in np.asarray(at, float)), tuple(float(c) for c in look), 2 * r, 2 * r,
                 function=function if function is not None else "" if kind else LAMPS[end, colour])
        if both:
            from ..parts import both_sides
            ps, ls = both_sides(ps, [l])
            self.out += ps
            self.lamps += ls
        else:
            self.out += ps
            self.lamps.append(l)

    def work_lamp(self, name, at, to, both=True, size=(.16, .12, .06)):
        n0, l0 = len(self.out), len(self.lamps)
        to = to if abs(to[0]) + abs(to[1]) > 1e-3 else (.02, 0.0, to[2])                       # (a lamp that looks straight down has no upper side)
        M.work_lamp(self, name + (".L" if both else ""), at, to, size, node="body")
        if both:
            from ..parts import both_sides
            ps, ls = both_sides(self.out[n0:], self.lamps[l0:])
            self.out[n0:], self.lamps[l0:] = ps, ls

    def beacon(self, at, name="beacon", r=.065, both=False):
        """An amber lamp that turns, on its foot."""
        n = self.v.pick(24, 12, 7)
        side = name + (".L" if both else "")
        ps = [revolve("BEACON FOOT", "blackpaint", [(0, 0), (r * 1.1, 0), (r * 1.1, .03), (r * .9, .045), (0, .045)], n, "z").moved(t=at),
              tagged(revolve("BEACON", "lens_amber", [(r * .92, .045), (r * .95, .11), (r * .75, .150), (0, .160)][::-1], n, "z", 50).moved(t=at), side, "face")]
        from ..parts import both_sides
        l = Lamp(side, "beacon", (float(at[0]), float(at[1]), float(at[2] + .1)), (1.0, 0.0, 0.0), 2 * r, .1)
        ps, ls = both_sides(ps, [l]) if both else (ps, [l])
        self.out += ps
        self.lamps += ls

    # ---- signs
    def sign(self, kind, size, x, z, y, sides=(1, -1)):
        for k in sides if self.v.close else ():
            self.put([M.laid(p, M.plane((x, k * (y + .0006), z), (-k, 0, 0), (0, 0, 1))) for p in M.sticker(kind, size)])

    def sign_front(self, kind, size, y, z, x, k=1):
        if self.v.close:
            self.put([M.laid(p, M.plane((x + k * .0006, y, z), (0, k, 0), (0, 0, 1))) for p in M.sticker(kind, size)])

    def bolts(self, places, to, d=.016, both=False, mat="zinc"):
        for p in places if self.v.close else ():
            q = M.bolt(p, to, d, mat, washer=False)
            self.both(q) if both else self.put(q)

    def hoses(self, a, b, n=4, r=.013, sag=.12, across=(0, 1, 0), pitch=2.6, mats=("hose",), node="body"):
        """A bundle of hydraulic hoses from ``a`` to ``b``, hanging a little."""
        if not self.v.near:
            return
        a, b, w = np.asarray(a, float), np.asarray(b, float), M.unit(*across)
        n = n if self.v.close else max(1, n // 2)
        for i in range(n):
            o = w * (i - (n - 1) / 2) * r * pitch
            wob = .012 * math.sin(i * 2.3)
            m = [a + o, a * .78 + b * .22 + o - [0, 0, sag * .72 + wob], (a + b) / 2 + o - [0, 0, sag + wob], a * .22 + b * .78 + o - [0, 0, sag * .72 + wob], b + o]
            self.put(M.hose(m, r, node, mats[i % len(mats)], ends=self.v.close))

    # ---- small rail wheels and rollers
    def small_wheels(self, x, r=.20, axle=True, y=RAIL_Y, node=None, mat="castiron", z=0.0):
        """A pair of small wheels with flanges on the rails; with ``node`` they turn."""
        n = self.v.pick(36, 18, 10)
        prof = [(0, .070), (r * .30, .070), (r * .42, .030), (r * .80, .030), (r - .012, .062), (r, .060), (r + .002, -.034), (r + .020, -.046), (r + .018, -.062), (r * .80, -.052), (r * .42, -.02), (0, -.02)]
        with self.move(node, (x, 0, z + r), "y", 360.0) if node else contextlib.nullcontext():
            self.both(M._revolved("SMALL WHEEL", mat, prof[::-1], n, 34).moved(t=(x, y, z + r)))
            if self.v.near:
                self.both(M._revolved("SMALL WHEEL TREAD", "tread", [(r + .0012, -.030), (r - .0002, .056)][::-1], n, 34).moved(t=(x, y, z + r)))
            if axle:
                self.put(tube("SMALL AXLE", mat, [(x, -y, z + r), (x, y, z + r)], .035, self.v.pick(14, 8, 5)))
            if self.v.close:
                self.both(M.slab("WHEEL MARK", "white", rect(r * .5, -.008, r * .82, .008, 0), SIDE, .0305, .0315, 0).moved(t=(x, y, z + r)))

    def seat(self, x, y, z, k=1):
        """A driver's seat that looks to ``k`` along x."""
        if not self.v.near:
            return
        g = self.v.pick(3, 1, 0)
        self.put(rbox("SEAT", "seat", (.48, .48, .12), (x, y, z + .48), .05, g), rbox("SEAT BACK", "seat", (.12, .46, .62), (x - k * .24, y, z + .82), .05, g), rbox("SEAT HEAD", "seat", (.09, .26, .16), (x - k * .27, y, z + 1.22), .04, g))
        self.put(revolve("SEAT POST", "black", [(0, 0), (.16, 0), (.15, .02), (.06, .05), (.055, .42), (0, .42)], self.v.pick(16, 8, 5), "z").moved(t=(x, y, z)))
        for s in (1, -1):
            self.put(rbox("ARM REST", "plastic", (.34, .06, .05), (x - k * .02, y + s * .27, z + .72), .02, 1))


def front_grille(s, x, o, k=1, mat="black", pitch=.06, bars="black", frame="body"):
    """An opening with slats across in a face that looks along x: ``o`` = (y0, z0, y1, z1), ``k`` = the way it looks."""
    y0, z0, y1, z1 = o
    s.put(M.slab("GRILLE BACK", "dark", rect(y0, z0, y1, z1, 0), FRONT, *sorted((x - k * .004, x + k * .002)), 0))
    if not s.v.near:
        return
    s.put(M.slab("GRILLE FRAME", frame, rect(y0 - .04, z0 - .04, y1 + .04, z1 + .04, .02, 3), FRONT, *sorted((x, x + k * .020)), s.v.pick(.004, 0, 0), holes=[rect(y0, z0, y1, z1, 0)]))
    n = max(3, round((z1 - z0) / pitch / s.v.pick(1, 2, 3)))
    h = (z1 - z0) / n
    s.put([M.slab("GRILLE SLAT", bars, [(x + k * .016, z0 + i * h), (x + k * .018, z0 + i * h + .005), (x + k * .002, z0 + (i + .92) * h), (x, z0 + (i + .92) * h)][::k], SIDE, y0, y1, 0) for i in range(n)])


def cabin(s, x0, x1, back, front, w, z0, z1, belt, y=0.0, panes=(2, 2), sides=(), doors=(), mat="body", roof="roofgrey", over=.10, name="CABIN", low=None, seats=(), wipers=True, node="body"):
    """A house of glass to work in: ``x0`` … ``x1`` at its floor ``z0``, at the roof ``back`` / ``front`` metres further in; half ``w`` wide round ``y``; panes from ``belt`` up: how many behind and
    in front, ``sides`` = [(x from, x to)] on both sides, ``doors`` = [(side, x from, x to)] with a pane of their own. ``low`` = where the front panes begin when they reach further down."""
    v, r = s.v, .04
    xa = lambda z: x0 + back * (z - z0) / (z1 - z0)                                                                   # noqa: E731
    xb = lambda z: x1 - front * (z - z0) / (z1 - z0)                                                                  # noqa: E731
    side = [(x0, z0), (x1, z0), (xb(z1), z1), (xa(z1), z1)]
    sec = rounded([(y - w, z0), (y + w, z0), (y + w, z1), (y - w, z1)], [0, 0, r, r], v.pick(4, 2, 1))
    whole = prism(cross(side), SIDE, y - w - 1, y + w + 1) ^ prism(cross(sec), FRONT, x0 - 1, x1 + 1)
    top, m = z1 - .13, v.pick(5, 2, 1)
    cuts, ps = [], []
    for k, n in ((1, panes[1]), (-1, panes[0])):
        if not n:
            continue
        lo = low if low is not None and k > 0 else belt
        X = xb if k > 0 else xa
        a, b = np.array([X(lo), y, lo]), np.array([X(z1), y, z1])
        F, at = M.plane(a, (0, k, 0), b - a)
        e1 = (top - lo) / F[2, 1]
        g = (2 * w - .14) / n
        for i in range(n):
            u = -w + .07 + i * g
            o = rounded([(u + .03, .03), (u + g - .03, .03), (u + g - .03, e1), (u + .03, e1)], .05, m)
            cuts.append(prism(cross(o), F, -.3, .3).translate(at.tolist()))
            ps.append((o, F, at, u + g / 2, e1, k))
    walls = []
    for q, a, b in [(q, a, b) for q in (1, -1) for a, b in sides] + list(doors):
        d = (q, a, b) in doors
        o = np.asarray(rounded([(a, belt - (.35 if d else 0)), (b, belt - (.35 if d else 0)), (min(b, xb(top) - .07) if not d else b, top), (max(a, xa(top) + .07) if not d else a, top)], .05, m))
        cuts.append(prism(cross(o), SIDE, *((y, y + w + 1) if q > 0 else (y - w - 1, y))))
        walls.append((q, o, d, a, b))
    if v.near:
        inner = prism(cross(side).offset(-.05, M.m3.JoinType.Miter, 2.0), SIDE, y - w + .05, y + w - .05)
        s.put(solid(name + " SHELL", mat, M.m3.Manifold.batch_boolean([whole, inner, *cuts], M.m3.OpType.Subtract), 30, node))
        i2 = prism(cross(side).offset(-.058, M.m3.JoinType.Miter, 2.0), SIDE, y - w + .058, y + w - .058)
        i1 = prism(cross(side).offset(-.049, M.m3.JoinType.Miter, 2.0), SIDE, y - w + .049, y + w - .049)
        s.put(solid(name + " LINING", "panel_grey", M.m3.Manifold.batch_boolean([i1, i2, *cuts], M.m3.OpType.Subtract), 30, node))
    else:
        s.put(solid(name + " SHELL", mat, whole, 30, node))
    for o, F, at, u, e1, k in ps:
        if v.near:
            s.put(M.pane_in(name, o, (F, at + F[:, 2] * .001), band=.022, rubber=.014, node=node))
            if wipers:
                P = lambda a, b, out: at + F[:, 0] * a + F[:, 1] * b + F[:, 2] * out                                  # noqa: B023,E731
                s.put(tube("WIPER ARM", "blackpaint", [P(u, .0, .03), P(u + .03, .25, .05), P(u + .06, .45, .028)], .007, v.pick(7, 5, 3), spline=v.pick(3, 0, 0)), tube("WIPER BLADE", "black", [P(u + .02, .20, .024), P(u + .10, .72, .024)], .009, v.pick(6, 4, 3)))
        else:
            s.put(M.laid(M.slab(name + " GLASS", "gloss", o, M.FLAT, -.02, .004, 0), (F, at)))
    for q, o, d, a, b in walls:
        where = M.plane((0, y + q * w, 0), (-q, 0, 0), (0, 0, 1))
        flat = np.asarray(o) * [-q, 1]
        s.put(M.pane_in(name + " SIDE", flat, where, band=.022, rubber=.014, node=node) if v.near else M.laid(M.slab(name + " GLASS", "gloss", flat, M.FLAT, -.02, .003, 0), where))
        if d and v.near:
            j = rect(a - .09, z0 + .05, b + .09, top + .06, .03, 3)
            s.put(M.slab("CABIN DOOR JOINT", "dark", M.grown(j, .007), SIDE, *sorted((y + q * (w - .001), y + q * (w + .0008))), 0, holes=[M.grown(j, -.004)]))
            x = b + .045
            s.put(tube("DOOR HANDLE", "blackpaint", [(x, y + q * w, belt - .25), (x, y + q * (w + .05), belt - .25), (x, y + q * (w + .05), belt - .10), (x, y + q * w, belt - .10)], .009, v.pick(8, 5, 3), spline=2))
    o = rect(xa(z1) - over * .6, y - w - over * .5, xb(z1) + over, y + w + over * .5, .08, v.pick(5, 2, 1))
    s.put(M.slab(name + " ROOF", roof, o, TOP, z1 - .012, z1 + .055, v.pick(.018, 0, 0)))
    if v.near:
        s.box(name + " FLOOR", "interior", (x0 + .06, x1 - .06), (y - w + .06, y + w - .06), (z0 + .02, z0 + .05), 0, 0)
        for x, yy, k in seats:
            s.seat(x, yy, z0 + .05, k)
            s.put(tube("DESK LEVER", "black", [(x + k * .22, yy + .27, z0 + .78), (x + k * .24, yy + .27, z0 + .95)], .011, 6), tube("DESK LEVER", "black", [(x + k * .22, yy - .27, z0 + .78), (x + k * .24, yy - .27, z0 + .95)], .011, 6),
                  rbox("DESK SCREEN", "gloss", (.03, .28, .20), (x + k * .62, yy + .30, belt + .12), .006, 1))
    return xa, xb


def cable_chain(s, pts, wide=.12, high=.07, node="body", mat="plastic", step=.075):
    """A drag chain along a line of points (x, y, z): links with their ribs."""
    P = M.through(np.asarray(pts, float), .02)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    if not s.v.close:
        s.put(tube("CABLE CHAIN", mat, P[::4], high / 2, 5, node))
        return
    n = max(2, int(d[-1] / step))
    out = []
    for i in range(n):
        a, b = ([np.interp(q, d, P[:, k]) for k in range(3)] for q in (i * d[-1] / n, (i + .94) * d[-1] / n))
        a, b = np.array(a), np.array(b)
        t = M.unit(*(b - a))
        y = np.array([0, 1.0, 0]) if abs(t[1]) < .9 else np.array([1.0, 0, 0])
        R = np.stack([t, y, np.cross(t, y)], 1)
        L = np.linalg.norm(b - a)
        out.append(rbox("CABLE CHAIN", mat, (L, wide, high * (1 if i % 2 else .9)), (0, 0, 0), .006, 1).moved(R, (a + b) / 2, node=node))
    s.put(out)


__all__ = ["FRONT", "cabin", "front_grille", "RAIL_Y", "SIDE", "TOP", "Part", "Works", "at_side", "cable_chain", "circle", "cross", "rect", "rounded", "side_o", "turned_by"]
