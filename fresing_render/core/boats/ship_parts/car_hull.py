"""The hull of a car carrier (task 0890b): one flat wall from the water to the top deck, a slim flared bow that twists out to the full beam under a knuckle, her stern's corner cut off for the big
ramp, a slot in her side for the small one, a notch for the lifeboat, mooring places let into the plates. Sizes: ``tasks/0890/REF-ships.md`` section 2.

``Carrier`` answers the questions of every hull (``ship_form.Form``); the ramps themselves are drawn by ``car_ramps.py``."""
import math

import manifold3d as m3
import numpy as np

from .. import car_ramps as CR, fit as F, plain as PL, ship_kit as K, ship_lifeboat as LB, steel_house as S
from ..hull import arrays, side_prism
from ..cabin import ccw
from ...vehicles.kit import rounded
from ..model import Model
from ..mooring import Lead
from ..ship_form import Area, One, clip, ease, painted
from ..ship_frame import Field, Hull, Number, Option, form
from . import heavy_hull as H
from .hulls import G, ONE, _free, _numbers, _strip, _tunnels

E = np.array
SLOPE = .045                                                            # how long the top deck takes to rise to its fore part, of her length


# ------------------------------------------------------------------------------------------------- her lines
class Carrier(One):
    """``One`` up to the water; from there her bow opens to the full beam at the knuckle (``hk`` above the bottom) and stands upright over it, round in plan."""

    def __init__(self, n):
        self.hk = n.draught + .50 * (n.depth + (n.fore_high if n.fore else 0) - n.draught)
        super().__init__(n)

    def _up(self, h):
        return clip((np.asarray(h, float) - self.draught) / (self.hk - self.draught), 0, 1)

    def front(self, h):
        u, dn, L, T = self._up(h), clip(1 - np.asarray(h, float) / self.draught, 0, 1), self.length, self.draught
        lean = min(.040 * L, .60 * (self.hk - T))
        on = lean * .55 / (self.hk - T) * T
        return self.bow - lean * (1 - u) * (1 - .45 * u) - on * (dn - dn * dn / 2) - .010 * L * dn ** 2

    def _ends(self, h):
        h = np.asarray(h, float)
        u, T = self._up(h), self.draught
        xa, yr, lr, aa, ba, xf0, ye, le, af, bf = super()._ends(np.minimum(h, T))
        xf = self.front(h)
        e = .22 * u + .78 * u ** 2.6                                    # hollow below, all at once full at the knuckle: that is where the light twists
        top = .40 * self.beam
        le = (1 - e) * (le + xf - xf0) + e * top
        af, bf = (1 - e) * af + e * .75, (1 - e) * bf + e * 2.9                    # (nearly flat in front, its corners round)
        # the stern: broad at once over the water, a flat wall
        k = ease((h - T) / max(.30 * (self.hk - T), .1))
        xa0 = super().back(h)
        yr = yr + (1 - yr) * k
        lr = lr - (xa0 - super().back(np.minimum(h, T))) * 0 - .35 * lr * k
        return xa0, yr, lr, aa, ba, xf, ye, le, af, bf

    # ---- her top deck: it rises to the fore part in one sweep, its front edge is round
    @property
    def lip(self):
        """How far back the rounding of her front edge reaches; it drops ``drop`` metres."""
        return .27 * self.beam

    @property
    def drop(self):
        return .085 * self.beam

    def _rise(self, x):
        f = self.bow - self.n.fore
        return float(ease((x - f) / (SLOPE * self.length))) if self.n.fore and self.n.fore_high else 0.0

    def deck(self, x) -> float:
        z = self.n.depth - self.n.draught + self.n.fore_high * self._rise(x)
        q = (x - (self.bow - self.lip)) / self.lip
        return z - self.drop * (1 - math.sqrt(max(0.0, 1 - q * q))) if q > 0 else z

    def _areas(self) -> tuple:
        f = self.bow - self.n.fore if self.n.fore and self.n.fore_high else self.bow - self.lip

        def area(i, x0, x1):
            xs = np.linspace(x0 + 1e-3, x1 - 1e-3, 9)
            return Area(i, x0, x1, self.deck((x0 + x1) / 2), float(min(self.half(xs, np.full(9, self.hk + .1)))))
        out = [area("main", self.stern, f)]
        if self.n.fore and self.n.fore_high:
            out.append(area("fore", f + SLOPE * self.length, self.bow - .40 * self.beam))    # (further forward she is round: nothing as broad as she is stands there)
        return tuple(out)

    def _profile(self, nc):
        f, far = self.bow - self.n.fore, 5.0
        xs = {self.stern - far, *np.linspace(f, f + SLOPE * self.length, 6 if nc < 40 else 14 if nc < 100 else 30), *(self.bow - self.lip + self.lip * np.sin(np.linspace(0, math.pi / 2, 4 if nc < 40 else 6 if nc < 100 else 14)))}
        pts = [(x, self.deck(min(max(x, self.stern), self.bow))) for x in sorted(xs)] + [(self.bow + far, self.deck(self.bow))]
        return [(self.stern - far, -self.draught - far), (self.bow + far, -self.draught - far), *reversed(pts)]

    def _levels(self, n):
        h = super()._levels(n)
        for q in (self.hk, self.draught):
            h[1 + int(np.argmin(np.abs(h[1:-1] - q)))] = q
        return np.sort(h)

    def normals(self, V):
        """As every hull's; a piece that ends at the knuckle takes the light of its own side of it."""
        k, z = self.hk - self.draught, V[:, 2]
        at = V.copy()
        d = max(.004, 2e-4 * self.length) * 1.5
        if z.min() > k - 1e-4:
            at[:, 2] = np.maximum(z, k + d)
        elif z.max() < k + 1e-4:
            at[:, 2] = np.minimum(z, k - d)
        N, _ = super().normals(at)
        return N, np.abs(self.half(V[:, 0], z + self.draught) - np.abs(V[:, 1]))


# ------------------------------------------------------------------------------------------------- where everything is
def cardeck(v) -> float:
    """The strong main deck, where the ramps lead: over the water."""
    return v.cars_at - v.draught


def corner(v) -> CR.Corner:
    """The stern's cut corner, starboard."""
    top = v.depth - v.draught
    wide = float(np.clip(min(.050 * v.length, .27 * v.beam), 4.5, 10.0))
    return CR.Corner(-v.length / 2, -v.beam / 2, math.radians(35), wide + 4.6, wide, cardeck(v) - .25, -1.2, top, .1625 * v.length, v.quay)


def slot(v) -> CR.Slot:
    """The upright slot of the side ramp, starboard, 62 % of her length from the bow."""
    top = v.depth - v.draught
    x, long = v.length / 2 - .62 * v.length, min(.72 * (top - cardeck(v)), 18.0)
    return CR.Slot(x, -v.beam / 2, 5.4, cardeck(v) - .15, 1.6, min(top - 1.4, cardeck(v) + long + 2.2), long, v.quay)


def _form(v) -> Carrier:
    """Her lines, and in ``why`` what her car deck and a ramp that is to lie on the quay cannot do."""
    f = Carrier(_numbers(v))
    most = math.floor((v.depth - CR.HIGH - 1.5) * 10 + 1e-6) / 10
    if v.cars_at > most and (v.ramp, v.side_ramp) != ("none", "none"):
        f.why += ((f"Her main car deck cannot lie {v.cars_at:g} m above her bottom: under her top deck, at {v.depth:.1f} m, it is at most {most:g} m", ("cars_at", "depth")),)
        return f
    q = next(q for q in OWN if q.id == "quay")
    for i, ramp in (("ramp", corner(v)), ("side_ramp", slot(v))):
        if getattr(v, i) == "down":
            text = CR.why_not_down(next(o.label for o in OWN if o.id == i), ramp, cardeck(v), q.lo, q.hi)
            f.why += ((text, (i, "quay", "cars_at")),) if text else ()
    return f


def notch(v) -> tuple:
    """The lifeboat's place, port side of the stern: (y0, y1, x1, z0)."""
    b, top = v.beam / 2, v.depth - v.draught
    return .56 * b, .56 * b + 4.2, -v.length / 2 + 10.4, top - 8.6


def _bow_places(f) -> list:
    """The mooring openings in a row under the knuckle, port side: (middle, along to the stem, out, breadth, height)."""
    z = f.hk - f.draught - 1.9
    L = E([(x, f.side(x, z)) for x in np.linspace(f.bow - .165 * f.length, float(f.front(z + f.draught)) - .05, 240)])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
    out, n = [], max(4, round(s[-1] / 5.2))
    for i in range(n):
        t = (i + .5 + (.20, 0, -.20)[i % 3] * (n > 4)) / n * s[-1]              # (in threes, as the winches behind them stand)
        p, q = E([np.interp(t + d, s, L[:, 0]) for d in (-.4, .4)]), E([np.interp(t + d, s, L[:, 1]) for d in (-.4, .4)])
        d = E([p[1] - p[0], q[1] - q[0], 0.0])
        d /= np.linalg.norm(d)
        out.append((E([p.mean(), q.mean(), z]), d, E([-d[1], d[0], 0.0]), (1.9, .95)[i % 2], (.80, .75)[i % 2]))
    return out


def _stern_places(f, v) -> list:
    """The same at her stern: two rows to port of her name, two in her side."""
    z, b, out = cardeck(v) + CR.HIGH + 1.35, f.beam / 2, []
    y1 = b - corner(v).face * math.cos(corner(v).turn) - .8               # (to starboard the corner is cut off)
    for y in np.linspace(-y1 + 1.6, b - 2.6, max(4, round((b + y1) / 5.0))):
        out.append((E([f.stern, y, z]), E([0, -1.0, 0]), E([-1.0, 0, 0]), 1.7, .8))
    for q in (.026, .048, .078):
        x = f.stern + q * f.length
        out.append((E([x, f.side(x, z), z]), E([1.0, 0, 0]), E([0, 1.0, 0]), 1.7, .8))
    return out


def _both(f, v, c) -> bool:
    """Is this place of her port side there to starboard too, where the corner is cut off?"""
    return v.ramp == "none" or c[0] > f.stern + corner(v).face * math.sin(corner(v).turn) + 1.6


DEEP = 1.9                                                              # how deep a mooring place is let into her


def _post(f, c, n, d, g) -> tuple:
    """The post a rope is made fast to: behind the opening, far enough in to stand inside her flare."""
    p = c - n * max(1.15, _under(f, c - E([0, 0, .8]), n) + .62) + d * g
    return (float(p[0]), float(p[1]), float(c[2] - .78), .95, .17)


def fairleads(v) -> list:
    """Where a rope may leave her, port side; her own bollards stand inside each opening."""
    f, out = form(v), []
    if v.moor == "none":
        return out
    for c, d, n, wide, high in (*_bow_places(f), *_stern_places(f, v)):
        if n[0] < -.9 or c[0] < 0 and not _both(f, v, c):                 # (those in her stern look aft, over the ramp's way)
            continue
        out.append(Lead(tuple(c), tuple(d), tuple(n), wide - .3, high, (_post(f, c, n, d, 0.0),)))
    return out


# ------------------------------------------------------------------------------------------------- openings
def _under(f, p, n) -> float:
    """How far a point must go back along ``n`` to lie inside her plates (she flares: a room as deep below as behind its opening would come out of her)."""
    a, b = 0.0, 4.0
    if n[0] < -.9:
        return 0.0
    for _i in range(18):
        t = (a + b) / 2
        x, y, z = p - n * t
        a, b = (a, t) if x < float(f.front(z + f.draught)) and abs(y) < f.side(x, z) else (t, b)
    return b


def _place(f, M, parts, c, d, n, wide, high, both, inner=.72):
    """One mooring place cut into the plates: a room behind the opening, its rim, rollers, a post for the rope."""
    if K.light():
        return M
    R = np.stack([d, [0, 0, 1.0], np.cross(d, [0, 0, 1.0])], 1)
    s = 1.0 if R[:, 2] @ n > 0 else -1.0
    R[:, 2] = n
    if s < 0:
        R[:, 0] = -R[:, 0]
    hole = E(rounded([(-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)], .22, 1 if PL.plain() else 4))
    back = _under(f, c - E([0, 0, high / 2 + .4]), n) + .25                    # (through to the room: her plates slope away under the opening)
    A = np.concatenate([R, (c - n * .30)[:, None]], 1)
    zs, xs = (-high / 2 - .38, high / 2 + inner - .38), (-(wide + 1.1) / 2, 0.0, (wide + 1.1) / 2)
    deep = max(DEEP, _under(f, c - E([0, 0, .8]), n) + 1.35)
    P = [c + R[:, 0] * x + R[:, 1] * z for x in xs for z in zs]
    room = m3.Manifold.hull_points([tuple(p - n * d) for p in P for d in (deep, max(.22, _under(f, p, n) + .20))])
    A[:, 3] -= n * back
    cut = m3.CrossSection([ccw(hole)]).extrude(1.6 + back).transform(A) + room
    got = [PL.tube("CHOCK", "topside", c + hole[:, :1] * R[:, 0] + hole[:, 1:] * R[:, 1] + n * .02, .075, 5 if PL.plain() else 8, closed=True)]
    x, y, z, h, r = _post(f, c, n, d, 0.0)
    got.append(PL.cyl("MOORING POST", "gear", (x, y, z - .05), (x, y, z + h), r, 14, bevel=.03))
    if not PL.plain():
        got += [PL.cyl("CHOCK ROLLER", "steel", c - n * .30 + d * g - E([0, 0, high / 2 + .02]), c - n * .30 + d * g + E([0, 0, high / 2 + .02]), .085, 10) for g in (-wide / 2 + .06, wide / 2 - .06)]
    M = M - cut
    if both:
        M = M - cut.mirror([0, 1, 0])
        got = F.both(got)
    parts += got
    return M


def _low_doors(f, v, M, parts, many):
    """Low in her side: the pilot's door with its lamp and steps, the opening where she takes fuel."""
    z = max(1.9, .45 * cardeck(v))
    for s in (-1, 1):
        for x, wide, high, what in ((.13 * f.length, 1.5, 2.1, "PILOT"), (-.03 * f.length, 4.6, 1.9, "FUEL"), (-.055 * f.length, 1.3, .8, "VALVE")):
            y = f.side(x, z)
            if abs(y - f.beam / 2) > .4 or K.light():
                continue
            M = M - m3.Manifold.cube([wide, 2.2, high]).translate([x - wide / 2, s * y - 1.1, z - high / 2 + .4])
            Y = lambda a, b, s=s, y=y: sorted((s * (y + a), s * (y + b)))                                               # noqa: E731
            parts.append(PL.slab("DOOR RIM", "topside", x - wide / 2 - .14, x + wide / 2 + .14, *Y(-.05, .07), z + high / 2 + .4, z + high / 2 + .52, .01))
            parts += [PL.slab("DOOR RIM", "topside", x + g * (wide / 2 + .07) - .07, x + g * (wide / 2 + .07) + .07, *Y(-.05, .07), z - high / 2 + .4, z + high / 2 + .4, .01) for g in (-1, 1)]
            if what == "PILOT":
                parts += [PL.slab("PILOT DOOR", "yellow", x - .62, x + .62, *Y(-.95, -.85), z - high / 2 + .46, z + high / 2 + .3, .02), PL.cyl("PILOT LAMP", "white", (x, s * (y - .2), z + high / 2 + .25), (x, s * (y + .05), z + high / 2 + .25), .10, 10)]
                parts += [PL.slab("PILOT STEP", "steel", x - .24, x + .24, *Y(.0, .10), q, q + .05, 0) for q in np.arange(.4, z - high / 2 + .3, .33)]
            elif what == "FUEL":
                parts += [PL.tube("FUEL PIPE", "steel", [(x + g, s * (y - 1.05), z + .4), (x + g, s * (y - .45), z + .4)], .13, 10) for g in (-1.5, -.9, -.3)] + [PL.cyl("FUEL FLANGE", t, (x + g, s * (y - .47), z + .4), (x + g, s * (y - .40), z + .4), .21, 14) for g, t in ((-1.5, "red"), (-.9, "yellow"), (-.3, "box"))]
                parts += [PL.tube("FUEL RAIL", "white", [(x - wide / 2, s * (y - .12), z + q), (x + wide / 2, s * (y - .12), z + q)], .025, 6) for q in (.0, .5)] + [PL.slab("FIRE POINT", "red", x + 1.2, x + 1.8, *Y(-1.1, -.9), z - .1, z + .7, .02)]
    # bars that keep her off a quay, in two broken rows over the boot-top
    if not K.light():
        for s in (-1, 1):
            for x0, x1 in ((-.30, -.20), (-.185, -.115), (-.02, .06), (.075, .125)):
                a, b, zz = x0 * f.length, x1 * f.length, 1.05
                y = min(f.side(a, zz), f.side(b, zz))
                if y > f.beam / 2 - .3:
                    parts.append(PL.slab("SIDE BAR", "topside", a, b, *sorted((s * (y - .1), s * (y + .16))), zz - .17, zz + .17, .05))
    return M


def _lifeboat(f, v, M, parts, many):
    """The boat that slides off her stern, in its notch: a slide of steel, rails and steps beside it, a hoist over it."""
    y0, y1, x1, z0 = notch(v)
    top = f.deck(f.stern)
    M = M - m3.Manifold.cube([x1 - f.stern + 5, y1 - y0, top - z0 + 5]).translate([f.stern - 5, y0, z0])
    y, a = (y0 + y1) / 2, math.radians(33)
    if K.light():
        parts.append(PL.slab("LIFEBOAT", "orange", f.stern + .4, f.stern + 7.6, y - 1.2, y + 1.2, z0 + 2.4, z0 + 5.0, .2))
        return M
    u, w = E([-math.cos(a), 0, -math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])                                       # down the slide; out of it
    O = E([f.stern + 4.6, y, z0 + 4.35])
    R = np.stack([u, [0, -1.0, 0], w], 1)
    b0 = len(parts)
    boat = LB.boat(7.6, number=1, people=28)
    base = min(float(p.V[:, 2].min()) for p in boat)
    parts += [p.moved(R, O - w * (base + .0)) for p in boat]
    del b0
    for s in (-1, 1):                                                   # the slide: two beams, legs under them, cross ties
        p, q = O + u * 5.4 - w * .28, O - u * 5.1 - w * .28
        o = E([0, s * .95, 0])
        parts.append(PL.tube("SLIDE BEAM", "white", [p + o, q + o], .16, 4))
        for t in (-4.3, -1.2, 2.2, 4.6):
            c = O + u * t - w * .4 + o
            if c[0] > f.stern + .15:
                parts.append(PL.tube("SLIDE LEG", "white", [c, (c[0], c[1], z0)], .11, 6 if PL.plain() else 10))
        parts.append(PL.tube("SLIDE STAY", "white", [O - u * 4.3 - w * .4 + o, (float((O - u * 1.2)[0]), y + s * .95, z0 + .1)], .07, 6))
    parts += [PL.tube("SLIDE TIE", "white", [O + u * t - w * .3 + E([0, -.95, 0]), O + u * t - w * .3 + E([0, .95, 0])], .08, 6) for t in (-4.8, -2, 1, 4.9)]
    parts += [PL.tube("HOIST", "white", [(f.stern + .8, y + s * 1.75, z0), (f.stern + .8, y + s * 1.75, top + 2.0)], .15, 8) for s in (-1, 1)]
    parts += [PL.tube("HOIST", "white", [(f.stern + .8, y - 1.75, top + 2.0), (f.stern + .8, y + 1.75, top + 2.0)], .15, 8), PL.tube("HOIST", "white", [(f.stern + .8, y, top + 2.0), (f.stern + 3.8, y, top + .1)], .10, 8),
              PL.rbox("HOIST BLOCK", "yellow", (.4, .3, .5), (f.stern + .8, y, top + 1.6), .05, 1), *PL_steps(x1 - 1.5, y0 + .75, z0, top)]
    many += [("door", {}, [(x1 - .02, y + 1.1, z0 + .02, math.pi)])]
    many += K.guard([(f.stern + .12, y0 + .1, z0), (f.stern + .12, y - 1.3, z0)]) + K.guard([(f.stern + .12, y + 1.3, z0), (f.stern + .12, y1 - .1, z0)])
    return M


def PL_steps(x, y, z0, z1) -> list:
    """An upright ladder against the wall."""
    return F.ladder((x, y - .55, z0), (x, y - .55, z1))


def _side_vents(f, v, many, line):
    """The rows of small louvres high in her side, one row to a car deck; none where something else is."""
    top, L = v.depth - v.draught, f.length
    q, c = slot(v), corner(v)
    P = {1: [], -1: []}
    for j, z in enumerate((top - 3.1, top - 5.6)):
        for x in np.arange(-.44 * L, .26 * L, 3.2):
            if S.pick(int(x * 10), j, 3) < .45 or abs(x - .05 * L) < .17 * L and j:
                continue
            for s in (1, -1):
                if s < 0 and (abs(x - q.x) < q.wide / 2 + 1.0 or x < c.x + c.face + 2):
                    continue
                if f.side(x, z) > f.beam / 2 - .02:
                    P[s].append((float(x), s * f.beam / 2, float(z), s * math.pi / 2))
    if not K.light():
        many += [("side_vent", {}, P[1] + P[-1])]


# ------------------------------------------------------------------------------------------------- the whole
def _paint_line(f, v):
    """Where the dark paint ends: under the knuckle at the bow, sweeping down to a line along her side, up again at the stern [(x, z)]."""
    top, k, L = f.deck(f.stern), f.hk - f.draught + .050 * f.beam, f.length                # (the dark paint reaches a little over the knuckle)
    if v.line == "straight":
        return [(f.stern - 9, k), (f.bow + 9, k)]
    low = .36 * top
    a, b = f.bow - .37 * L, f.bow - .245 * L
    n = 5 if K.light() else 9 if PL.plain() else 25
    sweep = [(a + (b - a) * t, low + (k - low) * float(ease(t))) for t in np.linspace(0, 1, n)]
    return [(f.stern - 9, low), *sweep, (f.bow + 9, k)] if v.line == "sweep" else [(f.stern - 9, top + 1), (f.stern + .020 * L, top + 1), (f.stern + .055 * L, low), *sweep, (f.bow + 9, k)]


def _make(v):
    f, k = form(v), H.growth(v)
    M = f.solid((v.pick(76, 30, 12), v.pick(170, 64, 30)))
    M, parts = _tunnels(f, v, M, float(f.front(f.draught)) - .082 * f.length)
    whole = arrays(M)
    many, moves, lamps = [], {}, []
    for b in v.holes:
        M = M - m3.Manifold.cube([b[1] - b[0], b[3] - b[2], b[5] - b[4]]).translate([b[0], b[2], b[4]])
    kk = f.hk - f.draught
    M, got = H._anchors(f, v, M, 1.25 * k, at=(float(f.front(f.draught + .52 * kk)) - .040 * f.length, .52 * kk))
    parts += got
    M = _low_doors(f, v, M, parts, many)
    if v.boat == "slide":
        M = _lifeboat(f, v, M, parts, many)
    if v.moor != "none":
        for c, d, n, wide, high in _bow_places(f):
            M = _place(f, M, parts, c, d, n, wide, high, True)
        for c, d, n, wide, high in _stern_places(f, v):
            M = _place(f, M, parts, c, d, n, wide, high, False)
            if n[1] > .5 and _both(f, v, c):
                M = _place(f, M, parts, c * [1, -1, 1], d, n * [1, -1, 1], wide, high, False)
    C, Q = corner(v), slot(v)
    if v.ramp != "none":
        M = CR.quarter(C, v, M, parts, many, moves, lamps)
    if v.side_ramp != "none":
        M = CR.side(Q, v, M, parts, many, moves, lamps)
    opens = [x for x, on in (("ramp", v.ramp == "down"), ("side", v.side_ramp == "down")) if on]
    room = None
    if opens and not K.light():
        room = CR.car_deck(f, C, Q, v, opens, cardeck(v), parts, many)
        M = M - room.solid
    _side_vents(f, v, many, None)
    # the paint
    P = _paint_line(f, v)
    z_deck, z0 = f.areas()[0].z, 0.0

    def keys(c, n, K_):
        K_[((np.abs(c[:, 2] - kk) < 1e-4) | (np.abs(c[:, 2] - z0) < 1e-4)) & (np.abs(n[:, 2]) > .999)] = "cut"
        K_[(K_ == "deck") & (c[:, 2] < z_deck - .6) & (c[:, 0] < f.bow - .3 * f.length)] = "hull"
        K_[K_ == "house"] = "hull"
        e = E([f.side(x, z) for x, z in c[:, ::2]])
        deep = (np.abs(c[:, 1]) < e - .06) & (np.abs(n[:, 2]) < .5) & (c[:, 0] > f.stern + .06)
        K_[(K_ == "hull") & deep & (c[:, 2] > .3) & (c[:, 2] < z_deck - .02)] = "recess"
        if room is not None:
            K_[room.holds(c) & (K_ != "cut")] = "lining"
    hi, lo = M.split_by_plane([0, 0, 1], kk)
    lo, wet = lo.split_by_plane([0, 0, 1], z0 + .35)
    z0 = z0 + .35
    out = side_prism([(P[0][0], -90), (P[-1][0], -90), *reversed(P)], -99, 99)
    for m, below in ((wet, "belly"), (lo, None), (hi, None)):
        pieces = ((m, below),) if below else ((m ^ out, "topside"), (m - out, "brow"))
        for q, tone in pieces:
            if q.is_empty():
                continue
            for p in painted(f, q, 28.0, keys):
                if p.mat == "cut" or _on_line(p):
                    continue
                p.mat = tone if p.mat in ("hull", "recess") else p.mat
                parts.append(p)
    parts += _foremast(f, many)
    many += _rails(f, v)
    if not K.light():
        parts += _signs(f, v, whole, k)
    lamps.append(F.nav(parts, "stern", "stern", (f.stern - .12, 0, .72 * z_deck), (-1, 0, 0), d=.22, h=.28))
    if not K.light():
        x0, x1, q, w = -.28 * f.length, .16 * f.length, .72 * f.r, .42 * k
        pts = [(x, f.side(x, -f.draught + q), -f.draught + q) for x in np.linspace(x0, x1, 16)]
        parts += F.both([K.part("BILGE KEEL", "shell", *_strip([(x, y - .05, z + .03) for x, y, z in pts], [(x, y + w * .72, z - w * .70) for x, y, z in pts]), 30)])
    z = .66 * z_deck
    logo = [((.02 * f.length, s * f.beam / 2, z), (0, s, 0), .30 * f.length, .24 * z_deck) for s in (1, -1)]
    return PL.trimmed(Model(S._joined(parts), whole, lamps, moves, logo, (), K.gather([q for q in many if q[2]])))


def _foremast(f, many) -> list:
    """The small mast on her round fore deck: a post with its light, two stays, a ladder, a whistle."""
    if K.light():
        return []
    x = f.bow - f.lip - 1.6
    z, h = f.deck(x), .034 * f.length
    out = [PL.cyl("FOREMAST", "upper", (x, 0, z), (x, 0, z + h), .19, 16, r2=.11), PL.slab("FOREMAST FOOT", "upper", x - .5, x + .5, -.5, .5, z, z + .35, .03), PL.slab("FOREMAST TABLE", "upper", x - .45, x + .55, -.45, .45, z + .80 * h, z + .80 * h + .06, .01),
           PL.slab("FOREMAST ARM", "upper", x - .05, x + .05, -1.1, 1.1, z + .92 * h, z + .92 * h + .08, .01), PL.cyl("WHISTLE", "steel", (x + .1, -.75, z + .80 * h), (x + .75, -.75, z + .80 * h), .10, 12, r2=.20)]
    out.append(PL.slab("WHISTLE BRACKET", "upper", x + .08, x + .25, -.81, -.38,
                       z + .80 * h - .11, z + .80 * h - .07, 0))
    out.append(PL.slab("WHISTLE BRACKET", "upper", x + .08, x + .25, -.46, -.41,
                       z + .80 * h - .11, z + .80 * h + .03, 0))
    out += [PL.tube("FOREMAST STAY", "steel", [(x, 0, z + .9 * h), (x - .55 * h, s * .5 * h, z)], .018, 5) for s in (-1, 1)]
    out += [PL.tube("WHIP AERIAL", "upper", [(x, s * 1.05, z + .92 * h), (x, s * 1.05, z + .92 * h + 1.9)], .015, 5) for s in (-1, 1)]
    return out + F.ladder((x - .22, 0, z + .35), (x - .22, 0, z + .78 * h))


def _on_line(p) -> bool:
    return not len(p.T)


def _rails(f, v) -> list:
    """Rails along the top deck where no fan boxes stand close to its edge: round the bow, across the stern."""
    many, out = [], []
    b = f.beam / 2
    a = f.bow - f.n.fore + 1.0
    xs = np.r_[np.linspace(a, a + SLOPE * f.length - 1, 5), np.linspace(a + SLOPE * f.length, f.bow - f.lip - .2, 14)]
    for s in (1, -1):
        out.append([(x, s * (min(f.edge(x), b) - .25), f.deck(x)) for x in xs])
        out.append([(x, s * (f.edge(x) - .25), f.deck(x)) for x in np.linspace(max(f.stern + .3, f.stern + corner(v).face * math.sin(corner(v).turn) + .5 if s < 0 and v.ramp != "none" else notch(v)[2] + .3 if s > 0 and v.boat == "slide" else -999), a - .3, 14)])
    e = f.bow - f.lip - .2
    out.append([(e, -(f.edge(e) - .25), f.deck(e)), (e, f.edge(e) - .25, f.deck(e))])
    y0 = notch(v)[0] if v.boat == "slide" else b - .3
    out.append([(f.stern + .25, -b + corner(v).face * math.cos(corner(v).turn) + .5 if v.ramp != "none" else -b + .3, f.deck(f.stern)), (f.stern + .25, y0 - .2, f.deck(f.stern))])
    for run in out:
        for part in _free(run, v.busy):
            many += K.guard(part)
    return many


def _signs(f, v, whole, k) -> list:
    """Her name at the bow, on the stern and large on her side, draught figures, marks for tugs and thrusters."""
    out, tree, T, L = [], F.tree_of(*whole), f.draught, f.length
    kk, top = f.hk - T, f.deck(f.stern)
    C = corner(v)
    for s in (1, -1):
        out += H._name(v.name, [(h, F.on_side(tree, f.bow - q * L, kk - .55 - h, s)) for h in (1.25 * k, .95 * k, .7 * k) for q in (.205, .215, .225)], H.word)
        x_f = lambda z: float(f.front(z + T)) - (.030 * L + .30 * max(0.0, z))                                           # noqa: E731
        out += H.metres(tree, x_f, -T + 1, 3.6, s, .26 * k, T)
        for x in (-.01 * L, -.44 * L):
            out += H.metres(tree, lambda z, x=x: x, -T + (1 if x > -.4 * L else T - 1.2), 3.0, s, .24 * k, T)
        out += H.decal(F.on_side(tree, .5, .15, s), (m3.CrossSection.circle(.36, 36) - m3.CrossSection.circle(.30, 36)) + H._box2(-.62, -.03, .62, .03), name="LOAD LINE")
        for q in (.082, .100)[:int(v.tunnels)]:
            out += H.decal(F.on_side(tree, float(f.front(T)) - q * L, 2.6, s), H.thruster_sign(.42 * k), name="SIGN")
        sign = H.bulb_sign(.8 * k)
        out += H.decal(F.on_side(tree, float(f.front(T)) - .045 * L, 2.6, s), sign.mirror((1, 0)) if s > 0 else sign, name="SIGN")
        for x in (-.33 * L, .20 * L):                                   # where a tug may push
            if f.side(x, 2.4) > f.beam / 2 - .2:
                out += H.decal(F.on_side(tree, x, 3.0, s), H._box2(-.05, -.7, .05, .7) + H._box2(-.45, .62, .45, .74), name="SIGN") + F.letters("TUG", .34, F.on_side(tree, x, 1.75, s), name="SIGN")
        if v.big_name == "yes" and not K.light():
            z, room = .36 * top + .27 * (top - .36 * top), .42 * L
            for h in (.21 * top, .17 * top, .14 * top, .11 * top, .085 * top):
                _shape, w = H.word(v.name, h, .20)
                if w < room:
                    out += [q for q in _big(v.name, h, .02 * L + (0 if s > 0 else .03 * L), s, f.beam / 2, z)]
                    break
    y = .5 * (f.beam / 2 - C.face * math.cos(C.turn)) * (1 if v.ramp != "none" else 0)
    y = min(y, notch(v)[0] * .5 + .5) if v.boat == "slide" else y
    z = cardeck(v) + 2.7
    for g in (1.0, .8, .6, .45):
        a, b = H._name(v.name, [(1.0 * k * g, F.on_stern(tree, y, z))], H.word), H._name(v.port, [(.60 * k * g, F.on_stern(tree, y, z - 1.25 * k * g))], H.word)
        if a and b:
            return out + a + b
    return out


def _big(text, h, x, s, y, z) -> list:
    """Her name along her flat side in the ship's own colour: one plate, not cut into cells."""
    shape, _w = H.word(text, h, .20)
    got = H.decal(lambda a, b: ((x - s * a, s * y, z + b), (0, s, 0)), shape, "topside", "BIG NAME", .012)
    return got


FIELDS = tuple(q for q in ONE.fields if q.id not in ("bow", "stern", "sheer", "aft", "aft_high"))
FIXED = tuple(Field(q.id, q.label, tuple(o for o in q.options if o.id == want), True, G) for q in ONE.fields for want in ({"bow": "bulb", "stern": "transom"}.get(q.id),) if want)
SHUT = tuple(Number(q.id, q.label, 0, 0, 1, "m", True, G) for q in ONE.fields if q.id in ("sheer", "aft", "aft_high"))
YES = (Option("yes", "Yes"), Option("no", "No"))
OWN = (Field("ramp", "Ramp over the quarter", (Option("up", "Folded up"), Option("down", "Down on the quay"), Option("none", "None")), True, G),
       Field("side_ramp", "Ramp at her side", (Option("up", "Folded up"), Option("down", "Down on the quay"), Option("none", "None")), True, G),
       Field("wires", "Wires of the ramp", (Option("yes", "Shown: she lies still"), Option("no", "None: to move the ramp in a film")), True, G),
       Field("cars", "Cars inside, seen when a ramp is down", (Option("full", "Full"), Option("half", "Half full"), Option("none", "Empty")), True, G),
       Field("boat", "Lifeboat", (Option("slide", "On a slide at her stern"), Option("none", "None")), True, G),
       Field("moor", "Mooring places", (Option("open", "Let into her plates"), Option("none", "None")), True, G),
       Field("line", "Line between her two paints", (Option("corner", "Swept, up at the stern"), Option("sweep", "Swept"), Option("straight", "Straight, high")), True, G),
       Field("big_name", "Large name on her side", YES, True, G),
       Number("cars_at", "Main car deck, above her bottom", 5, 22, .1, "m", True, G), Number("quay", "Height of the quay over the water", 1, 8, .1, "m", True, G))


def _rooms(v):
    """What of the hull stands on her top deck: the ramp's posts and winches, the lifeboat's notch, the head of the slot."""
    c, z, out = corner(v), v.depth - v.draught, []
    if v.ramp != "none":
        out.append((-v.length / 2, -v.length / 2 + c.face * math.sin(c.turn) + 5.6, -v.beam / 2, -v.beam / 2 + c.face * math.cos(c.turn) + 1.2, z, z + 3.2))
    if v.boat == "slide":
        y0, y1, x1, _z = notch(v)
        out.append((-v.length / 2, x1 + .6, y0 - .4, y1 + .4, z - 2, z + 2.3))
    return out


def _extent(v):
    c, q = corner(v), slot(v)
    x0, y, top = -v.length / 2, v.beam / 2, v.depth - v.draught + (v.fore_high if v.fore else 0)
    if v.ramp == "up":                                                  # (folded, its elbow leans out over the corner)
        x0, y = x0 - .013 * v.length, y + .0035 * v.length
    if v.ramp == "down":
        far = c.reach()
        x0, y = min(x0, far[0]), max(y, -far[1])
    if v.side_ramp == "down":
        y = max(y, v.beam / 2 + q.long + .5)
    return x0 - .3, v.length / 2, y + .5, top + 5.5, v.draught


MODULE = Hull("carrier", "Car carrier's hull", _make, version=3, fine=1.75, normal=2.4, weight=.0, fields=(*FIXED, *FIELDS, *SHUT, *OWN), form=_form, fairleads=fairleads, clearway=lambda v: CR.clearway(corner(v), slot(v), v), ships=(100, 270), size=lambda v: (v.length, v.beam, v.depth), extent=_extent, rooms=_rooms,
              auto={**ONE.auto, "full": lambda f: .60, "middle": lambda f: .20, "tunnels": lambda f: 1, "fore": lambda f: .305 * f["length"], "fore_high": lambda f: .018 * f["length"], "sheer": lambda f: 0,
                    "aft": lambda f: 0, "aft_high": lambda f: 0, "cars_at": lambda f: round(f["draught"] + .025 * f["length"], 2), "quay": lambda f: round(max(1.6, .025 * f["length"] - 1.9), 1)})
