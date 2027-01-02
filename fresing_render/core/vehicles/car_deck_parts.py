"""Decks for cars as they are built: two punched wheel tracks with a rolled edge, open in the middle, on cross tubes; trays that tilt in the upper deck's side
beams; front posts with a spindle in their slot; lifting arms or scissors with their rams; ramps, ropes, ladder, levers, chocks and straps (task 0894c).

``Works(b, load, frame)`` draws with any ``Shop`` (``bodies/_special.py``); the car transporter uses all of it, a trailer (0884h) what it needs. Places are
``(d, y, z)``, ``z`` above **the road** here: ``frame`` is taken off when it is drawn. Sizes: tasks/0894/REF-special.md, "Close by".
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from . import spec, stand_ins
from .car_decks import FOOT, PLATE, RAMP, STEP, Load, outline, ramp_foot, rig, tail_slope
from .kit import Part, bar, rbox, revolve, rounded

Y0, Y1 = .40, 1.06                       # a wheel track, from the middle
BEAM = (1.095, 1.143)                    # the upper deck's side beams, beside the cars below
ARM = (1.154, 1.214)                     # what stands outside them: posts, arms, rams
METAL = "galv"
UP = np.array([0.0, 0.0, 1.0])


def tilt(pitch) -> np.ndarray:
    """Turns what is drawn level (x ahead) so that its front end is ``pitch`` degrees higher."""
    t = math.radians(pitch)
    return np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]])


def punched(name, mat, length, y0, y1, pitch=.155, rows=4, r=.034, deep=.010, plain=False) -> Part:
    """A plate from x = 0 back to -length with rows of round holes, their edges pressed down; upper face z = 0. ``plain`` = the holes are only dark."""
    n = max(1, round(length / pitch))
    px, py = length / n, (y1 - y0) / rows
    k = 6
    a = np.radians(np.arange(k) * 60.0 + 30.0)
    ring = np.stack([r * np.cos(a), r * np.sin(a)], 1)
    square = np.array([(px / 2, py / 2), (0, py / 2), (-px / 2, py / 2), (-px / 2, -py / 2), (0, -py / 2), (px / 2, -py / 2)])        # one corner for each of the hole's six
    order = np.argsort(np.arctan2(square[:, 1], square[:, 0]) % (2 * math.pi))
    square = square[order]
    ring = ring[np.argsort(np.arctan2(ring[:, 1], ring[:, 0]) % (2 * math.pi))]
    cell_v = np.concatenate([np.c_[square, np.zeros(k)], np.c_[ring, np.zeros(k)], np.c_[ring, np.zeros(k)], np.c_[ring * .90, np.full(k, -deep)]])
    q = np.arange(k)
    w = (q + 1) % k
    top = np.concatenate([np.c_[q, w, k + w], np.c_[q, k + w, k + q]])
    wall = np.concatenate([np.c_[2 * k + q, 2 * k + w, 3 * k + w], np.c_[2 * k + q, 3 * k + w, 3 * k + q]])
    cell_t = np.concatenate([top, wall])
    down = np.c_[-ring / r * .97, np.full(k, .24)]
    cell_n = np.concatenate([np.tile(UP, (2 * k, 1)), down, down])
    c = np.array([(-(i + .5) * px, y0 + (j + .5) * py, 0.0) for i in range(n) for j in range(rows)])
    m = len(cell_v)
    V = (cell_v[None] + c[:, None]).reshape(-1, 3)
    T = (cell_t[None] + m * np.arange(len(c))[:, None, None]).reshape(-1, 3)
    return Part(name, mat, V, T, np.tile(cell_n, (len(c), 1)))


def spots(name, mat, length, y0, y1, pitch, rows, r, z=.0012) -> Part:
    """The same holes from further off: a dark square each."""
    n = max(1, round(length / pitch))
    px, py = length / n, (y1 - y0) / rows
    c = np.array([(-(i + .5) * px, y0 + (j + .5) * py, z) for i in range(n) for j in range(rows)])
    q = np.array([(r, r, 0), (-r, r, 0), (-r, -r, 0), (r, -r, 0)]) * .88
    V = (q[None] + c[:, None]).reshape(-1, 3)
    T = (np.array([(0, 1, 2), (0, 2, 3)])[None] + 4 * np.arange(len(c))[:, None, None]).reshape(-1, 3)
    return Part(name, mat, V, T, np.tile(UP, (len(V), 1)))


def _streak(name, mat, x, y, length, width, z=.0009) -> Part:
    """A mark a tyre left: a thin streak that runs out at both ends."""
    u = np.array([(-.5, 0), (-.28, -.42), (.10, -.5), (.34, -.30), (.5, .08), (.30, .40), (-.06, .5), (-.34, .34)])
    V = np.c_[x + u[:, 0] * length, y + u[:, 1] * width, np.full(len(u), z)]
    return Part(name, mat, V, np.array([(0, k, k + 1) for k in range(1, len(u) - 1)]), np.tile(UP, (len(u), 1)))


@lru_cache(8)
def _vehicle(design, level):
    d = spec.design(design)
    m = d.make(spec.new(d.kind, design=design), level)
    points = np.concatenate([p.V for p in m.parts])
    return m, points.min(axis=0), points.max(axis=0)


def aboard(c, level, cover, paint):
    """Put the library vehicle on the planner's axle centres, with no live lights or joints of its own."""
    design = "van_city" if c.id == "van" else "car_" + c.id
    if cover or spec.design(design) is None:
        # Keep the transport cover on classes whose body has not landed yet.
        wrapped = stand_ins.car(c, level, True, paint)
        if not cover:
            for p in wrapped:
                if p.name == "CAR BODY":
                    p.mat = paint
        return wrapped
    m, lo, hi = _vehicle(design, "near" if level in ("close", "full") else "light")
    front, rear = m.axles[:2]
    stations = [lo[0], rear.x, front.x, hi[0]]
    targets = [c.axle - c.length, -c.base, 0., c.axle]
    scale = np.array([c.base / (front.x - rear.x), c.width / (hi[1] - lo[1]), c.height / (hi[2] - lo[2])])
    out = []
    for q in m.parts:
        p = q.moved(name="CAR " + q.name, node="body")
        axle = next((a for a in (front, rear) if q.node in a.wheels.values()), None)
        if axle:
            y = np.sign(q.V[:, 1].mean())
            r = c.tyre / axle.r
            p.V = (q.V - (axle.x, y * axle.y, lo[2])) * r + (0 if axle is front else -c.base, y * stand_ins.track(c), 0.)
        else:
            p.V = (q.V - (0., 0., lo[2])) * scale
            p.V[:, 0] = np.interp(q.V[:, 0], stations, targets)
            p.N = q.N / scale
            p.N /= np.maximum(1e-12, np.linalg.norm(p.N, axis=1, keepdims=True))
        if p.mat == "body":
            p.mat = paint
        p.lamp, p.zone, p.spin_axis = "", 0, ()
        out.append(p)
    return out


class Works:
    def __init__(self, b, load: Load, frame: float, flat=0.0, down=0.0, raised=0.0, out=False, metal=METAL, empty=False, style="arm"):
        """``flat`` 1 = the pieces lie flat in the upper deck, ``down`` 1 = its rear end is down, ``raised`` = lifted by so much, ``out`` = the ramps are;
        ``empty`` = no car stands on them: lying flat they need not slide apart."""
        self.empty, self.style = empty, style
        self.b, self.load, self.frame, self.rig = b, load, frame, rig(load)
        self.share, self.down, self.raised, self.out_, self.metal, self.under = 1.0 - flat, down, raised, out, metal, .5
        self.c, self.L = load.carrier, load.carrier.length

    def p(self, d, y, z):
        return d, y, z - self.frame

    # ------------------------------------------------------------------ where the upper deck is now
    @property
    def pitch(self) -> float:
        return self.rig.pitch + (self.rig.down - self.rig.pitch) * self.down

    def on_beam(self, d, h=0.0) -> tuple:
        """(d, z) now of a point of the side beams that is at ``d`` on the road, ``h`` above the line the tracks lie in."""
        r = self.rig
        t0, t1 = math.radians(r.pitch), math.radians(self.pitch)
        s = (d - r.a[0]) / math.cos(t0)
        return r.a[0] + s * math.cos(t1) + h * math.sin(t1), r.a[1] + self.raised - s * math.sin(t1) + h * math.cos(t1)

    def lying(self) -> list:
        """[(from, to)] of the pieces when they lie flat in the beams, metres back as on the road; with no car on them they need not slide apart."""
        r = self.rig
        if not self.empty:
            return [(f - h, f + h) for f, h in zip(r.flat, r.halves)]
        out = []
        for p, h in zip(self.load.pans, r.halves):
            m, h = (p.d0 + p.d1) / 2, h / math.cos(math.radians(p.pitch))
            m = max(m, out[-1][1] + h + .03) if out else m
            out.append((m - h, m + h))
        return out

    def pan(self, k) -> tuple:
        if self.empty:
            a, e = self.lying()[k]
            return (*self.on_beam((a + e) / 2), self.pitch)
        d, z, q = self.rig.pan(k, self.share, self.down)
        return d, z + self.raised, q

    # ------------------------------------------------------------------ one pair of wheel tracks
    def tracks(self, name, length, at, pitch, bearers=.62, wheels=(), edge=True, y1=Y1, first=.05):
        """Two tracks ``length`` long, their upper face's front end at ``at`` = (d, z); ``wheels`` = where tyres stand, metres back: rubber and bright metal there."""
        b = self.b
        R, n0 = tilt(pitch), len(b.out)
        W = y1 - Y0
        if b.close:
            b.pair([punched(name, self.metal, length, Y0 + .012, y1 - .012)])
        else:
            b.pair([rbox(name, self.metal, (length, W - .02, .012), (-length / 2, (Y0 + y1) / 2, -.006), 0, 0)])
            if b.near:
                b.pair([spots(name + " HOLE", "dark", length, Y0 + .012, y1 - .012, .29, 2, .042)])
        if edge and b.near:
            lip = [(0, .035), (.006, .035), (.012, .002), (.012, -.052), (.040, -.052), (.040, -.058), (.006, -.058), (.006, -.003), (0, .002)]
            for y, s in ((Y0, 1), (y1, -1)):
                if b.close:
                    b.pair([bar(name + " EDGE", self.metal, [(0, y, 0), (-length, y, 0)], [(s * q, h) for q, h in lip], UP)])
                else:
                    b.pair([rbox(name + " EDGE", self.metal, (length, .012, .090), (-length / 2, y + s * .006, -.012), 0, 0)])
        elif not b.near:
            pass
        for q in np.linspace(min(first, length / 2), length - .05, max(2, round(length / bearers) + 1)) if b.near else ():
            if b.close:
                b.add(rbox(name + " CROSS", self.metal, (.05, 2 * y1 - .03, .042), (-q, 0, -.034), 0, 0))
            else:
                b.add(rbox(name + " CROSS", self.metal, (.05, 2 * y1 - .03, .042), (-q, 0, -.034), 0, 0))
        if b.close:                                                        # tyres have stood and turned there
            for q in wheels:
                m = (Y0 + y1) / 2 + .02
                for y, w, l_, k in ((m - .13, .020, .46, .02), (m - .07, .014, .30, -.05), (m + .015, .018, .38, .04), (m + .095, .022, .50, -.01), (m + .135, .010, .24, .07)):
                    b.pair([_streak("TYRE MARK", "castiron", -q + k, y, l_, w)])
        t = (-at[0], 0.0, at[1] - self.frame)
        b.out[n0:] = [s.moved(R, t) for s in b.out[n0:]]

    # ------------------------------------------------------------------ the lower deck
    def lower(self):
        b, F, L = self.b, self.load.floor, self.L
        wheels = [s for s in self.load.lower]
        for k, (a, e) in enumerate(zip(F, F[1:])):
            n = math.hypot(e[0] - a[0], e[1] - a[1])
            if n < .02:
                continue
            pitch = math.degrees(math.atan2(a[1] - e[1], e[0] - a[0]))
            at = [d - a[0] for s in wheels for d, _z in s.wheels() if a[0] <= d <= e[0]]
            self.tracks("LOWER TRACK", n, a, pitch, wheels=at, first=.05 if k else .36)        # (the engine reaches under its front end)
        X, Z = np.array(F).T
        top = lambda d: float(np.interp(d, X, Z))                          # noqa: E731
        tail = self.c.tail()
        # the sills: over the wheels no more than a rail, behind them deep
        ds = sorted({.06, *(q[0] for q in F), tail, min(tail + .35, L - .2), L - .02})
        under = lambda d: min(top(d) - .075, self.frame + .002) if d <= tail + .01 else max(top(d) - .19, .40) if d >= min(tail + .35, L - .2) - .01 else self.frame - .05        # noqa: E731
        o = [(d, top(d) + .045 - self.frame) for d in ds] + [(d, under(d) - self.frame) for d in ds[::-1]]
        y0, y1 = 1.175, 1.250
        holes = []
        if b.close:
            for d in np.arange(.55, L - .25, .31):
                z = top(d) + .010 - self.frame
                if all(abs(d - q) > .06 for q in ds):
                    holes.append(rounded([(d - .045, z - .020), (d + .045, z - .020), (d + .045, z + .015), (d - .045, z + .015)], .016, 2))
        b.sheet("LOWER SILL", self.metal, o, "side", y1 - .012, y1, 0, both=True, holes=holes)
        if b.near:
            free = []                                                      # the lifting arms go down through it
            if self.rig:
                f = self.rig.foot[0]
                free = [(f - (.62 if self.down else .17), f + .17)]
                g = f + (.95 if f + 1.15 < L else -.95)
                free += [(g - (.62 if self.down else .17), g + .17)] if self.style == "scissor" else []
            for h, z0 in ((.0, .045),):
                qs = sorted({*ds, *(min(max(q, ds[0]), ds[-1]) for e in free for q in e)})
                for d0, d1 in zip(qs, qs[1:]):
                    if any(a - .001 <= d0 and d1 <= e + .001 for a, e in free) or d1 - d0 < .005:
                        continue
                    b.beam("SILL FLANGE", self.metal, self.p(d0, (y0 + y1) / 2, top(d0) + z0 - .005), self.p(d1, (y0 + y1) / 2, top(d1) + z0 - .005), y1 - y0, .010, 0, both=True)
            for d in np.arange(.35, L - .15, .92):
                z = top(d) - .075
                if all(abs(d - q) > r + .05 for q, r in self.c.wheels) or z - .035 > max(2 * r for _q, r in self.c.wheels) + .02:
                    b.box("DECK BEARER", "chassis", (d - .03, d + .03), (-y1 + .014, y1 - .014), (z - .010 - self.frame, z + .012 - self.frame), 0)
        # the frame that carries the rear by itself
        e = max(top(L - .05) - .075, .30)
        for s in (1, -1) if b.near else ():
            pts = [(tail - .35, top(tail - .35) - .10), (tail + .20, min(top(tail + .2) - .115, self.frame - .10)), (L - .10, e - .055)]
            for a, q in zip(pts, pts[1:]):
                b.beam("REAR RAIL", "chassis", self.p(a[0], s * .475, a[1]), self.p(q[0], s * .475, q[1]), .06, .13, .006)
        b.box("REAR CROSS BEAM", self.metal, (L - .14, L - .03), (-y1 + .013, y1 - .013), (e - .13 - self.frame, e - .005 - self.frame), .012)
        b.pipe("RAMP TUBE", "steel", [self.p(L + .015, -1.12, top(L) - .055), self.p(L + .015, 1.12, top(L) - .055)], .030, 14)
        if b.near:
            for y in (-1.10, -.42, .42, 1.10):
                b.box("RAMP TUBE LUG", self.metal, (L - .06, L + .05), (y - .008, y + .008), (top(L) - .095 - self.frame, top(L) - .015 - self.frame), .004)
        self.under = e

    def ladder(self, d, z0, z1, side=1):
        """Built into the front post: a second thin tube behind it and rungs between."""
        b, y = self.b, side * (sum(ARM) / 2 + .01)
        b.pipe("LADDER", self.metal, [self.p(d + .34, y, z0), self.p(d + .34, y, z1)], .017, 10)
        for z in np.arange(z0 + .14, z1 - .05, .27) if b.near else ():
            b.pipe("LADDER RUNG", self.metal, [self.p(d + .05, y, z), self.p(d + .34, y, z)], .013, 8)
        if b.near:
            b.pipe("LADDER", self.metal, [self.p(d + .34, y, z1), self.p(d + .05, y, z1)], .017, 8)

    # ------------------------------------------------------------------ the front posts
    def posts(self, top=None):
        """Square tubes with a slot; the spindle in it carries the sleeve the upper deck hangs on."""
        b, r = self.b, self.rig
        d, z0 = r.a[0], self.load.floor[0][1] - .06
        top = top or self.top_of_posts()
        self.post_top = top
        y0, y1 = 1.148, 1.244
        w = .15
        if b.near:
            t = .010
            sec = [(-w / 2, y0), (w / 2, y0), (w / 2, y1), (.024, y1), (.024, y1 - t), (w / 2 - t, y1 - t), (w / 2 - t, y0 + t), (-w / 2 + t, y0 + t), (-w / 2 + t, y1 - t), (-.024, y1 - t), (-.024, y1), (-w / 2, y1)]
            b.sheet("FRONT POST", self.metal, [(d + a, q) for a, q in sec], "top", z0 - self.frame, top - self.frame, 0, both=True)
            b.lathe("SPINDLE", "steel", [(0, z0 + .12 - self.frame), (.018, z0 + .12 - self.frame), (.018, top - .03 - self.frame), (0, top - .03 - self.frame)], (d, (y0 + y1) / 2, 0), "z", 8, both=True)
            if b.close:                                                    # its thread, greased
                z = np.arange(z0 + .16, top - .06, .085)
                ring = [revolve("SPINDLE THREAD", "steel", [(.018, -.012), (.0245, 0), (.018, .012)], 6, "z").moved(t=(-d, (y0 + y1) / 2, q - self.frame)) for q in z]
                b.pair(ring)
        else:
            b.box("FRONT POST", self.metal, (d - w / 2, d + w / 2), (y0, y1), (z0 - self.frame, top - self.frame), 0, both=True)
        b.box("POST CAP", "black", (d - w / 2 - .006, d + w / 2 + .006), (y0 - .006, y1 + .006), (top - self.frame, top + .022 - self.frame), .008, both=True)
        b.sheet("POST FOOT", self.metal, rounded([(d - .24, z0 - .02 - self.frame), (d + .30, z0 - .02 - self.frame), (d + .30, z0 + .06 - self.frame), (d + .07, z0 + .42 - self.frame), (d - .07, z0 + .42 - self.frame), (d - .24, z0 + .06 - self.frame)], .02, 2), "side", y0 - .010, y0, both=True)
        z = r.a[1] + self.raised - .10
        for q in (z - .13, z + .13) if b.near else (z,):
            b.box("POST SLEEVE", self.metal, (d - w / 2 - .012, d + w / 2 + .012), (y0 - .012, y1 + .012), (q - .045 - self.frame, q + .045 - self.frame), .006, both=True)
        b.box("POST SLEEVE PLATE", self.metal, (d - w / 2 - .014, d + w / 2 + .014), (y0 - .024, y0 - .010), (z - .17 - self.frame, z + .17 - self.frame), .004, both=True)
        self.pin((d, z), BEAM[0] - .01, y0, .035)

    def pin(self, at, y0, y1, r=.030):
        """A hinge pin with its cap and grease nipple."""
        b = self.b
        z = at[1] - self.frame
        b.pipe("HINGE PIN", "steel", [(at[0], y0, z), (at[0], y1, z)], r, 14, both=True)
        if b.near:
            b.lathe("PIN CAP", self.metal, [(0, .0), (r * 1.55, .0), (r * 1.55, .012), (r * 1.2, .018), (0, .018)], (at[0], y1, z), "y", 14, both=True)
        if b.close:
            b.lathe("GREASE NIPPLE", "steel", [(0, .018), (.007, .018), (.007, .030), (.004, .036), (0, .036)], (at[0], y1, z), "y", 6, both=True)

    # ------------------------------------------------------------------ the upper deck
    def upper(self, ropes=True):
        b, r, load = self.b, self.rig, self.load
        y0, y1 = BEAM
        h0, h1 = -.185, -.035
        # side beams from the posts to the rear, a piece that slides out of them behind
        a, e = self.on_beam(r.a[0] - .16, (h0 + h1) / 2), self.on_beam(r.end, (h0 + h1) / 2)
        n = math.hypot(e[0] - a[0], e[1] - a[1])
        R, t = tilt(self.pitch), (-a[0], 0, a[1] - self.frame)
        holes = []
        if b.close:
            holes = [rounded([(q - .035, -.018), (q + .035, -.018), (q + .035, .018), (q - .035, .018)], .017, 2) for q in np.arange(.55, n - .1, .26)]
        n0 = len(b.out)
        c = (h1 - h0) / 2
        b.sheet("UPPER BEAM", self.metal, [(0, -c), (n, -c), (n, c), (0, c)], "side", y1 - .008, y1, 0, both=True, holes=holes)
        if b.near:
            for s in (1, -1):
                b.box("UPPER BEAM FLANGE", self.metal, (0, n), (y0, y1), (s * c - .005, s * c + .005), 0, both=True)
        else:
            b.box("UPPER BEAM", self.metal, (0, n), (y0, y1 - .01), (-c, c), 0, both=True)
        b.out[n0:] = [s.moved(R, t) for s in b.out[n0:]]
        for q, h in self.cross() if b.near else ():                                          # cross tubes that keep the two apart
            m = self.on_beam(q, h)
            b.pipe("UPPER CROSS TUBE", self.metal, [self.p(m[0], -y1 + .01, m[1]), self.p(m[0], y1 - .01, m[1])], .034, 12)
        for k in range(len(load.pans)):
            self.tray(k)
        if self.down > .5:
            self.pulled_out()
        if ropes:
            self.ropes()

    def pulled_out(self):
        """For loading: plates slid out of the pieces close the gaps from one to the next and reach as far as the ramps."""
        b, r = self.b, self.rig
        k = math.cos(math.radians(r.pitch))
        ends = self.lying()
        for (_a, a), (e, _e) in zip(ends, [*ends[1:], (r.last, 0)]):
            if e - a < .05:
                continue
            p = self.on_beam(a - .25, -.016)
            n = (e - a + .30) / k if e != r.last else (e - a + .25) / k
            self.tracks("PULL-OUT TRACK", n, p, self.pitch, edge=False, y1=Y1 - .02)
        if r.last > r.end + .05:
            p, q = self.on_beam(r.end - .30, -.11), self.on_beam(r.last, -.11)
            b.beam("PULL-OUT BAR", "alu", self.p(p[0], (BEAM[0] + BEAM[1]) / 2 - .010, p[1]), self.p(q[0], (BEAM[0] + BEAM[1]) / 2 - .010, q[1]), .030, .100, .004, both=True)

    def cross(self) -> list:
        """[(d, height)] of the tubes between the two side beams: near the posts, the arms and the end, where they pass under the pieces and over the cars."""
        r, load, out = self.rig, self.load, []
        roofs = [(s.d + k0 * STEP, top + s.z) for s in load.lower for (k0, _n), top, _low in (outline(s.car, s.way, s.pitch),)]
        still, low = Works(None, load, self.frame), Works(None, load, self.frame, flat=1.0, down=1.0)
        X, Z = np.array(load.floor).T
        for want in (r.a[0] + .02, r.b[0], r.end - .06):
            best = None
            for off in sorted(np.arange(-.70, .71, .07), key=abs):
                d = want + off
                if not r.a[0] <= d <= r.end - .04 or any(abs(d - q) < .5 for q, _h in out):
                    continue
                under = [p.z(q) for p in load.pans for q in (d - .05, d + .05) if p.d0 - .04 < q < p.d1 + .04]
                over = [float(z.max()) for d0, t in roofs for z in (t[(np.abs(d0 + np.arange(len(t)) * STEP - d) < .09)],) if len(z)]
                for h in (-.17, -.12, -.10, -.075, -.22, -.03):
                    z, (dl, zl) = still.on_beam(d, h)[1], low.on_beam(d, h)
                    if zl - .036 > np.interp(dl, X, Z) + .012 and (not under or z + .036 < min(under) - .07) and (not over or z - .036 > max(over) + .02):
                        best = (d, h)
                        break
                if best:
                    break
            if best:
                out.append(best)
        return out

    def tray(self, k):
        """One piece of the deck under one car: its tracks in a frame of its own, hung in the side beams – level with them, or lifted at its ends by rams."""
        b, r, load = self.b, self.rig, self.load
        d, z, pitch = self.pan(k)
        h = r.halves[k]
        n = 2 * h / max(.2, math.cos(math.radians(load.pans[k].pitch)))
        c, s = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        at = lambda u, up=0.0: (d + u * c + up * s, z - u * s + up * c)    # noqa: E731    (u metres back from its middle)
        stand = load.upper[k]
        self.tracks("DECK TRACK", n, at(-n / 2), pitch, wheels=[n / 2 - stand.half, n / 2 + stand.half])
        a, e = at(-n / 2, -.035), at(n / 2, -.035)
        if b.near:
            b.beam("TRAY EDGE", self.metal, self.p(a[0], Y1 + .018, a[1]), self.p(e[0], Y1 + .018, e[1]), .034, .085, .004, both=True)
        if b.close:                                                        # eyes for the straps
            for u in np.arange(-n / 2 + .20, n / 2 - .1, .55):
                m = at(u, .002)
                b.lathe("LASHING EYE", "steel", [(.014, -.004), (.024, -.004), (.024, .004), (.014, .004)], (m[0], Y1 + .040, m[1] - self.frame), "y", 5, both=True)
        # how it is held: at each end, down (or up) to the side beams
        y = BEAM[1] - .035
        for u in (-n / 2 + .10, n / 2 - .10):
            p = at(u, -.06)
            if p[0] < r.a[0] - .10:
                self.stay(at(u, -.03), k)
                continue
            q = self.on_beam(self.back_to_road(p[0]), -.10)
            if p[0] > self.on_beam(r.end)[0]:                              # beyond the beams: it slid out of them
                continue
            gap = p[1] - q[1]
            if abs(gap) < .17:
                b.box("TRAY BRACKET", self.metal, (p[0] - .05, p[0] + .05), (Y1 + .02, BEAM[1] + .008), (min(p[1], q[1]) - .02 - self.frame, max(p[1], q[1]) + .03 - self.frame), .004, both=True)
                if b.near:
                    b.pipe("TRAY PIN", "steel", [self.p(p[0], Y1 + .02, p[1]), self.p(p[0], BEAM[1] + .030, p[1])], .018, 10, both=True)
            else:
                f = 1 if gap > 0 else -1
                foot = (q[0] + (.10 if u > 0 else -.10) * -1, q[1] - .02 * f)
                b.ram(self.p(foot[0], y, foot[1]), self.p(p[0], y, p[1]), .026, .5, "black", both=True)
                b.beam("TRAY GUIDE", self.metal, self.p(p[0] - .10 * np.sign(u), BEAM[1] - .02, p[1]), self.p(p[0] - .10 * np.sign(u), BEAM[1] - .02, q[1] - .05 * f), .014, .06, 0, both=True)
        if e[0] > self.on_beam(r.end)[0] + .05 and self.down < .5:                            # the last one is pulled out: its bars run on in the beams
            m = at(min(n / 2 - .02, n / 2), -.075)
            i = at(max(-n / 2 + .1, -(d - r.end) / c - .1), -.075)
            b.beam("PULL-OUT BAR", "alu", self.p(i[0], (BEAM[0] + BEAM[1]) / 2 - .012, i[1]), self.p(m[0], (BEAM[0] + BEAM[1]) / 2 - .012, m[1]), .030, .060, .004, both=True)

    def back_to_road(self, d) -> float:
        """Where on the beams (as on the road) the point lies that is now at ``d``."""
        r = self.rig
        return r.a[0] + (d - r.a[0]) * math.cos(math.radians(r.pitch)) / math.cos(math.radians(self.pitch))

    def stay(self, at, k):
        """The piece over the cab hangs on a rod from the post's top and stands on an arm from the post."""
        b, r = self.b, self.rig
        y = sum(ARM) / 2 + .005
        top = (r.a[0], self.post_top - .06)
        if not b.near:
            return
        b.pipe("DECK STAY", "steel", [self.p(at[0], y, at[1]), self.p(*((top[0], y, top[1])))], .013, 8, both=True)
        if b.near:
            for q in (at, top):
                b.box("STAY EYE", self.metal, (q[0] - .03, q[0] + .03), (y - .012, y + .012), (q[1] - .03 - self.frame, q[1] + .03 - self.frame), .006, both=True)
        b.box("STAY BRACKET", self.metal, (at[0] - .05, at[0] + .05), (Y1 + .02, y + .014), (at[1] - .05 - self.frame, at[1] + .01 - self.frame), .004, both=True)
        # the arm below: from the sleeve to the tray, over the cab's edge
        d, z, pitch = self.pan(k)
        q = r.a[0] - .55
        zq = z + (d - q) * math.tan(math.radians(pitch)) - .06
        b.beam("DECK ARM", self.metal, self.p(r.a[0], BEAM[1] - .02, r.a[1] + self.raised - .20), self.p(q, BEAM[1] - .02, zq), .03, .07, .004, both=True)

    def top_of_posts(self) -> float:
        return min(self.c.top - .10, max(self.rig.a[1] + .85, 3.30))

    def rope_tops(self, high=.92) -> list:
        """[(d, top, foot)] of the thin posts along the upper deck."""
        r, out = self.rig, []
        for d in np.linspace(r.a[0] + .55, r.end - .08, max(3, round((r.end - r.a[0] - .3) / 1.15))):
            a = self.on_beam(d, -.05)
            out.append((a[0], min(a[1] + high, self.c.top - .03), a[1]))
        return out

    def ropes(self, high=.92):
        """Thin posts and two wire ropes along both sides of the upper deck."""
        b = self.b
        y = BEAM[1] + .012
        tops = self.rope_tops(high)
        for a in [(d, lo, t) for d, t, lo in tops] if b.near else ():
            t = a[2]
            b.pipe("ROPE POST", self.metal, [self.p(a[0], y, a[1]), self.p(a[0], y, t)], .0125, 5, both=True)
            if b.near:
                b.box("ROPE POST SOCKET", self.metal, (a[0] - .022, a[0] + .022), (y - .02, y + .02), (a[1] - .06 - self.frame, a[1] + .05 - self.frame), 0, both=True)
        for share in (1.0, .52) if b.close else (1.0,) if b.near else ():
            line = [self.p(a, y, lo + (t - lo) * share - .012) for a, t, lo in tops]
            b.pipe("WIRE ROPE", "steel", line, .005 if b.near else .008, 5, both=True)

    # ------------------------------------------------------------------ what lifts its rear end
    def arms(self, style="arm"):
        b, r = self.b, self.rig
        y = sum(ARM) / 2
        f = r.foot
        R = math.hypot(r.b[0] - f[0], r.b[1] - .11 - f[1])
        # the arm's top runs along the beam when that comes down: where is it now?
        best = min(np.linspace(r.a[0] + .4, r.end - .05, 240), key=lambda d: abs(math.hypot(self.on_beam(d, -.11)[0] - f[0], self.on_beam(d, -.11)[1] - f[1]) - R) + (0 if self.on_beam(d)[0] <= f[0] + .02 or not self.down else 9))
        t = self.on_beam(best if self.down or self.raised else r.b[0], -.11)
        b.pipe("ARM CROSS TUBE", self.metal, [self.p(f[0], -1.17, f[1]), self.p(f[0], 1.17, f[1])], .050, 16)
        b.sheet("ARM FOOT", self.metal, rounded([(f[0] - .20, f[1] + .16 - self.frame), (f[0] + .20, f[1] + .16 - self.frame), (f[0] + .09, f[1] - .09 - self.frame), (f[0] - .09, f[1] - .09 - self.frame)], .03, 3), "side", ARM[0] - .016, ARM[0] - .004, both=True)
        if style == "scissor":
            g = (f[0] + .95 if f[0] + 1.15 < self.L else f[0] - .95, f[1] + .03)
            dirs = 1 if g[0] > f[0] else -1
            q = self.on_beam(r.b[0] + dirs * .85 if not self.down else best + dirs * .85, -.11)
            self.arm(f, q, y - .016, .13)
            self.arm(g, t, y + .020, .13)
            m = ((f[0] + q[0]) / 2, (f[1] + q[1]) / 2)
            self.pin(m, ARM[0] - .01, ARM[1] + .010, .032)
            b.pipe("ARM CROSS TUBE", self.metal, [self.p(g[0], -1.17, g[1]), self.p(g[0], 1.17, g[1])], .040, 14)
            for p in (f, g, q, t):
                self.pin(p, BEAM[0], ARM[1] + .008, .028)
            lo = (g[0] - dirs * .30, g[1] + .02)
            b.ram(self.p(lo[0], y - .055, lo[1]), self.p(f[0] + (q[0] - f[0]) * .66, y - .055, f[1] + (q[1] - f[1]) * .66), .036, .48, "black", both=True)
            return
        self.arm(f, t, y, .20)
        self.pin(f, 1.12, ARM[1] + .010, .036)
        self.pin(t, BEAM[0], ARM[1] + .010, .032)
        k = (f[0] - 1.05, max(f[1] + .16, self.frame + .02))               # the ram: from the sill to the arm's upper third
        m = (f[0] + (t[0] - f[0]) * .68, f[1] + (t[1] - f[1]) * .68)
        y2 = ARM[0] - .028
        b.ram(self.p(k[0], y2, k[1] + .10), self.p(m[0], y2, m[1]), .040, .46, "black", both=True)
        b.box("RAM BRACKET", self.metal, (k[0] - .07, k[0] + .07), (y2 - .035, y2 + .035), (k[1] - .02 - self.frame, k[1] + .09 - self.frame), .006, both=True)
        if b.close:
            for s in (.30, .36):                                           # its hoses along the arm
                b.hose([self.p(k[0] + .10, y2, k[1] + .16), self.p(k[0] + .32, y2 + .01, k[1] + .02), self.p(f[0] - .10, y + .02, f[1] + .10 + s * .1), self.p(f[0] - .13, y + .02, f[1] + .55)], .008, "rubber", 6, both=True, k=4)

    def arm(self, p, q, y, w):
        """A flat box arm, wider in its middle, with an eye at each end."""
        b = self.b
        a, e = np.array(p, float), np.array(q, float)
        n = np.linalg.norm(e - a)
        u = (e - a) / n
        v = np.array([-u[1], u[0]])
        side = [(0, .055), (n * .5, w / 2), (n, -.05), (n * .5, -w / 2)] if not b.near else [(0, .070), (n * .18, w / 2), (n * .70, w / 2 * .85), (n, .058), (n, -.058), (n * .70, -w / 2 * .85), (n * .18, -w / 2), (0, -.070)]
        o = [tuple(a + u * s + v * h - (0, self.frame)) for s, h in side]
        b.sheet("LIFTING ARM", self.metal, o, "side", y - .022, y + .022, .004, both=True)
        if b.near:
            for c in (a, e):
                b.lathe("ARM EYE", self.metal, [(0, -.028), (.078, -.028), (.078, .028), (0, .028)], (c[0], y, c[1] - self.frame), "y", 16, both=True)

    # ------------------------------------------------------------------ ramps
    def lip(self, both_decks=True) -> tuple:
        """Where the ramps begin when they are out: at the upper deck's end while that is down, else at the lower one's."""
        r = self.rig
        if r is None or self.down < .5 or not both_decks:
            return self.L, self.load.floor[-1][1]
        t = math.radians(self.pitch)
        s = (r.last - r.a[0]) / math.cos(math.radians(r.pitch))
        return r.a[0] + s * math.cos(t), r.a[1] - s * math.sin(t)

    def ramp_end(self) -> float:
        return self.foot_of(self.lip())

    def foot_of(self, lip) -> float:
        return ramp_foot(*lip, self.rig.down if self.rig and lip[0] > self.L else tail_slope(self.load))

    def ramps(self, both_decks=True):
        """Two ramps of two pieces that slide in each other: under the lower deck's rear, or out to the road."""
        b, L = self.b, self.L
        z = self.load.floor[-1][1]
        if not self.out_:
            n = min(RAMP[1] / 3 + .10, L - .22 - max([d + r for d, r in self.c.wheels if d < L], default=0.0))
            if n < .5 or not b.near:
                return
            q = self.load.floor[-2]
            slope = (q[1] - z) / max(.3, L - q[0]) if L - q[0] > n * .6 else 0.0
            for off in (0, .055) if b.near else (0,):
                b.beam("RAMP, STOWED", "alu", self.p(L - .16 - n, (Y0 + Y1) / 2, z - .115 - off * .6 + slope * n), self.p(L - .10, (Y0 + Y1) / 2, z - .115 - off * .6), .44 - off, .042, .004, both=True)
            if b.near:
                b.pipe("RAMP GRIP", "black", [(L + .005, .66, z - .125 - self.frame), (L + .045, .68, z - .125 - self.frame), (L + .045, .78, z - .125 - self.frame), (L + .005, .80, z - .125 - self.frame)], .008, 6, both=True)
            return
        lip = self.lip(both_decks)
        far = self.foot_of(lip)
        n = math.hypot(far - lip[0], lip[1])
        u = np.array([(far - lip[0]) / n, -lip[1] / n])
        m = 2 if n < 4.6 else 3                                            # pieces that slide out of each other
        one = n / m + .12 * (m - 1) / m
        road = lambda d, z: (d, max(z, .004) - self.frame)                 # noqa: E731    (their ends are cut off to the road)
        for i in range(m):
            a0, w, up = i * (one - .12), .56 - .075 * i, -.026 * i
            a1, y = min(a0 + one, n), (Y0 + Y1) / 2
            q = [np.array(lip) + u * t for t in (a0, a1)]
            hi, lo = -.003 + up, -.088 + up
            cut = [q[1][0] - max(0.0, .004 - q[1][1] - h) / max(-u[1], .02) for h in (hi, lo)]        # where their upper and lower edge come to the road
            o = [(q[0][0], q[0][1] + hi), (cut[0], np.interp(cut[0], (q[0][0], q[1][0]), (q[0][1], q[1][1])) + hi), (cut[1], np.interp(cut[1], (q[0][0], q[1][0]), (q[0][1], q[1][1])) + lo), (q[0][0], q[0][1] + lo)]
            for s in (-1, 1):
                b.sheet("RAMP SIDE", "alu", [road(*e) for e in o], "side", y + s * w / 2 - .0175, y + s * w / 2 + .0175, .004, both=True)
            k = max(3, round(one / (.105 if b.close else .21 if b.near else 1.0)))
            for t in np.linspace(.03, .985, k):
                c = q[0] + (q[1] - q[0]) * t + (0, hi - .012)
                if c[1] > .016:
                    b.beam("RAMP RUNG", "alu", self.p(c[0], y - w / 2, c[1]), self.p(c[0], y + w / 2, c[1]), .045, .022, 0, both=True)
        for s in (-1, 1) if b.near else ():
            b.box("RAMP HOOK", "steel", (lip[0] - .03, lip[0] + .06), ((Y0 + Y1) / 2 + s * .24 - .02, (Y0 + Y1) / 2 + s * .24 + .02), (lip[1] - .10 - self.frame, lip[1] - .004 - self.frame), .008, both=True)
        k, t = -u[1] / u[0], .034 + .026 * (m - 1)                              # its slope; how thick the last piece is where the shoe takes over
        e = t / k + .06
        b.sheet("RAMP SHOE", "black", [(far - e, e * k - .010 - self.frame), (far, .006 - self.frame), (far, .001 - self.frame), (far - e, .001 - self.frame)], "side", Y0 + .08, Y1 - .08, 0, both=True)

    # ------------------------------------------------------------------ what holds a car
    def car(self, k, cover, paint, bare=False):
        """The car in place ``k`` with its chocks and wheel straps."""
        stand = self.load.stands[k]
        M = self.car_matrix(k)
        b = self.b
        if not bare:
            b.add(*[p.moved(M[:3, :3], M[:3, 3]) for p in aboard(stand.car, b.v.level, cover, paint)])
        if not b.near:
            return
        c = stand.car
        y = stand_ins.track(c)
        n0 = len(b.out)
        for x, e in ((0.0, -1), (-c.base, 1)):                              # a chock inside every wheel: it can roll neither way
            self.chock(x + e * (c.tyre * .62 + .10), y, e, c.tyre)
            if b.close:
                self.strap(x, y, c.tyre, e)
        b.out[n0:] = [q.moved(M[:3, :3], M[:3, 3]) for q in b.out[n0:]]

    def car_matrix(self, k) -> np.ndarray:
        """Where the vehicle in place ``k`` stands now, in the body's own coordinates (its zero: the front axle's middle on the ground)."""
        stand = self.load.stands[k]
        if stand.upper:
            d, z, q = self.pan(k)
            p = self.load.pans[k]
            u = stand.d - (p.d0 + p.d1) / 2
            stand = stand.__class__(stand.car, stand.place, d + u, z - u * math.tan(math.radians(q)), q, stand.way, True)
        return stand.matrix(self.frame)

    def chock(self, x, y, e, r):
        """A wedge with holes; ``e`` = which side of the wheel it stands on."""
        b = self.b
        o = [(0, .003), (-.14 * e, .003), (-.14 * e, .030), (-.02 * e, .135), (0, .135)]
        o = [(x + .07 * e + q, z) for q, z in o]
        o = o if e < 0 else o[::-1]
        b.pair([_wedge("WHEEL CHOCK", "yellow_hose", o, y - .085, y + .085)])
        if b.close:
            b.pair([rbox("CHOCK HOLE", "dark", (.022, .1712, .022), (x - .02 * e, y, .045), 0, 0)])

    def strap(self, x, y, r, e):
        """The band over the tyre, hooked to the deck on both sides of it, its ratchet beside the wheel; ``e`` = which side the chock is."""
        b = self.b
        def on(far):                                                       # where a line from the deck touches the tyre
            return math.atan2(.012 - r, far) + math.acos((r + .004) / math.hypot(far, r - .012))
        long_, short = r + .36, FOOT - .03                                 # inwards beyond the chock, outwards just before the track ends
        a = np.linspace(on(long_), math.pi - on(short), 15)
        P = [(x + e * long_, y, .012), *[(x + e * (r + .004) * math.cos(q), y, r + (r + .004) * math.sin(q)) for q in a], (x - e * short, y, .012)]
        b.pair([bar("WHEEL STRAP", "orange_plate", P, [(-.024, -.0015), (.024, -.0015), (.024, .0015), (-.024, .0015)], [0.0, 1.0, 0.0])])
        u = math.pi / 2 - on(long_)
        R, c = tilt(-e * math.degrees(u)), (x + e * (long_ - .12 * math.cos(u)), y, .012 + .12 * math.sin(u))
        b.pair([rbox("RATCHET", "steel", (.12, .060, .026), (0, 0, .004), 0, 0).moved(R, c), rbox("RATCHET LEVER", "black", (.09, .034, .012), (.01, 0, .024), 0, 0).moved(R, c),
                rbox("STRAP HOOK", "steel", (.05, .030, .008), (x + e * long_, y, .006), 0, 0), rbox("STRAP HOOK", "steel", (.05, .030, .008), (x - e * short, y, .006), 0, 0)])

    # ------------------------------------------------------------------ the rest of the machine
    def beside_the_arm(self) -> float:
        """Where the levers and the rack stand: ahead of where the lifting arms lie while the rear is down."""
        r = self.rig
        far = math.hypot(r.b[0] - r.foot[0], r.b[1] - .11 - r.foot[1])
        return max(1.15, min(r.foot[0] - max(far, 1.05) - .55, self.L - 1.0))

    def levers(self, d, side=1, n=8):
        """The hydraulics' box above the rear wheel: a row of levers, its lamp."""
        b = self.b
        y, z = side * 1.196, float(np.interp(d, *np.array(self.load.floor).T)) + .30 - self.frame
        b.box("LEVER BOX", self.metal, (d - .34, d + .34), (y - .035, y + .035), (z - .12, z + .12), .010)
        b.box("LEVER BOX FACE", "black", (d - .30, d + .30), (y + side * .030, y + side * .038), (z - .085, z + .075), .004)
        for q in np.linspace(-.25, .25, n) if b.near else ():
            b.pipe("LEVER", "steel", [(d + q, y + side * .036, z - .02), (d + q, y + side * .052, z + .055)], .005, 6)
            if b.close:
                b.lathe("LEVER KNOB", "red_hose" if abs(q) < .05 else "black", [(0, -.012), (.011, -.006), (.011, .006), (0, .012)], (d + q, y + side * .054, z + .062), "z", 8)
        for q in (-.28, .28):
            b.box("LEVER BOX FOOT", self.metal, (d + q - .02, d + q + .02), (y - .02, y + .02), (z - .30, z - .11), 0)
        if self.rig and self.rig.foot[0] - 1.05 > d + .40:                 # its hoses to the ram of the arm on this side
            q, y2 = self.rig.foot[0] - 1.05, side * (ARM[0] - .028)
            zq = max(self.rig.foot[1] + .16, self.frame + .02) + .10 - self.frame
            for k in range(3):
                b.hose([(d + .22 + .035 * k, y, z - .115), (d + .27 + .035 * k, y, z - .20), (d + .36, y + side * .012 * (k - 1), z - .232), ((d + q) / 2 + .15, y + side * .012 * (k - 1), z - .236), (q - .04, y2 + side * .012 * (k - 1), zq)], .0085, "rubber", 6, k=4)
        if b.near:
            b.box("LEVER LAMP", "black", (d - .06, d + .06), (y + side * .0, y + side * .055), (z + .125, z + .150), .006)
            b.box("LEVER LAMP", "lens_white", (d - .05, d + .05), (y + side * .010, y + side * .045), (z + .120, z + .126), 0)

    def cable_chain(self, side=-1):
        """The black chain that carries hoses from the post to the upper deck."""
        b, r = self.b, self.rig
        if not b.near:
            return
        y = side * (ARM[1] - .012)
        d0, z0, z1 = r.a[0] + .16, self.load.floor[0][1] + .30, r.a[1] + self.raised - .16
        rr = .10
        path = [(d0, z0 + .95)] + [(d0 + rr - rr * math.cos(t), z0 + .35 - rr * math.sin(t)) for t in np.linspace(0, math.pi, 7)] + [(d0 + 2 * rr, z1)]
        pts = [np.array(q, float) for q in path]
        out = []
        for a, e in zip(pts, pts[1:]):
            n = max(1, round(np.linalg.norm(e - a) / (.055 if b.close else .16)))
            out += [(a + (e - a) * (k + .5) / n, e - a) for k in range(n)]
        for m, u in out:
            w = math.degrees(math.atan2(u[1], u[0]))
            b.add(rbox("CABLE CHAIN", "black", (np.linalg.norm(u) / max(1, round(np.linalg.norm(u) / (.055 if b.close else .16))) * (.84 if b.close else 1.04), .044, .030), (0, 0, 0), 0, 0).moved(tilt(-w + 180), (-m[0], y, m[1] - self.frame)))
        b.box("CHAIN HOLDER", self.metal, (r.a[0] + .05, d0 + .03), (y - .024, y + .024), (z0 + .91 - self.frame, z0 + .96 - self.frame), .004)
        top = self.on_beam(d0 + 2 * rr, -.11)[1]
        b.box("CHAIN HOLDER", self.metal, (d0 + 2 * rr - .03, d0 + 2 * rr + .03), (y - .028, y - .020 + .0) if y > 0 else (y + .020, y + .028), (z1 - .08 - self.frame, top + .02 - self.frame), .003)
        b.box("CHAIN HOLDER", self.metal, (d0 + 2 * rr - .03, d0 + 2 * rr + .03), tuple(sorted((y, side * (BEAM[1] - .01)))), (top - .02 - self.frame, top + .02 - self.frame), .003)

    def spare_chocks(self, d, side=-1):
        """The rack with what is not used now: chocks on a bar, rolled straps."""
        b = self.b
        y = side * 1.215
        z = float(np.interp(d, *np.array(self.load.floor).T)) + .17 - self.frame
        if not b.near:
            return
        b.box("RACK BAR", self.metal, (d - .45, d + .45), (y - .008, y + .008), (z + .035, z + .075), 0)
        for q in (-.42, .42):
            b.box("RACK BAR", self.metal, (d + q - .012, d + q + .012), (y - .008, y + .008), (z - .13, z + .08), 0)
        for q in np.arange(-.34, .0, .11):
            o = [(d + q, z - .06), (d + q + .085, z - .06), (d + q + .085, z + .05), (d + q + .06, z + .05), (d + q, z - .03)]
            b.sheet("SPARE CHOCK", "yellow_hose", o, "side", y - .032, y + .032, 0)
        for q in np.arange(.08, .40, .13):
            b.lathe("STRAP ROLL", "orange_plate", [(0, -.024), (.050, -.024), (.050, .024), (0, .024)], (d + q, y, z - .01), "y", 14)
            b.lathe("STRAP ROLL", "steel", [(0, -.026), (.014, -.026), (.014, .026), (0, .026)], (d + q, y, z - .01), "y", 6)


def _wedge(name, mat, outline, y0, y1) -> Part:
    from .kit import part
    n = len(outline)
    V = np.array([(x, y, z) for y in (y0, y1) for x, z in outline])
    T = [(0, k, k + 1) for k in range(1, n - 1)] + [(n, n + k + 1, n + k) for k in range(1, n - 1)]
    for k in range(n):
        q = (k + 1) % n
        T += [(k, n + k, n + q), (k, n + q, q)]
    T = np.array(T)
    c = V.mean(0)
    if np.einsum("ij,ij->i", V[T[:, 0]] - c, np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])).sum() < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, 20)


__all__ = ["Works", "punched", "tilt", "PLATE", "RAMP"]
