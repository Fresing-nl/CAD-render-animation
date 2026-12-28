"""What stands on deck and at both ends (task 0890a): towers, legs, ramps, mooring gear, a gangway, boats, winches, a foremast."""
import math

import numpy as np

from .. import fit as F, ship_kit as K
from ...vehicles.kit import rbox, tube
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing

E = np.array
G = "On deck"
SIDE = Field("side", "Side", (Option("port", "Port"), Option("starboard", "Starboard")), True, G)
X = Number("x", "From the middle of the ship", -200, 200, .1, "m", True, G)


# ------------------------------------------------------------------------------------------------- towers and legs
def _tower(v):
    l, w, h = v.long / 2, v.wide / 2, v.high
    parts = [K.slab("TOWER", "hull" if False else "house", -l, l, -w, w, 0, h, .15), K.slab("TOWER TOP", "deck", -l + .1, l - .1, -w + .1, w - .1, h, h + .04, 0)]
    many = []
    if not K.light():
        for z in np.arange(3, h - 1, 3.0):
            parts.append(K.slab("TOWER LINE", "house", -l - .03, l + .03, -w - .03, w + .03, z, z + .1, 0))
        many = [("hoop", {}, [(l * .5, -w, 3 * k, -math.pi / 2) for k in range(int(h / 3))]), *K.guard([(-l + .1, -w + .1, h), (l - .1, -w + .1, h), (l - .1, w - .1, h), (-l + .1, w - .1, h), (-l + .1, -w + .1, h)])]
        parts += [F.cyl("TOWER VENT", "house", (x, 0, h), (x, 0, h + 1.2), .3, 14) for x in (-l * .5, l * .4)]
    return Model(parts, many=K.gather(many))


TOWER = Thing("tower", "Pair of towers", _tower, where="edge", pair=True, most=4, likes=.02, ships=(120, 320), size=lambda v: (v.long, v.wide, v.high + 1.25), mass=lambda v: .09 * v.long * v.wide * v.high, far="house", grow="high",
              fields=(X, Number("long", "Length", 4, 30, .1, "m", True, G), Number("wide", "Breadth", 3, 14, .1, "m", True, G), Number("high", "Height", 6, 40, .1, "m", True, G)),
              auto={"long": lambda f: float(np.clip(.045 * f["length"], 7, 13)), "wide": lambda f: float(np.clip(.13 * f["beam"], 4, 7.5)), "high": lambda f: float(np.clip(.09 * f["length"], 12, 24))})


def _leg_r(v):
    return v.across / 2


def _leg(v):
    """A leg through the hull with its jacking house; afloat it is pulled up."""
    r, up, dn = _leg_r(v), v.long - v.tall - v.draught - .5, v.tall + v.draught + .5
    n = 12 if K.light() else 40
    top, bot = v.long - dn, -dn
    if v.kind == "lattice":
        c = [(r * math.cos(a), r * math.sin(a)) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
        leg = [tube("LEG", "yellow", [(x, y, bot), (x, y, top)], .11 * r + .12, 6 if K.light() else 12) for x, y in c]
        bay = max(3.0, 1.5 * r) * (3 if K.light() else 1)
        z = np.linspace(bot, top, max(2, int((top - bot) / bay)) + 1)
        for a, b in zip(z, z[1:]):
            for i in range(3):
                p, q = c[i], c[(i + 1) % 3]
                leg += [tube("LEG BRACE", "yellow", [(*p, a), (*q, b)], .05 * r + .05, 4 if K.light() else 6), tube("LEG BRACE", "yellow", [(*q, a), (*p, b)], .05 * r + .05, 4 if K.light() else 6)]
    else:
        leg = [F.cyl("LEG", "yellow", (0, 0, bot), (0, 0, top), r * .86, n)]
        if not K.light():
            leg += [K.slab("LEG RACK", "gear", -.25, .25, s * r * .86 - .12, s * r * .86 + .12, bot, top, 0) for s in (-1, 1)]
    leg.append(F.cyl("LEG FOOT", "hull", (0, 0, bot - .3), (0, 0, bot + .9), r * 1.02, n))
    for p in leg:
        p.node = "leg"
    b = r + .9
    h = v.jack
    house = [K.slab("JACK HOUSE", "house", *q, 0, h, .06) for q in ((-b, b, r + .05, b), (-b, b, -b, -r - .05), (-b, -r - .05, -b, b), (r + .05, b, -b, b))]
    if not K.light():
        house += [K.slab("JACK", "gear", x - .5, x + .5, s * b - .1, s * b + .25, z, z + 1.0, .04) for s in (-1, 1) for x in (-b * .5, b * .5) for z in np.arange(.8, h - 1.2, 1.6)]
    del up
    return Model(house + leg, moves={"leg": Move((0, 0, 0), (0, 0, 1), "slide", -(v.long - dn - h - 2), 0.0, title="Leg")})


def _leg_spots(v, room):
    x0, x1, edge = room
    n, b = int(v.count) // 2, _leg_r(v) + 1.2
    return tuple((x, s * (edge(x - b, x + b) - b - .1), (1, s)) for x in np.linspace(x0 + b + .05 * (x1 - x0), x1 - b - .05 * (x1 - x0), n) for s in (1, -1))


LEGS = Thing("legs", "Legs to stand on the sea bed", _leg, where="through", ships=(50, 180), weight=.3, asks=("tall", "draught"), spots=_leg_spots, size=lambda v: (v.across + 1.8, v.across + 2.5, v.long - v.tall - v.draught - .5), far="yellow",
             rooms=lambda v: ((-_leg_r(v) - 1, _leg_r(v) + 1, -_leg_r(v) - 1.2, _leg_r(v) + 1.2, 0, v.jack), (-_leg_r(v), _leg_r(v), -_leg_r(v), _leg_r(v), v.jack, v.long - v.tall - v.draught - .5),
                              (-_leg_r(v) * 1.03, _leg_r(v) * 1.03, -_leg_r(v) * 1.03, _leg_r(v) * 1.03, -v.tall - v.draught - .85, 0)),
             holes=lambda v: ((-_leg_r(v) * 1.04 - .05, _leg_r(v) * 1.04 + .05, -_leg_r(v) * 1.04 - .05, _leg_r(v) * 1.04 + .05, -v.tall - v.draught - 1, 1.0),), mass=lambda v: .055 * v.across ** 2 * v.long * .6 + 40, high=lambda v: v.long / 2 - v.tall - v.draught,
             fields=(Field("count", "How many", (Option("4", "4 legs"), Option("6", "6 legs", .6)), True, G), Field("kind", "Legs", (Option("round", "Round tubes"), Option("lattice", "Lattice", .6)), True, G), Number("long", "Length", 25, 180, 1, "m", True, G),
                     Number("across", "Breadth", 1.5, 14, .1, "m", True, G), Number("jack", "Jacking house, height", 2, 16, .1, "m", True, G)),
             auto={"long": lambda f: float(np.clip(.66 * f["length"], 35, 110)), "across": lambda f: float(np.clip(.115 * f["beam"], 2, 8)), "jack": lambda f: float(np.clip(.05 * f["length"], 3, 9))})


# ------------------------------------------------------------------------------------------------- ramps
def _stern_ramp(v):
    """A ramp folded up against the transom; its hinge at the deck."""
    l, w = v.long, v.across / 2
    parts = [K.slab("RAMP", "gear", -.55, -.1, -w, w, -.4, l - .4, .04, "ramp")]
    if not K.light():
        parts += [K.slab("RAMP BEAM", "gear", -.80, -.55, y - .12, y + .12, -.3, l - .6, 0, "ramp") for y in np.linspace(-w + .3, w - .3, max(3, int(v.across / 2.2)))]
        parts += [K.slab("RAMP BEAM", "gear", -.72, -.55, -w, w, z, z + .18, 0, "ramp") for z in np.arange(.8, l - .8, 2.2)]
        parts += [F.cyl("RAMP HINGE", "steel", (-.15, y - .4, -.35), (-.15, y + .4, -.35), .18, 12) for y in np.linspace(-w * .85, w * .85, 4)]
    parts += [K.slab("RAMP POST", "house", -.15, .9, s * (w + .35) - .3, s * (w + .35) + .3, 0, min(l + .5, 6.0), .05) for s in (-1, 1)]
    return Model(parts, moves={"ramp": Move((-.15, 0, -.35), (0, -1, 0), "turn", 0, 100, title="Stern ramp")})


RAMP = Thing("stern_ramp", "Stern ramp", _stern_ramp, where="stern", ships=(40, 300), weight=.3, size=lambda v: (1.7, v.across + 1.3, max(v.long, 6.0)), rooms=lambda v: ((-.85, .95, -v.across / 2 - .65, v.across / 2 + .65, -.5, max(v.long - .4, min(v.long + .5, 6.0))),),
             mass=lambda v: .35 * v.long * v.across, far="gear", fields=(Number("long", "Length", 4, 40, .1, "m", True, G), Number("across", "Breadth", 3, 30, .1, "m", True, G)),
             auto={"long": lambda f: float(np.clip(.08 * f["length"], 6, 16)), "across": lambda f: float(np.clip(.45 * f["beam"], 4, 18))})


def _quarter(v):
    """The big ramp over the quarter, folded up: part one on edge against the house of its winches, the foot folded over it."""
    l, w = v.long * .55, v.across
    c, s = math.cos(math.radians(35)), math.sin(math.radians(35))
    parts = []

    def on(ps):
        return F.turned(ps, z=180 - 35)
    parts += on([K.slab("RAMP", "gear", .1, .8, -w / 2, w / 2, 0, l, .05, "ramp"), K.slab("RAMP FOOT", "gear", .9, 1.4, -w / 2 + .2, w / 2 - .2, l * .15, l, .05, "ramp")])
    if not K.light():
        parts += on([K.slab("RAMP BEAM", "gear", 1.4, 1.65, y - .12, y + .12, l * .18, l * .98, 0, "ramp") for y in np.linspace(-w / 2 + .5, w / 2 - .5, 5)])
    parts += on([K.slab("RAMP TOWER", "house", -.6, .4, q * (w / 2 + .5) - .35, q * (w / 2 + .5) + .35, 0, l + 1.5, .06) for q in (-1, 1)])
    parts += on([K.slab("RAMP TOWER", "house", -.6, .1, -w / 2 - .8, w / 2 + .8, l + .7, l + 1.5, .06)])
    del c, s
    return Model(parts, moves={"ramp": Move((0, 0, 0), (math.sin(math.radians(145)), -math.cos(math.radians(145)), 0), "turn", 0, 95, title="Quarter ramp")})


def _q_size(v):
    a = math.radians(35)
    w, d = v.across + 1.7, 2.4
    return d * math.cos(a) + w * math.sin(a), d * math.sin(a) + w * math.cos(a), v.long * .55 + 1.5


QUARTER = Thing("quarter_ramp", "Ramp over the quarter", _quarter, where="edge", most=1, likes=.0, over=True, ships=(90, 300), weight=.1, size=_q_size, mass=lambda v: .3 * v.long * v.across, far="gear",
                rooms=lambda v: ((-_q_size(v)[0] / 2 - .6, _q_size(v)[0] / 2 + .6, -_q_size(v)[1] / 2 - .6, _q_size(v)[1] / 2 + .6, 0, _q_size(v)[2]),),
                fields=(Field("side", "Side", (Option("starboard", "Starboard"), Option("port", "Port")), True, G), X, Number("long", "Length", 10, 45, .5, "m", True, G), Number("across", "Breadth", 4, 14, .1, "m", True, G)),
                auto={"long": lambda f: float(np.clip(.17 * f["length"], 16, 36)), "across": lambda f: float(np.clip(.24 * f["beam"], 5, 9))})


# ------------------------------------------------------------------------------------------------- mooring gear
def _gear(v, front):
    """The winches with their drums, chain and pipes; the bigger she is the bigger they are."""
    k = v.scale
    n, parts = 10 if K.light() else 26, []
    y0 = 1.55 * k
    for s in (-1, 1):
        x = .2 * k
        parts += [rbox("WINCH BED", "gear", (2.0 * k, 2.4 * k, .25 * k), (x, s * y0, .12 * k), .03, 1), F.cyl("WINCH DRUM", "rope", (x, s * y0 - .75 * k, .95 * k), (x, s * y0 + .05 * k, .95 * k), .42 * k, n), rbox("WINCH MOTOR", "gear", (.9 * k, .55 * k, .9 * k), (x, s * y0 + .85 * k, .7 * k), .05, 1)]
        parts += [F.cyl("WINCH FLANGE", "gear", (x, s * y0 + a * k - .04 * k, .95 * k), (x, s * y0 + a * k + .04 * k, .95 * k), .68 * k, n) for a in (-.8, .1)]
        if front:                                                      # the chain wheel, the chain over the deck and its stopper
            parts += [F.cyl("CHAIN WHEEL", "gear", (x, s * y0 + .28 * k, .95 * k), (x, s * y0 + .52 * k, .95 * k), .55 * k, n), rbox("CHAIN STOPPER", "gear", (.7 * k, .5 * k, .5 * k), (1.7 * k, s * y0 + .40 * k, .25 * k), .04, 1),
                      F.cyl("CHAIN PIPE", "gear", (2.75 * k, s * y0 + .40 * k, 0), (2.75 * k, s * y0 + .40 * k, .35 * k), .35 * k, n)]
            m = 6 if K.light() else 24
            pts = [(x + .55 * k * (1 - q) + 2.5 * k * q, s * y0 + .40 * k, .95 * k * (1 - q) ** 1.5 + .22 * k) for q in np.linspace(0, 1, m)]
            parts += [tube("CHAIN", "steel", pts, .10 * k, 5)] if K.light() else [rbox("CHAIN LINK", "steel", (.24 * k, .16 * k if i % 2 else .07 * k, .07 * k if i % 2 else .16 * k), p, .02 * k, 1) for i, p in enumerate(pts)]
        parts += [F.cyl("ROLLER", "gear", (-1.9 * k, s * y0 * 1.3, 0), (-1.9 * k, s * y0 * 1.3, .6 * k), .16 * k, n // 2)]
    return Model(parts)


def _gear_auto(f):
    return float(np.clip(f["length"] / 95, .35, 2.4))


WINDLASS = Thing("windlass", "Anchor winches", lambda v: _gear(v, True), where="fore", ships=(20, 500), weight=3, size=lambda v: (5.4 * v.scale, 5.8 * v.scale, 1.65 * v.scale), rooms=lambda v: ((-2.2 * v.scale, 3.2 * v.scale, -2.9 * v.scale, 2.9 * v.scale, 0, 1.65 * v.scale),), mass=lambda v: 9 * v.scale ** 3, far="gear",
                 fields=(Number("scale", "Size", .3, 3, .05, "", True, G),), auto={"scale": lambda f: min(_gear_auto(f), f["wide"] / 7.4 if f["wide"] > 2 else .35)})
MOORING = Thing("mooring", "Mooring winches", lambda v: _gear(v, False), where="aft", ships=(30, 500), weight=2, size=lambda v: (4.3 * v.scale, 5.8 * v.scale, 1.65 * v.scale), rooms=lambda v: ((-2.2 * v.scale, 1.4 * v.scale, -2.9 * v.scale, 2.9 * v.scale, 0, 1.65 * v.scale),), mass=lambda v: 7 * v.scale ** 3, far="gear",
                fields=(Number("scale", "Size", .3, 3, .05, "", True, G),), auto={"scale": lambda f: min(_gear_auto(f), f["wide"] / 7.4 if f["wide"] > 2 else .35)})


def _foremast(v):
    h = v.high
    r = .02 * h + .06
    parts = [F.cyl("FOREMAST", "house", (0, 0, 0), (0, 0, h), r, 8 if K.light() else 20, r2=.55 * r), K.slab("MAST SHELF", "house", -.1, .7, -.45, .45, h * .8, h * .8 + .08, 0)]
    parts += [tube("MAST STAY", "house", [(-.18 * h, s * .14 * h, 0), (0, 0, h * .6)], .6 * r, 5 if K.light() else 10) for s in (-1, 1)]
    lamps = [F.nav(parts, "masthead", "masthead", (.45, 0, h * .8 + .25), d=.22, h=.28), F.nav(parts, "anchor", "round_white", (0, 0, h + .2), d=.2, h=.25)]
    return Model(parts, lamps=lamps)


FOREMAST = Thing("foremast", "Foremast", _foremast, where="fore", ships=(45, 500), weight=2, size=lambda v: (.36 * v.high + .8, .30 * v.high, v.high + .4), rooms=lambda v: ((-.2 * v.high, .8, -.16 * v.high, .16 * v.high, 0, v.high + .4),), mass=lambda v: .06 * v.high ** 1.6,
                 fields=(Number("high", "Height", 3, 25, .1, "m", True, G),), auto={"high": lambda f: float(np.clip(.045 * f["length"], 4, 14))})


# ------------------------------------------------------------------------------------------------- the free-fall boat, the gangway, stores
def _boat(l, mat="orange", node="body"):
    """An enclosed lifeboat, its middle at the origin."""
    w, h = .32 * l, .36 * l
    n = 8 if K.light() else 20
    t = np.linspace(0, 1, 7 if K.light() else 15)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    k = np.sin(np.pi * np.clip(.04 + .92 * t, 0, 1)) ** .5
    V = np.concatenate([np.column_stack([np.full(n, (q - .5) * l), w / 2 * s * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .7, h / 2 * (.35 + .65 * s) * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8]) for q, s in zip(t, k)])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    T = [x for b in range(0, (len(t) - 1) * n, n) for x in (np.stack([b + i, b + j, b + n + j], 1), np.stack([b + i, b + n + j, b + n + i], 1))]
    e = (len(t) - 1) * n
    T += [np.stack([np.zeros(n - 2, int), j[1:-1], i[1:-1]], 1), np.stack([np.full(n - 2, e), e + i[1:-1], e + j[1:-1]], 1)]
    out = [F.outward(K.part("LIFEBOAT", mat, V, np.concatenate(T), 40, node))]
    out += [rbox("LIFEBOAT CABIN", mat, (.22 * l, .5 * w, .25 * h), (-.28 * l, 0, .52 * h), .05 * l, 2, node)]
    if not K.light():
        out += [rbox("LIFEBOAT WINDOW", "glass", (.03 * l, .4 * w, .10 * h), (-.18 * l, 0, .56 * h), .01, 1, node)] + F.both([rbox("LIFEBOAT WINDOW", "glass", (.05 * l, .02, .08 * h), (x * l, .43 * w, .16 * h), 0, 0, node) for x in (-.15, 0, .15)])
        out += [tube("LIFEBOAT FENDER", "rubber", [((q - .5) * l, s * w / 2 * r * 1.01, 0) for q, r in zip(t, k)], .012 * l, 5, node=node) for s in (-1, 1)]
    return out


def _freefall(v):
    l = 7.5
    a = 35.0
    parts = F.turned(_boat(l, node="lifeboat"), z=180, t=(0, 0, 0))
    parts = F.turned(parts, y=-a, t=(-1.0, 0, 5.3))
    d = E([-math.cos(math.radians(a)), 0, -math.sin(math.radians(a))])
    m = E([-1.0, 0, 5.3]) - E([-math.sin(math.radians(a)), 0, math.cos(math.radians(a))]) * 1.45
    parts += [tube("LAUNCH RAIL", "gear", [m - d * 4.4 + [0, s, 0], m + d * 4.6 + [0, s, 0]], .16, 5 if K.light() else 8) for s in (-.7, .7)]
    for q in (-3.6, 0.0, 2.6):
        p = m - d * -q
        parts += [tube("LAUNCH LEG", "gear", [p + [0, s * .7, 0], (max(p[0], .4), s * 1.2, 0)], .14, 5 if K.light() else 8) for s in (-1, 1)]
    return Model(parts, moves={"lifeboat": Move((-1.0, 0, 5.3), tuple(d), "slide", 0, 40, title="Free-fall lifeboat")})


FREEFALL = Thing("freefall", "Free-fall lifeboat", _freefall, where="stern", ships=(80, 500), size=lambda v: (9.4, 3.0, 9.0), mass=lambda v: 9.0, far="orange", weight=1, over=True, rooms=lambda v: ((-5.6, 3.8, -1.5, 1.5, .0, 9.0),))


def _gangway(v):
    """A tower with a bridge that reaches over to a platform; at rest it lies along the ship."""
    h, L = v.high, v.reach
    parts = [K.slab("GANGWAY TOWER", "house", -2.2, 2.2, -2.2, 2.2, 0, h, .08), F.cyl("GANGWAY RING", "black", (0, 0, h), (0, 0, h + .5), 1.9, 12 if K.light() else 30)]
    top = [K.slab("GANGWAY FLOOR", "deck", -2.4, 2.6, -2.0, 2.0, h + .5, h + .7, .03), K.slab("GANGWAY CAB", "house", -2.2, -.2, -2.0, -.3, h + .7, h + 3.0, .06), K.slab("GANGWAY CAB GLASS", "glass", -1.0, -.17, -2.03, -.27, h + 1.7, h + 2.7, .02)]
    b = K.lattice("GANGWAY BRIDGE", "yellow", (2.6, .9, h + 1.6), (2.6 + L * .72, .9, h + 1.6), (1.5, 1.6), (1.5, 1.6), max(4, int(L * .72 / 1.8)), .07) + [K.slab("GANGWAY WALK", "deck", 2.6, 2.6 + L * .72, .25, 1.55, h + .78, h + .85, 0)]
    t = K.lattice("GANGWAY END", "gear", (2.6 + L * .35, .9, h + 1.6), (2.6 + L * .72 + 2.0, .9, h + 1.6), (1.2, 1.25), (1.2, 1.25), max(3, int(L * .4 / 1.8)), .05)
    for q in top:
        q.node = "gangway_slew"
    for q in b:
        q.node = "gangway_rise"
    for q in t:
        q.node = "gangway_out"
    many = [] if K.light() else [("hoop", {}, [(-2.2, 0, 3 * i, math.pi) for i in range(int(h / 3))])]
    return Model(parts + top + b + t, moves={"gangway_slew": Move((0, 0, h), (0, 0, 1), "turn", -180, 180, title="Gangway: slew"), "gangway_rise": Move((2.6, .9, h + .8), (0, -1, 0), "turn", -18, 22, on="gangway_slew", title="Gangway: rise"),
                                                      "gangway_out": Move((2.6, .9, h + 1.6), (1, 0, 0), "slide", 0, L * .28, on="gangway_rise", title="Gangway: out")}, many=many)


GANGWAY = Thing("gangway", "Gangway tower", _gangway, where="edge", most=1, likes=.45, ships=(60, 160), weight=.3, size=lambda v: (4.8, 4.5, v.high + 3.1), mass=lambda v: 30 + 2.2 * v.high + .5 * v.reach, over=True, high=lambda v: .7 * v.high, far="yellow",
                rooms=lambda v: ((-2.42, 2.62, -2.25, 2.25, 0, v.high + 3.1), (2.4, 2.7 + v.reach * .72 + 2.0, -.05, 1.9, v.high + .6, v.high + 2.6)),
                fields=(SIDE, X, Number("high", "Height of the tower", 3, 30, .5, "m", True, G), Number("reach", "Reach", 10, 45, .5, "m", True, G)), auto={"high": lambda f: float(np.clip(20 - f["tall"] - 6, 5, 16)), "reach": lambda f: float(np.clip(.3 * f["length"], 14, 30))})


def _hut(v):
    l, w, h = v.long / 2, v.wide / 2, 2.6
    return Model([K.slab("DECK HOUSE", "house", -l, l, -w, w, 0, h, .06), K.slab("DECK HOUSE ROOF", "house", -l - .1, l + .1, -w - .1, w + .1, h, h + .1, .03)], many=K.gather([*K.door((l, 0, 0), 0.0), *K.windows((-l, -w), (l, -w), 1.6, .5, .5, 2.2, 1.0, "round")]))


HUT = Thing("deck_house", "Deck house", _hut, where="edge", pair=True, most=3, likes=.98, ships=(40, 400), weight=.6, size=lambda v: (v.long + .2, v.wide + .2, 2.7), mass=lambda v: .25 * v.long * v.wide, fields=(X, Number("long", "Length", 2, 14, .1, "m", True, G), Number("wide", "Breadth", 1.5, 8, .1, "m", True, G)),
            auto={"long": lambda f: float(np.clip(.03 * f["length"], 2.6, 6)), "wide": lambda f: float(np.clip(.08 * f["beam"], 1.6, 3.4))})
MODULES = (TOWER, LEGS, RAMP, QUARTER, WINDLASS, MOORING, FOREMAST, FREEFALL, GANGWAY, HUT)
