"""Ways to get there (task 0859d): ``Handrail`` along a line, ``Stairs``, ``Ladder`` with its cage, ``Grating``, ``Walkway``.

**The rules** (mm). The standards are sold; these numbers were read in free summaries that quote them, not in the standards. Those of
EN ISO 14122-3 (stairs, guard-rails) are the ones ``core/workshop_mezz.py`` was checked against on 14 Dec 2026, seen again on
24 Dec 2026 **as search results, not opened** (fallangel.co.uk, cedanismani.com, a scan of ISO 14122-3:2016):

- a step: 600 ≤ going + 2 x rise ≤ 660, going 210 … 310; clear width at least 800; two handrails from 1200 wide; one flight up to 4000 when it
  is the only one, else flights of at most 3000 with a landing at least as long as the stair is wide and at least 800;
- a stair's handrail 900 … 1000 above the line of its noses, 1100 on a landing;
- a guard-rail at least 1100 high, clear gaps of at most 500, a toe board at least 100 high. Posts at most 1500 apart: makers' lists.

EN ISO 14122-4 (fixed ladders), 24 Dec 2026, **search results, not opened** (metronel.com, dtladder.cn, laddercage.com, facalscale.it):
rungs 225 … 300 apart, the first 100 … 400 up, the last level with the floor above; 400 … 600 clear between the stiles; rungs 20 … 35 thick; at
least 200 behind them; a cage from 3000 on, beginning 2200 … 3000 up, 650 … 800 deep, hoops at most 1500 and uprights at most 300 apart;
one flight up to 10000.

Gratings, same day, search results: bars 25 … 40 x 2 or 3 at 33.3, cross bars at 33.3, 66.6 or 99.9 (Meiser); treads 240, 270 and 305 deep
(DIN 24531-1, a maker's page).

**Our own choice, no source:** tube and plate sizes, brackets, stringers, the ladder's profiles, how a landing stands, the toe board's 10 mm above
the floor. The cross bars of a grating are drawn as high as its bearing bars (makers sell that too, as a "full" grating): one solid.
"""
from __future__ import annotations

import math

import numpy as np

from . import Arrow, Field, Kind, Look, Typed, between, num, numbers, say, unused
from .fasteners import hexes, nut_on
from .shapes import Copies, Geo, Plate, T, Turn, along, bar, crossed, join, line, outline_points, poly
from .steel import UP_X, UPN, box, upn

TOE_UP, TOE, TOE_T = 10.0, 100.0, 5.0                                    # the toe board: above the floor, high, thick
GAP = 500.0
LIGHT = 4000                                                             # so many openings of a grating are drawn one by one
SEE_THROUGH = {"open": Look("Galvanised steel, open", "expanded"), "chequer": Look("Chequer plate", "tread")}
FULL_LIGHT = Field("drawn", "Drawn", unit="", choices=(("full", "Every bar"), ("light", "Light, as a pattern")),
                   tip="Light: one thin sheet with a see-through pattern, for a part far from the camera")


# ---- lines on the ground ----------------------------------------------------------------------------------------------

def clean_steps(steps, first, most=40, level=False) -> list:
    """What a stored list of further steps [dx, dy, dz] is worth: numbers, each at least 100 long, no steeper than 45°, no turn sharper than
    150°. ``first`` = the direction (x, y) of the run before them."""
    out, u = [], np.asarray(first, float)[:2]
    for p in steps if isinstance(steps, list) else []:
        try:
            q = [float(v) for v in p][:3]
        except (TypeError, ValueError, OverflowError):
            continue
        q += [0.0] * (3 - len(q))
        if len(p) < 2 or not np.isfinite(q).all() or max(map(abs, q)) > 30000 or len(out) >= most:
            continue
        ln = math.hypot(q[0], q[1])
        if ln < 100:
            continue
        w = np.array(q[:2]) / ln
        if float(u @ w) < math.cos(math.radians(150)):
            continue
        q[2] = 0.0 if level else min(max(q[2], -ln), ln)
        out.append([round(v, 1) for v in q])
        u = w
    return out


class Route(Kind):
    """A part along a line on the ground: its first run lies along +x from the origin (``length``, and – when the kind has it – ``rise``), the
    ``more`` runs follow, each as a step [dx, dy, dz] from the corner before. z is up."""
    places = ("face", "line")
    LENGTH = Field("length", "Length", 200, 30000, step=10, tip="Of the first straight run")
    MORE = Field("more", "More corners", tip="The runs after the first one, drawn in the view")
    level = True

    def path(self, s) -> np.ndarray:
        p = [np.zeros(3), np.array((s["length"], 0.0, s.get("rise", 0)))]
        for q in s["more"]:
            p.append(p[-1] + q)
        return np.array(p, float)

    def fix(self, s):
        more, note = clean_steps(s["more"], (1, 0), level=self.level), ""
        s = {**s, "more": more} if more != s["more"] else s
        while s["more"] and self.wide(s) and np.ptp(self.path(s)[:, 2]) < 1e-6 and crossed(outline_points(ribbon(self.path(s), *self.wide(s)))):
            s, note = {**s, "more": s["more"][:-1]}, "The line runs through itself or turns too tightly for it: the runs from there on are left out"
        return Typed(s, note)

    def wide(self, s) -> tuple:
        """(from, to, corner radius) of the widest strip it draws beside its line in one piece; () = none."""
        return ()

    def drawn(self, s, points):
        """A line of any number of points: it stands upright on it, whatever way it runs."""
        p, note = [np.asarray(points[0], float)], ""
        for q in points[1:]:
            q = np.asarray(q, float)
            if math.hypot(*(q - p[-1])[:2]) >= 1:
                p.append(q)
        if len(p) < 2:
            return Typed(s, "The points lie on top of each other, or straight above each other"), T(*p[0])
        d = p[1] - p[0]
        a = math.atan2(d[1], d[0])
        c, q = math.cos(a), math.sin(a)
        m = T(*p[0])
        m[:2, :2] = ((c, -q), (q, c))
        steps = [(m[:3, :3].T @ (y - x)).tolist() for x, y in zip(p[1:], p[2:])]
        keep = clean_steps(steps, (1, 0), level=self.level)
        if len(keep) < len(steps):
            note = "Runs shorter than 100 mm and turns sharper than 150° are left out"
        if self.level and max(abs(x[2] - p[0][2]) for x in p) > 1:
            note = say(note, "It is level: it stands at the height of the first point")
        typed = {"length": math.hypot(d[0], d[1])}
        if not self.level:
            typed["rise"] = d[2]
        t = self.with_({**s, "more": keep}, **typed)
        return Typed(t.s, say(note, t.note), t.anyway), m

    def end(self, s):
        """The end of the first run."""
        return (s["length"], 0.0, float(s.get("rise", 0)))


def stretch(p) -> np.ndarray:
    """The distance along a path at each of its points, seen from above."""
    return np.concatenate(((0.0,), np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))))


def at(p, d, x):
    """The point(s) of path ``p`` (``d`` = its ``stretch``) at the distance ``x``."""
    return np.stack([np.interp(x, d, p[:, k]) for k in range(3)], -1)


def turns(p) -> list:
    """The angle (radians) the path turns at each point, seen from above; 0 at its ends."""
    u = np.diff(p[:, :2], axis=0)
    u /= np.linalg.norm(u, axis=1)[:, None]
    return [0.0, *(math.acos(max(-1.0, min(1.0, float(a @ b)))) for a, b in zip(u, u[1:])), 0.0]


def beside(p, off) -> np.ndarray:
    """The path moved ``off`` to its left, its corners mitred."""
    u = np.diff(p[:, :2], axis=0)
    u /= np.linalg.norm(u, axis=1)[:, None]
    n = np.stack((-u[:, 1], u[:, 0]), 1)
    n = np.concatenate((n[:1], n, n[-1:]))
    out = p.copy()
    for i in range(len(p)):
        a, b = n[i], n[i + 1]
        out[i, :2] += off * (a + b) / (1 + float(a @ b))
    return out


def ribbon(p, a, b, R=0.0) -> list:
    """The outline (seen from above) of what lies between ``a`` and ``b`` to the left of a level path, its corners rounded: ``R`` = the
    radius of the path's own line."""
    u = np.diff(p[:, :2], axis=0)
    left = [0.0, *np.sign(u[:-1, 0] * u[1:, 1] - u[:-1, 1] * u[1:, 0]), 0.0]
    lens = np.hypot(*u.T)
    out = []
    for off, back in ((a, False), (b, True)):
        q = beside(p, off)
        pts = []
        for i, (x, y, _z) in enumerate(q):
            t = turns(p)[i]
            r = 0.0
            if R and t > 1e-3:                                           # one middle for both sides: as far as the shorter run lets it
                r = max(0.0, min(R, 0.45 * min(lens[i - 1], lens[i]) / math.tan(t / 2)) - left[i] * off)
            pts.append((x, y, r))
        out += pts[::-1] if back else pts
    return poly(*out)


def spread(a, b, most) -> np.ndarray:
    """From ``a`` to ``b``, both counted, no further apart than ``most``."""
    return np.linspace(a, b, max(1, math.ceil((b - a) / most - 1e-6)) + 1)


def post_places(p, d, every, ends, corner) -> list:
    """Where the posts stand along a path: ``ends`` from its two ends, beside every corner (clear of its bend), at most ``every`` apart."""
    out, last, turn = [], -1e9, turns(p)
    lens = np.diff(d)
    for i, ln in enumerate(lens):
        off = [0.0, 0.0]
        for k, j in ((0, i), (1, i + 1)):
            if j in (0, len(p) - 1):
                off[k] = ends
            elif turn[j] > 1e-3:
                off[k] = min(corner * math.tan(turn[j] / 2) + 60, 0.5 * ln)
        a, b = d[i] + off[0], d[i + 1] - off[1]
        if b - a < 120:
            here = [(a + b) / 2]
        else:
            here = list(spread(a, b, every))
        one = 0.4 * every
        if ln < 600 and len(lens) > 1:                                   # a short run between others: only when it is needed
            here = [x for x in here[:1] if x - last > one]
        out += here
        last = out[-1] if out else last
    return out


def guard(base, top, dia=42.4, every=1500.0, corner=80.0, ends=150.0, knees=1, low=TOE + TOE_UP, post_at=None) -> tuple:
    """(posts' distances, pieces) of a rail: ``base`` = the line its posts stand on, ``top`` = the middle of its top tube right above it (the
    same corners). ``knees`` tubes share the height above ``low`` evenly; an open end comes back to the upper one of them."""
    d, r, k = stretch(base), dia / 2, 0.8 * dia / 2
    ends = ends if d[-1] > 5 * ends else 0.0
    ps = post_places(base, d, every, ends, corner) if post_at is None else post_at
    out = []
    for x in ps:
        a, b = at(base, d, x), at(top, d, x)
        out.append(Turn(poly((0, a[2]), (0.94 * r, a[2]), (0.94 * r, b[2]), (0, b[2])), sides=24, m=T(a[0], a[1])))
    level = [base + (top - base) * [1, 1, 0] + np.stack((0 * d, 0 * d, low + (top[:, 2] - base[:, 2] - low) * (i + 1) / (knees + 1)), 1)
             for i in range(knees)]
    line_ = list(top)
    if ends and level:
        up = level[-1]
        a, b = (at(up, d, x) for x in (ends, d[-1] - ends))
        line_ = [a, up[0], *line_, up[-1], b]
    out += bar(line_, r, corner if len(top) > 2 else 80.0, sides=20)
    for lv in level:
        q = [at(lv, d, ends), *lv[1:-1], at(lv, d, d[-1] - ends)]
        out += bar(q, k, corner, sides=16)
    return ps, out


def knees_for(height, dia) -> int:
    """How many knee rails keep every clear gap at 500 mm or less above a toe board."""
    room = height - dia - TOE - TOE_UP
    return max(1, math.ceil((room - GAP) / (GAP + 0.8 * dia)))


def toe_board(p, off, corner=0.0) -> list:
    """A toe board on a path, its near face ``off`` to the left (minus = to the right) of it."""
    a, b = (off, off + TOE_T) if off > 0 else (off - TOE_T, off)
    z = TOE_UP
    if np.ptp(p[:, 2]) < 1e-6:
        return [Plate(ribbon(p, a, b, corner), p[0, 2] + z, p[0, 2] + z + TOE)]
    out = []
    A, B = beside(p, a), beside(p, b)
    for i in range(len(p) - 1):                                          # each run by itself, as far as the inside of its corners
        u = p[i + 1, :2] - p[i, :2]
        ln = float(np.linalg.norm(u))
        u = u / ln
        x0 = max(float((q[i, :2] - p[i, :2]) @ u) for q in (A, B))
        x1 = min(float((q[i + 1, :2] - p[i, :2]) @ u) for q in (A, B))
        if x1 - x0 < 20:
            continue
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2] = (*u, 0), (-u[1], u[0], 0), (0, 0, 1)
        m[:3, 3] = (*p[i, :2], 0)
        h = lambda x: p[i, 2] + (p[i + 1, 2] - p[i, 2]) * x / ln + z
        out.append(Plate(poly((x0, h(x0)), (x1, h(x1)), (x1, h(x1) + TOE), (x0, h(x0) + TOE)), -b, -a, m=m @ UP_X))
    return out


class Handrail(Route):
    id, label, set = "handrail", "Handrail", "Access"
    words = ("guard rail", "railing", "balustrade", "leuning", "hekwerk", "reling", "Geländer", "EN ISO 14122-3")
    start = {"length": 3000, "height": 1100, "rise": 0, "every": 1500, "tube": 42.4, "corner": 100, "toe": True, "ends": "closed", "feet": True,
             "more": []}
    fields = (Route.LENGTH, Field("height", "Height", 500, 1500, step=10, tip="From the floor to the top of the rail: at least 1100 mm on a platform"),
              Field("rise", "Rises", -30000, 30000, step=10, tip="How much the first run goes up over its length"),
              Field("every", "Posts at most", 500, 3000, step=50, tip="How far the posts stand apart"),
              Field("tube", "Tube", 25, 60, table=(33.7, 42.4, 48.3)),
              Field("corner", "Corner radius", 60, 1500, step=10), Field("toe", "Toe board", unit="", tip="A board that keeps things from falling off"),
              Field("ends", "Its ends", unit="", choices=(("closed", "Bent back to the knee rail"), ("plain", "Plain"))),
              Field("feet", "Foot plates", unit="", tip="A plate with bolts under every post; without: welded on"), Route.MORE)
    tries = ("4 m", "6000 x 1200", "2,5 m x 1000")
    level = False

    def fix(self, s):
        note = ""
        if abs(s["rise"]) > s["length"]:
            s, note = {**s, "rise": math.copysign(s["length"], s["rise"])}, "Rises: no steeper than 45°"
        t = super().fix(s)
        return Typed(t.s, say(note, t.note))

    def wide(self, s):
        return (s["tube"] / 2 - 0.5, s["tube"] / 2 - 0.5 + TOE_T, s["corner"]) if s["toe"] else ()

    def read(self, text, s):
        ns = numbers(text)
        if not ns:
            return Typed(s, self.hint())
        t = self.with_(s, **{k: n.mm for k, n in zip(("length", "height"), ns)})
        return Typed(t.s, say(t.note, unused(ns, 2)), t.anyway)

    def text(self, s):
        return f"{s['length']:g} x {s['height']:g}"

    def notes(self, s):
        p = self.path(s)
        n = len(self.posts(s))
        out = [super().notes(s), f"{num(round(stretch(p)[-1]) / 1000)} m, {n} posts"]
        if s["height"] < 1100 and not s["rise"]:
            out.append("A platform asks at least 1100 mm (EN ISO 14122-3)")
        if not s["toe"]:
            out.append("A platform asks a toe board of at least 100 mm (EN ISO 14122-3)")
        return say(*out)

    def ends_(self, s):
        return 150.0 if s["ends"] == "closed" else 0.0

    def posts(self, s):
        p = self.path(s)
        d = stretch(p)
        return post_places(p, d, s["every"], self.ends_(s) if d[-1] > 750 else 0.0, s["corner"])

    def arrows(self, s):
        return [Arrow("length", self.end(s), (1, 0, 0), s["length"], label="Length"), Arrow("height", (0, 0, s["height"]), (0, 0, 1), s["height"], label="Height")]

    def parts(self, s):
        p, r = self.path(s), s["tube"] / 2
        d = stretch(p)
        ps, rails = guard(p, p + (0, 0, s["height"] - r), s["tube"], s["every"], s["corner"], self.ends_(s), knees_for(s["height"], s["tube"]))
        out = {"Rail": ("rail", rails)}
        if s["toe"]:
            out["Toe board"] = ("rail", toe_board(p, r - 0.5, s["corner"]))
        if s["feet"]:
            i = np.clip(np.searchsorted(d, ps, "right") - 1, 0, len(p) - 2)
            u = np.diff(p, axis=0)[i]
            n = np.cross(u, np.stack((-u[:, 1], u[:, 0], 0 * u[:, 0]), 1))               # square to the floor there
            m = [along(at(p, d, x), a, b) for x, a, b in zip(ps, n, u)]
            q, few = 50 + r, len(ps) > 14
            foot = [Plate(poly(*[(x, y, 8) for x, y in ((-q, -50), (q, -50), (q, 50), (-q, 50))]), 0, 10)]
            bolts = [Copies([hexes(12, 10, 21)] if few else nut_on(12, 10, 6, 10), [T(-r - 28), T(r + 28)])]
            out["Foot plates"], out["Bolts"] = ("rail", [Copies(foot, m)]), ("bolts", [Copies(bolts, m)])
        return {"": out}


# ---- gratings ---------------------------------------------------------------------------------------------------------

class Lattice(Plate):
    """Flat bars crossing each other, on edge: from (0, 0) to (lx, ly), the bearing bars along x. For a STEP file one plate with its openings; as
    a mesh one box per bar (a tenth of the triangles). The cross bars and the frame's ends stay a hair below, so no two faces lie in one."""

    def __init__(self, lx, ly, h, t, nx, ny, tc=2.0, m=None):
        super().__init__(poly((0, 0), (lx, 0), (lx, ly), (0, ly)), 0, h, **({} if m is None else {"m": m}))
        self.size = lx, ly, h, t, max(1, int(nx)), max(1, int(ny)), tc

    def bars(self):
        """(left ends of the cross bars, right ends …): the edges of every opening along x and along y."""
        lx, ly, _h, t, nx, ny, tc = self.size
        x, y = np.linspace(t, lx - t + tc, nx + 1), np.linspace(t, ly, ny + 1)
        return (x[:-1], x[1:] - tc), (y[:-1], y[1:] - t)

    def cuts(self):
        (x0, x1), (y0, y1) = self.bars()
        return [[line(a, b) for a, b in zip(q, q[1:] + q[:1])] for a0, a1 in zip(x0, x1) for b0, b1 in zip(y0, y1)
                for q in [[(a0, b0), (a1, b0), (a1, b1), (a0, b1)]]]

    def geo(self) -> Geo:
        lx, ly, h, t, _nx, _ny, tc = self.size
        (x0, x1), (y0, y1) = self.bars()
        e = 0.2
        one = lambda *b: box(*b).geo()
        out = [one(0, lx, 0, t, 0, h).copies([T(0, y) for y in (0.0, *y1)])]
        out.append(one(0, t, e, ly - e, e, h - e).copies([T(0), T(lx - t)]))
        if len(x0) > 1:
            out.append(one(0, tc, e, ly - e, e, h - e).copies([T(x) for x in x1[:-1]]))
        return join(out).copies([self.m])


def grating(lx, ly, h, t=3.0, pitch=33.3, cross=33.3, light=False, m=None) -> tuple:
    """(its look, a piece): a panel from (0, 0) to (lx, ly) standing on z = 0, its bearing bars along x."""
    nx, ny = max(1, round((lx - t) / cross)), max(1, round((ly - t) / pitch))
    if light or nx * ny > LIGHT:
        return "open", box(0, lx, 0, ly, h - 3, h, **({} if m is None else {"m": m}))
    return "galvanised", Lattice(lx, ly, h, t, nx, ny, m=m)


BARS = (25, 30, 35, 40)


class Grating(Kind):
    """A panel on z = 0, its middle at the origin, its bearing bars along x."""
    id, label, set = "grating", "Grating", "Access"
    words = ("floor grating", "walkway", "open grid", "rooster", "roostervloer", "Gitterrost", "DIN 24537")
    looks = SEE_THROUGH
    start = {"l": 1000, "w": 600, "h": 30, "t": 3, "cross": 33.3, "drawn": "full"}
    fields = (Field("l", "Bearing bars", 100, 6000, step=10, tip="Its length along the bearing bars: from one support to the other"),
              Field("w", "Width", 100, 6000, step=10), Field("h", "Bar height", 15, 100, table=BARS),
              Field("t", "Bar thickness", 2, 6, step=1, table=(2, 3)),
              Field("cross", "Cross bars every", 11, 200, table=(33.3, 66.6, 99.9)), FULL_LIGHT)
    tries = ("1200 x 800", "1000 x 1000 x 40 x 3", "900 x 600 x 30 x 2")

    def heavy(self, s):
        return ((s["l"] - s["t"]) / s["cross"]) * ((s["w"] - s["t"]) / 33.3) > LIGHT

    def notes(self, s):
        return say(super().notes(s), "Too many bars to draw one by one: drawn light" if self.heavy(s) and s["drawn"] == "full" else "")

    def arrows(self, s):
        return [Arrow("l", (s["l"] / 2, 0, s["h"]), (1, 0, 0), s["l"], 2.0, "Bearing bars"), Arrow("w", (0, s["w"] / 2, s["h"]), (0, 1, 0), s["w"], 2.0, "Width")]

    def parts(self, s):
        look, g = grating(s["l"], s["w"], s["h"], s["t"], 33.3, s["cross"], s["drawn"] == "light", T(-s["l"] / 2, -s["w"] / 2))
        return {"": {"Grating": (look, [g])}}


# ---- stairs -----------------------------------------------------------------------------------------------------------

def clip(p, n, c) -> list:
    """A convex outline's part where ``n`` · point ≤ ``c``."""
    out = []
    for a, b in zip(p, p[1:] + p[:1]):
        u, v = n[0] * a[0] + n[1] * a[1] - c, n[0] * b[0] + n[1] * b[1] - c
        if u <= 0:
            out.append(a)
        if u * v < 0:
            f = u / (u - v)
            out.append((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
    return out


class Steps:
    """The steps of a stair of a height, as near an angle as the rules let it."""

    def __init__(self, height, deg):
        best = None
        for n in range(max(2, math.ceil(height / 225 - 1e-9)), max(2, math.floor(height / 145 + 1e-9)) + 1):
            h = height / n
            g = min(max(630 - 2 * h, 210.0), 310.0)
            off = abs(math.degrees(math.atan2(h, g)) - deg)
            if best is None or off < best[0]:
                best = off, n, h, g
        _o, self.n, self.rise, self.going = best
        self.deg = math.degrees(math.atan2(self.rise, self.going))
        k = 1
        while height > 4000 and math.ceil(self.n / k) * self.rise > 3000:
            k += 1
        self.flights = [self.n // k + (i < self.n % k) for i in range(k)]


class Stairs(Kind):
    """The front edge of the first step is over the origin, it goes up along +x; the upper floor's edge is at ``run`` and ``height``."""
    id, label, set = "stairs", "Stairs", "Access"
    words = ("staircase", "steps", "treads", "trap", "bordestrap", "Treppe", "Stufen", "EN ISO 14122-3")
    looks = SEE_THROUGH
    start = {"height": 2400, "width": 800, "deg": 38, "treads": "grating", "rails": "both"}
    fields = (Field("height", "Height", 300, 15000, step=10, tip="From floor to floor"),
              Field("width", "Clear width", 500, 3000, step=50, tip="Between its two sides: at least 800 mm"),
              Field("deg", "Steepness", 27, 45, "deg", step=1, tip="The steps come as near to it as the rules for a step allow"),
              Field("treads", "Treads", unit="", choices=(("grating", "Grating"), ("chequer", "Chequer plate"))),
              Field("rails", "Handrails", unit="", choices=(("both", "On both sides"), ("left", "On the left"), ("right", "On the right"), ("none", "None"))))
    tries = ("3000 x 1000", "2,4 m x 900 x 35", "4500")
    SIDE, NOSE = 10.0, 1000.0                                            # a stringer's thickness; the rail above the noses

    def landing(self, s) -> float:
        return max(800.0, s["width"])

    def notes(self, s):
        c = Steps(s["height"], s["deg"])
        out = [f"{c.n} rises of {num(round(c.rise, 1))} mm, going {num(round(c.going))} mm: {num(round(c.deg))}°"]
        if len(c.flights) > 1:
            out.append(f"{len(c.flights)} flights: above 4 m none may be higher than 3 m")
        if s["width"] < 800:
            out.append("EN ISO 14122-3 asks 800 mm clear width")
        if s["rails"] != "both" and (s["width"] >= 1200 or s["rails"] == "none"):
            out.append("From 1200 mm width on it needs two handrails" if s["rails"] != "none" else "It needs a handrail")
        return say(*out)

    def run(self, s):
        c = Steps(s["height"], s["deg"])
        return sum(n - 1 for n in c.flights) * c.going + (len(c.flights) - 1) * self.landing(s)

    def arrows(self, s):
        return [Arrow("height", (self.run(s), 0, s["height"]), (0, 0, 1), s["height"], label="Height"),
                Arrow("width", (0, s["width"] / 2, 0), (0, 1, 0), s["width"], 2.0, "Clear width")]

    def tread(self, s, depth):
        """(its look, one tread: the front edge at x = 0, its top at z = 0)"""
        w, y = s["width"], s["width"] / 2 - 1
        if s["treads"] == "chequer":
            return "chequer", [Plate(poly((0, -40), (4, -40), (4, -4), (depth - 4, -4), (depth - 4, -40), (depth, -40), (depth, 0), (0, 0)), -y, y, m=UP_X)]
        side = [box(0.5, depth - 0.5, *(sorted((k * y, k * (y - 4)))), -70, 1) for k in (-1, 1)]
        turn = np.array(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)), float)          # the bearing bars go across
        ny = max(1, round((depth - 29) / 33.3))
        g = Lattice(w - 4, depth - 26, 30, 3, max(2, round((w - 4) / 38.1)), ny, m=T(depth - 1, -(w - 4) / 2, -30) @ turn)
        return "galvanised", [box(0, 28, -y + 2, y - 2, -35, 1.5), g, *side]

    def parts(self, s):
        c, w, H = Steps(s["height"], s["deg"]), s["width"], s["height"]
        h, g = c.rise, c.going
        k = h / g
        cos = math.cos(math.atan(k))
        depth = next((d for d in (240.0, 270.0, 305.0) if d >= g + 5), g + 10)
        deep = math.ceil(((k * depth + 40) * cos + 15) / 10) * 10.0      # how wide its sides are
        t = self.SIDE
        look, tread = self.tread(s, depth)
        Y = w / 2 + t / 2
        spots, steel, decks, bolts, lines = [], [], [], [], []
        x0, z0, last = 0.0, 0.0, len(c.flights) - 1
        sides = [T(0, -Y + t / 2) @ UP_X, T(0, Y + t / 2) @ UP_X]
        foot = max(0.0, (deep - 15) / cos - h) / k                       # as far as the sides stand on their floor
        for i, n in enumerate(c.flights):
            X, top = x0 + (n - 1) * g, z0 + n * h
            nose = lambda x: z0 + h + k * (x - x0)
            up, lo = 15 / cos, (15 - deep) / cos
            a, b = x0 - deep - 100, X + deep + 100
            q = [(a, nose(a) + lo), (b, nose(b) + lo), (b, nose(b) + up), (a, nose(a) + up)]
            for lim in (((-1, 0), -(x0 - 30)), ((1, 0), X), ((0, -1), -(z0 + (10 if i == 0 else 0))), ((0, 1), top)):
                q = clip(q, *lim)
            steel.append(Copies([Plate(poly(*q), 0, t)], sides))
            spots += [T(x0 + j * g, 0, z0 + (j + 1) * h) for j in range(n - 1)]
            lines += [((x0, z0 + h), self.NOSE), ((X, top), self.NOSE)]
            if i == 0:                                                   # its feet on the floor
                f = max(foot, 60.0)
                steel += [box(-40, f + 20, *sorted((sg * (Y - 30), sg * (Y + 50))), 0, 10) for sg in (-1, 1)]
            if i < last:                                                 # a landing on four legs
                L = self.landing(s)
                e = X + L + foot + 20
                steel.append(Copies([Plate(poly((X, top - 180), (e, top - 180), (e, top - 0.5), (X, top - 0.5)), 0, t)], sides))
                steel += [box(x, x + t, -w / 2, w / 2, top - 179, top - 1) for x in (X + 2, e - t - 2)]
                lk, deck = grating(w - 2, e - X - 26, 30, 3, 33.3, 33.3, s["treads"] == "chequer", None)
                turn = T(e - 13, -w / 2 + 1, top - 30) @ np.array(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)), float)
                if s["treads"] == "chequer":
                    deck = box(0, w - 2, 0, e - X - 26, 25, 30)
                decks.append(Copies([deck], [turn]))
                legs = [T(x, sg * (Y + 1)) for x in (X + 60, e - 60) for sg in (-1, 1)]
                steel.append(Copies([Plate(poly(*[(a_ * 35, b_ * 35, 6) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), 9, top - 179.5,
                                           inner=[poly(*[(a_ * 30, b_ * 30, 3) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])]),
                                     box(-75, 75, -75, 75, 0, 10)], legs))
                lines += [((X + 200, top), 1100.0), ((X + L - 200, top), 1100.0)]
            x0, z0 = X + (self.landing(s) if i < last else 0), top
        out = {"Treads": (look, [Copies(tread, spots), *decks]), "Sides": ("galvanised", steel)}
        heads = [T(x, sg * (Y + t / 2 - 0.5), -45) @ np.array(((1, 0, 0, 0), (0, 0, sg, 0), (0, -sg, 0, 0), (0, 0, 0, 1)), float)
                 for x in (0.25 * depth, 0.75 * depth) for sg in (-1, 1)]
        out["Bolts"] = ("bolts", [Copies([Copies([hexes(12, 0, 8)], heads)], spots)])
        if s["rails"] != "none":
            r, rails = 21.2, []
            for sg, name in ((1, "left"), (-1, "right")):
                if s["rails"] in ("both", name):
                    yy = sg * (Y + t / 2 + r - 0.5)
                    base = np.array([(x, yy, z - 80) for (x, z), _u in lines])
                    top_ = np.array([(x, yy, z + u - r) for (x, z), u in lines])
                    rails += guard(base, top_, 42.4, 1500, 80, 100, 1, 80)[1]
            out["Handrails"] = ("rail", rails)
        return {"": out}


# ---- ladder -----------------------------------------------------------------------------------------------------------

class Ladder(Kind):
    """The wall is the plane x = 0, the ladder stands in front of it on z = 0; the floor above is at ``height``."""
    id, label, set = "ladder", "Ladder", "Access"
    words = ("fixed ladder", "cage ladder", "safety cage", "rungs", "ladder", "kooiladder", "Leiter", "Steigleiter", "Rückenschutz", "EN ISO 14122-4")
    start = {"height": 4500, "width": 500, "wall": 230, "cage": "auto", "exit": True}
    fields = (Field("height", "Height", 600, 10000, step=10, tip="From the floor to the floor above. Above 10 m: several ladders with platforms between them"),
              Field("width", "Clear width", 400, 600, step=10, tip="Between its stiles"),
              Field("wall", "From the wall", 200, 1000, step=10, tip="From the wall to the middle of the rungs: at least 200 mm"),
              Field("cage", "Cage", unit="", choices=(("auto", "When the rule asks it"), ("yes", "Yes"), ("no", "No"))),
              Field("exit", "Stiles go on", unit="", tip="1.1 m above the upper floor, to hold on to"))
    tries = ("6 m", "3500 x 450", "2500")
    ABOVE, RUNG = 1100.0, 280.0

    def read(self, text, s):
        ns = numbers(text)
        t = super().read(text, s)
        if ns and ns[0].mm > 10000:
            return Typed(t.s, say(t.note, "A higher climb is ladders of at most 6 m with platforms between them (EN ISO 14122-4)"), t.anyway)
        return t

    def caged(self, s):
        return s["height"] >= 2500 and (s["cage"] == "yes" or s["cage"] == "auto" and s["height"] >= 3000)

    def notes(self, s):
        first = self.rungs(s)[0]
        return say(f"{len(self.rungs(s))} rungs, {num(self.RUNG)} mm apart, the first {num(round(first))} mm up",
                   "A cage or another safeguard is asked from 3 m (EN ISO 14122-4)" if s["height"] >= 3000 and not self.caged(s) else "",
                   "Too low for a cage" if s["cage"] == "yes" and not self.caged(s) else "")

    def rungs(self, s) -> list:
        n = math.floor((s["height"] - 100) / self.RUNG + 1e-9)
        return [s["height"] - self.RUNG * i for i in range(n, -1, -1)]

    def arrows(self, s):
        return [Arrow("height", (s["wall"], 0, s["height"]), (0, 0, 1), s["height"], label="Height"),
                Arrow("width", (s["wall"], s["width"] / 2, 600), (0, 1, 0), s["width"], 2.0, "Clear width"),
                Arrow("wall", (s["wall"] + 40, 0, 300), (1, 0, 0), s["wall"], label="From the wall")]

    def parts(self, s):
        H, x, y = s["height"], s["wall"], s["width"] / 2
        top = H + (self.ABOVE if s["exit"] else 100)
        stile = lambda a, b, z0, z1: Plate(poly((a, b, 5), (a + 60, b, 5), (a + 60, b + 25, 5), (a, b + 25, 5)), z0, z1)
        rung = Turn(poly((0, -y - 5), (15, -y - 5), (15, y + 5), (0, y + 5)), sides=12, m=along((x, 0, 0), (0, 1, 0)))
        rungs = self.rungs(s)
        body = [stile(x - 30, y, 0, top), stile(x - 30, -y - 25, 0, top), Copies([rung], [T(0, 0, z) for z in rungs])]
        out = {"Ladder": ("galvanised", body)}
        low = min(400.0, H / 3)
        arm = [box(0, 8, -30, 30, -50, 50), box(7, x + 15, -4, 4, -25, 25)]
        out["Brackets"] = ("galvanised", [Copies(arm, [T(0, k * (y + 28), z) for z in spread(low, H - 200, 2000) for k in (-1, 1)])])
        if self.caged(s):
            R, t = 350.0, 6.0
            X = x + 700 - R                                              # 700 mm from the rungs to its back
            e = y + 25                                                   # its sides stand on the stiles
            q = math.pi / 2
            hoop = Plate([("line", np.array((x, -e - t)), np.array((X, -R - t))), ("arc", np.array((X, 0.0)), R + t, -q, q),
                          ("line", np.array((X, R + t)), np.array((x, e + t))), ("line", np.array((x, e + t)), np.array((x, e))),
                          ("line", np.array((x, e)), np.array((X, R))), ("arc", np.array((X, 0.0)), R, q, -q),
                          ("line", np.array((X, -R)), np.array((x, -e))), ("line", np.array((x, -e)), np.array((x, -e - t)))], 0, 50)
            z0 = min(2300.0, H - 100)
            z1 = top - 50
            hoops = spread(z0, z1, 1400)
            up = [T(X + (R + 0.5) * math.cos(a), (R + 0.5) * math.sin(a)) @ _turn(a) for a in np.radians((-90, -45, 0, 45, 90))]
            mid = [T((x + X) / 2 - 10, k * ((e + R) / 2 + t + 0.5), 0) @ _turn(math.radians(90 * k)) for k in (-1, 1)] if X - x > 300 else []
            cage = [Copies([hoop], [T(0, 0, z) for z in hoops]), Copies([box(-5, 0, -20, 20, z0 + 1, z1 + 49)], up + mid)]
            body += cage                                                 # one part: a cage that comes with the height must not be a new one
        return {"": out}


def _turn(a):
    c, s = math.cos(a), math.sin(a)
    return np.array(((c, -s, 0, 0), (s, c, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)), float)


# ---- walkway ----------------------------------------------------------------------------------------------------------

BEAMS = tuple(range(100, 301, 20))


class Walkway(Kind):
    """Grating between two channels, rails on its open sides. It runs along +x from the origin, the undersides of the channels on z = 0;
    drawn along a line, its floor lies on the line."""
    id, label, set = "walkway", "Walkway", "Access"
    words = ("catwalk", "gangway", "platform", "bridge", "loopbrug", "bordes", "Laufsteg", "Bühne", "EN ISO 14122-2")
    looks = SEE_THROUGH
    start = {"length": 3000, "width": 800, "beam": 160, "bar": 30, "rails": "both", "drawn": "full"}
    fields = (Field("length", "Length", 500, 30000, step=10), Field("width", "Width", 400, 3000, step=50, tip="Of its floor, between the channels"),
              Field("beam", "Channels", 100, 300, "", whole=True, table=BEAMS, tip="UPN 160 = 160 mm high"),
              Field("bar", "Grating", 20, 50, table=(25, 30, 35, 40), tip="The height of its bars"),
              Field("rails", "Rails", unit="", choices=(("both", "On both sides"), ("left", "On the left"), ("right", "On the right"), ("none", "None"))),
              FULL_LIGHT)
    places = ("face", "line")
    tries = ("4 m x 1000", "6000 x 800 x 200", "2500 x 600")

    def called(self, key, v, s):
        return f"UPN {num(v)}" if key == "beam" else super().called(key, v, s)

    def read(self, text, s):
        ns = numbers(text)
        if not ns:
            return Typed(s, self.hint())
        t = self.with_(s, **{k: n.raw if k == "beam" else n.mm for k, n in zip(("length", "width", "beam"), ns)})
        return Typed(t.s, say(t.note, unused(ns, 3)), t.anyway)

    def text(self, s):
        return f"{s['length']:g} x {s['width']:g} x UPN {s['beam']}"

    def drawn(self, s, points):
        p = [np.asarray(q, float) for q in (points[0], points[-1])]
        d = p[1] - p[0]
        ln = math.hypot(d[0], d[1])
        if ln < 1:
            return Typed(s, "The two points lie on top of each other, or straight above each other"), T(*p[0])
        t = self.with_(s, length=ln)
        m = T(*p[0]) @ _turn(math.atan2(d[1], d[0])) @ T(0, 0, -t.s["beam"])
        return Typed(t.s, say(t.note, "It is level: its floor is at the height of the first point" if abs(d[2]) > 1 else ""), t.anyway), m

    def arrows(self, s):
        return [Arrow("length", (s["length"], 0, s["beam"]), (1, 0, 0), s["length"], label="Length"),
                Arrow("width", (s["length"] / 2, s["width"] / 2, s["beam"]), (0, 1, 0), s["width"], 2.0, "Width")]

    def notes(self, s):
        n = len(self.panels(s))
        return say(super().notes(s), f"{n} panels of grating", "Rails are asked where one can fall 500 mm or more (EN ISO 14122-3)" if s["rails"] != "both" else "")

    def panels(self, s):
        n = max(1, math.ceil(s["length"] / 1000 - 0.05))
        return [s["length"] * i / n for i in range(n)]

    def parts(self, s):
        L, w, h, b = s["length"], s["width"], s["beam"], s["bar"]
        wide, web = between(UPN, h)[:2]
        lie = np.array(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)), float)            # x → y, y → z, along +x
        back = np.array(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)), float)
        c = w / 2 + wide / 2                                             # the webs towards the floor, the flanges outside
        beams = [Copies([Plate(upn(h), 0, L)], [T(0, c, h / 2) @ lie, T(L, -c, h / 2) @ back])]
        low = min(70.0, h - b - 10)                                      # an angle on each web that carries the grating, joists under it
        shelf = Plate(poly((0, h - b), (-40, h - b), (-40, h - b - 5), (-5, h - b - 5), (-5, h - b - 40), (0, h - b - 40)), 1, L - 1)
        beams.append(Copies([shelf], [T(0, w / 2 + 0.5) @ lie]))
        beams.append(Copies([shelf], [T(L, -w / 2 - 0.5) @ back]))
        ties = spread(30, L - 30, 1500)
        beams.append(Copies([box(-4, 4, -w / 2 - 0.5, w / 2 + 0.5, h - b - low + 1, h - b - 6)], [T(x) for x in ties]))
        ps = self.panels(s)
        step = L / len(ps)
        n = len(ps) * ((w - 3) / 33.3) * (step / 33.3)
        look, deck = grating(w - 4, step - 4, b, 3, 33.3, 33.3, s["drawn"] == "light" or n > 3 * LIGHT)
        turn = np.array(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)), float)
        out = {"Beams": ("galvanised", beams), "Floor": (look, [Copies([deck], [T(x + step - 2, -w / 2 + 2, h - b) @ turn for x in ps])])}
        rails, toes, feet = [], [], []
        for sg, name in ((1, "left"), (-1, "right")):
            if s["rails"] in ("both", name):
                y = sg * (w / 2 + wide / 2)
                p = np.array(((0, y, h), (L, y, h)), float)
                at_, more = guard(p, p + (0, 0, 1100 - 21.2), ends=0.0, corner=80, post_at=list(spread(60, L - 60, 1500)))
                rails += more
                toes += toe_board(p, -sg * 20.7)
                feet += [T(x, y, h) for x in at_]
        if rails:
            q = min(45.0, wide / 2 - 1)
            out["Handrails"], out["Toe boards"] = ("rail", rails + [Copies([box(-60, 60, -q, q, 0, 8)], feet)]), ("rail", toes)
        return {"": out}


KINDS = (Handrail(), Stairs(), Ladder(), Grating(), Walkway())
