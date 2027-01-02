"""What winch, cable drum and service trucks are built from (task 0894g): laid rope, chains, hose reels, barrels, tyres, drawers, fields with a fold, a deck on its bearers.

``Yard`` = ``_works.Works`` with these added; places are ``(d, y, z)`` as there. Everything that stands in a locker or behind a flap is drawn for the left side
(its front looks to +y) and carried over with ``other_side``.
"""
from __future__ import annotations

import contextlib

from ._special import SUB, circle, cross, prism, solid
from ._works import SIDE, TOP, Works, loft, math, np, onto, plate, rbox, rect, replace, rounded, tube, turn, up_lathe


def way(pts, k=6):
    """Points along a smooth line through ``pts`` (d, y, z)."""
    P = np.asarray(pts, float)
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    out = []
    for i in range(1, len(Q) - 2):
        for s in np.linspace(0, 1, k, endpoint=False):
            a, b, c, d = Q[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3))
    return np.array(out + [P[-1]])


def evenly(P, step):
    """The same line in steps of about ``step`` metres."""
    P = np.asarray(P, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.column_stack([np.interp(t, s, P[:, k]) for k in range(3)])


def hanging(a, e, long, n=22):
    """How a chain ``long`` metres hangs between two points nearer together than that: the curve a chain makes."""
    a, e = np.asarray(a, float), np.asarray(e, float)
    flat, v = np.array([e[0] - a[0], e[1] - a[1], 0.0]), e[2] - a[2]
    h = max(.03, float(np.hypot(*flat[:2])))
    want, lo, hi = math.sqrt(max(1e-9, long * long - v * v)) / h, 1e-6, 60.0
    if want <= 1.0001:
        return np.array([a, e])
    for _k in range(60):                                                    # sinh(x) / x = want
        x = (lo + hi) / 2
        lo, hi = (x, hi) if math.sinh(x) / x < want else (lo, x)
    c = h / (2 * x)
    off = c * math.asinh(v / (2 * c * math.sinh(x)))                        # how far the lowest point lies from the middle
    u0, u1 = math.sinh((-h / 2 + off) / c), math.sinh((h / 2 + off) / c)
    s = np.arcsinh(np.linspace(u0, u1, n)) * c                              # even steps along the chain
    t = (s - s[0]) / h
    return a + t[:, None] * flat + np.column_stack([np.zeros((n, 2)), c * (np.cosh(s / c) - math.cosh(s[0] / c))])


WORKS = "works paint"                                                       # while a body is made: what may get a colour of its own (zone 6)


def own_colour(m):
    """The machine on the truck: painted as the body, or in the colour ``works`` of the paint says."""
    for p in m.parts:
        if p.mat == WORKS:
            p.mat, p.zone = "body", 6
    return m


class Yard(Works):
    def done(self, zone=0):
        self.out = [p for p in self.out if len(p.T)]                    # a knob so small that nothing of it is left from far off
        return super().done(zone)

    # ------------------------------------------------------------------ sides
    @contextlib.contextmanager
    def other_side(self, on=True):
        """What is added inside is drawn for the left and stands on the right (``on`` False: stays)."""
        n0, had = len(self.out), dict(self.doors)
        yield
        if on:
            self.flip(n0, had)
            for k, h in self.doors.items():
                if k not in had and h.how == "slide":
                    self.doors[k] = replace(h, far=(h.far[0], -h.far[1], h.far[2]))

    # ------------------------------------------------------------------ rope and chain
    def laid(self, name, mat, pts, r, strands=6, lay=7.0, steps=5):
        """A laid rope along points: close by one sees its strands wind round (one turn in ``lay`` diameters), from further off a round line."""
        if not self.near:
            return self.pipe(name, mat, pts, r, 5)
        P = np.asarray(pts, float) * (-1, 1, 1)
        if not self.close:
            return self.add(tube(name, mat, P, r, 6))
        turn_ = 2 * r * lay
        P = evenly(P, turn_ / steps)
        t = np.gradient(P, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        up = np.array([0, 0, 1.0]) if abs(t[0][2]) < .9 else np.array([1.0, 0, 0])
        u, n = np.cross(up, t[0]), 2 * strands
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        rings = []
        for p, w, q in zip(P, t, s):
            u = u - (u @ w) * w
            u /= np.linalg.norm(u)
            v = np.cross(w, u)
            a = 2 * math.pi * (np.arange(n) / n + q / turn_)
            k = np.where(np.arange(n) % 2, .86, 1.0) * r
            rings.append(p + (k * np.cos(a))[:, None] * u + (k * np.sin(a))[:, None] * v)
        self.add(loft(name, mat, rings, True, 28))
        return None

    def chain(self, name, mat, p, q, link=.060, thick=.0065, sag=0.0, long=None, above=None):
        """A chain from p to q, link by link; from further off a thin line. ``long``: its own length, what is too much hangs down between its ends
        (``above``: what it then comes to lie on, a point and which way is up from there)."""
        a, e = np.asarray(p, float), np.asarray(q, float)
        L = float(np.linalg.norm(e - a))
        line = way([a, (a + e) / 2 - (0, 0, sag), e], 8) if sag else np.array([a, e])
        if long and long > L * 1.002:
            line = hanging(a, e, long)
            if above:
                c, n = (np.asarray(w, float) for w in above)
                line = line - np.minimum(0, (line - c) @ n)[:, None] * n
        if not self.close:
            return self.pipe(name, mat, line, thick * .9, 4) if self.near else None
        step = link * .74
        if long:                                                            # always as many links, however it hangs
            step = float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum()) / max(1, round(long / step))
        P = evenly(line, step) * (-1, 1, 1)
        w, h = link * .27, link / 2
        o = np.array([(h * .5, w), (h, 0), (h * .5, -w), (-h * .5, -w), (-h, 0), (-h * .5, w)])
        for k, (c, d) in enumerate(zip(P, P[1:])):
            R = onto(d - c) @ turn("x", 90 * (k % 2) + 20)
            V = np.column_stack([o[:, 0], o[:, 1], np.zeros(6)]) @ R.T + (c + d) / 2
            self.add(tube(name, mat, V, thick, 3, closed=True))
        return L

    def gas_spring(self, p, q, r=.011, share=.55):
        """A gas spring between two ball ends."""
        a, e = np.asarray(p, float), np.asarray(q, float)
        m = a + (e - a) * share
        self.pipe("GAS SPRING", "black", [a, m], r, 4 if self.close else 6)
        self.pipe("GAS SPRING ROD", "chrome", [m, e], r * .45, 0 if self.close else 4)
        for c in (a, e) if self.close else ():
            self.lathe("GAS SPRING END", "steel", [(0, -.013), (.012, 0), (0, .013)], c, "y", 5)

    # ------------------------------------------------------------------ cable drums, their shaft across the truck
    def cable_drum(self, d, y, z, D, core, wide, cable=.055, sheath="sheath_black", kind="wood", wound="cable", full=.84, tilt=0.0, seed=1, old=.5):
        """A cable drum standing with its shaft along y. Wood: flanges of two crossed layers of boards, no two of one brown, nailed in rings, a steel tyre let into the
        rim, plates at the hub, the through bolts; steel: rim, spokes, a corrugated barrel. On it the cable turn beside turn, the last layer not full, its end capped and
        tied to the flange. ``wound``: "cable", "bare", "closed" (boards nailed round from flange to flange, held by two steel bands). Returns the wound radius."""
        n0, R, c, t = len(self.out), D / 2, core / 2, .07 if kind == "wood" else .045
        rng = np.random.default_rng(seed)
        for s in (-1, 1):
            a, e = sorted((s * wide / 2, s * (wide / 2 + t)))
            if kind == "steel":
                seg = 48 if self.close else 24
                self.sheet("DRUM FLANGE", "plate", circle(0, 0, R, seg), "side", y + a, y + e, .003, holes=[circle(0, 0, R * .90, seg)])
                self.sheet("DRUM FLANGE", "plate", circle(0, 0, c * 1.12, 28 if self.close else 14), "side", y + a, y + e, .003, holes=[circle(0, 0, .055, 12)])
                for k in range(10 if self.near else 6):
                    q = 2 * math.pi * k / (10 if self.near else 6)
                    u = np.array([math.cos(q), 0, math.sin(q)])
                    self.beam("DRUM SPOKE", "plate", tuple(np.array([0, y + (a + e) / 2, 0]) + u * c * 1.08), tuple(np.array([0, y + (a + e) / 2, 0]) + u * R * .92), t * .9, .075, .004)
            elif not self.close:
                self.sheet("DRUM FLANGE", "drum_wood", circle(0, 0, R, 26 if self.near else 10), "side", y + a, y + e, 0, holes=[circle(0, 0, .055, 8)])
            else:
                m, half = 10, t / 2
                disk = cross(circle(0, 0, R, 84)) - cross(circle(0, 0, .055, 14))
                for lay in (0, 1):                                                                # 0 = the inner layer, its boards upright; 1 = the outer one, lying
                    w0, w1 = sorted((s * (wide / 2 + half * lay), s * (wide / 2 + half * (lay + 1))))
                    b = 2 * R / m
                    for k in range(m):
                        lo, hi = -R + k * b + .0025, -R + (k + 1) * b - .0025
                        o = rect(-R - .01, lo, R + .01, hi, 0) if lay else rect(lo, -R - .01, hi, R + .01, 0)
                        cs = disk ^ cross(o)
                        if cs.area() > 1e-4:
                            j = rng.uniform(-.0025, .0025) * lay
                            self.add(solid("DRUM BOARD", "drum_wood_old" if rng.random() < old else "drum_wood", prism(cs, SIDE, w0 + (j if s > 0 else 0), w1 + (j if s < 0 else 0)), 35).moved(t=(0, y, 0)))
                nails = [(r * math.cos(q), y + e if s > 0 else y + a, r * math.sin(q)) for r, k in ((R * .93, 30), (R * .72, 22), (c * 1.08, 16)) for q in 2 * math.pi * (np.arange(k) + .3) / k]
                for p in nails:
                    self.sheet("NAIL", "rust", circle(p[0], p[2], .0085, 5), "side", p[1] - .003, p[1] + .003)
                self.lathe("DRUM TYRE", "steel", [(R - .004, y + s * (wide / 2 + t * .30)), (R + .006, y + s * (wide / 2 + t * .30)), (R + .006, y + s * (wide / 2 + t * .72)), (R - .004, y + s * (wide / 2 + t * .72))], (0, 0, 0), "y", 42)
            f = s * (wide / 2 + t)
            if self.near:
                self.sheet("DRUM HUB", "rust" if kind == "wood" else "steel", rounded(rect(-.14, -.14, .14, .14, 0), .03, 3), "side", y + min(f, f + s * .010), y + max(f, f + s * .010), holes=[circle(0, 0, .055, 14)])
                for q in range(8):
                    q = 2 * math.pi * q / 8 + .2
                    g = (c * .84 * math.cos(q), c * .84 * math.sin(q))
                    self.lathe("DRUM BOLT", "steel", [(0, 0), (.030, 0), (.030, .006), (.016, .008), (.016, .024), (0, .024)], (g[0], y + f, g[1]), (0, s, 0), 6)
            if self.close and kind == "wood":                                                    # the arrow for the way it may be rolled, sprayed on
                r = (R * .82, R * .87)
                q = np.linspace(.9, 1.9, 12)
                arrow = [(r[1] * math.cos(k), r[1] * math.sin(k)) for k in q] + [(r[0] * math.cos(k), r[0] * math.sin(k)) for k in q[::-1]]
                k = .9
                tip = [(R * .785 * math.cos(k), R * .785 * math.sin(k)), (R * .905 * math.cos(k), R * .905 * math.sin(k)), (R * .845 * math.cos(k - .16), R * .845 * math.sin(k - .16))]
                g = sorted((y + f, y + f + s * .004))
                self.sheet("DRUM MARK", "black", arrow, "side", *g)
                self.sheet("DRUM MARK", "black", tip, "side", *g)
                self.sheet("DRUM LABEL", "plate_white", rounded(rect(-.16, -R * .66, .16, -R * .66 + .20, 0), .01, 2), "side", *g)
                for i, w in enumerate((.12, .09, .11, .05)):
                    self.sheet("DRUM MARK", "black", rect(-.14, -R * .66 + .155 - .040 * i, -.14 + 2.2 * w, -R * .66 + .170 - .040 * i, 0), "side", *sorted((y + f, y + f + s * .0046)))
        if wound == "bare":
            r = c
            if kind == "steel":
                m = 14 if self.close else 1
                p = [(c * .5, -wide / 2)] + [(c - .012 * (k % 2), -wide / 2 + wide * (k + .5) / (2 * m)) for k in range(2 * m)] + [(c * .5, wide / 2)]
                self.lathe("DRUM CORE", "plate", [(a, y + q) for a, q in p], (0, 0, 0), "y", 24)
            else:                                                                                 # staves
                m = 28 if self.close else 14
                for k in range(m if self.close else 1):
                    if self.close:
                        q = 2 * math.pi * k / m
                        w = 2 * c * math.tan(math.pi / m) - .004
                        self.add(rbox("DRUM STAVE", "drum_wood_old" if rng.random() < old else "drum_wood", (.030, wide, w), (0, 0, 0), 0, 0).moved(turn("y", -math.degrees(q)), (-(c - .015) * -math.cos(q), y, (c - .015) * math.sin(q))))
                    else:
                        self.lathe("DRUM CORE", "drum_wood", [(c * .5, y - wide / 2), (c, y - wide / 2), (c, y + wide / 2), (c * .5, y + wide / 2)], (0, 0, 0), "y", 18)
        else:
            m = max(3, int((wide - .004) / cable))
            r = c + (R - .06 - c) * full
            last = r - cable * .80                                                                # the layer under the last one
            m1 = max(2, int(m * .62))
            k_ = 4 if self.close and cable > .05 else 3 if self.close else 1
            if not self.close:
                m, m1 = min(m, 9), min(m1, 5)
            e = (wide - .004) / m
            prof = [(c * .5, -wide / 2)]
            for k in range(m):
                q = r if k < m1 else last
                prof += [(q - e / 2 + e / 2 * math.sin(a), -wide / 2 + .002 + (k + .5) * e - e / 2 * math.cos(a)) for a in (np.linspace(0, math.pi, k_ + 1)[:-1] + (.0 if k_ > 1 else math.pi / 2))]
            prof += [(last - e / 2, wide / 2), (c * .5, wide / 2)]
            if wound == "closed":
                prof = [(c * .5, -wide / 2), (R - .06, -wide / 2), (R - .06, wide / 2), (c * .5, wide / 2)]
                r, m = R, int(2 * math.pi * R / .135) if self.close else 0
                for k in range(m):
                    q, w = 2 * math.pi * k / m, 2 * math.pi * R / m
                    self.add(rbox("DRUM BATTEN", "drum_wood_old" if rng.random() < old else "drum_wood", (.026, wide + 2 * t, w - .005 - .004 * rng.random()), (0, 0, 0), 0, 0).moved(turn("y", -math.degrees(q)), ((R + .013) * math.cos(q), y, (R + .013) * math.sin(q))))
                if not m:
                    self.lathe("DRUM BATTEN", "drum_wood", [(R - .01, y - wide / 2 - t), (R + .026, y - wide / 2 - t), (R + .026, y + wide / 2 + t), (R - .01, y + wide / 2 + t)], (0, 0, 0), "y", 26)
                for s in (-1, 1) if self.near else ():
                    q = y + s * wide * .30
                    self.lathe("DRUM BAND", "steel", [(R + .025, q - .016), (R + .029, q - .016), (R + .029, q + .016), (R + .025, q + .016)], (0, 0, 0), "y", 26)
            self.lathe("DRUM CABLE", sheath if wound != "closed" else "dark", [(a, y + q) for a, q in prof], (0, 0, 0), "y", 24, angle=60)
            if wound == "cable" and self.close:                                                   # its end: capped, tied to the flange with a wire
                q, h = np.linspace(-.5, .55, 7), cable / 2
                yy = y + wide / 2 - e * .55
                self.pipe("CABLE END", sheath, [((last + h * (1 + .1 * k)) * math.cos(a), yy, (last + h * (1 + .1 * k)) * math.sin(a)) for k, a in enumerate(q)], h * .98, 6)
                a, g = q[-1], last + h * 1.6
                self.lathe("CABLE CAP", "black", [(0, -.01), (h * 1.12, -.01), (h * 1.12, .08), (h * .8, .10), (0, .105)], (g * math.cos(a), yy, g * math.sin(a)), (math.sin(a), 0, math.cos(a)), 12)
        Q, o = turn("y", tilt), np.array([-d, 0, z], float)
        self.out[n0:] = [p.moved(Q, o) for p in self.out[n0:]]
        return r

    # ------------------------------------------------------------------ bodywork
    def planks(self, name, mat, d0, d1, z0, z1, y, thick=.028, plank=.20, rim=.045, rim_mat=None, inside=None):
        """A panel of extruded planks lying one on another, their joints 3 mm deep, in a frame of its own, on the left; its outer face at ``y``. ``plank`` 0 = one smooth sheet."""
        rm, a, e, lo, hi = rim_mat or mat, d0 + rim, d1 - rim, z0 + rim, z1 - rim
        if not self.near:
            return self.box(name, mat, (d0, d1), (y - thick, y), (z0, z1), 0)
        self.box(name + " RIM", rm, (d0, a), (y - thick - .004, y + .003), (z0, z1), .004)
        self.box(name + " RIM", rm, (e, d1), (y - thick - .004, y + .003), (z0, z1), .004)
        for z in ((z0, lo), (hi, z1)):
            self.box(name + " RIM", rm, (a, e), (y - thick - .004, y + .003), z, .004)
        zs = np.linspace(lo, hi, max(1, round((hi - lo) / plank)) + 1) if plank else np.array([lo, hi])
        o, g, w = [], .0035, .004 if self.close else .007
        for p, q in zip(zs, zs[1:]):
            o += [(y - g, p), (y - g, p + w / 2), (y, p + w), (y, q - w), (y - g, q - w / 2), (y - g, q)]
        o += [(y - thick, hi), (y - thick, lo)]
        if not plank:
            o = [(y, lo), (y, hi), (y - thick, hi), (y - thick, lo)]
        self.sheet(name, mat, o, "front", a, e)
        if inside:
            self.sheet(name + " INSIDE", inside, [(a, lo), (e, lo), (e, hi), (a, hi)], "side", y - thick - .003, y - thick + .001)
        return None

    def latch(self, d, y, z, turned=False):
        """A flush lock in a black bowl with its steel paddle, on a face looking to +y."""
        if not self.near:
            return
        a, c = (.045, .07) if turned else (.07, .045)
        self.sheet("LATCH", "black", rounded(rect(d - a, z - c, d + a, z + c, 0), .014, 2), "side", y - .004, y + .004)
        if self.close:
            self.box("LATCH PADDLE", "steel", (d - a * .72, d + a * .72), (y + .003, y + .009), (z - c * .62, z + c * .30), 0)
            self.lathe("LATCH LOCK", "steel", [(0, .008), (.009, .006), (.009, 0)], (d, y + .003, z - c * .74), "y", 8)

    def hinge(self, d, y, z, along=True, r=.010, long=.09, mat="steel"):
        """A butt hinge: its knuckles in three pieces, a leaf each side with its screws."""
        if not self.near:
            return
        q = long / 2
        if along:
            self.pipe("HINGE", mat, [(d - q, y, z), (d + q, y, z)], r, 8)
            if self.close:
                self.box("HINGE LEAF", mat, (d - q, d + q), (y - .004, y + .001), (z - .045, z + .045), 0)
                self.bolts([(d + a, y + .001, z + c) for a in (-q * .6, q * .6) for c in (-.030, .030)], r=.006)
        else:
            self.pipe("HINGE", mat, [(d, y, z - q), (d, y, z + q)], r, 8)
            if self.close:
                self.box("HINGE LEAF", mat, (d - .045, d + .045), (y - .004, y + .001), (z - q, z + q), 0)
                self.bolts([(d + c, y + .001, z + a) for a in (-q * .6, q * .6) for c in (-.030, .030)], r=.006)

    def bearers(self, d0, d1, y, z, step=.50, mat="chassis", high=None):
        """Cross bearers of a floor: folded channels with their open side to the rear."""
        h = high or z[1] - z[0]
        for d in np.linspace(d0 + .12, d1 - .12, max(2, round((d1 - d0) / step))) if self.near else ():
            t = .006
            o = [(d - .03, z[1] - h), (d + .03, z[1] - h), (d + .03, z[1] - h + t), (d - .03 + t, z[1] - h + t), (d - .03 + t, z[1] - t), (d + .03, z[1] - t), (d + .03, z[1]), (d - .03, z[1])]
            if self.close:
                self.sheet("CROSS BEARER", mat, o, "side", -y, y)
            else:
                self.box("CROSS BEARER", mat, (d - .03, d + .03), (-y, y), (z[1] - h, z[1]), 0)

    def ground_light(self, d, y, z, name):
        """A strip of light under an edge."""
        self.box("LIGHT STRIP", "alu", (d[0], d[1]), (y - .012, y + .012), (z, z + .014), 0)

    # ------------------------------------------------------------------ what stands in a workshop; fronts look to +y
    def barrel(self, d, y, z, mat="service_blue", pump=True, R=.2925, H=.88):
        """A 200 litre barrel with its rolling hoops; on it a pump with its pressure pipe."""
        r, h = R, .006
        prof = [(0, .02), (r - .012, .02), (r - .012, 0), (r, 0), (r, .012), (r - .006, .02)]
        for c in (.31, .58):
            prof += [(r - .006, c - .018), (r + h, c - .006), (r + h, c + .006), (r - .006, c + .018)]
        prof += [(r - .006, H - .018), (r, H - .012), (r, H), (r - .012, H), (r - .012, H - .018), (0, H - .018)]
        self.lathe("BARREL", mat, [(a, q) for a, q in prof], (d, y, z), "z", 28 if self.close else 18, angle=30)
        if pump and self.near:
            t = z + H - .018
            self.lathe("BARREL PUMP", "alu", [(0, .34), (.030, .34), (.030, .31), (.042, .30), (.042, .12), (.030, .11), (.030, .05), (.045, .045), (.045, 0), (0, 0)], (d, y, t), "z", 16)
            self.pipe("PUMP OUTLET", "steel", [(d, y, t + .20), (d, y + .07, t + .20)], .012, 8)
            self.pipe("PUMP AIR TAP", "steel", [(d - .06, y, t + .27), (d, y, t + .27)], .008, 6)

    def hose_reel(self, d, y, z, R=.21, wide=.09, mat="plate_white", hose="rubber", turned=False, out=.35, nozzle=True):
        """An open spring reel seen from its working side (+y): two pressed cheeks on an arm, the hose wound between them, its end through the guide with a stop ball."""
        n0 = len(self.out)
        w = wide / 2
        for s in (-1, 1):
            prof = [(0, 0), (R * .30, 0), (R * .42, .012), (R * .93, .012), (R, .003), (R * .92, .008), (R * .3, -.004)]
            self.lathe("REEL CHEEK", mat, [(a, s * (w + q)) for a, q in prof], (0, 0, 0), "x", 15 if self.close else 14)
        m = 3 if self.close else 1
        e = (wide - .004) / m
        o = [(R * .30, -w)]
        for k in range(m):
            o += [(R * .80 + e / 2 * math.sin(t), -w + .002 + (k + .5) * e - e / 2 * math.cos(t)) for t in np.linspace(0, math.pi, 4 if self.close else 2)]
        o += [(R * .30, w)]
        self.lathe("REEL HOSE", hose, [(a, q) for a, q in o], (0, 0, 0), "x", 11 if self.close else 14)
        self.lathe("REEL HUB", "black", [(0, -w - .05), (.032, -w - .05), (.036, w + .045), (0, w + .05)], (0, 0, 0), "x", 9)
        # its arm: a folded plate behind and over the reel, the guide mouth in front
        self.box("REEL ARM", mat, (-w - .040, -w - .034), (-R * .95, R * .75), (-.045, .045), 0)
        self.box("REEL FOOT", mat, (-w - .040, w + .05), (-R - .055, -R - .045), (-R * .55, R * .55), 0)
        self.box("REEL ARM", mat, (-w - .040, w * .8), (R * .72, R * .98 + .03), (-.040, .040), 0)
        self.box("REEL MOUTH", "black", (-.032, .032), (R * .98 + .02, R * .98 + .07), (-.034, .034), .006)
        if nozzle:
            f = R * .98 + .06
            self.hose([(0, R * .70, .03), (0, f, 0), (0, f + .05, -.06), (.01, f + .02, -out)], .0095, hose, 6, k=3)
            self.lathe("HOSE STOP", "black", [(0, -.03), (.022, -.018), (.028, 0), (.022, .018), (0, .03)], (0, f + .058, -.085), "z", 6)
        Q = turn("z", 90) if turned else np.eye(3)
        self.out[n0:] = [p.moved(Q, (-d, y, z)) for p in self.out[n0:]]

    def gland(self, d, y, z, axis="z", r=.017):
        """Where a hose goes through a plate or into a block: its nut on a collar."""
        if self.close:
            self.lathe("HOSE FITTING", "steel", [(0, 0), (r * 1.5, 0), (r * 1.5, .008), (r, .009), (r, .030), (0, .030)], (d, y, z), axis, 5)

    def gun(self, d, y, z, meter=True, mat="steel"):
        """An oil gun hanging nose down: handle, trigger guard, the round meter, its bent spout."""
        if not self.near:
            return
        self.pipe("OIL GUN", mat, [(d, y, z + .10), (d, y, z), (d, y + .02, z - .05)], .014, 2 if self.close else 5, bend=.03)
        self.pipe("OIL GUN SPOUT", "chrome", [(d, y + .02, z - .05), (d, y + .02, z - .16), (d, y + .05, z - .22)], .008, 1 if self.close else 4, bend=.03)
        if self.close:
            self.pipe("TRIGGER GUARD", "black", [(d, y + .012, z + .09), (d, y + .055, z + .07), (d, y + .050, z), (d, y + .018, z - .015)], .005, -1)
        if meter:
            self.lathe("OIL METER", "box_red", [(0, 0), (.038, 0), (.042, .008), (.042, .026), (.036, .032), (0, .032)], (d, y + .014, z - .02), "y", 10)
            self.lathe("METER GLASS", "gloss", [(0, .0335), (.026, .0335), (.028, .031), (0, .031)], (d, y + .014, z - .02), "y", 9)

    def drawers(self, d0, d1, y0, y1, z0, z1, heights=(1, 1, 1.5, 1.5, 2), mat="grey", front="box_red", node="", now=0.0, frame="black"):
        """A drawer cabinet: its case with real gaps, a grip the full width of each front. ``node``: each drawer slides (0.8 of its depth)."""
        if not self.near:
            return self.box("CABINET", mat, (d0, d1), (y0, y1), (z0, z1), 0)
        t, h = .018, np.cumsum([0, *heights]) / sum(heights) * (z1 - z0 - .05)
        self.box("CABINET", mat, (d0, d0 + t), (y0, y1 - .004), (z0, z1), 0)
        self.box("CABINET", mat, (d1 - t, d1), (y0, y1 - .004), (z0, z1), 0)
        self.box("CABINET", mat, (d0, d1), (y0, y0 + t), (z0, z1), 0)
        self.box("CABINET", mat, (d0, d1), (y0, y1 - .004), (z1 - t, z1), 0)
        self.box("CABINET FOOT", frame, (d0, d1), (y0, y1 - .03), (z0, z0 + .045), 0)
        self.box("CABINET INSIDE", "dark", (d0 + t, d1 - t), (y0 + t, y1 - .05), (z0 + .045, z1 - t), 0)
        deep = .8 * (y1 - y0)
        for k, (a, e) in enumerate(zip(h, h[1:])):
            lo, hi, n0 = z0 + .048 + a, z0 + .042 + e, len(self.out)
            ctx = self.move(f"{node}_{k + 1}", (0, 0, 0), "slide", (0, deep, 0), now if k == 1 else 0.0) if node else contextlib.nullcontext()
            with ctx:
                self.box("DRAWER", front, (d0 + t + .003, d1 - t - .003), (y1 - .022, y1), (lo, hi), .004)
                self.box("DRAWER GRIP", "alu", (d0 + t + .012, d1 - t - .012), (y1 - .002, y1 + .016), (hi - .030, hi - .006), .005)
                if node and now and k == 1:
                    self.box("DRAWER TRAY", "galv", (d0 + t + .01, d1 - t - .01), (y0 + .06, y1 - .02), (lo + .004, lo + .008), 0)
                    for q in (d0 + t + .010, d1 - t - .016):
                        self.box("DRAWER TRAY", "galv", (q, q + .006), (y0 + .06, y1 - .02), (lo + .004, hi - .035), 0)
                    for j, q in enumerate(np.linspace(d0 + .07, d1 - .07, 9)):
                        self.pipe("SPANNER", "chrome", [(q, y1 - .10, lo + .018), (q, y1 - .22 - .02 * j, lo + .018)], .007, -2)
            del n0
        return None

    def crates(self, d0, d1, y0, y1, z, high=.20, seed=1, mats=("service_blue", "service_blue", "grey")):
        """Boxes side by side on a shelf: open fronted bins with their edge, each a little out of line."""
        w = .235
        n = max(1, int((d1 - d0) / w))
        for k in range(n):
            a = d0 + (d1 - d0) * k / n + .006
            e = d0 + (d1 - d0) * (k + 1) / n - .006
            m, o = mats[(seed * 7 + k * 5) % len(mats)], .012 * ((seed + 3 * k) % 3)
            if not self.near or not self.close:
                self.box("BIN", m, (a, e), (y0, y1 - o), (z, z + high), 0)
                continue
            f = [(y0, z), (y1 - o - .02, z), (y1 - o, z + high * .55), (y1 - o - .05, z + high * .62), (y1 - o - .05, z + high), (y0, z + high)]
            self.sheet("BIN", m, f, "front", a, e, 0)
            self.box("BIN LABEL", "plate_white", ((a + e) / 2 - .045, (a + e) / 2 + .045), (y1 - o - .012, y1 - o - .002), (z + high * .20, z + high * .40), 0)

    def tyre(self, d, y, z, R=.50, wide=.30, axis="y", rim=.286, mat="rubber"):
        """A spare lorry tyre without its rim: round shoulders, four grooves round, the bead."""
        w = wide / 2
        prof = [(rim, w * .72), (rim + .012, w * .80), (R * .80, w), (R * .94, w * .94), (R * .985, w * .78)]
        if self.close:
            for c in (.42, 0, -.42):
                prof += [(R, (c + .045) * w), (R - .014, (c + .035) * w), (R - .014, (c - .035) * w), (R, (c - .045) * w)]
        else:
            prof += [(R, w * .7), (R, -w * .7)]
        prof += [(R * .985, -w * .78), (R * .94, -w * .94), (R * .80, -w), (rim + .012, -w * .80), (rim, -w * .72), (rim + .025, -w * .66), (R * .80, -w * .86), (R * .90, 0), (R * .80, w * .86), (rim + .025, w * .66), (rim, w * .72)]
        self.lathe("SPARE TYRE", mat, prof, (d, y, z), axis, 26 if self.close else 16, angle=40)

    def bottle(self, d, y, z, H=1.35, r=.115, mat="castiron", cap="service_blue"):
        """A gas bottle standing in its rack, its shoulder in the gas's colour, the cap over the valve."""
        self.lathe("GAS BOTTLE", mat, [(0, 0), (r, .0), (r, H - .22), (r * .99, H - .20), (0, H - .20)], (d, y, z), "z", 20)
        self.lathe("BOTTLE SHOULDER", cap, [(r, H - .22), (r * .94, H - .15), (r * .70, H - .09), (.038, H - .06), (.036, H - .05), (0, H - .05)], (d, y, z), "z", 20, angle=50)
        self.lathe("BOTTLE CAP", "steel", [(.036, H - .06), (.036, H + .05), (.028, H + .07), (0, H + .07)], (d, y, z), "z", 14)

    def strap(self, pts, wide=.035, mat="yellow_hose", name="STRAP", t=.002):
        """A webbing strap over points in a plane across the truck or along it."""
        if not self.near:
            return
        for p, q in zip(pts, pts[1:]):
            self.beam(name, mat, p, q, wide, t, 0)

    def stain(self, d, y, z, r=.16, seed=1, mat="oil_film"):
        """An oil stain on a floor: a small pool, no two alike, with drops round it."""
        if self.close:
            rng = np.random.default_rng(seed)
            for k, s in enumerate((1.0, .34, .22, .16, .12)):
                a, q, t = np.linspace(0, 2 * math.pi, 18 if not k else 8)[:-1], r * .72 * s, rng.uniform(0, 6)
                c = (d, y) if not k else (d + r * rng.uniform(.8, 1.5) * math.cos(t), y + r * rng.uniform(.8, 1.5) * math.sin(t))
                w = q * (1 + .22 * np.sin(2 * a + t) + .14 * np.sin(3 * a + 2 * t)) if not k else q * np.ones(len(a))
                self.sheet("STAIN", mat, [(c[0] + 1.25 * e * math.cos(f), c[1] + e * math.sin(f)) for e, f in zip(w, a)], "top", z - .002, z + .0006)



__all__ = ["Yard", "SUB", "SIDE", "TOP", "way", "evenly", "circle", "cross", "prism", "solid", "loft", "math", "np", "onto", "plate", "rbox", "rect", "replace", "rounded", "tube", "turn", "up_lathe"]
