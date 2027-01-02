"""What stands on a heavy transport ship (task 0890b): the loose towers aft that keep her upright while her deck is under water, the winches and the
mast on her foredeck, the mast on her bridge."""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import join, part, rounded
from ..cabin import ccw
from ..model import Model
from ..ship_frame import Field, Number, Option, Thing, Unit
from .deck_things import X

E = np.array
G = "On deck"


def _casing(v):
    """A tower: plates over frames that show, a white head, its draught in metres up the side, a door, a ladder, a railed top with its winch and vents."""
    l, w, h = v.long / 2, v.wide / 2, v.high
    foot, head = .9, h - 2.3
    parts, many, lamps = [], [], []
    P = [(-l, -w), (l, -w), (l, w), (-l, w)]
    W = S.Walls(P, foot, head, r=.3, mat="casing", back=.6)
    H = S.Walls(P, head, h, r=.3, mat="upper", back=.6)
    B = S.Walls(P, 0, foot + .02, r=.3, mat="casing")
    if not K.light():
        W.door(2, 2 * l * .74, foot + .25, .55)
        W.louvre(0, 2 * l * .3, foot + 9.0, 1.3, .9)
        W.louvre(0, 2 * l * .30, foot + 2.0, 1.5, 1.1)
        W.louvre(2, 2 * l * .22, foot + 6.0, 1.2, .9)
        for i, s in ((0, .30), (2, .74), (1, .72)):                     # small panes up its stairs
            for z in np.arange(foot + 5.2, head - 2.6, 5.1):
                if i != 0 or abs(z - foot - 9.4) > 1.8:
                    W.window(i, s * W.edge(i)[3], z + 1.0, .42, .62)
        H.louvre(1, w, head + .7, 1.5, .9)
    for q in (B, W, H):
        parts += q.parts()
        many += q.many
    base = m3.CrossSection([ccw(S.offset(P, .30))]) - m3.CrossSection([ccw(S.offset(P, -.4))])
    V, T = K.arrays(base.extrude(.10))
    parts.append(part("TOWER FOOT", "steel", V, T, 30))
    if K.light():
        parts += [PL.slab("TOWER TOP", "deck", -l, l, -w, w, h, h + .05, 0)]
        return Model(parts, lamps=[F.nav(parts, "top", "round_white", (0, 0, h + 1.6), d=.2, h=.25)])
    # clamps that hold it to the deck
    for x in np.linspace(-l + .8, l - .8, max(2, round(l * 2 / 2.4))):
        parts += F.both([join([PL.slab("CLAMP", "gear", x - .06, x + .06, w - .02, w + .55, 0, .75, .01), PL.slab("CLAMP", "gear", x - .3, x + .3, w + .15, w + .62, 0, .09, .01)])])
    for y in np.linspace(-w + .8, w - .8, max(2, round(w * 2 / 2.4))):
        parts += [join([PL.slab("CLAMP", "gear", *sorted((s * (l - .02), s * (l + .55))), y - .06, y + .06, 0, .75, .01), PL.slab("CLAMP", "gear", *sorted((s * (l + .15), s * (l + .62))), y - .3, y + .3, 0, .09, .01)]) for s in (-1, 1)]
    # stringers all round and the seams between plates
    for z in np.arange(foot + 2.55, head - .5, 2.55):
        c = m3.CrossSection([ccw(S.offset(P, .055))]) - m3.CrossSection([ccw(S.offset(P, -.02))])
        V, T = K.arrays(c.extrude(.10).translate([0, 0, z]))
        parts.append(part("STRINGER", "casing", V, T, 30))
    for z, d in ((head - .06, .10), (h - .12, .12)):
        c = m3.CrossSection([ccw(S.offset(P, d))]) - m3.CrossSection([ccw(S.offset(P, -.02))])
        V, T = K.arrays(c.extrude(.14).translate([0, 0, z]))
        parts.append(part("COAMING", "upper", V, T, 30))
    # ladder, a lift rail for pumps, pipes
    many += [("hoop", {}, [(l + .0, -.55 * w, foot + .2 + 3 * i, 0.0) for i in range(int((h - foot) / 3))] + [(-l, .5 * w, foot + .2 + 3 * i, math.pi) for i in range(int((h - foot) / 3))])]
    for s, y in ((1, -.55 * w), (-1, .5 * w)):
        for z in np.arange(3.6, h - .4, 1.0):
            a = np.linspace(-math.pi / 2, math.pi / 2, 7)
            parts.append(PL.tube("LADDER CAGE", "rail", [(s * (l + .12 + .62 * math.cos(t)), y + .36 * math.sin(t), z) for t in a], .02, 4))
        parts += [PL.tube("LADDER CAGE", "rail", [(s * (l + .12 + .62 * math.cos(t)), y + .36 * math.sin(t), z) for z in (3.6, h - .5)], .014, 4) for t in (-.9, 0, .9)]
    parts += _climbing(l, w, h, foot, head, many)
    parts += S.pipes([(-l - .12, -w + .7, .1), (-l - .12, -w + .7, h - .4)], .09, 2, .30, "casing") + S.pipes([(-l + 1.0, -w - .12, .1), (-l + 1.0, -w - .12, h - .4)], .07, 2, .26, "casing", (1, 0, 0))
    # figures: a number every metre, painted from the deck up
    for s in (-1, 1):
        for m in range(1, int(h - 1)):
            z = foot + m
            if z > head - .5:
                break
            put = lambda q, t, z=z, s=s: ((-s * q + l * .45, s * (w + .004), z + t), (0, s, 0))                  # noqa: E731
            parts += F.letters(str(int(round(v.depth)) + m), .42, put, name="DRAUGHT MARKS")
            xm = l * .45 - s * .62
            parts.append(part("DRAUGHT MARKS", "mark", np.array([(xm - s * q, s * (w + .005), z + t) for q, t in ((-.16, -.04), (.16, -.04), (.16, .04), (-.16, .04))]), np.array([(0, 1, 2), (0, 2, 3)]), 30))
    for s in (-1, 1):
        parts += F.letters({"none": "", "number": str(int(v.number))}.get(v.sign, ""), 1.15, lambda q, t, s=s: ((-s * q - l * .35, s * (w + .004), head + .55 + t), (0, s, 0)), "black", "TOWER NUMBER") if v.sign != "none" else []
    # the top
    parts += [PL.slab("TOWER TOP", "deck", -l + .06, l - .06, -w + .06, w - .06, h - .02, h + .02, 0)]
    many += K.guard([(-l + .1, -w + .1, h), (l - .1, -w + .1, h), (l - .1, w - .1, h), (-l + .1, w - .1, h), (-l + .1, -w + .1, h)])
    parts += F.winch((-l + 1.6, -w + 1.6, h), 90, 1.9) + F.winch((l - 1.7, w - 1.8, h), -90, 1.6)
    for x, y in ((l * .1, -w + .7), (l * .28, -w + .7), (-.2 * l, w - .8), (0, w - .8)):
        parts += F.vent((x, y, h), .9, .15, 90 if y < 0 else -90, "upper")
    parts += [PL.rbox("TOWER HATCH", "upper", (1.3, 1.3, .7), (.2 * l, .15 * w, h + .35), .05, 1), PL.rbox("TOWER HATCH LID", "gear", (1.4, 1.4, .08), (.2 * l, .15 * w, h + .74), .02, 1)] + S.cabinet((-l * .5, w - .55, h), (.9, .4, 1.2), -90, "white")
    parts += [PL.tube("LAMP POST", "crane", [(-l + .5, w - .5, h), (-l + .5, w - .5, h + 3.4)], .08, 10), PL.tube("LAMP POST", "crane", [(-l + .5, w - 1.0, h + 3.0), (-l + .5, w, h + 3.0)], .05, 8)]
    lamps += [F.nav(parts, "top", "round_white", (-l + .5, w - .5, h + 3.6), d=.2, h=.25), F.flood(parts, "flood.deck", (l * .6, 0, h + .9), (.8, 0, -.7), .5, .4)]
    parts.append(PL.tube("LAMP POST", "crane", [(l * .55, 0, h), (l * .55, 0, h + .9)], .05, 6))
    return PL.trimmed(Model(S._joined(parts), lamps=lamps, many=K.gather(many)))


def _climbing(l, w, h, foot, head, many) -> list:
    """What one climbs up a tower by and works at: a landing where the long ladder breaks, a step and a lamp at the door, valves at the pipes' feet, ribs, lamps, a fire point."""
    out = []
    z = foot + 5.1 * round((.52 * (head - foot)) / 5.1) + .1            # half way: a landing round the ladder on the end that looks at the cargo
    if head - foot > 9:
        y0, y1 = -.55 * w - .95, -.55 * w + 1.35
        out += S.deck_plate([(l, y0), (l + .72, y0), (l + .72, y1), (l, y1)], z, .10)
        many += K.guard([(l + .05, y0 + .05, z), (l + .67, y0 + .05, z), (l + .67, y1 - .05, z), (l + .05, y1 - .05, z)])
        for y in (y0 + .1, y1 - .1):
            V, T = K.arrays(m3.CrossSection([ccw([(l, z - .10), (l + .66, z - .10), (l + .66, z - .18), (l, z - .95)])]).extrude(.05).rotate([90, 0, 0]).translate([0, y + .025, 0]))
            out.append(part("LANDING BRACKET", "casing", V, T, 20))
    # stiffeners from the deck to the head, between the seams; not where something else is
    from ..steel_house import pick
    for x in np.arange(-l + .85, l - .5, .85):
        for s in (-1, 1):
            if pick(int(x * 10), s, 4) < .42 and abs(x - l * .45) > 1.0 and not (s > 0 and (abs(x - l * .48) < 1.2 or abs(x + l * .56) < 1.0)) and not (s < 0 and (abs(x + l * .4) < 1.1 or abs(x - l * .32) < 1.1 or abs(x + l - 1.0) < .5)):
                out.append(PL.slab("TOWER RIB", "casing", x - .025, x + .025, *sorted((s * (w - .01), s * (w + .075))), foot + .1, foot + 2.5 + 2.55 * int(3 * pick(int(x * 10), s, 6)), 0))
    # the door's step, lamp and rail, a fire point beside it, a sign
    xd = -l + 2 * l * .26
    out += [PL.slab("DOOR STEP", "gear", xd - .8, xd + .8, w, w + .72, foot + .08, foot + .16, .01), PL.slab("DOOR STEP", "gear", xd + .82, xd + 1.2, w + .1, w + .70, .40, .47, .01), PL.slab("DOOR LAMP", "white", xd - .22, xd + .22, w - .01, w + .16, foot + 2.75, foot + 2.90, .02), PL.slab("DOOR HOOD", "casing", xd - .95, xd + .95, w - .01, w + .55, foot + 3.05, foot + 3.11, .01)]
    out += [PL.tube("DOOR RAIL", "rail", [(xd + q, w + .68, foot + .16), (xd + q, w + .68, foot + 1.2), (xd + q, w + .02, foot + 1.2)], .02, 6) for q in (-.76, .76)]
    out += S.cabinet((xd + 1.55, w, foot + 1.0), (.62, .24, .78), 90) + F.lifebuoy((xd - 1.55, w, foot + 1.25), (0, 1, 0))
    for y in (-w + .7, -w + 1.0):                                       # valves with their wheels at the feet of the pipes
        out += [PL.cyl("VALVE", "gear", (-l - .12, y, .95), (-l - .12, y, 1.30), .15, 12), PL.cyl("VALVE", "red", (-l - .42, y, 1.12), (-l - .39, y, 1.12), .15, 14), PL.cyl("VALVE", "steel", (-l - .40, y, 1.12), (-l - .12, y, 1.12), .022, 6)]
    for s in (-1, 1):                                                  # flood lamps on arms, high up, down along the deck
        for x in (-.5 * l, .62 * l):
            out += [PL.tube("LAMP ARM", "upper", [(x, s * (w - .02), h - .9), (x, s * (w + .62), h - .62)], .035, 6), PL.rbox("DECK LAMP", "gear", (.42, .20, .30), (x, s * (w + .66), h - .74), .03, 1), PL.slab("DECK LAMP", "white", x - .17, x + .17, *sorted((s * (w + .755), s * (w + .77))), h - .86, h - .62, 0)]
    out += [PL.slab("STAGE EYE", "upper", x - .02, x + .02, *sorted((s * w, s * (w + .12))), head + .15, head + .30, 0) for s in (-1, 1) for x in np.arange(-l + .9, l - .6, 1.6)]
    return out


def _casing_kind(i, label, likes, scale):
    return Thing(i, label, _casing, version=2, normal=2.95, where="edge", pair=True, asks=("depth",), most=2, likes=likes, ships=(130, 300), weight=0, size=lambda v: (v.long + 1.3, v.wide + 1.5, v.high + 3.9), mass=lambda v: .12 * v.long * v.wide * v.high, high=lambda v: .45 * v.high, far="casing",
                 fields=(X, Number("long", "Length", 5, 16, .1, "m", True, G), Number("wide", "Breadth", 4, 9, .1, "m", True, G), Number("high", "Height", 8, 32, .1, "m", True, G), Field("sign", "Number on its head", (Option("none", "None"), Option("number", "Its number")), True, G), Number("number", "Its number", 1, 9, 1, "", True, G)),
                 auto={"long": lambda f: float(np.clip(.0442 * f["length"], 6.5, 14)) * scale, "wide": lambda f: float(np.clip(.0281 * f["length"], 5.6, 7)), "high": lambda f: float(np.clip(4.5 + .0617 * f["length"], 12, 27)), "number": lambda f: 1 if scale == 1.0 and i == "casing" else 2})


TOWER = _casing_kind("casing", "Side towers", .02, 1.0)
FORE = _casing_kind("casing_fore", "Side towers forward", .74, 1.0)


# --------------------------------------------------------------------------------------------- the foredeck
def drum_winch(at, k=1.0, drums=2, wild=0, turn=0.0, reels=None) -> list:
    """A mooring winch: a frame, drums with their rope, gear case, motor; ``wild`` = a wheel for the anchor chain at its end. Along y."""
    out, y = [], 0.0
    n = 10 if K.light() else 28
    gone = []
    for d in range(drums):
        L = 1.5 * k
        a, b = y, y + L
        if reels is not None:                                          # (a drum with its rope is a shape of its own, the same everywhere)
            reels.append((at[0], at[1] + (a + b) / 2, at[2] + 1.0 * k))
        else:
            out += [PL.cyl("WINCH ROPE", "rope", (0, a, 1.0 * k), (0, b, 1.0 * k), (.52 - .08 * (d % 2)) * k, n), *[PL.cyl("WINCH FLANGE", "winch", (0, q - .04 * k, 1.0 * k), (0, q + .04 * k, 1.0 * k), .80 * k, n) for q in (a, b, a + .3 * L)]]
        gone.append(b + .15 * k)
        y = b + .35 * k
    out.append(PL.rbox("WINCH GEAR", "winch", (1.25 * k, .5 * k, 1.35 * k), (.05 * k, y + .25 * k, .85 * k), .12 * k, 2))
    out += [PL.cyl("WINCH MOTOR", "winch", (.35 * k, y + .5 * k, 1.1 * k), (.35 * k, y + 1.2 * k, 1.1 * k), .30 * k, n), PL.cyl("WINCH MOTOR", "winch", (.35 * k, y + 1.2 * k, 1.1 * k), (.35 * k, y + 1.32 * k, 1.1 * k), .24 * k, n)]
    if wild:
        a = -.75 * k
        out += [PL.cyl("CHAIN WHEEL", "rusty", (0, a - .22 * k, 1.0 * k), (0, a + .22 * k, 1.0 * k), .62 * k, 10 if not K.light() else 6), PL.cyl("CHAIN WHEEL", "winch", (0, a - .32 * k, 1.0 * k), (0, a - .22 * k, 1.0 * k), .78 * k, n), PL.cyl("CHAIN WHEEL", "winch", (0, a + .22 * k, 1.0 * k), (0, a + .32 * k, 1.0 * k), .92 * k, n)]
        gone.append(a - .45 * k)
    gone.append(-.15 * k)
    out.append(PL.cyl("WINCH SHAFT", "steel", (0, min(gone) - .1 * k, 1.0 * k), (0, y, 1.0 * k), .10 * k, 10))
    for q in gone:
        side = [(-.75 * k, 0), (.75 * k, 0), (.22 * k, 1.22 * k), (-.22 * k, 1.22 * k)]
        out.append(K.side("WINCH FRAME", "winch", side, q - .05 * k, q + .05 * k))
    out.append(PL.slab("WINCH BED", "winch", -.9 * k, .9 * k, min(gone) - .1 * k, y + 1.3 * k, 0, .10 * k, .01))
    return F.turned(out, z=turn, t=at)


def chain(a, b, k=1.0, sag=0.0) -> list:
    """An anchor chain from a to b: links in turn upright and flat."""
    a, b = E(a, float), E(b, float)
    L = float(np.linalg.norm(b - a))
    if K.light():
        return [PL.tube("CHAIN", "rusty", [a, b], .10 * k, 4)]
    n = max(2, int(L / (.36 * k)))
    d = (b - a) / L
    s = np.cross([0, 0, 1.0], d)
    s /= np.linalg.norm(s)
    u = np.cross(d, s)
    out = []
    for i in range(n):
        c = a + d * (i + .5) / n * L - E([0, 0, sag * math.sin(math.pi * (i + .5) / n)])
        w = s if i % 2 else u
        q = np.linspace(0, 2 * math.pi, 8, endpoint=False)
        out.append(PL.tube("CHAIN", "rusty", [c + d * .27 * k * math.cos(t) + w * .15 * k * math.sin(t) for t in q], .055 * k, 4, closed=True))
    return [join(out)]


def _laid(parts, k, deg=66.0):
    """An anchor as it is stowed: its flukes folded over along the shank."""
    a, o = math.radians(deg), np.array([0, .55 * k, -1.02 * k])
    R = np.array([[1.0, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    return [p.moved(R, o - R @ o) if "FLUKE" in p.name else p for p in parts]


def foremast(m, h, parts, many) -> list:
    """The mast on her foredeck at x = ``m``, ``h`` high -> its lamps."""
    # the foremast, with its ladder, its stay and a platform for the lamp
    r, lamps = .30, []
    parts += [PL.cyl("FOREMAST", "crane", (m, 0, 0), (m, 0, h), r, 8 if K.light() else 24, r2=.62 * r), PL.tube("MAST STAY", "crane", [(m - 2.2, 0, .1), (m, 0, .55 * h)], .13, 5 if K.light() else 12), PL.tube("MAST YARD", "crane", [(m, -1.6, .90 * h), (m, 1.6, .90 * h)], .07, 5 if K.light() else 10)]
    parts += [PL.slab("MAST SHELF", "crane", m - .1, m + 1.0, -.6, .6, .80 * h, .80 * h + .08, .01)]
    if not K.light():
        parts.append(PL.slab("BELL BRACKET", "crane", m + .15, m + r + .35, -.075, .075, 2.94, 3.02, .01))
        many += [("hoop", {}, [(m - r - .04, 0, .3 + 3 * i, math.pi) for i in range(int((.8 * h) / 3))])]
        parts += [PL.tube("MAST RAIL", "crane", [(m + .1, -.55, .8 * h), (m + .1, -.55, .8 * h + 1), (m + .95, -.55, .8 * h + 1), (m + .95, .55, .8 * h + 1), (m + .1, .55, .8 * h + 1), (m + .1, .55, .8 * h)], .025, 5), PL.cyl("BELL", "bronze", (m + r + .25, 0, 2.6), (m + r + .25, 0, 2.95), .20, 16, r2=.10)]
    lamps += [F.nav(parts, "masthead", "masthead", (m + .7, 0, .8 * h + .35), d=.24, h=.3), F.nav(parts, "anchor", "round_white", (m, 0, h + .2), d=.2, h=.25)]
    if not K.light():
        lamps += [F.flood(parts, f"flood.fore.{s}", (m + .1, s * 1.5, .90 * h - .2), (.6, s * .3, -.8), .4, .3) for s in (-1, 1)]
    return lamps


def _foredeck(v):
    """Both anchor winches, their chains, stoppers and pipes, mooring winches, bollards, the store's hatch and the foremast."""
    k, h = v.scale, v.high
    x1 = _fore_long(v) / 2
    parts, many = [], []
    for s in (1, -1):
        reels = [] if not K.light() else None
        g = drum_winch((-.4 * k, 1.5 * k, 0), k, 2, 1, reels=reels)
        many += [("rope_drum", {"size": round(k * 20) / 20}, [(x, s * y, z, .0) for x, y, z in reels or ()])] if reels else []
        parts += g if s > 0 else [p.mirrored() for p in g]
        yc = s * .75 * k
        parts += chain((.55 * k, yc, 1.30 * k), (3.1 * k, yc, .55 * k), k) + [PL.cyl("CHAIN PIPE", "band", (3.0 * k, yc, .60 * k), (3.72 * k, yc, .32 * k), .40 * k, 8 if K.light() else 24), PL.cyl("CHAIN PIPE INSIDE", "dark", (2.985 * k, yc, .61 * k), (3.05 * k, yc, .57 * k), .33 * k, 8 if K.light() else 20), PL.slab("CHAIN STOPPER", "crane", 1.75 * k, 2.35 * k, yc - .38 * k, yc + .38 * k, 0, .62 * k, .04), PL.cyl("CHAIN LOCKER PIPE", "band", (-.7 * k, yc, 0), (-.7 * k, yc, .45 * k), .30 * k, 8 if K.light() else 20)]
    if not K.light():
        many += [("bitts", {"high": 1.1}, [(x * k, s * y * k, 0, 0.0) for x, y in ((3.4, 3.4), (1.9, 6.0), (-2.6, 5.6)) for s in (-1, 1)])]
        parts += [PL.cyl("ROLLER POST", "band", (x * k, s * y * k, 0), (x * k, s * y * k, .7 * k), .16 * k, 16) for x, y in ((4.6, 2.0), (3.0, 5.0)) for s in (-1, 1)] + [PL.cyl("ROLLER", "steel", (x * k, s * y * k, .7 * k), (x * k, s * y * k, 1.15 * k), .24 * k, 18) for x, y in ((4.6, 2.0), (3.0, 5.0)) for s in (-1, 1)]
        parts += [PL.rbox("STORE HATCH", "band", (1.5 * k, 1.5 * k, .55 * k), (-2.7 * k, 1.6 * k, .28 * k), .05, 1), PL.rbox("STORE HATCH LID", "crane", (1.6 * k, 1.6 * k, .10), (-2.7 * k, 1.6 * k, .60 * k), .03, 1)]
        for s in (-1, 1):
            for x in (-3.0, -2.4):
                parts += F.vent((x * k, s * 3.4 * k, 0), 1.0, .16, 180, "band")
            parts += S.cabinet((.9 * k, s * 6.2 * k, 0), (.9, .35, 1.1), 180, "white") + [PL.slab("ROPE BOX", "band", (.2 + g) * k, (1.2 + g) * k, *sorted((s * 7.0 * k, s * 8.0 * k)), 0, .7 * k, .04) for g in (-1.6, 0)]
        # the spare anchor on its feet, a small davit, a stowed fender, stores in crates
        from .heavy_hull import anchor
        parts += [q.moved(t=(-3.1 * k, 7.6 * k, 1.72 * k), node="body") for q in _black(_laid(anchor(.95 * k), .95 * k))] + [PL.rbox("ANCHOR CRADLE", "winch", (.3, 3.2 * k, .5 * k), (-2.6 * k + g, 8.0 * k, .25 * k), .03, 1) for g in (-.7, .4)]
        for g in (-.35, .35):                                          # two posts and a clamp hold its shank up
            parts.append(PL.tube("ANCHOR STAND", "crane", [((-3.1 + 1.7 * g) * k, 6.1 * k, 0), ((-3.1 + .5 * g) * k, 6.1 * k, 1.95 * k)], .07 * k, 8))
        parts += [PL.rbox("ANCHOR CLAMP", "crane", (.62 * k, .30 * k, .12 * k), (-3.1 * k, 6.1 * k, z * k), .02, 1) for z in (1.55, 2.02)]
        parts += _odds(k, many)
        parts += [PL.tube("DAVIT", "winch", [(.2 * k, -5.9 * k, 0), (.2 * k, -5.9 * k, 2.3), (1.6, -5.4 * k, 3.6)], .10, 10), PL.cyl("DAVIT RAM", "chrome", (.3 * k, -5.8 * k, 1.2), (1.0, -5.65 * k, 2.8), .05, 8)]
        parts += [PL.rbox("CRATE", "timber", (1.1, .9, .7), (-3.4 * k, 4.9 * k, .35), .02, 1), PL.rbox("CRATE", "yellow", (.8, 1.1, .8), (-1.0 * k, -min(7.4 * k, 8.1 * k - .57), .4), .04, 1)]
        coil = [(math.cos(a) * r - 3.0 * k, math.sin(a) * r + -4.6 * k, .07 + .10 * i) for i in range(4) for r in (.55 * k,) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
        parts.append(PL.tube("ROPE COIL", "rope", coil, .055, 5))
    lamps = foremast(-3.0 * k, h, parts, many)
    return PL.trimmed(Model(S._joined(parts), lamps=lamps, many=K.gather(many)))


def _odds(k, many) -> list:
    """What makes a foredeck a place of work: rope laid out to the openings, reels, hoses, bottles, a walkway, pipes along the deck."""
    out = []
    for s in (-1, 1):                                                  # lines from the drums round the rollers
        for y0, x1, y1 in ((2.3, 4.6, 2.24), (4.1, 3.0, 5.24)):
            q = np.linspace(0, 1, 9)
            P = [((.1 + (x1 - .1) * t) * k, s * (y0 + (y1 - y0) * t) * k, (.92 - .30 * math.sin(math.pi * t) - .02 * t) * k) for t in q]
            out.append(PL.tube("MOORING LINE", "rope", P, .045, 6))
        x, y = -1.7 * k, s * 7.2 * k                                   # a hose on its reel
        out += [PL.cyl("HOSE REEL", "red", (x, y - .30, .62), (x, y - .27, .62), .52, 20), PL.cyl("HOSE REEL", "red", (x, y + .27, .62), (x, y + .30, .62), .52, 20), PL.cyl("HOSE", "rubber", (x, y - .26, .62), (x, y + .26, .62), .40, 20), PL.tube("HOSE REEL FOOT", "red", [(x - .4, y - .33, 0), (x, y - .33, .62), (x + .4, y - .33, 0)], .03, 6), PL.tube("HOSE REEL FOOT", "red", [(x - .4, y + .33, 0), (x, y + .33, .62), (x + .4, y + .33, 0)], .03, 6)]
        a = np.linspace(0, 6.28 * 2.6, 24)                             # line in bights on the planks
        out.append(PL.tube("ROPE BIGHT", "rope", [(1.0 * k + (.35 + .045 * t) * math.cos(t) * 1.5, s * (4.5 * k) + (.35 + .045 * t) * math.sin(t), .05 + .004 * t) for t in a], .045, 4))
        out += [PL.slab("TREAD", "gear", (-.9 + g) * k, (-.66 + g) * k, *sorted((s * .20 * k, s * .34 * k)), .06, .10, 0) for g in np.arange(0, 3.4, .30)]
        for j in range(2):                                             # pipes for deck water and hydraulics, on blocks
            out.append(PL.tube("DECK PIPE", ("red", "winch")[j], F.deck_run([(-3.7 * k, s * (.95 + .14 * j) * k, .16), (-1.55 * k, s * (.95 + .14 * j) * k, .16), (-1.55 * k, s * (5.4 + .14 * j) * k, .16), (-.7 * k, s * (5.4 + .14 * j) * k, .16)]), .045, 6))
        out += [PL.rbox("PIPE BLOCK", "gear", (.12, .42, .12), (-1.55 * k, s * y_ * k, .06), 0, 0) for y_ in (1.6, 2.9, 4.2)]
        out += [PL.cyl("BOTTLE", c, (-2.0 * k + .28 * i, s * 3.9 * k, .02), (-2.0 * k + .28 * i, s * 3.9 * k, 1.35), .11, 10, bevel=.04) for i, c in enumerate(("red", "winch", "red"))]
        out += [PL.rbox("VALVE STAND", "winch", (.55, .9, .95), (.95 * k, s * 5.7 * k, .48), .04, 1)] + [PL.tube("VALVE LEVER", "red", [(.95 * k + .1, s * 5.7 * k + g, .95), (.95 * k + .22, s * 5.7 * k + g, 1.28)], .018, 5) for g in (-.28, -.09, .09, .28)]
    many += [("rope_drum", {"size": .55}, [(-3.6 * k, s * 2.6 * k, .60, .0) for s in (-1, 1)])]
    out += [PL.slab("REEL STAND", "winch", -3.6 * k - .45, -3.6 * k + .45, s * 2.6 * k + g - .03, s * 2.6 * k + g + .03, 0, .62, .01) for s in (-1, 1) for g in (-.52, .52)]
    return out


def _rope_drum(v):
    """A drum full of mooring line, turn beside turn, between its flanges."""
    k = v.size
    n, turns = (28, 14) if v.close else (14, 6)
    half = .75 * k
    y = np.linspace(-half + .02 * k, half - .02 * k, 2 * turns + 1)
    prof = [(0, -half), *[((.50 + (.045 if i % 2 else 0) - (.10 if .30 < (i / (2 * turns)) % 1 < .34 else 0)) * k, float(q)) for i, q in enumerate(y)], (0, half)]
    out = [F.outward(F.revolve("ROPE", "rope", prof, n, "y", 50))]
    for q in (-half, half, -.20 * half):
        out += [PL.cyl("DRUM FLANGE", "winch", (0, q - .035 * k, 0), (0, q + .035 * k, 0), .80 * k, n)]
        if v.close and abs(q) == half:
            y_ = q + math.copysign(.05 * k, q)
            out += [PL.tube("DRUM RIB", "winch", [(.15 * k * math.cos(a), y_, .15 * k * math.sin(a)), (.76 * k * math.cos(a), y_, .76 * k * math.sin(a))], .03 * k, 4) for a in np.arange(6) * math.pi / 3]
    return PL.trimmed(Model(S._joined(out)))


def _black(parts):
    for p in parts:
        p.mat = "black"
    return parts


def _fore_long(v):
    return 9.4 * v.scale


FOREDECK = Thing("heavy_foredeck", "Anchor winches and foremast", _foredeck, normal=2.8, where="fore", ships=(60, 420), weight=0, size=lambda v: (_fore_long(v), 20 * v.scale, v.high + .5), mass=lambda v: 40 * v.scale ** 3, far="crane",
                 rooms=lambda v: ((-4.9 * v.scale, 5.0 * v.scale, -8.1 * v.scale, 8.1 * v.scale, 0, 1.95 * v.scale), (-4.7 * v.scale, -1.6 * v.scale, 4.0 * v.scale, 9.8 * v.scale, 0, 4.9 * v.scale), (-.1, 2.0, -6.1 * v.scale, -5.2 * v.scale, 0, 3.9), (-3.0 * v.scale - 2.4, -3.0 * v.scale + 1.3, -1.8, 1.8, 0, v.high + .5)),
                 fields=(Number("scale", "Size", .4, 1.6, .05, "", True, "Bow and stern"), Number("high", "Height of the mast", 5, 25, .1, "m", True, "Bow and stern")), auto={"scale": lambda f: float(np.clip((f["length"] / 217) ** .7, .42, 1.3)), "high": lambda f: float(np.clip(.055 * f["length"], 7, 15))})


# --------------------------------------------------------------------------------------------- the mast on the bridge
def _mast(v):
    """A yellow lattice leg and arms: radars one over the other, domes in their cages, aerials."""
    h, B = v.high, _reach(v)
    q = h / 13
    parts, lamps, moves = [], [], {}
    r = 5 if K.light() else 10
    legs = [(-1.0, -1.1), (-1.0, 1.1), (1.0, -1.1), (1.0, 1.1)]
    zt = .62 * h
    c = lambda x, y, z: E([x * (1 - .45 * z / zt) * q ** .5, y * (1 - .45 * z / zt) * q ** .5, z])              # noqa: E731
    parts += [PL.tube("MAST LEG", "crane", [c(x, y, 0), c(x, y, zt)], .13, r) for x, y in legs]
    n = max(3, int(zt / 1.7))
    if not K.light():
        for k in range(n):
            a, b = zt * k / n, zt * (k + 1) / n
            for (p, s) in ((legs[0], legs[1]), (legs[2], legs[3]), (legs[0], legs[2]), (legs[1], legs[3])):
                parts += [PL.tube("MAST BRACE", "crane", [c(*(p if k % 2 else s), a), c(*(s if k % 2 else p), b)], .05, 5), PL.tube("MAST BRACE", "crane", [c(*p, b), c(*s, b)], .05, 5)]
    for z, x, y in ((.36 * h, 2.4, 1.6), (.62 * h, 1.9, 1.9)):
        parts += [PL.slab("MAST PLATFORM", "crane", -1.1, x, -y, y, z, z + .08, .01), PL.slab("MAST PLATFORM EDGE", "crane", -1.12, x + .02, -y - .02, y + .02, z - .14, z, 0)]
        if not K.light():
            P = [(-1.05, -y + .05), (x - .05, -y + .05), (x - .05, y - .05), (-1.05, y - .05), (-1.05, -y + .05)]
            parts += [PL.tube("MAST RAIL", "crane", [(*p, z + g) for p in P], .025, 5) for g in (.55, 1.05)] + [PL.tube("MAST RAIL", "crane", [(*p, z), (*p, z + 1.05)], .025, 5) for p in P[:4]]
    for i, (z, l, x) in enumerate(((.36 * h, 3.6, 1.6), (.62 * h, 2.6, 1.2))):
        got, mv = F.radar((x, 0, z + .5), l, f"radar_{i + 1}")
        parts += got + [PL.cyl("RADAR POST", "crane", (x, 0, z), (x, 0, z + .5), .14, r)]
        moves.update(mv)
    parts += [PL.cyl("TOPMAST", "crane", (0, 0, zt), (0, 0, h), .16, r, r2=.09), PL.tube("MAST YARD", "crane", [(0, -min(2.6, B - .1), .80 * h), (0, min(2.6, B - .1), .80 * h)], .07, r), PL.tube("MAST YARD", "crane", [(0, -1.5, .91 * h), (0, 1.5, .91 * h)], .055, r)]
    for y, z, l in ((-min(2.5, B - .2), .80, 2.6), (min(2.5, B - .2), .80, 3.2), (-1.4, .91, 1.8), (1.4, .91, 1.5), (-1.6, .80, 1.2)):
        parts += F.whip((0, y, z * h + .05), l)
    parts += [PL.cyl("WIND VANE", "white", (0, .9, .91 * h), (0, .9, .91 * h + .35), .05, 6)]
    # two domes on their own frames either side
    for s, z, rr in ((1, 2.6, 1.05), (-1, 1.9, .80)) if B > 5 else ((1, 2.4, .85),):
        x, y = (-.6, s * 4.4) if B > 5 else (-2.15, 0.0)
        if not K.light():
            parts += [PL.tube("DOME FRAME", "crane", [(x + a * .7, y + b * .7, 0), (x + a * .45, y + b * .45, z)], .06, 6) for a in (-1, 1) for b in (-1, 1)] + [PL.tube("DOME FRAME", "crane", [(x + a * .7, y - .7, .2), (x + a * .45, y + .45, z - .1)], .04, 5) for a in (-1, 1)]
            parts.append(PL.slab("DOME SHELF", "crane", x - .9, x + .9, y - .9, y + .9, z - .06, z, .01))
        else:
            parts.append(PL.tube("DOME FRAME", "crane", [(x, y, 0), (x, y, z)], .3, 5))
        parts += F.dome((x, y, z), rr, 2.0 * rr)
    parts += F.horn((1.25, .8, .36 * h + .5))
    lamps += [F.nav(parts, "masthead", "masthead", (.35, 0, .93 * h), d=.24, h=.3), F.nav(parts, "anchor", "round_white", (0, 0, h + .15), d=.2, h=.25)]
    for i, (kind, n) in enumerate((("round_red", "ram.low"), ("round_white", "ram.mid"), ("round_red", "ram.high"))):
        lamps.append(F.nav(parts, n, kind, (-.25, 2.1, .62 * h + .5 + .9 * i), function="ram", d=.18, h=.22))
    parts.append(PL.tube("LAMP POLE", "crane", [(-.45, 2.1, .62 * h), (-.45, 2.1, .62 * h + 2.8)], .04, 5))
    return PL.trimmed(Model(S._joined(parts), lamps=lamps, moves=moves))


def _reach(v):
    """How far it reaches to each side: its domes stand beside it where the roof is broad, else one behind it."""
    return 5.6 if v.roof >= 11.0 else 2.75


MAST = Thing("heavy_mast", "Lattice mast with radars and domes", _mast, normal=1.8, where="top", likes=.55, ships=(100, 320), weight=0, asks=("roof",), size=lambda v: (6.0, 1.96 * _reach(v), v.high + 2.4), mass=lambda v: 6, high=lambda v: .45 * v.high, over=True, gives=("mast",),
             rooms=lambda v: ((-1.7 if _reach(v) > 5 else -3.1, 3.1, -_reach(v), _reach(v), .03, v.high + 2.6),), fields=(Number("high", "Height", 5, 18, .1, "m", True, "On the house"),), auto={"high": lambda f: float(np.clip(.057 * f["length"], 7, 14))})
DRUM = Unit("rope_drum", "Drum with mooring line", _rope_drum, fields=(Number("size", "Size", .3, 2, .05),), size=lambda v: (1.6 * v.size, 1.6 * v.size, 1.6 * v.size))


def _side_bollard(v):
    """A post in a mooring place in her side, its head broader."""
    k = v.size
    return Model([PL.cyl("SIDE BOLLARD", "band", (0, 0, 0), (0, 0, .75 * k), .20 * k, 14), PL.cyl("SIDE BOLLARD", "band", (0, 0, .75 * k), (0, 0, .85 * k), .27 * k, 14, bevel=.02)])


def _sight(v):
    """The rim round a small window, seen from outside: x out of the wall, its middle at (0, 0, 0)."""
    w, h, n = v.wide / 2, v.high / 2, v.pick(4, 2, 1)
    r = min(.15, .45 * min(w, h))
    out, big = (ccw(rounded([(-w - e, -h - e), (w + e, -h - e), (w + e, h + e), (-w - e, h + e)], r + e, n)) for e in (0, .03))
    c = m3.CrossSection([big]) - m3.CrossSection([out])
    V, T = K.arrays(c.extrude(.032).transform(np.array([[0, 0, 1.0, -.01], [1.0, 0, 0, 0], [0, 1.0, 0, 0]])))
    return Model([part("WINDOW RIM", v.tone, V, T, 30)])


BOLLARD = Unit("side_bollard", "Post in a mooring place", _side_bollard, fields=(Number("size", "Size", .3, 2, .05),), size=lambda v: (.6 * v.size, .6 * v.size, .9 * v.size))
SIGHT = Unit("sight", "Rim of a small window", _sight, fields=(Number("wide", "Width", .2, 2, .01), Number("high", "Height", .2, 2, .01), Field("tone", "Colour", (Option("upper", "House"), Option("casing", "Tower")))),
             size=lambda v: (.1, v.wide + .1, v.high + .1))
MODULES = (TOWER, FORE, FOREDECK, MAST, DRUM, BOLLARD, SIGHT)
