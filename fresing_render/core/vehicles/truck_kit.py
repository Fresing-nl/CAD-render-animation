"""What the truck designs share (task 0836c1; no Blender): a cab from a few curves, windows one looks through, steps, lamps, mirrors, the
inside, and the chassis with any axles. What makes a truck look like itself – proportions, windows, face, lamps – stands in its design.

``CabShape`` = the smooth skin's curves; ``Truck`` = one truck while it is made: each method adds one thing and ``done`` gives the model.
Metres; x forward from the front axle, y left, z up from the road. Outlines on the front are (y, z), on the side (x, z).
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field, replace

import numpy as np
from mathutils import Vector

from .kit import *  # noqa: F401,F403
from .kit import LEVEL, Part, Skin
from .parts import *  # noqa: F401,F403
from .parts import Lamp
from .wheels import fender_liner, nut, ring_of, tyre


def curve(table):
    """[(at, value), …] -> a function between them."""
    a, b = np.array(table, float).T
    return lambda q: float(np.interp(q, a, b))


@dataclass
class CabShape:
    """The curves of a cab's skin. Tables of points: ``front`` (z, x of the nose in the middle), ``bow`` (z, how far the corners stand back),
    ``plan`` (x, half width), ``tuck`` (z, share of it), ``roof`` (x, z), ``lean`` (z, how far the back wall stands forward)."""
    back: float
    front: list
    bow: list
    plan: list
    tuck: list
    roof: list
    rows: list                              # heights of the cage below the roof, from the lower edge to the belt line
    lean: list = field(default_factory=lambda: [(0, 0), (5, 0)])
    rc: float = .14                         # how tight: the upright front corners, back edges, the roof's edges, its sides
    rb: float = .06
    rt: float = .16
    ry: float = .10
    crown: float = .06
    power: float = 2.4                      # the nose across: 2 = round, 4 = flat with round corners
    mids: tuple = (-.10, .40)               # cage stations between back and front
    gap: float = .20

    def cage(self):
        front, bow, plan, tuck, roof, lean = (curve(t) for t in (self.front, self.bow, self.plan, self.tuck, self.roof, self.lean))
        half = max(b for _a, b in self.plan)
        yf = [0.0, .40, .74, 1 - self.ry / half, 1.0]
        J = [-f for f in yf[::-1]][:-1] + yf
        nr = len(self.rows)
        ni, nj, nk = 5 + len(self.mids), len(J), nr + 4

        def x_at(i, z):
            c = front(z) - bow(z)
            if i == 0 or i == 1:
                return self.back + lean(z) + self.rb * i
            return {ni - 1: c, ni - 2: c - self.rc, ni - 3: c - self.rc - self.gap}.get(i) if i >= ni - 3 else self.mids[i - 2]

        def pos(i, j, k):
            f = J[j]
            a, z = abs(f), self.rows[min(k, nr - 1)]
            x = x_at(i, z)
            for _ in range(5):
                zt = roof(x)
                if k >= nr:
                    b, t = self.rows[-1], zt - self.rt
                    z = (b + (t - b) * .40, b + (t - b) * .75, t, zt)[k - nr]
                x = x_at(i, z)
            y = f * plan(x) * tuck(z)
            if i == ni - 1:
                x = front(z) - bow(z) * a ** self.power
            if k == nk - 1:
                z += self.crown * (1 - a ** 2.4)
            return x, y, z
        V, F, _ = box_cage(ni, nj, nk, pos)
        return V, F


def pressed(rects, depth=.008, soft=.035, least=.9):
    """Fields pressed into the cab's sides: ``rects`` = [(x0, z0, x1, z1, corner)] -> (height function, scores)."""
    def height(P):
        side = np.abs(P[:, 1]) > least
        h = np.zeros(len(P))
        for x0, z0, x1, z1, r in rects:
            h -= np.where(side, depth * smoothstep(-rect_sd(P[:, 0], P[:, 2], x0, z0, x1, z1, r) / soft), 0)
        return h
    scores = [cutter(rect(x0, z0, x1, z1, r, 5), SIDE, a, b)(off) for x0, z0, x1, z1, r in rects for off in (0, -.4 * soft, -soft) for a, b in ((least, 1.4), (-1.4, -least))]
    return height, scores


class Both:
    """Two or more skins as one, for the far shape."""
    def __init__(self, skins):
        self.skins = skins
        s = skins[0].solid
        for q in skins[1:]:
            s = s + q.solid
        self.solid = s.as_original()

    def normals(self, P):
        P = np.asarray(P, float)
        d = np.array([[s.bvh.find_nearest(p)[3] for p in P.tolist()] for s in self.skins])
        N = np.array([s.normals(P) for s in self.skins])
        return N[d.argmin(0), np.arange(len(P))]


def arc(cx, cz, r, a0, a1, n=26):
    a = np.radians(np.linspace(a0, a1, n))
    return [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in a]


class Truck:
    def __init__(self, sp, level, split, shape: CabShape, az=.496, tyre_r=.507, tyre_w=.315, rim=.2858, height=None, scores=(), open_doors=(), keep=.6):
        self.sp, self.near, self.split, self.shape = sp, level == "near", split, shape
        near = self.near
        V, F = shape.cage()
        self.S = Skin(V, F, solid=3 if near else 2, master=4, tol=.003 if near else .012, height=height if near else None, scores=scores if near else (), keep=keep if near else .30, lips=near)
        self.S.doors, self.S.door = bool(open_doors) or split, None
        self.out, self.m = self.S.parts, Model(self.S.parts, self.S)
        self.open = () if split else tuple(open_doors)
        self.az, self.tr, self.tw, self.rim = az, tyre_r, tyre_w, rim
        self.nose, self.half = max(b for _a, b in shape.front), max(b for _a, b in shape.plan)
        self.holes = []           # where one looks through the inner shell
        self.axles, self.doors = [], {}

    # ------------------------------------------------------------------ outlines through the skin
    def f(self, outline, deep=.85):
        return cutter(np.asarray(outline), FRONT, self.nose - deep, self.nose + .3)

    def f2(self, outline, deep=.85):
        one = self.f(outline, deep)
        return lambda off=0.0: one(off) + one(off).mirror([0, 1, 0])

    def s2(self, outline, side=0):
        o = np.asarray(outline)
        if side:
            return cutter(o, SIDE, *((.62, 1.5) if side > 0 else (-1.5, -.62)))
        return both(o, SIDE, .62, 1.5)

    def panel(self, name, cut, mat="body", gap=.006, r=.0025, depth=.018, lift=0.0, **kw):
        return self.S.cut(name, cut, mat, gap=gap, r=r, depth=depth, lift=lift, **kw)

    def pane(self, name, outline, look="side", band=.045, side=0, mat="pane"):
        """A window: clear glass with a black printed edge, flush in its seal; one sees the inside through it."""
        cut = self.f if look == "front" else (lambda o: self.s2(o, side))
        inner = inset_loop(outline, band)
        self.S.cut(name, cut(inner), mat, gap=0, lip=False, lift=-.004)
        self.S.cut(name + " EDGE", cut(outline), "frit", gap=.007, r=.0016, depth=.007, lift=-.004)
        self.holes.append(cut(inset_loop(outline, band * .7))())

    def arch(self, r, zb, back, trim=.06, points=None, mat="black", lift=.006):
        """The wheel opening and everything below the floor line behind it; ``points`` = an angular one's corners instead of the round."""
        def line(q):
            if points is not None:
                return [tuple(p) for p in (points if q == 0 else points + np.array([[q * .9, 0]] * 2 + [[q * .5, q]] + [[0, q]] * (len(points) - 3)))]
            rr, z = r + q, zb + q
            end = 180 - math.degrees(math.asin(min(1.0, (z - self.az) / rr))) if z < self.az + rr else 90
            return [(rr, 0.0)] + arc(0, self.az, rr, 0, end, 30) + [(back - .3, z)]
        gone = np.array(line(0) + [(back - .3, 0.0)])
        self.S.cut("ARCH", cutter(gone, SIDE, -1.5, 1.5), "body", gap=0, keep=False, lip=False)
        self.gone = cutter(gone + [0, .03], SIDE, -1.5, 1.5)
        if trim:
            self.S.cut("ARCH TRIM", both(np.array(line(trim) + [(back - .3, 0.0)]), SIDE, .62, 1.5), mat, gap=.003, r=.004, depth=.03, lift=lift)
        self.arch_r = r

    def door(self, outline, hinge_x, hinge_y, degrees=62, mat="body"):
        self.S.door = np.asarray(outline)
        x0 = min(p[0] for p in outline) - .02
        names = ("CAB DOOR", "DOOR GLASS", "DOOR HANDLE", "HANDLE POCKET", "MIRROR", "DOOR LINING", "KERB WINDOW", "DOOR HINGE")
        self.doors = {"door_fl": Door((hinge_x, hinge_y, 0), "z", -degrees), "door_fr": Door((hinge_x, -hinge_y, 0), "z", degrees)}
        self.with_ = {"door_fl": (names, 1, (x0, 3)), "door_fr": (names, -1, (x0, 3))}
        self.panel("CAB DOOR", self.s2(outline), mat)

    def opening(self, name, outline, depth=.09, mat="dark", pair=False, back=.985, deep=.85):
        """A hole in the front with a dark back."""
        self.S.cut(name, (self.f2 if pair else self.f)(outline, deep), "gloss", gap=.005, keep=False)
        p = lamp_well(self.S, name, outline, 1, depth, mat, inset=0, back=back)
        self.holes.append((self.f2 if pair else self.f)(outline, .45)(.02))
        self.out += [p, p.mirrored()] if pair else [p]

    def across(self, name, mat, outline, zs, section, back=.010, n=11, pair=False):
        """Bars across an opening, following the front; each as long as the opening is there."""
        if LEVEL[0] == "light":
            n, zs = 5, list(zs)[::2]
        o = np.asarray(outline)
        for z in zs:
            ys = _span(o, z)
            if ys is None:
                continue
            P, N = front_line(self.S, [(y, z) for y in np.linspace(*ys, n)])
            p = bar(name, mat, P - N * back, section, N)
            self.out += [p, p.mirrored()] if pair else [p]

    def upright(self, name, mat, outline, ys, section, back=.010, n=4, pair=False):
        """Bars up and down in an opening."""
        if LEVEL[0] == "light":
            n, ys = 2, list(ys)[::3]
        o = np.asarray(outline)[:, ::-1]
        for y in ys:
            zs = _span(o, y)
            if zs is None:
                continue
            P, N = front_line(self.S, [(y, z) for z in np.linspace(*zs, n)])
            p = bar(name, mat, P - N * back, section, N)
            self.out += [p, p.mirrored()] if pair else [p]

    def rim_of(self, name, mat, outline, section, n=84, pair=False):
        """A frame along the edge of an opening."""
        P, N = front_line(self.S, resample(inset_loop(outline, -.001), n if self.near else 24))
        p = bar(name, mat, P, section, N, closed=True)
        self.out += [p, p.mirrored()] if pair else [p]

    def strip(self, name, mat, yz, section, lift=0.0, pair=False):
        """A moulding laid on the front along a line."""
        P, N = front_line(self.S, yz if self.near else yz[::2] if len(yz) > 5 else yz)
        p = bar(name, mat, P + N * lift, section, N)
        self.out += [p, p.mirrored()] if pair else [p]
        return p

    # ------------------------------------------------------------------ lamps
    def headlamps(self, outline, bowls, lines=(), depth=.12, bezel="bezel", cover="clear", deep=.85, name="HEAD LAMP", tilt=(0, 0, 0)):
        """A lamp unit on both sides: a clear cover, its well, what stands in it. ``bowls`` = (name, kind, y, z, radius, lens?, depth behind the
        cover), ``lines`` = (name, kind, [(y, z) …], radius, behind)."""
        S = self.S
        S.cut(name + " COVER", self.f2(outline, deep), cover, gap=.006, r=.002, depth=.010) if cover else S.cut(name, self.f2(outline, deep), "gloss", gap=.005, keep=False)
        L, lamps = [lamp_well(S, name, outline, 1, depth, bezel, tilt=tilt)], []
        self.holes.append(self.f2(outline, .45)(.02))
        for nm, kind, y, z, r, lens, behind in bowls:
            P, _N = front_line(S, [(y, z)])
            c = P[0] - [behind, 0, 0]
            L += bowl("INDICATOR" if kind == "indicator" else name, nm, c, r, .75 * r, 1, lens)
            lamps.append(round_lamp(nm, kind, c, r, function="left" if kind == "indicator" else ""))
        for nm, kind, yz, r, behind in lines:
            role = "source" if self.near else "face"
            g = tagged(light_bar(S, "DAY LIGHT", yz if self.near else yz[::2] if len(yz) > 3 else yz, r if self.near else max(r, .012), behind if self.near else .006,
                                 "lens_amber" if kind == "indicator" else "white_lamp"), nm, role)
            L.append(g)
            lamps.append(lamp_over(nm, kind, [g], function="left" if kind == "indicator" else ""))
        self.pair(L, lamps)

    def lines(self, lines):
        """Lines of light lying on the front itself: (name, kind, [(y, z) …], radius, how deep behind the skin)."""
        L, lamps = [], []
        for nm, kind, yz, r, behind in lines:
            g = tagged(light_bar(self.S, "DAY LIGHT", yz if self.near else yz[::3] if len(yz) > 6 else yz[::len(yz) - 1], r, behind, "lens_amber" if kind == "indicator" else "white_lamp"), nm, "face")
            L.append(g)
            lamps.append(lamp_over(nm, kind, [g], function="left" if kind == "indicator" else ""))
        self.pair(L, lamps)

    def pair(self, parts, lamps=()):
        a, b = both_sides(list(parts), list(lamps))
        self.out += a
        self.m.lamps += b

    def marker(self, x, z, name="side_1.L", kind="side_marker", fn="", size=(.12, .035, .018)):
        P, N = side_line(self.S, [(x, z)])
        p = tagged(dress(self.S, "SIDE MARKER", "reflex_amber", P[0] + N[0] * .008, N[0], size, .006), name, "face")
        self.pair([p], [lamp_over(name, kind, [p], (0, 1, 0), function=fn)])

    def roof_marker(self, x, y):
        P, _N = on_line(self.S, [(x, y, 6)], (0, 0, -1), 0)
        k = sum(q.kind == "outline_front" for q in self.m.lamps) // 2 + 1
        p, q = lamp_box("MARKER LAMP", f"outline_front_{k}.L", "outline_front", (.05, .13, .03), P[0] + [0, 0, .012], (1, 0, 0), .012, "lens_white")
        self.pair([p], [q])

    def beacons(self, x, y, on=None):
        """Two flashing beacons on short stems; ``on`` = the height of what they stand on, else the roof."""
        P, _N = on_line(self.S, [(x, y, 6)], (0, 0, -1), 0)
        at = P[0] if on is None else np.array([x, y, on])
        parts = [revolve("BEACON", "black", [(0, 0), (.075, 0), (.075, .035), (0, .035)][::-1], 20, "z").moved(t=at),
                 tagged(revolve("BEACON", "lens_amber", [(0, .15), (.05, .145), (.066, .12), (.07, .035)], 20, "z").moved(t=at), "beacon.L", "lens" if self.near else "face")]
        if self.near:
            parts.append(tagged(revolve("BEACON", "white_lamp", [(0, .11), (.022, .11), (.022, .04)], 10, "z").moved(t=at), "beacon.L", "source"))
        self.pair(parts, [Lamp("beacon.L", "beacon", tuple((at + [0, 0, .09]).tolist()), (1.0, 0.0, 0.0), .14, .12)])

    # ------------------------------------------------------------------ on the front and the sides
    def badge(self, z, h=.16):
        P, N = front_line(self.S, [(0, z)])
        self.out += fr_badge(P[0], N[0], h, self.near)

    def plate(self, z, out=.006):
        P, N = front_line(self.S, [(0, z)])
        self.out += number_plate(P[0] + N[0] * out, N[0])

    def visor(self, z, half, mat="smoke", reach=.145, drop=.075, feet=(.32, .88), sag=.035, off=.055):
        """A sun visor on feet, in one even curve."""
        ys = np.linspace(-half, half, 21 if self.near else 7)
        P, _N = front_line(self.S, [(v, z - sag * (v / half) ** 2) for v in ys])
        fx = np.polyval(np.polyfit(ys ** 2, P[:, 0], 2), ys ** 2)
        P = np.stack([fx, ys, P[:, 2]], 1)
        a = P + [off, 0, off * .4]
        b = a + [reach, 0, -drop]
        d = np.array([0, 0, -.006])
        V, k, i = np.concatenate([a, b, a + d, b + d]), len(P), np.arange(len(P) - 1)
        quad = lambda p, q: [np.stack([p + i, q + i, q + i + 1], 1), np.stack([p + i, q + i + 1, p + i + 1], 1)]                       # noqa: E731
        T = quad(0, k) + [t[:, ::-1] for t in quad(2 * k, 3 * k)] + quad(k, 3 * k) + [t[:, ::-1] for t in quad(0, 2 * k)]
        self.out.append(part("SUN VISOR", mat, V, np.concatenate(T), 40))
        for v in [s * q for q in feet for s in (1, -1)]:
            Q, _N = front_line(self.S, [(v, z - .01)])
            self.out.append(tube("VISOR FOOT", "black", [Q[0] - [.02, 0, 0], Q[0] + [off + .02, 0, .012]], .012, 6))

    def wipers(self, z, feet, length=.62, rise=.16):
        """Wipers at rest along the lower edge of the screen."""
        if self.near:
            for y in feet:
                self.out += wiper(self.S, (y, z), (y - length * .5, z + rise), ((y - .02, z + rise * .92), (y - length, z + rise * .85)))

    def handle(self, x, z, mat="black", w=.20):
        P, N = side_line(self.S, [(x, z), (x - w * .36, z), (x + w * .36, z)])
        sec = [(-.008, -.017), (.006, -.017), (.010, 0), (.006, .017), (-.008, .017)]
        self.pair([bar("DOOR HANDLE", mat, [P[1] + N[1] * .004, P[1] + N[1] * .014 + [.02, 0, 0], P[0] + N[0] * .018, P[2] + N[2] * .014 - [.02, 0, 0], P[2] + N[2] * .004], sec, N[0]),
                   dress(self.S, "HANDLE POCKET", "gloss", P[0] - N[0] * .002, N[0], (w * .9, .062, .006), .003)])

    def rail(self, x, z0, z1, mat="black", r=.014, off=.05, x1=None):
        P, N = side_line(self.S, [(x, z0), (x if x1 is None else x1, z1)])
        self.pair([tube("GRAB RAIL", mat, [P[0], P[0] + N[0] * off, P[1] + N[1] * off, P[1]], r, 8)])

    def steps(self, outline, treads, inner=.86, mat="black", tread="black", x=None, w=None, y=1.055, deep=.30):
        """The way in: a dark well cut into the side and its treads (heights)."""
        o = np.asarray(outline)
        self.panel("STEP WELL", self.s2(o), mat, gap=0, r=.006, depth=.03, keep=False)
        self.holes.append(self.s2(o)(.01))
        side = [plate("STEP WELL", "dark", inset_loop(o, -.004), SIDE, inner, inner + .02)]
        side.append(solid("STEP WELL", "black", prism(cross(inset_loop(o, -.004)) - cross(inset_loop(o, .002)), SIDE, inner + .01, 1.5) ^ self.S.solid, 40))
        for z in treads:
            side += self.tread(z, o, x, w, y, deep, tread)
        self.pair(side)

    def tread(self, z, o, x, w, y, deep, mat):
        got = _span(np.asarray(o), z + .02) if x is None else (x - w / 2, x + w / 2)
        got = got or (o[:, 0].min(), o[:, 0].max())
        cx, L = (got[0] + got[1]) / 2, got[1] - got[0] - .01
        p = [rbox("STEP", mat, (L, deep, .035), (cx, y, z), .010, 1)]
        if self.near:
            p += [rbox("STEP GRIP", "alu", (L - .05, .012, .006), (cx, y + deep / 2 - .10 + q * .035, z + .019), 0, 0) for q in range(3)]
        return p

    def mirrors(self, at, heads, mat="body", arms=((.16, -.18), (-.19, -.18)), r=.016, root=None):
        """Mirrors on arms: ``at`` = the arm's upright outside the door; ``heads`` = [(height, width, depth, z from ``at``)]; ``arms`` = the heights
        where a bar goes to the cab, with how far inwards."""
        at = np.asarray(at, float)
        parts = [p.moved(t=at + [0, 0, z]) for h, w, d, z in heads for p in mirror(h, w, d, mat, self.near)]
        top, low = max(z + h / 2 for h, _w, _d, z in heads), min(z - h / 2 for h, _w, _d, z in heads)
        parts.append(tube("MIRROR ARM", "black", [at + [.02, -.005, low - .01], at + [.02, -.005, top + .01]], r, 8))
        for z, _in in arms:
            x = at[0] + (-.05 if root is None else root)
            hit = self.S.on((x, 3.0, at[2] + z), (0, -1, 0))
            dy = (hit[0][1] if hit is not None else at[1] + _in) - at[1] - .01
            parts.append(tube("MIRROR ARM", "black", [at + [.02, .03, z], at + [.01, -.05, z], at + [-.05 if root is None else root, dy, z]], r, 8))
        self.pair(parts)

    def camera_wing(self, x, z, length=.30):
        """A camera in place of a mirror: a slim wing over the door. The class of the camera counts as the vehicle's mirror for its width."""
        P, N = side_line(self.S, [(x, z)])
        c = P[0]
        sec = [(-.012, -.055), (.012, -.05), (.020, 0), (.012, .055), (-.012, .06), (-.018, 0)]
        self.pair([bar("MIRROR ARM", "gloss", [c - N[0] * .02, c + [0, length * .5, .012], c + [0, length, .010]], sec, [0, 0, 1.0]),
                   rbox("MIRROR", "body", (.15, .06, .075), c + [0, length, .008], .025, 2), rbox("MIRROR GLASS", "gloss", (.01, .04, .045), c + [-.075, length, .008], .004, 1)])

    # ------------------------------------------------------------------ inside
    def within_skin(self, p, off=.055):
        """A part's points kept behind the skin."""
        for i, v in enumerate(p.V.tolist()):
            co, no, _t, _d = self.S.bvh.find_nearest(v)
            out = (Vector(v) - co).dot(no) + off
            if out > 0:
                p.V[i] = np.array(v) - np.array(no) * out
        return p

    def inside(self, floor, sill, dash=.92, bunk=False, seats=(.22, .62), curtain=False, low=None, wheel=.66, bow=.12, split_z=None):
        """What one sees through the windows by day: light above the belt line, dark dashboard, seats, wheel, bunk."""
        S, out = self.S, self.out
        C = S.coarse(.012 if self.near else .05)
        M = C.solid
        for w in self.holes:
            M = M - w
        M = M - self.gone(0) - self.f(np.array([(-1.5, .1), (1.5, .1), (1.5, (low or sill) - .30), (-1.5, (low or sill) - .30)]), .42)()
        if S.doors:
            M, more = linings(C, M, {"door_fl": cutter(S.door, SIDE, .62, 1.5), "door_fr": cutter(S.door, SIDE, -1.5, -.62)}, .05)
            for p in more:
                p.mat = "trim"
            out += more
        big = m3_box(split_z or sill + .02)
        for q, mat in ((M - big, "trim"), (M ^ big, "headliner")):
            V, T = C.surface(q)
            if len(T):
                N = S.normals(V)
                out.append(Part("INNER SHELL", mat, V - N * .028, T, N))
        h, b = self.half, self.shape.back
        rear = b + .05
        xw = wheel
        out += [rbox("FLOOR", "interior", (dash - rear + .05, 2 * h - .14, .04), ((dash + rear) / 2 + .03, 0, floor), .005, 1),
                rbox("ENGINE TUNNEL", "interior", (dash - rear, .74, .22), ((dash + rear) / 2, 0, floor + .10), .04, 1)]
        ys = np.linspace(-(h - .10), h - .10, 13 if self.near else 5)
        path = np.stack([dash - bow * (ys / h) ** 2, ys, np.full(len(ys), sill)], 1)
        sec = [(-.24, -.01), (-.02, -.045), (.10, -.035), (.20, .02), (.225, .10), (.13, .27), (.10, .50), (-.24, .50)]
        out.append(self.within_skin(bar("DASHBOARD", "interior", path, sec, [-1.0, 0, 0], angle=30)))
        c, s = math.cos(-.95), math.sin(-.95)
        sy = seats[1]
        out += [rbox("INSTRUMENTS", "dark", (.22, .52, .12), (dash - .10, sy, sill + .08), .05, 2), rbox("INSTRUMENTS", "gloss", (.02, .30, .17), (dash - .235, .10, sill - .03), .008, 1)]
        for y in (sy, -sy):
            out += [p.moved(t=(seats[0], y, sill - .60)) for p in seat(w=.52)]
        out += [p.moved([[c, 0, s], [0, 1, 0], [-s, 0, c]], (xw, sy, sill + .03)) for p in steering(.225)]
        out.append(tube("STEERING COLUMN", "dark", [(xw + .01, sy, sill - .01), (dash - .06, sy, sill - .25)], .045, 8))
        self.m.steer = ((xw, sy, sill + .03), (-c, 0, -s))
        if bunk:
            out += [rbox("BUNK", "seat", (.58, 2 * h - .22, .16), (rear + .31, 0, sill - .06), .05, 2), rbox("BUNK BASE", "trim", (.58, 2 * h - .22, .46), (rear + .31, 0, sill - .36), .02, 1),
                    rbox("PILLOW", "headliner", (.40, .52, .13), (rear + .30, h - .45, sill + .07), .06, 2)]
        if curtain:
            for y in (h - .12, -h + .12):
                k = np.linspace(0, 1, 13)
                out.append(bar("CURTAIN", "seat", np.stack([-.10 - .30 * k, y + .018 * np.sin(k * 26) * np.sign(y) * -1, np.full(13, sill + .42)], 1), [(-.004, -.42), (.004, -.42), (.004, .42), (-.004, .42)], [0, 1.0, 0]))

    # ------------------------------------------------------------------ the chassis
    def frame(self, end, zf=1.04, front=1.0, members=(), deep=.27, y=.425, mat="chassis"):
        """Two rails (their upper edge at ``zf``) and cross members; ``end`` = the rear end."""
        self.end, self.zf = end, zf
        h, zm = deep / 2, zf - deep / 2
        C = [(-.0, -h), (.075, -h), (.075, -h + .008), (.008, -h + .008), (.008, h - .008), (.075, h - .008), (.075, h), (.0, h)]
        for s in (1, -1):
            self.out.append(bar("CHASSIS RAIL", mat, [(front, s * y, zm), (end + .04, s * y, zm)], [(-a, b) for a, b in C], [0, float(s), 0]))
        for x in (*members, end + .06):
            self.out.append(rbox("CROSS MEMBER", mat, (.10 if x < end + .1 else .03, 2 * y, .20), (x, 0, zm), .01, 1))
        self.out.append(rbox("ENGINE", "castiron", (1.5, .76, .60), (.05, 0, zf - .22), .08, 1))

    def axle(self, x, driven=True, twin=True, lift=0.0, guard="round", steered=False, wheel="steel", bags=True, prop=None, y=None):
        """A rear axle (or a second front one, ``steered``) with its springs, wheels and mudguards."""
        out, z, r = self.out, self.az + lift, self.tr
        n0 = len(out)
        out.append(tube("REAR AXLE", "castiron", [(x, -.78, z), (x, .78, z)], .085 if driven else .06, 14))
        if driven:
            out.append(revolve("DIFFERENTIAL", "castiron", [(0, -.17), (.10, -.16), (.19, -.05), (.20, .05), (.12, .17), (0, .19)], 20).moved(t=(x, 0, z + .01)))
            out.append(tube("DRIVE SHAFT", "chassis", [(-.6 if prop is None else prop, 0, self.zf - .26), (x + .22, 0, z + .03)], .055, 12))
        for s in (1, -1):
            if bags:
                for d in (-.42, .42):
                    q = self.zf - .38 - z
                    out.append(revolve("AIR SPRING", "rubber", [(0, .13), (.11, .13), (.135, .09), (.125, .03), (.14, -.03), (.115, -.08), (.08, -.09), (.08, -.12), (0, -.12)], 20, "z").moved(t=(x + d, s * .52, z + q + .06)))
            out.append(bar("SPRING BEAM", "chassis", [(x + d, s * .50, z + .02 + (.10 * (abs(d) / .5) ** 2 if not bags else -.05 * abs(d) / .5)) for d in np.linspace(-.55, .55, 7)],
                           [(-.025, -.05), (.025, -.05), (.025, .05), (-.025, .05)], [0, 0, 1.0]))
            if driven:
                out.append(tube("SHOCK", "chassis", [(x + .18, s * .60, self.zf - .1), (x + .24, s * .62, z - .07)], .035, 10))
        self.wheels_at(x, wheel, twin, steered, driven, lift)
        if guard:
            self.guard(x, guard, lift, twin)
        return out[n0:]

    def guard(self, x, style="round", lift=0.0, twin=True, y=None, over=None):
        """Mudguards: ``round`` = plastic, in three pieces; ``steel`` = one thin rolled sheet; ``flat`` = a low cover with edges (site)."""
        r, out, w = self.tr + .095, self.out, .325 if twin else .20
        y = y or (.925 if twin else 1.05)
        az = self.az + lift
        for s in (1, -1):
            spans = {"round": ((8, 58), (62, 118), (122, 176)), "steel": ((14, 172),), "flat": ((38, 142),)}[style]
            for a0, a1 in spans:
                a = np.radians(np.linspace(a0, a1, (12 if len(spans) > 1 else 22) if self.near else 5))
                if style == "flat":
                    c = [(x + .60, az + r * .62), (x + .34, az + r + .02), (x - .34, az + r + .02), (x - .60, az + r * .62)]
                    path = np.array([(p, s * y, q) for p, q in c])
                    up = np.array([(.7, 0, .7), (.35, 0, .94), (-.35, 0, .94), (-.7, 0, .7)])
                else:
                    path = np.stack([x + r * np.cos(a), np.full(len(a), s * y), az + r * np.sin(a)], 1)
                    up = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
                if style == "steel":
                    sec = [(0, -w), (.010, -w + .012), (.010, w - .012), (0, w), (-.004, w - .012), (-.004, -w + .012)]
                else:
                    sec = [(0, -w), (.0, -w + .01), (.012, -w + .025), (.012, w - .025), (.0, w - .01), (0, w), (-.030, w), (-.030, w - .006), (-.006, w - .02), (.004, w - .03), (.004, -w + .03), (-.006, -w + .02), (-.030, -w + .006), (-.030, -w)]
                out.append(bar("MUDGUARD", "chassis" if style == "steel" else "black", path, sec, up, angle=30))
            out.append(tube("MUDGUARD ARM", "chassis", [(x - .05, s * .42, az + r - .07), (x - .05, s * (y + w * .55), az + r - .012)], .022, 8))

    def flap(self, x, y=.925, w=.62, h=.42, z=.42):
        for s in (1, -1):
            self.out.append(rbox("MUD FLAP", "black", (.012, w, h), (x, s * y, z), .004, 1))

    def wheels_at(self, x, style, twin=False, steered=False, driven=False, lift=0.0, y=None):
        """Wheels left and right; the first pair at x = 0 is ``wheel_fl`` / ``wheel_fr``, the next ``wheel_rl`` …, then ``wheel_l3`` …"""
        k = len(self.axles)
        name = {0: ("wheel_fl", "wheel_fr"), 1: ("wheel_rl", "wheel_rr")}.get(k, (f"wheel_l{k + 1}", f"wheel_r{k + 1}"))
        near, w, R, rim = self.near, self.tw, self.tr, self.rim
        lead = x == 0 or steered
        tb = tyre(R, w, rim + .016, (32 if k < 2 else 28) if near else 10, near, truck=True, block=.022 if style == "site" else .010)
        out = [tb] + truck_wheel(style, rim, w, near, dish=twin)
        y = y or (self.track if lead else 1.24 - w / 2)
        at = (x, y, self.az + lift)
        ps = [p.moved(t=at) for p in out]
        if twin and near:
            turn = np.diag([-1., -1., 1.])
            ps += [tyre(R, w, rim + .016, 24, False).moved(turn, (x, y - w - .03, at[2])), out[1].moved(turn, (x, y - w - .03, at[2]))]
        for p in ps:
            self.out += [p.moved(node=name[0]), p.mirrored(node=name[1])]
        self.axles.append(Axle(x, y - (w / 2 + .015 if twin else 0), R, 2 * w + .03 if twin else w, {"L": name[0], "R": name[1]}, steered=lead, driven=driven, twin=twin))

    def front_axle(self, style="steel", track=1.04):
        self.track = track
        az, s = self.az, track - .24
        self.out.append(tube("FRONT AXLE", "castiron", [(0, -s, az - .05), (0, -.55, az - .13), (0, .55, az - .13), (0, s, az - .05)], .06, 10))
        self.wheels_at(0.0, style, steered=True)

    def liner(self, r, y0, y1, a0=-5, a1=185, flap=True):
        for s in (1, -1):
            f = fender_liner(0, self.az, r, y0, y1, a0, a1, 28 if self.near else 10)
            self.out.append(f if s > 0 else f.mirrored())
            if flap:
                self.out.append(rbox("MUD FLAP", "black", (.012, .36, .46), (-r - .005, s * self.track, .44), .004, 1))

    def tank(self, side, x, length, style="alu", z=None, r=None, y=.86):
        """``alu`` = a soft-cornered box, ``round`` = a drum, ``steel`` = a painted box; with straps, cap, and a step on ``alu``."""
        out, z = self.out, self.zf - .36 if z is None else z
        if style == "round":
            r = r or .30
            out.append(revolve("FUEL TANK", "alu", [(0, -length / 2), (r - .03, -length / 2), (r, -length / 2 + .03), (r, length / 2 - .03), (r - .03, length / 2), (0, length / 2)], 36, "x").moved(t=(x, side * y, z)))
            for q in (-.30, .30):
                out.append(revolve("TANK STRAP", "chassis", [(r + .001, -.025), (r + .006, -.022), (r + .006, .022), (r + .001, .025)], 36, "x").moved(t=(x + q * length, side * y, z)))
            top, cy = z + r, y
        else:
            mat = "alu" if style == "alu" else "chassis"
            c = .13 if style == "alu" else .04
            out.append(rbox("FUEL TANK", mat, (length, .64, .62), (x, side * y, z), c, 3))
            for q in (-.32, .32):
                out.append(rbox("TANK STRAP", "steel" if style == "alu" else "black", (.045, .655, .635), (x + q * length, side * y, z), c + .005, 2))
            top, cy = z + .31, y + .16
        out.append(revolve("TANK CAP", "black", [(0, .035), (.048, .035), (.055, .028), (.055, -.03)], 20, "z").moved(t=(x + .22, side * cy, top)))

    def box(self, name, mat, side, x, length, z=None, h=.46, w=.60, y=.88, ribs=3):
        """A closed box on the frame (batteries, tools) with a ribbed or plain front and two catches."""
        z = self.zf - .34 if z is None else z
        self.out.append(rbox(name, mat, (length, w, h), (x, side * y, z), .03, 2))
        for q in range(ribs):
            self.out.append(rbox(name + " RIB", mat, (length - .06, .02, .05), (x, side * (y + w / 2 + .003), z - h * .26 + h * .26 * q), .01, 1))
        if not ribs:
            for q in (-.3, .3):
                self.out.append(rbox(name + " CATCH", "steel", (.05, .015, .09), (x + q * length, side * (y + w / 2 + .004), z + h * .30), .004, 1))

    def air_tanks(self, x0, x1, z=None, ys=(-.18, .18)):
        z = self.zf - .38 if z is None else z
        for y in ys:
            self.out.append(tube("AIR TANK", "chassis", [(x0, y, z), (x1, y, z)], .115, 16))

    def catwalk(self, x, length, w=1.55):
        self.out.append(rbox("CATWALK", "alu", (length, w, .025), (x, 0, self.zf + .015), .004, 1))
        if self.near:
            self.out += [rbox("CATWALK RIB", "alu", (length - .1, .012, .008), (x, y, self.zf + .030), 0, 0) for y in np.linspace(-w / 2 + .06, w / 2 - .06, 15)]

    def skirt(self, x0, x1, z0, z1, y=1.215, mat="body", cuts=(), wheel=None, foot=True):
        """Smooth panels along the side between the axles; ``cuts`` = the x of their joints, ``wheel`` = (x, z, r) to stay clear of."""
        xs = [x0, *cuts, x1]
        side = []
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            lo, hi = min(a, b) + .004, max(a, b) - .004
            o = cross(rect(lo, z0, hi, z1, .012, 2))
            for wx, wz, wr in wheel or ():
                o = o - cross(circle(wx, wz, wr, 48))
            P = np.asarray(max(o.to_polygons(), key=len))
            side.append(plate("SKIRT PANEL", mat, P, SIDE, y - .03, y, .008))
        if foot:
            side.append(rbox("SKIRT FOOT", "black", (abs(x1 - x0) - .02, .05, .07), ((x0 + x1) / 2, y - .03, z0 - .02), .015, 1))
        self.pair(side)

    def fifth(self, x):
        """The fifth wheel; its middle ``x``, its plate ``zf`` + 0.175 high."""
        z = self.zf + .175
        hor = [(-.42, -.46), (-.20, -.46), (.18, -.40), (.44, -.24), (.44, .24), (.18, .40), (-.20, .46), (-.42, .46), (-.55, .33), (-.52, .16), (-.30, .055), (-.02, .055), (.02, .0), (-.02, -.055), (-.30, -.055), (-.52, -.16), (-.55, -.33)]
        self.out.append(plate("FIFTH WHEEL", "grease", rounded(hor, .035, 4), TOP, z - .05, z, .008).moved(t=(x, 0, 0)))
        for s in (1, -1):
            self.out.append(rbox("FIFTH WHEEL STAND", "chassis", (.30, .12, .13), (x - .05, s * .37, z - .105), .02, 1))
        self.out.append(rbox("MOUNTING PLATE", "chassis", (.95, .98, .02), (x - .05, 0, self.zf + .01), .004, 1))

    def hoses(self, x, z, post=-1.40, n=11, colours=("red_hose", "yellow_hose", "black", "black")):
        """The curly hoses for a trailer, from the cab's back wall to a post on the frame."""
        if not self.near:
            return
        for y, mat in zip((-.26, -.12, .04, .18), colours):
            t = np.linspace(0, 1, 84)
            axis = np.stack([x + (post - x) * t, y + .04 * np.sin(3 * t), z - (z - self.zf - .36) * t - .28 * np.sin(math.pi * t)], 1)
            ang, w = 2 * math.pi * n * t, np.clip(np.minimum(t, 1 - t) / .06, 0, 1) * .036
            self.out.append(tube("AIR HOSE", mat, axis + np.stack([w * np.cos(ang) * .5, w * np.cos(ang + 1.57), w * np.sin(ang)], 1), .0065, 4))
        self.out.append(rbox("HOSE PANEL", "black", (.05, .62, .16), (x + .005, -.04, z), .015, 1))
        z0 = self.zf
        self.out.append(tube("HOSE POST", "chassis", [(post, -.36, z0), (post, -.36, z0 + .38), (post, .28, z0 + .38), (post, .28, z0)], .018, 8))

    def tail(self, z=.70, style="long", wide=1.05, plate_y=0.0):
        """The rear: a beam with its lamps (``long`` = flat units, ``round`` = single round lamps on a bar, ``grid`` = behind bars), plate, coupling."""
        E, L, lamps, out = self.end, [], [], self.out
        out.append(rbox("REAR BEAM", "chassis", (.06, 2 * wide, .14), (E, 0, z), .015, 1))
        four = ((.62, "stop.L", "stop", "lens_red", ""), (.725, "reverse.L", "reversing", "lens_white", ""), (.83, "tail.L", "tail", "lens_red", ""), (.95, "turn_rear.L", "indicator", "lens_amber", "left"))
        shift = wide - 1.05
        if style == "round":
            for y, nm, kind, mat, fn in four:
                y += shift
                p = tagged(facing(revolve("REAR LAMP", mat, [(0, .022), (.030, .018), (.044, .004), (.047, -.02)][::-1], 20, "x", 60), -1), nm, "face")
                c = (E - .052, y, z)
                L += [p.moved(np.diag([-1., -1., 1.]), c), revolve("REAR LAMP", "black", [(.050, .0), (.050, .05), (0, .05)], 20, "x", 40).moved(t=c)]
                lamps.append(replace(round_lamp(nm, kind, c, .047, -1, function=fn)))
        else:
            L.append(rbox("REAR LAMP", "black", (.09, .43, .15), (E - .04, .80 + shift, z), .025, 1))
            for y, nm, kind, mat, fn in four:
                p, q = lamp_box("REAR LAMP", nm, kind, (.03, .095, .115), (E - .078, y + shift, z), (-1, 0, 0), .010, mat, function=fn)
                L.append(p), lamps.append(q)
            if style == "grid" and self.near:
                for d in (-.05, 0, .05):
                    L.append(tube("LAMP GRID", "chassis", [(E - .05, .56 + shift, z + d), (E - .125, .58 + shift, z + d), (E - .125, 1.0 + shift, z + d), (E - .05, 1.02 + shift, z + d)], .006, 5))
        p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.012, .10, .05), (E - .036, .90 + shift, z - .115), (-1, 0, 0), .004)
        L.append(p), lamps.append(q)
        self.pair(L, lamps)
        p, q = lamp_box("REAR FOG LAMP", "rear_fog", "rear_fog", (.03, .11, .08), (E - .045, .46, z), (-1, 0, 0))
        out.append(p), self.m.lamps.append(q)
        out += number_plate(np.array([E - .035, plate_y, z]), np.array([-1.0, 0, 0]))
        out.append(rbox("PLATE LAMP", "black", (.05, .20, .03), (E - .055, plate_y, z + .075), .008, 1))
        if self.near:
            p, q = lamp_box("PLATE LAMP", "plate", "plate", (.014, .10, .006), (E - .06, plate_y, z + .058), (0, 0, -1), .002, "white_lamp")
            out.append(p), self.m.lamps.append(q)
        out.append(rbox("TOW COUPLING", "castiron", (.16, .20, .14), (E - .02, 0, z + .20), .03, 1))

    def exhaust_stack(self, x, y, z0, z1, r=.075, shield=True):
        self.out.append(tube("EXHAUST", "steel", [(x, y, z0), (x, y, z1 - .10), (x - .02, y, z1 - .02), (x - .10, y, z1)], [r * .8, r * .8, r * .8, r * .8], 14))
        if shield:
            self.out.append(tube("EXHAUST SHIELD", "chrome", [(x, y, z0 + .15), (x, y, z1 - .22)], r + .03, 20))

    def fairing(self, x0, x1, z0, z1, y=1.225, slope=.10, mat="body"):
        """Upright air deflectors behind the cab's corners."""
        o = rounded([(x0, z0), (x1 + slope, z0), (x1, z1), (x0, z1)], [.01, .06, .08, .01], 5)
        lean, tuck = curve(self.shape.lean), curve(self.shape.tuck)
        p = plate("SIDE FAIRING", mat, resample(o, 90) if self.near else o, SIDE, y - .028, y, .010)
        for i, z in enumerate(p.V[:, 2]):                                   # it follows the cab's side and back
            p.V[i, 0] += lean(z)
            p.V[i, 1] -= (tuck(2.0) - tuck(z)) * y
        self.pair([p, rbox("FAIRING STAY", "chassis", (x0 - x1, .03, .05), ((x0 + x1) / 2, y - .05, (z0 + z1) / 2), .008, 1)])

    def deflector(self, x0, x1, top, half=1.10, rise=.62, mat="body"):
        """An air deflector on the roof: a shell rising from its front edge ``x1`` to its rear ``x0``."""
        S, (ni, nj) = self.S, ((9, 13) if self.near else (4, 5))
        ys, k = np.linspace(-half, half, nj), np.linspace(0, 1, ni)
        z0 = float(np.mean([on_line(S, [((x0 + x1) / 2, 0, 6)], (0, 0, -1), 0)[0][0][2]]))
        P = np.array([[(x1 + (x0 - x1) * a - .10 * abs(y / half) ** 3 * (1 - a), y * (1 - .05 * a), z0 - .02 + rise * math.sin(a * math.pi / 2 * .9) * (1 - .14 * abs(y / half) ** 5)) for y in ys] for a in k])
        V = P.reshape(-1, 3)
        F = np.array([(i * nj + j, i * nj + j + 1, (i + 1) * nj + j + 1, (i + 1) * nj + j) for i in range(ni - 1) for j in range(nj - 1)])
        n = len(V)
        T = np.concatenate([tris(F), tris(F)[:, ::-1] + n])
        self.out.append(part("ROOF DEFLECTOR", mat, np.concatenate([V, V - [.02, 0, .02]]), T, 60))
        for s in (1, -1):
            e = P[:, -1 if s > 0 else 0]
            o = [(e[0][0], z0 - .03)] + [(q[0], q[2]) for q in e] + [(x0, z0 - .03)]
            self.out.append(plate("ROOF DEFLECTOR SIDE", mat, np.array(o), SIDE, *sorted((s * half * .955, s * (half * .955 - .02)))))

    def horns(self, x, ys, length=.42):
        for y in ys:
            P, _N = on_line(self.S, [(x, y, 6)], (0, 0, -1), 0)
            self.out += [revolve("AIR HORN", "chrome", [(0, -length / 2), (.016, -length / 2), (.018, .02), (.030, length * .32), (.062, length / 2), (.055, length / 2), (.0, length * .3)], 20, "x").moved(t=P[0] + [0, 0, .075]),
                         rbox("HORN FOOT", "chrome", (.05, .03, .07), P[0] + [-.05, 0, .03], .005, 1), rbox("HORN FOOT", "chrome", (.05, .03, .07), P[0] + [.08, 0, .03], .005, 1)]

    def more(self, V, F, nose, half, mat="body"):
        """A second skin (a bonnet, a wing) on the same truck: the same words cut it, its parts join the same model."""
        q = copy.copy(self)
        near = self.near
        q.S = Skin(V, F, solid=3 if near else 2, master=4, tol=.003 if near else .012, keep=.6 if near else .30, lips=near)
        q.S.parts, q.S.doors, q.S.door = self.out, False, None
        q.nose, q.half = nose, half
        return q

    # ------------------------------------------------------------------ the end
    def rest(self, name="CAB", mat="body"):
        self.S.rest(name, mat, r=.0025, depth=.022)

    def done(self, boxes=(), logo=(), skin=None):
        m, out = self.m, self.out
        if self.S.doors:
            out[:] = split_doors(out, self.with_)
            out[:] = opened(out, self.doors, {k: 1.0 for k in self.open})
        m.parts, m.doors, m.axles, m.boxes, m.logo = out, self.doors, self.axles, list(boxes), list(logo)
        m.skin = skin or m.skin
        return m


def m3_box(z):
    """Everything above a height."""
    from .kit import m3
    return m3.Manifold.cube([40, 10, 20], True).translate([0, 0, z + 10])


def _span(o, v):
    """The inside of an outline (u, v) at v: the outermost two crossings, or None."""
    a, b = o, np.roll(o, -1, 0)
    hit = (a[:, 1] - v) * (b[:, 1] - v) < 0
    if hit.sum() < 2:
        return None
    a, b = a[hit], b[hit]
    u = a[:, 0] + (b[:, 0] - a[:, 0]) * (v - a[:, 1]) / (b[:, 1] - a[:, 1])
    return float(u.min()), float(u.max())


def sym(right):
    """A closed outline from its right half (y >= 0, from the bottom to the top), mirrored to the left."""
    r = [tuple(p) for p in right]
    return r + [(-y, z) for y, z in r[::-1] if y > 1e-6]


# --------------------------------------------------------------------------------------------- wheels
def truck_wheel(style, rim, w, near=True, dish=False):
    """A truck's disc wheel, all sizes: ``steel`` (ten round holes), ``alloy`` (polished, oval holes), ``cover`` (a smooth lid), ``site``
    (dark steel, a large hub), ``old`` (large hand holes, a thick rim ring). ``dish`` = the deep side out (outer twin)."""
    b, k, n = w / 2 * .82, rim / .2858, 32 if near else 10
    mat = {"alloy": "alu", "site": "rim", "old": "rim", "cover": "rim"}.get(style, "rim")
    lip = [(rim + .016, b - .002), (rim + .006, b + .003), (rim - .010, b - .012), (rim - .026, b - .045), (rim - .040, b - .075), (rim - .040, -b)]
    if style == "old":
        lip = [(rim + .018, b - .004), (rim + .016, b + .010), (rim - .004, b + .012), (rim - .012, b - .004), (rim - .030, b - .030), (rim - .034, -b)]
    out = [revolve("RIM", mat, lip, n, angle=45)]
    r1, r2 = .190 * k, .105 * k
    if dish:
        d0, d1 = b - .085, b - .165
        face = [(rim - .034, d0), (rim - .055, d0 - .012), (rim - .085, d0 - .045), (r1, d1), (r2, d1), (r2, d1 - .012), (r1, d1 - .012), (rim - .092, d0 - .056), (rim - .060, d0 - .026), (rim - .040, d0 - .014)]
        out_ = .115 if style != "site" else .16
        hub = [(0, d1 + out_), (.060, d1 + out_ - .003), (.070, d1 + out_ - .011), (.074, d1 + .06), (.100, d1 + .045), (.108, d1 + .01), (.112, d1 - .01)]
        if style == "site":
            hub = [(0, d1 + out_), (.105, d1 + out_ - .004), (.118, d1 + out_ - .02), (.122, d1 + .01), (.13, d1 - .01)]
    else:
        d0, d1 = b - .085, b - .012
        face = [(rim - .034, d0), (rim - .050, d0 + .020), (rim - .080, d1 - .014), (r1, d1), (r2, d1), (r2, d1 - .012), (r1 - .003, d1 - .012), (rim - .086, d1 - .028), (rim - .058, d0 + .008), (rim - .040, d0 - .012)]
        hub = [(0, d1 + .052), (.055, d1 + .050), (.070, d1 + .040), (.078, d1 + .012), (.100, d1 + .006), (.110, d1 - .012)]
    if k < .9:
        hub = [(r * .86, q) for r, q in hub]
    if style == "cover" and not dish:
        lid = [(0, b + .026), (.05, b + .026), (rim * .62, b + .018), (rim - .022, b + .004), (rim - .014, b - .010)]
        p = revolve("WHEEL COVER", "alu", lid, n, angle=40)
        out.append(p)
        if near:
            for q in range(8):
                a = 2 * math.pi * q / 8
                c, s = math.cos(a), math.sin(a)
                slot = rbox("WHEEL COVER SLOT", "gloss", (rim * .46, .008, .022), (rim * .62, b + .0165, 0), .003, 1)
                out.append(slot.moved([[c, 0, -s], [0, 1, 0], [s, 0, c]]))
            out.append(revolve("WHEEL COVER CAP", "gloss", [(0, b + .034), (.045, b + .033), (.055, b + .022)], 20))
        return out
    f = revolve("RIM", mat, face, n, closed=True, angle=50)
    if near:
        M = manifold(f)
        rr = rim - .068 * (1 if k > .9 else .92)
        count = 6 if style == "old" else 10
        for q in range(count):
            a = 2 * math.pi * (q + .5) / count
            if style == "old":
                o = rounded([(rr - .030, -.045), (rr + .018, -.075), (rr + .018, .075), (rr - .030, .045)], .018, 2)
                c, s = math.cos(a), math.sin(a)
                o = o @ np.array([[c, s], [-s, c]])
            elif style == "alloy":
                o = np.stack([rr + .019 * np.cos(t := np.linspace(0, 2 * math.pi, 10, endpoint=False)), .031 * np.sin(t)], 1)
                c, s = math.cos(a), math.sin(a)
                o = o @ np.array([[c, s], [-s, c]])
            else:
                o = circle(rr * math.cos(a), rr * math.sin(a), .022 * k, 10)
            M = M - prism(cross(o), SIDE, -.3, .3)
        f = solid("RIM", mat, M, 40)
    out.append(f)
    out.append(revolve("HUB", {"old": "black", "site": "castiron"}.get(style, "castiron" if dish else mat), hub, 32 if near else 10))
    if near:
        out.append(ring_of(nut(.030, .026).moved(t=(0, d1, 0)), 10 if k > .7 else 8, .1675 * k, name="WHEEL NUTS"))
        out.append(revolve("BRAKE DRUM", "castiron", [(.10 * k, d1 - .05), (.20 * k, d1 - .05), (.205 * k, d1 - .055), (.205 * k, -b)], 24))
    else:
        out.append(revolve("WHEEL BACK", "dark", [(0, d1 - .05), (rim - .05, d1 - .05)], n))
    return out


# --------------------------------------------------------------------------------------------- the box, until 0836c2 makes the bodies
def box_body(t: Truck, x1, x0, top, z0, guard=(), w=2.55):
    """A dry-freight box: smooth walls in a metal frame, two rear doors with their lock bars, side guards (``guard`` = from, to), lamps, contour tape."""
    m, near = t.m, t.near
    out, n0 = t.out, len(t.out)
    L, cx = x1 - x0, (x0 + x1) / 2
    H, cz = top - z0, (top + z0) / 2
    g = 1 if not near else 2
    out.append(rbox("BOX WALL", "body", (L - .06, w - .02, H - .06), (cx, 0, cz), .012, g))
    f = .075
    for s in (1, -1):
        for z in (z0 + f / 2, top - f / 2): out.append(rbox("BOX FRAME", "alu", (L, .06, f), (cx, s * (w / 2 - .028), z), .012, g))
        for x in (x0 + .05, x1 - .05): out.append(rbox("BOX POST", "alu", (.10, .10, H), (x, s * (w / 2 - .047), cz), .03, g))
        if guard:
            a, b = guard
            for z in (.50, .77): out.append(rbox("SIDE GUARD", "alu", (abs(b - a), .03, .10), ((a + b) / 2, s * (w / 2 - .06), z), .008, 1))
            for x in np.linspace(min(a, b) + .12, max(a, b) - .12, 3): out.append(rbox("GUARD POST", "chassis", (.05, .03, .55), (x, s * (w / 2 - .085), .72), .004, 1))
        side = "L" if s > 0 else "R"
        for k, x in enumerate(np.linspace(x1 - .5, x0 + .6, 3)):       # at most 3 m apart, the last within 1 m of the rear (R48 6.18.4.3)
            p, q = lamp_box("SIDE MARKER", f"side_{k + 2}.{side}", "side_marker", (.11, .016, .035), (x, s * (w / 2 + .002), z0 + .035), (0, s, 0), .005, "reflex_amber")
            out.append(p), m.lamps.append(q)
        for nm, kind, x, mat in (("outline_rear", "outline_rear", x0 - .005, "lens_red"), ("outline_box", "outline_front", x1 + .005, "lens_white")):
            p, q = lamp_box("END MARKER", f"{nm}.{side}", kind, (.03, .05, .10), (x, s * (w / 2 - .05), top - .05), (-1 if x < cx else 1, 0, 0), .008, mat)
            out.append(p), m.lamps.append(q)
        out.append(rbox("BOX DOOR", "body", (.03, w / 2 - .115, H - .17), (x0 - .006, s * (w / 4 - .05), cz), .008, g))
        for z in np.linspace(z0 + .25, top - .25, 4): out.append(rbox("BOX HINGE", "steel", (.03, .16, .07), (x0 - .024, s * (w / 2 - .13), z), .008, 1))
        for y in (.16, .52):
            out.append(tube("LOCK BAR", "steel", [(x0 - .045, s * y, z0 + .05), (x0 - .045, s * y, top - .05)], .014, 8))
            out.append(rbox("LOCK HANDLE", "steel", (.018, .30, .035), (x0 - .062, s * (y + .13), z0 + .60), .006, 1))
            for z in np.linspace(z0 + .12, top - .12, 4): out.append(rbox("LOCK GUIDE", "steel", (.03, .07, .045), (x0 - .038, s * y, z), .006, 1))
        for nm, kind, size, at, aim in (("tape_side", "tape_white", (L - .3, .002, .05), (cx, s * (w / 2 - .009), z0 + .16), (0, s, 0)),
                                        ("tape_rear", "tape_red", (.002, w / 2 - .25, .05), (x0 - .0225, s * (w / 4 - .03), z0 + .13), (-1, 0, 0))):
            p, q = lamp_box("CONTOUR TAPE", f"{nm}.{side}", kind, size, at, aim, 0, "lens_white")
            out.append(p), m.lamps.append(q)
    out.append(rbox("BOX FRAME", "alu", (.08, w - .04, .11), (x0 + .03, 0, z0 + .03), .012, g))
    out.append(rbox("BOX FRAME", "alu", (.08, w - .04, .09), (x0 + .03, 0, top - .045), .012, g))
    for x in np.arange(x0 + .4, x1 - .3, .62): out.append(rbox("CROSS BEARER", "chassis", (.05, w - .15, .09), (x, 0, z0 - .05), .004, 1))
    out.append(rbox("UNDERRUN BAR", "chassis", (.10, w - .19, .12), (x0 + .12, 0, .50), .015, 1))
    for s in (1, -1): out.append(rbox("UNDERRUN ARM", "chassis", (.08, .06, .45), (x0 + .16, s * .48, .72), .006, 1))
    for p in out[n0:]:
        p.zone = 2 if p.name == "BOX DOOR" else 1
    m.logo = [(s, cx, cz + .1, min(4.6, .72 * L), min(1.5, .55 * H), w / 2 - .0085) for s in (1, -1)]
    return [((L, w, H), (cx, 0, cz)), ((L - .3, 1.9, .5), (cx, 0, z0 - .29))]


def less(outline, *holes, r=.025):
    """An outline without what lies in the others, its corners a little round."""
    c = cross(outline)
    for h in holes:
        c = c - cross(h)
    from .kit import m3
    c = c.offset(-r, m3.JoinType.Miter, 2.0, 24).offset(r, m3.JoinType.Round, 2.0, 24)
    return np.asarray(max(c.to_polygons(), key=len))


def wheel_round(az, r):
    """What a door leaves free over the wheel."""
    return circle(0, az, r, 72)
