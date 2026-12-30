"""What works on the deck of a half-sunk platform beside the great cranes (task 0890c): a lattice crane on a post at the deck's edge, and the riggers' corner – slings on their racks, a spare hook block, a spreader, workshops in containers.

The post crane reuses the great crane's beams, ladders and hooks (``offshore_crane``); its numbers: ``post(v)``.
"""
import math
from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from .. import fit as F, plain as PL, reeve as RV, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Load, Number, Option, Thing
from . import crane_wires as CW, offshore_crane as O

E = np.array
G = "Cranes"
SLEW, BOOM = "crane_slew", "crane_boom"


def post(v):
    p = SimpleNamespace(k=(v.lift / 70) ** .4, side=(1 if v.stand == "port" else -1) * v.heads, H=v.high, L=v.reach)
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
    return CW.small_numbers(p)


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
        out += O.rails([(1.93 * r * math.cos(a), 1.93 * r * math.sin(a), z) for a in np.linspace(math.pi + .36 / r, 3 * math.pi - .36 / r, 21)], 1.0, "body")          # (open where the ladder comes up outside its edge)
        out += O._ladder((-1.95 * r - .16, 0, .1), (-1.95 * r - .16, 0, z + 1.0), "body", (-1, 0)) + [PL.tube("LADDER STAY", "rail", [(-r, y, h), (-1.95 * r - .16, y, h)], .02, 4, caps=False) for h in np.arange(2.4, z - 1, 2.6) for y in (-.21, .21)]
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
        up += [q.moved(node=SLEW) for q in ([] if PL.plain() else F.seat((x0 + .95, (y0 + y1) / 2, zc + .5), 0))] + [PL.slab("CRANE CAB ARM", "crane", x0 + .2, x1 - .3, *sorted((s * 1.6 * k, s * (1.8 * k + 1.7))), zc - .22, zc, .02, SLEW)]
        for y in (-1, 1):
            up += [q.moved(node=SLEW) for q in F.louvre((-1.9 * k, y * (1.5 * k + .01), z + .7 * k), 1.5 * k, 1.1 * k, 90 * y, 8, "upper")]
        up += [PL.slab("CRANE DOOR", "upper", -.95 * k - .4, -.95 * k + .4, y * (1.5 * k) - .03, y * (1.5 * k) + .03, z + .1, z + 2.0, .01, SLEW) for y in (-1, 1)]
        up += O.rails([(-.2 * k, -1.7 * k, z), (2.2 * k, -1.7 * k, z)]) if s > 0 else O.rails([(-.2 * k, 1.7 * k, z), (2.2 * k, 1.7 * k, z)])
        up += [PL.tube("CRANE EXHAUST", "steel", [(-2.9 * k, .8 * k, z + 2.55 * k), (-2.9 * k, .8 * k, z + 3.5 * k), (-3.2 * k, .8 * k, z + 3.7 * k)], .09 * k, 12, SLEW)]
    for y in (-1, 1):
        up += [O._beam("CRANE FRAME", (-3.0 * k, y * 1.35 * k, z + 2.5 * k), p.top + [0, y * .75 * k, 0], .30 * k, .34 * k), O._beam("CRANE FRAME", (.7 * k, y * 1.45 * k, z - .05), p.top + [.2 * k, y * .75 * k, 0], .32 * k, .40 * k)]
        up += [PL.slab("CRANE EAR", "crane", p.pin[0] - .45 * k, p.pin[0] + .40 * k, y * p.w(0) / 2 + e * .30 * k - .06 * k, y * p.w(0) / 2 + e * .30 * k + .06 * k, z - .02, p.pin[2] + .35 * k, .02, SLEW) for e in (-1, 1)]
    up += [O._beam("CRANE FRAME HEAD", p.top + [.1 * k, -.95 * k, 0], p.top + [.1 * k, .95 * k, 0], .7 * k, .35 * k, up=(0, 0, 1.0))]
    if not light:
        f = E([.35, .7])
        up += [O._beam("CRANE FRAME BEAM", (-3.0 * k + (p.top[0] + 3.0 * k) * t, -(1.35 - .6 * t) * k, z + 2.5 * k + (p.top[2] - z - 2.5 * k) * t), (-3.0 * k + (p.top[0] + 3.0 * k) * t, (1.35 - .6 * t) * k, z + 2.5 * k + (p.top[2] - z - 2.5 * k) * t), .2 * k, .2 * k, up=(0, 0, 1.0)) for t in f]
        up += O._ladder((-3.15 * k, 0, z + 2.6 * k), (p.top[0] - .3 * k, 0, p.top[2] + .4 * k), way=(-1, 0))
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
    ropes, follow = CW.small(p)
    up += ropes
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
        if (q.lamp or q.name.startswith("LAMP")) and q.node == "body":
            q.node = SLEW
    pin, axis = E(p.pin), E([0, -1.0, 0])
    if p.turn:
        up = [O._turned(q, p) for q in up]
        cc, ss = math.cos(math.radians(p.turn)), math.sin(math.radians(p.turn))
        R = E([[cc, -ss, 0], [ss, cc, 0], [0, 0, 1.0]])
        red, pin, axis = [replace(q, at=tuple(R @ E(q.at))) for q in red], R @ pin, R @ axis
        follow = {n: replace(q, at=tuple(R @ E(q.at))) for n, q in follow.items()}
    lo, hi = (0.0, 180.0) if p.side > 0 else (-180.0, 0.0)
    moves = {SLEW: Move((0, 0, H + .4 * k), (0, 0, 1), "turn", lo - p.turn, hi - p.turn, title="Deck crane: slew"), BOOM: Move(tuple(pin), tuple(axis), "turn", 0.0 if p.lies else 4.0 - p.angle, 80.0 - p.angle, on=SLEW, title="Deck crane: boom"), **follow}
    return PL.trimmed(Model(S._joined([*out, *up]), lamps=red, moves=moves))


def _post_rooms(v):
    p = post(v)
    k = p.k
    out = [(-2.0 * p.r, 2.0 * p.r, -2.0 * p.r, 2.0 * p.r, 0, p.H), (-4.6 * k, 4.6 * k, -4.6 * k, 4.6 * k, p.H, p.top[2] + 2.6 * k)]
    if v.tower == "yes" or p.lies:
        w = p.w(.72) / 2 + .5 * k
        out += [(p.foot - .95 * k, p.foot + .95 * k, -.95 * k, .95 * k, 0, p.pin[2]), (p.foot - .3 * k, p.foot + .3 * k, -w, w, p.pin[2] - 2.4 * k, p.pin[2] + .9 * k)]
    c, s = math.cos(math.radians(p.turn)), math.sin(math.radians(p.turn))
    for i in range(6):
        P = E([(x * c - y * s, x * s + y * c, z) for u in (i / 6, (i + 1) / 6) for w in (-1.25 * k, 1.25 * k) for h in (-1.1 * k, 1.65 * k) for x, y, z in (p.at(u, w, h),)])
        lo, hi = P.min(0) - .1, P.max(0) + .1
        if i == 5:
            lo, hi = lo - [.3 * k, .3 * k, p.drop + 3.0 * k], hi + [.9 * k, .9 * k, 0]
        out.append((lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    return tuple(tuple(float(e) for e in q) for q in out)


POST = Thing("post_crane", "Lattice deck crane on a post", _post_crane, where="crane", asks=("heads",), most=3, near="fore", ships=(60, 260), over=True, weight=0, fine=1.0, normal=2.0, far="crane", size=lambda v: (4.0 * post(v).r, 4.0 * post(v).r, post(v).top[2] + 2.6 * post(v).k), rooms=_post_rooms, mass=lambda v: .9 * v.lift + 1.1 * v.reach + 4 * v.high,
             high=lambda v: .9 * v.high, fields=(Field("stand", "Stands", (Option("port", "Port side"), Option("starboard", "Starboard side")), True, G), Number("x", "From the middle of the ship", -200, 200, .1, "m", True, G), Number("lift", "Lifts", 20, 200, 5, "t", True, G), Number("reach", "Boom", 20, 70, 1, "m", True, G),
                                                 Number("high", "Height of the post", 4, 20, .5, "m", True, G), Number("lifted", "Boom lifted, 0 = in its rest", 0, 80, 1, "°", True, G), Number("turned", "Turned out over the side, when lifted", 0, 180, 5, "°", True, G), Field("tower", "Post the boom rests on", (Option("yes", "Stays on deck"), Option("no", "Only while the boom lies on it")), True, G)),
             auto={"lift": lambda f: 70.0 if f["length"] > 150 else 50.0, "reach": lambda f: float(np.clip(round(.22 * f["length"]), 24, 46)), "high": lambda f: float(np.clip(.055 * f["length"], 10, 11.5)), "lifted": lambda f: 0.0, "turned": lambda f: 0.0})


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
        d = 8.3 if v.much == "short" else 0.0
        return Model([PL.slab("STORES", "white", x - 3 + d, x + 3 + d, -4.1, -1.7, 0, 5.3, 0) for x in (-15.4, -9.1)] + ([] if d else [PL.slab("STORES", "yellow", 5, 8, -2.6, -.2, 0, 4.0, 0)]))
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
        parts += [PL.slab("SLING RACK", "yellow", x - 2.9, x + 3.3, y + g - .08, y + g + .08, .25, .465, .02) for g in (-1.3, 0, 1.3)] + [PL.slab("SLING RACK", "yellow", x + g - .08, x + g + .08, y - 1.4, y + 1.4, .08, .26, .02) for g in (-2.4, 0, 2.6)]
        parts += _sling(x, y, .42, 2.3, 1.15, .11 + .03 * i, "rope" if i else "steel")
    # a spare hook block on its stand, a spreader, great shackles
    x, y = 6.4, -1.4
    parts += [PL.slab("BLOCK STAND", "gear", x - 1.7, x + 1.7, y + g - .15, y + g + .15, 0, 1.0, .03) for g in (-1.1, 1.1)] + [PL.slab("BLOCK STAND", "gear", x + g - .15, x + g + .15, y - 1.3, y + 1.3, .02, .30, .03) for g in (-1.3, 1.3)]
    parts += [PL.slab("CRANE HOOK BLOCK", "yellow", x - 1.35, x + 1.35, y + g - .08, y + g + .08, 1.0, 3.9, .08) for g in (-.95, .95)] + [PL.cyl("CRANE BLOCK SHEAVE", "gear", (x, y + g - .12, 2.7), (x, y + g + .12, 2.7), 1.15, 28) for g in (-.6, -.2, .2, .6)] + [PL.slab("CRANE HOOK BLOCK", "yellow", x - .9, x + .9, y - .87, y + .87, 1.02, 1.6, .05), PL.slab("HOOK BAND", "black", x - 1.36, x + 1.36, y - 1.04, y - 1.0, 2.0, 2.3, 0)]
    parts += [PL.slab("SPREADER", "yellow", 2.4, 11.4, 3.6, 4.05, .30, .95, .03), *[PL.slab("SPREADER FOOT", "timber", q - .15, q + .15, 3.3, 4.35, 0, .30, .01) for q in (3.4, 6.9, 10.4)], *[PL.slab("SPREADER EYE", "yellow", q - .3, q + .3, 3.78, 3.87, .9, 1.45, .02) for q in (3.0, 6.9, 10.8)]]
    for i in range(3):
        c = E([2.2 + .0 * i, -3.2 + 1.25 * i, 0])
        t = np.linspace(-.35, math.pi + .35, 6 if PL.plain() else 12)
        parts += [PL.tube("SHACKLE", "orange", [c + [.52 * math.cos(a), .16, .12 + .52 * math.sin(a) + .30] for a in t], .10, 8), PL.cyl("SHACKLE", "steel", c + [-.75, .16, .24], c + [.75, .16, .24], .10, 10)]
    # a cage with gas bottles, drums on a pallet, a tool chest, a basket for people
    for i in range(6):
        parts += F.cylinder_bottle((11.2 + .30 * (i % 3), -3.2 + .32 * (i // 3), .12)) if hasattr(F, "cylinder_bottle") else [PL.cyl("GAS BOTTLE", ("red", "orange", "steel")[i % 3], (11.2 + .30 * (i % 3), -3.2 + .32 * (i // 3), .12), (11.2 + .30 * (i % 3), -3.2 + .32 * (i // 3), 1.62), .115, 12)]
    parts += [PL.slab("GAS CAGE", "yellow", 10.95, 12.05, -3.45, -2.65, 0, .12, .01)] + [PL.tube("GAS CAGE", "yellow", [(10.95, -3.45, z), (12.05, -3.45, z), (12.05, -2.65, z), (10.95, -2.65, z)], .025, 5, closed=True) for z in (.6, 1.2, 1.8)] + [PL.tube("GAS CAGE", "yellow", [(a, b, .1), (a, b, 1.8)], .025, 5) for a in (10.95, 12.05) for b in (-3.45, -2.65)]
    parts += [PL.slab("PALLET", "timber", 10.9, 12.2, -.9, .4, 0, .15, .01)] + [PL.cyl("OIL DRUM", "hull", (11.22 + .62 * i, -.57 + .62 * j, .15), (11.22 + .62 * i, -.57 + .62 * j, 1.03), .29, 16) for i in (0, 1) for j in (0, 1)] + [PL.slab("TOOL CHEST", "red", 11.0, 12.4, 1.0, 1.7, 0, .95, .03)]
    n = 14
    parts += [PL.cyl("MAN BASKET", "orange", (13.8, -1.2, 0), (13.8, -1.2, .14), 1.0, 20)] + [PL.tube("MAN BASKET", "orange", [(13.8 + (1.025 - .25 * z) * math.cos(a), -1.2 + (1.025 - .25 * z) * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]], .05, 5, closed=True) for z in (.6, 1.1)] + [PL.tube("MAN BASKET", "orange", [(13.8 + 1.0 * math.cos(a), -1.2 + 1.0 * math.sin(a), .1), (13.8 + .4 * math.cos(a), -1.2 + .4 * math.sin(a), 2.5)], .03, 4) for a in np.arange(6) * math.pi / 3]
    for i in range(5):
        parts += [PL.slab("TIMBER", "timber", 12.2, 17.6, 2.0 + .42 * g, 2.0 + .42 * g + .36, i * .33, i * .33 + .328, 0) for g in range(5 - (i == 4) * 2)]
    many += [("person", {"pose": "POINTING", "look": 0}, [(3.9, .9, 0, .6)]), ("person", {"pose": "STANDING", "look": 1}, [(5.1, 1.5, 0, -2.4)]), ("person", {"pose": "WALKING", "look": 2}, [(-4.4, .6, 0, 2.9)])]
    if v.much == "short":                                              # the workshops and the first rack alone, about their own middle
        far = [q for q in parts if q.V[:, 0].max() < 1.6]
        many = [(n_, o_, [w for w in P if w[0] < 1.6]) for n_, o_, P in many]
        parts, d = [q.moved(t=(8.3, 0, 0), node=q.node) for q in far], 8.3
        many = [(n_, o_, [(w[0] + d, *w[1:]) for w in P]) for n_, o_, P in many if P]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


RIG = Thing("rigging", "Riggers' corner: slings, hook block, workshops", _rigging, where="edge", likes=.25, most=2, normal=1.4, ships=(80, 260), weight=0, size=lambda v: (37.0 if v.much == "long" else 20.6, 9.0, 5.6), mass=lambda v: 160.0 if v.much == "long" else 70.0, far="white",
            fields=(Field("much", "How much of it", (Option("long", "All of it"), Option("short", "The workshops and one rack")), True, "On deck"), Field("side", "Side", (Option("port", "Port side"), Option("starboard", "Starboard side")), True, "On deck"), Number("x", "From the middle of the ship", -200, 200, .1, "m", True, "On deck")))


# ------------------------------------------------------------------------------------------------- the bridge to the platform beside her
def bridge(v):
    """Along +x = outwards over the side when it is out; its foot at the deck's edge."""
    p = SimpleNamespace(H=5.2, L=v.reach, out=v.out == "yes" or v.out == "auto" and v.afloat == "works", s=1 if v.side == "port" else -1)
    p.fixed = max(20.0, .60 * p.L) if p.out else .62 * p.L               # the part that does not slide
    p.end = p.L if p.out else p.fixed + 3.0
    p.a = math.radians(90 * p.s if p.out else 0)
    p.up = math.radians(3.0 if p.out else 0)
    p.lift = (-10, 20) if p.out else (0, 20)
    p.more = 7.5 if p.out else p.L - p.end                    # how much further it slides; its tail stays 3 m inside then
    p.tail = p.fixed - 3.0 - p.more
    return p


def _gangway(v):
    """A way across to the platform she serves: a post with stairs round it, a turning bed with the operator's cabin, a lattice bridge one walks through, a second one that slides out of it, a cone at its tip."""
    p, light = bridge(v), K.light()
    H, L, s = p.H, p.L, p.s
    still, turn, slide = [], [], []
    TURN, UP, OUT = "gangway_turn", "gangway_lift", "gangway_slide"
    n = 12 if light else 36
    still += [PL.cyl("GANGWAY POST", "upper", (0, 0, 0), (0, 0, H - .4), 1.35, n), PL.cyl("GANGWAY FLANGE", "upper", (0, 0, 0), (0, 0, .12), 1.9, n), PL.cyl("GANGWAY RING", "gear", (0, 0, H - .4), (0, 0, H), 1.6, n)]
    if not light:
        still += [O._beam("GANGWAY RIB", (1.55 * math.cos(a), 1.55 * math.sin(a), .1), (1.42 * math.cos(a), 1.42 * math.sin(a), 1.1), .05, (.7, .06), "body", "upper", (-math.sin(a), math.cos(a), 0)) for a in np.arange(8) * math.pi / 4]
        # one steps onto the bed from a landing on the inboard side, wide enough for whatever the bed turns over it; its stair comes up along the inboard edge
        P = [(-4.4, 1.2), (-4.4, -1.2), (-3.6, -2.9), (-2.2, -4.2), (2.2, -4.2), (3.6, -2.9), (4.4, -1.2), (4.4, 1.2)]
        P = [(x, s * y) for x, y in P]
        still += K.stair((2.5, -s * 4.75, 0), (-.7, -s * 4.75, H), .95) + S.deck_plate([(-1.9, -s * 5.3), (-.7, -s * 5.3), (-.7, -s * 4.15), (-1.9, -s * 4.15)][::s], H - .03, .10, "gear", "yellow", .03) + O.rails([(-.75, -s * 5.25, H - .03), (-1.85, -s * 5.25, H - .03), (-1.85, -s * 4.2, H - .03)], 1.0, "body") + S.deck_plate(P if s > 0 else P[::-1], H - .03, .10, "gear", "yellow", .03) + O.rails([(x * .985, y * .985, H - .03) for x, y in ((-4.4, s * 1.2), *P[1:4], (-1.9, -s * 4.2))], 1.0, "body") + O.rails([(x * .985, y * .985, H - .03) for x, y in ((-.7, -s * 4.2), *P[4:8])], 1.0, "body")
        still += [O._beam("GANGWAY STAY", (x, y, H - .1), (.30 * x, .30 * y, H - 1.9), .10, .10, "body", "upper", (0, 0, 1.0)) for x, y in ((-3.9, -s * 1.0), (-2.2, -s * 3.6), (2.2, -s * 3.6), (3.9, -s * 1.0))]
    z = H + .25
    turn += [PL.slab("GANGWAY BED", "yellow", -3.6, 2.2, -1.75, 1.75, H, z, .04, TURN), PL.slab("GANGWAY HOUSE", "upper", -3.5, -1.5, -1.6, 1.6, z, z + 2.3, .05, TURN)]
    cab = (-1.2, .9, *sorted((s * 1.75, s * 3.45)))
    turn += [PL.slab("GANGWAY CAB", "upper", *cab, z, z + .8, .03, TURN), PL.slab("GANGWAY CAB GLASS", "glass", cab[0] + .04, cab[1] - .04, cab[2] + .04, cab[3] - .04, z + .8, z + 2.1, 0, TURN), PL.slab("GANGWAY CAB ROOF", "upper", cab[0] - .08, cab[1] + .15, cab[2] - .08, cab[3] + .08, z + 2.1, z + 2.24, .03, TURN)]
    # the bridge itself: before it is lifted it lies level, from the hinge outwards
    hinge = E([1.9, 0, z + .35])
    d, q = E([math.cos(p.up), 0, math.sin(p.up)]), E([-math.sin(p.up), 0, math.cos(p.up)])

    def truss(x0, x1, w, h, zz, node, mat, r):
        P = lambda x, i, j: hinge + d * x + q * (zz + h * j) + E([0, i * w / 2, 0])          # noqa: E731
        m = max(3, round((x1 - x0) / 2.1))
        X = np.linspace(x0, x1, m + 1)
        out = [PL.tube("GANGWAY CHORD", mat, [P(x0, i, j), P(x1, i, j)], r, 5 if light else 9, node) for i in (-1, 1) for j in (0, 1)]
        out.append(O._beam("GANGWAY WALK", P(x0, 0, 0) + q * .05, P(x1, 0, 0) + q * .05, w - .1, .06, node, "deck"))
        if light:
            return out
        out += [O._beam("GANGWAY KERB", P(x0, i * .93, 0) + q * .13, P(x1, i * .93, 0) + q * .13, .02, .16, node, "yellow") for i in (-1, 1)]
        if not PL.plain():                                             # bars across it, so that nobody slips when it leans
            out += [O._beam("GANGWAY TREAD", P(x, -.86, 0) + q * .095, P(x, .86, 0) + q * .095, .05, .03, node, "gear", (math.cos(p.up), 0, math.sin(p.up))) for x in np.arange(x0 + .4, x1, .8)]
        out += [PL.tube("GANGWAY HAND RAIL", "steel", [P(x0, i * .97, 0) + q * 1.05, P(x1, i * .97, 0) + q * 1.05], .03, 6, node) for i in (-1, 1)] + [PL.tube("GANGWAY BRACE", mat, [P(x0, i, 0), P(x0, i, 1)], .5 * r, 6, node) for i in (-1, 1)]
        for k, (a, b) in enumerate(zip(X, X[1:])):
            for i in (-1, 1):
                out += [PL.tube("GANGWAY BRACE", mat, [P(a, i, k % 2), P(b, i, 1 - k % 2)], .55 * r, 6, node), PL.tube("GANGWAY BRACE", mat, [P(b, i, 0), P(b, i, 1)], .5 * r, 6, node)]
            out.append(PL.tube("GANGWAY BRACE", mat, [P(b, -1, 1), P(b, 1, 1)], .5 * r, 6, node))
        return out
    turn += truss(0, p.fixed, 1.75, 2.45, 0, UP, "yellow", .085)
    slide += truss(p.tail, p.end, 1.30, 2.0, .22, OUT, "white", .065)
    tip = hinge + d * p.end + q * .29
    slide += [PL.slab("GANGWAY TIP", "gear", tip[0] - .1, tip[0] + 1.3, -.95, .95, tip[2] - .22, tip[2] - .08, .02, OUT), PL.cyl("GANGWAY BUMPER", "rubber", tip + [1.35, -1.02, -.2], tip + [1.35, 1.02, -.2], .24, 14, OUT)]
    at = lambda x, y, h: hinge + d * x + q * h + E([0, y, 0])            # noqa: E731
    if not light:                                                      # what carries the inner bridge in the outer one: wheels under it at the mouth, wheels at its tail against the top; a flap down to the outer floor
        turn += [PL.cyl("GANGWAY ROLLER", "winch", at(p.fixed + .16, y - .10, .035), at(p.fixed + .16, y + .10, .035), .115, 16, UP) for y in (-.65, .65)] + [O._beam("GANGWAY ROLLER BED", at(p.fixed - .05, y, -.12), at(p.fixed + .32, y, -.12), .34, .08, UP, "yellow") for y in (-.65, .65)]
        turn += [O._beam("GANGWAY ROLLER BED", at(p.fixed + .16, s_ * (.65 + .14), -.12), at(p.fixed + .16, s_ * (.65 + .14), .10), .14, .04, UP, "yellow", (0, 1.0, 0)) for s_ in (-1, 1)]
        slide += [PL.cyl("GANGWAY ROLLER", "winch", at(p.tail + .2, y - .06, 2.29), at(p.tail + .2, y + .06, 2.29), .07, 12, OUT) for y in (-.78, .78)] + [O._beam("GANGWAY ROLLER BED", at(p.tail + .2, y - .20 * np.sign(y), 2.29), at(p.tail + .2, y, 2.29), .05, .05, OUT, "yellow", (0, 0, 1.0)) for y in (-.78, .78)]
        turn += [PL.cyl("GANGWAY ROLLER", "rubber", at(p.fixed + .16, y, .30), at(p.fixed + .16, y, .46), .10, 12, UP) for y in (-.82, .82)] + [O._beam("GANGWAY ROLLER BED", at(p.fixed - .06, y, .27), at(p.fixed + .26, y, .27), .05, .10, UP, "yellow", (-math.sin(p.up), 0, math.cos(p.up))) for y in (-.84, .84)] if not PL.plain() else []       # and one at each side
        if not PL.plain():                                             # outside the outer bridge a tray with cables; at the landing two gates and a lamp that says "walk" or "wait"
            y = -p.s * 1.02
            turn += [O._beam("GANGWAY TRAY", at(.3, y, .55), at(p.fixed - .2, y, .55), .28, .05, UP, "steel", tuple(q))] + [PL.tube("GANGWAY CABLE", "black", [at(.3, y - p.s * .045, .47 + .07 * i), at(p.fixed - .2, y - p.s * .045, .47 + .07 * i)], .022, 5, UP, caps=False) for i in range(3)]
            turn += [O._beam("GANGWAY TRAY EAR", at(x, -p.s * .86, .55), at(x, y, .55), .06, .06, UP, "yellow", tuple(q)) for x in np.arange(1.2, p.fixed - .5, 3.6)]
            g0 = p.end + .05
            for s_ in (-1, 1):
                slide += [PL.tube("GANGWAY GATE", "yellow", [at(g0, s_ * .66, h_), at(g0 + .52, s_ * .74, h_)], .025, 6, OUT) for h_ in (.55, .90, 1.25)] + [PL.tube("GANGWAY GATE", "yellow", [at(g0 + e, s_ * (.66 + .154 * e), .20), at(g0 + e, s_ * (.66 + .154 * e), 1.28)], .032, 7, OUT) for e in (0, .52)]
            slide += [PL.tube("SIGNAL POST", "white", [at(p.end, -.65, 2.18), at(p.end, -.65, 2.75)], .035, 7, OUT), PL.slab("SIGNAL BOX", "black", *(lambda c: (c[0] - .07, c[0] + .07, c[1] - .10, c[1] + .10, c[2] - .25, c[2] + .25))(at(p.end, -.65, 2.95)), .01, OUT)]
            slide += [PL.cyl("SIGNAL GLASS", m, at(p.end + .06, -.65, 2.95 + h_), at(p.end + .09, -.65, 2.95 + h_), .065, 12, OUT) for m, h_ in (("red", .12), ("green", -.12))]
        slide.append(O._beam("GANGWAY FLAP", at(p.tail + .02, 0, .27), at(p.tail - 1.1, 0, .115), 1.05, .015, OUT, "gear"))
    # rams from the frame over the hinge that hold and lift it, each a tube and a rod that point at each other; two ropes over the frame's head down to the winch on the house
    foot, eye = E([.13, 0, z + 3.47]), at(5.2, 0, 2.30)
    L0 = [math.dist((foot[0], foot[2]), hinge[[0, 2]] + np.array([math.cos(t + p.up), math.sin(t + p.up)]) * 5.2 + np.array([-math.sin(t + p.up), math.cos(t + p.up)]) * 2.30) for t in np.radians(p.lift)]
    long, u = min(L0) - .45, (eye - foot) / np.linalg.norm(eye - foot)
    moves = {f"{TURN[:-5]}_ram_a": Move(tuple(foot), how="fixed", on=TURN, lo=0, hi=0), f"{TURN[:-5]}_ram_b": Move(tuple(eye), how="fixed", on=UP, lo=0, hi=0), "gangway_ram": Move(tuple(foot), how="aim", on=TURN, to="gangway_ram_b", lo=0, hi=0), "gangway_rod": Move(tuple(eye), how="aim", on=UP, to="gangway_ram_a", lo=0, hi=0)}
    for y in (-1.16, 1.16):
        w_ = E([0, y, 0])
        turn += [PL.tube("GANGWAY RAM", "hull", [foot + w_, foot + w_ + u * long], .13, 8 if light else 14, "gangway_ram"), PL.tube("GANGWAY RAM", "chrome", [eye + w_, eye + w_ - u * long], .08, 8 if light else 14, "gangway_rod")]
        turn.append(O._beam("GANGWAY FRAME", (-1.3, y * 1.24, z), (1.0, y * 1.08, z + 5.6), .24, .30, TURN, "yellow"))
        if not light:
            sy = math.copysign(1, y)
            turn += [PL.cyl("GANGWAY RAM PIN", "steel", foot + w_ - [0, .16, 0], foot + w_ + [0, .22, 0], .09, 12, TURN), PL.tube("GANGWAY RAM EAR", "yellow", [at(5.2, .875 * sy, 2.45), eye + w_ + [0, .14 * sy, 0]], .08, 8, UP), PL.cyl("GANGWAY RAM NECK", "gear", foot + w_ + u * (long - .16), foot + w_ + u * (long + .02), .16, 14, "gangway_ram")]
    head, end = RV.W((1.0, z + 5.6 + .42), .24, 1), RV.W(tuple(at(.72 * p.fixed, 0, 2.75)[[0, 2]]), 0.0, 1)
    N = RV.ends(moves, "gangway_stay", head, end, TURN, UP)
    winch = RV.W((-2.5, z + 2.3 + .52), .24, 1)
    for y in (-.72, .72):
        a, b = RV.W(head.c, head.r, 1, y), RV.W(end.c, 0.0, 1, y)
        turn += RV.span("GANGWAY STAY", N, a, b, .02, 50.0, 0.0)
        if light:
            continue
        n0, n1 = RV.tangent(RV.W(winch.c, winch.r, 1, y), a)[0], RV.tangent(a, b)[0]
        turn += [RV.leg("GANGWAY STAY", *(lambda t: (t[1], y, t[2], y))(RV.tangent(RV.W(winch.c, winch.r, 1, y), a)), .02, TURN)] + RV.lay("GANGWAY STAY", a, n0, RV.bend(n0, n1, 1), .02, TURN) + RV.wheel("GANGWAY STAY WHEEL", a, .06, .02, TURN)
        turn += [PL.slab("GANGWAY STAY CHEEK", "yellow", .84, 1.16, y + g - .015, y + g + .015, z + 5.6, z + 6.2, .02, TURN) for g in (-.10, .10)] + RV.coil("GANGWAY ROPE", winch.c[0], winch.c[1], y - .32, y + .32, winch.r, .02, TURN)
        turn += [PL.slab("GANGWAY STAY EAR", "yellow", *(end.c[0] + g for g in (-.12, .12)), y - .05, y + .05, end.c[1] - .40, end.c[1] + .10, .02, UP), O._beam("GANGWAY STAY BAR", at(.72 * p.fixed, -.95, 2.45), at(.72 * p.fixed, .95, 2.45), .14, .14, UP, "yellow", (0, 0, 1.0))][:2 if y > 0 else 1]
        turn += [PL.cyl("GANGWAY WINCH", "winch", (winch.c[0], y + g - .03, winch.c[1]), (winch.c[0], y + g + .03, winch.c[1]), .40, 20, TURN) for g in (-.35, .35)] + [PL.slab("GANGWAY WINCH", "winch", winch.c[0] - .3, winch.c[0] + .3, y + g - .03, y + g + .03, z + 2.28, winch.c[1], .02, TURN) for g in (-.42, .42)]
    turn.append(O._beam("GANGWAY FRAME", (1.0, -1.36, z + 5.6), (1.0, 1.36, z + 5.6), .28, .28, TURN, "yellow", (0, 0, 1.0)))
    lamps = []
    if not light:
        for q_ in F.louvre((-3.52, 0, z + .5), 1.8, 1.3, 180, 7, "upper"):
            turn.append(q_.moved(node=TURN))
        lamps.append(F.flood(turn, "flood.gangway", (1.1, 0, z + 5.3), (1, 0, -.35), .5, .4))
        for q_ in turn:
            if q_.lamp:
                q_.node = TURN
    c, sn = math.cos(p.a), math.sin(p.a)
    R = E([[c, -sn, 0], [sn, c, 0], [0, 0, 1.0]])
    if p.a:
        turn, slide = ([w.moved(R, (0, 0, 0), node=w.node) for w in g] for g in (turn, slide))
        lamps = [replace(w, at=tuple(R @ E(w.at)), aim=tuple(R @ E(w.aim))) for w in lamps]
    lo, hi = (-90.0, 90.0) if p.out else ((0.0, 180.0) if s > 0 else (-180.0, 0.0))
    more = p.more
    follow = {n: replace(m, at=tuple(R @ E(m.at))) for n, m in moves.items()}
    moves = {TURN: Move((0, 0, H), (0, 0, 1), "turn", lo, hi, title="Gangway: turn"), UP: Move(tuple(R @ hinge), tuple(R @ E([0, -1.0, 0])), "turn", *p.lift, on=TURN, title="Gangway: lift"), OUT: Move(tuple(R @ hinge), tuple(R @ d), "slide", -7.5 if p.out else 0, more, on=UP, title="Gangway: slide out"), **follow}
    return PL.trimmed(Model(S._joined([*still, *turn, *slide]), lamps=lamps, moves=moves))


def _gangway_rooms(v):
    p = bridge(v)
    e = p.end + 3.6
    arm = (-1.5, 1.5, 1.0, e, p.H, p.H + 6.2) if p.out else (1.0, e, -1.5, 1.5, p.H, p.H + 3.6)
    arm = arm if p.s > 0 or not p.out else (arm[0], arm[1], -arm[3], -arm[2], *arm[4:])
    return ((-2.6, 2.6, *sorted((p.s * 2.6, -p.s * 5.35)), 0, p.H + 1.1), (-4.5, 4.5, *sorted((p.s * 1.3, -p.s * 4.4)), p.H - 2.0, p.H + 1.1), (-4.1, 4.1, -4.1, 4.1, p.H, p.H + 6.4), arm)


GANGWAY = Thing("platform_gangway", "Bridge to a platform, slides out", _gangway, where="edge", likes=.05, most=2, over=True, ships=(60, 260), weight=0, fine=1.6, normal=2.0, far="yellow", size=lambda v: (9.0, 5.2, 11.8), rooms=_gangway_rooms, mass=lambda v: 60 + 1.6 * v.reach, high=lambda v: 6.0, asks=("afloat",),
                fields=(Field("side", "Side", (Option("port", "Port side"), Option("starboard", "Starboard side")), True, "On deck"), Number("x", "From the middle of the ship", -200, 200, .1, "m", True, "On deck"), Number("reach", "Length when it is out", 24, 50, .5, "m", True, "On deck"),
                        Field("out", "The bridge", (Option("auto", "Out when she is sunk to work"), Option("yes", "Out over the side"), Option("no", "Lies along the side")), True, "On deck")),
                auto={"reach": lambda f: float(np.clip(round(.30 * f["length"]), 24, 38))})


# ------------------------------------------------------------------------------------------------- what a platform is supplied with
CELL = (8.4, 4.3)                                                      # m of deck for one piece, room to walk round it and to hook it on


def _cells(v) -> list:
    """[(x, y, kind)] in rows, those at the edges of the field first; the lane along the middle stays free for the trolley."""
    nx, ny = int(min(v.bed - 1, 90) / CELL[0]), int((v.wide / 2 - 2.6) / CELL[1])
    P = [((i - (nx - 1) / 2) * CELL[0], s * (2.6 + (j + .5) * CELL[1]), i, j * s + (s < 0) * 50) for i in range(nx) for j in range(ny) for s in (-1, 1)]
    rng = np.random.default_rng(11)
    P.sort(key=lambda q: -abs(q[1]) / 6 + rng.random() * 3.2)
    kinds = ("box", "pipes", "tanks", "box", "totes", "stack", "basket", "box", "timber", "tanks")
    return [(x, y, kinds[(3 * i + 7 * abs(j) + n) % 10]) for n, (x, y, i, j) in enumerate(P[:max(1, round(len(P) * v.amount / 100))])] if P else []


def _basket(x, y, l, w, h, parts, mat="yellow"):
    parts += [PL.slab("CARGO BASKET", mat, x - l / 2, x + l / 2, y - w / 2, y + w / 2, .12, .22, .01)] + [PL.slab("CARGO BASKET", mat, x + d - .1, x + d + .1, y - w / 2, y + w / 2, 0, .13, 0) for d in (-.3 * l, .3 * l)]
    n = max(3, round(l / 1.2))
    for s in (-1, 1):
        parts += [PL.tube("CARGO BASKET", mat, [(x + (i / n - .5) * (l - .06), y + s * (w / 2 - .04), .2), (x + (i / n - .5) * (l - .06), y + s * (w / 2 - .04), h)], .035, 5) for i in range(n + 1)]
    parts += [PL.tube("CARGO BASKET", mat, [(x - l / 2 + .03, y - w / 2 + .04, z), (x + l / 2 - .03, y - w / 2 + .04, z), (x + l / 2 - .03, y + w / 2 - .04, z), (x - l / 2 + .03, y + w / 2 - .04, z)], .035, 5, closed=True) for z in ((h,) if PL.plain() else (h, .5 * h + .1))]


def _supplies(v):
    """Containers, open baskets with pipes, tanks in their frames, white cubes in cages on pallets, timber: each on its own place."""
    parts, many = [], []
    for k, (x, y, kind) in enumerate(_cells(v)):
        if K.light():
            parts.append(PL.slab("STORES", ("white", "orange", "yellow", "hull")[k % 4], x - 3, x + 3, y - 1.2, y + 1.2, 0, 2.5 if kind in ("box", "stack", "tanks") else 1.2, 0))
            continue
        if kind in ("box", "stack"):
            many += [("container", {"long": 6.06, "tone": ("white", "box", "orange", "white")[(k + t) % 4]}, [(x, y, .02 + 2.62 * t, 0.0 if k % 3 else math.pi)]) for t in range(1 + (kind == "stack"))]
        elif kind in ("pipes", "basket"):
            _basket(x, y, 7.2 if kind == "pipes" else 5.0, 1.7, 1.15, parts, "yellow" if k % 2 else "hull")
            if kind == "pipes":
                r = (.10, .15)[k % 2]
                parts += [PL.tube("PIPES", "steel" if (i + j) % 4 else "rusty", [(x - 3.3 + .1 * (i % 2), y - .72 + r + i * 2.1 * r, .24 + r + j * 1.8 * r), (x + 3.2, y - .72 + r + i * 2.1 * r, .24 + r + j * 1.8 * r)], r, 8) for j in range(3) for i in range(int(1.44 / (2.1 * r))) if not PL.plain() or j == 2 or i in (0, int(1.44 / (2.1 * r)) - 1)]
            else:
                parts += [PL.rbox("CRATE", ("timber", "box", "red")[(k + i) % 3], (1.1, 1.2, .8 + .2 * (i % 2)), (x - 1.7 + 1.25 * i, y, .22 + .4 + .1 * (i % 2)), .03, 1) for i in range(3)]
        elif kind == "tanks":
            for d in (-1.75, 1.75):
                a = E([x + d, y, 0])
                parts += [PL.tube("TANK FRAME", "hull", [a + [i * 1.4, j * 1.15, 0], a + [i * 1.4, j * 1.15, 2.5]], .06, 6) for i in (-1, 1) for j in (-1, 1)] + [PL.tube("TANK FRAME", "hull", [a + [i * 1.4, j * 1.15, z] for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .06, 6, closed=True) for z in (.12, 2.45)]
                parts += [PL.cyl("STORE TANK", "white" if k % 2 else "steel", a + [-1.05, 0, 1.3], a + [1.05, 0, 1.3], .98, 22), *[PL.cyl("STORE TANK", "white" if k % 2 else "steel", a + [e * 1.05, 0, 1.3], a + [e * 1.30, 0, 1.3], .98, 22, r2=.6) for e in (-1, 1)], PL.cyl("STORE TANK LID", "gear", a + [0, 0, 2.2], a + [0, 0, 2.42], .28, 14)]
        elif kind == "totes":
            for i in range(4):
                for j in range(2):
                    a = (x - 2.1 + 1.4 * i, y - .72 + 1.44 * j)
                    parts += [PL.slab("PALLET", "timber", a[0] - .6, a[0] + .6, a[1] - .5, a[1] + .5, 0, .14, 0), PL.rbox("TOTE", "white", (1.08, .92, .92), (*a, .595), .06, 1)] + ([PL.tube("TOTE CAGE", "steel", [(a[0] + p * .57, a[1] + q * .48, z) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .012, 4, closed=True) for z in (.3, .6, .9, 1.1)] + [PL.tube("TOTE CAGE", "steel", [(a[0] + p * .57, a[1] + q * .48, .13), (a[0] + p * .57, a[1] + q * .48, 1.1)], .014, 3, caps=False) for p in (-1, 0, 1) for q in (-1, 1)] if not PL.plain() else [])
        else:
            parts += [PL.slab("TIMBER", "timber", x - 2.4 + .05 * (g % 3), x + 2.4 - .06 * (h % 2), y - .85 + .43 * g, y - .85 + .43 * g + .38, .10 + h * .30, .10 + h * .30 + .298, 0) for h in range(4) for g in range(4 - (h == 3))] + [PL.slab("PALLET", "timber", x + d - .06, x + d + .06, y - .9, y + .9, 0, .10, 0) for d in (-1.8, 0, 1.8)]
    if not K.light() and v.bed > 14:
        many += [("person", {"pose": "WALKING", "look": 2}, [(-.12 * v.bed, .4, 0, .3)]), ("person", {"pose": "POINTING", "look": 0}, [(.22 * v.bed, -.8, 0, 2.6)])]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _supply_rooms(v):
    return tuple((x - 3.7, x + 3.7, y - 1.4, y + 1.4, 0, 5.3 if kind == "stack" else 2.7) for x, y, kind in _cells(v)) or ((-.1, .1, -.1, .1, 0, .1),)


def _supply_size(v):
    B = E(_supply_rooms(v))
    return 2 * float(np.abs(B[:, :2]).max()), 2 * float(np.abs(B[:, 2:4]).max()), float(B[:, 5].max())


SUPPLIES = Load("supplies", "Stores: containers, baskets, tanks", _supplies, asks=("bed", "wide"), weight=0, ships=(60, 260), once=True, size=_supply_size, rooms=_supply_rooms, mass=lambda v: 7.0 * len(_cells(v)), high=lambda v: 1.2, far="white", fine=1.2, normal=2.4,
                fields=(Number("amount", "How full the deck is", 5, 100, 5, "%", True, "Load"),), auto={"amount": lambda f: 45.0})
MODULES = (POST, RIG, GANGWAY, SUPPLIES)
