"""What trucks with an arm are built from (task 0894f): telescopes, legs with their feet, slewing rings, hydraulic rams between two points, sheaves, hooks, winches
with rope on them, energy chains, work baskets, straps and chains. ``Rig`` = ``_works.Works`` with these added; places are the same ``(d, y, z)``.

A telescope is drawn drawn in, one section inside the other, each a node of its own (``telescope``): section k slides out of section k−1 by the same stroke, and
what hangs on its head goes along. An angle about "y" is right-handed about +y: what points **forward** goes down with a positive one, what points to the rear goes up.
"""
from __future__ import annotations

import contextlib

from ..kit import FRONT, part, plate, weld
from ..parts import lamp_box, number_plate
from ._special import SUB, Shop  # noqa: F401
from ._works import DOWN, noise, Part, Works, circle, loft, math, np, onto, rect, rounded, tube, turn, up_lathe  # noqa: F401


def bend_line(w, h, low=.46, cut=.58):
    """The outline (y, z) of a boom section round its middle: flat on top, folded in at the bottom – ``low`` = the bottom's share of the width, ``cut`` = where it starts."""
    a, c, r = w / 2, h / 2, min(.05, .16 * w)
    k = c - h * cut
    return [(-a + r, c), (a - r, c), (a, c - r), (a, k), (a * .86, k - (k + c) * .52), (a * low, -c), (-a * low, -c), (-a * .86, k - (k + c) * .52), (-a, k), (-a, c - r)]


def box_line(w, h, r=.02):
    """The outline of a plain box beam."""
    a, c = w / 2, h / 2
    return [(-a + r, c), (a - r, c), (a, c - r), (a, -c + r), (a - r, -c), (-a + r, -c), (-a, -c + r), (-a, c - r)]


def scaled(o, t):
    """An outline of a boom section, ``t`` metres further in all round."""
    o = np.asarray(o, float)
    m = np.abs(o).max(0)
    return [tuple(p) for p in o * ((m - t) / m)]


class Rig(Works):
    def pipe(self, name, mat, pts, r, n=10, both=False, bend=0.0, **kw):
        """As in ``Works``; a radius for every point too (a hook gets thinner towards its tip)."""
        if np.ndim(r):
            Shop.pipe(self, name, mat, pts, r, n, both, bend, **kw)
        else:
            super().pipe(name, mat, pts, r, n, both, bend, **kw)

    # ------------------------------------------------------------------ telescopes
    def section(self, name, mat, outline, d0, d1, z, y=0.0, wall=.008):
        """One section of a boom: folded plate, open at both ends."""
        at = lambda o: [(y + a, z + c) for a, c in o]                                              # noqa: E731
        self.add(plate(name, mat, at(outline), FRONT, -d1, -d0, 0, holes=[at(scaled(outline, wall))] if self.near else ()))

    def collar(self, mat, outline, d, z, y=0.0, wide=.09, thick=.020, way=1, pads=True, name="BOOM COLLAR"):
        """The stiff ring round a section's end: a doubled plate, two ribs that carry it, the wear pads the next section runs on. ``way`` = to where the open end looks."""
        at = lambda o, k=0.0: [(y + a, z + c) for a, c in scaled(o, -k)]                          # noqa: E731
        n = lambda a, c: sorted((-a, -c))                                                          # noqa: E731
        self.add(plate(name, mat, at(outline, thick), FRONT, *n(d - way * wide, d), .003 if self.close else 0, holes=[at(outline, -.001)] if self.near else ()))
        if not self.close:
            return
        self.add(plate(name, mat, at(outline, thick + .016), FRONT, *n(d - way * wide * .30, d - way * wide * .16), .002, holes=[at(outline, thick - .001)]))
        w, h = np.abs(np.asarray(outline)).max(0)
        for s in (1, -1):
            for q in (.18, -.10) if pads else ():
                self.box("WEAR PAD", "plate_white", (d - way * .05, d + way * .006), (y + s * (w - .020), y + s * (w - .006)), (z + h * q, z + h * (q + .36)), 0)
                self.bolts([(d - way * wide * .62, y + s * (w + thick), z + h * (q + .18))], "y" if s > 0 else "y", .010)

    def telescope(self, node, sections, z, y=0.0, stroke=0.0, out=0.0, way=1, mats=("body",), name="BOOM", collars=True, tip=None, marks=False):
        """``sections`` = [(outline, from, to)] from the outer one in, ``to`` = the open end; they slide ``stroke`` metres each towards ``way`` (1 = to the rear, −1 = forward),
        now ``out`` (0 … 1) of it. Nodes ``node_2`` …; ``tip()`` draws what hangs on the last one. The first section belongs to what it is drawn in."""
        def one(k):
            o, d0, d1 = sections[k]
            mat = mats[min(k, len(mats) - 1)]
            self.section(name if k == 0 else name + " INNER", mat, o, min(d0, d1), max(d0, d1), z, y)
            if k < len(sections) - 1:
                if collars and self.near:
                    self.collar(mat, o, d1, z, y, way=way, name=name + " COLLAR" if k == 0 else name + " INNER COLLAR")
                if marks and self.close and k:
                    w, h = np.abs(np.asarray(o)).max(0)
                    for s in (1, -1):                                                              # a red line: so far and no further
                        self.box("STROKE MARK", "red_hose", (d1 - way * .55, d1 - way * .51), (y + s * (w - .001), y + s * (w + .001)), (z - h * .1, z + h * .6), 0)
                with self.move(f"{node}_{k + 2}", (0, 0, 0), "slide", (-way * stroke, 0, 0), out):
                    one(k + 1)
            elif tip:
                tip()
        one(0)

    # ------------------------------------------------------------------ rams
    def cylinder(self, p, q, r=.05, rod=.55, stroke=None, mat="body", stages=1, both=False, side=None, ports=True):
        """A ram from p to q. ``stroke`` = its shortest length: the barrel is that long less its eyes, and the rest is rod. Forks and pins at both ends."""
        a, e = np.asarray(p, float), np.asarray(q, float)
        L = float(np.linalg.norm(e - a))
        u = (e - a) / L
        short = min(stroke or L * .72, L)
        body = max(.2 * L, short - 2.2 * r)
        m = a + u * body
        side = np.asarray(side if side is not None else ((0, 1.0, 0) if abs(u[1]) < .7 else (1.0, 0, 0)), float)
        self.pipe("RAM BARREL", mat, [a + u * r * .9, m], r, 16, both)
        if stages == 2 and L - body > .35 * body:
            k = m + (e - m) * .52
            self.pipe("RAM ROD", "chrome", [m, k], r * .80, 14, both)
            if self.near:
                self.pipe("RAM GLAND", "steel", [k - u * .05, k + u * .012], r * .86, 14, both)
            self.pipe("RAM ROD", "chrome", [k, e - u * r * .8], r * rod, 12, both)
        else:
            self.pipe("RAM ROD", "chrome", [m, e - u * r * .8], r * rod, 12, both)
        if not self.near:
            return
        self.pipe("RAM GLAND", "steel", [m - u * min(.07, 1.2 * r), m + u * .012], r * 1.12, 16, both)
        for c, w in ((a, r), (e, r)):
            self.pipe("RAM EYE", "steel", [c - side * w * .72, c + side * w * .72], w * .95, 14, both)
            self.pipe("RAM PIN", "steel", [c - side * w * 1.35, c + side * w * 1.35], w * .48, 12, both)
        if self.close and ports:
            v = np.cross(u, side)
            for t in (r * 2.0, body - r * 1.9):
                c = a + u * t + v * r
                self.pipe("RAM PORT", "steel", [c - v * .01, c + v * .035], .013, 8, both)
            f = [a + u * r * 2.0 + v * (r + .03), a + u * r * 3.2 + v * (r + .045), a + u * (body - r * 3.0) + v * (r + .045), a + u * (body - r * 1.9) + v * (r + .03)]
            self.pipe("RAM PIPE", "steel", f, .007, 6, both, bend=.03)

    def lugs(self, name, mat, at, foot, r, gap, t=.018, y=0.0, both=False, pin=True):
        """Two plates that hold a pin: round about ``at`` (d, z), as wide as ``foot`` = [(d, z), (d, z)] where they are welded on; ``gap`` = free between them."""
        o = hull([at], r, foot)
        for s in (1, -1):
            a, c = sorted((y + s * gap / 2, y + s * (gap / 2 + t)))
            self.sheet(name, mat, o, "side", a, c, .002, both=both)
        if pin:
            w = gap / 2 + t + .012
            self.pipe("PIN", "steel", [(at[0], y - w, at[1]), (at[0], y + w, at[1])], r * .46, 14, both)
            if self.close:
                self.box("PIN KEEPER", "steel", (at[0] - r * .16, at[0] + r * .16), (y + w - .012, y + w - .004), (at[1] + r * .30, at[1] + r * .78), .002, both=both)

    # ------------------------------------------------------------------ hoses
    def bundle(self, pts, n=4, r=.014, step=None, across=(0, 1.0, 0), mat="rubber", ties=0):
        """``n`` hoses side by side along the same way; ``ties`` = clips that hold them together."""
        a = np.asarray(across, float)
        step = step or 2.15 * r
        P = np.asarray(pts, float)
        if not self.close:
            if self.near:
                self.pipe("HOSES", mat, [tuple(p) for p in P], r * 1.6, 5, spline=2)
            return
        for k in range(n):
            self.pipe("HOSE", mat, [tuple(p + a * (k - (n - 1) / 2) * step) for p in P], r, 7, spline=5)
        for t in np.linspace(.12, .88, ties) if ties else ():
            i = min(int(t * (len(P) - 1)), len(P) - 2)
            c = P[i] + (P[i + 1] - P[i]) * (t * (len(P) - 1) - i)
            w = a * (n * step / 2 + .006)
            self.beam("HOSE CLIP", "black", tuple(c - w), tuple(c + w), .024, 2.7 * r, .004)

    def duct(self, pts, r=.05, mat="black"):
        """A ribbed hose guard: thick, with rings all along it."""
        if not self.near:
            return
        self.pipe("HOSE GUARD", mat, pts, r, 12, spline=8 if self.close else 3)
        if self.close:
            from ..kit import tube as line
            path = line("x", mat, [(-d, y, z) for d, y, z in pts], .001, 3, spline=10).V
            P = path[: 3 * (len(path) // 3)].reshape(-1, 3, 3).mean(1)[1:-1]
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
            for q in np.arange(.02, s[-1], .034):
                c = np.array([np.interp(q, s, P[:, i]) for i in range(3)])
                u = np.array([np.interp(q + .01, s, P[:, i]) for i in range(3)]) - c
                if np.linalg.norm(u) > 1e-6:
                    u = u / np.linalg.norm(u)
                    self.pipe("HOSE GUARD", mat, [(-c[0] + u[0] * .007, *(c[1:] - u[1:] * .007)), (-c[0] - u[0] * .007, *(c[1:] + u[1:] * .007))], r * 1.10, 4)

    def energy_chain(self, d0, d1, y, z, wide=.075, high=.055, tray="galv"):
        """The black chain that carries the hoses along a boom: link beside link in its tray."""
        if not self.near:
            return
        self.box("CHAIN TRAY", tray, (d0, d1), (y - wide / 2 - .008, y + wide / 2 + .008), (z - .006, z), 0)
        self.box("CHAIN TRAY", tray, (d0, d1), (y + math.copysign(wide / 2 + .004, y), y + math.copysign(wide / 2 + .008, y)), (z, z + high * .55), 0)
        if not self.close:
            self.box("CHAIN LINK", "black", (d0 + .02, d1 - .02), (y - wide / 2, y + wide / 2), (z, z + high), 0)
            return
        for d in np.arange(d0 + .02, d1 - .07, .064):
            self.box("CHAIN LINK", "black", (d, d + .056), (y - wide / 2, y + wide / 2), (z, z + high), .008)

    # ------------------------------------------------------------------ legs
    def pad(self, d, y, z, wide=.46, mat="black"):
        """The plate a foot stands on, its two grips; ``z`` = its underside."""
        self.box("LEG PAD", mat, (d - wide / 2, d + wide / 2), (y - wide / 2, y + wide / 2), (z, z + .045), .02)
        for s in (1, -1) if self.close else ():
            self.pipe("PAD GRIP", "yellow_hose", [(d - .06, y + s * (wide / 2 - .01), z + .030), (d - .05, y + s * (wide / 2 + .035), z + .030), (d + .05, y + s * (wide / 2 + .035), z + .030), (d + .06, y + s * (wide / 2 - .01), z + .030)], .007, 6)

    def leg(self, node, d, s, y, z, top, ground, out=0.0, down=0.0, reach=1.2, beam=(.15, .19), post=.16, mat="body", beam_mat=None, rest=.30, on=None, tape=True, lamp=None, pad=.26, plates=.46):
        """A supporting leg on side ``s``: a beam that slides out of its box, a post at its end, a foot that comes down out of it.

        ``plates`` = the size of the plate that is laid under it when it stands. ``y`` = the post's middle with the beam in, ``z`` = the beam's middle, ``top`` = the post's top, ``ground`` = the road's height, ``rest`` = how high the foot is
        carried. ``out``, ``down`` 0 … 1. Nodes: ``node`` (beam) and ``node``_foot. ``on`` = what it hangs on."""
        w, h = beam
        beam_mat = beam_mat or mat
        with self.move(node, (d, 0, 0), "slide", (0, s * reach, 0), out):
            self.box("LEG BEAM", beam_mat, (d - w / 2, d + w / 2), tuple(sorted((s * (y - 1.75), s * (y - post * .4)))), (z - h / 2, z + h / 2), .010)
            low = z - h / 2 - .10
            o = rounded(rect(-post / 2, -post / 2, post / 2, post / 2, 0), .018, 3 if self.close else 1)
            f = lambda m: [(d + a * m, s * y + c * m) for a, c in o]                               # noqa: E731
            self.sheet("LEG POST", mat, f(1.0), "top", low, top, .002)
            if self.near:
                self.sheet("LEG POST FOOT", mat, f(1.16), "top", low - .004, low + .035, .002)
                self.sheet("LEG POST CAP", "black", f(.92), "top", top, top + .010, .002)
                for q in (1, -1):                                                                  # the webs between beam and post
                    self.sheet("LEG WEB", mat, [(s * (y - post / 2 + .002), z + h / 2), (s * (y - post / 2 + .002), min(top - .03, z + h / 2 + .20)), (s * (y - post / 2 - .15), z + h / 2)], "front", d + q * w * .32 - .006, d + q * w * .32 + .006)
            if tape and self.near:
                t = post * .42
                a = s * (y + post / 2)
                hi = top - .03
                self.stripes("side", (d - t, d + t), (max(low + .05, hi - .50), hi), a, step=.085, lean=s, out=s)
            if lamp:
                self.leg_lamp(d, s * (y + post / 2), (top + low) / 2 - .06 if not tape else low + .02, s, lamp)
            if self.close:
                for q in (0, 1):
                    self.hose([(d - .03 + .06 * q, s * (y - post / 2 - .012), top - .06), (d - .03 + .06 * q, s * (y - post / 2 - .05), top - .20), (d - .03 + .06 * q, s * (y - post / 2 - .16), z + h / 2 + .03),
                               (d - .03 + .06 * q, s * (y - post / 2 - .42), z + h / 2 + .012)], .008)
            up = ground + rest                                                                    # the pad's underside while it drives
            k = .045 if plates else 0.0
            with self.move(node + "_foot", (d, s * y, up), "slide", (0, 0, k - rest), down):
                self.pipe("LEG ROD", "chrome", [(d, s * y, up + .11), (d, s * y, min(top - .06, low + rest + .10))], post * .30, 16)
                self.lathe("LEG FOOT", "steel", [(0, .045), (post * .72, .045), (post * .78, .06), (post * .60, .085), (post * .42, .12), (post * .40, .16), (0, .16)], (d, s * y, up), "z", 20)
                self.box("LEG SHOE", "steel", (d - pad / 2, d + pad / 2), (s * y - pad / 2, s * y + pad / 2), (up, up + .022), .008)
        if plates and down >= 1:                                                                  # the plate the crew lays under the foot
            self.pad(d, s * (y + reach * out), ground - .001, plates)
        if on:
            self.doors[node] = _on(self.doors[node], on)
        self.doors[node + "_foot"] = _on(self.doors[node + "_foot"], node)

    def leg_lamp(self, d, y, z, s, name):
        """The small amber lamp on a leg, so that nobody walks into it."""
        self.box("LEG LAMP CASE", "black", (d - .045, d + .045), tuple(sorted((y - s * .002, y + s * .014))), (z - .025, z + .025), .006)
        self.lamp("LEG LAMP", name, "side_marker", (.070, .010, .034), (-d, y + s * .017, z), (0, s, 0), .004, "lens_amber")

    # ------------------------------------------------------------------ what turns
    def slew_ring(self, d, z, r=.46, high=.10, bolts=28, mat="steel", y=0.0):
        """A slewing ring: the toothed outer race, the inner one that turns, a bolt head beside the other on top."""
        self.lathe("SLEW RING", mat, [(0, 0), (r, 0), (r, high * .52), (r * .965, high * .56), (r * .965, high * .60), (r * .93, high * .60), (r * .93, high), (0, high)], (d, y, z), "z", 44)
        if self.close:
            n = 64
            a = np.linspace(0, 2 * math.pi, 4 * n, endpoint=False)
            k = np.where((np.arange(4 * n) % 4) < 2, r * 1.022, r * .995)
            self.sheet("SLEW TEETH", mat, [(d + q * math.cos(t), y + q * math.sin(t)) for q, t in zip(k, a)], "top", z + high * .06, z + high * .46, holes=[circle(d, y, r * .97, 48)])
            self.bolts([(d + r * .89 * math.cos(t), y + r * .89 * math.sin(t), z + high) for t in np.linspace(0, 2 * math.pi, bolts, endpoint=False)], "z", .013)

    def slew_drive(self, d, y, z, high=.30):
        """The gearbox that turns a ring, its motor on top."""
        self.lathe("SLEW GEAR", "castiron", [(0, 0), (.095, 0), (.10, .02), (.10, .10), (.085, .12), (.085, .17), (.062, .19), (0, .19)], (d, y, z), "z", 20)
        self.lathe("SLEW MOTOR", "black", [(0, .19), (.062, .19), (.066, .21), (.066, high - .02), (.050, high), (0, high)], (d, y, z), "z", 16)
        self.hose([(d + .05, y, z + high - .05), (d + .14, y, z + high - .02), (d + .18, y, z + high * .5), (d + .14, y, z + .04)], .010)

    # ------------------------------------------------------------------ rope
    def sheave(self, at, r=.15, wide=.05, axis="y", mat="castiron", hub=True):
        """A rope pulley with a real groove, its hub and lightening holes."""
        self.lathe("SHEAVE", mat, [(r * .30, -wide * .30), (r * .78, -wide * .16), (r * .84, -wide / 2), (r, -wide / 2), (r * 1.0, -wide * .40), (r * .86, 0), (r, wide * .40), (r, wide / 2), (r * .84, wide / 2), (r * .78, wide * .16), (r * .30, wide * .30)], at, axis, 28)
        if hub and self.near:
            self.lathe("SHEAVE HUB", "steel", [(0, -wide * .62), (r * .30, -wide * .62), (r * .32, 0), (r * .30, wide * .62), (0, wide * .62)], at, axis, 16)

    def rope(self, pts, r=.010, mat="galv", bend=.0):
        self.pipe("ROPE", mat, pts, r, 8, bend=bend)

    def rope_drum(self, at, r, wide, rope=.014, layers=2, flange=None, mat="galv", bare=.0):
        """A winch drum across the truck with its rope wound turn beside turn: rounds with grooves between them; ``bare`` = the share of the last layer not wound."""
        d, y, z = at
        top = r + rope * (layers - .5)
        f = flange or top + 2.2 * rope
        for s in (1, -1):
            self.lathe("DRUM FLANGE", "steel", [(r * .6, s * wide / 2), (f, s * wide / 2), (f, s * (wide / 2 + .014)), (r * .6, s * (wide / 2 + .014))], at, "y", 32)
        if not self.near:
            self.lathe("ROPE ON DRUM", mat, [(0, -wide / 2), (top, -wide / 2), (top, wide / 2), (0, wide / 2)], at, "y", 14)
            return
        if not self.close:
            self.lathe("ROPE ON DRUM", mat, [(0, -wide / 2), (top, -wide / 2), (top, wide / 2), (0, wide / 2)], at, "y", 20)
            return
        n = max(3, int(wide / rope))
        p = wide / n
        prof = [(r * .6, -wide / 2)]
        for k in range(n):
            q = top - (rope * .93 if k > n * (1 - bare) else 0.0)
            c = -wide / 2 + k * p
            prof += [(q - .42 * rope, c + .001), (q - .10 * rope, c + p * .24), (q, c + p * .5), (q - .10 * rope, c + p * .76)]
        prof += [(top - .42 * rope, wide / 2 - .001), (r * .6, wide / 2)]
        self.lathe("ROPE ON DRUM", mat, prof, at, "y", 22, angle=62)
        _ = (d, y, z)

    def winch(self, d, y, z, wide=.36, r=.085, high=.34, rope=.012, mat="body", motor=1, layers=2, base="chassis"):
        """A hydraulic winch: its bed, two cheeks with ties between them, the drum with its rope, the gearbox on one side, the motor and its hoses, a roller that keeps
        the rope down."""
        zc = z + high * .52
        self.box("WINCH BASE", base, (d - .20, d + .20), (y - wide / 2 - .07, y + wide / 2 + .07), (z, z + .016), .003)
        for s in (-1, 1):
            q = y + s * (wide / 2 + .028)
            self.sheet("WINCH CHEEK", mat, rounded([(d - .19, z + .014), (d + .19, z + .014), (d + .17, z + high * .62), (d + .08, z + high), (d - .08, z + high), (d - .17, z + high * .62)], .035, 4 if self.close else 1), "side", q - .009, q + .009, .002)
            if self.near:
                self.box("WINCH FOOT", mat, (d - .19, d + .19), (q - .009, q + s * .05) if s > 0 else (q + s * .05, q + .009), (z + .014, z + .028), 0)
                self.bolts([(d + a, q + s * .03, z + .028) for a in (-.14, 0, .14)], "z")
        for a, c in ((.145, high * .60), (-.145, high * .60), (0, high * .90)) if self.near else ():
            self.pipe("WINCH TIE", "steel", [(d + a, y - wide / 2 - .02, z + c), (d + a, y + wide / 2 + .02, z + c)], .012, 8)
        self.rope_drum((d, y, zc), r, wide, rope, layers, bare=.3)
        k = y + motor * (wide / 2 + .036)
        f = lambda prof: [(a, motor * c) for a, c in prof]                                         # noqa: E731
        self.lathe("WINCH GEAR", "castiron", f([(0, 0), (r * 1.55, 0), (r * 1.6, .02), (r * 1.6, .075), (r * 1.35, .095), (r * 1.3, .13), (r * .9, .15), (0, .15)]), (d, k, zc), "y", 26)
        self.lathe("WINCH MOTOR", "black", f([(0, .15), (.058, .15), (.062, .165), (.062, .27), (.045, .29), (0, .29)]), (d, k, zc), "y", 16)
        if self.close:
            self.bolts([(d + r * 1.42 * math.cos(t), k + motor * .096, zc + r * 1.42 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)], r=.008)
            for q in (.19, .24):
                self.hose([(d, k + motor * q, zc + .055), (d + .02, k + motor * q, zc + .12), (d + .16, k + motor * (q - .04), zc + .10), (d + .22, k + motor * (q - .10), z + .05), (d + .22, k + motor * (q - .30), z + .02)], .010)
        return zc

    def hook(self, at, size=1.0, mat="red_hose", y_turn=0.0):
        """A swivel hook with its latch, hanging from ``at``."""
        k = size
        with self.set_at(at, turn("z", y_turn)):
            self.lathe("HOOK SHANK", mat, [(0, 0), (.030 * k, 0), (.045 * k, -.03 * k), (.048 * k, -.08 * k), (.030 * k, -.10 * k), (.026 * k, -.15 * k), (0, -.15 * k)], (0, 0, 0), "z", 16)
            a = np.radians(np.linspace(88, -200, 18 if self.close else 9))
            P = [(.078 * k * math.cos(q), 0, (-.235 + .083 * math.sin(q)) * k) for q in a]
            if self.near:
                self.pipe("HOOK", mat, P, np.interp(np.linspace(0, 1, len(P)), [0, .10, .55, 1], [.022 * k, .027 * k, .036 * k, .012 * k]), 12)
                self.beam("HOOK LATCH", "galv", (.012 * k, 0, -.165 * k), (-.070 * k, 0, -.215 * k), .020 * k, .008 * k)
            else:
                self.pipe("HOOK", mat, P[::4], .03 * k, 6)

    def chain(self, pts, r=.008, mat="galv", name="CHAIN"):
        """A chain along points, link by link; from 5 m a bar."""
        P = np.asarray(pts, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        if not self.close:
            if self.near:
                self.pipe(name, mat, [tuple(p) for p in P], 1.3 * r, 5)
            return
        long = 5.2 * r
        n = max(1, round(s[-1] / (long * .80)))
        for k in range(n):
            c, e = (np.array([np.interp(q, s, P[:, i]) for i in range(3)]) for q in (s[-1] * k / n, s[-1] * min(1, (k + 1) / n)))
            u = (e - c) / max(1e-9, np.linalg.norm(e - c))
            m, F = (c + e) / 2, onto((-u[0], u[1], u[2]))
            a = np.linspace(0, 2 * math.pi, 9)[:-1]
            w = [(long * .36 * math.copysign(abs(math.cos(t)) ** .8, math.cos(t)), 1.25 * r * math.sin(t), 0) for t in a]
            R = F @ turn("x", 90.0 * (k % 2) + 20)
            self.add(tube(name, mat, np.array(w) @ R.T + [-m[0], m[1], m[2]], r * .5, 5, closed=True))

    # ------------------------------------------------------------------ what is carried or towed
    def car(self, kind, d0, z, paint="car_white", y=0.0):
        """A car of no make, its nose forward at ``d0``, on ``z``: ``core/car_park_cars``' shape until the vehicles' own cars are there (task 0836e3; then this one function
        changes). -> (length, front axle, rear axle from its nose, wheel radius, half the track's outer width)."""
        from ... import car_park_cars as C, car_park_shapes as S
        long, wide, high, a0, a1, r, sill, belt, _posts = C.CARS[kind][:9]
        cx = -(d0 + long / 2)
        if not self.near:
            w = wide / 2 - .04
            self.sheet("CAR", paint, [(d0 + .02, z + .30), (d0, z + .62), (d0 + long * .26, z + .92), (d0 + long * .44, z + high), (d0 + long * .84, z + high - .04), (d0 + long, z + .95), (d0 + long - .02, z + .30)], "side", y - w, y + w)
            return long, a0, a1, r, wide / 2
        m = C.shape(kind, self.close)
        mats = {"paint": paint, "panel": "black", "glass": "frit", "tyre": "rubber", "rim": "alu", "lamp": "glass", "plate": "plate_white", "red": "lens_red"}
        got = {}
        for P, k, smooth in zip(m.co, m.mat, m.smooth):
            V, T = got.setdefault((S.KINDS[k], bool(smooth)), ([], []))
            n = len(V)
            V += [tuple(p) for p in P]
            T += [(n, n + i, n + i + 1) for i in range(1, len(P) - 1)]
        for (k, smooth), (V, T) in got.items():
            V, T = weld(np.array(V, float) + [cx, y, z], np.array(T, int), 1e-4)
            self.add(part("CAR " + k.upper(), mats.get(k, "dark"), V, T, 50 if smooth else 20))
        _ = (sill, belt)
        return long, a0, a1, r, wide / 2

    def towed(self, kind, d, lift, ground, paint="car_white"):
        """A car whose front wheels are carried behind the truck: their middle at ``d``, ``lift`` above the road; it rolls on its rear ones. -> (wheel radius, half its width)."""
        from ...car_park_cars import CARS
        a0, a1 = CARS[kind][3:5]
        t = math.asin(lift / (a1 - a0))
        with self.set_at((d + (a1 - a0) * math.cos(t), 0, ground), turn("y", -math.degrees(t))):
            got = self.car(kind, -a1, 0.0, paint)
        return got[3], got[4]

    # ------------------------------------------------------------------ the road lamps of a body that hangs over the frame's end
    def road_lamps(self, d, z, y=.90, plate_y=0.0, plate_z=None, plate_d=None, step=.105, back=None):
        """Stop, tail, turn and reversing lamp in a housing on each side (its middle at ``y``), reflectors, the fog lamp, the number plate with its lamp; faces at ``d``."""
        c = [y + step * k for k in (-1.5, -.5, .5, 1.5)]
        self.box("REAR LAMP HOUSING", "black", (d - .062, d), (c[0] - .062, c[-1] + .062), (z - .064, z + .064), .014, 2, both=True)
        for q, nm, kind, mat, fn in ((c[0], "reverse.L", "reversing", "lens_white", ""), (c[1], "stop.L", "stop", "lens_red", ""), (c[2], "tail.L", "tail", "lens_red", ""), (c[3], "turn_rear.L", "indicator", "lens_amber", "left")):
            self.lamp("REAR LAMP", nm, kind, (.012, .092, .098), (-(d + .005), q, z), (-1, 0, 0), .004 if self.close else 0, mat, both=True, function=fn)
            for k in (-.03, -.01, .01, .03) if self.close else ():
                self.box("REAR LAMP LINE", mat, (d + .010, d + .0132), (q - .036, q + .036), (z + k - .0025, z + k + .0025), .001, both=True)
        p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.010, .10, .045), (-(d - .02), c[-1] - .02, z - .092), (-1, 0, 0), .004 if self.close else 0)
        self.pair([p], [q])
        self.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.03, .10, .07), (-(d - .01), c[0] + .02, z - .104), (-1, 0, 0), .006 if self.close else 0, "lens_red")
        pz, pd = z if plate_z is None else plate_z, d if plate_d is None else plate_d
        self.add(*number_plate(np.array([-(pd + .012), plate_y, pz]), np.array([-1.0, 0, 0])))
        self.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .006), (-(pd + .05), plate_y, pz + .072), (0, 0, -1), .002 if self.close else 0, "white_lamp")
        self.box("PLATE LAMP HOUSING", "black", (pd, pd + .065), (plate_y - .09, plate_y + .09), (pz + .075, pz + .095), .005)
        if back is not None:                                               # what carries them: a bar across behind them
            self.box("LAMP BAR", "black", (d - .11, d - .062), (-c[-1] - .02, c[-1] + .02), (z - .03, z + .03), .005)

    # ------------------------------------------------------------------ small things
    def ratchet(self, at, way=(1.0, 0, 0), mat="galv"):
        """A ratchet of a lashing strap: two cheeks, the handle, the bolt the strap winds on."""
        if not self.near:
            return
        with self.set_at(at, onto((-way[0], way[1], way[2]))):
            for s in (1, -1):
                self.box("RATCHET", mat, (-.07, .07), (s * .028 - .002, s * .028 + .002), (0, .035), .001)
            self.pipe("RATCHET BOLT", "steel", [(.03, -.032, .018), (.03, .032, .018)], .011, 8)
            self.box("RATCHET HANDLE", mat, (-.13, -.02), (-.024, .024), (.030, .042), .004)

    def strap(self, pts, wide=.045, mat="strap", thick=.004):
        """A woven strap lying along points; ``wide`` across it (level)."""
        if self.near:
            P = np.asarray(pts, float)
            up = np.zeros_like(P)
            t = np.gradient(P, axis=0)
            t[:, 0] *= -1
            side = np.cross(t, [0, 0, 1.0])
            side = np.where(np.linalg.norm(side, axis=1, keepdims=True) < 1e-6, [0, 1.0, 0], side)
            side /= np.linalg.norm(side, axis=1, keepdims=True)
            up = np.cross(side, t)
            up /= np.linalg.norm(up, axis=1, keepdims=True)
            Q = P * [-1, 1, 1]
            rings = np.stack([Q + side * wide / 2 + up * thick, Q - side * wide / 2 + up * thick, Q - side * wide / 2, Q + side * wide / 2], 1)
            self.add(loft("STRAP", mat, rings, True, 30))

    def shackle(self, at, r=.03, mat="galv"):
        """A bow shackle hanging from ``at`` with its pin across."""
        if not self.close:
            return
        a = np.radians(np.linspace(-150, 330 - 360 - 0, 10))
        d, y, z = at
        P = [(d, y + r * 1.1 * math.cos(t), z - 1.5 * r + r * 1.2 * math.sin(t)) for t in np.linspace(math.radians(-35), math.radians(-145), 9)]
        self.pipe("SHACKLE", mat, [(d, y + r * .8, z), *P, (d, y - r * .8, z)], r * .30, 8)
        self.pipe("SHACKLE PIN", "steel", [(d, y - r * 1.15, z), (d, y + r * 1.3, z)], r * .34, 8)
        _ = a

    def levers(self, d, y, z, n=6, look="y", step=.055, high=.15, lamp=False):
        """A valve block with its row of levers under a turned-up plate: what a man works the machine with. The levers stand up."""
        n0 = len(self.out)
        w = n * step + .06
        self.block("VALVE BLOCK", "castiron", (.12, w, .11), (-.03, 0, .055), .008, 1)
        for k in range(n):
            q = (k - (n - 1) / 2) * step
            if self.near:
                self.add(tube("LEVER", "steel", [(-.01, q, .10), (.02, q, .10 + high)], .006, 6))
                self.add(up_lathe("LEVER KNOB", "red_hose" if k in (0, n - 1) else "black", [(0, .034), (.011, .030), (.015, .018), (.010, .002), (0, 0)], 12 if self.close else 6).moved(turn("y", -80), (.02, q, .10 + high - .004)))
            if self.close:
                self.block("VALVE SPOOL", "steel", (.05, .030, .030), (.045, q, .05), .004, 1)
                self.add(tube("VALVE HOSE", "rubber", [(-.09, q, .08), (-.14, q, .07), (-.17, q, -.02), (-.16, q, -.14)], .010, 6, spline=4))
        self.block("LEVER PLATE", "alu", (.004, w, .06), (.052, 0, .13), .001, 1)
        R = {"y": turn("z", 90), "-y": turn("z", -90), "-x": turn("z", 180), "x": np.eye(3)}[look]
        self.out[n0:] = [s.moved(R, (-d, y, z)) for s in self.out[n0:]]

    def grease(self, d0, d1, y, z, wide=.05, name="GREASE"):
        """Old grease where one section runs in the other."""
        if self.close:
            for k, d in enumerate(np.arange(d0, d1, .17)):
                self.box(name, "grease", (d, d + .11 + .04 * (k % 3)), (y - wide / 2 + .008 * (k % 2), y + wide / 2), (z, z + .002), .001)

    def chequer(self, d, y, z, mat="alu", pitch=.034, both=False):
        """As in ``Works``, its lenses flatter: high ones on a wide pitch mirror the dark ground and read as holes."""
        n0 = len(self.out)
        super().chequer(d, y, z, mat, pitch, both)
        for p in self.out[n0:]:
            p.V[:, 2] = z + .0004 + (p.V[:, 2] - z) * .45                         # a hair above the plate: their undersides in its plane come out black
            p.N = p.N * (.45, .45, 1)
            p.N = p.N / np.linalg.norm(p.N, axis=1, keepdims=True)

    def thick_hose(self, pts, r=.045, mat="rubber", clamps=0, ends=True):
        """A smooth thick hose through the points: round, clamps round it, a coupling at both ends."""
        self.pipe("THICK HOSE", mat, pts, r, 16 if self.close else 7, spline=7 if self.close else 3)
        P = np.asarray(pts, float)
        if self.close:
            from ..kit import tube as line
            V = line("x", mat, [(-d, y, z) for d, y, z in pts], .001, 3, spline=10).V
            V = V[: 3 * (len(V) // 3)].reshape(-1, 3, 3).mean(1)
            for t in np.linspace(.12, .88, clamps) if clamps else ():
                i = int(t * (len(V) - 2))
                u = (V[i + 1] - V[i]) / max(1e-9, np.linalg.norm(V[i + 1] - V[i])) * .018
                c = V[i]
                self.pipe("HOSE CLAMP", "galv", [(-(c - u)[0], *(c - u)[1:]), (-(c + u)[0], *(c + u)[1:])], r * 1.10, 16)
        if ends and self.near:
            for a, c in ((P[0], P[1]), (P[-1], P[-2])):
                u = (c - a) / np.linalg.norm(c - a)
                self.pipe("HOSE COUPLING", "steel", [tuple(a - u * .01), tuple(a + u * .06)], r * 1.18, 14)

    def dirt(self, mat, d, y, z, amount=.35, size=.12, run=1.0, where=None, thick=.002, out=1, seed=1, name=None):
        """What sticks to a flat face at work – tar, paint, mud – as spots with round edges: one of ``d``, ``y``, ``z`` is a number (the face), the others go from – to;
        ``out`` = the way it looks. ``run`` > 1: streaks that run down (to the rear on a floor). ``where(u, v)`` 0 … 1: u from the top down (from the front back), v across."""
        if not self.close:
            return
        d, y, z = (tuple(q) if np.ndim(q) else q for q in (d, y, z))
        if not np.ndim(z):
            at, lu, lv, N = (lambda u, v: (-(d[0] + u * (d[1] - d[0])), y[0] + v * (y[1] - y[0]), z + 0 * u)), d[1] - d[0], y[1] - y[0], (0, 0, out)
        elif not np.ndim(y):
            at, lu, lv, N = (lambda u, v: (-(d[0] + v * (d[1] - d[0])), y + 0 * u, z[1] - u * (z[1] - z[0]))), z[1] - z[0], d[1] - d[0], (0, out, 0)
        else:
            at, lu, lv, N = (lambda u, v: (-d + 0 * u, y[0] + v * (y[1] - y[0]), z[1] - u * (z[1] - z[0]))), z[1] - z[0], y[1] - y[0], (-out, 0, 0)
        m, n = int(np.clip(round(lu / (size * run / 4.5)), 6, 34)), int(np.clip(round(lv / (size / 4.5)), 6, 60))
        u, v = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, n), indexing="ij")
        w = np.ones_like(u) if where is None else np.clip(where(u, v), 0, 1)
        f = noise(u * lu / size / run, v * lv / size, seed, 2) - 1 + amount * w
        f = f - 2.0 * (np.maximum(np.abs(u - .5), np.abs(v - .5)) > .4999)     # never up to its edge in a straight line
        i = np.arange(m * n).reshape(m, n)
        T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        P, f = np.stack(np.broadcast_arrays(*at(u, v)), -1).reshape(-1, 3) + np.array(N, float) * thick * .5, f.ravel()
        cut = lambda a, c: P[a] + (P[c] - P[a]) * (f[a] / (f[a] - f[c]))[:, None]                                 # noqa: E731
        got = [P[T[(f[T] > 0).all(1)]].reshape(-1, 3)]
        for k in range(3):
            a, c, e = T[:, k], T[:, (k + 1) % 3], T[:, (k + 2) % 3]
            q = (f[a] > 0) & (f[c] <= 0) & (f[e] <= 0)
            got.append(np.stack([P[a[q]], cut(a[q], c[q]), cut(a[q], e[q])], 1).reshape(-1, 3))
            q = (f[a] <= 0) & (f[c] > 0) & (f[e] > 0)
            x1, x2 = cut(c[q], a[q]), cut(e[q], a[q])
            got += [np.stack([x1, P[c[q]], P[e[q]]], 1).reshape(-1, 3), np.stack([x1, P[e[q]], x2], 1).reshape(-1, 3)]
        V = np.concatenate(got)
        if len(V):
            T = np.arange(len(V)).reshape(-1, 3)
            side = np.einsum("ij,j->i", np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), np.array(N, float))
            T[side < 0] = T[side < 0][:, ::-1]
            self.add(Part(name or mat.upper().replace("_", " ") + " SPLASH", mat, V, T, np.tile(np.array(N, float), (len(V), 1))))

    def stickers(self, d, y, z, look="y", out=1, what="pwb"):
        """What a maker sticks on a machine, in a row: p = type plate, w = warning, b = blue "wear a helmet", l = lines of small print."""
        if not self.close:
            return
        side = look == "y"
        a, w = (d, y) if side else (y, d)
        lay = lambda q0, q1: tuple(sorted((w + out * q0, w + out * q1)))                                   # noqa: E731
        face = "side" if side else "front"
        for k, c in enumerate(what):
            m = a + k * .115
            if c == "w":
                self.warning(*((m, y, z) if side else (d, m, z)), "side" if side else "front", .042, out)
            elif c == "b":
                self.sheet("STICKER", "mark_blue", circle(m, z, .042, 24), face, *lay(-.001, .0010))
                self.sheet("STICKER", "plate_white", circle(m, z + .006, .022, 16), face, *lay(-.001, .0016))
            else:
                self.sheet("STICKER", "alu" if c == "p" else "plate_white", rect(m - .046, z - .034, m + .046, z + .034, .004, 1), face, *lay(-.001, .0010))
                for q in (.018, .004, -.010, -.024):
                    self.sheet("STICKER", "black", rect(m - .036, z + q - .002, m + (.036 if q > 0 else .012), z + q + .002, 0), face, *lay(-.001, .0014))

    @contextlib.contextmanager
    def mirrored_too(self):
        """What is drawn inside comes on the other side too (no moving parts)."""
        n0, l0 = len(self.out), len(self.lamps)
        yield
        self.out += [p.mirrored() for p in self.out[n0:]]
        for q in self.lamps[l0:]:
            raise ValueError(f"a lamp needs its own name on each side: {q.name}")


def _on(door, node):
    from dataclasses import replace
    return replace(door, on=node)


def hull(points, r, foot=()):
    """The outline round circles of radius ``r`` about ``points`` and the points ``foot``: a lug, a link, a gusset."""
    a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    P = np.array([(p[0] + r * math.cos(t), p[1] + r * math.sin(t)) for p in points for t in a] + [tuple(f) for f in foot])
    P = P[np.lexsort((P[:, 1], P[:, 0]))]

    def half(Q):
        out = []
        for p in Q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 1e-12:
                out.pop()
            out.append(tuple(p))
        return out
    return [*half(P)[:-1], *half(P[::-1])[:-1]]


__all__ = ["Rig", "bend_line", "box_line", "scaled", "hull", "turn", "onto", "rect", "rounded", "circle", "up_lathe", "loft", "tube", "math", "np"]
