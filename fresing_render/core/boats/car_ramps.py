"""The ramps of a car carrier and what lies behind them (task 0890b; no Blender): the big one over the stern's cut corner in three hinged leaves, the small one in a slot of her side, both
folded up or down on a quay, with hinges, wires and the opening they close; and the lit car deck one looks into when one of them is down.

A leaf is drawn flat in its own frame (x out from its hinge, y across, z up; its driving side at z = 0) and set by angles: ``_chain`` puts each on the one before."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import manifold3d as m3
import numpy as np

from ..vehicles.kit import part
from ..vehicles.modular import small
from . import fit as F, plain as PL, ship_kit as K
from .hull import arrays
from .cabin import ccw
from .model import Move

E = np.array
LEAN = 87.0                                                             # how steep the big ramp stands when it is folded: it leans out a little, between its two arms
NICHE = 2.2                                                             # how deep the place is that the big ramp folds up into
STEEP = 10.0                                                            # degrees: a car drives over no leaf that stands steeper
FLAP, SIDE_FLAP = 1.0, .55                                              # how far the flaps at a ramp's end reach over its last leaf
KERB = .34                                                              # how far a leaf's side beams stand over what one drives on


# ------------------------------------------------------------------------------------------------- where they stand
@dataclass(frozen=True)
class Corner:
    """The stern's starboard corner, cut off: ``x``, ``y`` of the corner, ``turn`` of the ramp from the ship's middle line, length of the cut, width of the ramp, its hinge's height, where the
    cut begins, the top deck, the ramp's length, the quay's height."""
    x: float
    y: float
    turn: float
    face: float
    wide: float
    z: float
    low: float
    top: float
    long: float
    quay: float

    @property
    def out(self):
        return E([-math.cos(self.turn), -math.sin(self.turn), 0.0])

    @property
    def across(self):
        return E([math.sin(self.turn), -math.cos(self.turn), 0.0])

    @property
    def mid(self):
        a = E([self.x, self.y + self.face * math.cos(self.turn), 0.0])
        return a + self.across * self.face / 2

    @property
    def frame(self):
        return np.stack([self.out, self.across, [0, 0, 1.0]], 1)

    def leaves(self):
        return .55 * self.long, .31 * self.long, .14 * self.long

    @property
    def thick(self):
        """How deep the first leaf's side beams are at its end."""
        return .052 * self.leaves()[0] + .10

    def _down(self):
        """(lies on the quay, first leaf, the others against the level) in degrees: the first as near to level as it can be, its hinge under it stays off the quay, the flaps at the end lie on it."""
        l1, l2, l3 = self.leaves()
        d, quay = self.thick, self.quay
        a = np.radians(np.linspace(-STEEP, STEEP, 401))
        pin = self.z + l1 * np.sin(a) - (d + .10) * np.cos(a)
        b, ok = _reach(quay + LIES - pin, l2 + .05 + l3 + FLAP, d + .01)
        ok &= np.abs(b) <= math.radians(STEEP) + 1e-9
        ok &= pin - .22 >= quay + .10                                    # (the eyes of the hinge between them)
        x = _edge(self)
        ok &= self.z + x * np.sin(a) - (.75 * d + .25 * d * x / l1 + .05) * np.cos(a) >= quay + .02         # the quay's edge lies under the first leaf
        for q, z in ((l2, .66 * d + .05), (l2 + .05, .68 * d + .10)):   # the beams of the other two, from the pin
            ok &= pin + q * np.sin(b) + z * np.cos(b) >= quay
        if not ok.any():
            q = -STEEP if self.z > quay + 1.5 else STEEP                 # as far as it goes: it hangs over the quay, or points up at it
            return False, q, min(q, 0.0)
        low = quay + max(.09 * (l2 + l3), .052 * l1 + .48)
        z = min(max(self.z - .02 * l1, low), max(low, quay + .125 * (l2 + l3)))
        want = math.asin(np.clip((z - self.z) / l1, -.4, .4))
        i = int(np.argmin(np.where(ok, np.abs(a - want), 9.0)))
        return True, math.degrees(a[i]), math.degrees(b[i])

    def lies(self) -> bool:
        """Can it lie on this quay with no leaf steeper than ``STEEP``?"""
        return self._down()[0]

    def angles(self):
        """(first leaf, the bend to the second) in degrees when it is down."""
        _, a, b = self._down()
        return a, b - a

    def straight(self) -> float:
        """How steep it would be all along, in degrees."""
        return math.degrees(math.asin(np.clip((self.z - self.quay) / (self.long + FLAP), -1, 1)))

    def reach(self):
        return self.mid + self.out * (self.long + 1.2) + self.across * self.wide / 2 + E([0, 0, self.quay])


@dataclass(frozen=True)
class Slot:
    x: float
    y: float
    wide: float
    z: float
    low: float
    top: float
    long: float
    quay: float

    def _down(self):
        """(lies on the quay, its angle in degrees)"""
        q, ok = _reach(self.quay + LIES - self.z, self.long + SIDE_FLAP, -.09)
        ok = ok and abs(q) <= math.radians(STEEP) + 1e-9
        for x in (.98 + GAP, self.long):                                 # its beams, from where the quay's edge may be to their end
            deep = SIDE_THICK - (SIDE_THICK - .10) * x / self.long + .05
            ok = ok and self.z + x * math.sin(q) - deep * math.cos(q) >= self.quay
        return (True, math.degrees(q)) if ok else (False, -STEEP if self.z > self.quay + 1.0 else 0.0)

    def lies(self) -> bool:
        return self._down()[0]

    def angle(self):
        return self._down()[1]

    def straight(self) -> float:
        return math.degrees(math.asin(np.clip((self.z - self.quay) / (self.long + SIDE_FLAP), -1, 1)))


def why_not_down(label, ramp, deck, lo, hi) -> str:
    """Why this ramp cannot lie on its quay, in a sentence with the quays it does reach between ``lo`` and ``hi``; "" = it can."""
    if ramp.lies():
        return ""
    q = [round(float(h), 1) for h in np.arange(round(lo * 10), round(hi * 10) + 1) / 10 if replace(ramp, quay=float(h)).lies()]
    steep = ramp.straight()
    said = f"it would be {steep:.1f} degrees steep, {STEEP:g} is the most" if steep > STEEP else "the quay is too high for it" if ramp.quay > (q[-1] if q else deck - 1) else f"a leaf of it would be steeper than {STEEP:g} degrees"
    reach = "There is no quay it reaches from there" if not q else f"From there it reaches a quay of {q[0]:g} m" if q[0] == q[-1] else f"From there it reaches a quay of {q[0]:g} to {q[-1]:g} m"
    return f"From a car deck {deck:.1f} m over the water the {small(label)} cannot lie on a quay {ramp.quay:.1f} m high: {said}. {reach}"


LIES = .02                                                              # the flaps' lower edge over the quay
GAP = 1.0                                                               # the least there is between her side and the quay's edge
SIDE_THICK = .62                                                        # how deep the side ramp's beams are at its hinge


def _reach(h, x, z):
    """The angle at which the point (x, z) of a leaf comes ``h`` over its hinge, and whether there is one."""
    q = np.asarray(h) / math.hypot(x, z)
    return np.arcsin(np.clip(q, -1, 1)) - math.atan2(z, x), np.abs(q) <= 1


def _edge(C) -> float:
    """Where the quay's edge first comes under the big ramp, from its hinge."""
    out = -(C.mid + C.across * C.wide / 2)[1] + C.y                     # how far that corner of its hinge lies inside her side (+ = outside)
    return float(np.clip((GAP - out) / math.sin(C.turn), 0, C.leaves()[0]))


# ------------------------------------------------------------------------------------------------- a leaf
def _turn(q):
    """About y, so that +x goes up."""
    c, s = math.cos(math.radians(q)), math.sin(math.radians(q))
    return E([[c, 0, -s], [0, 1.0, 0], [s, 0, c]])


def _girder(name, mat, l, z0, z1, a, b, y, t, node):
    """An upright plate along x: its foot from z0 to z1, its top from a to b."""
    P = ccw([(0, z0), (l, z1), (l, b), (0, a)])
    V, T = arrays(m3.CrossSection([P]).extrude(t).rotate([90, 0, 0]).translate([0, y + t / 2, 0]))
    return part(name, mat, V, T, 25, node=node)


def leaf(l, w, d0, d1, node, mat="casing", foot=False, flaps=0.0) -> list:
    """One leaf: the plate one drives on with its grips, two high side beams, beams under it both ways."""
    out = [PL.slab("RAMP PLATE", "grit", .02, l - .02, -w / 2 + .1, w / 2 - .1, -.07, 0, 0, node)]
    kerb = KERB if not foot else .12
    out += [_girder("RAMP BEAM", mat, l, -d0, -d1, kerb, kerb * (.35 if foot else 1), s * (w / 2 - .12), .24, node) for s in (-1, 1)]
    if K.light():
        if foot or flaps:
            out.append(PL.slab("RAMP FLAP", "winch", l - .1, l + (flaps or FLAP), -w / 2 + .3, w / 2 - .3, -.09, -.03, 0, node))
        return out
    if not foot:
        out += [_girder("RAMP RIB", mat, l, -.92 * d0, -.92 * d1, -.06, -.06, y, .05, node) for y in np.linspace(-w / 2, w / 2, 3 if PL.plain() else 6)[1:-1]]
        n = max(2, round(l / (2.6 if PL.plain() else 1.3)))
        for i in range(n):
            x = (i + .5) * l / n
            d = d0 + (d1 - d0) * x / l
            out.append(PL.slab("RAMP CROSS", mat, x - .05, x + .05, -w / 2 + .2, w / 2 - .2, -.80 * d, -.06, 0, node))
        for s in (-1, 1):                                               # a flange along the lower edge
            q = s * (w / 2 - .12)
            V = E([(0, q - .26, -d0), (l, q - .26, -d1), (l, q + .26, -d1), (0, q + .26, -d0)])
            out.append(part("RAMP FLANGE", mat, *arrays(m3.Manifold.hull_points([tuple(p) for p in np.concatenate([V, V - [0, 0, .05]])])), 25, node=node))
    if foot or flaps:                                                   # flaps that lie on whatever the quay is like
        n = 5 if foot else 3
        for i in range(n):
            y = (i + .5) / n * (w - .5) - (w - .5) / 2
            out.append(PL.slab("RAMP FLAP", "winch", l - .1, l + (flaps or FLAP), y - (w - .5) / n / 2 + .04, y + (w - .5) / n / 2 - .04, -.09, -.03, .01, node))
    if not PL.plain():                                                  # grips across the two lanes, worn plates between
        P = []
        for x in np.arange(.35, l - .2, .42):
            for s in (-1, 1):
                P.append(m3.Manifold.cube([.06, w / 2 - .55, .022]).translate([x, .22 if s > 0 else -w / 2 + .33, -.002]))
        V, T = arrays(m3.Manifold.batch_boolean(P, m3.OpType.Add))
        out.append(part("RAMP GRIP", "grit", V, T, 20, node=node))
    # stripes at both ends of its side beams
    h = .5
    for s in (-1, 1):
        for x0, x1 in ((.1, 1.3), (l - 1.3, l - .1)):
            n = 4 if not PL.plain() else 2
            for i in range(n):
                a = x0 + (x1 - x0) * i / n
                y = s * (w / 2 + .002)
                k = kerb if not foot else .04
                out.append(PL.slab("RAMP STRIPE", ("yellow", "black")[i % 2], a, a + (x1 - x0) / n, y - .006, y + .006, k - min(h, k + .8 * d1), k - .02, 0, node))
    return out


def _hinge(w, node, n=5, r=.17) -> list:
    """A hinge pin with its eyes, along y."""
    if K.light():
        return []
    out = [PL.cyl("RAMP PIN", "steel", (0, -w / 2 + .2, 0), (0, w / 2 - .2, 0), .6 * r, 12, node)]
    return out + [PL.slab("RAMP EYE", "casing", -r * 1.3, r * 1.3, y + g - .05, y + g + .05, -r * 1.3, r * 1.3, .04, node) for y in np.linspace(-w / 2 + .6, w / 2 - .6, n) for g in (-.16, .16)]


def _set(parts, R, t):
    return [p.moved(R, t, node=p.node) for p in parts]


def _drop(hub, end, radius, r):
    # Tangent in the wheel plane. A small fleet angle is taken by the eye.
    dx, _, dz = end - hub
    length = math.hypot(dx, dz)
    t = radius / length
    radial = (t * E([dx, 0, dz]) + math.sqrt(1 - t * t) * E([-dz, 0, dx])) / length
    return _wire(hub + radius * radial, end, r)


def _wire(a, b, r=.028):
    return PL.tube("RAMP WIRE", "steel", [a, b], r, 5 if PL.plain() else 7)


# ------------------------------------------------------------------------------------------------- the big one
def quarter(C: Corner, v, M, parts, many, moves, lamps):
    """Cuts the corner off and hangs the ramp in it. -> the hull"""
    R, O = C.frame, C.mid
    poly = [O + C.across * s * (C.face / 2 + (.0 if s < 0 else .0)) + C.out * d for s, d in ((-1, 0), (1, 0), (1, 30), (-1, 30))]
    M = M - m3.CrossSection([ccw([tuple(p[:2]) for p in poly])]).extrude(C.top - C.low + 20).translate([0, 0, C.low])
    half = C.wide / 2 + 1.9                                             # the niche it folds up into, open to the sky
    M = M - m3.CrossSection([ccw([tuple((O + C.across * y + C.out * d)[:2]) for y, d in ((-half, -NICHE), (half, -NICHE), (half, 1), (-half, 1))])]).extrude(C.top - C.z + 9).translate([0, 0, C.z + .22])
    l1, l2, l3 = C.leaves()
    w, d = C.wide, C.thick
    down = v.ramp == "down"
    up1, up2 = LEAN, -181.0
    q1, q2 = C.angles() if down else (up1, up2)
    dn1, dn2 = C.angles()
    out, H = [], E([.62, 0, C.z])
    # the three leaves, each in the frame of the one before
    R1 = _turn(q1)
    A1 = lambda ps: _set(ps, R1, H)                                                                                         # noqa: E731
    out += A1(leaf(l1, w, .75 * d, d, "ramp_1") + _hinge(w, "ramp_1"))
    P1, P2 = E([l1, 0, -(d + .10)]), E([0, 0, -(d + .10)])
    R2 = R1 @ _turn(q2)
    t2 = H + R1 @ P1 - R2 @ P2
    w2 = w - .15
    out += _set(leaf(l2, w2, d, .34 * d, "ramp_2"), R2, t2) + _set(_hinge(w2, "ramp_2"), R2, t2 + R2 @ P2)
    t3 = t2 + R2 @ E([l2 + .05, 0, 0])
    out += _set(leaf(l3, w2, .32 * d, .05, "ramp_3", foot=True), R2, t3)
    lip = lambda l, node: [PL.slab("RAMP FLAP", "steel", l - .12, l + .20, -w2 / 2 + .3, w2 / 2 - .3, .0, .022, 0, node)]                 # noqa: E731  (over the gap between two leaves, for the wheels)
    out += A1(lip(l1, "ramp_1")) + _set(lip(l2, "ramp_2"), R2, t2)
    if not K.light():
        # the leg that holds the first leaf's end over the quay, a man's walk with a rail at its side, lamps along the beams
        z = (R1 @ E([l1 - 1.2, 0, -d]) + H)[2] - C.quay if down else 0
        for s in (-1, 1):
            p = E([l1 - 1.2, s * (w / 2 - .5), -d])
            if down and z > .25:
                a = R1 @ p + H
                out += [PL.cyl("RAMP LEG", "casing", tuple(a + [0, 0, .3]), (a[0], a[1], C.quay + .1), .16, 12, "ramp_1"), PL.cyl("RAMP LEG FOOT", "steel", (a[0], a[1], C.quay + .02), (a[0], a[1], C.quay + .10), .38, 14, "ramp_1")]
            for x in np.arange(1.6, l1 - 1, 3.6):
                out += A1([PL.slab("RAMP LAMP", "white", x, x + .22, *sorted((s * (w / 2 - .30), s * (w / 2 - .24))), .16, .24, 0, "ramp_1")])
    if down:                                                            # the flap over the gap at the hinge: wheels roll over it (task 0890f)
        V = E([(x, y, z + q) for x, z in ((-.30, C.z + .235), (.66, C.z + .125)) for y in (-w / 2 + .30, w / 2 - .30) for q in (-.03, 0)])
        out.append(part("RAMP FLAP", "steel", *arrays(m3.Manifold.hull_points([tuple(p) for p in V])), 25))
    # what holds it: a frame round the doorway, two posts with sheaves over the top deck, a beam between them, winches behind
    g, zt = w / 2 + .75, C.top + max(2.7, .021 * v.length)
    if K.light():
        out += [PL.slab("RAMP POST", "casing", -.6, .3, s * g - .35, s * g + .35, C.z - 1.5, zt, 0) for s in (-1, 1)]
    else:
        for s in (-1, 1):
            out += [PL.slab("RAMP POST", "casing", -.75, .42, s * g - .34, s * g + .34, C.z - 1.5, C.top + .1, .03)]
            V = E([(x, s * g + q, z) for q in (-.30, .30) for x, z in ((-1.5, C.top - .1), (.40, C.top - .1), (.40, zt), (-.35, zt))])      # its arm over the deck, tapering to the sheaves
            out.append(part("RAMP POST", "casing", *arrays(m3.Manifold.hull_points([tuple(p) for p in V])), 25))
            out += [PL.slab("RAMP POST PLATE", "casing", -.6, .55, s * g - q - .03, s * g - q + .03, zt - .75, zt + .15, .02) for q in (-.32, .32)]
            out += [PL.cyl("SHEAVE", "steel", (.12, s * g - q, zt - .15), (.12, s * g - q + .12, zt - .15), .36, 20) for q in (.18, .06, -.06)]
            out += [PL.slab("STAY", "casing", -2.6, -.6, s * g - .06, s * g + .06, C.top, C.top + .25, 0), PL.tube("STAY", "casing", [(-3.2, s * g, C.top + .1), (-.6, s * g, zt - .5)], .12, 8)]
            n = 7
            for i in range(n):                                          # stripes on the posts at the height of a driver's eyes
                z0 = C.z + .2 + i * .42
                out.append(PL.slab("RAMP STRIPE", ("yellow", "black")[i % 2], .418, .432, s * g - .34, s * g + .34, z0, z0 + .42, 0))
            wz = C.top
            out += [PL.slab("WINCH BED", "gear", -5.2, -3.4, s * (g - .50) - 1.0, s * (g - .50) + 1.0, wz, wz + .22, .02), PL.cyl("WINCH DRUM", "winch", (-4.3, s * (g - .50) - .7, wz + .85), (-4.3, s * (g - .50) + .7, wz + .85), .42, 18),
                    *[PL.cyl("WINCH FLANGE", "winch", (-4.3, s * (g - .50) + q - .04, wz + .85), (-4.3, s * (g - .50) + q + .04, wz + .85), .66, 20) for q in (-.72, .72)], PL.rbox("WINCH GEAR", "gear", (.8, .5, .8), (-4.3, s * (g - .50) + 1.0, wz + .7), .06, 1)]
            if v.wires == "yes":
                # Upper common tangent from the drum to the inboard wheel.
                span = E([4.42, 0, zt - .15 - (wz + .85)])
                run = np.linalg.norm(span)
                normal = (.42 - .36) / run
                up = normal * span / run + math.sqrt(1 - normal ** 2) * E([-span[2], 0, span[0]]) / run
                drum = E([-4.3, s * (g - .12), wz + .85])
                out.append(_wire(drum + .42 * up, drum + span + .36 * up))
        out += [PL.slab("RAMP HEAD", "casing", -1.4, -.7, -g, g, C.top, C.top + .55, .04)]
        out += [PL.slab("DOOR HEAD", "casing", -.10, .42, -g + .3, g - .3, C.z + 5.3, C.z + 5.75, .03), PL.slab("SILL", "casing", -.10, .50, -w / 2 - .3, w / 2 + .3, C.z - .75, C.z - .20, .03)]
        zs = np.arange(C.z + 6.6, C.top - .8, 2.4)                       # the niche's walls: frames both ways, a ladder with its landing on each side
        out += [PL.slab("NICHE FRAME", "topside", -NICHE - .02, -NICHE + .34, -half + .02, half - .02, z - .05, z + .05, 0) for z in zs]
        out += [PL.slab("NICHE FRAME", "topside", -NICHE - .02, -NICHE + .22, y - .04, y + .04, C.z + 5.8, C.top - .1, 0) for y in np.linspace(-half + .7, half - .7, 5 if PL.plain() else 9)]
        out.append(PL.slab("NICHE HEAD", "casing", -NICHE - .02, -NICHE + .45, -half + .02, half - .02, C.z + 5.45, C.z + 5.8, .02))
        for s in (-1, 1):
            out += [PL.slab("NICHE FRAME", "topside", -NICHE, -.12, *sorted((s * (half + .02), s * (half - .26))), z - .05, z + .05, 0) for z in zs]
            y, zl = s * (half - .34), float(zs[len(zs) // 2]) if len(zs) else C.top - 3
            out += F.ladder((-1.05, y, C.z + .3), (-1.05, y, C.top + 1.0)) + [PL.slab("NICHE LANDING", "steel", -NICHE + .34, -.95, *sorted((s * (half - .02), s * (half - .95))), zl + .06, zl + .10, 0)]
            many += K.guard([tuple(R @ E([x, q, C.top]) + O) for x, q in ((-NICHE - .2, s * (g - 1.9)), (-NICHE - .2, s * .4))]) if g > 3.2 else []
        for y in np.linspace(-w / 2 + .5, w / 2 - .5, 6):
            out.append(PL.slab("SILL BRACKET", "casing", -.05, .62, y - .03, y + .03, C.z - 1.35, C.z - .22, 0))
        if not down:                                                    # the door behind it, seen past the ramp's edges
            out += [PL.slab("RAMP DOOR", "casing", -NICHE - .02, -NICHE + .10, -w / 2 + .1, w / 2 - .1, C.z, C.z + 5.3, 0)] + [PL.slab("RAMP DOOR RIB", "casing", -NICHE + .08, -NICHE + .28, y - .04, y + .04, C.z + .1, C.z + 5.25, 0) for y in np.linspace(-w / 2 + .5, w / 2 - .5, 5 if PL.plain() else 9)]
        for s in (-1, 1):
            at = tuple(R @ E([.2, s * (g - .1), zt - .9]) + O)
            aim = R @ E([.75, -s * .1, -.65])
            many_parts = []
            lamps.append(F.flood(many_parts, f"flood.ramp.{s}", at, tuple(aim), .5, .4))
            parts += many_parts
    if v.wires == "yes":
        for s in (-1, 1):
            e = R1 @ E([.90 * l1, s * (w / 2 + .02), KERB + .05]) + H
            top = E([.42, s * g, zt - .15])
            # Each drop runs in its own sheave plane, tangent on the outboard side.
            hub = top - [.30, 0, 0]
            lanes = (-.12, 0., .12) if not PL.plain() else (-s * .12,)
            for lane in lanes:
                out.append(_drop(hub + [0, lane, 0], e + [0, lane, 0], .36, .028))
            if not K.light():
                out += [PL.rbox("WIRE BLOCK", "yellow", (.5, .46, .5), tuple(e), .06, 1, "ramp_1")]
    parts += _set(out, R, O)
    ax = tuple(float(q) for q in -C.across)
    at1 = R @ H + O
    at2 = R @ (H + R1 @ P1) + O
    at3 = R @ t3 + O
    moves["ramp_1"] = Move(tuple(at1), ax, "turn", *sorted((0.0, (up1 - dn1 if down else dn1 - up1))), title="Ramp, first leaf")
    moves["ramp_2"] = Move(tuple(at2), ax, "turn", *sorted((0.0, (up2 - dn2 if down else dn2 - up2))), on="ramp_1", title="Ramp, second leaf")
    moves["ramp_3"] = Move(tuple(at3), ax, "turn", -25, 25, on="ramp_2", title="Ramp, foot")
    return M


# ------------------------------------------------------------------------------------------------- the small one
def side(Q: Slot, v, M, parts, many, moves, lamps):
    """The slot in her starboard side and the ramp in it."""
    deep = 1.75
    M = M - m3.Manifold.cube([Q.wide, deep + 9, Q.top - Q.low]).translate([Q.x - Q.wide / 2, Q.y - 9, Q.low])
    R, O = E([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), E([Q.x, Q.y, 0.0])                                                   # x out to starboard, y forward
    w, d, down = Q.wide - .75, SIDE_THICK, v.side_ramp == "down"
    q = Q.angle() if down else 90.5
    H, R1 = E([-.98, 0, Q.z]), _turn(q)
    out = _set(leaf(Q.long, w, d, .10, "side_ramp", "upper", flaps=SIDE_FLAP) + _hinge(w, "side_ramp", 4, .13), R1, H)
    if not K.light():
        out.append(PL.slab("SILL PLATE", "winch", -deep, -.98 + .16, -w / 2 + .1, w / 2 - .1, Q.z + .03, Q.z + .07, 0))              # (over the hinge)
        n = max(3, round((Q.top - Q.low) / 2.2))
        for s in (-1, 1):                                               # its guides, brackets, a ladder in the corner
            out += [PL.slab("SLOT GUIDE", "gear", -.42, -.06, s * (Q.wide / 2 - .14) - .10, s * (Q.wide / 2 - .14) + .10, Q.low, Q.top, .02)]
            out += [PL.slab("SLOT RIB", "topside" if z < .36 * Q.top else "brow", -deep, -deep + .5, s * (Q.wide / 2 - .05) - .05, s * (Q.wide / 2 - .05) + .05, z - .05, z + .05, 0) for z in np.linspace(Q.low + .4, Q.top - .4, n)]
        out += [PL.slab("SLOT HEAD", "gear", -1.3, -.5, -Q.wide / 2, Q.wide / 2, Q.top - .55, Q.top - .10, .03)] + [PL.cyl("SHEAVE", "steel", (-.62, s * (w / 2 + .065) - .06, Q.top - .7), (-.62, s * (w / 2 + .065) + .06, Q.top - .7), .28, 18) for s in (-1, 1)]
        for i in range(8):
            z0 = Q.z + .1 + .35 * i
            out += [PL.slab("RAMP STRIPE", ("yellow", "black")[i % 2], -.055, -.045, s * (Q.wide / 2 - .14) - .10, s * (Q.wide / 2 - .14) + .10, z0, z0 + .35, 0) for s in (-1, 1)]
        if not down:
            out.append(PL.slab("SIDE DOOR", "brow", -deep - .02, -deep + .06, -w / 2 + .1, w / 2 - .1, Q.z, Q.z + 3.7, 0))
    if v.wires == "yes":
        for s in (-1, 1):
            # A padeye on the outside of the beam keeps the fall in the
            # narrow gap between the moving kerb and the fixed slot guide.
            y = s * (w / 2 + .065)
            e = R1 @ E([(.86 if down else .97) * Q.long, y, KERB - .08]) + H
            out.append(_drop(E([-.62, y, Q.top - .7]), e, .28, .02))
            out.append(PL.cyl("RAMP EYE", "steel", e - [0, s * .09, 0], e + [0, s * .04, 0],
                              .085, 10, "side_ramp"))
    parts += _set(out, R, O)
    moves["side_ramp"] = Move(tuple(R @ H + O), (-1.0, 0, 0), "turn", *sorted((0.0, 90.5 - Q.angle() if down else Q.angle() - 90.5)), title="Side ramp")
    return M


# ------------------------------------------------------------------------------------------------- behind them
class Room:
    """What is hollow: ``solid`` to take out of the hull, ``holds(points)`` = which of them lie on its walls."""

    def __init__(self):
        self.solid, self.boxes = m3.Manifold(), []

    def add(self, poly, z0, z1):
        P = ccw([tuple(p) for p in poly])
        self.solid = self.solid + m3.CrossSection([P]).extrude(z1 - z0).translate([0, 0, z0])
        self.boxes.append((P, z0, z1))

    def holds(self, c, e=.02):
        got = np.zeros(len(c), bool)
        for P, z0, z1 in self.boxes:
            d = np.roll(P, -1, 0) - P
            n = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
            got |= (c[:, 2] > z0 - e) & (c[:, 2] < z1 + e) & ((c[:, None, :2] - P[None]) * n[None]).sum(2).max(1).__lt__(e)
        return got


HIGH = 4.9                                                              # the strong deck's free height


def car_deck(f, C: Corner, Q: Slot, v, opens, z, parts, many) -> Room:
    """The strong car deck behind the ramps that are down: walls with frames, beams and pipes under the ceiling, lamps in rows, pillars, lanes, cars nose to tail."""
    room = Room()
    zones = []
    if "ramp" in opens:
        x0, x1 = C.x + 1.0, C.x + min(.27 * f.length, 52.0)
        b = min(f.side(x, z + 1) for x in np.linspace(x0, x1, 9)) - .9
        # the corner's cut and the niche, .7 m further in: walls keep a thickness
        a, e = C.mid - C.out * (NICHE + .7) - C.across * 60, C.mid - C.out * (NICHE + .7) + C.across * 60
        c = m3.CrossSection([[(x0, -b), (x1, -b), (x1, b), (x0, b)]])
        cut = m3.CrossSection([ccw([tuple(p[:2]) for p in (a, e, e + C.out * 90, a + C.out * 90)])])
        zones.append(((c - cut).to_polygons()[0], x0, x1, b))
        O = C.mid
        room.add([(O + C.across * s * (C.wide / 2 - .05) + C.out * d)[:2] for s, d in ((-1, -NICHE - 1.1), (1, -NICHE - 1.1), (1, 1.0), (-1, 1.0))], z - .03, z + 4.8)
    if "side" in opens and not (zones and Q.x + 3 < zones[0][2]):
        x0, x1 = Q.x - 13, Q.x + 13
        b = min(f.side(x, z + 1) for x in (x0, x1)) - .9
        zones.append((E([(x0, -b + 1.6), (x1, -b + 1.6), (x1, b), (x0, b)]), x0, x1, b))
    if "side" in opens:
        w = Q.wide / 2 - .5
        room.add([(Q.x - w, Q.y + 1.5), (Q.x + w, Q.y + 1.5), (Q.x + w, Q.y + 3.2), (Q.x - w, Q.y + 3.2)], z - .03, z + 3.6)
    for poly, x0, x1, b in zones:
        room.add(poly, z - .03, z + HIGH)
        _fill(poly, x0, x1, b, C if "ramp" in opens else None, Q, v, z, parts, many)
    return room


def _in_a_door(C, Q, v, x, y, r=.25) -> bool:
    return (C is not None and abs((E([x, y, 0]) - C.mid) @ C.across) < C.wide / 2 + r and _before(C, x, y) < 8) or (v.side_ramp == "down" and abs(x - Q.x) < Q.wide / 2 + r and y < 0)


def _in_the_way(C, Q, v, x, y, r=.45) -> bool:
    """Would something ``r`` broad stand where the cars drive in: behind a doorway, as broad as it, 14 m deep?"""
    if C is not None:
        a, d = (E([x, y, 0]) - C.mid) @ C.across, _before(C, x, y)
        if d < NICHE + 3.5 or d < 17.0 and abs(a) < C.wide / 2 + r:
            return True
    return v.side_ramp == "down" and abs(x - Q.x) < Q.wide / 2 + r and y < Q.y + 14.0


def _fill(poly, x0, x1, b, C, Q, v, z, parts, many):
    from .ship_parts import heavy_hull as H
    zc, P = z + HIGH, ccw(E(poly))

    def free(x, y, gap):
        """Is there room for ``gap`` metres round a point?"""
        d = np.roll(P, -1, 0) - P
        n = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
        return float(((E([x, y]) - P) * n).sum(1).max()) < -gap
    flat = m3.CrossSection([P])
    V, T = arrays(flat.offset(-.02, m3.JoinType.Miter).extrude(.02).translate([0, 0, z - .02]))
    parts.append(part("CAR DECK", "deck", V, T, 30))
    out = []

    def across(x):                                                      # the room's breadth at x
        q = flat ^ m3.CrossSection([[(x - .01, -99), (x + .01, -99), (x + .01, 99), (x - .01, 99)]])
        u = q.bounds()
        return u[1], u[3]
    xs, tubes = np.arange(x0 + 1.0, x1 - .3, 3.2), []
    for x in xs:                                                        # beams under the ceiling, a frame down each wall
        y0, y1 = across(x)
        out.append(PL.slab("CEILING BEAM", "lining", x - .08, x + .08, y0, y1, zc - .48, zc + .02, 0))
        out += [PL.slab("WALL FRAME", "lining", x - .06, x + .06, *sorted((y, y + s * .30)), z, zc - .4, 0) for y, s in ((y0, 1), (y1, -1)) if not _in_a_door(C, Q, v, x, y + s * .15)]
        n = max(2, round((y1 - y0) / 4.2))
        for i in range(n):
            y = y0 + (i + .5) / n * (y1 - y0)
            tubes.append((float(x + 1.55), float(y), float(zc - .26), 0.0))
    y0, y1 = -b + .5, b - .5
    for i, (y, r, mat) in enumerate(((y1 - .5, .09, "red"), (y1 - .9, .06, "steel"), (y0 + .5, .11, "white"), (0.35, .22, "steel"), (-.2, .05, "red"))):
        xa = x0 + .5 if y > -.3 * b else next((x for x in np.arange(x0 + .5, x1, .5) if free(x, y, .4)), x1)
        out.append(PL.tube("DECK PIPE", mat, F.deck_run([(xa, y, zc - .76), (x1 - .1, y, zc - .76)], zc), r, 8))
    rows = [(s * .34 * b) for s in (-1, 1)]
    for y in rows:                                                      # pillars, striped at their feet, numbered
        for i, x in enumerate(np.arange(x1 - 4.0, x0 + 2, -9.6)):
            if not free(x, y, 1.2) or _in_the_way(C, Q, v, x, y):
                continue
            out.append(PL.slab("PILLAR", "lining", x - .20, x + .20, y - .20, y + .20, z, zc - .4, .03))
            out += [PL.slab("RAMP STRIPE", ("yellow", "black")[k % 2], x - .215, x + .215, y - .215, y + .215, z + .1 + .28 * k, z + .1 + .28 * (k + 1), 0) for k in range(5)]
            if not PL.plain():
                out += H.decal(lambda a, h, x=x, y=y: ((x - .20, y - a, z + 2.0 + h), (-1, 0, 0)), H.lettering(f"{i + 3}", .34)[0], name="PILLAR NUMBER")
    pitch, lane, taken, dashes, tris = 5.10, 2.30, [], [], []
    n = int((2 * b - 1.6) / lane)
    for j in range(n):
        y = (j - (n - 1) / 2) * lane
        for x in np.arange(x0 + 1, x1 - 2, 4.0):
            if free(x + 1, y - lane / 2, 1.2):
                k, q = 4 * len(dashes), y - lane / 2
                dashes.append([(x, q - .05, z + .012), (x + 2, q - .05, z + .012), (x + 2, q + .05, z + .012), (x, q + .05, z + .012)])
                tris += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        if any(abs(y - q) < 1.15 for q in rows):
            continue
        for i, x in enumerate(np.arange(x1 - 3.0, x0 + 2, -pitch)):
            if v.cars == "none" or (v.cars == "half" and (y < 0 or i > 5)) or not free(x, y, 1.0) or not free(x - 2.4, y, .95) or not free(x + 2.3, y, .95):
                continue
            if C is not None and _before(C, x, y) < 14.5 and y < .45 * b:                                              # the way in stays open
                continue
            if v.side_ramp == "down" and abs(x - Q.x) < Q.wide / 2 + 2.6:
                continue
            taken.append((x, y))
    if dashes:
        out.append(part("LANE", "mark", np.concatenate(dashes), E(tris), 30))
    many += [("deck_tube", {}, tubes)]
    from .steel_house import pick
    kinds, tones = ("hatch", "suv", "saloon", "suv", "estate", "small"), ("white", "silver", "anthracite", "silver", "white", "night_blue", "red", "anthracite", "steel_blue")
    got = {}
    for i, (x, y) in enumerate(taken):
        k = kinds[int(pick(int(y * 7), 5) * len(kinds))]                # one model stands together, its colours mixed
        t = tones[int(pick(int(x * 10), int(y * 10), 9) * len(tones))]
        got.setdefault((k, t), []).append((x, y, z, 0.0))
    many += [("parked_car", {"kind": k, "tone": t}, P_) for (k, t), P_ in got.items()]
    if C is not None and v.cars != "none" and v.ramp == "down" and v.wires == "yes":       # one drives in; in a film the ramp moves and others drive (task 0890f)
        q1, _q2 = C.angles()
        for d, k, t in ((6.0, "suv", "steel_blue"), (-6.0, "hatch", "white")):
            p = C.mid + C.out * d
            many.append(("parked_car", {"kind": k, "tone": t}, [(float(p[0]), float(p[1]), (C.z + math.tan(math.radians(q1)) * d + .02) if d > 0 else z, math.atan2(-C.out[1], -C.out[0]))]))
    parts += out


def clearway(C: Corner, Q: Slot, v) -> list:
    """The space over the ramps that are down, where cars drive: no rope may hang there."""
    out = []
    if v.ramp == "down":
        out.append(PL.slab("CLEARWAY", "dark", -1.0, C.long + 6, -C.wide / 2 - .3, C.wide / 2 + .3, C.quay - .5, C.z + 5.2, 0).moved(C.frame, C.mid))
    if v.side_ramp == "down":
        out.append(PL.slab("CLEARWAY", "dark", Q.x - Q.wide / 2, Q.x + Q.wide / 2, Q.y - Q.long - 5, Q.y + .2, Q.quay - .5, Q.z + 4.4, 0))
    return out


def _before(C, x, y) -> float:
    """How far inside the cut corner's plane a point lies."""
    return float(-(E([x, y, 0]) - C.mid) @ C.out)
