"""Legs to stand on the sea bed (task 0890e1): round tubes with rows of holes for the pins, or lattice with a rack on each chord; at the deck's edge the tall jacking house each one
goes through. Afloat they stand far up over the ship; ``leg`` slides down."""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K, steel_house as S
from ..cabin import ccw
from ...vehicles.kit import part
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing

E = np.array
G = "On deck"
SPUD = 2.0                                                              # m, how high the foot is that goes into her bottom


def _r(v) -> float:
    return v.across / 2


def _half(v) -> tuple:
    """Half the jacking house: along her, across her."""
    return _r(v) + 3.1, _r(v) + 1.9


def _foot(v) -> float:
    """The foot's radius."""
    return min(_r(v) * 1.32, _half(v)[1] - .5)


def _down(v) -> float:
    return v.tall + v.draught + .35                                     # from the deck to under her bottom


def _ends(v) -> tuple:
    return -_down(v), v.long - _down(v)


# ------------------------------------------------------------------------------------------------- the leg
BANDS = ("red", "white", "red", "white", "red", "white")


def _tube(v, parts):
    r, (z0, z1) = _r(v), _ends(v)
    n = v.pick(44, 18, 10)
    t = max(.6, .012 * v.long)
    if K.light():
        parts += [F.cyl("LEG", "leg", (0, 0, z0), (0, 0, z1 - 6 * t), r, n), F.cyl("LEG HEAD", "white", (0, 0, z1 - 6 * t), (0, 0, z1), r, n)]
        return
    M = m3.Manifold.cylinder(z1 - z0, r, r, n)
    step = 2.0 if v.close else 4.0
    zs = np.arange(2.6, z1 - z0 - .8, step)
    if v.close:                                                         # the holes go right through: one sees the sky in them
        M = M - m3.Manifold.cylinder(z1 - z0 - .4, r - .14, r - .14, n).translate([0, 0, -.1])
        bar = m3.Manifold.cylinder(2 * r + 1, .30, .30, 10)
        bars = [bar.translate([0, 0, -r - .5]).rotate([90, 0, 0]).translate([0, 0, z]) for z in zs] + [bar.translate([0, 0, -r - .5]).rotate([0, 90, 0]).translate([0, 0, z + step / 2]) for z in zs[:-1]]
        M = M - m3.Manifold.batch_boolean(bars, m3.OpType.Add)
    M = M.translate([0, 0, z0])
    for k, tone in enumerate(BANDS):
        hi, M = M.split_by_plane([0, 0, 1], z1 - (k + 1) * t)
        V, T = K.arrays(hi)
        parts.append(part("LEG HEAD", tone, V, T, 30))
    V, T = K.arrays(M)
    parts.append(part("LEG", "leg", V, T, 30))
    if not v.close:
        for z in zs:
            parts += [F.cyl("LEG HOLE", "dark", (s * (r - .02), 0, z0 + z), (s * (r + .015), 0, z0 + z), .30, 6) for s in (-1, 1)] + [F.cyl("LEG HOLE", "dark", (0, s * (r - .02), z0 + z + 2), (0, s * (r + .015), z0 + z + 2), .30, 6) for s in (-1, 1)]
        return
    for m in range(10, int(v.long) - 6, 10):                            # how much of it is below her: metres from its foot
        for a in (.79, 2.36, 3.93, 5.5):
            place = lambda s, q, a=a, m=m: (E([r * math.cos(a + s / r), r * math.sin(a + s / r), z0 + m + q]), E([math.cos(a + s / r), math.sin(a + s / r), 0]))           # noqa: E731
            parts += F.letters(str(m), .85, place, mat="white", name="LEG FIGURES")
            q = np.linspace(-.6, .6, 5)
            parts.append(K.tube("LEG FIGURES", "white", [place(s, -.75)[0] + place(s, 0)[1] * .02 for s in q], .05, 4))


def _lattice(v, parts):
    r, (z0, z1) = _r(v), _ends(v)
    c = [E([r * math.cos(a), r * math.sin(a), 0]) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    q = .055 * v.across + .06
    n, e = v.pick(12, 7, 5), v.pick(6, 4, 3)
    head = max(3.6, .06 * v.long)
    for p in c:
        parts += [K.tube("LEG", "leg", [p + [0, 0, z0], p + [0, 0, z1 - head]], q, n), K.tube("LEG HEAD", "red", [p + [0, 0, z1 - head], p + [0, 0, z1]], q, n)]
    m = max(2, round((z1 - z0) / (.92 * v.across))) if not K.light() else max(2, round((z1 - z0) / (3.2 * v.across)))
    z = np.linspace(z0 + .6, z1 - .3, m + 1)
    for a, b in zip(z, z[1:]):
        tone = ("leg", "LEG BRACE") if b < z1 - head + .5 else ("white", "LEG HEAD")
        for i in range(3):
            p, o = c[i], c[(i + 1) % 3]
            parts += [K.tube(tone[1], tone[0], [p + [0, 0, a], o + [0, 0, b]], .55 * q, e), K.tube(tone[1], tone[0], [o + [0, 0, a], p + [0, 0, b]], .55 * q, e), K.tube(tone[1], tone[0], [p + [0, 0, b], o + [0, 0, b]], .5 * q, e)]
    if K.light():
        return
    for p in c:                                                         # a rack on both sides of each chord
        u = p / np.linalg.norm(p)
        s = E([-u[1], u[0], 0])
        pitch = .55
        k = int((z1 - z0 - head) / pitch) if v.close else 0
        w0, w1 = q + .06, q + .30
        for g in (-1, 1):
            if k:
                P = [(w0 - .1, z0)] + [(w, z0 + (i + f) * pitch) for i in range(k) for w, f in ((w1 - .13, .02), (w1, .28), (w1, .55), (w1 - .13, .82))] + [(w0 - .1, z0 + k * pitch)]
            else:
                P = [(w0 - .1, z0), (w1 - .05, z0), (w1 - .05, z1 - head), (w0 - .1, z1 - head)]
            V, T = K.arrays(m3.CrossSection([ccw(P)]).extrude(.18))
            A = np.stack([s * g, [0, 0, 1.0], np.cross(s * g, [0, 0, 1.0])], 1)
            parts.append(F.outward(part("LEG RACK", "winch", V @ A.T + p - A[:, 2] * .09, T, 20)))


def _leg_foot(v, parts):
    """A box with a point under it, in its well when she sails."""
    R, z0 = _foot(v), _ends(v)[0]
    n = 8
    prof = [(0, z0 - .25), (.16 * R, z0 - .22), (.95 * R, z0 + .30), (R, z0 + .55), (R, z0 + SPUD - .5), (_r(v) * 1.02, z0 + SPUD), (0, z0 + SPUD)]
    parts.append(F.outward(F.revolve("LEG FOOT", "leg", prof, n, "z", 20)))


def _top(v, parts, lamps):
    """The lid: a rail, a red lamp, a light davit."""
    r, z = _r(v), _ends(v)[1]
    if v.kind == "round":
        parts.append(PL.cyl("LEG LID", "red", (0, 0, z), (0, 0, z + .10), r + .06, v.pick(44, 18, 10)))
        if not K.light():
            a = np.linspace(0, 2 * math.pi, 13)
            parts += O.railing([((r - .15) * math.cos(q), (r - .15) * math.sin(q), z + .1) for q in a], 1.05, 1.6)
            parts += [PL.tube("LEG DAVIT", "yellow", [(.3 * r, 0, z + .1), (.3 * r, 0, z + 1.9), (r + .7, 0, z + 2.2)], .07, 8)]
    else:
        parts += [K.plate("LEG LID", "winch", [(.8 * r * math.cos(a), .8 * r * math.sin(a)) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)], z - .1, z)]
    parts.append(PL.tube("LAMP POLE", "white", [(-.3 * r, 0, z), (-.3 * r, 0, z + 1.6)], .05, 6))
    lamps.append(F.nav(parts, "leg.top", "round_red", (-.3 * r, 0, z + 1.8), d=.3, h=.36))


# ------------------------------------------------------------------------------------------------- its house
def _house(v, parts, many, lamps):
    """Plates in her colour outboard and at the ends, white inboard; doors, louvres, a control room with panes, pipes, a rail on top, and there the frame that grips the leg."""
    a, b, h, r = *_half(v), v.jack, _r(v)
    P = [(-a, -b), (a, -b), (a, b), (-a, b)]                              # +y = outboard
    W = S.Walls(P, 0, h, r=.12, mat="casing" if v.tone == "hull" else "upper" if v.tone == "white" else "crane", back=.8)
    if not K.light():
        L = 2 * a
        W.door(0, .16 * L, .04, .5)
        W.door(1, b * .6, .04, .4)
        W.door(3, b * 1.4, .04, .4)
        for s, z in ((.40, .9), (.60, .9)):
            W.louvre(0, s * L, z, 1.5, 1.6)
        for i in range(3):                                               # who lowers the legs looks out over the deck here
            W.window(0, .52 * L + i * 1.05, .62 * h, .92, 1.15, .06)
        W.window(1, .55 * b, .62 * h, .9, 1.15, .06)
        W.window(3, 1.45 * b, .62 * h, .9, 1.15, .06)
        W.louvre(2, .5 * L, .70 * h, 2.0, 1.0)
        for i, s in ((0, .12), (0, .27)):
            W.window(i, s * L, .62 * h, .5, .6)
    parts += W.parts()
    many += W.many
    parts += S.deck_plate([(-a - .12, -b - .12), (a + .12, -b - .12), (a + .12, b + .06), (-a - .12, b + .06)], h + .05, .30)
    if K.light():
        return
    many += K.guard([(-a, -b, h + .05), (a, -b, h + .05), (a, b, h + .05), (-a, b, h + .05), (-a, -b, h + .05)])
    # its plates' stiffeners at the ends, white panels inboard
    if v.tone == "hull":
        parts += [PL.slab("JACK PANEL", "upper", -a + .06, a - .06, -b - .02, -b + .01, 2.75, .56 * h - .1, .005), PL.slab("JACK PANEL", "upper", -a + .06, a - .06, -b - .02, -b + .01, .74 * h, h - .15, .005)]
    parts += [PL.slab("JACK RIB", "casing" if v.tone == "hull" else "upper", s * a - .02 if s > 0 else -a - .14, a + .14 if s > 0 else -a + .02, y - .05, y + .05, 2.7, h - .3, .01) for s in (-1, 1) for y in np.linspace(-.72 * b, .72 * b, 4)]
    # the way up: ladders with a landing, pipes, a hose bundle that follows the leg
    many += [("hoop", {}, [(-.62 * a, -b - .02, 3 * i + .1, -math.pi / 2) for i in range(int(h / 3))])]
    parts += S.pipes([(.80 * a, -b - .12, .1), (.80 * a, -b - .12, h - .2)], .07, 3, .20, "upper", (1, 0, 0)) + S.cabinet((.62 * a, -b, .8), (.8, .3, 1.2), -90, "white") + S.cabinet((-.86 * a, -b, .8), (.7, .3, .9), -90, "red")
    parts += [PL.slab("CONTROL SILL", "gear", .0, a - .3, -b - .75, -b, .62 * h - .95, .62 * h - .88, 0)] + O.railing([(.05, -b - .02, .62 * h - .88), (.05, -b - .70, .62 * h - .88), (a - .35, -b - .70, .62 * h - .88), (a - .35, -b - .02, .62 * h - .88)])
    # on top: the ring that grips it, its pin cylinders (round), or the gear cases on the racks (lattice)
    z = h + .06
    if v.kind == "round":
        q = np.linspace(0, 2 * math.pi, 8, endpoint=False) + math.pi / 8
        parts.append(K.plate("LEG GUIDE", "crane", [((r + 1.15) * math.cos(t), (r + 1.15) * math.sin(t)) for t in q], z, z + .9))
        for k in range(4):
            t = k * math.pi / 2
            d = E([math.cos(t), math.sin(t), 0])
            parts += [PL.cyl("LEG PIN CYLINDER", "gear", d * (r + .5) + [0, 0, z + 1.25], d * min(r + 1.7, a - .3 if k % 2 == 0 else b - .2) + [0, 0, z + 1.25], .30, 16), PL.slab("LEG PIN BED", "crane", *sorted((d[0] * (r + .4) - .4 * abs(d[1]), d[0] * (r + 1.2) + .4 * abs(d[1]))), *sorted((d[1] * (r + .4) - .4 * abs(d[0]), d[1] * (r + 1.2) + .4 * abs(d[0]))), z + .9, z + 1.05, .02)]
        for sx in (-1, 1):
            for sy in (-1, 1):
                p = E([sx * (r + .55), sy * (r + .10), z])
                parts += [PL.cyl("LEG JACK", "gear", p, p + [0, 0, 1.6], .26, 16), PL.cyl("LEG JACK ROD", "chrome", p + [0, 0, 1.6], p + [0, 0, 2.3], .15, 14)]
    else:
        for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6):
            d = E([math.cos(t), math.sin(t), 0])
            s = E([-d[1], d[0], 0])
            for g in (-1, 1):
                for i in range(3):
                    p = d * r + s * g * 1.05 + E([0, 0, z + .5 + .95 * i])
                    parts += [PL.cyl("LEG GEAR", "crane", p - d * .45, p + d * .45, .42, 16), PL.cyl("LEG MOTOR", "gear", p + d * .45, p + d * 1.05, .20, 12)]
                P = d * r + s * g * 1.05
                parts.append(F.turned([PL.slab("LEG GEAR FRAME", "crane", -.5, .5, -.12, .12, 0, 3.2, .02)], z=math.degrees(t), t=(P[0], P[1], z))[0])
    parts += F.vent((.75 * a, -.7 * b, z), .9, .15, 180) + F.vent((.75 * a, -.45 * b, z), .9, .15, 180) + [PL.rbox("JACK PUMP", "white", (1.5, .9, 1.1), (-.72 * a, .62 * b, z + .55), .05, 1), PL.rbox("JACK PUMP", "box", (1.1, .8, .9), (-.70 * a, -.60 * b, z + .45), .05, 1)]
    parts.append(PL.tube("LAMP POST", "yellow", [(-a + .3, -b + .3, z), (-a + .3, -b + .3, z + 3.2)], .07, 8))
    lamps += [F.flood(parts, "flood.leg", (-a + .3, -b + .15, z + 3.2), (-.2, -.8, -.7), .5, .38), F.flood(parts, "flood.leg.2", (a - .3, -b - .05, .84 * h), (.3, -.7, -.8), .4, .3)]
    parts += F.lifebuoy((.92 * a, -b, 1.35), (0, -1, 0)) + [PL.slab("DOOR LAMP", "white", .16 * 2 * a - a - .2, .16 * 2 * a - a + .2, -b - .14, -b, 2.52, 2.64, 0)]


def _leg(v):
    parts, many, lamps = [], [], []
    (_tube if v.kind == "round" else _lattice)(v, parts)
    _leg_foot(v, parts)
    _top(v, parts, lamps)
    for p in parts:
        p.node = "leg"
    n = len(parts)
    _house(v, parts, many, lamps)
    z0, z1 = _ends(v)
    return PL.trimmed(Model([*O.merged(parts[:n]), *O.merged(parts[n:])], lamps=lamps, moves={"leg": Move((0, 0, 0), (0, 0, 1), "slide", -(z1 - v.jack - 3), 0.0, title="Leg")}, many=K.gather(many)))


def _spots(v, room):
    """The hindmost pair a good way from the stern, the foremost close to the house."""
    x0, x1, edge = room
    a, b = _half(v)
    n = int(v.count) // 2
    lo, hi = x0 + max(a + .5, v.aft * (x1 - x0)), x1 - a - .7
    if hi - lo < (n - 1) * (2 * a + 1):
        lo = max(x0 + a + .3, hi - (n - 1) * (2 * a + 1))
    return tuple((x, s * (edge(x - a, x + a) - b - .08), (1, s)) for x in np.linspace(lo, hi, n) for s in (1, -1))


def _rooms(v):
    a, b = _half(v)
    r, R, (z0, z1), h = _r(v), _foot(v) + .1, _ends(v), v.jack
    g = min(r + 1.3, b)
    e = r * 1.04 + .1
    return ((-a - .2, a + .2, -b - .85, b + .1, 0, h + .05), (-a - .2, a + .2, -b - .2, b + .1, h, h + 3.7), (-g, g, -g, g, h, h + 3.9), (-e, e, -e, e, h, z1 + 2.3), (-R, R, -R, R, z0 - .4, z0 + SPUD + .1), (-e, e, -e, e, z0, 0))


def _holes(v):
    r, R, z = _r(v) * 1.04 + .12, _foot(v) + .22, _ends(v)[0]
    return (-r, r, -r, r, z - 2, 1.0), (-R, R, -R, R, z - 2, z + SPUD + .25)


LEGS = Thing("work_legs", "Legs with jacking houses", _leg, normal=2.6, where="through", ships=(70, 190), weight=0, asks=("tall", "draught"), spots=_spots, size=lambda v: (2 * _half(v)[0] + .3, 2 * _half(v)[1] + .4, v.jack), far="casing", rooms=_rooms, holes=_holes, gives=("leg",),
             holds=lambda v: (_r(v) * 1.04 + .1, *_half(v), v.jack + .06), mass=lambda v: .034 * v.across ** 2 * v.long * (1.0 if v.kind == "round" else .55) + .16 * 4 * _half(v)[0] * _half(v)[1] * v.jack * .5, high=lambda v: .5 * (v.long / 2 - _down(v)) + .25 * v.jack,
             fields=(Field("count", "How many", (Option("4", "4 legs"), Option("6", "6 legs", .4)), True, G), Field("kind", "Legs", (Option("round", "Round tubes with holes"), Option("lattice", "Lattice with racks", .6)), True, G),
                     Field("tone", "Jacking houses", (Option("hull", "In her side's colour"), Option("white", "White", .5), Option("crane", "In the cranes' colour", .15)), True, G),
                     Number("long", "Length of a leg", 25, 180, 1, "m", True, G), Number("across", "Breadth of a leg", 1.5, 14, .1, "m", True, G), Number("jack", "Jacking house, height", 3, 18, .1, "m", True, G), Number("aft", "First pair, share of the free deck from the stern", 0, .6, .01, "", True, G)),
             auto={"long": lambda f: float(np.clip(.60 * f["length"], 40, 130)), "across": lambda f: float(np.clip(.102 * f["beam"], 2.2, 9)), "jack": lambda f: float(np.clip(.072 * f["length"], 5, 13)), "aft": lambda f: .32})
MODULE = LEGS
