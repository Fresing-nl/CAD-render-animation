"""What the bodies of fire and rescue trucks are built from (task 0894d): bays between aluminium posts, slatted shutters, flaps that fold down as footboards, a crew
cabin, the pump at the rear, monitor, light mast, roof with its ladder, trolleys with hose, and what lies in the lockers.

``Fire`` = ``_works.Works`` with these added; places are the same ``(d, y, z)``. ``plan(v, …)`` works out once where everything stands: the bays follow the truck's
wheels (the facts ``wheels``, ``tyre_r``, ``axle_z``, ``frame_z``). Everything on a side is drawn on the left and turned over (``flip``).

Heights above the frame come from a maker's drawing to scale and photographs (links: ``tasks/0894/REF-special.md``): shutters +0.12 … +1.80, the red edge above them
to +2.10, the flaps down to −0.50 m.
"""
from __future__ import annotations

import contextlib
from types import SimpleNamespace

from ...lamps import Lamp
from ..chassis._kit import Bench
from ..kit import Part, auto_smooth, manifold
from ..paint import Ready
from ..parts import lamp_box, number_plate, tagged
from ..spec import Field, Number, Option
from ._fire_fittings import curtain, gantry, lid_fittings, pump_face, rod, stripe
from ._special import bent, m3, rbox
from ._works import SIDE, Works, facing, circle, loft, math, normals, np, onto, plate, rect, replace, rounded, skin, solid, tube, turn, up_lathe

W = 1.25                                                           # half its width
DEEP = .60                                                         # a locker's depth
CREW = 1.78                                                        # the crew cabin's length
LOW, SILL, HEAD, TOP = -.50, .12, 1.80, 2.10                       # the flaps' lower edge, the shutters' lower and upper edge, the side's top
ASKS = ("gap", "cab_roof", "wheels", "tyre_r", "axle_z", "frame_z", "waist")
FRAME = {"SIDE POST", "FLAP FRAME", "CREW ROOF", "WHEEL ARCH", "CORNER POST", "REAR SILL", "TROLLEY CARRIER", "ROOF EDGE", "TROLLEY HANDLE", "LEG BEAM"}               # in the colour of ``painted["works"]``
UNSEEN = ("FLAP INSIDE", "LOCKER FLOOR", "LOCKER WALL", "COUPLING", "LADDER RUNG", "TROLLEY HANDLE", "MONITOR AXLE", "MAST POST", "MAST COLLAR", "LADDER REST", "HOSE REST", "SUBFRAME")   # never from far off
HOLDS = ("MAST TUBE", "MAST HEAD", "MAST BAR", "MONITOR BARREL", "MONITOR NOZZLE", "MONITOR PIPE", "MONITOR FOOT", "TROLLEY HANDLE", "TROLLEY HOSE", "ROOF HOOP", "FLAP STAY")     # near: what something else hangs on, or what one knows the thing by
MARK = ("MARK", "FLAP MARK")                                                      # … of ``painted["second"]``


def plan(v, crew=CREW, top=TOP, head=HEAD, front=None, wide=1.30, low=LOW, end=.13):
    """Where everything stands. ``crew`` = the length of the crew cabin (0 = none), ``front`` = where the lockers begin, ``wide`` = about how wide a bay is."""
    L, r = v.length, v.tyre_r or .52
    up = (v.axle_z - v.frame_z if v.axle_z and v.frame_z else -.52) + r                       # the tyre's top above the frame
    first = crew if front is None else front
    ws = [d for d in (v.wheels or (L * .62,)) if d > first - .2] or [L * .62]
    g = SimpleNamespace(L=L, C=crew, D=first, T=top, head=head, low=low, end=L - end, waist=v.waist or .35, arch=up + .125)
    a, e = max(first, ws[0] - r - .15), min(g.end, ws[-1] + r + .15)
    g.wheel = (a, e)
    sill = max(SILL, g.arch + .10)
    g.sill = sill
    g.bays = []

    def split(d0, d1, kind, z):
        if d1 - d0 < .34:                                          # too narrow for a shutter: a plain panel
            if d1 - d0 > .02:
                g.bays.append(SimpleNamespace(d=(d0, d1), kind="blank", z=z, k=0))
            return
        n = max(1, round((d1 - d0) / wide))
        for k in range(n):
            g.bays.append(SimpleNamespace(d=(d0 + (d1 - d0) * k / n, d0 + (d1 - d0) * (k + 1) / n), kind=kind, z=z, k=0))
    split(first, a, "front", SILL)
    split(a, e, "wheel", sill)
    split(e, g.end, "rear", SILL)
    n = 0
    for q in g.bays:
        if q.kind != "blank":
            n += 1
            q.k = n
    return g


def open_sides(word):
    """Which sides stand open: (left, right)."""
    return word in ("left", "open"), word in ("right", "open")


AWNING_LEGS = (.9, 1.5)     # drawn out so far, metres: its legs begin to swing down, they stand


class Fire(Works):
    marks = "none"
    open = False                                                    # something stands open: what lies inside is worth its triangles

    # ------------------------------------------------------------------ small tools
    load = frozenset()                                             # the names of what lies in open lockers: it stays longer than what is screwed on outside

    @contextlib.contextmanager
    def move(self, node, pivot, axis, far, now=0.0):
        """As in ``Works``; the places where water leaves (``self.jets``) go along."""
        n0, m0, had = len(self.jets), len(self.out), dict(self.doors)
        with super().move(node, pivot, axis, far, now):
            yield
        for k in {q.node for q in self.out[m0:]} - {node}:                    # a mast's upper tube rides on the lower one: what slides carries what is in it as well
            h = self.doors.get(k)
            if h is not None and h is not had.get(k) and not h.on:
                self.doors[k] = replace(h, on=node)
        p = np.array([-pivot[0], pivot[1], pivot[2]], float)
        R = np.eye(3) if axis == "slide" else turn(axis, now)
        s = np.asarray(far, float) * now if axis == "slide" else p - R @ p
        self.jets[n0:] = [(name, tuple(R @ np.asarray(at) + s), tuple(R @ np.asarray(way)), on) for name, at, way, on in self.jets[n0:]]

    def flip(self, n0, had=()):
        """As in ``Shop``; what slides across the truck slides the other way too."""
        super().flip(n0, had)
        for k, h in self.doors.items():
            if k not in had and h.how == "slide":
                self.doors[k] = replace(h, far=(h.far[0], -h.far[1], h.far[2]))

    @property
    def jets(self):
        return self.__dict__.setdefault("_jets", [])

    @jets.setter
    def jets(self, new):
        self.__dict__["_jets"] = list(new)

    def lamp(self, name, lamp, kind, size, at, aim, r=.008, mat="lens_red", both=False, **kw):
        """As everywhere; from far off a lamp is one flat face, there are some thirty of them."""
        if self.near:
            return super().lamp(name, lamp, kind, size, at, aim, r, mat, both=both, **kw)
        p, q = lamp_box(name, lamp, kind, size, at, aim, 0, mat, **kw)
        n = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
        n = (n / np.maximum(1e-12, np.linalg.norm(n, axis=1))[:, None]) @ (np.array(aim, float) / np.linalg.norm(aim))
        T = p.T[n > n.max() - .05]
        use, back = np.unique(T, return_inverse=True)
        p = replace(p, V=p.V[use], N=p.N[use], T=back.reshape(-1, 3), **({"UV": p.UV[use]} if getattr(p, "UV", None) is not None else {}))
        if both:
            self.pair([p], [q])
        else:
            self.out.append(p), self.lamps.append(q)

    def on(self, name, mat, u, q, z, w, face="side", r=.004, seg=1):
        """A box on a face: ``u`` along it, ``q`` out of it, at ``w`` (side: y; rear: d)."""
        if face == "side":
            self.box(name, mat, u, (w + q[0], w + q[1]), z, r, seg)
        else:
            self.box(name, mat, (w + q[0], w + q[1]), u, z, r, seg)

    def round(self, name, lamp, kind, d, y, z, r, mat, both=False, function="", look=-1):
        """A round lamp in its black rim, looking back (or ahead)."""
        if not self.near:
            self.lamp(name, lamp, kind, (.02, 1.7 * r, 1.7 * r), (-d + look * .012, y, z), (look, 0, 0), 0, mat, both=both, function=function)
            return
        n0 = len(self.out)
        with self.set_at((d, y, z), onto((look, 0, 0))):
            self.add(up_lathe("LAMP RIM", "black", [(0, 0), (r + .008, 0), (r + .007, .012), (r, .014), (0, .010)], 20 if self.close else 8 if self.near else 5))
            self.add(tagged(up_lathe(name, mat, [(0, .024), (r * .6, .022), (r * .94, .016), (r * .96, .008), (0, .008)], 20 if self.close else 8 if self.near else 5), lamp, "face"))
        parts = self.out[n0:]
        del self.out[n0:]
        q = Lamp(lamp, kind, (-d + look * .024, y, z), (float(look), 0.0, 0.0), 2 * r, 2 * r, function=function)
        self.pair(parts, [q]) if both else (self.add(*parts), self.lamps.append(q))

    def blue_corner(self, d, y, z0, z1, lamp, front=False):
        """A blue light round the corner of the body, on both sides."""
        s = -1 if front else 1
        c = .085
        o = [(d - s * .24, y - .01), (d - s * .24, y + .012), (d - s * c, y + .012), (d - s * c * .3, y - c * .3 + .010), (d + s * .012, y - c), (d + s * .012, y - .20), (d, y - .20)]
        o = o if s > 0 else o[::-1]
        p = plate("BLUE LIGHT", "lens_blue", rounded([(-a, b) for a, b in o], .02, 4 if self.close else 1), _top(), z0, z1, .010 if self.close else 0)
        q = Lamp(lamp, "beacon_blue", (-d - s * .012, y - .08, (z0 + z1) / 2), (float(-s), 0.0, 0.0), .22, z1 - z0)
        self.pair([tagged(p, lamp, "face")], [q])
        if self.close:
            self.pair([plate("BLUE LIGHT FOOT", "black", [(-a, b) for a, b in o], _top(), z0 - .018, z0 + .003)])
            for k in range(1, 6):
                z = z0 + (z1 - z0) * k / 6
                self.box("BLUE LIGHT RIB", "lens_blue", tuple(sorted((d - s * .22, d - s * c))), (y + .010, y + .015), (z - .003, z + .003), 0, both=True)

    def slats(self, name, u0, u1, z0, z1, w, mat, face="side"):
        """A shutter's curtain: slats with a groove between them, in one skin."""
        P = (lambda u, z, q: (-u, w + q, z)) if face == "side" else (lambda u, z, q: (-(w + q), u, z))
        if not self.near:
            self.on(name, mat, (u0, u1), (-.012, 0), (z0, z1), w, face, 0)
            return
        n = max(1, round((z1 - z0) / (.0385 if self.close else .075)))
        p, prof = (z1 - z0) / n, []
        for k in range(n):
            z = z0 + k * p
            prof += [(z, -.0075), (z + .004, -.0012), (z + p * .5, .0012), (z + p - .004, -.0012)] if self.close else [(z, -.0055), (z + p * .5, 0)]
        G = np.array([[P(u, z, q) for u in (u0, u1)] for z, q in [*prof, (z1, -.0075)]])
        N = np.zeros_like(G)
        N[..., 1 if face == "side" else 0] = 1 if face == "side" else -1
        self.add(skin(name, mat, G, N, angle=28))
        self.on("SHUTTER BACK", "dark", (u0, u1), (-.018, -.012), (z0, z1), w, face, 0)

    def shutter(self, u0, u1, z0, z1, w, mat="alu", face="side", up=0.0):
        """One shutter in its guides, ``up`` = how far it is open (0 … 1): the curtain, the bar at its foot with grip and locks."""
        if not (self.near or up):
            self.on("SHUTTER", mat, (u0 + .02, u1 - .02), (-.02, 0), (z0, z1), w, face, 0)
            return
        rim = .028
        for a, e, k in ((u0, u0 + rim, 1), (u1 - rim, u1, -1)):
            self.on("SHUTTER GUIDE", "alu", (a, e), (-.045, .004), (z0, z1), w, face, 0)
            if self.close:
                self.on("SHUTTER TRACK", "steel", (a + .009, e - .009), (.004, .008), (z0, z1), w, face, 0)
                for z in (z0 + .11, z1 - .08):
                    self.on("GUIDE RIVET", "chrome", (a + .010, e - .010), (.008, .011), (z - .004, z + .004), w, face, 0)
            if self.near:
                q = (e, e + .013) if k > 0 else (a - .013, a)
                self.on("SHUTTER SEAL", "black", q, (-.040, .002), (z0, z1), w, face, 0)
        a, e = u0 + rim + .013, u1 - rim - .013
        lo = z0 + (z1 - z0 - .20) * up
        self.slats("SHUTTER", a, e, lo + .085, z1, w, mat, face)
        self.on("SHUTTER BAR", "alu", (a, e), (-.022, .006), (lo, lo + .085), w, face, .006)
        if self.near:
            self.on("SHUTTER LIP", "black", (a, e), (-.016, .001), (lo - .014, lo), w, face, 0)
            curtain(self, a, e, lo, w, face)

    # ------------------------------------------------------------------ one side
    def side(self, g, open_=False, flaps=False, look="alu", fill=(), marks="none", scene=True, side=1, lines=True, how=1.0):
        """The lockers of one side. ``fill`` = what lies in the bays, front to back (names of ``LOADS``)."""
        self.marks = marks
        n0, h0, w, T, H = len(self.out), dict(self.doors), W, g.T, g.head
        first, last = g.bays[0].d[0], g.end
        mat = "body" if look == "paint" else "slats"
        yi = w - DEEP
        tail = ".L" if side > 0 else ".R"
        # the edge above the shutters: an aluminium gutter, the painted edge, the roof's profile
        self.on("GUTTER", "alu", (first, last), (-.05, .010), (H, H + .072), w, r=.006)
        if self.near:
            self.on("GUTTER LIP", "alu", (first, last), (.008, .024), (H + .056, H + .070), w, r=.004)
            if scene:
                self.on("SCENE LIGHT GROOVE", "black", (first + .05, last - .05), (.009, .0115), (H + .012, H + .042), w, r=0)
        lean = lambda z: w - .004 - .030 * max(0.0, (z - H - .072) / (T - H - .072))                  # noqa: E731
        o = [(yi, H + .072), (lean(H + .072), H + .072), (lean(T - .03), T - .03), (lean(T) - .02, T - .012), (yi, T - .012)]
        self.sheet("SIDE EDGE", "body", o, "front", first, last)
        self.sheet("ROOF EDGE", "body", _edge(lean(T) + .008, T, 5 if self.close else 2 if self.near else 0), "front", first, last)
        for q in g.bays:
            d0, d1 = q.d
            if q.kind == "blank":
                self.on("SIDE PANEL", "body", (d0, d1), (-.03, -.002), (q.z - .06, H), w, r=.004)
                continue
            self.on("LOCKER SILL", "alu", (d0, d1), (-.06, .008), (q.z - .060, q.z), w, r=.005)
            if open_:
                self.locker(q, g, yi, w - .05, fill[(q.k - 1) % len(fill)] if fill else "")
            self.shutter(d0, d1, q.z, H, w, mat, up=how if open_ else 0.0)
            if marks != "none" and look != "paint" and not open_:
                self.mark(marks, d0 + .041, d1 - .041, q.z + .087, H, w + .0016, g, q is g.bays[-1])
        self.on("SIDE POST", "body", (first, first + .030), (-.045, .007), (g.low, H + .072), w, r=.008, seg=2)
        self.on("SIDE POST", "body", (last - .012, last + .004), (-.045, .005), (g.low + .20, H + .072), w, r=.003)
        self.arch(g)
        # the flaps under the shutters
        lows = [q for q in g.bays if q.kind in ("front", "rear")]
        for k, q in enumerate(lows):
            d0, d1 = q.d
            rise = .20 if q is g.bays[-1] and q.kind == "rear" else 0.0                     # the last one climbs to the rear: the ramp angle
            self.flap(f"flap_{k + 1}{tail}", d0, d1, g.low, q.z - .066, w, rise, flaps, lines, yi)
        for q in (q for q in g.bays if q.kind == "blank" and not g.wheel[0] <= q.d[0] < g.wheel[1]):
            self.on("SIDE PANEL", "body", q.d, (-.03, -.002), (g.low, q.z - .066), w, r=.004)
        if scene:
            for k, q in enumerate((first + (last - first) * .22, first + (last - first) * .78)):
                if self.near:
                    self.box("SCENE LIGHT", "black", (q - .17, q + .17), (lean(T) - .008, lean(T) + .012), (T - .118, T - .042), .008)
                p, l_ = lamp_box("SCENE LIGHT", f"scene_{k + 1}{tail}", "work", (.30, .008, .05), (-q, lean(T) + .014, T - .080), (0, 1, 0), .002 if self.close else 0, "lens_white")
                self.add(p)
                self._late = [*getattr(self, "_late", ()), (l_, side)]
        if side < 0:
            self.flip(n0, h0)

    def arch(self, g):
        """The frame round the wheels: a light profile with its corners cut, the rubber lip, the plate behind it that keeps the mud off the lockers."""
        (a, e), z0, z1, w = g.wheel, g.low, g.sill - .060, W
        t, r = .075, .17
        cut = [(a + t, z0 - .01), (a + t, g.arch - r), (a + t + r, g.arch), (e - t - r, g.arch), (e - t, g.arch - r), (e - t, z0 - .01)]
        line = _bend(cut, .06 if self.close else .03, 3 if self.close else 1)
        self.sheet("WHEEL ARCH", "body", [(a + .004, z0), (a + .004, z1), (e - .004, z1), (e - .004, z0), *line[::-1]], "side", w - .035, w + .006, .003)
        if self.near:
            self.pipe("ARCH LIP", "black", [(d, w + .004, z) for d, z in line], .009, 6)
        for d in (a, e - .016):
            self.box("LOCKER WALL", "alu", (d, d + .016), (w - DEEP, w - .04), (z0 + .01, z1), 0)
        self.box("LOCKER FLOOR", "alu", (a, e), (.36, w - .04), (g.arch + .012, g.arch + .022), 0)

    def fixed_markers(self, g, more=()):
        """The amber side markers where nothing folds: on the frame round the wheels, on the crew cabin's steps, near the rear."""
        z = g.low + .26
        places = [*((.24, z - .24, W - .006) for _ in (0,) if g.C), (g.wheel[0] + .040, z, W + .007), (g.wheel[1] - .040, z, W + .007), *more]
        for k, (d, zz, y) in enumerate(places):
            self.lamp("SIDE MARKER", f"side_{4 + k}.L", "side_marker", (.034, .012, .085), (-d, y, zz), (0, 1, 0), .004 if self.close else 0, "reflex_amber", both=True)

    def flap(self, node, d0, d1, z0, z1, w, rise, down, lines, yi):
        """A flap that folds down as a footboard: painted outside, chequer plate inside, red and white ends one sees when it is down."""
        g = .004
        o = [(d0 + g, z0), (d1 - g - (.34 if rise else 0), z0), *([(d1 - g, z0 + rise)] if rise else []), (d1 - g, z1), (d0 + g, z1)]
        self.on("LOCKER FLOOR", "alu", (d0, d1 - (.34 if rise else 0)), (-DEEP, -.036), (z0, z0 + .014), w, r=0)
        if rise and self.near:
            self.beam("LOCKER FLOOR", "alu", (d1 - .34, w - DEEP / 2 - .018, z0 + .007), (d1, w - DEEP / 2 - .018, z0 + rise + .007), DEEP - .036, .014, 0)
        if down:
            self.on("LOCKER BACK", "light_grey", (d0, d1), (-DEEP, -DEEP + .012), (z0, z1), w, r=0)
            for d in (d0, d1 - .012):
                self.on("LOCKER WALL", "alu", (d, d + .012), (-DEEP, -.036), (z0 + (rise if d > d0 else 0), z1), w, r=0)
            if self.near:
                m, h = d1 - d0 - .1 - (.3 if rise else 0), z1 - z0 - .05
                n = max(1, round(m / .42))
                for k in range(n):
                    c = d0 + .05 + m * (k + .5) / n
                    if k % 2 == 0:
                        self.crate(c - .17, c + .17, w - .50, w - .08, z0 + .015, min(.30, h), "mark_blue")
                    else:
                        for q in range(3):
                            self.box("WOOD BLOCK", "wood", (c - .15, c + .15), (w - .48, w - .10), (z0 + .016 + q * .085, z0 + .096 + q * .085), .004)
        with self.move(node, ((d0 + d1) / 2, w - .012, z0 + .012), "x", -90.0, -90.0 if down else 0.0):
            self.sheet("FLAP", "body", o, "side", w - .010, w - .001, .004)
            self.sheet("FLAP INSIDE", "alu", [(o[0][0] + .012, z0 + .012), *[(d - .012, z + .012) for d, z in o[1:-2]], (d1 - g - .012, z1 - .012), (d0 + g + .012, z1 - .012)], "side", w - .034, w - .010)
            if self.close:
                self.on("FLAP SEAL", "rubber", (d0, d1), (-.014, -.001), (z1, z1 + .007), w, r=0)
                for f in (.20, .80):
                    d = d0 + f * (o[1][0] - d0)
                    rod(self, "FLAP HINGE", "steel", [(d - .071, w - .012, z0 + .012), (d + .071, w - .012, z0 + .012)], .020)
                    rod(self, "HINGE SLEEVE", "alu", [(d - .036, w - .012, z0 + .012), (d + .036, w - .012, z0 + .012)], .023)
            if self.near:
                h = z1 - z0
                fr = [(d0 + g + .022, z0 + .022), (o[1][0] - (.008 if rise else .022), z0 + .022), *([(d1 - g - .022, z0 + rise + .012)] if rise else []), (d1 - g - .022, z1 - .022), (d0 + g + .022, z1 - .022)]
                self.sheet("FLAP FRAME", "body", o, "side", w - .002, w + .002, holes=[fr])
                if self.marks == "line":
                    self.sheet("FLAP MARK", "body", rect(d0 + g + .026, z1 - .118, d1 - g - .026, z1 - .084, 0), "side", w - .001, w + .0012)
                for k, z in enumerate((z0 + h * .34, z0 + h * .60)) if lines else ():
                    a, e = d0 + g, d1 - g - (.34 * max(0.0, 1 - (z - z0) / rise) if rise else 0)
                    self.on("FLAP LINE", "alu", (a, e), (-.003, .004), (z - .007, z + .007), w, r=.002)
                self.on("FLAP EDGE", "alu", (d0 + g, d1 - g), (-.012, .004), (z1 - .020, z1), w, r=.003)
                m = (d0 + d1) / 2
                for d in ((m,) if d1 - d0 < .8 else (d0 + .20, d1 - .20)):
                    self.on("FLAP LOCK", "black", (d - .045, d + .045), (-.002, .006), (z1 - .075, z1 - .035), w, r=0)
                    if self.close:
                        self.on("CATCH PADDLE", "stainless", (d - .037, d + .037), (.006, .012), (z1 - .055, z1 - .039), w, r=0)
                if down:
                    for e in ((d0 + .02, d0 + .14), (d1 - .14, d1 - .02)):
                        self.stripes("side", e, (z0 + .05, z1 - .03), w - .036, step=.05, out=-1)
                    if self.close:
                        for z in (z1 - .04, z1 - .064):
                            self.on("TREAD RIDGE", "steel", (d0 + .15, d1 - .15), (-.039, -.034), (z, z + .009), w, r=0)
                        n0 = len(self.out)
                        self.chequer((d0 + .16, d1 - .16), (z0 + .05, z1 - .03), 0.0, pitch=.085)
                        R = turn("x", 90)
                        self.out[n0:] = [p.moved(R, (0, w - .034, 0)) for p in self.out[n0:]]
        if down and self.near:
            for d in (d0 + .06, d1 - .06):
                self.pipe("FLAP STAY", "steel", [(d, w - .02, z1 - .03), (d, w + (z1 - z0) * .72, z0 + .03)], .006, 5)

    def mark(self, marks, d0, d1, z0, z1, y, g, last):
        """The bright marks of the fire services where they run over the aluminium shutters; on paint the paint itself has them."""
        if self.close:
            stripe(self, marks, d0, d1, z0, z1, y - .001, g, last)
            return
        z = g.waist + .04
        if marks == "line":
            if last:                                                       # at the rear it climbs to the upper corner
                k = min(d1 - .10, d0 + (d1 - d0) * .45)
                self.sheet("MARK", "body", [(d0, z - .035), (k, z - .035), (d1, z1 - .32), (d1, z1 - .20), (k - .025, z + .035), (d0, z + .035)], "side", y - .001, y + .001)
            else:
                self.sheet("MARK", "body", rect(d0, z - .035, d1, min(z1, z + .035), 0), "side", y - .001, y + .001) if z - .03 < z1 else None
        else:                                                              # the paint's own pattern, on a film laid over the slats
            lo, hi = (g.waist - .06, g.waist + .22) if marks == "slant" else (g.waist + .06, g.waist + .66)
            if min(z1, hi) > max(z0, lo) + .02:
                self.sheet("MARK FILM", "body", rect(d0, max(z0, lo), d1, min(z1, hi), 0), "side", y - .001, y + .001)

    # ------------------------------------------------------------------ lockers and what lies in them
    def locker(self, q, g, y0, y1, what):
        """An open locker: light walls, its lamps, shelves with their load."""
        self.open = True
        (d0, d1), z0, z1 = q.d, q.z, g.head
        self.box("LOCKER BACK", "light_grey", (d0, d1), (y0, y0 + .012), (z0, z1), 0)
        self.box("LOCKER FLOOR", "alu", (d0, d1), (y0, y1 + .02), (z0 - .02, z0 - .002), 0)
        for d in (d0, d1 - .014):
            self.box("LOCKER WALL", "alu", (d, d + .014), (y0, y1), (z0, z1), 0)
        self.box("LOCKER CEILING", "light_grey", (d0, d1), (y0, y1), (z1 - .13, z1 - .12), 0)
        if self.near:
            self.box("LOCKER LIGHT", "white_lamp", (d0 + .035, d0 + .050), (y1 - .03, y1 - .01), (z0 + .05, z1 - .16), .003)
        if what:
            n0 = len(self.out)
            LOADS[what](self, d0 + .05, d1 - .05, y0 + .02, y1 - .02, z0, z1 - .14)
            self.load = self.load | {p.name for p in self.out[n0:]}

    def shelf(self, d0, d1, y0, y1, z):
        self.box("SHELF", "alu", (d0 - .03, d1 + .03), (y0, y1), (z - .022, z), .002)
        if self.near:
            self.box("SHELF EDGE", "alu", (d0 - .03, d1 + .03), (y1 - .006, y1), (z - .022, z + .028), .002)

    def crate(self, d0, d1, y0, y1, z, h, mat="mark_blue"):
        """A plastic crate: ribs, a rim, a hole to hold it by; ``alu``: a box of sheet with a lid, a bowed handle, latches and a label."""
        if mat == "alu":
            self.box("TOOL BOX", "alu", (d0 + .008, d1 - .008), (y0, y1 - .012), (z, z + h * .74), .006)
            self.box("TOOL BOX LID", "alu", (d0 + .003, d1 - .003), (y0, y1 - .008), (z + h * .76, z + h - .015), .006)
            if self.near:
                c, k = (d0 + d1) / 2, min(.06, (d1 - d0) * .22)
                self.box("TOOL BOX HANDLE", "black", (c - k, c + k), (y1 - .012, y1 + .006), (z + h * .50, z + h * .50 + .022), .004)
                for q in (d0 + .06, d1 - .06) if self.close else ():
                    self.box("TOOL BOX LATCH", "steel", (q - .014, q + .014), (y1 - .012, y1 - .003), (z + h * .66, z + h * .86), .002)
                self.box("BOX LABEL", "plate_white", (c - k, c + k), (y1 - .012, y1 - .010), (z + h * .18, z + h * .36), 0) if self.close else None
            return
        m = (d0 + d1) / 2
        self.box("CRATE", mat, (d0 + .010, d1 - .010), (y0, y1 - .010), (z, z + h - .02), 0)
        if self.near:
            self.box("CRATE RIM", mat, (d0, d1), (y0, y1), (z + h - .035, z + h), 0)
            self.box("CRATE GRIP", "black", (m - .06, m + .06), (y1 - .012, y1 - .008), (z + h - .085, z + h - .055), 0)
        if self.close:
            for d in np.linspace(d0 + .04, d1 - .04, 4):
                self.box("CRATE RIB", mat, (d - .004, d + .004), (y1 - .012, y1 - .002), (z + .01, z + h - .10), 0)

    def drawers(self, d0, d1, y0, y1, z0, z1, n=3, columns=1):
        """Drawers of aluminium with a grip rail each."""
        h, w = (z1 - z0) / n, (d1 - d0) / columns
        self.box("DRAWER CASE", "interior", (d0, d1), (y0, y1 - .022), (z0, z1), 0)
        for i in range(n):
            for j in range(columns):
                a, z = d0 + j * w, z0 + i * h
                self.box("DRAWER", "alu", (a + .004, a + w - .004), (y1 - .022, y1), (z + .004, z + h - .004), .004)
                if self.near:
                    self.box("DRAWER GRIP", "black", (a + w * .2, a + w * .8), (y1 - .002, y1 + .014), (z + h - .050, z + h - .030), .003)

    def hose_roll(self, d, y, z, r=.17, wide=.10, mat="hose_white"):
        """A rolled hose standing on its edge, its couplings beside each other."""
        prof = [(0, wide / 2)]
        if self.close:
            for k in range(4):
                a, e = r * (.20 + .20 * k), r * (.20 + .20 * (k + 1))
                prof += [(a, wide / 2 - .006), (a + .004, wide / 2), (e - .004, wide / 2)]
        prof += [(r, wide / 2 - .004), (r, -wide / 2), (0, -wide / 2)]
        self.lathe("HOSE ROLL", mat, prof, (d, y, z), "y", 10)
        if self.near:
            self.lathe("COUPLING", "alu", [(0, .035), (.040, .035), (.044, .010), (.036, 0), (0, 0)], (d + r * .80, y + wide / 2, z + r * .28), "y", 8)

    def coupling(self, at, look, r=.055, mat="alu", cap="alu"):
        """A Storz coupling with its cap: two lugs, the ring, the chain's eye."""
        with self.set_at(at, onto(look)):
            n = 16 if self.close else 8 if self.near else 5
            self.add(up_lathe("COUPLING", mat, [(0, .0), (r * 1.02, 0), (r * 1.02, .030), (r * 1.22, .034), (r * 1.22, .060), (r * 1.05, .066), (0, .066)], n))
            if self.near:
                self.add(up_lathe("COUPLING CAP", cap, [(0, .094), (r * .80, .094), (r * .98, .086), (r * 1.10, .066), (0, .066)], n))
            if self.close:
                for s in (1, -1):
                    self.add(rbox("COUPLING LUG", mat, (.026, r * .42, r * .55), (.048, s * r * 1.25, 0), .005, 1))
                self.add(rbox("COUPLING BAR", cap, (.014, r * 1.5, r * .26), (.098, 0, 0), .004, 1))

    def handwheel(self, at, look, r=.05, mat="red_hose"):
        if self.near:
            with self.set_at(at, onto(look)):
                a = np.linspace(0, 2 * math.pi, 15 if self.close else 7)[:-1]
                self.add(tube("HANDWHEEL", mat, [(.05, r * math.cos(t), r * math.sin(t)) for t in a], r * .17, 6 if self.close else 4, closed=True), tube("HANDWHEEL STEM", "steel", [(0, 0, 0), (.055, 0, 0)], .008, 6))
                for t in (0, 120, 240) if self.close else ():
                    e = (.05, r * math.cos(math.radians(t)), r * math.sin(math.radians(t)))
                    self.add(tube("HANDWHEEL", mat, [(.05, 0, 0), e], .006, 5))

    def breathing(self, d, y0, y1, z):
        """A breathing set on its holder: bottle upright, back plate, straps, the gauge on its hose."""
        y = (y0 + y1) / 2 + .05
        self.lathe("AIR BOTTLE", "yellow_hose", [(0, 0), (.055, 0), (.078, .03), (.080, .42), (.060, .50), (.022, .53), (.022, .57), (0, .57)], (d, y, z + .02), "z", 10)
        if self.near:
            self.box("BACK PLATE", "black", (d - .13, d + .13), (y - .13, y - .09), (z + .04, z + .62), .02)
            self.lathe("AIR VALVE", "black", [(0, 0), (.028, 0), (.028, .045), (0, .045)], (d, y, z + .59), "z", 8)
            for q in (.16, .38):
                self.box("BOTTLE STRAP", "black", (d - .10, d + .10), (y - .09, y + .084), (z + q, z + q + .035), .03)
        if self.close:
            self.pipe("AIR HOSE", "black", [(d + .02, y, z + .60), (d + .13, y + .06, z + .52), (d + .12, y + .09, z + .30), (d + .10, y + .10, z + .18)], .009, 5, bend=.08)
            self.lathe("AIR GAUGE", "black", [(0, .02), (.030, .02), (.030, 0), (0, 0)], (d + .10, y + .10, z + .16), "y", 8)

    def generator(self, d0, d1, y0, y1, z):
        """A portable generator: engine and tank in a tube frame, its sockets."""
        m, h = (d0 + d1) / 2, .50
        self.box("GENERATOR", "black", (d0 + .05, d1 - .05), (y0 + .05, y1 - .05), (z + .05, z + .31), .03, 2)
        self.box("GENERATOR TANK", "yellow_hose", (d0 + .06, d1 - .06), (y0 + .06, y1 - .06), (z + .32, z + .46), .045, 3)
        for y in (y0 + .02, y1 - .02):
            self.pipe("GENERATOR FRAME", "steel", [(d0 + .02, y, z), (d0 + .02, y, z + h), (d1 - .02, y, z + h), (d1 - .02, y, z)], .015, 6, bend=.06)
        if self.near:
            self.box("SOCKET PANEL", "light_grey", (m - .02, d1 - .07), (y1 - .052, y1 - .040), (z + .10, z + .28), .006)
            for d in (m + .05, m + .13):
                self.lathe("SOCKET", "mark_blue", [(0, .03), (.030, .03), (.032, 0), (0, 0)], (d, y1 - .040, z + .19), "y", 8)

    def cable_reel(self, d, y, z, r=.16, mat="orange_plate"):
        self.lathe("CABLE REEL", "black", [(0, .10), (r, .10), (r, .088), (r * .55, .086), (r * .55, -.086), (r, -.088), (r, -.10), (0, -.10)], (d, y, z + r), "y", 14)
        self.lathe("REEL CABLE", mat, [(r * .5, .082), (r * .84, .082), (r * .84, -.082), (r * .5, -.082)], (d, y, z + r), "y", 14)
        if self.near:
            self.pipe("REEL FRAME", "steel", [(d - r, y + .12, z), (d - r * .5, y + .12, z + r * 2.25), (d + r * .5, y + .12, z + r * 2.25), (d + r, y + .12, z)], .010, 5, bend=.05)

    def spreader(self, d, y, z, cut=False):
        """The spreader (or the cutter) lying on its shelf: the cylinder, the grip ring, two arms."""
        with self.set_at((d, y, z + .09), turn("z", 0)):
            self.add(up_lathe("RESCUE TOOL", "red_hose", [(0, -.36), (.045, -.36), (.070, -.32), (.074, -.04), (.055, .02), (0, .02)], 14 if self.close else 7))
            for s in (1, -1):
                o = [(.0, s * .02), (.10, s * .11), (.34, s * .055), (.40, s * .012), (.36, s * .006), (.14, s * .03)] if not cut else [(0, s * .02), (.10, s * .10), (.24, s * .10), (.31, s * .02), (.26, s * .035), (.12, s * .025)]
                self.add(plate("RESCUE TOOL ARM", "alu" if not cut else "steel", o if s > 0 else o[::-1], _top(), -.022, .022, .004 if self.close else 0))
            if self.near:
                self.add(tube("TOOL GRIP", "black", [(-.22, -.07, .02), (-.22, -.12, .10), (-.22, 0, .15), (-.22, .12, .10), (-.22, .07, .02)], .012, 6))

    def tool_wall(self, d0, d1, y, z0, z1):
        """Tools held on a board: axe, bolt cutter, crowbar, hammer, a saw, the wrench for hydrants."""
        self.box("TOOL BOARD", "alu", (d0, d1), (y - .02, y), (z0, z1), .004)
        w, h = d1 - d0, z1 - z0
        at = lambda u, t: (d0 + w * u, y + .022, z0 + h * t)                                  # noqa: E731
        self.pipe("AXE", "wood", [at(.10, .10), at(.10, .82)], .014, 6)
        self.sheet("AXE HEAD", "red_hose", [(d0 + w * .10 - .02, z0 + h * .74), (d0 + w * .10 + .10, z0 + h * .70), (d0 + w * .10 + .115, z0 + h * .84), (d0 + w * .10 - .02, z0 + h * .81)], "side", y + .008, y + .034)
        for s in (-1, 1):
            self.pipe("BOLT CUTTER", "red_hose", [at(.30 + s * .055, .10), at(.30 + s * .02, .62)], .011, 6)
        self.box("BOLT CUTTER HEAD", "steel", (d0 + w * .30 - .035, d0 + w * .30 + .035), (y + .008, y + .034), (z0 + h * .62, z0 + h * .80), .010)
        self.pipe("CROWBAR", "black", [at(.46, .06), at(.46, .84), at(.50, .92)], .012, 6)
        self.pipe("HAMMER", "wood", [at(.60, .10), at(.60, .70)], .015, 6)
        self.box("HAMMER HEAD", "black", (d0 + w * .60 - .08, d0 + w * .60 + .08), (y + .004, y + .060), (z0 + h * .68, z0 + h * .68 + .06), .008)
        self.box("SAW", "orange_plate", (d0 + w * .72, d0 + w * .92), (y + .005, y + .13), (z0 + h * .14, z0 + h * .46), .03, 2)
        self.sheet("SAW BAR", "steel", rounded(rect(d0 + w * .80, z0 + h * .46, d0 + w * .86, z0 + h * .88, 0), .02, 2), "side", y + .06, y + .068)

    # ------------------------------------------------------------------ the crew cabin
    def crew(self, g, door=False, seats=4, steps=True):
        """The crew cabin between cab and lockers: a shell with a rounded front, openings cut in it, dark panes, seats one sees through them, a door each side."""
        C, T, w = g.C, g.T + .025, W - .004

        def ring(d, y, z1, z0, r):
            o = rounded(rect(-y, z0, y, z1, 0), .012, 1) if r < .02 else _arch(y, z0, z1, r, 6 if self.close else 3 if self.near else 1)
            return np.array([(-d, a, b) for a, b in o])
        v = self.v
        reach = max(.02, min(.45, (v.gap or .1) - .045))
        tz = min(T - .22, (v.cab_roof or 9) - .16)
        joint = min(.055, reach)
        self.box("CREW BELLOWS", "black", (-reach, .04), (-w + .16, w - .16), (.10, tz), .03, 1)
        if reach > .10:                                                                       # the cabin reaches forward to the cab, a narrow joint between them
            self.box("CREW NECK", "body", (-reach + joint, .08), (-w + .075, w - .075), (.0, tz + .04), .05, 2)
        st = [(0, .10, .17, .10), (.035, .045, .10, .12), (.09, .014, .045, .13), (.17, 0, .012, .14), (.26, 0, 0, .14), (C - .012, 0, 0, .14)]
        st = st if self.near else [st[0], st[3], st[-1]]
        z0 = -.045
        outer = loft("CREW CABIN", "body", [ring(d, w - y, T - z, z0, r) for d, y, z, r in st], True, 40)
        g.door = (.47, 1.30)
        a, e = g.door
        glass = (1.00, 1.90)
        if not self.near:
            self.add(outer)
            for s in (1, -1):
                self.box("CREW PANE", "frit", (.13, e - .02), tuple(sorted((s * (w - .001), s * (w + .003)))), glass, 0)
            return
        t = .045
        inner = loft("I", "body", [ring(d, w - y - t, T - z - t, z0 + .05, max(.02, r - t)) for d, y, z, r in ((max(q[0], t), *q[1:]) for q in (st[0], *st[2:-1], (C - .06, 0, 0, .14)))], True, 40)
        M = manifold(outer) - manifold(inner)
        cuts = [(a, e, .02, T - .15), (.15, a - .075, glass[0], glass[1])]
        for d0, d1, q0, q1 in cuts:
            for s in (1, -1):
                hole = manifold(plate("H", "body", rounded(rect(-d1, q0, -d0, q1, 0), .035, 3 if self.close else 1), SIDE, min(s * (w - .20), s * (w + .05)), max(s * (w - .20), s * (w + .05))))
                M = M - hole
        self.add(solid("CREW CABIN", "body", M, 35))
        if door:                                                                              # its lining, light, as one sees it through the open door
            ring_ = lambda k: [ring(d, w - y - t - k, T - z - t - k, z0 + .05 + k, max(.02, r - t)) for d, y, z, r in ((max(q[0], t) + (k if j == 0 else 0), *q[1:]) for j, q in enumerate((st[0], *st[2:-1])))] + [ring(C - .06 - k, w - t - k, T - t - k, z0 + .05 + k, .095)]          # noqa: E731
            I = manifold(loft("I", "body", ring_(.001), True, 40)) - manifold(loft("J", "body", ring_(.007), True, 40))
            for d0, d1, q0, q1 in cuts:
                I = I - manifold(plate("H", "body", rect(-d1, q0, -d0, q1, 0), SIDE, w - .30, w + .05)) - manifold(plate("H", "body", rect(-d1, q0, -d0, q1, 0), SIDE, -w - .05, -w + .30))
            self.add(solid("CREW LINING", "light_grey", I, 35))
        for s in (1, -1):                                                                     # one dark band from the front corner to the lockers
            holes = [rounded(rect(q0, glass[0] + .015, q1, glass[1] - .015, 0), .03, 3 if self.close else 1) for q0, q1 in ((.165, a - .090),)] + [rect(a - .004, glass[0] - .031, e + .004, glass[1] + .031, 0)]
            self.sheet("CREW GLASS BAND", "frit", rounded(rect(.105, glass[0] - .030, C - .012, glass[1] + .030, 0), .03, 3 if self.close else 1), "side", *sorted((s * (w - .003), s * (w + .0035))), holes=holes)
            n = rounded(rect(.165, glass[0] + .015, a - .090, glass[1] - .015, 0), .03, 3 if self.close else 1)
            self.sheet("CREW PANE", "glass", n, "side", *sorted((s * (w + .001), s * (w + .004))))
        n0, h0 = len(self.out), dict(self.doors)
        for s, tail in ((1, ".L"), (-1, ".R")):
            n0, h0 = len(self.out), dict(self.doors)
            open_ = door and s > 0
            with self.move("crew_door" + tail, (a + .006, w - .02, 1.0), "z", -88.0, -88.0 if open_ else 0.0):             # its hinges in front
                k = .005
                o = rounded(rect(a + k, .02 + k, e - k, T - .15 - k, 0), .032, 3 if self.close else 1)
                win = rounded(rect(a + .055, glass[0], e - .055, glass[1], 0), .035, 3 if self.close else 1)
                self.sheet("CREW DOOR", "body", o, "side", w - .040, w + .002, .004, holes=[win])
                self.sheet("CREW PANE EDGE", "frit", rounded(rect(a + .020, glass[0] - .030, e - .020, glass[1] + .030, 0), .045, 3 if self.close else 1), "side", w + .001, w + .006,
                           holes=[rounded(rect(a + .075, glass[0] + .02, e - .075, glass[1] - .02, 0), .03, 3 if self.close else 1)])
                self.sheet("CREW PANE", "glass", rect(a + .070, glass[0] + .015, e - .070, glass[1] - .015, 0), "side", w + .0015, w + .0045)
                if self.close:                                                                # the small sliding window in it
                    q = rounded(rect(a + .22, glass[0] + .10, e - .12, glass[1] - .18, 0), .02, 2)
                    self.sheet("PANE FRAME", "frit", q, "side", w + .004, w + .0068, holes=[rounded(rect(a + .235, glass[0] + .115, e - .135, glass[1] - .195, 0), .015, 2)])
                    self.box("PANE FRAME", "frit", (e - .30, e - .288), (w + .004, w + .0068), (glass[0] + .11, glass[1] - .19), 0)
                self.box("DOOR LINING", "interior", (a + .05, e - .05), (w - .075, w - .040), (.08, glass[0] - .04), .02)
                x = e - .10
                self.box("DOOR HANDLE", "plate_white", (x - .040, x + .040), (w + .002, w + .034), (.36, .88), .018, 1)
                self.box("DOOR HANDLE", "black", (x - .022, x + .022), (w + .030, w + .037), (.44, .80), .010, 1)
            if s < 0:
                self.flip(n0, h0)
            self.box("CREW GUTTER", "black", (.20, C - .012), tuple(sorted((s * (w - .002), s * (w + .012)))), (T - .125, T - .112), .003)
        self.sheet("CREW ROOF", "body", _edge(W + .004, g.T, 5 if self.close else 2), "front", .20, C - .002)
        self.sheet("CREW ROOF", "body", [(-y, z) for y, z in _edge(W + .004, g.T, 5 if self.close else 2)], "front", .20, C - .002)
        # inside: a floor, two rows of seats back to back with their belts
        self.box("CREW FLOOR", "interior", (.06, C - .07), (-w + .06, w - .06), (.005, .03), 0)
        rows = [(C - .30, 1), (.24, -1)] if seats > 4 else [(C - .30, 1)]
        for d, s in rows:
            for y in (-.88, -.30, .30, .88):
                self.box("CREW SEAT", "seat", tuple(sorted((d + s * .08, d - s * .40))), (y - .24, y + .24), (.38, .50), .04 if self.close else 0, 2)
                self.box("CREW SEAT BACK", "seat", tuple(sorted((d + s * .06, d + s * .17))), (y - .24, y + .24), (.50, 1.18), .04 if self.close else 0, 2)
                self.box("CREW HEADREST", "seat", tuple(sorted((d + s * .07, d + s * .15))), (y - .13, y + .13), (1.22, 1.42), .04 if self.close else 0, 2)
                if self.close:                                                                # a breathing set in the back, its straps
                    self.box("SEAT STRAP", "yellow_hose", tuple(sorted((d + s * .050, d + s * .058))), (y - .13, y - .09), (.52, 1.12), 0)
                    self.box("SEAT STRAP", "yellow_hose", tuple(sorted((d + s * .050, d + s * .058))), (y + .09, y + .13), (.52, 1.12), 0)
                    self.pipe("AIR BOTTLE", "yellow_hose", [(d + s * .10, y, .62), (d + s * .10, y, 1.16)], .075, 10)
                self.box("SEAT FOOT", "interior", tuple(sorted((d + s * .05, d - s * .33))), (y - .16, y + .16), (.03, .38), .01)
        for y in (-.6, .6):
            self.pipe("GRAB RAIL", "yellow_hose", [(.30, y, T - .12), (C - .20, y, T - .12)], .015, 6)
        if steps:
            self.crew_steps(g, door)

    def crew_steps(self, g, down):
        """Below the crew cabin: the steps with their chequer plate, a panel each side of them, the filler behind its cap."""
        C, w, z0, z1 = g.C, W, g.low - .06, -.055
        f = max(.02, min(.12, C * .07))
        n0, h0 = len(self.out), dict(self.doors)
        for side in (1, -1):
            n0, h0 = len(self.out), dict(self.doors)
            self.box("STEP BACK", "chassis", (f, C), (w - .46, w - .44), (z0, z1), 0)
            for d in (f, C - .02):
                self.box("STEP CHEEK", "body", (d, d + .02), (w - .45, w - .012), (z0, z1), .003)
            m = (z0 + z1) / 2
            for z, h, y in ((z1 - .02, .16, w - .10), (m - .02, .10, w - .01)):
                self.box("STEP", "alu", (f + .02, C - .02), (w - .44, y), (z - .022, z), .004)
                self.chequer((f + .03, C - .03), (max(w - .30, y - .18), y - .01), z, pitch=.055)
                self.box("STEP FRONT", "body", (f + .02, C - .02), (y - .022, y), (z - h - (.03 if y < w - .05 else 0), z - .022), .005)
            self.box("STEP FRONT", "body", (f + .02, C - .02), (w - .03, w - .008), (z0, z0 + .17), .005)
            with self.move("crew_step" + (".L" if side > 0 else ".R"), ((f + C) / 2, w - .2, z0 - .02), "slide", (0.0, .24, -.06), 1.0 if down and side > 0 else 0.0):          # one more comes out from below when the door opens
                self.box("FOLD STEP", "alu", (f + .10, C - .10), (w - .34, w - .05), (z0 - .035, z0 - .010), .004)
                if self.near:
                    self.box("STEP EDGE", "yellow_hose", (f + .10, C - .10), (w - .054, w - .046), (z0 - .036, z0 - .009), 0)
            if self.near:
                self.box("STEP EDGE", "yellow_hose", (f + .05, C - .05), (w - .014, w - .006), (m - .040, m - .022), .003)
                self.box("STEP EDGE", "yellow_hose", (f + .05, C - .05), (w - .104, w - .096), (z1 - .040, z1 - .022), .003)
            if side > 0:
                if self.near:
                    self.lathe("FILLER CAP", "black", [(0, .03), (.045, .028), (.052, .015), (.052, 0), (0, 0)], (C - .20, w - .009, z0 + .085), "y", 10)
            if side < 0:
                self.flip(n0, h0)

    # ------------------------------------------------------------------ between the cab and the lockers
    def front_piece(self, g, d1, T=None):
        """What fills the place between cab and lockers: its front edge leans, louvres and a filler in it; the front wall behind it."""
        T, w = T or g.T, W - .006
        o = [(.0, g.low), (.0, .72), (.20, T - .02), (d1, T - .02), (d1, g.low)]
        for s in (1, -1):
            self.sheet("FRONT PIECE", "body", o, "side", *sorted((s * (w - .035), s * w)), .006)
            if self.near:
                for k in range(8 if self.close else 4):
                    z = .92 + .032 * k
                    self.box("LOUVRE", "black", (d1 - .20, d1 - .06), tuple(sorted((s * (w - .002), s * (w + .0025)))), (z, z + .016), 0)
                self.pipe("GRAB RAIL", "yellow_hose", [(d1 - .30, s * (w - .01), .30), (d1 - .30, s * (w + .045), .33), (d1 - .22, s * (w + .045), .84), (d1 - .22, s * (w - .01), .87)], .015, 8, bend=.04)
        self.box("FRONT WALL", "body", (.20, d1), (-w + .03, w - .03), (T - .05, T - .02), 0)
        self.sheet("FRONT WALL", "body", [(.0, .0), (.03, .0), (.03, .72), (.23, T - .02), (.20, T - .02), (.0, .72)], "side", -w + .03, w - .03)
        r = max(.02, min(.40, (self.v.gap or .1) - .045))
        self.box("CREW BELLOWS", "black", (-r, .03), (-W + .20, W - .20), (.10, min(.80, T)), .02, 1) if self.near else None

    def blue_edge(self, g, n=4):
        """Blue lamps lying along the roof's edge on both sides, each a leaning bar in its black foot."""
        d0, d1 = g.bays[0].d[0] + .12, g.end - .34
        for k in range(n):
            a, e = d0 + (d1 - d0) * k / n, d0 + (d1 - d0) * (k + 1) / n - .09
            z = g.T + .036
            o = [(a, z + .012), (a + .06, z + .070), (e, z + .070), (e - .06, z + .012)]
            p = tagged(plate("BLUE LIGHT", "lens_blue", [(-d, h) for d, h in o][::-1], SIDE, W - .075, W - .012, .008 if self.close else 0), f"blue_edge_{k + 1}.L", "face")
            q = Lamp(f"blue_edge_{k + 1}.L", "beacon_blue", (-(a + e) / 2, W - .012, z + .04), (0.0, 1.0, 0.0), e - a, .06)
            self.pair([p], [q])
            if self.near:
                self.box("BLUE LIGHT FOOT", "black", (a, e), (W - .085, W - .008), (z - .004, z + .012), .003, both=True)

    def big_boxes(self, g, d0, d1, h=.42, sides=(1, -1), open_=False):
        """Boxes of chequer plate over the whole roof, a way to walk between them."""
        for s in sides:
            y0, y1 = (.30, W - .14) if len(sides) == 2 else (-.55, W - .14)
            y = tuple(sorted((s * y0, s * y1)))
            z0, z1 = g.T - .02, g.T + h
            if open_ and self.near:                                                             # hollow, with what lies in it
                a, e, t, zi = y[0], y[1], .012, z1 - .035
                for p, q in (((d0, d1), (a, a + t)), ((d0, d1), (e - t, e)), ((d0, d0 + t), (a, e)), ((d1 - t, d1), (a, e))):
                    self.box("ROOF LOCKER", "alu", p, q, (z0, zi), 0)
                self.box("ROOF LOCKER", "black", (d0, d1), (a, e), (z0, z0 + .03), 0)
                n = max(2, int((d1 - d0 - .1) / .74))
                for k in range(n):
                    c = d0 + (d1 - d0) * (k + .5) / n
                    if k % 2:
                        self.crate(c - .28, c + .28, a + .06, e - .06, z0 + .03, zi - z0 - .10, "mark_blue" if k % 4 == 1 else "red_hose")
                    else:                                                                    # shovels and brooms, their handles along the box
                        for x in (c - .25, c + .16):
                            self.box("TOOL REST", "black", (x - .022, x + .022), (a + .04, e - .04), (z0 + .03, z0 + .145), 0)
                        for i in range(4):
                            y1 = a + .10 + (e - a - .20) * i / 3
                            self.pipe("TOOL HANDLE", "plywood", [(c - .34, y1, z0 + .16), (c + .34, y1, z0 + .16)], .016, 6)
                            self.box("TOOL HEAD", "steel" if i % 2 else "red_hose", (c + .22, c + .36), (y1 - .07, y1 + .07), (z0 + .13, z0 + .16), .004)
            else:
                self.box("ROOF LOCKER", "alu", (d0, d1), y, (z0, z1 - .035), .004)
            pivot = s * y0
            outer = y[1] if s > 0 else y[0]
            if self.close:
                lid_fittings(self, d0, d1, pivot, outer, z1 - .035, s, open_)
            with self.move("roof_locker" + (".L" if s > 0 else ".R"), ((d0 + d1) / 2, pivot, z1 - .035), "x", 95.0 * s, 95.0 * s if open_ else 0.0):
                self.box("ROOF LOCKER LID", "alu", (d0 - .012, d1 + .012), (y[0] - .012, y[1] + .012), (z1 - .034, z1), .006)
                self.chequer((d0 + .02, d1 - .02), (y[0] + .02, y[1] - .02), z1, pitch=.115)
            if self.near:
                n = max(2, round((d1 - d0) / .9))
                q = outer + s * .001
                self.tread((d0, d1), (z0, z1 - .04), q, s)
                for k in range(n + 1):
                    d = d0 + .02 + (d1 - d0 - .04) * k / n
                    self.box("LOCKER RIB", "alu", (d - .02, d + .02), tuple(sorted((q, q + s * .010))), (z0 + .01, z1 - .04), .002)
                for k in range(n):
                    d = d0 + (d1 - d0) * (k + .5) / n
                    self.box("BOX LATCH", "steel", (d - .035, d + .035), tuple(sorted((q, q + s * .022))), (z1 - .13, z1 - .02), .004)

    # ------------------------------------------------------------------ the rear
    def rear(self, g, open_=False, hatch="yellow", ladder=True, pump=True, blue=True, bar=True, mat="slats", how=1.0, half=.62, shut=True, low=-.44, plate_at=None):
        """The rear: corner posts with their lamps, hatched panels, the shutter over the pump, the lamps above it, the step and what a tow bar holds."""
        L, w, T, H = g.L, W, g.T, g.head
        z0, z1 = low, T + .012
        c = .10
        post = [(-(L - .135), w - .001), (-(L - c), w - .001), (-(L - c * .30), w - c * .30), (-L, w - c), (-L, w - .155), (-(L - .135), w - .155)]
        o = _bend(post, .045, 5 if self.close else 2 if self.near else 0, closed=True)
        self.pair([plate("CORNER POST", "body", o, _top(), z0, z1, .008 if self.close else 0)])
        d = L - .028                                                                         # the plate between them
        y1 = w - .15
        if shut:
            zb = SILL - .16
            for a, e in ((half, y1), (-y1, -half)):
                self.sheet("REAR PANEL", "body", rect(a, z0 + .12, e, H + .02, 0), "front", d - .02, d)
            if self.near:
                mats = {"yellow": ("lens_red", "bright_yellow"), "white": ("lens_red", "plate_white"), "blue": ("mark_blue", "plate_white")}.get(hatch)
                for a, e, k in ((half + .02, y1 - .005, -1), (-y1 + .005, -half - .02, 1)) if mats else ():
                    if self.close:
                        self.stripes("front", (a, e), (z0 + .14, H), d, mats, step=.105, lean=k, name="HATCHED REAR", thick=.0016, out=-1)
                    else:
                        self.flat_stripes((a, e), (z0 + .14, H), d + .004, mats, .105, k)
            self.shutter(-half, half, zb, H, d, mat, face="rear", up=how if open_ else 0.0)
            self.box("REAR PANEL", "body", (d - .02, L + .014), (-half, half), (z0 + .10, zb), .008)              # (before the frame's last beam)
        self.sheet("REAR HEAD", "body", rect(-y1, H + .02, y1, T - .004, 0), "front", d - .03, d + .004)
        # high up: stop lamps, indicators, the bar that sends traffic past, a work light each side
        zl = (H + T) / 2 + .02
        if bar:
            self.box("WARNING BAR", "black", (d + .002, d + .034), (-.50, .50), (zl - .048, zl + .048), .008)
            for k in range(3):
                y = .085 + .16 * k
                self.lamp("WARNING LAMP", f"body_beacon_{k + 1}.L", "beacon", (.012, .125, .062), (-(d + .038), y, zl), (-1, 0, 0), .004 if self.close else 0, "lens_amber", both=True)
        self.work_lamp(d + .035, .60, zl + .005, "rear_work", (-1, 0, -.35), both=True, size=.10)
        e = L + .001
        for nm, kind, z, mt, fn in (("high_stop.L", "stop", 1.42, "lens_red", ""), ("high_turn.L", "indicator", 1.29, "lens_amber", "left"),
                                    ("tail.L", "tail", .30, "lens_red", ""), ("turn_rear.L", "indicator", .17, "lens_amber", "left"), ("reverse.L", "reversing", .04, "lens_white", ""), ("stop.L", "stop", -.09, "lens_red", "")):
            self.round("REAR LAMP", nm, kind, e, w - .125, z, .050, mt, True, fn)
        self.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.02, .10, .08), (-(L + .008), w - .125, -.21), (-1, 0, 0), .006 if self.close else 0, "lens_red")
        p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.010, .09, .045), (-(L + .004), w - .125, -.30), (-1, 0, 0), .004 if self.close else 0)
        self.pair([p], [q])
        if blue:
            self.blue_corner(L, w - .001, T - .255, T - .075, "blue_rear.L")
        yp, zp, dp = plate_at or (0.0, z0 + .055, L)                                             # (trolleys would hide it below: then it is on the hatched panel)
        self.add(*number_plate(np.array([-(dp + .004), yp, zp]), np.array([-1.0, 0, 0])))
        self.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .006), (-(dp + .045), yp, zp + .073), (0, 0, -1), .002 if self.close else 0, "white_lamp")
        self.box("PLATE LAMP HOUSING", "black", (dp, dp + .058), (yp - .09, yp + .09), (zp + .076, zp + .095), .005)
        # the step one stands on, the bar below that keeps a car out, the tow bar's jaw
        self.box("REAR SILL", "body", (L - .10, L), (-w + .10, w - .10), (z0, z0 + .115), .010, 2)
        self.box("REAR STEP", "alu", (L - .26, L - .005), (-w + .16, w - .16), (z0 + .115, z0 + .130), .004)
        self.beam("UNDERRUN BAR", "galv", (L - .16, -1.08, z0 - .10), (L - .16, 1.08, z0 - .10), .06, .12, .010)
        for y in (-.42, .42):
            self.box("UNDERRUN STAY", "galv", (L - .19, L - .13), (y - .035, y + .035), (z0 - .10, -.10), .006)
        if self.near:
            for y in (-.62, .62):
                self.lathe("TOW EYE", "red_hose", [(.022, -.012), (.045, -.012), (.045, .012), (.022, .012)], (L + .035, y, z0 + .03), "y", 10)
        n0 = len(self.out)
        if pump and shut and self.close and not open_:
            self.impeller(d - .30, SILL - .16)
        if pump and open_ and shut:
            self.pump(g, -half + .04, half - .04, SILL - .16, H, d)
        elif open_ and shut:
            self.rear_bay(g, half, SILL - .16, H, d)
        self.load = self.load | {p.name for p in self.out[n0:]}
        if ladder:
            self.climb(g, -(half + y1) / 2 - .02, d)

    def flat_stripes(self, u, v, d, mats, step, lean, name="HATCHED REAR", look=-1):
        """The hatching as one sheet without edges, looking to the rear (``look`` = 1: to the front)."""
        s, h = step * math.sqrt(2), v[1] - v[0]
        got = ([], [], []), ([], [], [])
        for k, q in enumerate(np.arange(math.floor((u[0] - h) / s) * s, u[1] + h + s, s)):
            P = [(q, v[0]), (q + s, v[0]), (q + s + lean * h, v[1]), (q + lean * h, v[1])]
            for side, at in ((1, u[0]), (-1, u[1])):                                             # cut off at both edges of the panel
                out = []
                for a, e in zip(P, P[1:] + P[:1]):
                    ia, ie = side * (a[0] - at) >= 0, side * (e[0] - at) >= 0
                    if ia:
                        out.append(a)
                    if ia != ie:
                        f = (at - a[0]) / (e[0] - a[0])
                        out.append((at, a[1] + f * (e[1] - a[1])))
                P = out
            if len(P) > 2:
                V, T, n = *got[k % 2][:2], len(got[k % 2][0])
                V += [(-d, y, z) for y, z in P]
                T += [(n, n + i, n + i + 1) for i in range(1, len(P) - 1)]
        for mat, (V, T, _n) in zip(mats, got):
            if T:
                V, T = np.array(V, float), np.array(T)
                N = np.tile([float(look), 0.0, 0.0], (len(V), 1))
                self.add(Part(name, mat, *auto_smooth(V, facing(V, T, N), 5)))

    def bars(self, name, mat, ends, r):
        """Many thin bars seen from 5 m, ``[((d, y, z), (d, y, z)), …]``: three sides each and no ends, six triangles a bar."""
        V, N, T = [], [], []
        for A, E in ends:
            A, E = np.array((-A[0], *A[1:]), float), np.array((-E[0], *E[1:]), float)
            t = (E - A) / np.linalg.norm(E - A)
            u = np.cross(t, (0, 1, 0) if abs(t[1]) < .9 else (0, 0, 1))
            u /= np.linalg.norm(u)
            w = np.cross(t, u)
            ring = [r * (math.cos(q) * u + math.sin(q) * w) for q in (2 * math.pi * k / 3 for k in range(3))]
            for k in range(3):
                p, q, n = ring[k], ring[(k + 1) % 3], len(V)
                V += [A + p, A + q, E + q, E + p]
                N += [(p + q) / np.linalg.norm(p + q)] * 4
                T += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
        self.lay(name, mat, V, N, T)

    def lay(self, name, mat, V, N, T):
        """Triangles as they are, each turned to the side its normal looks to."""
        V, N, T = np.array(V, float), np.array(N, float), np.array(T)
        turned = np.einsum("ij,ij->i", np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), N[T[:, 0]]) < 0
        T[turned] = T[turned][:, ::-1]
        self.add(Part(name, mat, V=V, T=T, N=N))

    def folded_steps(self, g, half=.62, sides=(1, -1), winch=False):
        """Footboards of steel mesh, folded up against the hatched panels, and the shackles below for a tow rope."""
        L, z0, z1 = g.L, -.16, .26
        y0, y1 = half + .03, W - .20
        for s in sides:
            a, e = sorted((s * y0, s * y1))
            for z in (z0, z1 - .03):
                self.box("MESH STEP", "alu", (L + .004, L + .030), (a, e), (z, z + .03), .004)
            for y in (a, e - .028):
                self.box("MESH STEP", "alu", (L + .004, L + .030), (y, y + .028), (z0, z1), .004)
            if self.near:                                                                  # the mesh: bars crossing at a slant
                n, h, w = 6 if self.close else 3, z1 - z0 - .06, e - a - .05
                for lean in (1, -1):
                    for k in range(n):
                        c = z0 + .03 + h * (k + .5) / n
                        q0, q1 = max(z0 + .03, c - w / 2), min(z1 - .03, c + w / 2)
                        self.pipe("MESH BAR", "alu", [(L + .017, (a + e) / 2 + lean * (q - c), q) for q in (q0, q1)], .005, 4)
                for y in (a + .05, e - .05):
                    self.lathe("STEP HINGE", "steel", [(0, -.03), (.014, -.03), (.014, .03), (0, .03)], (L + .022, y, z0 - .008), "y", 8)
        if winch:                                                                             # the rope's way out: four rollers in a frame, its hook
            c, z, h, w = .47, g.low + .07, .055, .115
            self.box("WINCH FRAME", "black", (L + .001, L + .020), (c - w - .03, c + w + .03), (z - h - .03, z + h + .03), .006)
            for s in (1, -1) if self.near else ():
                self.pipe("WINCH ROLLER", "steel", [(L + .045, c - w, z + s * h * .75), (L + .045, c + w, z + s * h * .75)], .020, 8)
                self.pipe("WINCH ROLLER", "steel", [(L + .045, c + s * w, z - h), (L + .045, c + s * w, z + h)], .020, 8)
            if self.near:
                self.pipe("WINCH HOOK", "red_hose", [(L + .05, c, z), (L + .10, c, z - .02), (L + .11, c, z - .09), (L + .07, c, z - .12), (L + .055, c, z - .085)], .014, 8, bend=.03)
        if self.near:
            z = g.low
            for y in (-.30,) if winch else (-.30, .30):
                self.pipe("TOW SHACKLE", "steel", [(L + .012, y - .038, z + .06), (L + .045, y - .042, z - .02), (L + .045, y, z - .075), (L + .045, y + .042, z - .02), (L + .012, y + .038, z + .06)], .013, 8, bend=.03)
                self.lathe("SHACKLE BOLT", "steel", [(0, -.058), (.016, -.058), (.016, .058), (0, .058)], (L + .012, y, z + .06), "y", 10)

    def tread(self, d, z, y, out, pitch=.10):
        """Chequer plate on an upright side: ``out`` = +1 / -1 the way it looks across the truck."""
        if not self.close:
            return
        q, V, T = pitch / math.sqrt(2), [], []
        for i, a in enumerate(np.arange(d[0] + q * .7, d[1] - q * .5, q)):
            for j, c in enumerate(np.arange(z[0] + q * .7, z[1] - q * .5, q)):
                u = np.array([1.0, 1.0 if (i + j) % 2 else -1.0]) / math.sqrt(2) * pitch * .40
                w, k = np.array([-u[1], u[0]]) * .28, len(V)
                V += [(-(a + e[0]), y, c + e[1]) for e in (u, w, -u, -w)] + [(-a, y + out * .003, c)]
                T += [(k + b, k + (b + 1) % 4, k + 4) for b in range(4)]
        if V:
            V, T = np.array(V), np.array(T)
            self.add(Part("CHEQUER PLATE", "alu", *auto_smooth(V, facing(V, T, np.tile([0, out, 0.0], (len(V), 1))), 5)))

    def bumper_monitor(self, v, turned=0.0, raised=0.0):
        """A small water cannon on the truck's bumper, on a bracket of its own."""
        d, z = -((v.nose or 2.10) + .13), 1.02 - (v.frame_z or .95)
        self.box("CANNON BRACKET", "black", (d - .11, d + .19), (-.13, .13), (z - .03, z), .006)
        for s in (1, -1) if self.near else ():
            self.sheet("CANNON BRACKET", "black", [(d - .09, z - .03), (d + .19, z - .03), (d + .19, z - .20)], "side", s * .10 - .005, s * .10 + .005)
        self.pipe("CANNON PIPE", "red_hose", [(d + .19, 0.0, z - .16), (d, 0.0, z - .16), (d, 0.0, z)], .045, 10, bend=.06)
        self.monitor(d, 0.0, z, turned, raised, "red_hose", "bumper_monitor", .62, "Bumper monitor")

    def climb(self, g, y, d):
        """The ladder to the roof with the two yellow hoops one holds at its top."""
        z0, z1 = -.30, g.T - .06
        self.ladder(d + .085, y, z0, z1, w=.34, mat="alu")
        for s in (-1, 1) if self.near else ():
            if self.close:
                at = y + s * .17
                for h in (z0 + .22, z1 - .20):
                    self.box("LADDER BRACKET", "steel", (d, d + .018), (at - .038, at + .038), (h - .055, h + .055), 0)
                    for t in (-.035, .035):
                        rod(self, "ANCHOR BOLT", "chrome", [(d + .018, at, h + t), (d + .028, at, h + t)], .010, 6)
                for h in np.arange(z0 + .10, z1 - .04, .28) if s > 0 else ():
                    self.box("RUNG STRIP", "black", (d + .074, d + .095), (y - .145, y + .145), (h + .012, h + .017), 0)
            a = y + s * .19
            self.pipe("ROOF HOOP", "yellow_hose", [(d + .06, a, g.T - .30), (d + .09, a, g.T + .10), (d + .02, a, g.T + .27), (d - .32, a, g.T + .27), (d - .40, a, g.T + .02)], .017, 8, bend=.08)

    def rear_bay(self, g, half, z0, z1, d):
        """The rear locker without a pump: a rack with drawers and the tall things."""
        self.box("LOCKER BACK", "light_grey", (d - .82, d - .80), (-half, half), (z0, z1), 0)
        for y in (-half, half - .014):
            self.box("LOCKER WALL", "alu", (d - .80, d - .05), (y, y + .014), (z0, z1), 0)
        self.box("LOCKER FLOOR", "alu", (d - .80, d - .03), (-half, half), (z0 - .02, z0 - .002), 0)
        n0 = len(self.out)
        self.drawers(-half + .03, half - .03, -.70, 0.0, z0, z0 + .75, 3)
        self.shelf(-half + .04, half - .04, -.70, 0.0, z0 + 1.10)
        for k in range(3):
            self.crate(-half + .06 + .38 * k, -half + .40 + .38 * k, -.60, -.02, z0 + 1.10, .26 if k else .20, "alu" if k != 1 else "mark_blue")
        self.stretcher(-half + .05, half - .05, -.50, -.05, z0 + .80)
        R = turn("z", 90)
        self.out[n0:] = [p.moved(R, (-(d - .06), 0, 0)) for p in self.out[n0:]]

    def stretcher(self, d0, d1, y0, y1, z):
        self.box("STRETCHER", "orange_plate", (d0, d1), (y0, y1), (z, z + .06), .03, 2)
        if self.near:
            for d in np.linspace(d0 + .1, d1 - .1, 5):
                self.box("STRETCHER GRIP", "black", (d - .045, d + .045), (y1 - .012, y1 + .002), (z + .018, z + .044), .010)

    def impeller(self, p, z0):
        self.lathe("PUMP CASING", "castiron", [(0, .10), (.12, .10), (.20, .04), (.22, -.06), (.22, -.20), (0, -.20)], (p - .06, 0, z0 + .28), (-1, 0, 0), 16)

    def pump(self, g, y0, y1, z0, z1, d):
        """The pump at the rear, as the crew sees it when the shutter is up: the stainless panel with its gauges and screen, outlets with their handwheels on both
        sides, the suction inlet in the middle, the first hose on its reel above."""
        p = d - .30                                                                          # the panel's face
        self.box("LOCKER BACK", "light_grey", (d - .84, d - .82), (y0 - .04, y1 + .04), (z0 + .52, z1), 0)
        for y in (y0 - .04, y1 + .026):
            self.box("LOCKER WALL", "alu", (d - .82, d - .05), (y, y + .014), (z0, z1), 0)
        self.box("LOCKER FLOOR", "alu", (d - .82, d - .03), (y0 - .04, y1 + .04), (z0 - .02, z0 - .002), 0)
        zc = z0 + 1.12
        self.sheet("PUMP PANEL", "stainless", [(y0, z0 + .52), (y1, z0 + .52), (y1, zc), (y0, zc)], "front", p - .015, p, .003)
        self.box("PUMP SCREEN", "black", (p, p + .03), (-.17, .17), (z0 + .76, z0 + 1.02), .012, 2)
        self.box("PUMP SCREEN", "glass", (p + .030, p + .032), (-.14, .14), (z0 + .80, z0 + .99), .003)
        for y, reading in zip((-.42, -.29, .29, .42), (.12, .31, .56, .22)):
            self.dial((p + .025, y, z0 + .95), (-1, 0, 0), .055, reading)
        if self.close:
            for k in range(8):
                y = -.44 + .125 * k + (.01 if k > 3 else 0)
                self.box("PUMP SWITCH", ("mark_green", "red_hose", "yellow_hose", "black")[k % 4], (p, p + .014), (y - .018, y + .018), (z0 + .66, z0 + .70), .005)
                self.box("PUMP SURROUND", "black", (p, p + .008), (y - .024, y + .024), (z0 + .654, z0 + .706), .004)
                # Level marks below each pair of valve controls.
                for j in range(1 + k % 4):
                    q = y - .005 * (k % 4) + j * .010
                    self.box("PUMP INDEX", "black", (p, p + .002), (q - .003, q + .003), (z0 + .622, z0 + .638), 0)
        # the pump itself below, half hidden: its cast casing, the inlet, two outlets a side with their wheels
        self.impeller(p, z0)
        self.coupling((p + .04, 0, z0 + .28), (-1, 0, 0), .075, "alu", "alu")
        for s in (1, -1):
            for k, z in enumerate((z0 + .16, z0 + .38)):
                y = s * (.27 + .16 * (k == 0))
                self.pipe("PUMP PIPE", "castiron", [(p - .14, s * .12, z0 + .30), (p - .10, y, z), (p + .02, y, z)], .045, 8, bend=.08)
                self.coupling((p + .02, y, z), (-1, 0, -.35), .048, "alu", "red_hose" if s > 0 else "mark_blue")
                self.pipe("PUMP VALVE", "castiron", [(p - .02, y, z), (p + .045, y + s * .02, z + .074)], .024, 8)
                self.handwheel((p + .045, y + s * .02, z + .074), (-.88, 0, .475), .042, "red_hose" if s > 0 else "mark_blue")
        # the first hose on its reel
        c = (p - .16, 0, zc + .30)
        self.lathe("HOSE REEL", "alu", [(0, .44), (.27, .44), (.27, .425), (.10, .425), (.10, -.425), (.27, -.425), (.27, -.44), (0, -.44)], c, "y", 20)
        n = 25 if self.close else 5
        prof = [(.09, -.42)]
        for k in range(n):
            e = .84 / n
            prof += [(.203, -.42 + e * k), (.220, -.42 + e * (k + .36)), (.220, -.42 + e * (k + .64))]
        self.lathe("REEL HOSE", "red_hose", [*prof, (.205, .42), (.09, .42)], c, "y", 15 if self.close else 10, angle=65)
        yb = y1 - .075                                                                       # the branch pipe in its clips on the wall beside the reel, the rollers the hose runs over
        self.pipe("BRANCH PIPE", "black", [(p + .10, yb, zc + .02), (p + .10, yb, zc + .30)], .028, 8)
        self.pipe("BRANCH PIPE", "red_hose", [(p + .10, yb, zc + .30), (p + .10, yb, zc + .37)], .034, 8)
        for z in (zc + .07, zc + .24):
            self.box("PIPE CLIP", "steel", (p + .062, p + .138), (yb - .005, y1 + .028), (z, z + .025), .003)
        if self.close:
            pump_face(self, p, z0, yb)
        for z in (zc + .006, zc + .080):
            self.pipe("HOSE ROLLER", "stainless", [(p + .09, y0 + .02, z), (p + .09, yb - .06, z)], .014, 8)
        for y in (y0 + .01, yb - .06):
            self.box("ROLLER STAY", "steel", (p - .01, p + .11), (y, y + .008), (zc - .01, zc + .10), 0)
        for i in range(5):                                                                   # how much water is left
            self.box("TANK LEVEL", "mark_blue" if i else "red_hose", (p, p + .006), (y0 + .035, y0 + .075), (z0 + .60 + .062 * i, z0 + .652 + .062 * i), 0)

    def disc(self, name, mat, r, h, c, n):
        """A plain round disc across the truck, ``n`` corners."""
        a = np.linspace(0, 2 * math.pi, n + 1)[:-1]
        self.sheet(name, mat, [(c[0] + r * math.cos(t), c[2] + r * math.sin(t)) for t in a], "side", c[1] - h, c[1] + h)

    def trolleys(self, g, n=2, fill="hose"):
        """Trolleys on their carrier behind the rear: two wheels, a drum of hose between them, the handle one pulls it by."""
        d, z = g.L + .10, -.14
        R = .30
        at = {1: (.36,), 2: (.52, -.28)}[n]
        self.box("TROLLEY CARRIER", "body", (g.L - .02, g.L + .40), (min(at) - .34, max(at) + .34), (-.535, -.480), .010)
        for y in (min(at) - .28, max(at) + .28):
            self.box("TROLLEY CARRIER", "body", (g.L - .02, g.L + .62), (y - .035, y + .035), (-.480, -.425), .010)
            if self.near:
                self.stripes("front", (y - .034, y + .034), (-.478, -.427), g.L + .621, step=.05, thick=.002, out=-1)
        for k, y in enumerate(at):
            c = (d + .24, y, z)
            for s in (1, -1):
                q = (c[0], y + s * .305, z)
                if self.near and not self.close:                                                 # round from 5 m too: many corners, few steps
                    self.disc("TROLLEY TYRE", "rubber", R, .035, q, 18)
                    self.disc("TROLLEY WHEEL", "red_hose", R * .76, .038, q, 14)
                    continue
                self.lathe("TROLLEY TYRE", "rubber", [(R * .74, -.035), (R * .97, -.035), (R, -.022), (R, .022), (R * .97, .035), (R * .74, .035)], q, "y", 18)
                self.lathe("TROLLEY WHEEL", "red_hose", [(0, .026), (.045, .026), (.055, .012), (R * .60, .004), (R * .70, .022), (R * .76, .022), (R * .76, -.022), (R * .70, -.022), (R * .60, -.012), (0, -.012)], q, "y", 18)
            if self.close:
                rod(self, "TROLLEY AXLE", "steel", [(c[0], y - .36, z), (c[0], y + .36, z)], .024)
                for side in (-1, 1):
                    q = y + side * .297
                    self.box("TROLLEY CATCH", "steel", (c[0] + .10, c[0] + .14), (q - .05, q + .05), (-.48, -.394), .006)
                    self.box("TROLLEY CATCH", "red_hose", (c[0] + .13, c[0] + .19), (q - .024, q + .024), (-.425, -.39), 0)
            if fill == "hose" or k:
                if self.close:
                    for side in (-1, 1):
                        q = y + side * .149
                        self.lathe("HOSE STRAP", "black", [(.226, -.014), (.243, -.014), (.243, .014), (.226, .014)], (c[0], q, z), "y", 12)
                        self.box("STRAP CLIP", "steel", (c[0] + .24, c[0] + .25), (q - .024, q + .024), (z - .019, z + .019), 0)
                m = 5 if self.close else 3
                prof = [(.05, -.24)]
                for j in range(m):
                    e = .48 / m
                    prof += [(.213, -.24 + e * j), (.238, -.24 + e * (j + .10)), (.238, -.24 + e * (j + .9))]
                self.lathe("TROLLEY HOSE", "hose_white", [*prof, (.213, .24), (.05, .24)], c, "y", 18, angle=48)
                if self.close:
                    self.box("HOSE CLIP", "black", (c[0] + .223, c[0] + .261), (y - .047, y + .047), (z - .046, z + .046), 0)
                    self.coupling((c[0] + .248, y, z), (-1, 0, 0), .044, cap="steel")
                for s in (1, -1):
                    self.lathe("TROLLEY DRUM", "red_hose", [(0, -.008), (.27, -.008), (.27, .008), (0, .008)], (c[0], y + s * .252, z), "y", 18)
            else:                                                                              # cones and lamps for the road
                self.box("TROLLEY BOX", "alu", (c[0] - .20, c[0] + .20), (y - .24, y + .24), (z - .16, z + .16), .01)
                self.cone(c[0], y - .10, z + .16, .50, 3)
                self.board(c[0] + .202, y, z, .46, .30, -1, mats=("lens_red", "bright_yellow"))
            zt, x = z + 1.00, d + .02
            for s in (1, -1):
                self.pipe("TROLLEY HANDLE", "body", [(c[0], y + s * .27, z), (x + .06, y + s * .27, z + .28), (x, y + s * .22, z + .86), (x - .01, y + s * .20, zt)], .015, 8)
                if self.near:
                    for j in range(5):
                        t0 = .34 + .09 * j
                        a, e = (x + .06 - .06 * (t0 - .28) / .58, y + s * (.27 - .05 * (t0 - .28) / .58), z + t0), (x + .06 - .06 * (t0 + .05 - .28) / .58, y + s * (.27 - .05 * (t0 + .05 - .28) / .58), z + t0 + .05)
                        self.pipe("TROLLEY SLEEVE", "red_hose", [a, e], .0165, 8)
            self.pipe("TROLLEY HANDLE", "body", [(x - .01, y - .20, zt), (x - .01, y + .20, zt)], .015, 8)

    # ------------------------------------------------------------------ the roof
    def deck(self, g, d0=None, rail=True):
        """The roof one walks on: chequer plate, a low rail each side."""
        d0 = g.D if d0 is None else d0
        z = g.T - .02
        self.box("ROOF DECK", "alu", (d0, g.L - .03), (-W + .12, W - .12), (z - .03, z), 0)
        self.chequer((d0 + .10, g.L - .22), (-W + .20, W - .20), z, pitch=.155) if self.close else None
        self.box("ROOF END", "body", (g.L - .16, g.L - .03), (-W + .14, W - .14), (z, g.T + .026), .010)
        if rail and self.near:
            y = W - .105
            for s in (1, -1):
                self.pipe("ROOF RAIL", "alu", [(d0 + .15, s * y, z + .04), (d0 + .15, s * y, g.T + .115), (g.L - .30, s * y, g.T + .115), (g.L - .30, s * y, z + .04)], .017, 8, bend=.05)
                for d in np.arange(d0 + 1.1, g.L - .8, 1.0):
                    self.pipe("ROOF RAIL", "alu", [(d, s * y, z), (d, s * y, g.T + .115)], .012, 6)

    def flat_ladder(self, d0, d1, y, z, w=.44, parts=2, ends="red_hose"):
        """A push-up ladder lying on the roof: its parts one in the other, coloured ends, rollers it slides on."""
        for k in range(parts):
            q, a, e, zz = w / 2 - .045 * k, d0 + .10 * k, d1 - .14 * k, z + .070 * k
            for s in (1, -1):
                self.box("ROOF LADDER", "alu", (a, e), (y + s * q - .014, y + s * q + .014), (zz, zz + .066), .005)
                if self.near:
                    for c in ((a - .02, a + .06), (e - .06, e + .02)):
                        self.box("LADDER END", ends, c, (y + s * q - .018, y + s * q + .018), (zz - .003, zz + .069), .006)
            for d in np.arange(a + .16, e - .08, .28) if self.near else ():
                self.pipe("ROOF LADDER RUNG", "alu", [(d, y - q, zz + .033), (d, y + q, zz + .033)], .015, 6)
        if self.close:
            gantry(self, d0, d1, y, z, w / 2)
            return
        for d in (d0 + .5, d1 - .5):
            self.box("LADDER REST", "black", (d - .04, d + .04), (y - w / 2 - .05, y + w / 2 + .05), (z - .06, z - .004), .008)

    def suction(self, d0, d1, y, z, n=3):
        """Suction hoses lying side by side in their trough: ribbed, a coupling at each end."""
        for k in range(n):
            q = y + (k - (n - 1) / 2) * .155
            self.pipe("SUCTION HOSE", "black", [(d0 + .06, q, z + .068), (d1 - .06, q, z + .068)], .058, 10)
            if self.close:
                for d in np.arange(d0 + .12, d1 - .08, .11):
                    self.lathe("SUCTION HOSE RIB", "black", [(.056, -.010), (.063, 0), (.056, .010)], (d, q, z + .068), "x", 5)
            for d, s in ((d0 + .03, -1), (d1 - .03, 1)):
                self.lathe("COUPLING", "alu", [(0, -.035), (.066, -.035), (.074, -.01), (.074, .025), (.060, .035), (0, .035)], (d, q, z + .068), "x", 10)
        for d in (d0 + .35, d1 - .35):
            self.box("HOSE REST", "alu", (d - .025, d + .025), (y - n * .0775 - .02, y + n * .0775 + .02), (z - .02, z + .012), .004)
            if self.near:
                self.box("HOSE STRAP", "black", (d - .02, d + .02), (y - n * .0775 - .01, y + n * .0775 + .01), (z + .127, z + .134), .003)

    def roof_box(self, d0, d1, y, z, w=.62, h=.34, open_=False, node="roof_box"):
        """A box on the roof with a lid of chequer plate."""
        self.box("ROOF BOX", "alu", (d0, d1), (y - w / 2, y + w / 2), (z, z + h - .03), .008)
        with self.move(node, ((d0 + d1) / 2, y + (w / 2 if y >= 0 else -w / 2), z + h - .02), "x", -100.0 if y >= 0 else 100.0, (-100.0 if y >= 0 else 100.0) if open_ else 0.0):
            self.box("ROOF BOX LID", "alu", (d0 - .010, d1 + .010), (y - w / 2 - .010, y + w / 2 + .010), (z + h - .03, z + h), .008)
            self.chequer((d0 + .02, d1 - .02), (y - w / 2 + .02, y + w / 2 - .02), z + h, pitch=.085)
        if self.near:
            s = -1 if y >= 0 else 1
            for d in (d0 + .25, d1 - .25):
                self.box("BOX LATCH", "steel", (d - .03, d + .03), tuple(sorted((y + s * (w / 2 + .012), y + s * (w / 2 + .024)))), (z + h - .11, z + h - .01), .004)

    def monitor(self, d, y, z, turned=0.0, raised=0.0, mat="red_hose", node="monitor", size=1.0, mark="Roof monitor"):
        """A water cannon: its foot turns, the barrel goes up and down. The mark for the water stands at its mouth (``tasks/0898/JET-API.md``)."""
        k = size
        self.lathe("MONITOR FOOT", "alu", [(0, 0), (.14 * k, 0), (.14 * k, .018), (.09 * k, .022), (.075 * k, .10 * k), (0, .10 * k)], (d, y, z), "z", 16)
        if self.close:
            self.bolts([(d + .112 * k * math.cos(t), y + .112 * k * math.sin(t), z + .019) for t in np.arange(8) * math.pi / 4], "z", .009)
        with self.move(node + "_turn", (d, y, z), "z", 360.0, turned):
            zc = z + .30 * k
            self.lathe("MONITOR BASE", mat, [(0, .10 * k), (.088 * k, .10 * k), (.092 * k, .13 * k), (.092 * k, .19 * k), (.075 * k, .22 * k), (0, .22 * k)], (d, y, z), "z", 16)
            for s in (1, -1):                                                                  # the water goes round both sides of the barrel's axle
                self.pipe("MONITOR PIPE", mat, [(d, y, z + .16 * k), (d + .02 * k, y + s * .13 * k, z + .20 * k), (d, y + s * .14 * k, zc), (d - .03 * k, y + s * .07 * k, zc)], .040 * k, 10, bend=.07 * k)
            if self.near:
                self.box("MONITOR DRIVE", "black", (d + .06 * k, d + .20 * k), (y - .055 * k, y + .055 * k), (z + .10 * k, z + .22 * k), .012, 2)
            if self.close:
                for s in (-1, 1):
                    rod(self, "SWIVEL BOSS", "steel", [(d, y + s * .123 * k, zc), (d, y + s * .17 * k, zc)], .061 * k, 12)
                self.lathe("MONITOR SEAL", "black", [(.072 * k, .078 * k), (.084 * k, .08 * k), (.084 * k, .098 * k), (.072 * k, .10 * k)], (d, y, z), "z", 10)
            with self.move(node + "_raise", (d, y, zc), "y", -75.0, -raised):
                self.pipe("MONITOR AXLE", "steel", [(d, y - .185 * k, zc), (d, y + .185 * k, zc)], .030 * k, 10)
                self.lathe("MONITOR BARREL", mat, [(0, -.10 * k), (.062 * k, -.09 * k), (.066 * k, .06 * k), (.056 * k, .12 * k), (.043 * k, .56 * k), (0, .56 * k)], (d, y, zc), "x", 14)
                self.lathe("MONITOR NOZZLE", "black", [(0, .55 * k), (.050 * k, .55 * k), (.074 * k, .60 * k), (.080 * k, .74 * k), (.066 * k, .75 * k), (.055 * k, .742 * k), (.043 * k, .58 * k), (0, .58 * k)], (d, y, zc), "x", 14)
                if self.close:
                    self.lathe("NOZZLE LINER", "steel", [(.057 * k, .744 * k), (.050 * k, .744 * k), (.040 * k, .622 * k), (.050 * k, .622 * k)], (d, y, zc), "x", 14)
                    for i in range(10):
                        a = i * math.pi / 5
                        rod(self, "NOZZLE GRIP", "rubber", [(d - t * k, y + .076 * k * math.cos(a), zc + .076 * k * math.sin(a)) for t in (.62, .724)], .008 * k, 5)
                self.jets.append((mark, (-(d - .77 * k), y, zc), (1.0, 0.0, 0.0), node + "_raise"))
                if self.near:
                    self.lathe("MONITOR RING", "steel", [(.046 * k, .52 * k), (.058 * k, .525 * k), (.058 * k, .545 * k), (.046 * k, .55 * k)], (d, y, zc), "x", 12)
                    self.box("MONITOR DRIVE", "black", (d - .08 * k, d + .06 * k), (y + .16 * k, y + .24 * k), (zc - .05 * k, zc + .05 * k), .010, 2)

    def mast(self, d, y, g, up=0.0, high=4.4, heads=6, node="mast"):
        """The light mast: thin tubes one in the other out of the roof, and the lamps on their crossbar; lying low it is folded back on the roof. ``up`` 0 … 1."""
        z, n, k0 = g.T, 4, len(self.out)
        stage = high / n
        self.lathe("MAST FOOT", "black", [(0, -.03), (.10, -.03), (.10, .035), (.07, .05), (0, .05)], (d, y, z), "z", 14)
        stack = []
        for k in range(n):
            m = self.move(f"{node}_{k + 1}", (d, y, z), "slide", (0.0, 0.0, stage), up)
            m.__enter__()
            stack.append(m)
            r = .056 - .009 * k
            self.pipe("MAST TUBE", "alu", [(d, y, z - stage - .10 if up > .05 else z - .20), (d, y, z + .06 + .035 * k)], r, 12)
            self.lathe("MAST COLLAR", "black", [(0, 0), (r + .010, 0), (r + .010, .034), (0, .034)], (d, y, z + .03 + .035 * k), "z", 10)
        zt = z + .06 + .035 * n
        if self.near:
            rod(self, "MAST NECK", "steel", [(d, y, zt - .05), (d, y, zt)], .026)
            rod(self, "MAST PIVOT", "steel", [(d, y - .069, zt), (d, y + .069, zt)], .019)
        with self.move(node + "_head", (d, y, zt), "y", -90.0, 0.0 if up > .05 else -90.0):          # up: its bar stands over the mast; low: it lies to the rear
            self.box("MAST HEAD", "black", (d - .05, d + .05), (y - .06, y + .06), (zt - .02, zt + .09), .012, 2)
            m_ = heads // 2
            for row in range(2):
                zz = zt + .17 + .20 * row
                self.pipe("MAST BAR", "alu", [(d, y - .30 * m_ / 2 + .02, zz), (d, y + .30 * m_ / 2 - .02, zz)], .018, 8)
                for j in range(m_):
                    q = y + (j - (m_ - 1) / 2) * .30
                    if self.near:
                        self.box("MAST LAMP", "black", (d - .075, d - .015), (q - .135, q + .135), (zz - .085, zz + .085), .012, 1)
                    if self.close:
                        rod(self, "LAMP YOKE", "steel", [(d - .046, q - .138, zz), (d, q - .138, zz),
                                                        (d, q + .138, zz), (d - .046, q + .138, zz)], .009)
                        self.pipe("MAST LOOM", "rubber", [(d + .02, y, zz), (d + .045, q, zz - .055),
                                                          (d - .02, q, zz - .055)], .006, 4, bend=.024)
                        self.box("LENS DIVIDER", "steel", (d - .086, d - .084), (q - .12, q + .12), (zz - .002, zz + .002), 0)
                        self.box("LAMP WINDOW", "clear", (d - .096, d - .093), (q - .121, q + .121), (zz - .071, zz + .071), 0)
                        for x in (-.09, -.03, .03, .09):
                            for dz in (-.035, .035):
                                self.lathe("LAMP REFLECTOR", "reflector", [(.013, 0), (.020, .006), (.025, .006), (.027, 0)],
                                           (d - .085, q + x, zz + dz), "x", 5)
                        for x in (-.061, 0, .061):
                            self.box("LENS DIVIDER", "steel", (d - .086, d - .084), (q + x - .002, q + x + .002), (zz - .07, zz + .07), 0)
                    self.lamp("MAST LAMP", f"{node}_lamp_{row * m_ + j + 1}", "work", (.010, .24, .14), (-(d - .080), q, zz), (1, 0, 0), .003 if self.close else 0, "lens_white")
            self.pipe("MAST POST", "alu", [(d, y, zt + .06), (d, y, zt + .42)], .024, 8)
        for m in reversed(stack):
            m.__exit__(None, None, None)

    def awning(self, d0, d1, y, z, out=0.0, node="awning", mat="light_grey"):
        """An awning in its case along the roof's edge; ``out`` = metres it is drawn out, on two legs; they lie folded under its bar
        until it is far enough out."""
        s = 1 if y > 0 else -1
        q = lambda a, e: tuple(sorted((y + s * a, y + s * e)))                                 # noqa: E731
        self.box("AWNING CASE", "body", (d0, d1), q(-.06, .035), (z - .07, z + .07), .03, 3)
        if self.close:
            for d in (d0 + .15, (d0 + d1) / 2, d1 - .15):
                self.box("AWNING MOUNT", "black", (d - .048, d + .048), q(-.064, .041), (z - .084, z + .078), .01)
                rod(self, "MOUNT SCREW", "chrome", [(d, y + s * .041, z), (d, y + s * .048, z)], .011, 6)
        if out > .05:
            drop = .15 * out / 2.5
            n = 7 if self.close else 4
            G = np.array([[(-(d0 + .06 + (d1 - d0 - .12) * u), y + s * (.03 + out * t), z - drop * t - .05 * math.sin(math.pi * t) * math.sin(math.pi * u) ** .5) for t in np.linspace(0, 1, n)] for u in np.linspace(0, 1, n)])
            N = normals(G, (0, 0, -50.0))
            self.add(skin("AWNING", mat, G, N), skin("AWNING INSIDE", mat, G - N * .004, -N))
            e = y + s * (.03 + out)
            self.box("AWNING BAR", "alu", (d0 + .04, d1 - .04), tuple(sorted((e - .03, e + .03))), (z - drop - .035, z - drop + .035), .010)
            down = min(1.0, max(0.0, (out - AWNING_LEGS[0]) / (AWNING_LEGS[1] - AWNING_LEGS[0])))        # the legs lie along the bar, swing down and grow
            top, ground = z - drop - (.05 if down < 1 else 0), -(self.v.frame_z or 1.0) + .02
            long = (1 - down) * min(1.7, (d1 - d0) / 2 - .16) + down * (top - ground)
            for d, k in ((d0 + .10, 1), (d1 - .10, -1)):
                turned = math.pi / 2 * down
                self.pipe("AWNING LEG", "alu", [(d, e, top), (d + k * long * math.cos(turned), e, top - long * math.sin(turned))], .018, 6)
                self.pipe("AWNING ARM", "alu", [(d, y + s * .03, z - .04), (d, e, z - drop - .03)], .014, 6)
                if down == 1:
                    self.box("AWNING FOOT", "black", (d - .06, d + .06), tuple(sorted((e - .06, e + .06))), (ground - .02, ground), .004)

    # ------------------------------------------------------------------ the end of it
    def edge(self, r, seg=1):
        # Spend the close view on the controls and connections. Sheet edges under
        # five millimetres can stay square when a locker and its equipment are open.
        return 0 if self.open and r < .005 else super().edge(r, seg)

    def thin(self):
        """From further off whole kinds of small pieces go, those with the most triangles for their size first; ``keep`` and what is a lamp stay."""
        most = {"close": 79000, "near": 8850, "light": 880}.get(self.v.level)
        if not most:
            return
        kinds = {}
        for p in self.out:
            kinds.setdefault(p.name, []).append(p)
        if self.v.level == "light" and not self.open:
            for k in UNSEEN:
                kinds.pop(k, None)
        n = sum(len(p.T) for ps in kinds.values() for p in ps)

        def size(p):
            q = np.sort(np.ptp(p.V, axis=0))
            return float(q[2] * q[1] + .02 * q[2])
        # Keep a complete assembly together when the open lockers use up the budget.
        core = ("MAST NECK", "MAST PIVOT", "GAUGE FACE", "COUPLING CAP", "PUMP CASING", "REEL HOSE", "PUMP PANEL")
        detail = ("PUMP", "REEL", "HOSE ROLLER", "ROLLER STAY", "GAUGE", "COUPLING", "HANDWHEEL", "TANK", "DELIVERY", "BUMPER MAIN",
                  "CAP TETHER", "CARDAN", "SHAFT", "PTO INPUT", "BRANCH PIPE", "DIAL", "LCD", "SOFT KEY", "STOP COLLAR", "GANTRY",
                  "TROLLEY", "SHUTTER", "FLAP HINGE", "LADDER BRACKET", "ROOF LADDER", "MAST", "MONITOR", "LAMP YOKE", "LID ",
                  "SWIVEL", "NOZZLE", "SUCTION VALVE", "PANEL SCREW", "LENS DIVIDER", "HOSE CLIP", "GUIDE RIVET",
                  "DOOR HANDLE", "WATER CELL", "HOSE STRAP", "STRAP CLIP", "BLUE LIGHT", "ANCHOR BOLT", "HINGE SLEEVE", "PIPE CLIP")
        if self.near:
            kinds_to_hold = set(core)
            if self.close:
                kinds_to_hold.update(k for k in kinds if k.startswith(detail))
        else:
            kinds_to_hold = set()
        worth = {k: (6 if k in self.load else 1) * sum(map(size, ps)) / max(1, sum(len(p.T) for p in ps)) for k, ps in kinds.items() if k not in kinds_to_hold and k not in self.keep and not (self.near and k in HOLDS) and not any(p.lamp for p in ps)}
        for k in sorted(worth, key=worth.get):
            if n <= most:
                break
            n -= sum(len(p.T) for p in kinds.pop(k))
        self.out = [p for ps in kinds.values() for p in ps]

    def finish(self, g, second=MARK, works=FRAME):
        """The model: which pieces have a colour of their own, the lamps of the sides turned over, the far shape."""
        for q, s in getattr(self, "_late", ()):
            self.lamps.append(q if s > 0 else replace(q, at=(q.at[0], -q.at[1], q.at[2]), aim=(q.aim[0], -q.aim[1], q.aim[2])))
        if not self.boxes:
            self.boxes = [((g.L, 2 * W, g.T - .10), (-g.L / 2, 0, (g.T + .10) / 2)), ((g.L - g.wheel[1], 2 * W, .5), (-(g.L + g.wheel[1]) / 2, 0, -.2))]
        self.thin()
        m = Bench.done(self, 1)
        for p in m.parts:
            if p.mat == "body":
                n = p.name.partition(" INSIDE")[0]
                if n in works:
                    p.zone = 6
                elif n in second:
                    p.zone = 5
        m.jets = self.jets
        return m


def _top():
    from ..kit import TOP as t
    return t


def _bend(pts, r, n, closed=False):
    """An outline (2-D) with its corners rounded."""
    if n <= 0:
        return list(map(tuple, pts))
    P = [np.array([*p, 0.0]) for p in pts]
    if closed:
        P = [(P[0] + P[-1]) / 2, *P, (P[0] + P[-1]) / 2]
        return [(q[0], q[1]) for q in bent(P, r, n)[:-1]]
    return [(q[0], q[1]) for q in bent(P, r, n)]


def _edge(y, z, n):
    """The roof's edge: a profile with a big round on its outer corner."""
    a = np.linspace(0, math.pi / 2, n + 1) if n else [0, math.pi / 2]
    r = .055 if n else .02
    return [(y - .13, z - .040), (y, z - .040), *((y - r + r * math.cos(t), z + .035 - r + r * math.sin(t)) for t in a), (y - .13, z + .035)]


def _arch(y, z0, z1, r, n):
    """A cabin's outline seen from the front: straight sides, round shoulders; always the same number of points."""
    a = np.linspace(0, math.pi / 2, n + 1)
    right = [(y - r + r * math.cos(t), z1 - r + r * math.sin(t)) for t in a]
    return [(-y, z0), (y, z0), *right, *[(-p, q) for p, q in right[::-1]]]


# --------------------------------------------------------------------------------------------- what lies in a locker
def _air(b, d0, d1, y0, y1, z0, z1):
    h, n = z1 - z0, max(2, int((d1 - d0) / .30))
    b.shelf(d0, d1, y0, y1, z0 + h * .50)
    for k in range(n):
        b.breathing(d0 + (d1 - d0) * (k + .5) / n, y0, y1, z0 + h * .50)
    b.drawers(d0, d1, y0, y1, z0, z0 + h * .40, 2)


def _hoses(b, d0, d1, y0, y1, z0, z1):
    h, w = z1 - z0, d1 - d0
    n = max(2, int(w / .37))
    for row, mat in ((1, "hose_white"), (2, "red_hose")):
        z = z0 + h * (.34 * row)
        b.shelf(d0, d1, y0, y1, z)
        for k in range(n):
            b.hose_roll(d0 + w * (k + .5) / n, y1 - .10, z + .17, .165, .10, mat)
            if b.near:
                b.hose_roll(d0 + w * (k + .5) / n, y1 - .28, z + .17, .165, .10, mat)
    b.crate(d0, d0 + w * .48, y0, y1, z0, h * .28, "red_hose")
    b.crate(d0 + w * .52, d1, y0, y1, z0, h * .28, "alu")


def _power(b, d0, d1, y0, y1, z0, z1):
    h, w = z1 - z0, d1 - d0
    b.generator(d0 + .02, min(d1, d0 + .74), y0 + .03, y1 - .02, z0 + .03)
    if w > .95:
        b.extinguisher(d1 - .11, y1 - .14, z0 + .02)
    b.shelf(d0, d1, y0, y1, z0 + h * .42)
    n = max(2, int(w / .40))
    for k in range(n):
        b.cable_reel(d0 + w * (k + .5) / n, y1 - .18, z0 + h * .42, .15, "orange_plate" if k % 2 else "black")
    b.shelf(d0, d1, y0, y1, z0 + h * .74)
    for k in range(3):
        b.crate(d0 + w * k / 3 + .01, d0 + w * (k + 1) / 3 - .01, y0, y1, z0 + h * .74, h * (.20, .15, .20)[k], ("alu", "alu", "mark_blue")[k])


def _rescue(b, d0, d1, y0, y1, z0, z1):
    h, w = z1 - z0, d1 - d0
    b.box("HYDRAULIC PUMP", "red_hose", (d0 + .04, d0 + .50), (y0 + .06, y1 - .06), (z0 + .04, z0 + .36), .03, 2)
    b.box("HYDRAULIC PUMP", "black", (d0 + .08, d0 + .40), (y0 + .10, y1 - .10), (z0 + .36, z0 + .46), .02, 2)
    if w > .95:
        for k in range(2):
            b.hose_roll(d0 + .78, y1 - .12 - .16 * k, z0 + .20, .18, .10, "orange_plate" if k else "mark_blue")
    for k, t in enumerate((.40, .60)):
        b.shelf(d0, d1, y0, y1, z0 + h * t)
        b.spreader(d0 + w * .42, y1 - .24, z0 + h * t, cut=bool(k))
        if b.near and w > .9:
            b.box("TOOL CASE", "orange_plate" if k else "yellow_hose", (d0 + w * .76, d1 - .01), (y0 + .04, y1 - .04), (z0 + h * t + .002, z0 + h * t + h * .15), .02, 2)
    b.shelf(d0, d1, y0, y1, z0 + h * .80)
    for k in range(3):
        b.crate(d0 + w * k / 3 + .01, d0 + w * (k + 1) / 3 - .01, y0, y1, z0 + h * .80, h * (.17, .17, .13)[k], ("alu", "red_hose", "alu")[k])


def _tools(b, d0, d1, y0, y1, z0, z1):
    h = z1 - z0
    b.tool_wall(d0, d1, y1 - .22, z0 + h * .36, z1 - .02)
    b.drawers(d0, d1, y0, y1, z0, z0 + h * .32, 2, 2 if d1 - d0 > .9 else 1)


def _road(b, d0, d1, y0, y1, z0, z1):
    h, w = z1 - z0, d1 - d0
    y = (y0 + y1) / 2 + .04
    b.cone(d0 + .22, y, z0, .50, 4)
    if w > .9:
        b.cone(d0 + .68, y, z0, .50, 4)
        b.extinguisher(d1 - .10, y1 - .12, z0 + .01)
    b.shelf(d0, d1, y0, y1, z0 + h * .56)
    b.stretcher(d0, d1, y0 + .04, y1 - .02, z0 + h * .57)
    b.stretcher(d0, d1, y0 + .04, y1 - .02, z0 + h * .63)
    b.shelf(d0, d1, y0, y1, z0 + h * .74)
    for k in range(3):
        b.crate(d0 + w * k / 3 + .01, d0 + w * (k + 1) / 3 - .01, y0, y1, z0 + h * .74, h * (.16, .20, .20)[k], ("alu", "alu", "mark_blue")[k])


def _water(b, d0, d1, y0, y1, z0, z1):
    """Standpipe, dividing piece, branch pipes on the wall, hose in baskets below."""
    h, w = z1 - z0, d1 - d0
    y = y1 - .20
    b.box("TOOL BOARD", "alu", (d0, d1), (y - .02, y), (z0 + h * .42, z1 - .02), .004)
    q, zb = d0 + w * .16, z0 + h * .46
    b.pipe("STANDPIPE", "alu", [(q, y + .06, zb), (q, y + .06, zb + h * .40)], .034, 10)
    for s in (1, -1):
        b.pipe("STANDPIPE", "alu", [(q, y + .06, zb + h * .34), (q + s * .10, y + .07, zb + h * .40)], .028, 8)
        b.lathe("COUPLING", "alu", [(0, .03), (.042, .03), (.046, 0), (0, 0)], (q + s * .11, y + .07, zb + h * .405), (-s * .8, 0, .5), 8)
        b.handwheel((q + s * .05, y + .09, zb + h * .40), (0, 0, 1), .035, "red_hose")
    b.lathe("STANDPIPE FOOT", "red_hose", [(0, 0), (.055, 0), (.055, .06), (.036, .08), (0, .08)], (q, y + .06, zb - .02), "z", 10)
    for k in range(3):
        d = d0 + w * (.44 + .20 * k)
        b.lathe("BRANCH PIPE", "black", [(0, 0), (.034, 0), (.038, .05), (.026, .10), (.022, .34), (.034, .40), (.036, .47), (0, .47)], (d, y + .055, z0 + h * .56), "z", 10)
        if b.near:
            b.lathe("BRANCH PIPE RING", "red_hose" if k != 1 else "yellow_hose", [(.036, .40), (.041, .405), (.041, .455), (.036, .46)], (d, y + .055, z0 + h * .56), "z", 10)
            b.box("BRANCH PIPE GRIP", "black", (d - .014, d + .014), (y + .07, y + .14), (z0 + h * .56 + .12, z0 + h * .56 + .22), .008)
    n = 3 if w > .9 else 2
    for k in range(n):
        b.crate(d0 + w * k / n + .01, d0 + w * (k + 1) / n - .01, y0, y1, z0, h * .32, "light_grey")
        if b.near:
            for j in range(3):
                m = d0 + w * (k + (j + 1) / 4) / n
                b.box("FOLDED HOSE", "hose_white", (m - .03, m + .03), (y0 + .04, y1 - .04), (z0 + h * .30, z0 + h * .36), .02, 2)


def _drawers(b, d0, d1, y0, y1, z0, z1):
    h, w = z1 - z0, d1 - d0
    b.drawers(d0, d1, y0, y1, z0, z0 + h * .56, 3, 2 if w > .9 else 1)
    b.shelf(d0, d1, y0, y1, z0 + h * .64)
    n = max(2, round(w / .40))
    for k in range(n):
        b.crate(d0 + w * k / n + .01, d0 + w * (k + 1) / n - .01, y0, y1, z0 + h * .64, h * (.26 if k % 2 else .19), "mark_blue" if k % 4 == 3 else "alu")


def _wood(b, d0, d1, y0, y1, z0, z1):
    """Square timber and wedges, straps and chains: what a heavy rescue stands on."""
    h, w = z1 - z0, d1 - d0
    for row in range(4):
        n = max(2, int(w / .16))
        for k in range(n):
            a = d0 + w * k / n
            b.box("SQUARE TIMBER", "wood", (a + .006, a + w / n - .006), (y0 + .02, y1 - .02 * (k % 2)), (z0 + .004 + row * .135, z0 + .132 + row * .135), .005)
    b.shelf(d0, d1, y0, y1, z0 + h * .46)
    n = max(3, int(w / .28))
    for k in range(n):
        b.hose_roll(d0 + w * (k + .5) / n, y1 - .10, z0 + h * .46 + .125, .12, .09, ("strap", "mark_green", "mark_blue", "yellow_hose")[k % 4])
    b.shelf(d0, d1, y0, y1, z0 + h * .74)
    for k in range(n):
        d = d0 + w * (k + .5) / n
        b.pipe("SHACKLE", "yellow_hose", [(d - .06, y1 - .10, z0 + h * .75), (d - .08, y1 - .10, z0 + h * .84), (d, y1 - .10, z0 + h * .90), (d + .08, y1 - .10, z0 + h * .84), (d + .06, y1 - .10, z0 + h * .75)], .018, 7, bend=.05)


LOADS = {"air": _air, "hoses": _hoses, "power": _power, "rescue": _rescue, "tools": _tools, "road": _road, "water": _water, "drawers": _drawers, "wood": _wood}


# --------------------------------------------------------------------------------------------- what the bodies say of themselves
def ready(key, label, scheme, c1, c2="RAL 9010", works="RAL 9010", second=None, low="RAL 9010", wheels="RAL 9005", name="", **choose):
    """A ready paint of a fire truck: ground, mark, frames and wheel arches, the cab's lower part."""
    p = {"scheme": scheme, "c1": c1, "works": works, "second": second or c2, "wheels": wheels}
    if scheme in ("fire_line", "rescue", "cab", "line", "broad"):
        p["c2"] = c2
    if low:
        p["low"] = low
    if name:
        p["name"] = name
    return Ready(key, label, p, choose)


O = Option
YES = (O("yes", "Yes", 6), O("no", "No", 3))
# choices every body with shutters has
LOCKERS = (Field("shutters", "Shutters", (O("shut", "Shut", 9), O("left", "Open on the left", 0), O("right", "Open on the right", 0), O("open", "Open on both sides", 0))),
           Number("lift", "How far they are open", 10, 100, 5, "%", True),
           Field("flaps", "Footboards", (O("up", "Folded up", 9), O("down", "Folded down", 0))),
           Field("back", "Rear shutter", (O("shut", "Shut", 9), O("open", "Open", 0))),
           Field("shutter_look", "Shutters' look", (O("alu", "Aluminium", 7), O("paint", "In the body's colour", 3))))
SIGNS = (Field("marks", "Marks on the shutters", (O("line", "A bright line", 4), O("slant", "Slanting blue and white stripes", 2), O("squares", "Squares", 2), O("none", "None", 2))),
         Field("hatch", "Hatched rear", (O("yellow", "Yellow and red", 6), O("white", "White and red", 3), O("blue", "Blue and white", 2), O("none", "None", 1))),
         Field("blue", "Blue lights at the rear", YES), Field("bar", "Amber warning bar at the rear", YES), Field("scene", "Lamps along the sides", YES))
__all__ = ["ready", "LOCKERS", "SIGNS", "YES", "Fire", "plan", "open_sides", "LOADS", "ASKS", "W", "DEEP", "CREW", "LOW", "SILL", "HEAD", "TOP", "m3", "circle"]


def nozzles(module, v) -> list:
    """Where water leaves the body, for ``core/jets.py`` (``tasks/0898/JET-API.md``): [{"kind", "at", "way", "name", "node"}], in the body's own coordinates as it stands now;
    ``node`` = the moving part the nozzle is fixed to."""
    from ..kit import at_level
    from ..modular import Values
    with at_level("light"):
        m = module.make(Values(module, dict(v._got), "light"))
    return [{"kind": "MONITOR", "at": tuple(round(float(c), 4) for c in at), "way": tuple(round(float(c), 5) for c in way), "name": name, "node": node} for name, at, way, node in m.jets]
