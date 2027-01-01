"""What stands on a cargo ship's ends (task 0890d): the winches on her after deck with their ropes, a wall that breaks the seas on her fore deck, the boat that slides off her stern."""
import math

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, ship_lifeboat as LB, steel_house as S
from ..model import Model
from ..ship_frame import Number, Thing
from .heavy_gear import chain, drum_winch, foremast

E = np.array
G = "Things on deck"


def _winches(v):
    """Two mooring winches side by side, rollers, reels of rope, a hatch, vents, a small davit."""
    k = v.scale
    parts, many = [], []
    for s in (1, -1):
        reels = [] if not K.light() else None
        g = drum_winch((.5 * k, 1.1 * k, 0), .9 * k, 2, 0, reels=reels)
        many += [("rope_drum", {"size": round(.9 * k * 20) / 20}, [(x, s * y, z, .0) for x, y, z in reels or ()])] if reels else []
        parts += g if s > 0 else [p.mirrored() for p in g]
    if K.light():
        return Model(S._joined(parts), many=K.gather(many))
    for s in (1, -1):
        parts += [PL.cyl("ROLLER POST", "band", (-1.9 * k, s * y * k, 0), (-1.9 * k, s * y * k, .55 * k), .15 * k, 14) for y in (1.7, 3.6)] + [PL.cyl("ROLLER", "steel", (-1.9 * k, s * y * k, .55 * k), (-1.9 * k, s * y * k, .88 * k), .20 * k, 16, bevel=.04) for y in (1.7, 3.6)]
        a = np.linspace(0, 6.28 * 2.6, 26)
        parts.append(PL.tube("ROPE BIGHT", "rope", [(-.95 * k + (.35 + .045 * t) * math.cos(t), s * 4.7 * k + (.35 + .045 * t) * math.sin(t) * 1.4, .05 + .004 * t) for t in a], .045, 4))
        parts += F.vent((1.9 * k, s * .5 * k, 0), 1.0, .16, 0, "band") + [PL.rbox("CONTROL STAND", "winch", (.45, .6, 1.05), (-.9 * k, s * 2.9 * k, .52), .05, 1), PL.tube("LEVER", "red", [(-.9 * k, s * 2.9 * k, 1.05), (-1.0 * k, s * 2.9 * k, 1.30)], .02, 5)]
        for y0 in (1.9, 3.5):
            q = np.linspace(0, 1, 7)
            parts.append(PL.tube("MOORING LINE", "rope", [((.05 - 1.75 * t) * k, s * (y0 + (.05 if y0 > 3 else -.05) * t) * k, (.86 - .22 * math.sin(math.pi * t) - .16 * t) * k) for t in q], .045, 6))
    parts += [PL.rbox("STORE HATCH", "band", (1.2 * k, 1.2 * k, .5 * k), (.9 * k, 0, .25 * k), .04, 1), PL.rbox("STORE HATCH LID", "crane", (1.3 * k, 1.3 * k, .09), (.9 * k, 0, .54 * k), .03, 1)]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _winch_scale(f):
    return round(float(np.clip((f["length"] / 217) ** .5 * 1.0, .55, 1.3)) * 20) / 20


WINCHES = Thing("cargo_winches", "Mooring winches at the stern", _winches, where="aft", ships=(60, 420), normal=2.0, fine=1.6, size=lambda v: (4.6 * v.scale, 11.0 * v.scale, 2.0 * v.scale), fields=(Number("scale", "Size", .5, 1.4, .05, "", True, G),), auto={"scale": _winch_scale}, rooms=lambda v: ((-2.3 * v.scale, 2.3 * v.scale + .6, -5.6 * v.scale, 5.6 * v.scale, 0, 2.0 * v.scale + .4), (-.95 * v.scale - 1.2, .4, -4.7 * v.scale - 1.6, 4.7 * v.scale + 1.6, 0, .3)),
                mass=lambda v: 14 * v.scale ** 3, far="winch")


# --------------------------------------------------------------------------------------------- the foredeck
def _foredeck(v):
    """An anchor winch on each side in line with its anchor, chain and stopper before it; behind them the mooring winches across her; the foremast between, the store's hatch, vents, reels."""
    k, h, ya = v.scale, v.high, v.apart
    parts, many = [], []
    n = 8 if K.light() else 24
    reels = [] if not K.light() else None
    size = round(k * 20) / 20
    g = drum_winch((0, .75 * k, 0), k, 1, 1, reels=reels)                # the anchor winch, its chain wheel at y = 0
    g += chain((.55 * k, 0, 1.30 * k), (3.1 * k, 0, .55 * k), k) + [PL.cyl("CHAIN PIPE", "band", (3.0 * k, 0, .60 * k), (3.72 * k, 0, .32 * k), .40 * k, n), PL.cyl("CHAIN PIPE INSIDE", "dark", (2.985 * k, 0, .61 * k), (3.05 * k, 0, .57 * k), .33 * k, n)]
    if not K.light():
        g += [PL.slab("CHAIN STOPPER", "band", 1.55 * k, 2.25 * k, -.42 * k, .42 * k, 0, .62 * k, .03), PL.slab("CHAIN STOPPER", "yellow", 1.75 * k, 2.05 * k, .30 * k, .44 * k, .62 * k, 1.15 * k, .02), PL.slab("CHAIN STOPPER", "yellow", 1.75 * k, 2.05 * k, -.44 * k, -.30 * k, .62 * k, 1.15 * k, .02),
              PL.rbox("CONTROL STAND", "winch", (.40, .55, 1.05), (-1.5 * k, 1.2 * k, .52), .05, 1), PL.tube("LEVER", "red", [(-1.5 * k, 1.2 * k, 1.05), (-1.6 * k, 1.2 * k, 1.30)], .02, 5)]
        g += [PL.slab("TREAD", "gear", -.9 * k + q * k, -.66 * k + q * k, -.62 * k, -.50 * k, .06, .10, 0) for q in np.arange(0, 3.4, .30)]
    a = math.radians(TURN)
    c, s_ = math.cos(a), math.sin(a)
    port = F.turned(g, z=TURN, t=(.7 * k, ya, 0))
    parts += port + [p.mirrored() for p in port]
    many += [("rope_drum", {"size": size}, [(.7 * k + c * x - s_ * y, t * (ya + s_ * x + c * y), z, t * a) for x, y, z in reels for t in (1, -1)])] if reels else []
    reels = [] if not K.light() else None                              # the mooring winches behind them
    drums = 2 if k > .75 else 1
    w = drum_winch((-5.2 * k, 1.5 * k, 0), .95 * k, drums, 0, reels=reels)
    parts += w + [p.mirrored() for p in w]
    many += [("rope_drum", {"size": round(.95 * k * 20) / 20}, [(x, t * y, z, .0) for x, y, z in reels for t in (1, -1)])] if reels else []
    lamps = foremast(-2.4 * k, h, parts, many)
    if K.light():
        return Model(S._joined(parts), lamps=lamps)
    many += [("bitts", {"high": 1.1 if k > .8 else .8}, [(x * k, t * y, 0, r) for x, y, r in ((3.6, ya + 1.9 * k, .5), (-2.9, ya + 3.4 * k, .1)) for t in (1, -1)])]
    for t in (1, -1):                                                  # rollers that lead the lines to the openings, a line on each
        for x, y in ((-2.9 * k, 2.3 * k), (4.0 * k, .8 * k)):
            parts += [PL.cyl("ROLLER POST", "band", (x, t * y, 0), (x, t * y, .6 * k), .16 * k, 16), PL.cyl("ROLLER", "steel", (x, t * y, .6 * k), (x, t * y, 1.0 * k), .23 * k, 18, bevel=.04)]
        q = np.linspace(0, 1, 8)
        parts.append(PL.tube("MOORING LINE", "rope", [((-5.0 + 1.98 * e) * k, t * (2.25 - .20 * e) * k, (.94 - .16 * math.sin(math.pi * e) - .12 * e) * k) for e in q], .045, 6))
        A = np.linspace(0, 6.28 * 3.2, 34)                             # line in bights beside the winches
        parts.append(PL.tube("ROPE BIGHT", "rope", [(-3.6 * k + (.35 + .05 * e) * math.cos(e) * 1.4, t * 4.4 * k + (.35 + .05 * e) * math.sin(e), .05 + .004 * e) for e in A], .045, 4))
        parts += F.vent((-4.0 * k, t * .7 * k, 0), 1.1, .16, 180, "band") + F.vent((-6.5 * k, t * 2.2 * k, 0), .9, .13, 180, "band")
        parts += S.cabinet((-6.5 * k, t * 3.6 * k, 0), (.9, .4, 1.1), 180, "white" if t > 0 else "red")
        parts += [PL.cyl("HOSE REEL", "red", (-1.4 * k, t * .75 * k + b, .62), (-1.4 * k, t * .75 * k + b + .03, .62), .45, 20) for b in (-.25, .22)] + [PL.cyl("HOSE", "rubber", (-1.4 * k, t * .75 * k - .22, .62), (-1.4 * k, t * .75 * k + .22, .62), .34, 20), PL.slab("REEL STAND", "winch", -1.4 * k - .3, -1.4 * k + .3, t * .75 * k - .26, t * .75 * k + .26, 0, .20, .01)]
        parts += [PL.tube("DECK PIPE", ("red", "winch")[j], F.deck_run([(-6.6 * k, t * (.95 + .14 * j) * k, .16), (-3.4 * k, t * (.95 + .14 * j) * k, .16), (-3.4 * k, t * (3.0 + .14 * j) * k, .16), (-1.2 * k, t * (3.0 + .14 * j) * k, .16)]), .045, 6) for j in range(2)]
    parts += [PL.rbox("STORE HATCH", "band", (1.4 * k, 1.4 * k, .55 * k), (-5.3 * k, 0, .28 * k), .05, 1), PL.rbox("STORE HATCH LID", "crane", (1.5 * k, 1.5 * k, .10), (-5.3 * k, 0, .60 * k), .03, 1)]
    return PL.trimmed(Model(S._joined(parts), lamps=lamps, many=K.gather(many)))


TURN = 16.0                                                             # degrees her chains run outward


def _apart(f):
    k = _fore_scale(f)
    return round(float(np.clip(.155 * f["wide"], 1.7 * k, 3.6 * k)), 2)


def _fore_scale(f):
    return round(float(np.clip((f["length"] / 217) ** .62, .46, 1.35)) * 20) / 20


FOREDECK = Thing("cargo_foredeck", "Two anchor winches apart, foremast", _foredeck, normal=3.0, fine=1.6, where="fore", ships=(60, 420), weight=0, size=lambda v: (11.0 * v.scale, 2 * v.apart + 5.0 * v.scale, v.high + .5), mass=lambda v: 40 * v.scale ** 3, far="crane",
                 rooms=lambda v: ((1.2 * v.scale, 4.8 * v.scale, -v.apart - 2.4 * v.scale, v.apart + 2.4 * v.scale, 0, 1.9 * v.scale + .3), (-1.9 * v.scale, 1.2 * v.scale, -v.apart - 4.2 * v.scale, v.apart + 4.2 * v.scale, 0, 1.9 * v.scale + .3), (-6.8 * v.scale - .4, -1.9 * v.scale, -7.0 * v.scale, 7.0 * v.scale, 0, 1.9 * v.scale + .3), (-2.4 * v.scale - 2.4, -2.4 * v.scale + 1.3, -1.8, 1.8, 0, v.high + .5)),
                 fields=(Number("scale", "Size", .4, 1.6, .05, "", True, G), Number("apart", "Anchor winches from the middle", .8, 8, .05, "m", True, G), Number("high", "Height of the mast", 5, 25, .1, "m", True, G)), auto={"scale": _fore_scale, "apart": _apart, "high": lambda f: float(np.clip(.055 * f["length"], 7, 15))})


# --------------------------------------------------------------------------------------------- the wall that breaks the seas
def _breakwater(v):
    """Two leaning plates that meet in a point ahead, stiffened behind: what comes over the bow runs off to the sides instead of against the boxes."""
    w, h, deep = v.wide / 2, v.high, .12 * v.wide
    parts = []
    lean = .22 * h
    P = [(-deep, -w), (0, 0), (-deep, w)]
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        V = E([(x0, y0, 0), (x1, y1, 0), (x1 + lean, y1, h), (x0 + lean, y0, h), (x0 - .06, y0, 0), (x1 - .06, y1, 0), (x1 + lean - .06, y1, h), (x0 + lean - .06, y0, h)], float)
        T = E([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (3, 2, 6), (3, 6, 7), (0, 4, 5), (0, 5, 1), (0, 3, 7), (0, 7, 4), (1, 5, 6), (1, 6, 2)])
        parts.append(F.outward(K.part("BREAKWATER", "band", V, T, 25)))
        parts.append(PL.tube("BREAKWATER TOP", "band", [(x0 + lean, y0, h), (x1 + lean, y1, h)], .09, 6 if K.light() else 10))
        if not K.light():
            n = max(3, round(math.hypot(x1 - x0, y1 - y0) / 1.5))
            for t in (np.arange(n) + .5) / n:
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                parts.append(K.side("BREAKWATER STAY", "band", [(x - .05, 0), (x - .55 * h, 0), (x + lean - .10, .92 * h)], y - .03, y + .03))
            on = lambda t, q: (x0 + (x1 - x0) * t + lean * q + .015, y0 + (y1 - y0) * t, h * q)                       # noqa: E731, B023  (a point on its front)
            parts += [PL.tube("BREAKWATER SEAM", "band", [on(.01, q), on(.99, q)], .045, 6) for q in (.36, .70)]        # what its front shows: stiffeners, seams, holes where the water behind it runs off
            parts += [PL.tube("BREAKWATER SEAM", "band", [on(t, .01), on(t, .98)], .028, 5) for t in np.linspace(0, 1, max(3, n // 2) + 1)[1:-1]]
            for t in (np.arange(max(2, n // 2)) + .5) / max(2, n // 2):
                u, z9 = .22 / math.hypot(x1 - x0, y1 - y0), .16 / h
                parts.append(PL.tube("BREAKWATER HOLE", "dark", [on(t - u, z9 * .7), on(t + u, z9 * .7)], .075, 8))
    return PL.trimmed(Model(S._joined(parts)))


BREAK = Thing("breakwater", "Breakwater", _breakwater, where="fore", ships=(100, 420), normal=1.5, size=lambda v: (.12 * v.wide + 1.0 * v.high, v.wide, v.high), rooms=lambda v: tuple((x0, x1, y0, y1, 0, v.high) for x0, x1, y0, y1 in ((-.12 * v.wide - .55 * v.high, .24 * v.high, -v.wide / 2, v.wide / 2),)),
              fields=(Number("wide", "Breadth", 3, 50, .1, "m", True, G), Number("high", "Height", 1, 6, .1, "m", True, G)), auto={"wide": lambda f: .55 * f["beam"], "high": lambda f: float(np.clip(.011 * f["length"], 1.2, 4.0))}, mass=lambda v: .3 * v.wide * v.high, far="band")


# --------------------------------------------------------------------------------------------- the boat on its slide
LONG = 7.6


def _slide(v):
    """A closed boat on two beams that slope over the stern, a platform with steps to its door, a hoist to bring it back."""
    a = math.radians(33)
    u, w = E([-math.cos(a), 0, -math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])
    z0 = v.lift
    O = E([.0, 0, z0 + 3.2])
    parts, many = [], []
    if K.light():
        return Model([PL.slab("LIFEBOAT", "orange", -3.8, 3.8, -1.25, 1.25, z0 + 1.8, z0 + 4.4, .2), PL.slab("SLIDE", "white", -2, 3, -1.1, 1.1, 0, z0 + 1.6, 0)])
    R = np.stack([u, [0, -1.0, 0], w], 1)
    boat = LB.boat(LONG, number=1, people=28)
    base = min(float(p.V[:, 2].min()) for p in boat)
    parts += [p.moved(R, O - w * base) for p in boat]
    for s in (-1, 1):
        o = E([0, s * .95, 0])
        parts.append(PL.tube("SLIDE BEAM", "white", [O + u * 5.0 - w * .28 + o, O - u * 5.1 - w * .28 + o], .16, 4))
        for t in (-4.3, -1.6, 1.4):
            c = O + u * t - w * .4 + o
            parts += [PL.tube("SLIDE LEG", "white", [c, (c[0], c[1], 0)], .12, 6 if PL.plain() else 10), PL.slab("SLIDE FOOT", "white", c[0] - .25, c[0] + .25, c[1] - .25, c[1] + .25, 0, .04, 0)]
        c0, c1 = O - u * 4.3 - w * .4 + o, O + u * 1.4 - w * .4 + o
        parts += [PL.tube("SLIDE STAY", "white", [c0, (c1[0], c1[1], .1)], .07, 6), PL.tube("SLIDE STAY", "white", [(c0[0], c0[1], .1), O - u * 1.6 - w * .4 + o], .07, 6)]
        top = O + u * 1.0 + w * 3.9 + o * 1.95                             # the hoist's two arms
        foot = O - u * 1.8 - w * .3 + o * 1.95
        parts += [PL.tube("HOIST", "white", [foot, top], .13, 8), PL.tube("HOIST FOOT", "white", [foot, foot - o * .95], .10, 6)]
        rail = [O - u * q - w * .3 + o * 1.35 for q in np.linspace(-2.4, 4.6, 4)]
        parts += [PL.tube("SLIDE STEP BEAM", "white", [rail[0], rail[-1]], .06, 6), PL.tube("SLIDE RAIL", "rail", [rail[0] + [0, 0, 1.0], rail[-1] + [0, 0, 1.0]], .024, 6), *[PL.tube("SLIDE RAIL", "rail", [q, q + [0, 0, 1.0]], .024, 6) for q in rail]]
    t0, t1 = (O + u * 1.0 + w * 3.9 + E([0, s * .95 * 1.95, 0]) for s in (-1, 1))
    parts += [PL.tube("HOIST", "white", [t0, t1], .13, 8), PL.rbox("HOIST BLOCK", "yellow", (.4, .3, .5), tuple((t0 + t1) / 2 - [0, 0, .35]), .05, 1), PL.tube("HOIST WIRE", "steel", [(t0 + t1) / 2, O + w * 2.45], .02, 4)]
    parts += [PL.tube("SLIDE TIE", "white", [O + u * t - w * .3 + E([0, -.95, 0]), O + u * t - w * .3 + E([0, .95, 0])], .08, 6) for t in (-4.8, -2, 1, 4.7)]
    zp = float((O - u * 4.6 - w * .3)[2])                                    # the platform behind its door
    xp = float((O - u * 4.9)[0])
    parts += S.deck_plate([(xp, -1.5), (xp + 1.6, -1.5), (xp + 1.6, 1.5), (xp, 1.5)], zp, .10) + [PL.tube("PLATFORM LEG", "white", [(xp + 1.5, s * 1.4, 0), (xp + 1.5, s * 1.4, zp - .1)], .08, 6) for s in (-1, 1)]
    many += K.guard([(xp + .1, 1.45, zp), (xp + 1.55, 1.45, zp), (xp + 1.55, -1.45, zp)])
    parts += F.ladder((xp + .9, -1.62, .1), (xp + .9, -1.62, zp + 1.0))
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _slide_rooms(v):
    z = v.lift
    return ((-4.7, 0, -2.0, 2.0, z - .3, z + 6.6), (-1.6, 6.0, -2.0, 2.0, 0, z + 7.5))


SLIDE = Thing("cargo_boat", "Lifeboat on its slide", _slide, where="stern", over=True, normal=2.2, fine=1.6, ships=(60, 420), size=lambda v: (10.6, 4.0, v.lift + 7.0), rooms=_slide_rooms, fields=(Number("lift", "Height over the deck", .3, 12, .1, "m", True, G),), auto={"lift": lambda f: 1.2}, mass=lambda v: 12, far="orange")
MODULES = (WINCHES, FOREDECK, BREAK, SLIDE)
