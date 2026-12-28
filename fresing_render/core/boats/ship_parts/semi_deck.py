"""What works on the deck of a half-sunk platform beside the great cranes (task 0890c): a lattice crane on a post at the deck's edge, and the riggers' corner – slings on their racks, a spare hook block, a spreader, workshops in containers.

The post crane reuses the great crane's beams, ladders and hooks (``offshore_crane``); its numbers: ``post(v)``.
"""
import math
from types import SimpleNamespace

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from . import offshore_crane as O

E = np.array
G = "Cranes"
SLEW, BOOM = "crane_slew", "crane_boom"


def post(v):
    p = SimpleNamespace(k=(v.lift / 70) ** .4, side=1 if v.stand == "port" else -1, H=v.high, L=v.reach)
    p.r = 1.45 * p.k
    p.floor = p.H + .75 * p.k
    p.pin = E([1.9 * p.k, 0, p.floor + .9 * p.k])
    p.lies = v.lifted < 1
    p.angle = 0.0 if p.lies else max(4.0, float(v.lifted))
    p.turn = 0.0 if p.lies else p.side * float(v.turned)
    a = math.radians(p.angle)
    p.d, p.q = E([math.cos(a), 0, math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])
    p.at = lambda u, y=0.0, h=0.0: p.pin + p.d * u * p.L + p.q * h + E([0, y, 0])
    p.w = lambda u: float(np.interp(u, (0, .10, .80, 1), (1.75, 1.95, 1.75, .85))) * p.k
    p.h = lambda u: float(np.interp(u, (0, .10, .80, 1), (.35, 1.8, 1.65, .7))) * p.k
    p.top = E([-1.35 * p.k, 0, p.floor + 8.2 * p.k])
    p.foot = p.pin[0] + .72 * p.L
    p.drop = 2.0 * p.k if p.lies else max(3.0, .45 * p.at(1)[2])
    return p


def _post_crane(v):
    p = post(v)
    k, r, H, light, out, up = p.k, p.r, p.H, K.light(), [], []
    n = 12 if light else 40
    out += [F.cyl("CRANE PEDESTAL", "crane", (0, 0, 0), (0, 0, H - 1.2 * k), r, n) if n > 20 and not PL.plain() else PL.cyl("CRANE PEDESTAL", "crane", (0, 0, 0), (0, 0, H - 1.2 * k), r, n), PL.cyl("CRANE FLANGE", "crane", (0, 0, 0), (0, 0, .10), 1.45 * r, n), PL.cyl("CRANE PEDESTAL", "crane", (0, 0, H - 1.2 * k), (0, 0, H), r, n, r2=1.25 * r), PL.cyl("CRANE RING", "gear", (0, 0, H), (0, 0, H + .4 * k), 1.22 * r, n)]
    if not light:
        for a in np.arange(12) * math.pi / 6:
            c, s = math.cos(a), math.sin(a)
            out.append(O._beam("CRANE PEDESTAL RIB", (1.16 * r * c, 1.16 * r * s, .10), (1.05 * r * c, 1.05 * r * s, 1.0), .05, (.62 * r, .06), "body", "crane", (-s, c, 0)))
        out += [PL.cyl("CRANE RING BOLT", "steel", (1.32 * r * math.cos(a), 1.32 * r * math.sin(a), .10), (1.32 * r * math.cos(a), 1.32 * r * math.sin(a), .19), .05, 6) for a in np.arange(24) * math.pi / 12 + .13]
        z = H - 1.5 * k                                                 # a round walk under the ring, the ladder up to it
        q = np.linspace(0, 2 * math.pi, 21)
        ring = E([(1.95 * r * math.cos(a), 1.95 * r * math.sin(a)) for a in q[:-1]])
        out += [S.extruded("CRANE PEDESTAL WALK", "gear", ring, z - .08, z), PL.tube("CRANE PEDESTAL EDGE", "yellow", [(*c, z - .03) for c in ring], .06, 5, closed=True)]
        out += O.rails([(1.93 * r * math.cos(a), 1.93 * r * math.sin(a), z) for a in q], 1.0, "body")
        out += O._ladder((-1.10 * r - .12, 0, .1), (-1.10 * r - .12, 0, z + 1.0), "body")
    # what turns: the bed, the machine house behind, the cabin beside the boom, the frame
    z = p.floor
    up += [PL.slab("CRANE BED", "crane", -3.5 * k, 2.3 * k, -1.75 * k, 1.75 * k, H + .4 * k, z, .05, SLEW), PL.slab("CRANE HOUSE", "upper", -3.4 * k, -.2 * k, -1.5 * k, 1.5 * k, z, z + 2.5 * k, .06, SLEW), PL.slab("CRANE HOUSE ROOF", "upper", -3.5 * k, -.1 * k, -1.6 * k, 1.6 * k, z + 2.5 * k, z + 2.6 * k, .03, SLEW), PL.slab("CRANE WEIGHT", "crane", -4.1 * k, -3.5 * k, -1.6 * k, 1.6 * k, H + .1 * k, z + 1.3 * k, .08, SLEW)]
    s = -p.side
    y0, y1 = sorted((s * 1.8 * k, s * (1.8 * k + 1.8)))
    x0, x1, zc = .9 * k, .9 * k + 2.3, z + .1
    if light:
        up.append(PL.slab("CRANE CAB", "upper", x0, x1, y0, y1, zc, zc + 2.4, .04, SLEW))
    else:
        up += [PL.slab("CRANE CAB", "upper", x0, x1, y0, y1, zc, zc + .5, .03, SLEW), PL.slab("CRANE CAB ROOF", "upper", x0 - .05, x1 + .15, y0 - .05, y1 + .05, zc + 2.25, zc + 2.40, .03, SLEW), PL.slab("CRANE CAB", "upper", x0, x0 + .10, y0, y1, zc + .5, zc + 2.25, 0, SLEW)]
        up += [PL.slab("CRANE CAB GLASS", "clear", x1 - .06, x1 - .03, y0 + .05, y1 - .05, zc + .5, zc + 2.25, 0, SLEW)] + [PL.slab("CRANE CAB GLASS", "clear", x0 + .10, x1 - .05, y - .015, y + .015, zc + .5, zc + 2.25, 0, SLEW) for y in (y0 + .04, y1 - .04)]
        up += [PL.slab("CRANE CAB POST", "upper", x - .04, x + .04, y - .04, y + .04, zc + .5, zc + 2.25, 0, SLEW) for x in (x0 + 1.1, x1 - .05) for y in (y0 + .05, y1 - .05)]
        up += [q.moved(node=SLEW) for q in F.seat((x0 + .95, (y0 + y1) / 2, zc + .5), 0)] + [PL.slab("CRANE CAB ARM", "crane", x0 + .2, x1 - .3, *sorted((s * 1.6 * k, s * (1.8 * k + 1.7))), zc - .22, zc, .02, SLEW)]
        for y in (-1, 1):
            up += [q.moved(node=SLEW) for q in F.louvre((-1.9 * k, y * (1.5 * k + .01), z + .7 * k), 1.5 * k, 1.1 * k, 90 * y, 8, "upper")]
        up += [PL.slab("CRANE DOOR", "upper", -.95 * k - .4, -.95 * k + .4, y * (1.5 * k) - .03, y * (1.5 * k) + .03, z + .1, z + 2.0, .01, SLEW) for y in (-1, 1)]
        up += O.rails([(-.2 * k, -1.7 * k, z), (2.2 * k, -1.7 * k, z)]) if s > 0 else O.rails([(-.2 * k, 1.7 * k, z), (2.2 * k, 1.7 * k, z)])
        up += [PL.tube("CRANE EXHAUST", "steel", [(-2.9 * k, .8 * k, z + 2.55 * k), (-2.9 * k, .8 * k, z + 3.5 * k), (-3.2 * k, .8 * k, z + 3.7 * k)], .09 * k, 12, SLEW)]
    for y in (-1, 1):
        up += [O._beam("CRANE FRAME", (-3.0 * k, y * 1.35 * k, z + 2.5 * k), p.top + [0, y * .75 * k, 0], .30 * k, .34 * k), O._beam("CRANE FRAME", (.7 * k, y * 1.45 * k, z - .05), p.top + [.2 * k, y * .75 * k, 0], .32 * k, .40 * k)]
        up += [PL.slab("CRANE EAR", "crane", p.pin[0] - .45 * k, p.pin[0] + .40 * k, y * p.w(0) / 2 + e * .30 * k - .06 * k, y * p.w(0) / 2 + e * .30 * k + .06 * k, z - .02, p.pin[2] + .35 * k, .02, SLEW) for e in (-1, 1)]
    up += [O._beam("CRANE FRAME HEAD", p.top + [.1 * k, -.95 * k, 0], p.top + [.1 * k, .95 * k, 0], .7 * k, .35 * k, up=(0, 0, 1.0))] + [PL.cyl("CRANE SHEAVE", "gear", p.top + [.1 * k, y - .05, .3 * k], p.top + [.1 * k, y + .05, .3 * k], .42 * k, 16, SLEW) for y in ((0.0,) if light else np.linspace(-.6, .6, 6) * k)]
    if not light:
        f = E([.35, .7])
        up += [O._beam("CRANE FRAME BEAM", (-3.0 * k + (p.top[0] + 3.0 * k) * t, -(1.35 - .6 * t) * k, z + 2.5 * k + (p.top[2] - z - 2.5 * k) * t), (-3.0 * k + (p.top[0] + 3.0 * k) * t, (1.35 - .6 * t) * k, z + 2.5 * k + (p.top[2] - z - 2.5 * k) * t), .2 * k, .2 * k, up=(0, 0, 1.0)) for t in f]
        up += O._ladder((-3.15 * k, 0, z + 2.6 * k), (p.top[0] - .3 * k, 0, p.top[2] + .4 * k))
    # the boom: four chords, braces, its heel and head
    U = (0, .10, .80, 1.0)
    c = lambda u, i, j: p.at(u, i * p.w(u) / 2, j * p.h(u) / 2)                              # noqa: E731
    up += [PL.tube("CRANE BOOM", "crane", [c(u, i, j) for u in U], .115 * k, 5 if light else 10, BOOM) for i in (-1, 1) for j in (-1, 1)]
    m = 8 if light else max(10, round(p.L / (2.0 * k)))
    t = np.linspace(.03, .97, m + 1)
    for a, (u0, u1) in enumerate(zip(t, t[1:])):
        f = 1 if a % 2 else -1
        up += [PL.tube("CRANE BOOM BRACE", "crane", q, .055 * k, 4 if light else 6, BOOM) for i in (-1, 1) for q in ([c(u0, i, -f), c(u1, i, f)], [c(u0, -f, i), c(u1, f, i)])]
    up += [PL.cyl("CRANE PIN", "steel", p.pin + [0, y * p.w(0) / 2 - .5 * k, 0], p.pin + [0, y * p.w(0) / 2 + .5 * k, 0], .17 * k, 14, BOOM) for y in (-1, 1)]
    up += [O._beam("CRANE BOOM HEAD", p.at(.965, y * .30 * k), p.at(1.0, y * .30 * k) + p.d * .5 * k, 1.0 * k, .12 * k, BOOM, "red", up=(0, 0, 1.0)) for y in (-1, 1)]
    tip = p.at(1.0) + p.d * .35 * k
    up += O._hook(p, tip, p.drop, .42 * k, 2, 1) + O._hook(p, p.at(.90, 0, -p.h(.9) / 2 - .35 * k), p.drop, .55 * k, 3, 1)
    a, b = p.top + E([.1 * k, 0, .3 * k]), p.at(.93, 0, p.h(.93) / 2 + .1 * k)
    up += [PL.tube("CRANE STAY WIRE", "steel", [a + [0, y * k, .4 * k], b + [0, y * .6 * k, 0]], .032, 4, SLEW) for y in ((0.0,) if light else (-.6, -.36, -.12, .12, .36, .6))]
    # the post the boom lies on
    if v.tower == "yes" or p.lies:
        x, zb = p.foot, p.pin[2] - p.h(.72) / 2 - .12 * k
        w = p.w(.72) / 2 + .12 * k
        out += [PL.slab("BOOM REST", "crane", x - .28 * k, x + .28 * k, -.35 * k, .35 * k, 0, zb - .7 * k, .04), PL.slab("BOOM REST FOOT", "crane", x - .9 * k, x + .9 * k, -.9 * k, .9 * k, 0, .10, .02), PL.slab("BOOM REST BEAM", "crane", x - .25 * k, x + .25 * k, -w - .3 * k, w + .3 * k, zb - .7 * k, zb - .16, .03), PL.slab("BOOM REST PAD", "timber", x - .24 * k, x + .24 * k, -w, w, zb - .16, zb, .02)]
        out += [PL.slab("BOOM REST", "crane", x - .22 * k, x + .22 * k, *sorted((y * (w + .02), y * (w + .3 * k))), zb - .2, zb + .9 * k, .02) for y in (-1, 1)]
        if not light:
            out += [O._beam("BOOM REST BRACE", (x + e * .85 * k, 0, .1), (x + e * .26 * k, 0, 1.6 * k), .10, .10, "body", "crane") for e in (-1, 1)] + O._ladder((x - .5 * k, 0, .15), (x - .5 * k, 0, zb + .4), "body")
    red = [F.nav(up, "frame", "round_red", tuple(p.top + E([.1 * k, 0, 1.4 * k])), d=.2, h=.26)]
    for q in up:
        if q.lamp or q.name.startswith("LAMP"):
            q.node = SLEW
    pin, axis = E(p.pin), E([0, -1.0, 0])
    if p.turn:
        from dataclasses import replace
        up = [O._turned(q, p) for q in up]
        cc, ss = math.cos(math.radians(p.turn)), math.sin(math.radians(p.turn))
        R = E([[cc, -ss, 0], [ss, cc, 0], [0, 0, 1.0]])
        red, pin, axis = [replace(q, at=tuple(R @ E(q.at))) for q in red], R @ pin, R @ axis
    lo, hi = (0.0, 180.0) if p.side > 0 else (-180.0, 0.0)
    moves = {SLEW: Move((0, 0, H + .4 * k), (0, 0, 1), "turn", lo - p.turn, hi - p.turn, title="Deck crane: slew"), BOOM: Move(tuple(pin), tuple(axis), "turn", 0.0 if p.lies else 4.0 - p.angle, 80.0 - p.angle, on=SLEW, title="Deck crane: boom")}
    return PL.trimmed(Model(S._joined([*out, *up]), lamps=red, moves=moves))


def _post_rooms(v):
    p = post(v)
    k = p.k
    out = [(-2.0 * p.r, 2.0 * p.r, -2.0 * p.r, 2.0 * p.r, 0, p.H), (-4.6 * k, 4.6 * k, -4.6 * k, 4.6 * k, p.H, p.top[2] + 1.9 * k)]
    if v.tower == "yes" or p.lies:
        w = p.w(.72) / 2 + .5 * k
        out += [(p.foot - .95 * k, p.foot + .95 * k, -.95 * k, .95 * k, 0, p.pin[2]), (p.foot - .3 * k, p.foot + .3 * k, -w, w, p.pin[2] - 2.4 * k, p.pin[2] + .9 * k)]
    c, s = math.cos(math.radians(p.turn)), math.sin(math.radians(p.turn))
    for i in range(6):
        P = E([(x * c - y * s, x * s + y * c, z) for u in (i / 6, (i + 1) / 6) for w in (-1.25 * k, 1.25 * k) for h in (-1.1 * k, 1.1 * k) for x, y, z in (p.at(u, w, h),)])
        lo, hi = P.min(0) - .1, P.max(0) + .1
        if i == 5:
            lo, hi = lo - [.3 * k, .3 * k, p.drop + 3.0 * k], hi + [.9 * k, .9 * k, 0]
        out.append((lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    return tuple(tuple(float(e) for e in q) for q in out)


POST = Thing("post_crane", "Lattice deck crane on a post", _post_crane, where="crane", most=3, near="fore", ships=(60, 260), over=True, weight=0, fine=1.0, normal=2.0, far="crane", size=lambda v: (4.0 * post(v).r, 4.0 * post(v).r, post(v).top[2] + 1.9 * post(v).k), rooms=_post_rooms, mass=lambda v: .9 * v.lift + 1.1 * v.reach + 4 * v.high,
             high=lambda v: .9 * v.high, fields=(Field("stand", "Stands", (Option("port", "Port side"), Option("starboard", "Starboard side")), True, G), Number("x", "From the middle of the ship", -200, 200, .1, "m", True, G), Number("lift", "Lifts", 20, 200, 5, "t", True, G), Number("reach", "Boom", 20, 70, 1, "m", True, G),
                                                 Number("high", "Height of the post", 4, 20, .5, "m", True, G), Number("lifted", "Boom lifted, 0 = in its rest", 0, 80, 1, "°", True, G), Number("turned", "Turned out over the side, when lifted", 0, 180, 5, "°", True, G), Field("tower", "Post the boom rests on", (Option("yes", "Stays on deck"), Option("no", "Only while the boom lies on it")), True, G)),
             auto={"lift": lambda f: 70.0 if f["length"] > 150 else 50.0, "reach": lambda f: float(np.clip(round(.22 * f["length"]), 24, 46)), "high": lambda f: float(np.clip(.055 * f["length"], 7, 11)), "lifted": lambda f: 0.0, "turned": lambda f: 0.0})


# ------------------------------------------------------------------------------------------------- the riggers' corner
def _sling(x, y, z, a, b, r, mat="rope") -> list:
    """A heavy sling laid in long loops on its rack, both eyes to one side."""
    n = 9 if PL.plain() else 25
    out = []
    for i in range(3):
        q = np.linspace(0, 2 * math.pi, n)
        k = 1 - .20 * i
        P = [(x + a * k * np.sign(math.cos(t)) * abs(math.cos(t)) ** .55, y + b * k * math.sin(t), z + r * (1 + 1.7 * (i % 2)) + .02 * i) for t in q]
        out.append(PL.tube("SLING", mat, P[:-1], r, 8, closed=True))
    return out + [PL.tube("SLING EYE", mat, [(x + a * .8, y + b * .7, z + r), (x + a * 1.12, y + b * .8, z + 1.2 * r), (x + a * 1.30, y + b * .45, z + 1.2 * r), (x + a * 1.12, y + b * .1, z + 1.2 * r), (x + a * .8, y + b * .3, z + r)], r * .9, 8)]


def _rigging(v):
    """Along x, the ship's side towards +y."""
    if K.light():
        return Model([PL.slab("STORES", "white", x - 3, x + 3, -3.4, -.9, 0, 2.6, 0) for x in (-14, -7)] + [PL.slab("STORES", "yellow", 9, 12, -1.5, 1.5, 0, 4.0, 0)])
    parts, many = [], []
    # workshops: containers side by side and on each other, stairs to the upper ones, a roof between
    for x, y, z, tone in ((-15.4, -2.9, .22, "white"), (-9.1, -2.9, .22, "white"), (-15.4, -2.9, 2.84, "white"), (-9.1, -2.9, 2.84, "orange"), (-15.4, 2.6, .22, "box")):
        many.append(("container", {"long": 6.06, "tone": tone}, [(x, y, z, 0.0)]))
        if z < 1:
            parts += [PL.slab("SKID", "gear", x - 3.1, x + 3.1, y + g - .1, y + g + .1, 0, .22, .01) for g in (-1.0, 1.0)]
    parts += S.deck_plate([(-18.4, -1.62), (-6.0, -1.62), (-6.0, -.55), (-18.4, -.55)], 2.88, .08, "gear", "upper", .03) + K.stair((-2.9, -1.08, 0), (-6.0, -1.08, 2.88), .9)
    many += K.guard([(-6.05, -.6, 2.88), (-18.35, -.6, 2.88), (-18.35, -1.55, 2.88)])
    parts += [PL.tube("STAIR POST", "upper", [(x, -.62, 0), (x, -.62, 2.85)], .05, 6) for x in (-18.2, -14.2, -10.2, -6.2)]
    for x in (-15.4, -9.1):
        parts += [PL.slab("CRANE DOOR", "upper", x - .5, x + .5, -1.67, -1.62, z, z + 2.0, .01) for z in (.32, 2.94)] + [PL.slab("WORK LAMP", "white", x + .9, x + 1.2, -1.66, -1.58, z, z + .12, 0) for z in (2.3, 5.1)]
    # racks with slings
    for i, (x, y) in enumerate(((-9.0, 2.7), (-1.8, 2.7))):
        parts += [PL.slab("SLING RACK", "yellow", x - 2.9, x + 3.3, y + g - .08, y + g + .08, .25, .42, .02) for g in (-1.3, 0, 1.3)] + [PL.slab("SLING RACK", "yellow", x + g - .08, x + g + .08, y - 1.4, y + 1.4, .08, .26, .02) for g in (-2.4, 0, 2.6)]
        parts += _sling(x, y, .42, 2.3, 1.15, .11 + .03 * i, "rope" if i else "steel")
    # a spare hook block on its stand, a spreader, great shackles
    x, y = 6.4, -1.4
    parts += [PL.slab("BLOCK STAND", "gear", x - 1.7, x + 1.7, y + g - .15, y + g + .15, 0, 1.0, .03) for g in (-1.1, 1.1)] + [PL.slab("BLOCK STAND", "gear", x + g - .15, x + g + .15, y - 1.3, y + 1.3, .02, .30, .03) for g in (-1.3, 1.3)]
    parts += [PL.slab("CRANE HOOK BLOCK", "yellow", x - 1.35, x + 1.35, y + g - .08, y + g + .08, 1.0, 3.9, .08) for g in (-.95, .95)] + [PL.cyl("CRANE BLOCK SHEAVE", "gear", (x, y + g - .12, 2.7), (x, y + g + .12, 2.7), 1.15, 28) for g in (-.6, -.2, .2, .6)] + [PL.slab("CRANE HOOK BLOCK", "yellow", x - .9, x + .9, y - .87, y + .87, 1.02, 1.6, .05), PL.slab("HOOK BAND", "black", x - 1.36, x + 1.36, y - 1.04, y - 1.0, 2.0, 2.3, 0)]
    parts += [PL.slab("SPREADER", "yellow", -4.6, 9.4, 3.6, 4.05, .30, .95, .03), *[PL.slab("SPREADER FOOT", "timber", q - .15, q + .15, 3.3, 4.35, 0, .30, .01) for q in (-3.8, 2.4, 8.6)], *[PL.slab("SPREADER EYE", "yellow", q - .3, q + .3, 3.78, 3.87, .9, 1.45, .02) for q in (-4.0, 2.4, 8.8)]]
    for i in range(3):
        c = E([2.2 + .0 * i, -3.2 + 1.25 * i, 0])
        t = np.linspace(-.35, math.pi + .35, 6 if PL.plain() else 12)
        parts += [PL.tube("SHACKLE", "orange", [c + [.52 * math.cos(a), .16, .12 + .52 * math.sin(a) + .30] for a in t], .10, 8), PL.cyl("SHACKLE", "steel", c + [-.75, .16, .24], c + [.75, .16, .24], .10, 10)]
    # a cage with gas bottles, drums on a pallet, a tool chest, a basket for people
    for i in range(6):
        parts += F.cylinder_bottle((11.2 + .30 * (i % 3), -3.2 + .32 * (i // 3), .12)) if hasattr(F, "cylinder_bottle") else [PL.cyl("GAS BOTTLE", ("red", "orange", "steel")[i % 3], (11.2 + .30 * (i % 3), -3.2 + .32 * (i // 3), .12), (11.2 + .30 * (i % 3), -3.2 + .32 * (i // 3), 1.62), .115, 12)]
    parts += [PL.slab("GAS CAGE", "yellow", 10.95, 12.05, -3.45, -2.65, 0, .12, .01)] + [PL.tube("GAS CAGE", "yellow", [(10.95, -3.45, z), (12.05, -3.45, z), (12.05, -2.65, z), (10.95, -2.65, z)], .025, 5, closed=True) for z in (.6, 1.2, 1.8)] + [PL.tube("GAS CAGE", "yellow", [(a, b, .1), (a, b, 1.8)], .025, 5) for a in (10.95, 12.05) for b in (-3.45, -2.65)]
    parts += [PL.slab("PALLET", "timber", 10.9, 12.2, -.9, .4, 0, .15, .01)] + [PL.cyl("OIL DRUM", "hull", (11.22 + .62 * i, -.57 + .62 * j, .15), (11.22 + .62 * i, -.57 + .62 * j, 1.03), .29, 16) for i in (0, 1) for j in (0, 1)] + [PL.slab("TOOL CHEST", "red", 11.0, 12.4, 1.5, 2.2, .1, 1.05, .03)]
    n = 14
    parts += [PL.cyl("MAN BASKET", "orange", (13.8, -1.2, 0), (13.8, -1.2, .14), 1.0, 20)] + [PL.tube("MAN BASKET", "orange", [(13.8 + 1.0 * math.cos(a), -1.2 + 1.0 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]], .05, 5, closed=True) for z in (.6, 1.1)] + [PL.tube("MAN BASKET", "orange", [(13.8 + 1.0 * math.cos(a), -1.2 + 1.0 * math.sin(a), .1), (13.8 + .4 * math.cos(a), -1.2 + .4 * math.sin(a), 2.5)], .03, 4) for a in np.arange(6) * math.pi / 3]
    for i in range(5):
        parts += [PL.slab("TIMBER", "timber", 12.2, 17.6, 2.0 + .42 * g, 2.0 + .42 * g + .36, .02 + i * .33, .02 + i * .33 + .30, .01) for g in range(5 - (i == 4) * 2)]
    many += [("person", {"pose": "POINTING", "look": 0}, [(3.9, .9, 0, .6)]), ("person", {"pose": "STANDING", "look": 1}, [(5.1, 1.5, 0, -2.4)]), ("person", {"pose": "WALKING", "look": 2}, [(-4.4, .6, 0, 2.9)])]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


RIG = Thing("rigging", "Riggers' corner: slings, hook block, workshops", _rigging, where="edge", likes=.25, most=2, ships=(110, 260), weight=0, size=lambda v: (37.0, 9.0, 5.6), mass=lambda v: 160.0, far="white",
            fields=(Field("side", "Side", (Option("port", "Port side"), Option("starboard", "Starboard side")), True, "On deck"), Number("x", "From the middle of the ship", -200, 200, .1, "m", True, "On deck")))
MODULES = (POST, RIG)
