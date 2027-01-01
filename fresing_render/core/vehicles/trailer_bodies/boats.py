"""What holds a boat upright on its trailer (task 0884h): arms with pads, long padded bunks, guide posts. The keel carries the boat; everything here fits itself to
the hull that is on the trailer (``boat_fit``), also one the user brought. x = 0 the frame's front, z = 0 what the keel stands on."""
from __future__ import annotations

import math

import numpy as np

from .. import boat_fit as BF
from ..kit import tube
from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench, Door, opened, rbox
from ..trailer_frame import Body

BACK = .28                               # how far a pad draws back
_ASK = ("boat", "beams", "wide", "seat", "ahead", "axles", "tyre_r", "floor", "pulled", "load_box")


def _boat(v):
    """(key, its bow's place from the frame's front) or (None, 0)."""
    return (v.boat[0], v.boat[1] + v.ahead) if v.boat else (None, 0.0)


def hasattr_(v, n):
    return n in v._got


def _wheels(v):
    return [(a + v.ahead - v.tyre_r - .14, a + v.ahead + v.tyre_r + .14) for a in v.axles]


def _places(v, n):
    """Pairs of pads: [(d from the frame's front, (y, z) on the hull or None, normal)]."""
    a, b = v.seat[0] + v.ahead + .15, v.seat[1] + v.ahead - .15
    key, at = _boat(v)
    if key is None:
        n = int(n or max(2, round((b - a) / 2.8)))
        ds = BF.pairs(b, a, b, _wheels(v), n)
        return [(d, None, None) for d in ds]
    out = []
    for d in BF.pairs(BF.hull(key).long, a - at, b - at, [(p - at, q - at) for p, q in _wheels(v)], n):
        got = BF.held(key, d, v.wide / 2 + .75)
        if got is not None:
            out.append((d + at, *got))
    return out


def _bulge(v, d, y, z, n, big):
    """How far the hull stands out over the plane of a pad at (y, z): the pad draws back so much, less what its rubber gives."""
    key, at = _boat(v)
    if key is None:
        return 0.0
    ny, nz = n
    A, B = np.meshgrid(np.linspace(-.5, .5, 5) * big[0], np.linspace(-.5, .5, 5) * big[1])
    ys, zs = y - nz * B.ravel(), z + ny * B.ravel()
    u = BF.hull(key).under(d - at + A.ravel(), ys)
    return float(max(0.0, ((zs - u) * -nz)[u < 90].max(initial=0.0) - .010))


def _pad(s, node, d, y, z, n, big, hydraulic):
    """A pad lying on the hull at (y, z), its back a ball joint: (where the arm ends)."""
    ny, nz = n
    if abs(nz) > .05:
        k = _bulge(s.v, d, y, z, n, big)
        y, z = y + ny * k, z + nz * k
    a = math.atan2(ny, -nz)                                           # how far it leans out
    c, q = math.cos(a), math.sin(a)
    R = np.array([[1, 0, 0], [0, c, -q], [0, q, c]])
    long, high = big
    at = lambda k: (s.x(d), y + ny * k, z + nz * k)                   # noqa: E731
    for name, mat, size, k, r in (("PAD", "rubber", (long, high, .05), .027, .014), ("PAD BACK", "steel" if hydraulic else "galv", (long * .86, high * .80, .014), .059, .004)):
        s.add(rbox(name, mat, size, (0, 0, 0), r, 2 if s.near and name == "PAD" else 0, node).moved(R, at(k)))
    if s.near:
        s.add(rbox("PAD JOINT", "castiron", (.09, .09, .05), (0, 0, 0), .012, 1, node).moved(R, at(.085)))
    return y + ny * .11, z + nz * .11


def _arm(s, v, node, d, base, hit, n, hydraulic, big):
    """One left arm from the beam to the pad: a tube on the beam, a screw or a ram in it, the pad. What moves is ``node``; its door."""
    look = "body"
    y, z = hit
    e = _pad(s, node, d, y, z, n, big, hydraulic)
    b = base
    L = math.hypot(e[0] - b[0], e[1] - b[1])
    u = ((e[0] - b[0]) / L, (e[1] - b[1]) / L)
    on = lambda k: (d, b[0] + u[0] * k, b[1] + u[1] * k)              # noqa: E731
    m, back = L * .56, min(BACK, L * .40)
    r = .052 if hydraulic else .042
    s.tube("ARM TUBE", look, [on(-.02), on(m)], r, v.pick(18, 12, 6))
    s.box("ARM FOOT", look, (d - .10, d + .10), (b[0] - .075, b[0] + .05), (b[1] - .11, b[1] + .03), .010, 1)
    if hydraulic:
        s.tube("ARM ROD", "chrome", [on(m - back), (d, *e)], .030, v.pick(16, 10, 5), node=node)
        if s.near:
            s.tube("ARM COLLAR", "black", [on(m - .03), on(m + .02)], r + .009, 14)
            s.tube("ARM HOSE", "black", [on(m * .9), (d + .09, b[0] + u[0] * m * .6 + .03, b[1] + u[1] * m * .6), (d + .10, b[0], b[1] + .02)], .010, 6)
    else:
        s.tube("ARM SCREW", "galv", [on(m - back), (d, *e)], .024, v.pick(14, 10, 5), node=node)
        if s.near:                                                    # the nut with its two handles
            s.tube("ARM NUT", "castiron", [on(m), on(m + .05)], .046, 8)
            s.tube("ARM HANDLE", "galv", [(d - .19, *on(m + .025)[1:]), (d + .19, *on(m + .025)[1:])], .011, 8)
    return Door((s.x(d), *b), "slide", (0.0, -u[0] * back, -u[1] * back))


def _mirror(s, k0, node):
    """Everything drawn since ``k0`` also on the other side; the node of the right one."""
    for q in s.m.parts[k0:]:
        s.m.parts.append(q.mirrored(node=q.node[:-1] + "r") if q.node == node else q.mirrored())
    p = s.m.doors[node]
    s.m.doors[node[:-1] + "r"] = Door((p.pivot[0], -p.pivot[1], p.pivot[2]), "slide", (p.far[0], -p.far[1], p.far[2]))


def _keel(key, d):
    """How high a block under the keel at ``d`` (behind the bow) is: the lowest of the boat over it."""
    if key is None:
        return 0.0
    A, B = np.meshgrid(np.linspace(-.12, .12, 5), np.linspace(-.20, .20, 5))
    return max(0.0, float(BF.hull(key).under(d + A.ravel(), B.ravel()).min()))


def _blocks(s, v, every=1.15):
    """Blocks under the keel, as high as the keel wants them."""
    key, at = _boat(v)
    a, b = v.seat[0] + v.ahead + .10, v.seat[1] + v.ahead - .10
    ds = np.linspace(a, b, max(2, round((b - a) / every) + 1))
    if key is not None:
        k0, k1 = BF.hull(key).stands(.32)
        if k1 - k0 < .45 * BF.hull(key).long:                         # a fin with a bulb: under its flat middle, not under its tips
            k0, k1 = BF.hull(key).stands(.03)
        lo, hi = max(a, k0 + at + .06), min(b, k1 + at - .06)
        ds = np.linspace(lo, hi, max(2, round((hi - lo) / every) + 1)) if hi > lo else ds[:0]
    for d in ds:
        if v.pulled and v.pulled[0] - .1 < d < v.pulled[1] + .1:
            continue
        up = _keel(key, d - at)
        s.box("KEEL BLOCK", "wood", (d - .09, d + .09), (-.17, .17), (-.05, up - .022), .008)
        s.box("KEEL PAD", "rubber", (d - .085, d + .085), (-.16, .16), (up - .022, up), .004)


def _straps(s, v):
    """Two belts over the boat, down to the beams."""
    key, at = _boat(v)
    if key is None or not s.near:
        return
    h, yb = BF.hull(key), v.wide / 2 - .545
    for f in (.16, .955):
        d = round(f * h.long, 3)
        D = d + at
        if not v.seat[0] + v.ahead - 1.0 < D < v.seat[1] + v.ahead + 1.2:
            continue
        half = h.beam_at(d)
        side = max(half, half + v.load_box[2] / 2 - h.half) if v.load_box else half
        ys = np.linspace(half - .02, 0, 7)
        zs = h.over(np.full(7, d), ys)
        if half < .3 or zs.min() < 0:
            continue
        low = min(max(D, v.seat[0] + v.ahead + .1), v.seat[1] + v.ahead - .1)
        pts = [(low, yb, v.beams - v.floor - .03), (D, side + .03, zs[0] - .02), *((D, y, z + .012) for y, z in zip(ys, zs)), *((D, -y, z + .012) for y, z in list(zip(ys, zs))[-2::-1]),
               (D, -side - .03, zs[0] - .02), (low, -yb, v.beams - v.floor - .03)]
        s.tube("BOAT STRAP", "yellow_hose" if f < .5 else "red_hose", pts, .014, 5)


def _guide(v) -> float:
    """The middle of a guide post: beside the boat."""
    return max(v.wide / 2 - .15, (v.load_box[2] / 2 + .08) if v.load_box and v.boat else 0.0)


def _guides(s, v, high):
    """Two posts at the rear that show where the trailer is when it lies under water; a roller on each."""
    key, at = _boat(v)
    y = _guide(v)
    d, z = v.seat[1] + v.ahead - .10, v.beams - v.floor
    s.tube("GUIDE POST", "galv", [(d, v.wide / 2 - .60, z - .06), (d, y, z - .02), (d, y, z + high)], .030, 10, both=True)
    s.tube("GUIDE ROLLER", "plate_white", [(d, y, z + .30), (d, y, z + high - .06)], .052, v.pick(18, 12, 6), both=True)


def arms(kind):
    yard = kind == "yard"

    def make(v):
        s = Bench(v, zone=1)
        s.zone = 0
        ram, away = yard or v.look == "ram", v.arms == "away"
        top, yb = v.beams - v.floor, v.wide / 2 - .595
        low_beam = v.boat and BF.lowest(v.boat[0], .5, v.wide / 2) + 0 < top + .35
        far = []
        for k, (d, hit, n) in enumerate(_places(v, v.pairs)):
            node, k0 = f"arm_{k + 1}l", len(s.m.parts)
            base = (v.wide / 2 - .47, top - .10) if low_beam else (yb, top + .10)
            if hit is None:
                hit, n = (v.wide / 2 - .36, top + (.42 if yard else .55)), (.45, -.893)
            s.m.doors[node] = _arm(s, v, node, d, base, hit, n, ram, (.50, .26) if yard else (.40, .24))
            _mirror(s, k0, node)
            far.append((d - .10, d + .10, hit[0] + .10, max(0, hit[1] - .35), hit[1] - .02))
        if yard:
            _keel_beams(s, v)
        else:
            _blocks(s, v)
            _straps(s, v)
            if v.guides == "yes":
                _guides(s, v, 1.35)
        share = {}
        if away:
            share.update({n: 1.0 for n in s.m.doors if n.startswith("arm")})
        if yard and v.keel_beams == "out":
            share.update({n: 1.0 for n in s.m.doors if n.startswith("keel")})
        if share:
            s.m.parts = opened(s.m.parts, s.m.doors, share)
        return s.ready([f for f in far[:3]])
    return make


def _keel_beams(s, v):
    """Beams across that are pushed in under the keel when the boat is up: they carry it, and come out to let the U drive on or away."""
    key, at = _boat(v)
    a, b = v.seat[0] + v.ahead + .5, v.seat[1] + v.ahead - .35
    if key is not None:
        k0, k1 = BF.hull(key).stands(.32)
        a, b = max(a, k0 + at + .12), min(b, k1 + at - .12)
    y1, top = v.wide / 2 - .535, v.beams - v.floor
    n = 2 if b - a < 2.2 else 3
    for k, d in enumerate(np.linspace(a, b, n)):
        d = next((e for e in (d, d - .35, d + .35, d - .7) if all(abs(e - q - v.ahead) > .24 for q in v.axles)), d)
        node = f"keel_beam_{k + 1}"
        up = _keel(key, d - at)
        s.box("KEEL CROSS BEAM", "body", (d - .08, d + .08), (-y1 - .06, y1 + .06), (-.21, -.05), .012, 1, node=node)
        s.box("KEEL BLOCK", "wood", (d - .12, d + .12), (-.20, .20), (-.05, up - .022), .008, node=node)
        s.box("KEEL PAD", "rubber", (d - .115, d + .115), (-.19, .19), (up - .022, up), .004, node=node)
        for sg in (1, -1):
            y = sorted((sg * (y1 - .135), sg * (y1 + .015)))
            s.box("BEAM POCKET", "body", (d - .11, d - .085), y, (-.24, top - .20), .004)
            s.box("BEAM POCKET", "body", (d + .085, d + .11), y, (-.24, top - .20), .004)
            s.box("BEAM POCKET", "body", (d - .11, d + .11), y, (-.265, -.215), .004)
        if s.near:
            s.tube("BEAM HANDLE", "steel", [(d - .05, y1 + .06, -.13), (d - .05, y1 + .11, -.13), (d + .05, y1 + .11, -.13), (d + .05, y1 + .06, -.13)], .010, 6, node=node)
        s.m.doors[node] = Door((s.x(d), y1, -.13), "slide", (0.0, 2 * y1 + .10, 0.0))


def bunks(v):
    """Two long bunks along the bottom, padded or with rollers: a boat slides or rolls on from the water."""
    s = Bench(v, zone=1)
    s.zone = 0
    key, at = _boat(v)
    a, b = v.seat[0] + v.ahead + .25, v.seat[1] + v.ahead + .05
    y, look, top = min(.52, v.wide / 2 - .80), "body", v.beams - v.floor
    if key is not None:
        h = BF.hull(key)
        a, b = max(a, at + .30 * h.long), min(b, at + h.long - .05)
        y = min(max(.34, h.half * .46), v.wide / 2 - .80)
        z = lambda d: float(h.under([d - at], [y])[0])                # noqa: E731
        za, zb = z(a + .15), z(b - .15)
        zb = max(zb, za - .10)
        gap = min(z(d) - (za + (zb - za) * (d - a) / (b - a)) for d in np.linspace(a, b, 15))
        za, zb = za + min(0, gap), zb + min(0, gap)
        lean = math.atan(float(h.under([b - .4 - at], [y + .08])[0] - h.under([b - .4 - at], [y - .08])[0]) / .16)
    else:
        za = zb = .16
        lean = math.radians(17)
    line = lambda d: za + (zb - za) * (d - a) / (b - a)               # noqa: E731
    c, q = math.cos(lean), math.sin(lean)
    if v.look == "rollers":
        s.box("BUNK BEAM", look, (a, b), (y - .04, y + .04), (min(za, zb) - .24, min(za, zb) - .16), .006, both=True)
        for d in np.arange(a + .12, b, .30 if s.near else .6):
            z = line(d) - .062
            for w in (-.10, .10):
                p = np.array([y + w * c, z + w * q])
                s.add(tube("BUNK ROLLER", "rubber", [(s.x(d), p[0] - .055 * c, p[1] - .055 * q), (s.x(d), p[0] + .055 * c, p[1] + .055 * q)], .058, v.pick(18, 12, 6)), both=True)
            if s.near:
                s.side_plate("ROLLER FORK", "galv", [(d - .02, z), (d + .02, z), (d + .02, min(za, zb) - .20), (d - .02, min(za, zb) - .20)], (y - .012, y + .012))
    else:
        R = np.array([[1, 0, 0], [0, c, -q], [0, q, c]])
        tilt = math.atan((zb - za) / (b - a))
        M = np.array([[math.cos(tilt), 0, math.sin(tilt)], [0, 1, 0], [-math.sin(tilt), 0, math.cos(tilt)]])
        mid = (s.x((a + b) / 2), y, line((a + b) / 2))
        n = M @ R @ np.array([0, 0, 1.0])
        for name, mat, w, t, k in (("BUNK CARPET", "black", .16, .022, .011), ("BUNK", "wood", .14, .10, .072), ("BUNK BEAM", look, .08, .06, .152)):
            s.add(rbox(name, mat, (b - a, w, t), (0, 0, 0), .006, 1 if s.near else 0).moved(M @ R, np.array(mid) - n * k), both=True)
    n = max(2, round((b - a) / 1.5) + 1)
    for d in np.linspace(a + .2, b - .2, n):                           # posts from the beams
        zz = line(d) - .20
        s.tube("BUNK POST", look, [(d, y, zz), (d, y, min(-.06, zz - .06)), (d, v.wide / 2 - .60, top - .10)], .028, v.pick(12, 8, 5), both=True)
    _blocks(s, v, 1.6)
    _straps(s, v)
    if v.guides == "yes":
        _guides(s, v, 1.35)
    return s.ready([(a, b, y + .08, min(za, zb) - .12, min(za, zb))])


_SIDE = Field("arms", "Arms with pads", (Option("hold", "Holding the boat", 1), Option("away", "Drawn back", 0)))
_IN = Field("keel_beams", "Beams under the keel", (Option("in", "Pushed in", 1), Option("out", "Taken out", 0)))
_POSTS = lambda first: Field("guides", "Guide posts at the rear", tuple(Option(i, t, 1) for i, t in (("yes", "Yes"), ("no", "No"))[::1 if first else -1]))    # noqa: E731
_PAIRS = Number("pairs", "Pairs of arms", 2, 6, 1, "")
_ALL = {f"arm_{k}{h}": 1.0 for k in range(1, 7) for h in "lr"}
_NAMES = {f"arm_{k}{h}": f"Arm {k}, {'left' if h == 'l' else 'right'}" for k in range(1, 7) for h in "lr"}
_OUT = lambda v: max(0.0, _guide(v) + .055 - v.wide / 2) if v.guides == "yes" else 0.0             # noqa: E731
_HIGH = lambda v: max(0.0, v.beams - v.floor) + (1.36 if hasattr_(v, "guides") and v.guides == "yes" else .56)                    # noqa: E731
MODULES = (
    Body("boat_arms", "Arms with pads", arms("road"), weight=1, asks=_ASK, fields=(Field("look", "Arms", (Option("ram", "Hydraulic", 2), Option("screw", "With a screw, by hand", 1))), _PAIRS, _POSTS(False)), states=(_SIDE,),
         away={("arms", "away"): _ALL}, moving=_NAMES, high=_HIGH, closed=False, dense=1.6, mass=.7, aside=_OUT, gives=("holds",), needs=(("keel", "Arms with pads are for a frame that carries a boat by its keel"), ("-yard", "This frame has arms of its own"))),
    Body("boat_yard", "Arms with pads, beams under the keel", arms("yard"), weight=.4, asks=_ASK, fields=(_PAIRS,), states=(_SIDE, _IN),
         away={("arms", "away"): _ALL, ("keel_beams", "out"): {f"keel_beam_{k}": 1.0 for k in (1, 2, 3)}}, moving={**_NAMES, **{f"keel_beam_{k}": f"Beam {k} under the keel" for k in (1, 2, 3)}}, high=_HIGH, closed=False, dense=2.0, mass=.8, gives=("holds",),
         special=lambda v: v.keel_beams == "out", aside=lambda v: v.wide - .8 if v.keel_beams == "out" else 0.0, needs=(("yard", "These arms belong to a yard trailer"),)),
    Body("boat_bunks", "Long bunks", bunks, weight=.8, asks=_ASK, fields=(Field("look", "Bunks", (Option("pads", "Padded", 2), Option("rollers", "With rollers", 1))), _POSTS(True)), high=_HIGH, closed=False, dense=1.2, mass=.4, aside=_OUT, gives=("holds",),
         needs=(("keel", "Bunks are for a frame that carries a boat by its keel"), ("-yard", "This frame has arms of its own"), ("-fin", "A boat with a fin stands between arms, not on bunks"))),
)
