"""The arm of a concrete pump drawn (task 0894h): welded box sections that get thinner, at every joint a pair of cheeks, a ram, a rocker and a pair of links,
the concrete pipe with its bends, clamps and brackets, hose bundles, the end hose. All numbers come from ``pump_arm``.

Everything is drawn folded, where ``pump_arm`` puts it, and turned by ``Shop.move``; a drawn place is (d, y, z) = (turret + u, y, z). Every moving piece is a node:
``turret`` · ``boom_1`` … (A, B …) · at joint k ``ram_k`` (barrel), ``rod_k``, ``rocker_k``, ``link_k`` that follow it by a table (``followers``) · ``end_hose``.
"""
from __future__ import annotations

import manifold3d as m3

from ..kit import SIDE, prism, solid
from . import pump_arm as PA
from ._works import Works, math, np

D0 = PA.TURRET
UP = (0, 1.0, 0)                              # the hinges lie across; right-handed about +y = what lies behind goes up
PIPE_R = PA.PIPE
BEND = .112                                   # the radius of the pipe's bends at a joint: half of what two lanes lie apart


# --------------------------------------------------------------------------------------------- outlines
def hulls(line):
    """The outline round a line of (d, z, half thickness): every piece as wide as it says there."""
    n = 20
    ring = np.linspace(0, 2 * math.pi, n, endpoint=False)
    disk = np.stack([np.cos(ring), np.sin(ring)], 1) / math.cos(math.pi / n)
    out = [m3.CrossSection.batch_hull([_disk(p, disk), _disk(q, disk)]) for p, q in zip(line, line[1:])]
    return m3.CrossSection.batch_boolean(out, m3.OpType.Add).simplify(.0015)


def _disk(p, disk):
    return m3.CrossSection([(np.asarray(p[:2]) + disk * p[2]).tolist()], m3.FillRule.Positive)


def quad(c, u, v, a0, a1, b0, b1):
    """A rectangle in the frame (c; u, v): from a0 to a1 along u, b0 to b1 along v."""
    return m3.CrossSection([[tuple(c + u * a + v * b) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]], m3.FillRule.EvenOdd)


def bow(b, P, r):
    """A line of straight pipes with real bends of radius r between them, as far as there is room."""
    P = [np.asarray(p, float) for p in P]
    out, n = [P[0]], 7 if b.close else 3 if b.near else 1
    m = len(P)
    for i in range(1, m - 1):
        a, c, e = P[i - 1], P[i], P[i + 1]
        u, w = (a - c), (e - c)
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        u, w = u / lu, w / lw
        half = math.acos(max(-1, min(1, float(u @ w)))) / 2
        if half > 1.50:
            out.append(c)
            continue
        t = min((r if half < 1.25 else .42) / math.tan(half), lu * (.985 if i == 1 else .49), lw * (.985 if i == m - 2 else .49))
        R = t * math.tan(half)
        mid = c + (u + w) / np.linalg.norm(u + w) * (R / math.sin(half))
        p, q = c + u * t, c + w * t
        f = np.linspace(0, 1, n + 1)
        ang = math.pi - 2 * half
        x = (p - mid) / R
        y = (q - mid) / R - x * math.cos(ang)
        y = y / max(1e-9, np.linalg.norm(y))
        out += [mid + R * (x * math.cos(s * ang) + y * math.sin(s * ang)) for s in f]
    return out + [P[-1]]


def clamp(b, mat, at, way, r=PIPE_R):
    """A coupling: two shells round the ends of two pipes, the lever that shuts it."""
    if not b.near:
        return
    at, way = np.asarray(at, float), np.asarray(way, float)
    way = way / np.linalg.norm(way)
    n = 14
    b.pipe("PIPE CLAMP", mat, [at - way * .034, at + way * .034], r + .021, n)
    if b.close:
        b.pipe("PIPE CLAMP", mat, [at - way * .014, at + way * .014], r + .030, 9)
        s = np.cross(way, [0, 0, 1.0])
        s = s / np.linalg.norm(s) if np.linalg.norm(s) > .1 else np.array([0, 1.0, 0])
        o = np.cross(s, way)
        for f in (1,):
            b.pipe("CLAMP BOLT", "steel", [at + s * (r + .034) * f - o * .024, at + s * (r + .034) * f + o * .024], .013, 4)


class Boom:
    """Draws one arm with a ``Works`` kit. ``look`` = {"pipe": its material, "clamps", "pins"}; ``pose`` = the openings, ``hose`` metres, how it hangs."""

    def __init__(self, b: Works, a: PA.Arm, q, hose=3.0, pipe="body", turret=0.0):
        self.b, self.a, self.q, self.hose, self.pipe_mat, self.turn = b, a, np.asarray(q, float), hose, pipe, turret
        self.P, self.X, self.N = a.frames(PA.folded(a))
        self.bones = [np.column_stack([s[:, 0] + D0, s[:, 1:]]) for s in a.skeleton(PA.folded(a))]
        self.J = self.P + [D0, 0]

    # ------------------------------------------------------------------ places
    def on(self, k, p):
        """A point of section k's own frame, folded: (d, z)."""
        return self.J[k] + p[0] * self.X[k] + p[1] * self.N[k]

    def inside(self, k):
        """Half the room between the cheeks that the plates of joint k's rocker and links lie outside of."""
        w = float(self.a.wide[k - 1])
        return min(float(self.a.wide[k]) if k < self.a.n - 1 else w, w - .036)

    def lane(self, k):
        if k == self.a.n - 1:
            return -.62
        return PA.LANES[k % 2] - (.08 if k == self.a.n - 2 and k % 2 == 0 and self.a.fold == "both" else 0.0)                # (there it lies right under the first one's)

    # ------------------------------------------------------------------ plates across the arm's plane
    def slab(self, name, mat, cs, y0, y1, holes=(), both=False, angle=35):
        """A plate cut to a cross-section in (d, z)."""
        for h in holes if self.b.near else ():
            cs = cs - _disk((*h[:2], h[2]), np.stack([np.cos(t := np.linspace(0, 2 * math.pi, 14 if self.b.close else 7, endpoint=False)), np.sin(t)], 1))
        if not self.b.close:
            cs = cs.simplify(.012 if self.b.near else .05)
        cs = cs.mirror((1.0, 0.0))
        for s in (1, -1) if both else (1,):
            self.b.add(solid(name, mat, prism(cs, SIDE, min(s * y0, s * y1), max(s * y0, s * y1)), angle))

    def pin(self, name, at, y0, y1, r, mat="steel", cap=0.0, n=16):
        """A round bar across, with a wider plate at each end."""
        d, z = at
        self.b.pipe(name, mat, [(d, y0, z), (d, y1, z)], r, n)
        if cap and self.b.near:
            for y, s in ((y0, -1), (y1, 1)):
                self.b.pipe(name + " CAP", mat, [(d, y - s * .001, z), (d, y + s * .010, z)], r + cap, n)
                if self.b.close:
                    self.b.bolts([(d + (r + cap * .45) * math.cos(t), y + s * .010, z + (r + cap * .45) * math.sin(t)) for t in (.6, 2.2, 3.8, 5.4)], r=.008)

    # ------------------------------------------------------------------ one section
    def section(self, k):
        b, a = self.b, self.a
        y, w, last = float(a.y[k]), float(a.wide[k]), k == a.n - 1
        cs = hulls(self.bones[k])
        name = "BOOM"
        lug = .115 + .16 * a.root[k]
        if not last:
            L = self.links(k + 1)
            c, e, f, u = L["P"], L["e"], L["f"], L["unit"]
            # where the ram lies the box is lower, and it ends before the joint
            cut = m3.CrossSection([[tuple(c + e * p * u + f * q * u) for p, q in ((-6.75, .5), (-6.35, -.47), (-1.75, -.47), (-1.30, -1.2), (-.9, -1.6), (3, -1.6), (3, .5))]], m3.FillRule.NonZero)
            cs = cs - cut
        parts = max(cs.decompose(), key=lambda q: q.area()) if cs.num_contour() > 1 else cs
        self.slab(name, "body", parts, y - w + .012, y + w - .012)
        self.flanges(k, parts, y, w)
        # the root: two lugs outside the box, a plate that carries them, the hinge's tube
        if k:
            c = self.J[k]
            t = self.bones[k]
            wi, t18 = w - .001, .018 if last else .022
            root = hulls(np.array([(*c, lug), *([tuple(q) for q in t[:3]])])) if len(t) > 12 else hulls(np.array([(*c, lug), (*t[1][:2], t[1][2] * .96), (*(t[1][:2] + (t[2][:2] - t[1][:2]) * .55), t[1][2] * .9)]))
            for y0, y1 in ((-wi, -wi + t18), (wi - t18, wi)) if b.near else ((-wi, wi),):
                self.slab("BOOM ROOT", "body", root, y + y0, y + y1)
        if b.close:
            self.seams(k, parts, y, w)

    def flanges(self, k, cs, y, w):
        """The top and bottom plates reach past the side plates; seen from a few metres they make the lines along the beam."""
        if not self.b.near:
            return
        rim = cs - cs.offset(-.010, m3.JoinType.Miter, 2.0)
        if self.b.close:
            self.slab("BOOM FLANGE", "body", rim, y - w - .004, y + w + .004)
        else:
            self.slab("BOOM FLANGE", "body", cs, y - w, y + w)
            self.b.out[-2:-1] = []                                                   # (one box is enough from there)

    def seams(self, k, cs, y, w):
        """Where the plates of the box are welded end to end, the doubling plates over them, small lifting eyes."""
        a = self.a
        L = float(a.long[k])
        for t in np.arange(2.0, L - 2.6 * (k < a.n - 1) - .8, 2.55):
            c0, h = self._mid(k, t)
            if c0 is None:
                continue
            for s in (1, -1):
                yy = y + s * (w - .012)
                self.slab("BOOM WELD", "body", quad(c0, self.X[k], self.N[k], -.006, .006, -h + .012, h - .012), yy - .001, yy + s * .004)
        if k < 2:
            for t in (L * .30, L * .62):
                c0, h = self._mid(k, t)
                if c0 is not None:
                    up = 1 if k == 0 else -1
                    self.slab("LIFTING EYE", "body", quad(c0, self.X[k], self.N[k], -.05, .05, up * (h - .02), up * (h + .030)), y + w - .06, y + w - .036)

    def _mid(self, k, t):
        """The middle line of section k at ``t`` metres from its root joint: (d, z), half thickness."""
        x = self.a.bones[k]
        if not x[1, 0] < t < x[-1, 0]:
            return None, None
        return self.on(k, (t, float(np.interp(t, x[:, 0], x[:, 1])))), float(np.interp(t, x[:, 0], x[:, 2]))

    # ------------------------------------------------------------------ a joint: cheeks, ram, rocker, links
    def links(self, k):
        """The linkage of joint k in drawn places, folded."""
        L = PA.linkage(self.a, k)
        W = np.column_stack([self.X[k - 1], self.N[k - 1]])
        at = lambda p: self.on(k - 1, p)                                       # noqa: E731
        return dict(G=at(L.G), R=at(L.R), Q=at(L.Q), M=at(L.M), P=at(L.P), e=W @ L.e, f=W @ L.f, unit=L.unit, L=L)

    def cheeks(self, k):
        """On section k - 1: the two plates that hold the hinge of section k, and the pin."""
        b, a, g = self.b, self.a, self.links(k)
        u, w = g["unit"], float(a.wide[k - 1])
        c, e, f = g["P"], g["e"], g["f"]
        r = .105 + .18 * u if k < a.n - 1 else .098
        spot = lambda p, q, h: (*(c + e * p * u + f * q * u), h)               # noqa: E731
        plate = m3.CrossSection.batch_boolean([hulls(np.array([(*c, r), spot(-.95, -.62, .40 * u), spot(-1.9, -.76, .27 * u)])), hulls(np.array([(*c, r), (*g["G"], .20 * u + .03), spot(-1.2, -.62, .38 * u)]))], m3.OpType.Add)
        holes = [(*(c + e * -1.02 * u + f * -.60 * u), .15 * u)]
        self.slab("BOOM CHEEK", "body", plate, w - .008, w + .009, holes, both=True)
        far = w + .020
        self.pin("BOOM PIN", c, -far, far, .040 + .10 * u, cap=.022 if k < a.n - 1 else .014)
        if b.near:
            self.pin("LINK PIN", g["G"], -w - .016, w + .016, .024 + .05 * u, cap=.014, n=10)
            self.pin("LINK PIN", g["M"], -w * .55, w * .55, .022 + .05 * u, n=10)
            ear = hulls(np.array([(*g["M"], .30 * u), spot(PA.RAM_AT[0] - .1, -.66, .30 * u)]))
            for s in (1, -1):
                self.slab("RAM BRACKET", "body", ear, s * w * .38, s * (w * .38 + .018))

    def moving(self, k):
        """The ram, its rod, the rocker and the link pair of joint k (nodes on section k - 1)."""
        b, a, g = self.b, self.a, self.links(k)
        L, u, w, q = g["L"], g["unit"], float(a.wide[k - 1]), float(self.q[k])
        inner = self.inside(k)
        val = lambda xs: float(np.interp(q, L.q, xs))                          # noqa: E731
        M, R, G, Q = g["M"], g["R"], g["G"], g["Q"]
        r = .185 * u
        v = (R - M) / np.hypot(*(R - M))
        n = lambda p: (float(p[0]), 0.0, float(p[1]))                          # noqa: E731
        home = float(np.hypot(*(R - M)))
        sign = lambda xs: float(xs[np.abs(xs).argmax()])                       # noqa: E731
        with b.move(f"ram_{k}", n(M), UP, sign(L.ram), val(L.ram)):
            gland = M + v * (home - 1.05 * u)
            b.pipe("RAM BARREL", "body", [n(M + v * .05 * u), n(gland)], r, 16)
            if b.near:
                self.pin("RAM EYE", M, -r * .8, r * .8, r * 1.05, "body", n=14)
                b.pipe("RAM GLAND", "steel", [n(gland - v * .10 * u), n(gland + v * .05 * u)], r * 1.10, 16)
                if b.close:
                    f = np.array([-v[1], v[0]])
                    f = f if f @ g["f"] < 0 else -f
                    for t in (.22, .92):
                        c = M + v * (home - 1.05 * u) * t
                        b.pipe("RAM PORT", "steel", [n(c + f * r * .8), n(c + f * r * 1.35)], .013, 8)
                    b.pipe("RAM PIPE", "steel", [n(M + v * (home - 1.05 * u) * .92 + f * r * 1.35), n(M + v * (home - 1.05 * u) * .22 + f * r * 1.35)], .008, 6)
            out = val(L.rod)
            with b.move(f"rod_{k}", n(M), "slide", (-v[0] * float(L.rod[-1]), 0.0, v[1] * float(L.rod[-1])), out / float(L.rod[-1])):
                b.pipe("RAM ROD", "chrome", [n(M + v * .55 * u), n(R)], r * .56, 14)
                if b.near:
                    self.pin("RAM ROD EYE", R, -r * .7, r * .7, r * .92, "steel", n=14)
        t = .009
        with b.move(f"rocker_{k}", n(G), UP, sign(L.rocker), val(L.rocker)):
            shape = hulls(np.array([(*G, .19 * u), (*((G + R) / 2 + (G - R)[::-1] * [-.06, .06]), .16 * u), (*R, .185 * u)]))
            for s in (1, -1):
                self.slab("BOOM ROCKER", "body", shape, s * (inner + .0055), s * (inner + .0055 + t))
            self.pin("LINK PIN", R, -inner - .026, inner + .026, .024 + .05 * u, cap=.012 if b.near else 0, n=10)
            with b.move(f"link_{k}", n(R), UP, sign(L.link), val(L.link)):
                shape = hulls(np.array([(*R, .175 * u), (*((R + Q) / 2), .13 * u), (*Q, .175 * u)]))
                for s in (1, -1):
                    self.slab("BOOM LINK", "body", shape, s * (inner + .0155), s * (inner + .0155 + t))
                self.pin("LINK PIN", Q, -inner - .026, inner + .026, .022 + .05 * u, cap=.012 if b.near else 0, n=10)

    def ear(self, k):
        """On section k: where the links pull. The last one, that lies beside, has a tube through the joint with an arm on it."""
        a, g = self.a, self.links(k)
        u, w = g["unit"], float(a.wide[k - 1])
        c, Q = g["P"], g["Q"]
        shape = hulls(np.array([(*c, .085 + .12 * u), (*Q, .19 * u)]))
        if k < a.n - 1:
            wi = self.inside(k)
            for s in (1, -1):
                self.slab("BOOM EAR", "body", shape, s * (wi - .024), s * (wi - .002))
        else:
            inner = self.inside(k)
            for s in (1, -1):
                self.slab("BOOM EAR", "body", shape, s * (inner - .022), s * (inner - .002))
            self.b.pipe("BOOM TUBE", "body", [(c[0], inner - .002, c[1]), (c[0], float(a.y[k]) - float(a.wide[k]) - .012, c[1])], .062 + .11 * u, 18)

    # ------------------------------------------------------------------ the concrete pipe
    def pipe_of(self, k):
        """The pipe of section k: from the joint's axis into its lane, along it, and back to the next joint's axis."""
        b, a = self.b, self.a
        y, last = self.lane(k), k == a.n - 1
        come = PA.LANES[1] if k == 0 else self.lane(k - 1)
        y0 = (come + y) / 2 if not last else -.62 + BEND
        c0, c1 = self.J[k], self.J[k + 1]
        y1 = (y + self.lane(k + 1)) / 2 if k < a.n - 2 else y - BEND            # (the last but one goes into the tube, towards the other side)
        way = [(c0[0], y0, c0[1])]
        bone = self.bones[k]
        way.append((c0[0], y, c0[1]))
        if len(bone) > 12:                                                      # a bent root: the pipe goes round with it
            for i in (2, 5):
                way.append((bone[i][0], y, bone[i][1]))
        elif last:
            way.append((bone[1][0], y, bone[1][1]))
        if last:
            e = self.X[k]
            tip = c1 + e * .10
            way += [(tip[0], y, tip[1])]
            y1 = y - BEND                                                       # out to the side, where the hose hangs on a swivel
        else:
            tip = c1
            way.append((c1[0], y, c1[1]))
        way.append((tip[0], y1, tip[1]))
        b.pipe("CONCRETE PIPE", self.pipe_mat, bow(b, way, BEND), PIPE_R, 16)
        across = np.array([0, 1.0, 0])
        clamp(b, self.pipe_mat, (c0[0], y0, c0[1]), across)
        # couplings and brackets along the straight run
        p, q = np.array(way[-3], float), np.array(way[-2], float)
        run = float(np.linalg.norm(q - p))
        v = (q - p) / run
        m = max(1, round(run / 3.1))
        for i in range(m + 1):
            t = min(max(run * i / m, .22), run - .24)
            clamp(b, self.pipe_mat, p + v * t, v)
        s = 1 if y > 0 else -1
        for i in range(m if m > 1 else 2):
            t = run * (i + .5) / (m if m > 1 else 2)
            c = p + v * t
            self.bracket(k, c, v, s)

    def bracket(self, k, c, v, s):
        """What holds the pipe to the section: a bent strap round it on an arm from the side plate."""
        b, a = self.b, self.a
        if not b.near:
            return
        w, y = float(a.wide[k]), float(a.y[k])
        side = y + s * (w - .012)
        x = float((np.array([c[0], c[2]]) - self.J[k]) @ self.X[k])
        mid, h = self._mid(k, x)
        if mid is None:
            return
        z = min(max(c[2], mid[1] - h + .03), mid[1] + h - .03)
        b.pipe("PIPE BRACKET", "body", [(c[0], side, z), (c[0], c[1] - s * (PIPE_R - .01), c[2])], .023, 10)
        if b.close:
            if abs(c[1] - side) > .16:                                          # a stay beside it, as far as there is a side plate
                x2 = x + .30
                mid2, h2 = self._mid(k, x2)
                if mid2 is not None:
                    b.pipe("PIPE BRACKET", "body", [(mid2[0], side, min(max(z, mid2[1] - h2 + .05), mid2[1] + h2 - .05)), (c[0] + v[0] * .03, c[1] - s * (PIPE_R + .03), c[2])], .016, 8)
            b.box("PIPE BRACKET FOOT", "body", (c[0] - .05, c[0] + .05), tuple(sorted((side - s * .002, side + s * .008))), (z - .035, z + .035), 0)
            b.pipe("PIPE STRAP", "steel", [c - v * .018, c + v * .018], PIPE_R + .010, 12)

    # ------------------------------------------------------------------ hydraulic hoses along the arm
    def bundle(self, k):
        """The hydraulic pipes along the side without the concrete pipe: held in blocks, a loop of hoses at each joint."""
        b, a = self.b, self.a
        many = a.n - 1 - k
        if not b.near or many < 1:
            return
        w = float(a.wide[k])
        L = float(a.long[k])
        x0, x1 = float(a.bones[k][3 if len(a.bones[k]) < 12 else 6][0]), L - 1.7 * float(a.tip[k])
        n = min(4, 2 * many) if b.close else 2
        off = [.036 * (i - (n - 1) / 2) for i in range(n)] if b.close else [0.0, .05]
        side = -(w + .030)
        for i, o in enumerate(off):
            pts = []
            for x in np.linspace(x0, x1, 3):
                c, _h = self._mid(k, x)
                if c is not None:
                    p = c + self.N[k] * (o - .18 * a.tip[k] * a.side[k + 1])
                    pts.append((p[0], side, p[1]))
            b.pipe("OIL PIPE", "steel" if b.close else "black", pts, .0100 if b.close else .02, 6)
        for x in np.arange(x0 + .3, x1, 1.45) if b.close else ():
            c, _h = self._mid(k, x)
            p = c - self.N[k] * (.18 * a.tip[k] * a.side[k + 1])
            self.slab("PIPE BLOCK", "black", quad(p, self.X[k], self.N[k], -.015, .015, off[0] - .020, off[-1] + .020), side - .014, side + .030)

    def loop(self, k, amount=3):
        """The hoses from section k - 1 to section k round the hinge: drawn at the opening it stands at, on the arm (they bend, so they belong to the section before)."""
        b, a = self.b, self.a
        if not b.close:
            return
        g = self.links(k)
        w = max(float(a.wide[k - 1]), .10) + .055
        c, u, e, f = g["P"], g["unit"], g["e"], g["f"]
        t = -a.side[k] * math.radians(self.q[k])
        R = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
        p0, m0 = c - e * 1.75 * u - f * .60 * u, c - e * .75 * u - f * .70 * u
        x = self.X[k]
        inside = self.a.side[k] * self.N[k]                                      # of the child, away from the section before
        q0 = R @ (x * 1.35 * u + inside * -.45 * u * (1 if k < a.n - 1 else 0)) + c
        q1 = R @ (x * .55 * u + inside * -.35 * u * (1 if k < a.n - 1 else 0)) + c
        way = (m0 + q1) / 2 - c
        way = c + (way / np.hypot(*way) if np.hypot(*way) > .05 else -f) * (.30 + .5 * u)
        for far_side in (0, 1):                                                  # most of them on the side of the oil pipes, some on the pipe's side
            for i in range(min(amount, 1 + a.n - k) if not far_side else 2):
                o = 1 if far_side else -1
                y = o * (w + .020 * (i % 3))
                s = .022 * (i // 3) + .012 * i + .05 * far_side
                b.hose([(p0[0], o * (float(a.wide[k - 1]) - .02), p0[1] + s), (m0[0], y, m0[1] + s), (way[0], y + o * .02, way[1] - s), (q1[0], y, q1[1] - s),
                        (q0[0], o * ((float(a.wide[k]) if k < a.n - 1 else w - .06) - .02), q0[1] - s)], .0125, "rubber", 4, k=4)

    # ------------------------------------------------------------------ the end hose
    def hang(self, q, hose=True):
        """How far the hose is turned from where it lies on the road (back along the last section), degrees: plumb when it is let go."""
        if not hose:
            return 0.0
        a = self.a
        off = a.angles(np.asarray(q, float))[-1] - a.angles(PA.folded(a))[-1]
        rest = math.atan2(-self.X[-1][1], -self.X[-1][0])
        return (math.degrees(-math.pi / 2 - off - rest) + 180) % 360 - 180

    def end(self):
        """The rubber hose on its swivel at the arm's end: tied along the last section on the road, plumb at work."""
        b, a = self.b, self.a
        k = a.n - 1
        e = self.X[k]
        c = self.J[k + 1] + e * .10
        y = self.lane(k) - BEND
        L = self.hose or min(3.0, float(a.long[k]) - 1.0)
        now = self.hang(self.q, self.hose > 0)
        far = 180.0 if self.hang(a.straight()) >= 0 else -180.0
        clamp(b, self.pipe_mat, (c[0], y, c[1]), (0, 1.0, 0))
        v = np.array([-e[0], 0, -e[1]])
        with b.move("end_hose", (float(c[0]), y, float(c[1])), UP, far, now):
            o = np.array([c[0], y - BEND, c[1]])
            s = o + v * BEND * 1.25
            b.pipe("HOSE ELBOW", self.pipe_mat, bow(b, [(c[0], y, c[1]), o, s], BEND), PIPE_R, 16)
            clamp(b, self.pipe_mat, s, v)
            m = 9 if b.close else 5
            at = lambda t: s + v * (L - BEND * 1.25) * t + np.array([0, .018 * math.sin(t * 5.2) * (self.hose > 0), 0])          # noqa: E731
            b.pipe("END HOSE", "rubber", [*([] if b.near else [np.array([c[0], y, c[1]])]), *(at(t) for t in np.linspace(0, 1, m))], .078, 16)       # (from far off the bend is too small to be kept: the hose begins at the pipe)
            if b.near:
                b.pipe("HOSE END", "steel", [at(1) - v * .07, at(1) + v * .004], .083, 16)
                b.pipe("HOSE MOUTH", "dark", [at(1) + v * .003, at(1) + v * .008], .062, 14)
                for t in (.25, .55, .85) if b.close else ():
                    b.pipe("HOSE BAND", "yellow_hose", [at(t) - v * .03, at(t) + v * .03], .080, 16)

    # ------------------------------------------------------------------ all of it
    def draw(self, inside=lambda: None, k=0):
        """Section k with everything that hangs on it."""
        b, a = self.b, self.a
        far = float(a.most[k]) * (1 if k == 0 else -int(a.side[k]))
        now = float(self.q[k]) * (1 if k == 0 else -int(a.side[k]))
        c = self.J[k]
        with b.move(f"boom_{k + 1}", (float(c[0]), 0.0, float(c[1])), UP, far, now):
            self.section(k)
            self.pipe_of(k)
            self.bundle(k)
            if k:
                self.ear(k)
            else:
                inside()
            if k < a.n - 1:
                self.cheeks(k + 1)
                self.moving(k + 1)
                self.loop(k + 1)
                self.draw(k=k + 1)
            else:
                self.end()


def followers(a: PA.Arm) -> dict:
    """What goes along with a joint by a table: {node: (the joint's node, its openings (degrees), the values: degrees, or metres for a rod)}."""
    out = {}
    _eye, _at, q, tilt, rod = PA.lifter(a)
    out["ram_a"] = ("boom_1", tuple(q), tuple(tilt))
    out["rod_a"] = ("boom_1", tuple(q), tuple(rod))
    for k in range(1, a.n):
        L = PA.linkage(a, k)
        for node, t in (("ram", L.ram), ("rod", L.rod), ("rocker", L.rocker), ("link", L.link)):
            out[f"{node}_{k}"] = (f"boom_{k + 1}", tuple(L.q), tuple(t))
    return out


__all__ = ["BEND", "Boom", "PIPE_R", "bow", "clamp", "followers", "hulls", "quad"]
