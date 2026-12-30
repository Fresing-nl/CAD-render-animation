"""Cranes on deck (task 0890a): a deck crane with cab, a heavy mast crane, a folding offshore crane, a big revolving crane. +x = the way the boom lies at rest."""
import math

import numpy as np

from .. import fit as F, ship_kit as K
from ...vehicles.kit import rbox, tube
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing

G = "Cranes"
E = np.array


def _stand(first):
    n = {"port": "Port side", "starboard": "Starboard side", "middle": "In the middle"}
    return Field("stand", "Stands", tuple(Option(i, n[i]) for i in (first, *(q for q in n if q != first))), True, G)


X = Number("x", "From the middle of the ship", -200, 200, .1, "m", True, G)


def _finish(parts, hinge, lo, hi, extra=()):
    moves = {"crane_slew": Move((0, 0, hinge[2]), (0, 0, 1), "turn", -180, 180, title="Crane: slew"), "crane_boom": Move(hinge, (0, -1, 0), "turn", lo, hi, on="crane_slew", title="Crane: boom")}
    moves.update(extra)
    return Model(parts, moves=moves)


# ------------------------------------------------------------------------------------------------- the deck crane
def _deck_dims(v):
    k = float(np.clip((v.lift / 40) ** .33, .6, 2.2))
    return k, v.high, 1.25 * k                                         # scale, height of the boom's pin, radius of the post


def _deck_crane(v):
    k, h, r = _deck_dims(v)
    n, L = 12 if K.light() else 36, v.reach
    p = [F.cyl("CRANE POST", "crane", (0, 0, 0), (0, 0, h - 1.2 * k), r, n), F.cyl("CRANE FOOT", "crane", (0, 0, 0), (0, 0, .5), r * 1.25, n), F.cyl("CRANE RING", "black", (0, 0, h - 1.2 * k), (0, 0, h - .9 * k), r * 1.12, n)]
    col = [rbox("CRANE HOUSE", "crane", (2.9 * k, 2.3 * k, 5.0 * k), (-.45 * k, 0, h + 1.6 * k), .12, 2), rbox("CRANE CAB", "crane", (1.5 * k, 1.1 * k, 2.0), (.55 * k, -1.45 * k, h + 1.8), .08, 2), rbox("CRANE CAB GLASS", "glass", (1.2 * k, 1.12 * k, 1.1), (.75 * k, -1.47 * k, h + 2.1), .05, 1),
           F.cyl("CRANE SHEAVE", "gear", (.3 * k, -.5 * k, h + 4.4 * k), (.3 * k, .5 * k, h + 4.4 * k), .35 * k, n // 2)]
    a = (1.3 * k, 0, h)
    b = [F._box_beam("CRANE BOOM", "crane", (0, s * .62 * k, 0), (L, s * .30 * k, 0), .42 * k, 1.1 * k, .32 * k, .55 * k) for s in (-1, 1)]
    m = 2 if K.light() else max(3, int(L / 5))
    b += [K.slab("CRANE BOOM TIE", "crane", L * q - .18 * k, L * q + .18 * k, -.7 * k + .35 * k * q, .7 * k - .35 * k * q, -.2 * k, .15 * k, 0) for q in np.linspace(.12, .96, m)]
    b += [F.cyl("CRANE SHEAVE", "gear", (L - .1, -.3 * k, 0), (L - .1, .3 * k, 0), .45 * k, n // 2)]
    top, tip = E([.3 * k, 0, h + 4.6 * k]), E([a[0] + L - .2, 0, h + .3 * k])
    b = F.turned(b, t=a, node="crane_boom")
    b += [tube("CRANE WIRE", "steel", [top + [0, y, 0], tip + [0, y, 0]], .035, 4, "crane_slew") for y in ((0,) if K.light() else (-.25 * k, .25 * k))]
    b += [tube("CRANE WIRE", "steel", [tip, tip - [0, 0, 1.3 * k]], .035, 4, "crane_boom"), rbox("CRANE HOOK BLOCK", "yellow", (.7 * k, .45 * k, .9 * k), tuple(tip - [0, 0, 1.7 * k]), .08, 1, "crane_boom"),
          tube("CRANE HOOK", "steel", [tip + E([.28 * math.cos(t), 0, -2.5 + .28 * math.sin(t)]) * k for t in np.linspace(math.pi / 2, -math.pi, 8)], .07 * k, 6, "crane_boom")]
    for q in col:
        q.node = "crane_slew"
    m = _finish(p + col + b, a, 0, 78)
    m.lamps = [F.flood(m.parts, "flood.crane", (1.35 * k, .5 * k, h + 3.4 * k), (1, 0, -.8), .4, .3)]
    m.many = [] if K.light() else [("hoop", {}, [(0, r, 3 * i, math.pi / 2) for i in range(int((h - 2) / 3))])]
    return m


def _deck_rooms(v):
    k, h, r = _deck_dims(v)
    return ((-r * 1.4, r * 1.4, -r * 1.4, r * 1.4, 0, h - 1.2 * k), (-1.95 * k, 1.42 * k, -2.05 * k, 1.42 * k, h - 1.2 * k, h + 4.9 * k), (1.3 * k, 1.35 * k + v.reach + .5 * k, -.9 * k, .9 * k, h - 2.9 * k, h + .7 * k))


DECK = Thing("deck_crane", "Deck crane", _deck_crane, asks=(), where="crane", most=8, ships=(45, 400), over=True, size=lambda v: (2.5 * _deck_dims(v)[2], 2.5 * _deck_dims(v)[2], _deck_dims(v)[1] + 5 * _deck_dims(v)[0]), rooms=_deck_rooms, far="crane",
             mass=lambda v: 14 * _deck_dims(v)[0] ** 3 + .35 * v.reach * _deck_dims(v)[0] ** 2 + 1.0 * v.high, high=lambda v: v.high * .8,
             fields=(_stand("middle"), X, Number("lift", "Lifts", 5, 300, 1, "t", True, G), Number("reach", "Reach", 8, 60, .5, "m", True, G), Number("high", "Height of the boom's pin", 3, 30, .1, "m", True, G)),
             auto={"lift": lambda f: 40, "reach": lambda f: float(np.clip(f["gap"] - 4.5 if f["gap"] > 14 else 24, 10, 34)), "high": lambda f: float(np.clip(.055 * f["length"], 6, 14))})


# ------------------------------------------------------------------------------------------------- the mast crane
def _mast_dims(v):
    k = float(np.clip((v.lift / 400) ** .33, .6, 2.0))
    return k, .30 * v.high, 1.9 * k


def _mast_crane(v):
    k, h, r = _mast_dims(v)
    n, L, H = 12 if K.light() else 36, v.reach, v.high
    p = [F.cyl("MAST FOOT", "crane", (0, 0, 0), (0, 0, h), r * 1.3, n, r2=r * 1.2), F.cyl("MAST", "crane", (0, 0, h), (0, 0, H - 2.5 * k), r, n, r2=r * .62)]
    head = [F.cyl("MAST HEAD", "black", (0, 0, H - 2.5 * k), (0, 0, H - 2.1 * k), r * .75, n), rbox("MAST HEAD", "crane", (2.6 * k, 1.8 * k, 1.5 * k), (.4 * k, 0, H - 1.3 * k), .1, 2)] + [F.cyl("CRANE SHEAVE", "gear", (1.5 * k, y * k - .12, H - 1.2 * k), (1.5 * k, y * k + .12, H - 1.2 * k), .6 * k, n // 2) for y in (-.6, 0, .6)]
    ring = [F.cyl("CRANE RING", "black", (0, 0, h), (0, 0, h + .5 * k), r * 1.35, n), rbox("CRANE CAB", "crane", (2.0, 1.8, 2.3), (r * 1.1, -r * 1.35 - .9, h + 1.4), .1, 2), rbox("CRANE CAB GLASS", "glass", (1.7, 1.82, 1.2), (r * 1.1 + .22, -r * 1.35 - .9, h + 1.8), .05, 1)]
    a = E([r * 1.35, 0, h + .9 * k])
    # an A of two box beams that meet at the head
    b = [F._box_beam("CRANE BOOM", "crane", (0, s * r * 1.05, 0), (L * .93, s * .45 * k, 0), .8 * k, 1.5 * k, .6 * k, 1.0 * k) for s in (-1, 1)]
    b += [K.slab("CRANE BOOM TIE", "crane", L * q - .3 * k, L * q + .3 * k, -r * (1.05 - .7 * q), r * (1.05 - .7 * q), -.4 * k, .4 * k, .03) for q in ((.45, .9) if K.light() else (.2, .4, .6, .8, .93))]
    b += [rbox("CRANE BOOM HEAD", "crane", (2.4 * k, 1.9 * k, 1.6 * k), (L - .9 * k, 0, -.1 * k), .1, 2)]
    parts = F.turned(b, t=a, node="crane_boom")
    tip, top = a + [L - .6 * k, 0, .7 * k], E([1.6 * k, 0, H - 1.2 * k])
    parts += [tube("CRANE WIRE", "steel", [top + [0, y * k, 0], tip + [0, y * k, 0]], .05, 4, "crane_slew") for y in ((0,) if K.light() else (-.6, -.3, .3, .6))]
    hook = a + [L - .9 * k, 0, -.9 * k]
    parts += [tube("CRANE WIRE", "steel", [hook + [x * k, 0, 0], hook + [x * k, 0, -1.6 * k]], .05, 4, "crane_boom") for x in (-.4, .4)]
    parts += [rbox("CRANE HOOK BLOCK", "yellow", (1.5 * k, 1.0 * k, 1.3 * k), tuple(hook - [0, 0, 2.1 * k]), .12, 2, "crane_boom")]
    parts += [tube("CRANE HOOK", "steel", [hook + E([.5 * math.cos(t), 0, -3.3 + .5 * math.sin(t)]) * [k, 1, k] for t in np.linspace(math.pi / 2, -math.pi, 9)], .15 * k, 7, "crane_boom")]
    for q in head + ring:
        q.node = "crane_slew"
    m = _finish(p + head + ring + parts, tuple(a), 0, 82)
    m.many = [] if K.light() else [("hoop", {}, [(-r * .95, 0, h + .6 * k + 3 * i, math.pi) for i in range(int((H - 4 * k - h) / 3))])]
    return m


def _mast_rooms(v):
    k, h, r = _mast_dims(v)
    a = r * 1.35
    return ((-1.3 * r, 1.3 * r, -1.3 * r, 1.3 * r, 0, h), (-1.4 * r, r * 1.1 + 1.1, -r * 1.35 - 1.9, 1.4 * r, h, v.high), (a, a + v.reach + .4 * k, -1.35 * r, 1.35 * r, h - 3.9 * k, h + 1.9 * k))


MAST = Thing("mast_crane", "Heavy mast crane", _mast_crane, where="crane", most=4, ships=(90, 260), over=True, weight=.4, size=lambda v: (2.7 * _mast_dims(v)[2], 2.7 * _mast_dims(v)[2], v.high), rooms=_mast_rooms, far="crane",
             mass=lambda v: 170 * _mast_dims(v)[0] ** 3 + 1.8 * v.reach * _mast_dims(v)[0] ** 2 + 2.5 * v.high, high=lambda v: .42 * v.high,
             fields=(_stand("port"), X, Number("lift", "Lifts", 80, 3000, 10, "t", True, G), Number("reach", "Reach", 15, 80, .5, "m", True, G), Number("high", "Height of the mast", 15, 80, .5, "m", True, G)),
             auto={"lift": lambda f: 400, "reach": lambda f: float(np.clip(.8 * f["gap"], 20, 42)), "high": lambda f: float(np.clip(.8 * f["gap"], 22, 42)) * 1.02})


# ------------------------------------------------------------------------------------------------- the folding crane
def _folding(v):
    k = _fold(v)
    parts, moves, _ = F.crane((0, 0, 0), k, (0, 60, -150) if v.rest == "folded" else (0, 4, -3), post=v.post / .62)
    return Model(parts, moves=moves)


def _fold(v):
    return v.reach / 4.55                                              # (what ``fit.crane`` reaches at k = 1)


def _fold_rooms(v):
    k = _fold(v)
    z = v.post + 1.05 * k
    if v.rest == "folded":
        return ((-.4 * k, 1.75 * k, -.36 * k, .36 * k, 0, z + 2.4 * k),)
    return ((-.4 * k, .4 * k, -.38 * k, .38 * k, 0, z + .3 * k), (.4 * k, 4.75 * k, -.25 * k, .25 * k, z - .75 * k, z + .75 * k))


FOLD = Thing("folding_crane", "Folding crane", _folding, where="crane", most=4, ships=(10, 400), over=True, weight=1.0, size=lambda v: (.8 * _fold(v), .8 * _fold(v), v.post + 3.4 * _fold(v)), rooms=_fold_rooms, far="crane", mass=lambda v: .012 * v.reach ** 2.6, high=lambda v: v.post + .8 * _fold(v),
             fields=(_stand("starboard"), X, Number("reach", "Reach", 3, 40, .1, "m", True, G), Number("post", "Height of the post", .3, 15, .1, "m", True, G), Field("rest", "At rest", (Option("folded", "Folded up"), Option("lying", "Boom lying level")), True, G)),
             auto={"reach": lambda f: float(np.clip(.16 * f["length"], 4, 30)), "post": lambda f: float(np.clip(.028 * f["length"], .6, 7))})


# ------------------------------------------------------------------------------------------------- the big revolving crane
def _big_dims(v):
    k = float(np.clip((v.lift / 1000) ** .4, .7, 3.4))
    return k, 4.6 * k                                                  # scale, radius of the tub


def _big(v):
    k, r = _big_dims(v)
    n, L, h = 16 if K.light() else 48, v.reach, v.high
    p = [F.cyl("CRANE TUB", "house", (0, 0, 0), (0, 0, h), r, n, r2=r * 1.08), F.cyl("CRANE RING", "black", (0, 0, h), (0, 0, h + .7 * k), r * 1.12, n)]
    z = h + .7 * k
    up = [K.slab("CRANE BED", "crane", -1.55 * r, .75 * r, -.85 * r, .85 * r, z, z + 1.2 * k, .1), K.slab("CRANE HOUSE", "crane", -1.7 * r, -.1 * r, -.95 * r, .95 * r, z + 1.2 * k, z + 6.2 * k, .15), K.slab("CRANE CAB", "crane", .35 * r, 1.0 * r, -1.10 * r, -.72 * r, z + 1.2 * k, z + 1.2 * k + 3.0, .1),
          K.slab("CRANE CAB GLASS", "glass", .5 * r, 1.0 * r + .03, -1.10 * r - .02, -.73 * r, z + 1.2 * k + 1.2, z + 1.2 * k + 2.5, .05)]
    # Outboard shelf carries the cab beyond the heel chords through the full lift.
    up.append(K.slab("CAB SUPPORT", "crane", .34 * r, 1.01 * r, -1.11 * r, -.84 * r,
                     z + .8 * k, z + 1.2 * k, .025))
    H = z + .55 * L * .75
    # the two legs behind the boom that hold its wires
    for s in (-1, 1):
        up += [tube("CRANE FRAME", "crane", [(.4 * r, s * .6 * r, z + 1.2 * k), (-1.0 * r, s * .3 * r, H)], .38 * k, 6 if K.light() else 12), tube("CRANE FRAME", "crane", [(-1.5 * r, s * .6 * r, z + 6.2 * k), (-1.0 * r, s * .3 * r, H)], .30 * k, 6 if K.light() else 12)]
    up += [tube("CRANE FRAME", "crane", [(-1.0 * r, -.3 * r, H), (-1.0 * r, .3 * r, H)], .4 * k, 6 if K.light() else 12)]
    a = E([.95 * r, 0, z + 1.6 * k])
    # Step down under the boom heel so its lower chords clear the bed at zero rise.
    up.append(K.slab("CRANE BED", "crane", .74 * r, 1.05 * r, -.85 * r, .85 * r, z, z + .80 * k, .04))
    up.append(F.cyl("CRANE PIN", "steel", a - [0, .69 * r, 0], a + [0, .69 * r, 0], .24 * k, 14))
    for sign in (-1, 1):
        up.append(F.cyl("CRANE BEARING", "crane", a + [0, sign * .53 * r, -.84 * k],
                        a + [0, sign * .53 * r, 0], .32 * k, 12))
    rise = math.radians(v.rest)
    d = E([math.cos(rise), 0, math.sin(rise)])
    q = E([-math.sin(rise), 0, math.cos(rise)])
    m0, m1 = a + d * .22 * L, a + d * .8 * L
    b = K.lattice("CRANE BOOM", "crane", a, m0, (1.3 * r, .8 * k), (.75 * r, 3.0 * k), 4, .22 * k, "crane_boom") + K.lattice("CRANE BOOM", "crane", m0, m1, (.75 * r, 3.0 * k), (.55 * r, 2.4 * k), max(5, int(.58 * L / (3.4 * k))), .20 * k, "crane_boom")
    tip = a + d * L
    b += K.lattice("CRANE BOOM", "crane", m1, tip, (.55 * r, 2.4 * k), (.35 * r, 1.2 * k), 3, .18 * k, "crane_boom")
    b += [rbox("CRANE BOOM HEAD", "crane", (2.2 * k, .45 * r, 1.8 * k), tuple(tip), .1, 1, "crane_boom")]
    # Transverse pins span the two chords at the change of section. The upper
    # one takes the pendants, the lower one carries the main block.
    for sign in (-1, 1):
        centre = m1 + sign * q * 1.2 * k
        b.append(F.cyl("CRANE PIN", "steel", centre - [0, .28 * r, 0], centre + [0, .28 * r, 0],
                       .20 * k, 12, "crane_boom"))
    frame = E([-1.0 * r, 0, H])
    b += [tube("CRANE WIRE", "steel", [frame + [0, y * r, 0], m1 + q * 1.4 * k + [0, y * r, 0]], .10 * k, 4, "crane_slew") for y in ((0,) if K.light() else (-.22, -.1, .1, .22))]
    for at, w in ((m1 - q * 1.4 * k, 1.0), (tip - q * 1.0 * k, .6)):
        drop = 3.2 * k * w
        # The auxiliary head stays level in the drawing. Lead from the underside
        # directly above the original block, including at a high boom angle.
        start = at if w == 1.0 else E([at[0], at[1], tip[2] - .9 * k])
        b += [tube("CRANE WIRE", "steel", [start + [0, y * k * w, 0], at + [0, y * k * w, -drop]], .07 * k, 4, "crane_boom") for y in (-.8, .8)]
        b += [rbox("CRANE HOOK BLOCK", "yellow", (1.6 * k * w, 2.6 * k * w, 2.0 * k * w), tuple(at - [0, 0, drop + .9 * k * w]), .15, 2, "crane_boom")]
    for u in up:
        u.node = "crane_slew"
    m = _finish(p + up + b, tuple(a), -v.rest, 80 - v.rest)
    m.many = [] if K.light() else K.gather(K.guard([(-1.7 * r, -.93 * r, z + 6.2 * k), (-1.7 * r, .93 * r, z + 6.2 * k), (-.12 * r, .93 * r, z + 6.2 * k), (-.12 * r, -.93 * r, z + 6.2 * k), (-1.7 * r, -.93 * r, z + 6.2 * k)]))
    return m


def _big_rooms(v):
    """The boom's room in steps: it rises."""
    k, r = _big_dims(v)
    z = v.high + .7 * k
    t, c = math.tan(math.radians(v.rest)), math.cos(math.radians(v.rest))
    H = z + .55 * v.reach * .75
    out = [(-r * 1.1, r * 1.1, -r * 1.1, r * 1.1, 0, v.high), (-1.75 * r, 1.15 * r, -1.13 * r, 1.13 * r, v.high, max(z + 6.4 * k, H + .5 * k))]
    n, x0 = 4, .95 * r
    for i in range(n):
        a, b = v.reach * c * i / n, v.reach * c * (i + 1) / n
        lo = z + 1.6 * k + a * t - (1.9 * k if i < n - 1 else 5.4 * k) - (4.6 * k if i == n - 1 else 0)
        out.append((x0 + a, x0 + b + (1.6 * k if i == n - 1 else 0), -.68 * r, .68 * r, max(v.high * .4, lo), z + 1.6 * k + b * t + 2.2 * k))
    return tuple(out)


BIG = Thing("big_crane", "Big revolving crane", _big, where="crane", most=2, ships=(80, 300), over=True, weight=.2, size=lambda v: (2.2 * _big_dims(v)[1], 2.2 * _big_dims(v)[1], v.high + .5 * v.reach), rooms=_big_rooms, far="crane",
            mass=lambda v: 420 * _big_dims(v)[0] ** 2.2 + 4.2 * v.reach * _big_dims(v)[0] ** 1.5, high=lambda v: v.high + 4 * _big_dims(v)[0],
            fields=(_stand("starboard"), X, Number("lift", "Lifts", 200, 12000, 50, "t", True, G), Number("reach", "Boom", 30, 180, 1, "m", True, G), Number("high", "Height of the tub", 3, 30, .5, "m", True, G), Number("rest", "Boom at rest, rise", 0, 60, 1, "°", True, G)),
            auto={"lift": lambda f: float(np.clip((f["beam"] / 40) ** 3 * 1200, 300, 10000)), "reach": lambda f: float(np.clip(.5 * f["length"], 35, 110)), "high": lambda f: float(np.clip(.28 * f["beam"], 5, 20)), "rest": lambda f: 14})
MODULES = (DECK, MAST, FOLD, BIG)
