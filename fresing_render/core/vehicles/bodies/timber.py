"""Timber body (task 0883h): bunks with stakes on the bare frame, a barred wall behind the cab; the number of bunks follows the length."""
import numpy as np

from ..truck_frame import Body, Field, Floor, Number, Option
from . import _logs as T
from ._open import GUARDED, HALF, SUB, Bed, mark, subframe

BUNK = SUB + .16                            # the bunks' upper side
OUT = .90                                   # logs may stand out this far behind the bed
WOODS = (*((i, w[0]) for i, w in T.WOODS.items() if i != "poles"), ("mixed", "Mixed"), ("poles", "Peeled poles"), ("beams", "Sawn beams"), ("packs", "Boards in packs"))
CROOK = {"little": .3, "straight": .05, "crooked": 1.0}


def _stacks(L, long, many=None):
    """Where the stacks lie: [(from, to)]. The last one may reach ``OUT`` behind the bed. ``many`` = at most so many."""
    free = L - .45
    n = max(1, int((free + OUT) / (long + .15) + 1e-6)) if long * 2 + .3 > free else max(1, int(free / (long + .15)))
    n = min(n, int(many or 9))
    step = max(long + .12, min(free / n, long + .45)) if n > 1 else 0.0
    return [(.40 + step * k, .40 + step * k + long) for k in range(n)]


def bunks(v):
    """Where the bunks stand: two or three under every stack, or ``v.pairs`` in all. -> ([d], [(from, to) of a stack])."""
    L, stacks = v.length, _stacks(v.length, v.log_long or 5.0, v.stacks)
    end = L - .16
    if v.spread == "even" or v.pairs and v.pairs < 2 * len(stacks):
        n = int(v.pairs or max(3, round(L / 1.5)))
        return [float(q) for q in np.linspace(.75, end - .35, n)], stacks
    each = [2 if b - a < 4.2 else 3 for a, b in stacks]
    if v.pairs:                                                                             # the stacks share them out
        each = [int(v.pairs) // len(stacks) + (k < int(v.pairs) % len(stacks)) for k in range(len(stacks))]
    return [float(q) for (a, b), m in zip(stacks, each) for q in np.linspace(a + (b - a) * .18, min(end, a + (b - a) * .82), m)], stacks


def wall(s, high, closed=False):
    """The guard behind the cab: posts, bars or a sheet, a strong frame."""
    y, top = HALF - .06, BUNK + high
    s.box("TIMBER WALL POST", "body", (.02, .11), (y - .09, y), (SUB, top), .014, 2 if s.close else 1, both=True)
    s.box("TIMBER WALL BEAM", "body", (.02, .11), (-y + .091, y - .091), (top - .10, top), .014)
    s.box("TIMBER WALL BEAM", "body", (.02, .11), (-y + .091, y - .091), (SUB + .06, SUB + .18), .014)
    s.box("TIMBER WALL BEAM", "body", (.03, .10), (-y + .091, y - .091), (BUNK + high * .48, BUNK + high * .48 + .07), .010)
    if closed:
        s.box("TIMBER WALL SHEET", "body", (.055, .063), (-y + .08, y - .08), (SUB + .17, top - .09), 0)
    for q in np.linspace(-y + .24, y - .24, (6 if closed else 11) if s.near else 4):
        s.box("TIMBER WALL BAR", "body", (.045, .085), (q - .015, q + .015), (SUB + .17, top - .09), .005)
    s.side_plate("TIMBER WALL STAY", "body", [(.10, BUNK + high * .42), (.10, BUNK + high * .55), (.62, SUB + .02), (.50, SUB + .02)], (.37, .42))


def make(v):
    s, L, h = Bed(v), v.length, v.stake_height or 2.0
    subframe(s, .02, L - .03)
    at, stacks = bunks(v)
    if v.front != "none":
        wall(s, min(h + .10, 2.3) if v.front != "low" else .9, v.front == "sheet")
    post = {"steel": "body", "alu": "alu"}[v.look]
    for d in at:
        s.box("BUNK", "body", (d - .09, d + .09), (-HALF + .02, HALF - .02), (SUB + .012, BUNK - .012), .014)
        s.box("BUNK RIB", "steel", (d - .025, d + .025), (-HALF + .14, HALF - .14), (BUNK - .013, BUNK + .010), .006)
        for q in (1, -1):                                                                   # the stake: thick below, thinner above, leaning out a little
            y = q * (HALF - .055)
            s.box("BUNK SOCKET", "body", (d - .085, d + .085), (y - .055, y + .055), (SUB + .0, BUNK + .16), .014, 2 if s.close else 1)
            s.box("TIMBER STAKE", post, (d - .060, d + .060), (y - .040, y + .040), (BUNK + .10, BUNK + h * .58), .012)
            s.box("TIMBER STAKE TOP", post, (d - .045, d + .045), (y - .030, y + .030), (BUNK + h * .56, BUNK + h), .010)
            if s.near:
                s.box("STAKE CAP", "black", (d - .049, d + .049), (y - .034, y + .034), (BUNK + h, BUNK + h + .014), .005)
                s.box("BUNK CLAMP", "chassis", (d - .13, d + .13), (q * .44 - .006, q * .44 + .006), (-.14, SUB + .06), .003)
                s.bolts([(d - .10, .446, z) for z in (-.10, .03)] + [(d + .10, .446, z) for z in (-.10, .03)]) if q > 0 else None
    s.box("TIMBER RAIL", "chassis", (.12, L - .02), (HALF - .13, HALF - .07), (SUB - .055, SUB + .005), .010, both=True)     # ties the bunks together, carries the lamps
    for d in np.linspace(.35, L - .3, max(2, round(L / 1.6))) if s.near else ():
        s.box("TIMBER RAIL ARM", "chassis", (d - .03, d + .03), (.43, HALF - .13), (SUB - .05, SUB - .005), .005, both=True)
    mark(s, L, HALF - .068, SUB - .025)
    s.tape(.2, L - .1, SUB - .015, HALF - .069)
    s.box("END BEAM", "chassis", (L - .06, L), (-HALF + .12, HALF - .12), (SUB - .06, SUB + .03), .008)
    boxes = [(0, .1, HALF - .06, SUB, BUNK + h)]
    if v.cargo == "logs":
        for k, (a, b) in enumerate(stacks):
            parts, top, half = load(v, s.x(b), s.x(a), h, k, len(stacks))
            for q in parts:
                s.add(q.moved(t=(0, 0, BUNK + .010)))
            z = BUNK + .010 + top
            boxes.append((a, b, HALF - .12, BUNK, z - .05)) if len(boxes) < 3 else None
            if s.near:
                for d in np.linspace(a + (b - a) * .3, a + (b - a) * .7, 2):
                    e = min(half, HALF - .10)
                    s.tube("LOAD STRAP", "strap", [(d, HALF - .06, BUNK), (d, max(e, HALF - .10) if top > .35 else HALF - .08, max(BUNK + .1, z - .12)), (d, .7, z + .02), (d, -.7, z + .02),
                                                   (d, -max(e, HALF - .10) if top > .35 else .08 - HALF, max(BUNK + .1, z - .12)), (d, -HALF + .06, BUNK)], .014, 6, flat=.35)
    else:
        boxes.append((.2, L, .45, 0, BUNK))
    return s.finish(boxes)


def sizes(v):
    """The thinnest and the thickest log, metres."""
    lo, hi = v.log_thin, v.log_thick
    if v.wood == "poles":                                                                   # poles are thin when nobody says
        lo, hi = lo or (min(12, hi) if hi else 12), hi or max(18, lo or 0)
    lo, hi = lo or min(20, hi or 20), hi or max(35, lo or 0)
    return min(lo, hi) / 100, max(lo, hi) / 100


def load(v, x0, x1, h, k, of):
    """Stack ``k`` from ``x0`` to ``x1`` -> (parts, its height, half its width)."""
    half, high, seed = HALF - .115, h * .90 * (v.fill or 100) / 100, int(v.pile or 1) * 10 + k
    if v.wood == "beams":
        lo, hi = sizes(v)
        wide = hi if v.log_thick else .20
        return *T.beams(x0, x1, half, high, wide, v.level, v.state, seed), half
    if v.wood == "packs":
        return *T.packs(x0, x1, half, high, v.level, v.state, seed), half
    crook = CROOK[v.crook] if v.wood != "poles" or v.crook != "little" else .05
    lo, hi = sizes(v)
    lie = T.pile(half, max(high, hi * 1.35), lo, hi, v.wood, seed, crook)
    return T.draw(lie, x0, x1, v.level, v.state, crook, half, share=1 / of), T.top_of(lie), half


def _check(v, lay):
    need = .45 + (v.log_long or 5.0) - OUT
    if v.cargo == "logs" and v.length < need - 1e-6:
        return ((f"Logs of {v.log_long or 5.0:g} m need a body of at least {need:.2f} m", ("body_length", "body_log_long")),)
    return ()


MORE = "More of the body"
def needed(v):
    """The bed its logs need: short ones lie in two stacks."""
    long = v.log_long or 5.0
    n = int(v.stacks or (2 if long <= 3.2 else 1))
    return round(min(9.0, n * (long + .15) + .45), 2)


MODULE = Body("timber", "Timber, with stakes", make, weight=2, version=2, length=(4.4, 9.0, .05, 5.7), asks=("bed",), usual=GUARDED, gives=("open", "timber"), check=_check,
              fields=(Field("look", "Stakes", (Option("steel", "Steel, painted", 2), Option("alu", "Aluminium", 2))), Number("stake_height", "Stake height", 1.40, 2.60, .10),
                      Field("cargo", "On it", (Option("logs", "Timber", 3), Option("empty", "Empty", 2))),
                      Field("wood", "Wood", tuple(Option(i, n, w) for (i, n), w in zip(WOODS, (6, 3, 1, 1, 1, .5, .5, .5, .5)))),
                      Number("log_long", "Log length", 2.0, 7.0, .5), Number("log_thin", "Thinnest log", 8, 80, 1, "cm"), Number("log_thick", "Thickest log", 8, 80, 1, "cm"),
                      Number("fill", "How full", 10, 100, 5, "%"), Field("state", "The wood is", (Option("fresh", "Freshly cut", 6), Option("dry", "Dry and grey", 1), Option("snow", "Under snow", .2))),
                      Field("crook", "Logs are", (Option("little", "Slightly bent", 6), Option("straight", "Straight", 2), Option("crooked", "Crooked", 1)), group=MORE),
                      Number("stacks", "Stacks", 1, 3, 1, "", group=MORE), Number("pile", "Another pile", 1, 99, 1, "", group=MORE),
                      Number("pairs", "Pairs of stakes", 2, 9, 1, "", group=MORE), Field("spread", "Stakes stand", (Option("stacks", "Under the stacks", 6), Option("even", "Evenly along the bed", 1)), group=MORE),
                      Field("front", "Wall behind the cab", (Option("bars", "High, with bars", 6), Option("sheet", "High, closed", 1), Option("low", "Low", 1), Option("none", "None", .5)), group=MORE)),
              was={"logs": {"short": {"log_long": 3.0, "length": 6.8}, "long": {"log_long": 5.0, "length": 6.8}}}, grows=needed,
              says=lambda v: {"log_long": 5.0, "log_thin": round(100 * sizes(v)[0]), "log_thick": round(100 * sizes(v)[1]), "fill": 100, "stake_height": 2.0, "stacks": len(bunks(v)[1]), "pairs": len(bunks(v)[0]), "pile": 1},
              reach=lambda v: max(0.0, max(b for _a, b in bunks(v)[1]) - v.length) if v.cargo == "logs" else 0.0,
              high=lambda v: BUNK + max((v.stake_height or 2.0) + .02, min((v.stake_height or 2.0) + .10, 2.3)), mass=lambda v: .7 + .22 * v.bed, least=lambda v: 5.0,
              floor=lambda v: Floor(BUNK, -.15, -v.length, 2 * HALF - .3, tuple((-round(d, 3), k * .9) for d in bunks(v)[0] for k in (1, -1)), 2.5))
