"""What tank and cleaning trucks are built from (task 0894e): the skin of a tank with pressed ends, its weld beads, the pan round its lids, lids of every trade, the skirt
along its foot, hatches, pumps, meters, couplings, danger plates with their numbers.

``Vessel`` = ``_works.Works`` with these added; places are ``(d, y, z)`` as there: d metres back from the body's front, z from the frame's upper edge. A tank's
**section** is (n, 2) of y, z, counter-clockwise from its lowest point (``section``); its skin runs straight along the truck.
"""
from __future__ import annotations

import contextlib
import re
from functools import lru_cache

import manifold3d as m3

from ..parts import lamp_box, number_plate, piece
from ._special import FRAMES, SUB, Shop, bar, cross, prism, solid
from ._works import Part, Works, auto_smooth, circle, faces, facing, loft, math, noise, np, onto, rect, replace, rounded, skin, turn, up_lathe

DEEP = .11                                                                          # the bend at the rim of a pressed end


# --------------------------------------------------------------------------------------------- sections
@lru_cache(maxsize=256)
def _section(form, W, z0, H, n, e):
    if form == "case":                                                     # sides and top nearly flat, a wide bend between them: rolled plate
        r = min(.42, .32 * H)
        t = np.linspace(-1, 1, 41)
        side, top = .035 * (1 - t ** 2), .045 * (1 - t ** 2)
        w, h = W / 2 - .035, H / 2 - .045
        P = [*zip(t * w, -h - top), *zip(w + side, t * h), *zip(-t * w, h + top), *zip(-w - side, -t * h)]
        q = max(m3.CrossSection([np.array(P)], m3.FillRule.EvenOdd).offset(-r, m3.JoinType.Round, 2.0, 160).offset(r, m3.JoinType.Round, 2.0, 160).to_polygons(), key=len)
        P = np.asarray(q, float)
    else:                                                                  # e 2 = an ellipse (a circle), more = fuller shoulders
        a = np.linspace(0, 2 * math.pi, 361)[:-1]
        c, s = np.cos(a), np.sin(a)
        P = np.stack([W / 2 * np.sign(c) * np.abs(c) ** (2 / e), H / 2 * np.sign(s) * np.abs(s) ** (2 / e)], 1)
    k = np.roll(np.arange(len(P)), -int(np.argmin(np.abs(P[:, 0]) + 10 * (P[:, 1] > 0))))
    P = P[k] * (1, H / np.ptp(P[:, 1]))
    P = np.concatenate([P, P[:1]])
    d = np.diff(P, axis=0)
    L = np.linalg.norm(d, axis=1)
    way = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    bend = np.abs(np.diff(np.concatenate([[way[-1] - 2 * math.pi], way])))
    s = np.concatenate([[0], np.cumsum(.35 * L / L.sum() + .65 * bend / bend.sum())])                      # more points where it bends
    t = np.linspace(0, s[-1], n + 1)[:-1]
    Q = np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1)
    Q = (Q + (np.roll(Q[::-1], 1, 0) * (-1, 1))) / 2                       # the same left and right
    Q[:, 1] += z0 + H / 2
    Q.setflags(write=False)
    return Q


def section(form, W, z0, H, n, e=2.0):
    """A tank's outline: "case", or an ellipse with shoulders ``e``; ``n`` points (even), the first its lowest."""
    return _section(form, round(W, 4), round(z0, 4), round(H, 4), int(n), e)


def area(o):
    return .5 * abs(float(np.dot(o[:, 0], np.roll(o[:, 1], -1)) - np.dot(o[:, 1], np.roll(o[:, 0], -1))))


def out_of(o):
    """The normals of a section's points."""
    t = np.roll(o, -1, 0) - np.roll(o, 1, 0)
    N = np.stack([t[:, 1], -t[:, 0]], 1)
    return N / np.linalg.norm(N, axis=1)[:, None]


def wide_at(o, z):
    """Half its width at a height."""
    y = o[:len(o) // 2 + 1]
    return float(np.interp(z, y[:, 1], y[:, 0]))


def top_at(o, y):
    """How high it is at a place across."""
    q = o[len(o) // 4:len(o) // 2 + 1][::-1]
    return float(np.interp(abs(y), q[:, 0], q[:, 1]))


def with_levels(o, levels):
    """The section with points added where it crosses these heights, so that a band's edge runs along them."""
    for z in levels:
        k = [i for i in range(len(o)) if (o[i, 1] - z) * (o[(i + 1) % len(o), 1] - z) < 0]
        for i in k[::-1]:
            p, q = o[i], o[(i + 1) % len(o)]
            o = np.insert(o, i + 1, p + (q - p) * (z - p[1]) / (q[1] - p[1]), 0)
    return o


# --------------------------------------------------------------------------------------------- figures and signs
STROKES = {  # a figure as lines in a box 0.6 wide, 1 high
    "0": [[(.06, .16), (.06, .84), (.16, .95), (.44, .95), (.54, .84), (.54, .16), (.44, .05), (.16, .05), (.06, .16)]],
    "1": [[(.12, .74), (.34, .95), (.34, .05)]],
    "2": [[(.06, .80), (.16, .95), (.44, .95), (.54, .82), (.54, .66), (.06, .05), (.56, .05)]],
    "3": [[(.07, .82), (.17, .95), (.43, .95), (.53, .84), (.53, .64), (.42, .53), (.24, .53)], [(.42, .53), (.54, .41), (.54, .17), (.43, .05), (.17, .05), (.06, .18)]],
    "5": [[(.52, .95), (.11, .95), (.08, .55), (.40, .60), (.54, .46), (.54, .18), (.42, .05), (.16, .05), (.06, .17)]],
    "6": [[(.48, .95), (.22, .80), (.07, .50), (.06, .18), (.17, .05), (.43, .05), (.54, .17), (.54, .40), (.43, .53), (.18, .53), (.07, .42)]],
    "7": [[(.06, .95), (.54, .95), (.24, .05)]],
    "8": [[(.17, .52), (.07, .64), (.07, .84), (.17, .95), (.43, .95), (.53, .84), (.53, .64), (.43, .52), (.17, .52), (.06, .40), (.06, .17), (.17, .05), (.43, .05), (.54, .17), (.54, .40), (.43, .52)]],
    "9": [[(.12, .05), (.38, .20), (.53, .50), (.54, .82), (.43, .95), (.17, .95), (.06, .83), (.06, .60), (.17, .47), (.42, .47), (.53, .58)]],
}
FLAME = [(-.02, -.30), (-.17, -.24), (-.22, -.10), (-.15, .04), (-.13, -.03), (-.07, .10), (-.03, .30), (.06, .15), (.08, .04), (.13, .11), (.21, -.06), (.17, -.23), (.05, -.30)]
FISH = [(-.30, -.20), (-.20, -.11), (-.02, -.10), (.14, -.19), (.24, -.12), (.24, -.28), (.14, -.21), (-.02, -.30), (-.20, -.29)]
TREE = [(-.04, -.08), (-.02, .10), (-.16, .20), (-.14, .22), (-.02, .16), (-.04, .30), (.0, .30), (.03, .17), (.15, .27), (.17, .25), (.05, .10), (.07, -.08)]

BOTTLE = [(-.30, -.075), (.16, -.075), (.22, -.045), (.24, -.022), (.30, -.022), (.30, .022), (.24, .022), (.22, .045), (.16, .075), (-.30, .075)]
BOTTLE = [(a * .95, z * 1.45) for a, z in BOTTLE]                                      # lies on its side


@lru_cache(maxsize=64)
def _figures(text):
    """The outlines of a number, 1 high, its middle at 0."""
    got = []
    for k, c in enumerate(text):
        for line in STROKES[c]:
            for p, q in zip(line, line[1:]):
                dots = [m3.CrossSection.circle(.068, 8).translate((float(a + .72 * k), float(z))) for a, z in (p, q)]
                got.append(m3.CrossSection.batch_hull(dots))
    w = .72 * len(text) - .12
    return m3.CrossSection.batch_boolean(got, m3.OpType.Add).translate((-w / 2, -.5)).simplify(.004)


GOODS = {"diesel": ("30", "1202"), "petrol": ("33", "1203"), "propane": ("23", "1965"), "nitrogen": ("22", "1977")}


def within(draw):
    """A body's ``make`` that keeps to its triangles: ``draw(b, v)`` fills a ``Vessel``; one that comes out too heavy close by is drawn again with coarser rounds."""
    def make(v):
        for fine in (1.0, .80, .64, .50, .42):
            b = Vessel(v)
            b.fine = fine
            m = draw(b, v)
            if not b.close or sum(len(p.T) for p in m.parts) <= MOST:
                break
        return m
    return make


MOST = 79500                                                                         # triangles close by


class Vessel(Works):
    fine = 1.0                                                                       # how many corners its rounds have

    def done(self, zone=0):
        """As in ``Works``; what is still too heavy from further off loses kinds of pieces, those that show least for their triangles first."""
        thing = self.v._module.role == "thing"
        most = ({"near": 1180, "light": 148} if thing else {"near": 8950, "light": 885}).get(self.v.level, 0)
        m = Shop.done(self, zone) if thing else super().done(zone)
        n = sum(len(p.T) for p in m.parts)
        if most and n > most:
            kinds = {}
            for p in m.parts:
                if not p.lamp and p.name not in ("SIDE MARKER", "END MARKER"):
                    kinds.setdefault(re.sub(" (WEB|INSIDE|EDGE|STRIPE)$", "", p.name), []).append(p)
            worth = {k: max(float(np.prod(np.sort(np.ptp(p.V, axis=0))[1:])) for p in ps) * len(ps) / sum(len(p.T) for p in ps) for k, ps in kinds.items()}
            gone = set()
            for k in sorted(worth, key=worth.get):
                if n <= most:
                    break
                n -= sum(len(p.T) for p in kinds[k])
                gone |= {id(p) for p in kinds[k]}
            m.parts[:] = [p for p in m.parts if id(p) not in gone]
        return m

    def lathe(self, name, mat, prof, at, axis="x", n=24, both=False, angle=35):
        super().lathe(name, mat, prof, at, axis, max(4, round(n * self.fine)) if self.close else n, both, angle)

    def pipe(self, name, mat, pts, r, n=10, both=False, bend=0.0, **kw):
        """As in ``Works``; ``r`` may be one radius for every point (a nozzle)."""
        if self.close and self.fine < 1:
            n = max(0, round((n + 6) * self.fine) - 6)
        if isinstance(r, (tuple, list)):
            Shop.pipe(self, name, mat, pts, np.array(r), n, both, 0.0, **kw)
        else:
            super().pipe(name, mat, pts, r, n, both, bend, **kw)

    # ------------------------------------------------------------------ flat pieces anywhere
    def quad(self, name, mat, p, t=.005, both=False):
        """A flat plate on four corners (d, y, z), ``t`` thick, to the side its corners go round against the clock."""
        V = np.array([[-a, y, z] for a, y, z in p], float)
        n = np.cross(V[1] - V[0], V[3] - V[0])
        n /= np.linalg.norm(n)
        A = np.concatenate([V, V - n * t])
        T = np.array([(0, 1, 2), (0, 2, 3), (5, 4, 7), (5, 7, 6), *[f for i in range(4) for j in [(i + 1) % 4] for f in ((i, i + 4, j + 4), (i, j + 4, j))]])
        c = np.cross(A[T[:, 1]] - A[T[:, 0]], A[T[:, 2]] - A[T[:, 0]])
        if np.einsum("ij,ij->", c, A[T].mean(1) - A.mean(0)) < 0:
            T = T[:, ::-1]
        s = Part(name, mat, *auto_smooth(A, T, 20))
        self.pair([s]) if both else self.add(s)

    def flat(self, name, mat, cs, face, w0, w1):
        """A cut-out shape (``CrossSection``) laid on a face; its outline as ``sheet`` has it."""
        self.add(solid(name, mat, prism(cs, FRAMES[face], min(w0, w1), max(w0, w1)), 30))

    @contextlib.contextmanager
    def on_face(self, at, look="y"):
        """What is added inside is drawn as on a plate looking to the rear: ``sheet(…, "front", w0, w1)`` with w = how proud it stands; ``look`` "y", "-y", "x" (rear), "-x"."""
        R = {"y": turn("z", -90), "-y": turn("z", 90), "x": np.eye(3), "-x": turn("z", 180)}[look]
        with self.set_at(at, R):
            yield

    # ------------------------------------------------------------------ the tank's skin
    def hull(self, name, mat, o, d0, d1, crown=.15, front=None, node="body", field=None, bands=(), rings=(), bead=True, stripe=None):
        """A tank of one section from d0 to d1 (its straight part) with pressed ends. ``field`` = [(tail, from, to)], from / to = functions z -> d, for skins of
        another colour cut in: part ``name + tail``; ``bands`` = [(z from, z to)]: a stripe along both sides (tail " STRIPE"; ``stripe`` = its look). ``rings`` = where a weld runs round."""
        if bands:
            o = with_levels(o, [z for b in bands for z in b])
        N2, m = out_of(o), len(o)
        N = np.column_stack([np.zeros(m), N2])
        j = (np.arange(m) + 1) % m
        mid = (o[:, 1] + o[j, 1]) / 2
        on = np.zeros(m, bool)
        for lo, hi in bands:
            on |= (mid > lo) & (mid < hi)
        for tail, f0, f1 in field or [("", lambda z: d0, lambda z: d1)]:
            A = np.column_stack([[-f0(z) for z in o[:, 1]], o])
            B = np.column_stack([[-f1(z) for z in o[:, 1]], o])
            V, NN, i = np.concatenate([A, B]), np.concatenate([N, N]), np.arange(m)
            for t2, w in (("", ~on), (" STRIPE", on)):
                if w.any():
                    q, r = i[w], j[w]
                    T = np.concatenate([np.stack([q, r, r + m], 1), np.stack([q, r + m, q + m], 1)])
                    ok = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) > 1e-9
                    if not ok.any():
                        continue
                    T = facing(V, T[ok], NN)
                    u, k = np.unique(T, return_inverse=True)
                    self.add(Part(name + (t2 or tail), (stripe or mat) if t2 else mat, V[u], k.reshape(-1, 3), NN[u], node))
        for d, s, c in ((d0, -1, crown if front is None else front), (d1, 1, crown)):
            if c:
                G, M = self.pressed(o, d, s, c)
                self.add(Part(name + " END" + (field[-1][0] if field and s > 0 else ""), mat, *auto_smooth(G.reshape(-1, 3), facing(G.reshape(-1, 3), wrapped(*G.shape[:2]), M.reshape(-1, 3)), 50), node))
        for d in [*rings, *((d0, d1) if bead else ())] if self.close else ():
            self.ring(name + " WELD", mat, d, o, .0035, .015, node)

    def pressed(self, o, d, s, crown):
        """The grid of a pressed end on a section at ``d``, to the front (s −1) or the rear: a straight rim, the bend, the dish."""
        N2, c = out_of(o), o.mean(0)
        r0 = min(np.ptp(o[:, 0]), np.ptp(o[:, 1])) / 2
        far = math.atan(r0 / (2 * crown))
        rows, deep = [o], [0.0]
        for a in np.linspace(0, far, 6 if self.close else 3 if self.near else 2)[1:]:
            rows.append(o - N2 * DEEP * (1 - math.cos(a)))
            deep.append(DEEP * math.sin(a))
        e, x = rows[-1], deep[-1]
        for q in np.linspace(1, 0, 8 if self.close else 5 if self.near else 3)[1:]:
            q = max(q, .004)
            rows.append(c + (e - c) * q)
            deep.append(x + crown * (1 - q * q))
        G = np.array([np.column_stack([np.full(len(o), -(d + s * h)), r]) for r, h in zip(rows, deep)])
        M = np.zeros_like(G)
        M[..., 0] = -s
        return G, M

    @staticmethod
    def depth(o, crown):
        """How far such an end stands out."""
        r0 = min(np.ptp(o[:, 0]), np.ptp(o[:, 1])) / 2
        return DEEP * math.sin(math.atan(r0 / (2 * crown))) + crown

    def ring(self, name, mat, d, o, high=.010, wide=.05, node="body", part=None):
        """A bead or a flat band round a tank; ``part`` = (from, to) heights only, on both sides."""
        if not self.near:
            return
        P, N = np.column_stack([np.full(len(o), -d), o]), np.column_stack([np.zeros(len(o)), out_of(o)])
        w = wide / 2
        sec = [(-.003, -w), (high, -w * .3), (high, w * .3), (-.003, w)] if high < .006 else [(-.004, -w), (high, 0), (-.004, w)] if not self.close else [(-.004, -w), (high, -w), (high, w), (-.004, w)]
        if part is None:
            self.add(bar(name, mat, P, sec, N, closed=True, angle=30, node=node))
            return
        half = [k for k in range(len(o) // 2 + 1) if part[0] <= o[k, 1] <= part[1]]
        if len(half) > 1:
            self.pair([bar(name, mat, P[half], sec, N[half], angle=30, node=node)])

    def saddle(self, d, o, mat="chassis", wide=.15, up=.34):
        """What a tank lies in: a web cut to its belly on a foot over both rails, a flange under the belly, rubber between."""
        z0 = o[:, 1].min()
        m = len(o)
        low = np.array([o[k % m] for k in range(-m // 2, m // 2) if o[k % m, 1] < z0 + up and abs(o[k % m, 0]) < .92])
        low = low[np.argsort(low[:, 0])]
        if not self.near:
            self.box("SADDLE", mat, (d - .03, d + .03), (-.72, .72), (SUB, z0 + .06), 0)
            return
        if self.close and len(low) < 16:
            y = np.linspace(low[0, 0], low[-1, 0], 21)
            low = np.column_stack([y, np.interp(y, low[:, 0], low[:, 1])])
        y1, zt = low[-1]
        n = np.column_stack([-np.gradient(low[:, 1]), np.gradient(low[:, 0])])
        n /= np.linalg.norm(n, axis=1)[:, None]
        web, under = low - n * .030, low - n * .012
        self.sheet("SADDLE", mat, [(-.56, SUB + .012), (.56, SUB + .012), (web[-1, 0] + .02, zt - .10), *web[::-1], (web[0, 0] - .02, zt - .10)], "front", d - .006, d + .006)
        self.sheet("SADDLE FLANGE", mat, [*web, *under[::-1]], "front", d - wide / 2, d + wide / 2)
        self.sheet("SADDLE RUBBER", "rubber", [*under, *low[::-1]], "front", d - wide / 2 - .008, d + wide / 2 + .008)
        self.box("SADDLE FOOT", mat, (d - .10, d + .10), (.33, .53), (SUB, SUB + .014), 0, both=True)
        if self.close:
            for y in (.24, .56):
                self.sheet("SADDLE GUSSET", mat, [(d - .06, SUB + .014), (d + .06, SUB + .014), (d + .03, SUB + .10), (d - .03, SUB + .10)], "side", y - .005, y + .005, both=True)
            self.bolts([(d + q, y, SUB + .014) for q in (-.07, .07) for y in (.37, .49)], "z", .012, both=True)

    # ------------------------------------------------------------------ on top
    def pan(self, o, d0, d1, y=.52, high=.20, mat="body", slope=.30, name="PAN"):
        """The trough round the lids of a fuel tank: two walls that would hold the truck if it rolled over, their edge turned out, slanting ends. Returns its rim's height."""
        top, low = float(o[:, 1].max()) + high, top_at(o, y) - .03
        for s in (1, -1):
            p = [(d0, s * y, low), (d0 + slope, s * (y - .03), top), (d1 - slope * .5, s * (y - .03), top), (d1, s * y, low)]
            self.quad(name + " WALL", mat, p if s < 0 else p[::-1], .006)
            if self.near:
                self.box(name + " EDGE", mat, (d0 + slope, d1 - slope * .5), tuple(sorted((s * (y - .035), s * (y + .012)))), (top - .005, top + .004), .002)
        for a, c, q in ((d0, d0 + slope, 1), (d1, d1 - slope * .5, -1)):
            p = [(a, -y, low), (a, y, low), (c, y - .03, top), (c, -y + .03, top)]
            self.quad(name + " END", mat, p if q > 0 else p[::-1], .006)
        if self.close:
            for d in np.arange(d0 + slope + .5, d1 - slope * .5 - .2, .9):
                self.sheet(name + " GUSSET", mat, [(y - .034, top - .01), (y - .10, top_at(o, y - .1)), (y - .02, low + .02)], "front", d - .003, d + .003, both=True)
        return top

    def fill_lid(self, d, y, z, k, open_=False, r=.25, mat="alu"):
        """A fuel tank's lid: the ring clamped with bolts, the small filling lid on it with its lever, the vent, the dip stick, the probe that stops an overfill."""
        self.lathe("LID NECK", mat, [(r - .012, -.06), (r - .004, .030), (r + .035, .030), (r + .035, .048), (0, .048), (0, .040), (r - .03, .040), (r - .03, -.06)], (d, y, z), "z", 26)
        self.bolts([(d + (r + .018) * math.cos(a), y + (r + .018) * math.sin(a), z + .048) for a in 2 * math.pi * np.arange(16) / 16], "z", .010)
        c, q = (d - .055, y - .035), .128
        self.lathe("LID COLLAR", mat, [(q - .012, .03), (q + .006, .046), (q + .006, .085), (q - .012, .085)], (*c, z), "z", 20)
        self.lathe("LID DARK", "dark", [(0, .058), (q - .008, .058), (q - .008, .05), (0, .05)], (*c, z), "z", 16)
        with self.move(f"lid_{k}", (c[0] - q - .03, c[1], z + .092), "y", 100.0, 100.0 if open_ else 0.0):
            self.lathe("FILL LID", mat, [(0, .112), (q * .7, .110), (q + .010, .100), (q + .014, .086), (0, .086)], (*c, z), "z", 20)
            if self.near:
                self.beam("LID LEVER", "steel", (c[0] - q - .02, c[1], z + .118), (c[0] + q + .05, c[1], z + .118), .030, .010, .003)
        if not self.near:
            return
        self.box("LID HINGE", "steel", (c[0] - q - .045, c[0] - q - .010), (c[1] - .035, c[1] + .035), (z + .046, z + .098), .006)
        self.box("LID LATCH", "steel", (c[0] + q + .012, c[0] + q + .034), (c[1] - .018, c[1] + .018), (z + .046, z + .108), .004)
        self.lathe("VENT VALVE", mat, [(0, .150), (.030, .148), (.046, .135), (.046, .118), (.026, .112), (.026, .045), (0, .045)], (d + .135, y + .095, z), "z", 14)
        self.lathe("DIP TUBE", "steel", [(0, .10), (.022, .10), (.022, .045), (0, .045)], (d + .150, y - .09, z), "z", 10)
        self.lathe("PROBE", "black", [(0, .088), (.026, .086), (.026, .045), (0, .045)], (d + .03, y + .17, z), "z", 10)
        if self.close:
            self.pipe("DIP HANDLE", "steel", [(d + .150, y - .12, z + .105), (d + .150, y - .06, z + .105)], .005, 5)
            self.hose([(d + .03, y + .17, z + .085), (d + .03, y + .23, z + .10), (d + .03, y + .32, z + .03), (d + .1, y + .36, z + .012)], .006)

    def swing_lid(self, d, y, z, k, r=.235, neck=.10, mat="stainless", open_=False, bolts=6, grip=True, drop=.10):
        """A domed lid held by bolts that swing aside, each with its wing nut; it turns over its hinge at the front."""
        self.lathe("LID NECK", mat, [(r - .010, -drop), (r - .002, neck), (r + .024, neck), (r + .024, neck + .014), (r - .022, neck + .014), (r - .022, -drop)], (d, y, z), "z", 26)
        self.lathe("LID DARK", "dark", [(0, neck - .04), (r - .015, neck - .04), (r - .015, neck - .05), (0, neck - .05)], (d, y, z), "z", 18)
        with self.move(f"lid_{k}", (d - r - .055, y, z + neck + .022), "y", 115.0, 115.0 if open_ else 0.0):
            self.lathe("LID", mat, [(0, neck + .075), (r * .45, neck + .070), (r * .80, neck + .048), (r * .96, neck + .028), (r + .026, neck + .026), (r + .026, neck + .015), (0, neck + .015)], (d, y, z), "z", 26)
            if open_ and self.near:                                                               # its inside: the seal in its groove, a dished plate
                self.lathe("LID SEAL", "rubber", [(r - .012, neck + .0155), (r - .012, neck + .008), (r + .012, neck + .008), (r + .012, neck + .0155)], (d, y, z), "z", 26)
                self.lathe("LID INSIDE", mat, [(0, neck - .020), (r * .5, neck - .016), (r * .80, neck - .002), (r - .02, neck + .013), (r - .02, neck + .016), (0, neck + .016)], (d, y, z), "z", 26)
            self.beam("LID ARM", mat, (d - r - .055, y, z + neck + .026), (d - r * .55, y, z + neck + .066), .040, .012, .003)
            if grip and self.near:
                self.pipe("LID GRIP", "steel", [(d + r * .5, y - .055, z + neck + .06), (d + r * .5, y - .055, z + neck + .10), (d + r * .5, y + .055, z + neck + .10), (d + r * .5, y + .055, z + neck + .06)], .007, 6, bend=.02)
        if not self.near:
            return
        self.pipe("LID HINGE", "steel", [(d - r - .055, y - .045, z + neck + .022), (d - r - .055, y + .045, z + neck + .022)], .011, 8)
        self.box("LID HINGE", mat, (d - r - .068, d - r + .0), (y - .040, y - .026), (z + neck - .03, z + neck + .026), .003)
        self.box("LID HINGE", mat, (d - r - .068, d - r + .0), (y + .026, y + .040), (z + neck - .03, z + neck + .026), .003)
        for q in range(1, bolts):
            a = math.pi + 2 * math.pi * q / bolts
            c, s = math.cos(a), math.sin(a)
            p = lambda u, w, h: (d + u * c - w * s, y + u * s + w * c, z + h)                                            # noqa: E731, B023
            lean = .10 if open_ else 0.0
            self.beam("LID EYE", mat, p(r - .005, 0, neck - .038), p(r + .058, 0, neck - .038), .044, .012, .002)
            self.pipe("SWING BOLT", "steel", [p(r + .042, 0, neck - .040), p(r + .042 + lean, 0, neck + .062 - lean * .8)], .0075, 6)
            if self.close:
                h = neck + .040 - lean * .6
                self.pipe("WING NUT", "steel", [p(r + .042 + lean * .8, -.036, h + .018), p(r + .042 + lean * .8, -.012, h), p(r + .042 + lean * .8, .012, h), p(r + .042 + lean * .8, .036, h + .018)], .0075, 5)

    def tail_lights(self, d, z, y=.86, plate=None, arm=None):
        """The road lamps of a body that hangs down behind the frame: on each side a housing at ``y`` whose glass stands at ``d``, reflectors, the fog lamp, the number plate at
        ``plate`` = (y, z); ``arm`` = the height of the beam they hang from."""
        if arm is not None:
            self.box("REAR LAMP PLATE", "chassis", (d - .066, d - .058), (y - .20, y + .20), (z - .075, arm), .008, both=True)
        self.box("REAR LAMP HOUSING", "black", (d - .06, d), (y - .245, y + .245), (z - .068, z + .068), .016, 2, both=True)
        for q, nm, kind, mat, fn in ((-.18, "stop.L", "stop", "lens_red", ""), (-.06, "reverse.L", "reversing", "lens_white", ""), (.06, "tail.L", "tail", "lens_red", ""), (.18, "turn_rear.L", "indicator", "lens_amber", "left")):
            self.lamp("REAR LAMP", nm, kind, (.012, .104, .104), (-(d + .005), y + q, z), (-1, 0, 0), .004 if self.close else 0, mat, both=True, function=fn)
            for k in (-.032, -.016, 0, .016, .032) if self.close else ():
                self.box("REAR LAMP LINE", mat, (d + .010, d + .0135), (y + q - .042, y + q + .042), (z + k - .0025, z + k + .0025), .001, both=True)
        self.box("REFLECTOR HOLDER", "chassis", (d - .035, d - .029), (y + .06, y + .20), (z - .135, z - .06), 0, both=True)
        p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.010, .10, .05), (-(d - .024), y + .13, z - .105), (-1, 0, 0), .004 if self.close else 0)
        self.pair([p], [q])
        self.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.03, .11, .06), (-(d - .02), y - .15, z - .105), (-1, 0, 0), .006 if self.close else 0, "lens_red")
        if plate:
            y1, z1 = plate
            self.box("PLATE HOLDER", "chassis", (d - .030, d - .018), (y1 - .28, y1 + .28), (z1 - .075, z1 + .075), .006)
            self.box("PLATE HOLDER ARM", "chassis", (d - .040, d - .030), (y1 - .16, y1 + .16), (z1, z - .02), 0)
            self.add(*number_plate(np.array([-(d - .012), y1, z1]), np.array([-1.0, 0, 0])))
            self.box("PLATE LAMP HOUSING", "black", (d - .02, d + .030), (y1 - .09, y1 + .09), (z1 + .066, z1 + .084), .006)
            self.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .006), (-(d + .015), y1, z1 + .062), (0, 0, -1), .002 if self.close else 0, "white_lamp")

    def gangway(self, d, y, z, mat="alu", foot=None):
        """A walkway of plate with raised teeth, its edges turned down; ``foot`` = the section it stands on."""
        if not self.near:
            self.box("GANGWAY", mat, d, y, (z - .02, z), 0)
            return
        w = y[1] - y[0]
        n = max(2, round(w / .10))
        self.box("GANGWAY EDGE", mat, d, (y[0], y[0] + .003), (z - .035, z), 0)
        self.box("GANGWAY EDGE", mat, d, (y[1] - .003, y[1]), (z - .035, z), 0)
        step = w / n
        for k in range(n):
            self.box("GANGWAY", mat, d, (y[0] + k * step + .004, y[0] + (k + 1) * step - .004), (z - .004, z), 0)
        if self.close:                                                                    # rows of round holes with a raised rim
            V, T = [], []
            for a in np.arange(d[0] + .06, d[1] - .04, .105 / self.fine):
                for k in range(n):
                    c, i = y[0] + (k + .5) * step + (.012 if round(a / .105 * self.fine) % 2 else -.012), len(V)
                    ring = [(math.cos(t), math.sin(t)) for t in 2 * math.pi * np.arange(6) / 6]
                    V += [(-(a + .020 * u), c + .020 * s, z + .0004) for u, s in ring] + [(-(a + .012 * u), c + .012 * s, z + .005) for u, s in ring]
                    T += [f for q in range(6) for r in [(q + 1) % 6] for f in ((i + q, i + q + 6, i + r + 6), (i + q, i + r + 6, i + r))]
            V, T = np.array(V), np.array(T)
            self.add(Part("GANGWAY TEETH", mat, *auto_smooth(V, facing(V, T, np.tile([0, 0, 1.0], (len(V), 1))), 20)))
        if foot is not None:
            for a in np.arange(d[0] + .25, d[1], .95):
                for q in (y[0] + .02, y[1] - .02):
                    zt = top_at(foot, q) - .01
                    if z - .03 > zt:
                        self.box("GANGWAY FOOT", mat, (a - .02, a + .02), (q - .003, q + .003), (zt, z - .004), 0)

    def folding_rail(self, d0, d1, y, z, up, high=1.0, mat="alu", flat=86.0, posts=1.15, node="top_rail"):
        """The hand rail one raises before stepping on the tank: it lies over the gangway on the road."""
        with self.move(node, ((d0 + d1) / 2, y, z), "x", 90.0, 0.0 if up else flat):
            self.handrail([(d0, y), (d1, y)], z, high, mat, .0165, posts=posts)
        for d in np.linspace(d0, d1, max(1, round((d1 - d0) / posts)) + 1) if self.close else ():
            self.box("RAIL HINGE", "steel", (d - .035, d + .035), (y - .018, y + .018), (z - .030, z + .004), .004)

    # ------------------------------------------------------------------ along the foot
    def skirt(self, d0, d1, y=1.235, z0=0.0, z1=.36, o=None, mat="body", posts=1.1, name="SKIRT"):
        """The panel along a tank's foot, its edges turned in, a shelf from its upper edge to the tank, held by brackets from the frame."""
        if not self.near:
            self.box(name, mat, (d0, d1), (y - .02, y), (z0, z1), 0, both=True)
            if o is not None:
                self.box(name + " SHELF", mat, (d0, d1), (wide_at(o, z1) - .04, y - .01), (z1 - .010, z1), 0, both=True)
            return
        r = .022
        a = np.linspace(0, math.pi / 2, 4 if self.close else 2)
        turned = [(y - r + r * math.cos(t), z1 - r + r * math.sin(t)) for t in a]
        inner = wide_at(o, z1) - .012 if o is not None else y - .07
        foot = [(y - r + r * math.cos(t), z0 + r - r * math.sin(t)) for t in a[::-1]]
        line = np.array([(y - .055, z0), *foot, *turned, (inner, z1 + (.012 if o is not None else 0))])
        G = np.array([[(-d, *p) for p in line] for d in (d0, d1)])
        n0 = len(self.out)
        self.bent_plate(name, G, .004, mat, away=(-(d0 + d1) / 2, 0, (z0 + z1) / 2 - .1), angle=35)
        self.out += [p.mirrored() for p in self.out[n0:]]
        for d in np.linspace(d0 + .22, d1 - .22, max(2, round((d1 - d0) / posts) + 1)):
            zz = min(max(z0 + .06, SUB - .05), z1 - .05)
            self.beam(name + " ARM", "chassis", (d, .46, SUB - .05), (d, y - .012, zz), .045, .055, .004, both=True)
            if self.close:
                self.beam(name + " POST", "chassis", (d, y - .022, z0 + .02), (d, y - .022, z1 - .02), .040, .030, .003, both=True)
                self.bolts([(d, y, z) for z in (z0 + .05, z1 - .06)], "y", .009, both=True)

    def hatch(self, name, mat, d, z, y, node, open_=False, hinge="top", handle=1, far=None, out=0.0, thick=.020):
        """A flap over an opening on the left: its skin with turned edges, latches, two hinges; what shows behind it is the caller's."""
        d0, d1 = d
        z0, z1 = z
        piv = ((d0 + d1) / 2, y - .006, z1) if hinge == "top" else ((d0 + d1) / 2, y - .006, z0) if hinge == "foot" else (d0, y - .006, (z0 + z1) / 2)
        axis, much = ("z", -110.0) if hinge == "front" else ("x", 105.0) if hinge == "top" else ("x", -150.0)
        with self.move(node, piv, axis, far or much, (far or much) * .92 if open_ else 0.0):
            o = rounded(rect(d0 + .004, z0 + .004, d1 - .004, z1 - .004, 0), .018, 3 if self.close else 1)
            self.sheet(name, mat, o, "side", y - thick, y + out, .003)
            for k in range(handle):
                q = d0 + (d1 - d0) * (k + .5) / handle
                self.latch(q, y + out, z0 + .055 if hinge == "top" else z1 - .055)
        if self.near:
            for t in (d0 + .14, d1 - .14) if hinge != "front" else ():
                zz = z1 if hinge == "top" else z0
                self.pipe("HATCH HINGE", "steel", [(t - .04, y + out, zz), (t + .04, y + out, zz)], .007, 6)

    def leaf(self, name, mat, d0, d1, z0, z1, y, thick=.022, handle="low", rim=.035, r=.018):
        """A locker's door as a flat panel with its edges turned in and one paddle lock."""
        self.sheet(name, mat, rounded(rect(d0, z0, d1, z1, 0), r, 3 if self.close else 1), "side", y - thick, y, .003)
        if handle:
            d, z = ((d0 + d1) / 2, z0 + .055) if handle == "low" else (d1 - .075, (z0 + z1) / 2)
            self.latch(d, y, z)

    def latch(self, d, y, z):
        """A flush paddle lock in its black bowl, on a face looking to +y."""
        if not self.near:
            return
        self.sheet("LATCH", "black", rounded(rect(d - .055, z - .032, d + .055, z + .032, 0), .012, 2), "side", y - .004, y + .003)
        if self.close:
            self.box("LATCH PADDLE", "steel", (d - .040, d + .040), (y + .002, y + .007), (z - .018, z + .012), 0)
            self.lathe("LATCH LOCK", "steel", [(0, .007), (.008, .006), (.008, 0)], (d, y + .002, z - .024), "y", 8)

    def hose_tube(self, d0, d1, y, z, r=.085, mat="galv", lids=True):
        """The tube a hose lies in, its flanged ends with hinged lids and their catch."""
        self.pipe("HOSE TUBE", mat, [(d0, y, z), (d1, y, z)], r, 16)
        for d, s in ((d0, -1), (d1, 1)) if lids else ():
            self.lathe("TUBE LID", "black", [(0, .026), (r * .85, .022), (r + .012, .012), (r + .012, -.030), (0, -.030)], (d, y, z), (-s, 0, 0), 18)
            if self.close:
                self.box("TUBE CATCH", "steel", (d - .03, d + .03), (y - .012, y + .012), (z - r - .022, z - r - .006), .003)
        for d in np.linspace(d0 + .3, d1 - .3, 3) if self.near else ():
            self.lathe("TUBE BAND", "steel", [(r - .004, -.02), (r + .004, -.02), (r + .004, .02), (r - .004, .02)], (d, y, z), "x", 16)

    def hose_rack(self, d0, d1, mat="body", y=1.10, z=SUB + .11, r=.062, most=4.2, sides=(1, -1)):
        """Ribbed suction hoses, three a side, in a tray with posts and straps along a tank's foot."""
        self.box("HOSE TRAY", mat, (d0, d1), (y - .14, y + .14), (z - r - .012, z - r - .004), 0, both=True)
        self.box("HOSE TRAY EDGE", mat, (d0, d1), (y + .132, y + .140), (z - r - .012, z + .02), 0, both=True)
        for d in np.linspace(d0 + .20, d1 - .20, max(2, round((d1 - d0) / 1.1)) + 1) if self.near else ():
            self.beam("TRAY ARM", "chassis", (d, .46, SUB - .03), (d, y + .12, z - r - .03), .045, .036, .004, both=True)
            self.sheet("TRAY POST", mat, rect(d - .022, z - r - .01, d + .022, z + .21, 0), "side", y + .134, y + .142, both=True)
            self.box("TRAY CLAMP", "steel", (d - .012, d + .012), (y - .13, y + .136), (z + .178, z + .184), 0, both=True)
            self.box("TRAY POST", mat, (d - .022, d + .022), (y - .142, y - .134), (z - r - .01, z + .20), 0, both=True)
        L = min(d1 - d0 - .30, most)
        for s in sides:
            for q, zz in ((y + .064, z), (y - .064, z), (y, z + .112)):
                self.hose_length(d1 - .16 - L, d1 - .16, s * q, zz, r)

    def hose_length(self, d0, d1, y, z, r):
        """A loose suction hose with a wire spiral in it: ribs near by; an aluminium coupling at each end."""
        if self.close:
            n, prof = int((d1 - d0) / .065 * self.fine), []
            for k in range(n):
                x = d0 + (k + .5) * (d1 - d0) / n
                prof += [(r - .006, -(x - .028)), (r - .002, -x)]
            self.lathe("SUCTION HOSE", "rubber", [(0, -d0), *prof, (0, -d1)], (0, y, z), "x", 4, angle=60)
        else:
            self.pipe("SUCTION HOSE", "rubber", [(d0, y, z), (d1, y, z)], r - .003, 9)
        for d, s in ((d0, 1), (d1, -1)) if self.near else ():
            self.lathe("HOSE COUPLING", "alu", [(0, -.06), (r * .84, -.06), (r * .84, -.05), (r * 1.03, -.04), (r * 1.03, .0), (r * .8, .02), (r * .8, .09), (0, .09)], (d, y, z), (s, 0, 0), 16)

    def side_ladder(self, d, line, mat="alu", w=.36, z0=-.05, step=.28):
        """A ladder on a tank's left flank that follows its curve: ``line`` = [(y, z)] from its foot to the walkway; hand loops at its head."""
        P = np.array(line, float)
        for q in (-w / 2, w / 2):
            self.pipe("LADDER", mat, [(d + q, y, z) for y, z in line], .017, 8, bend=.25)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for t in np.arange(.12, s[-1] - .10, step):
            y, z = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])
            self.pipe("LADDER RUNG", mat, [(d - w / 2, y, z), (d + w / 2, y, z)], .014, 6)

    def ram_stages(self, p, q, up, r=(.095, .078, .062, .048), mat="body"):
        """A telescopic cylinder from p to q: its stages out in turn when ``up``, else one in the other."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        n = len(r)
        for k, w in enumerate(r):
            if up:
                a, e = p + (q - p) * (k / n), p + (q - p) * ((k + 1) / n)
            else:
                a, e = p, p + (q - p) * (.90 + .10 * (k + 1) / n)
            if up or k == 0 or self.close:
                self.pipe("TIP RAM", mat if k == 0 else "chrome", [a, e], w, 18)
            if self.near and (up or self.close):
                u = (q - p) / np.linalg.norm(q - p)
                self.pipe("RAM RING", "steel", [e - u * .035, e], w * 1.10, 18)

    def heap(self, name, mat, at, a, c, h, seed=4):
        """What was tipped lies on the road: a rough heap with an uneven edge. ``at`` = its middle on the ground, ``a`` / ``c`` = half its length / width. Returns its points (d, y, z)."""
        m, k = self.v.pick(17, 7, 4), self.v.pick(49, 17, 9)
        r, t = np.meshgrid(np.linspace(.03, 1, m), np.linspace(0, 2 * math.pi, k), indexing="ij")
        x, y = r * np.cos(t), r * np.sin(t)
        edge = 1 + .22 * (noise(np.cos(t) * 2 + 3, np.sin(t) * 2 + 3, seed) - .5) * 2
        z = h * np.clip(1 - r ** 2, 0, 1) ** .9 * (1 + .6 * (noise(x * 4 + 5, y * 5 + 5, seed) - .5)) + .11 * np.clip((1 - r) * 5, 0, 1) * (noise(x * 11 + 12, y * 14 + 15, seed + 2) - .35)
        G = np.stack([-(at[0] + a * x * edge), at[1] + c * y * edge, at[2] + np.maximum(z, .002)], 2)
        self.bent_plate(name, G, .003, mat, away=(-at[0], at[1], at[2] - 1), angle=60)
        return np.concatenate([-G[1:-2, :-1, :1], G[1:-2, :-1, 1:]], 2).reshape(-1, 3)

    def ribbed(self, name, pts, r, mat="rubber", pitch=.042, n=10, node=None):
        """A thick suction hose through points: near by its spiral shows as ribs; from 5 m it is smooth."""
        P = np.array([(-d, y, z) for d, y, z in pts], float)
        if len(P) > 2:
            Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
            t = np.linspace(0, 1, 13)[:-1, None]
            P = np.vstack([*[.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t ** 2 + (3 * b - a - 3 * c + e) * t ** 3) for a, b, c, e in zip(Q, Q[1:], Q[2:], Q[3:])], P[-1:]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        m = max(2, round(s[-1] / pitch * self.fine)) * 2 if self.close else max(2, round(s[-1] / (.14 if self.near else .45)))
        t = np.linspace(0, s[-1], m + 1)
        P = np.column_stack([np.interp(t, s, P[:, k]) for k in range(3)])
        w = np.where(np.arange(m + 1) % 2, r, r * .925) if self.close else np.full(m + 1, r * .97)
        p = tube_(name, mat, P, w, n if self.close else 8 if self.near else 4)
        self.add(p if node is None else replace(p, node=node))

    def frame_loop(self, name, mat, o, face, w0, w1, wide):
        """A plate's outline ``o`` (four corners or more, convex) as a frame: its edge ``wide``, open inside."""
        o = np.array(o, float)
        c = o.mean(0)
        k = 1 - wide / np.abs(o - c).min(1)[:, None].clip(wide * 1.01)
        self.sheet(name, mat, o, face, w0, w1, holes=[c + (o - c) * k])

    # ------------------------------------------------------------------ brushes
    def tufts(self, name, mat, foot, tip, r=.006, spread=1.8):
        """Bundles of wire or plastic: from every point of ``foot`` to the same one of ``tip`` (n, 3; places as everywhere)."""
        A, B = np.asarray(foot, float) * [-1, 1, 1], np.asarray(tip, float) * [-1, 1, 1]
        u = B - A
        u /= np.linalg.norm(u, axis=1)[:, None]
        e = np.cross(u, np.where(np.abs(u[:, 2:]) < .8, [[0, 0, 1.0]], [[1.0, 0, 0]]))
        e /= np.linalg.norm(e, axis=1)[:, None]
        w = np.cross(u, e)
        k = 3
        a = 2 * np.pi * np.arange(k) / k
        o = np.cos(a)[None, :, None] * e[:, None] + np.sin(a)[None, :, None] * w[:, None]
        V = np.concatenate([A[:, None] + o * r, B[:, None] + o * r * spread], 1).reshape(-1, 3)
        N = np.concatenate([o, o], 1).reshape(-1, 3)
        F = np.array([f for i in range(k) for j in [(i + 1) % k] for f in ((i, j, j + k), (i, j + k, i + k))] + [(k, k + 1, k + 2)])
        T = (F[None] + 2 * k * np.arange(len(A))[:, None, None]).reshape(-1, 3)
        self.add(Part(name, mat, V, T, N))

    def disc_brush(self, at, r0=.20, r1=.36, high=.20, mat="steel", rows=3, node=None):
        """A channel brush on its plate: rings of wire that flare out like a skirt."""
        d, y, z = at
        if not self.near:
            self.lathe("BRUSH WIRE", mat, [(0, 0), (r1, 0), (r0, high), (0, high)], at, "z", 12)
            return
        F, P = [], []
        rng = np.random.default_rng(3)
        for q in range(rows if self.close else 1):
            n = round((120 if self.close else 20) * (1 - .12 * q))
            t = 2 * np.pi * (np.arange(n) + .5 * (q % 2)) / n
            a, e = r0 - .035 * q, r1 - .055 * q + rng.normal(0, .008, n)
            F.append(np.column_stack([d + a * np.cos(t), y + a * np.sin(t), np.full(n, z + high)]))
            P.append(np.column_stack([d + e * np.cos(t + .06), y + e * np.sin(t + .06), z + np.abs(rng.normal(0, .006, n))]))
        self.tufts("BRUSH WIRE", mat, np.concatenate(F), np.concatenate(P), .007 if self.close else .014, 1.9)

    def roll_brush(self, p, q, r=.20, core=.09, mats=("dark", "mark_blue"), turns=5):
        """A roller brush from p to q: its core, tufts in spirals."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        self.pipe("ROLL BRUSH", mats[0], [p, q], core if self.near else r, 14)
        if not self.near:
            return
        L = float(np.linalg.norm(q - p))
        u = (q - p) / L
        e = np.cross(u, [0, 0, 1.0])
        e /= np.linalg.norm(e)
        w = np.cross(u, e)
        n, k = (26, 18) if self.close else (8, 9)
        n = max(4, round(n * L))
        for c, mat in enumerate(mats):
            i, j = np.meshgrid(np.arange(n), np.arange(c, k, len(mats)), indexing="ij")
            t = (2 * np.pi * (j / k + i / n * turns / k)).ravel()
            o = np.cos(t)[:, None] * e + np.sin(t)[:, None] * w
            b = p + u * (L * (i.ravel() + .5) / n)[:, None]
            self.tufts("ROLL BRISTLES", mat, b + o * core * .9, b + o * r, .012 if self.close else .022, 1.7)

    # ------------------------------------------------------------------ couplings, pumps, instruments: each drawn along +x and laid along ``look`` ((x, y, z), x forward)
    def camlock(self, at, look=(0, 1, 0), r=.045, cap="alu", mat="alu", lever=True):
        """A coupling with two ears and its cap; ``at`` = where its pipe ends."""
        with self.set_at(at, onto(look)):
            self.add(up_lathe("COUPLING", mat, [(0, -.04), (r * .92, -.04), (r * .92, .0), (r * 1.22, .006), (r * 1.22, .052), (r * 1.05, .058), (0, .058)], max(10, round(18 * self.fine)) if self.close else 10))
            if cap:
                self.add(up_lathe("COUPLING CAP", cap, [(0, .082), (r * .75, .080), (r * 1.12, .072), (r * 1.16, .050), (r * 1.16, .030), (0, .030)], max(10, round(18 * self.fine)) if self.close else 10))
            if self.close and lever:
                for s in (-1, 1):
                    self.add(tube_("CAM EAR", "steel", [(.045, s * r * 1.28, 0), (.020, s * r * 1.42, 0), (-.030, s * r * 1.40, 0)], .006, 6), tube_("CAM PIN", "steel", [(.045, s * r * 1.24, -.014), (.045, s * r * 1.24, .014)], .006, 6),
                             *[tube_("CAM RING", "steel", [(-.030 + .016 * math.cos(t), s * r * 1.40, .016 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)], .002, 4)] * (self.fine > .6))

    def pipe_run(self, name, mat, pts, r, bend=None, flanges=(), n=14):
        """A pipe with bends of 1.5 diameters; ``flanges`` = shares of its way where a pair of flanges sits."""
        self.pipe(name, mat, pts, r, n, bend=3 * r if bend is None else bend)
        P = np.asarray(pts, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for t in flanges if self.near else ():
            q = t * s[-1]
            k = min(int(np.searchsorted(s, q, side="right")) - 1, len(P) - 2)
            u = (P[k + 1] - P[k]) / (s[k + 1] - s[k])
            c = P[k] + u * (q - s[k])
            with self.set_at(c, onto((-u[0], u[1], u[2]))):
                R = r * 1.62
                self.add(up_lathe("PIPE FLANGE", mat, [(0, -.017), (R, -.017), (R, -.002), (R * .97, 0), (R, .002), (R, .017), (0, .017)], 20 if self.close else 10, 30))
                if self.close:
                    for a in 2 * math.pi * (np.arange(4) + .5) / 4:
                        self.add(tube_("FLANGE BOLT", "steel", [(-.026, r * 1.34 * math.cos(a), r * 1.34 * math.sin(a)), (.026, r * 1.34 * math.cos(a), r * 1.34 * math.sin(a))], .007, 6))

    def pump(self, at, look=(0, 1, 0), size=.16, mat="castiron", ports=True):
        """A gear pump: a body with ribs, its cover with bolts, the bearing case, two flanged ports."""
        r = size
        with self.set_at(at, onto(look)):
            self.add(up_lathe("PUMP", mat, [(0, -r * 1.5), (r * .42, -r * 1.5), (r * .46, -r * .80), (r * .92, -r * .72), (r, -r * .62), (r, r * .30), (r * 1.10, r * .32), (r * 1.10, r * .46), (r * .86, r * .56), (r * .40, r * .62), (r * .36, r * .74), (0, r * .74)], 26 if self.close else 12, 30))
            if self.close:
                for a in 2 * math.pi * np.arange(8) / 8:
                    self.add(tube_("PUMP BOLT", "steel", [(r * .44, r * 1.0 * math.cos(a), r * 1.0 * math.sin(a)), (r * .56, r * 1.0 * math.cos(a), r * 1.0 * math.sin(a))], r * .055, 6))
                for x in (-.5, -.25, 0.0):
                    self.add(up_lathe("PUMP RIB", mat, [(r * .9, r * x), (r * 1.06, r * x), (r * 1.06, r * x + .008), (r * .9, r * x + .008)], 26, 30))
            for s in (-1, 1) if ports else ():
                self.add(tube_("PUMP PORT", mat, [(-r * .15, 0, 0), (-r * .15, 0, s * r * 1.45)], r * .42, 14 if self.close else 8),
                         tube_("PUMP FLANGE", mat, [(-r * .15, 0, s * r * 1.32), (-r * .15, 0, s * r * 1.48)], r * .66, 18 if self.close else 8))

    def meter(self, at, look=(0, 1, 0), r=.13, mat="alu"):
        """A flow meter: its round case between two flanges, the counter's head on top with a window."""
        with self.set_at(at, onto(look)):
            self.add(up_lathe("METER", mat, [(0, -.11), (r * .86, -.11), (r, -.09), (r, .06), (r * 1.08, .064), (r * 1.08, .088), (r * .7, .100), (0, .104)], 26 if self.close else 12, 30))
            if self.close:
                for a in 2 * math.pi * np.arange(8) / 8:
                    self.add(tube_("METER BOLT", "steel", [(.086, r * .98 * math.cos(a), r * .98 * math.sin(a)), (.098, r * .98 * math.cos(a), r * .98 * math.sin(a))], .007, 6))

    def counter(self, at, look="y", w=.26, h=.20):
        """The mechanical counter: a black case, its white figures behind glass, the zero knob at the side."""
        with self.on_face(at, look):
            self.box("COUNTER", "black", (-.12, 0), (-w / 2, w / 2), (-h / 2, h / 2), .018, 2)
            if not self.near:
                return
            self.box("COUNTER WINDOW", "plate_white", (-.002, .003), (-w * .40, w * .40), (h * .02, h * .30), .004)
            self.box("COUNTER WINDOW", "plate_white", (-.002, .003), (-w * .28, w * .28), (-h * .32, -h * .14), .004)
            if self.close:
                for k, c in enumerate("02816"):
                    self.flat("COUNTER FIGURE", "black", mirrored_(_figures(c).scale((h * .20, h * .20)).translate((-w * .30 + k * w * .15, h * .16))), "front", -.0045, .0)
                self.lathe("COUNTER KNOB", "steel", [(0, 0), (.028, 0), (.028, .02), (0, .024)], (-.06, w / 2, 0), "y", 14)

    def screen(self, at, look="y", w=.30, h=.24, mat="mark_blue", lit=True):
        """A computer for the driver: its coloured rim, the screen with lines of text, two rows of keys."""
        with self.on_face(at, look):
            self.box("COMPUTER", mat, (-.07, 0), (-w / 2, w / 2), (-h / 2, h / 2), .014, 2)
            if not self.near:
                return
            self.box("COMPUTER FACE", "panel_grey", (-.001, .002), (-w * .43, w * .43), (-h * .42, h * .42), .003)
            self.box("SCREEN", "gloss", (0, .0035), (-w * .36, w * .12), (-h * .06, h * .34), .002)
            for k in range(4) if self.close else ():
                self.box("SCREEN LINE", "mark_green" if k else "plate_white", (.003, .0042), (-w * .33, -w * (.33 - (.36, .28, .40, .20)[k])), (h * (.24 - .09 * k), h * (.275 - .09 * k)), 0)
            for i in range(3) if self.close else ():
                for j in range(6):
                    self.box("KEY", ("plate_white", "mark_green", "red_hose")[(i == 2) * (j % 3 == 2) + (i == 2) * (j == 5)], (0, .006), (-w * .36 + j * w * .125, -w * .27 + j * w * .125), (-h * (.17 + .09 * i), -h * (.105 + .09 * i)), 0)
            for i in range(4) if self.close else ():
                self.box("KEY", "yellow_hose" if i == 1 else "plate_white", (0, .006), (w * .20, w * .36), (h * (.27 - .1 * i), h * (.335 - .1 * i)), 0)

    def gun(self, at, look=(1, 0, 0), mat="alu"):
        """A filling nozzle in its rest: the grip with its guard, the spout, the hose's swivel."""
        with self.set_at(at, onto(look)):
            self.add(tube_("GUN SPOUT", "alu", [(0, 0, 0), (.13, 0, .010), (.22, 0, -.035)], .014, 10 if self.close else 6), tube_("GUN BODY", "black", [(-.10, 0, -.006), (.01, 0, 0)], .029, 12 if self.close else 6),
                     tube_("GUN SWIVEL", "steel", [(-.16, 0, -.012), (-.10, 0, -.006)], .020, 8 if self.close else 5))
            if self.close:
                self.add(tube_("GUN GUARD", "black", [(-.10, 0, -.02), (-.085, 0, -.095), (.0, 0, -.085), (.015, 0, -.02)], .007, 6), tube_("GUN LEVER", "red_hose", [(-.085, 0, -.030), (-.06, 0, -.055), (.0, 0, -.045)], .007, 6))

    def runs(self, G, N, amount=.35, seed=1, where=None, mat="stain_dark", node="body", name="RUN", width=.020):
        """What ran down a surface and dried: narrow tongues that begin at the grid's first row and narrow to a rounded end, a wide short one now and then. ``amount`` 0 … 1 = how
        many and how long, ``where(v)`` 0 … 1 = where along the row they begin."""
        if not self.close:
            return
        G, N = np.asarray(G, float), np.asarray(N, float)
        rng, across, down = np.random.default_rng(900 + seed), float(np.linalg.norm(np.diff(G[0], axis=0), axis=1).sum()), float(np.linalg.norm(np.diff(G[:, 0], axis=0), axis=1).sum())
        rows, k = 10, 3
        P, M, T = [], [], []

        def on(A, u, w):
            i, j = min(int(u * (len(A) - 1)), len(A) - 2), min(int(w * (A.shape[1] - 1)), A.shape[1] - 2)
            a, c = u * (len(A) - 1) - i, w * (A.shape[1] - 1) - j
            return (A[i, j] * (1 - c) + A[i, j + 1] * c) * (1 - a) + (A[i + 1, j] * (1 - c) + A[i + 1, j + 1] * c) * a
        for q in range(max(2, round((.25 + amount) * across / width * .62))):
            w0, wide, far, chance, sway = rng.random(), width * rng.choice([.35, .55, .8, 1.5], p=[.35, .35, .2, .1]), rng.beta(1.3, 2.4), rng.random(), rng.normal(0, .12, 2)
            here = 1.0 if where is None else float(where(w0))
            if chance > here or here <= 0:
                continue
            far = max(.04, min(.97, far * (.45 + 1.1 * amount) * (.5 + .5 * here))) * (.55 if wide > width else 1)
            n0 = len(P)
            for r in range(rows):
                t = r / (rows - 1)
                half = wide / 2 * ((1 - t) ** .5 if t > .9 else (1.35 - .75 * t ** .6) * (1 + .16 * math.sin(5 * t + 9 * chance))) if r < rows - 1 else wide * .03
                mid = w0 + wide * (sway[0] * math.sin(4 * t) + sway[1] * math.sin(9 * t)) / across
                for e in np.linspace(-1, 1, k):
                    u, w = t * far, min(1.0, max(0.0, mid + e * half / across))
                    P.append(on(G, u, w) + on(N, u, w) * (.0004 + .00012 * (q % 6) + .0005 * (1 - abs(e))))
                    M.append(on(N, u, w))
            T.append(faces(rows, k, np.ones((rows - 1, k - 1), bool)) + n0)
        if T and down > 0:
            V = np.array(P)
            self.add(Part(name, mat, *auto_smooth(V, facing(V, np.concatenate(T), np.array(M)), 70), node))

    def hose_drum(self, at, R=.30, wide=.42, rope=.040, full=.9, axis="y", mat="rubber", rim="galv", node="hose_reel", core=.12):
        """A hose reel: two thin pressed cheeks with a rolled rim, spokes pressed in, the hose turn beside turn, its shaft and the swivel at its end."""
        n0, w = len(self.out), wide / 2
        for s in (-1, 1):
            self.lathe("REEL CHEEK", rim, [(core * .7, s * w), (R * .62, s * w), (R * .70, s * (w + .014)), (R * .95, s * (w + .014)), (R, s * (w + .006)), (R * 1.015, s * (w + .012)), (R, s * (w + .024)), (R * .94, s * (w + .020)), (R * .70, s * (w + .020)), (R * .60, s * (w + .006)), (core * .7, s * (w + .006))], (0, 0, 0), "y", 20)
            for k in range(6) if self.close else ():
                a = 2 * math.pi * k / 6
                self.beam("REEL RIB", rim, (math.cos(a) * core, s * (w + .010), math.sin(a) * core), (math.cos(a) * R * .93, s * (w + .020), math.sin(a) * R * .93), .012, .030, .003)
            self.lathe("REEL HUB", "steel", [(0, s * w), (core * .55, s * w), (core * .55, s * (w + .05)), (core * .3, s * (w + .055)), (core * .3, s * (w + .11)), (0, s * (w + .11))], (0, 0, 0), "y", 14)
        m = max(3, int(wide / rope))
        m = m if self.close else min(m, 7)
        e, r = wide / m, core + (R - .02 - core) * full
        prof = [(core * .6, -w + .002)]
        for k in range(m):
            low = rope * .9 if k > m * .66 else 0.0                                            # its last layer is not full
            prof += [(r - low - e / 2 + e / 2 * math.sin(a), -w + (k + .5) * e - e / 2 * math.cos(a)) for a in (np.linspace(.08, math.pi - .08, 6) if self.close else (.5, math.pi / 2, math.pi - .5))]
        prof.append((core * .6, w - .002))
        self.lathe("REEL HOSE", mat, prof, (0, 0, 0), "y", 17, angle=50)
        Q = {"y": np.eye(3), "x": turn("z", 90)}[axis]
        t = np.array([-at[0], at[1], at[2]], float)
        from ._special import Door
        self.out[n0:] = [p.moved(Q, t, node=node) for p in self.out[n0:]]
        self.doors[node] = Door(tuple(float(x) for x in t), axis, 360.0)
        return r

    # ------------------------------------------------------------------ a cabinet that closes a tank's rear
    def rear_box(self, name, mat, o, d0, d1, low, r=.07, proud=.004):
        """The skin of a cabinet from d0 to its rear face at d1: the upper half of the section ``o``, its sides straight down to ``low``, the rear edge round.
        Returns the outline of its face (y, z) and how high it is at a place across."""
        m = len(o)
        zm = float((o[:, 1].min() + o[:, 1].max()) / 2)
        half = [(y, z) for y, z in o[:m // 2 + 1] if z > zm + .02]
        y, k = max(q[0] for q in half), .09
        n = 4 if self.close else 2
        right = [*[(y - k + k * math.sin(t), low + k - k * math.cos(t)) for t in np.linspace(0, math.pi / 2, n)], (y, .5 * (low + zm)), *half]
        P = np.array([*right, *[(-a, c) for a, c in right[::-1] if a > 1e-6]])
        N2 = out_of(P)
        rows = [(d0, 0.0), *[(d1 - r + r * math.sin(a), r * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, 5 if self.close else 3 if self.near else 2)]]
        ring = lambda A: np.concatenate([A, A[:1]])                                                         # noqa: E731
        G = np.array([np.column_stack([np.full(len(P) + 1, -d), ring(P + N2 * (proud - q))]) for d, q in rows])        # open before and behind
        M = np.array([np.column_stack([np.zeros(len(P) + 1), ring(N2)])] * len(rows))
        self.add(skin(name, mat, G, M, angle=40))
        up = np.array(half[::-1])
        return P + N2 * (proud - r), lambda y: float(np.interp(abs(y), up[:, 0], up[:, 1]))

    def door_rim(self, name, mat, hole, d1, deep=.045):
        """The edge of an opening in the rear face turned in, its rubber seal."""
        H = np.array(hole)
        P = np.column_stack([np.full(len(H), -(d1 - .002)), H])
        away = np.column_stack([np.zeros(len(H)), out_of(H)])
        self.add(bar(name, mat, P, [(-.004, -deep), (.001, -deep), (.001, .002), (-.004, .002)], away, closed=True, angle=30))
        if self.close:
            self.add(bar("DOOR SEAL", "rubber", P, [(-.006, .0), (.012, .0), (.010, .010), (-.004, .010)], away, closed=True, angle=50))

    @contextlib.contextmanager
    def rear_flap(self, name, mat, d1, y1, z0, z1, open_, m=.032, th=.024, grip=True, r=.09, node="rear_flap"):
        """A flap over the whole opening, hinged at its upper edge, held up by two gas springs. ``with b.rear_flap(…) as out:`` what is added inside hangs on it; out = its face."""
        out = d1 + th
        with self.move(node, (d1 + .006, 0, z1 + m - .004), "y", 98.0, 96.0 if open_ else 0.0):
            self.sheet(name, mat, rounded(rect(-y1 - m, z0 - m, y1 + m, z1 + m, 0), r, 6 if self.close else 2), "front", d1 + .003, out, .006)
            if self.near:
                self.sheet(name + " INSIDE", "alu", rounded(rect(-y1 + .06, z0 + .06, y1 - .06, z1 - .06, 0), .05, 3), "front", d1 - .012, d1 + .003)
            if self.near and grip:
                self.pipe("FLAP GRIP", "black", [(out - .004, -.10, z0 + .045), (out + .035, -.10, z0 + .045), (out + .035, .10, z0 + .045), (out - .004, .10, z0 + .045)], .009, 8, bend=.03)
                for s in (1, -1):
                    with self.set_at((out, s * .80 * y1 / 1.03, z0 + .06), turn("z", 90)):
                        self.latch(0, 0, 0)
            yield out
        for s in (1, -1) if self.near else ():
            for y in (.34 * y1, .82 * y1):
                self.pipe("FLAP HINGE", "steel", [(d1 + .010, s * y - .05, z1 + m - .002), (d1 + .010, s * y + .05, z1 + m - .002)], .010, 8)
            if open_:
                self.ram((d1 - .02, s * (y1 - .045), z1 - .46), (d1 + .40, s * (y1 - .045), z1 + .055), .014, .48, "galv")

    # ------------------------------------------------------------------ signs
    def number_plate(self, at, look="x", goods="diesel", w=.40, h=.30):
        """The orange plate of dangerous goods with the numbers of what is in the tank."""
        with self.on_face(at, look):
            self.box("DANGER PLATE", "black", (0, .004), (-w / 2, w / 2), (-h / 2, h / 2), .004)
            for lo, hi in ((.010, h / 2 - .015), (-h / 2 + .015, -.010)):
                self.box("DANGER PLATE", "orange_plate", (.003, .0055), (-w / 2 + .015, w / 2 - .015), (lo, hi), 0)
            if self.near:
                for text, z in zip(GOODS[goods], (h / 4 - .001, -h / 4 + .001)):
                    self.flat("DANGER NUMBER", "black", mirrored_(_figures(text).scale((h * .34, h * .34))).translate((0, z)), "front", -.0075, -.004)

    def diamond(self, at, look="y", what="flame", size=.30):
        """A square on its corner: a flame on red, a gas bottle on green, or the dead tree and fish on white."""
        q = size / math.sqrt(2)
        sq = lambda k: [(-q * k, 0), (0, -q * k), (q * k, 0), (0, q * k)]                                     # noqa: E731
        with self.on_face(at, look):
            red = what in ("flame", "gas")
            self.sheet("DANGER SIGN", {"flame": "red_hose", "gas": "mark_green"}.get(what, "plate_white"), sq(1), "front", 0, .003)
            if self.near:
                ring = cross(sq(.92)) - cross(sq(.90 if red else .86))
                self.flat("DANGER SIGN", "plate_white" if red else "black", ring, "front", -.0045, -.002)
                k = size * .95
                for g, up in ((BOTTLE, .16),) if what == "gas" else ((FLAME, .16),) if red else ((TREE, .06), (FISH, .02)):
                    self.flat("DANGER SIGN", "black", mirrored_(cross([(a * k, (z + up) * k) for a, z in g])), "front", -.0045, -.002)
                if red:
                    self.flat("DANGER SIGN", "black", mirrored_(_figures("2" if what == "gas" else "3").scale((size * .20, size * .20))).translate((0, -q * .62)), "front", -.0045, -.002)

    def lines(self, at, look="x", w=.30, rows=(1.0, .8, .6), h=.030, mat="black"):
        """A label with lines of small print that nobody reads."""
        with self.on_face(at, look):
            tall = len(rows) * h * 1.7 + h
            self.sheet("LABEL", "plate_white", rounded(rect(-w / 2, -tall / 2, w / 2, tall / 2, 0), .006, 2), "front", 0, .002)
            for k, r in enumerate(rows) if self.close else ():
                z = tall / 2 - h * (1.35 + 1.7 * k)
                self.box("LABEL PRINT", mat, (.001, .0032), (-w * .42, -w * .42 + w * .84 * r), (z - h * .4, z + h * .4), 0)


def tube_(name, mat, pts, r, n, **kw):
    from ._works import tube
    return tube(name, mat, pts, r, n, **kw)


def mirrored_(cs):
    """A shape for a face that looks to the rear is drawn as seen from the front: turned over, one reads it."""
    return cs.scale((-1, 1))


def wrapped(m, n):
    """The triangles of a grid that closes on itself along its columns."""
    i, j = np.arange(n), (np.arange(n) + 1) % n
    return np.concatenate([np.concatenate([np.stack([q * n + i, q * n + j, (q + 1) * n + j], 1), np.stack([q * n + i, (q + 1) * n + j, (q + 1) * n + i], 1)]) for q in range(m - 1)])


def above(parts, name, z):
    """The pieces whose name starts with ``name`` cut off at a height, and the points of the cut."""
    out, rim = [], []
    for p in parts:
        if not p.name.startswith(name):
            out.append(p)
            continue
        V, N, T, more = list(p.V), list(p.N), [], {}

        def cut(a, c):
            if (a, c) not in more:
                f = (z - V[a][2]) / (V[c][2] - V[a][2])
                more[a, c] = more[c, a] = len(V)
                V.append(V[a] + (V[c] - V[a]) * f)
                N.append(N[a] + (N[c] - N[a]) * f)
                rim.append(V[-1])
            return more[a, c]
        for t in p.T:
            q = []
            for a, c in zip(t, np.roll(t, -1)):
                if V[a][2] >= z:
                    q.append(int(a))
                if (V[a][2] >= z) != (V[c][2] >= z):
                    q.append(cut(int(a), int(c)))
            T += [(q[0], q[k], q[k + 1]) for k in range(1, len(q) - 1)]
        if T:
            u, k = np.unique(np.array(T), return_inverse=True)
            out.append(replace(p, V=np.array(V)[u], N=np.array(N)[u], T=k.reshape(-1, 3)))
    return out, np.array(rim)


def two_coloured(parts, name, on):
    """The pieces called ``name`` cut in two kinds by ``on(x, z)`` of their triangles: those of the second colour are called ``name`` + " STRIPE"."""
    out = []
    for p in parts:
        if p.name != name:
            out.append(p)
            continue
        c = p.V[p.T].mean(1)
        w = on(c[:, 0], c[:, 2])
        out += [piece(replace(p, name=name + tail), p.T[k], p.node) for tail, k in (("", ~w), (" STRIPE", w)) if k.any()]
    return out


def zones(m, rows):
    """Which pieces take a colour of their own: ``rows`` = [(the start of their name, zone)], the first that fits; only what is painted."""
    for p in m.parts:
        if p.mat == "body":
            for name, z in rows:
                if p.name.startswith(name) and (not name.endswith("$") or p.name == name[:-1]):
                    p.zone = z
                    break
    return m


_ = (loft, circle, faces)
__all__ = ["Vessel", "section", "area", "out_of", "wide_at", "top_at", "zones", "two_coloured", "above", "GOODS", "wrapped", "tube_"]
