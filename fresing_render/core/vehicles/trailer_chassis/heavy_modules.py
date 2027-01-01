"""Heavy modules (task 0884g): 2 to 20 lines, one row or two side by side, on a neck or a drawbar; what lies between two groups of them; two girders.

Real sizes (tasks/0884/REF-trailers.md, part g): a row 3.00 m wide, lines 1.50 or 1.80 m apart, units of up to 8 lines, deck 1.175 +- 0.30 m, two rows 6.00 m;
between them a flat bed 0.25 / 0.30 m thick, a vessel bed 3 – 6 m wide 0.45 – 0.65 m, a spacer of 8 – 15 m that pulls out, a drum beam 0.455 m high and
0.90 m wide; two girders for a load 11 – 17 m long, 3.0 – 6.75 m wide. x = 0 the king pin or the eye, z = 0 the road.
"""
from __future__ import annotations

import math

import numpy as np

from ..modular import values
from ..spec import Field, Option
from ..trailer_frame import Chassis, Coupling, Deck, Front, Lay
from ._heavy import TUBES, bars, hoses, spots, tubes
from ._kit import SIDE, Bench, plate, revolve

HEAVY = 1.175                            # the deck of heavy modules, in the middle of their stroke
PACK = 2.4                               # a drawbar longer than this has a power pack on it
UNIT = 6                                 # lines of the longest unit that is drawn as one


def unit(s, d0, d1, z, w, y0=0.0, ahead=False, behind=False, sides=(1, -1), look="new"):
    """One module, ``w`` half its width: a spine, bent cross beams, the steel deck with its slots, oil pipes, eyes to couple the next one."""
    near = s.near
    Y = lambda a, b: (y0 + a, y0 + b)                                 # noqa: E731
    s.box("SPINE", "body", (d0 + .02, d1 - .02), Y(-.40, .40), (z - .545, z - .02), .014)
    s.box("DECK", "body", (d0 + .012, d1 - .012), Y(-w + .072, w - .072), (z - .024, z), .003)
    for q in (1, -1):
        if look == "new" or not near:
            s.box("DECK EDGE", "body", (d0 + .012, d1 - .012), Y(*sorted((q * (w - .072), q * w))), (z - .185, z + .001), .008)
        else:                                                         # older: an open channel with ribs
            s.box("DECK EDGE", "body", (d0 + .012, d1 - .012), Y(*sorted((q * (w - .050), q * (w - .038)))), (z - .200, z), 0, 0)
            for h in (z - .012, z - .200):
                s.box("DECK EDGE", "body", (d0 + .012, d1 - .012), Y(*sorted((q * (w - .074), q * w))), (h, h + .012), 0, 0)
            for d in spots(d0, d1, .375, .19):
                s.box("EDGE RIB", "body", (d - .006, d + .006), Y(*sorted((q * (w - .038), q * (w - .004)))), (z - .188, z - .012), 0, 0)
        for f in (.36, .62, .86) if near else ():
            s.box("DECK SLOT", "dark", (d0 + .12, d1 - .12), Y(q * w * f - .017, q * w * f + .017), (z, z + .0015), 0, 0)
    n = max(1, round((d1 - d0) / .75))
    places = np.linspace(d0, d1, n + 1) if s.v.level != "light" else ()
    for k, d in enumerate(places):
        a = min(max(d, d0 + .07), d1 - .07)
        for q in (1, -1):
            deep = .30 if k % 2 == 0 else .17                         # (over a line of wheels the beam is low)
            s.side_plate("CROSS BEAM", "body", [(a - .05, z - .024), (a + .05, z - .024), (a + .035, z - deep), (a - .035, z - deep)], sorted((y0 + q * .40, y0 + q * (w - .06))), both=False)
            if near and q in sides and k % (2 if s.v.close or len(s.v.axles) < 13 else 4) == 0:
                s.box("LASHING PLATE", "galv", (a - .055, a + .055), Y(*sorted((q * (w - .002), q * (w + .010)))), (z - .145, z - .045), .004)
                s.tube("LASHING RING", "steel", [(a - .03, y0 + q * (w + .012), z - .07), (a - .03, y0 + q * (w + .020), z - .135), (a + .03, y0 + q * (w + .020), z - .135), (a + .03, y0 + q * (w + .012), z - .07)], .009, 5)
    if near:
        for d in np.arange(d0 + .4, d1 - .2, .75) if s.v.close else ():         # clips; a valve for each line
            s.box("PIPE CLIP", "black", (d - .02, d + .02), Y(.402, .452), (z - .385, z - .165), .004)
            s.box("PIPE CLIP", "black", (d - .02, d + .02), Y(-.452, -.402), (z - .295, z - .165), .004)
            s.box("LINE VALVE", "castiron", (d + .12, d + .20), Y(-.47, -.402), (z - .42, z - .33), .010)
            s.tube("VALVE LEVER", "lens_red", [(d + .16, y0 - .47, z - .37), (d + .16, y0 - .50, z - .37), (d + .23, y0 - .50, z - .37)], .006, 6)
        for q, h, m, r in ((1, .20, "steel", .018), (1, .26, "steel", .018), (-1, .20, "steel", .018), (-1, .26, "steel", .018), (1, .33, "red_hose", .012), (1, .36, "yellow_hose", .012)):
            s.tube("OIL PIPE", m, [(d0 + .06, y0 + q * .425, z - h), (d1 - .06, y0 + q * .425, z - h)], r, 8)
    for there, d, k in ((ahead, d0, -1), (behind, d1, 1)):
        for y in (.30, -.30) if there and s.v.level != "light" else ():
            for h in (z - .43, z - .12):
                if s.v.close:
                    s.tube("COUPLING PIN", "galv", [(d + .02 * k, y0 + y - .07, h), (d + .02 * k, y0 + y + .07, h)], .030, 12)
                s.box("COUPLING EYE", "steel", (d - .03 * (k > 0) - .075 * (k < 0), d + .075 * (k > 0) + .03 * (k < 0)), Y(y - .045, y + .045), (h - .07, h + .07), .012)


def units(s, places, p, z, w, y0=0.0, sides=(1, -1), look="new"):
    """The lines ``places`` as units of at most ``UNIT`` lines, coupled. ``sides`` = those one sees: with rings."""
    n = len(places)
    k, at = -(-n // UNIT), 0
    for j in range(k):
        m = n // k + (j < n % k)
        unit(s, places[at] - p / 2, places[at + m - 1] + p / 2, z, w, y0, j > 0, j < k - 1, sides, look)
        at += m


def _stairs(s, r, z, w):
    """Two steps and a rail at the rear corner."""
    for k in range(2):
        s.box("DECK STEP", "galv", (r - .55, r - .10), (w - .001, w + .02), (z - .32 - .27 * k, z - .29 - .27 * k), .003)


# --------------------------------------------------------------------------------------------- one row or two
def _two(q):
    return q.own("frame", q.F).get("side") == "two"


def _rows(q):
    return (-q.width / 4, q.width / 4) if _two(q) else (0.0,)


def lay_rows(q):
    row = q.width / (2 if _two(q) else 1)
    if not 2.70 - 1e-6 <= row <= 3.0 + 1e-6:
        q.clash(f"A row of modules is 2.70 to 3.00 m wide, not {row:.2f} m", "width", "frame_side")
    if _two(q) and q.semi:
        q.clash("Two rows side by side are pulled by a drawbar, not by a neck", "frame_side", "coupling", "front")
    d0 = q.neck if q.semi else q.front_d
    ax = tuple(round(d0 + q.pitch / 2 + k * q.pitch, 4) for k in range(q.n))
    rear = round(ax[-1] + q.pitch / 2, 4)
    return Lay((Deck(round(d0, 4), rear, q.floor),), rear, ax, ())


def rows(v):
    s, z, ax, p = Bench(v, "body"), v.floor, v.axles, v.pitch
    w, r = v.wide / 2, v.rear
    a = ax[0] - p / 2
    if v.side == "two":
        for y in (w / 2, -w / 2):
            units(s, ax, p, z, w / 2 - .02, y, (1 if y > 0 else -1,), v.build)
        for d in spots(a, r, 1.5, .4):                                # what holds the two rows together
            s.box("ROW COUPLING", "steel", (d - .10, d + .10), (-.16, .16), (z - .16, z - .06), .010)
        boxes = [(a, r, w, z - .19, z), (a, r, w * .62, z - .5, z - .19)]
    else:
        units(s, ax, p, z, w, look=v.build)
        boxes = [(a, r, w, z - .19, z), (a, r, .42, z - .555, z - .19)]
    return s.ready(boxes)


# --------------------------------------------------------------------------------------------- between two groups
def lay_between(q):
    own, p = q.own("frame", q.F), q.pitch
    kind, n = own["kind"], int(own.get("tubes") or 1)
    b0 = q.neck if q.semi else q.front_d
    front = tuple(round(b0 + p / 2 + k * p, 4) for k in range(q.nf))
    e0 = b0 + q.nf * p
    e1 = e0 + q.bed + q.pull
    back = tuple(round(e1 + p / 2 + k * p, 4) for k in range(q.n))
    rear = round(back[-1] + p / 2, 4)
    if q.pull and kind != "spacer":
        q.clash("Only the spacer pulls out", "pull", "frame_kind")
    if q.pull / n > q.bed - 1.5:
        q.clash(f"One tube slides out {q.bed - 1.5:.1f} m at most from a spacer of {q.bed:.1f} m, not {q.pull / n:.1f} m", "pull", "bed", "frame_tubes")
    if kind == "drum" and q.L.make and q.L.rails(values(q.L, q.own("load", q.L), {})) > .40:
        q.clash(f"{q.L.label} stands on two skids beside the narrow beam: that one is for cable drums", "load", "frame_kind")
    if q.widen and kind != "vessel":
        q.clash("Only the two beams of the vessel bed stand further apart", "widen", "frame_kind")
    if kind == "spacer" and q.floor < 1.0:
        q.clash("The spacer lies as high as the modules: 1.00 m at least", "floor", "frame_kind")
    if kind != "spacer" and q.floor > .95:
        q.clash("A bed between modules lies low: at most 0.95 m", "floor", "frame_kind")
    lead = .30 if kind == "spacer" else 1.25
    c = round(e0 + q.bed / 2, 4)
    bed = [Deck(round(e0 + lead, 4), round(e1 - lead, 4), q.floor, "bed")]
    if q.pull:
        bed = [Deck(round(e0 + lead, 4), c, q.floor, "bed"), Deck(round(c + q.pull, 4), round(e1 - lead, 4), q.floor, "bed")]
    decks = (*([Deck(round(b0, 4), round(e0, 4), HEAVY, "bogie")] if q.nf else []), *bed, Deck(round(e1, 4), rear, HEAVY, "bogie"))
    return Lay(decks, rear, (*front, *back), (), split=(c,), laid=(round(e0, 4), round(e1, 4), lead))


def _swan(s, name, e0, e1, f, low, y, half, z=HEAVY):
    """A beam that comes down behind the first group and goes up again before the second."""
    out = [(e0 + .08, z), (e0 + .50, z), (e0 + 1.12, f), (e1 - 1.12, f), (e1 - .50, z), (e1 - .08, z), (e1 - .08, .62), (e1 - .40, .60), (e1 - .98, low), (e0 + .98, low), (e0 + .40, .60), (e0 + .08, .62)]
    for q in y:
        s.side_plate(name, "body", out, (q - half, q + half), both=False, bevel=.012)
    return out


def between(v):
    s, ax, p, z, f, kind = Bench(v, "body"), v.axles, v.pitch, HEAVY, v.floor, v.kind
    (e0, e1, lead), w, k = v.laid, v.wide / 2, v.front_lines
    if k:
        units(s, ax[:k], p, z, w, look=v.build)
    units(s, ax[k:], p, z, w, look=v.build)
    a, b, far = e0 + lead, e1 - lead, []
    boxes = [(ax[k] - p / 2, v.rear, w, z - .19, z), (ax[k] - p / 2, v.rear, .42, z - .55, z - .19)] + ([(ax[0] - p / 2, e0, w, z - .19, z)] if k else [])
    if kind == "spacer":
        lo = z - .52
        c = v.joint[0]
        if v.pull:
            s.box("SPACER", "body", (e0 + .08, c), (-.45, .45), (lo, f - .02), .016, 2)
            s.box("SPACER", "body", (c + v.pull, e1 - .08), (-.45, .45), (lo, f - .02), .016, 2)
            s.box("SPACER COLLAR", "body", (c - .22, c + .02), (-.49, .49), (lo - .04, f + .015), .012)
            tubes(s, c, v.pull, int(v.tubes), lo + .010, f - .040, .43, (0.0,), .035, .4)
            hoses(s, c, c + v.pull, .52, f - .22, [c + v.pull * j / int(v.tubes) for j in range(1, int(v.tubes))])
            parts = ((e0 + .10, c - .24), (c + v.pull + .02, e1 - .10))
        else:
            s.box("SPACER", "body", (e0 + .08, e1 - .08), (-.45, .45), (lo, f - .02), .016, 2)
            parts = ((e0 + .10, e1 - .10),)
        for q0, q1 in parts:
            for d in spots(q0, q1, 1.5, .25):
                s.side_plate("SPACER ARM", "body", [(d - .06, f), (d + .06, f), (d + .05, f - .20), (d - .05, f - .20)], (.44, w - .06))
                s.box("SPACER ARM PAD", "wood", (d - .09, d + .09), (-w + .06, w - .06), (f - .021, f), .003, 0)
        boxes.append((e0, e1, .45, lo, f))
    elif kind == "drum":
        low = f - .455
        side = _swan(s, "DRUM BEAM", e0, e1, f - .005, max(.16, low), (.30, -.30), .15)
        s.box("DRUM BEAM FLOOR", "body", (a, b), (-.16, .16), (f - .06, f - .045), .002, 0)
        for d in spots(a, b, 1.2, .2):
            s.box("DRUM BEAM RIB", "body", (d - .02, d + .02), (-.16, .16), (max(.16, low) + .02, f - .06), 0, 0)
        for d in (e0 + .10, e1 - .36):
            s.box("BEAM HEAD", "body", (d, d + .26), (-w + .3, w - .3), (.66, z - .01), .015)
        far = [plate("w", "body", [(-d, h) for d, h in side], SIDE, -.45, .45)]
    elif kind == "vessel":
        W = (v.wide + v.widen) / 2
        side = _swan(s, "VESSEL BEAM", e0, e1, f, max(.15, f - .50), (W - .16, -W + .16), .16)
        for d in (e0 + .10, e1 - .46):
            s.box("BEAM HEAD", "body", (d, d + .36), (-W + .02, W - .02), (.66, z - .01), .018, 2)
        for d in bars(v, a, b, 1.7, .3):
            s.box("BED CROSS BAR", "body", (d - .09, d + .09), (-W + .32, W - .32), (f - .16, f), .010)
            s.box("BAR SHOE", "steel", (d - .14, d + .14), (W - .335, W - .318), (f - .19, f + .05), .004, both=True)
        far = [plate("w", "body", [(-d, h) for d, h in side], SIDE, -W, W)]
    else:
        low = max(.13, f - .30)
        side = _swan(s, "BED BEAM", e0, e1, f - .045, low, (.95, -.95), .14)
        s.box("BED SPINE", "body", (e0 + 1.05, e1 - 1.05), (-.22, .22), (low, f - .046), .012)
        for d in (e0 + .10, e1 - .46):
            s.box("BEAM HEAD", "body", (d, d + .36), (-w + .2, w - .2), (.66, z - .01), .018, 2)
        for d in spots(a, b, .75, .10):
            s.box("BED BEARER", "body", (d - .05, d + .05), (-w + .08, w - .08), (low + .04, f - .046), .005)
        s.box("BED FLOOR", "wood", (a, b), (-w + .09, w - .09), (f - .045, f), .003, 0)
        s.box("BED EDGE", "body", (a - .06, b + .06), (w - .09, w), (f - .17, f + .008), .012, both=True)
        for d in (a - .06, b):
            s.box("BED END", "body", (d, d + .06), (-w + .09, w - .09), (f - .17, f + .006), .008)
        for y in np.linspace(-w + .09, w - .09, 13)[1:-1] if s.near else ():
            s.box("FLOOR JOINT", "dark", (a + .002, b - .002), (y - .004, y + .004), (f, f + .0012), 0, 0)
        for d in spots(a, b, 1.1, .3) if s.near else ():
            s.box("LASHING POCKET", "dark", (d - .06, d + .06), (w - .004, w + .0015), (f - .125, f - .040), 0, 0, both=True)
        far = [plate("w", "body", [(-d, h) for d, h in side], SIDE, -w, w)]
    return s.ready(boxes, far)


# --------------------------------------------------------------------------------------------- the load between two girders
GIRDER = .42                             # how wide one of the girders is


def _load_wide(q):
    c = q.carried()
    return c[1] if c else 3.0


def follow_girder(q) -> dict:
    """The girders stand close beside what hangs between them."""
    return {"widen": max(0.0, math.ceil((_load_wide(q) + .30 + 2 * GIRDER - q.width) * 10 - 1e-6) / 10)}


def lay_girder(q):
    p, b0 = q.pitch, q.neck if q.semi else q.front_d
    front = tuple(round(b0 + p / 2 + k * p, 4) for k in range(q.nf))
    if not q.nf:
        q.clash("The girders stand on modules at both ends: at least four lines at the front", "axles_front", "frame")
    e0 = b0 + q.nf * p
    e1 = e0 + q.bed + 3.2                                             # the girders come down before the bed and go up behind it
    back = tuple(round(e1 + p / 2 + k * p, 4) for k in range(q.n))
    rear = round(back[-1] + p / 2, 4)
    free = q.width + q.widen - 2 * GIRDER
    if _load_wide(q) > free + 1e-6:
        q.clash(f"Between the girders {free:.2f} m are free, the load is {_load_wide(q):.2f} m wide", "widen", "load", "load_width")
    return Lay((Deck(round(b0, 4), round(e0, 4), HEAVY, "bogie"), Deck(round(e0 + 1.6, 4), round(e1 - 1.6, 4), q.floor, "bed"), Deck(round(e1, 4), rear, HEAVY, "bogie")), rear, (*front, *back), (),
               laid=(round(e0, 4), round(e1, 4), round(sum(front) / max(1, len(front)), 4), round(sum(back) / len(back), 4)))


def girder(v):
    s, ax, p, z, f = Bench(v, "body"), v.axles, v.pitch, HEAVY, v.floor
    (e0, e1, m0, m1), w, W, k = v.laid, v.wide / 2, (v.wide + v.widen) / 2, v.front_lines
    units(s, ax[:k], p, z, w, look=v.build)
    units(s, ax[k:], p, z, w, look=v.build)
    top, low, head = f + 2.35, f - .22, z + .95                       # the girder: its upper and lower chord in the middle, its ends over the modules
    up = [(m0 - .5, head), (m0 + .9, head + .25), (e0 + 1.4, top), (e1 - 1.4, top), (m1 - .9, head + .25), (m1 + .5, head)]
    down = [(m0 - .5, z + .42), (e0 - .1, z + .42), (e0 + 1.4, low), (e1 - 1.4, low), (e1 + .1, z + .42), (m1 + .5, z + .42)]
    n = max(4, 2 * round((e1 - e0 - 2.8) / 3.4)) if v.level != "light" else 4
    for y in (W - GIRDER / 2, -W + GIRDER / 2):
        for line in (up, down):                                       # two chords, boxes welded from plates
            s.side_plate("GIRDER CHORD", "body", [*[(d, h + .15) for d, h in line], *[(d, h - .15) for d, h in line[::-1]]], (y - GIRDER / 2, y + GIRDER / 2), both=False, bevel=.012)
        for d0, d1, q0, q1 in ((m0 - .5, m0 + .15, z + .42, head), (m1 - .15, m1 + .5, z + .42, head)):
            s.box("GIRDER END", "body", (d0, d1), (y - GIRDER / 2 + .01, y + GIRDER / 2 - .01), (q0, q1), .015)
        at = np.linspace(e0 + 1.5, e1 - 1.5, n + 1)
        for j, d in enumerate(at):
            s.box("GIRDER POST", "body", (d - .09, d + .09), (y - .13, y + .13), (low + .14, top - .14), .010)
            if j < n:
                d1 = at[j + 1]
                q = ((d + .06, low + .15), (d1 - .06, top - .15)) if j % 2 else ((d + .06, top - .15), (d1 - .06, low + .15))
                s.tube("GIRDER BRACE", "body", [(q[0][0], y, q[0][1]), (q[1][0], y, q[1][1])], .075, v.pick(12, 8, 4))
        for d0, h0, d1, h1 in ((m0 + 1.0, z + .55, e0 + 1.42, top - .15), (m1 - 1.0, z + .55, e1 - 1.42, top - .15)):
            s.tube("GIRDER BRACE", "body", [(d0, y, h0), (d1, y, h1)], .085, v.pick(12, 8, 4))
    for m in (m0, m1):                                                # a turntable on each group, a cross beam from girder to girder
        s.add(revolve("TURNTABLE", "steel", [(0, 0), (.80, 0), (.80, .07), (.72, .11), (0, .11)], v.pick(48, 40, 12), "z").moved(t=(s.x(m), 0, z + .001)))
        s.box("HEAD BEAM", "body", (m - .45, m + .45), (-W + GIRDER, W - GIRDER), (z + .11, z + .62), .02, 2)
        s.box("LIFT CYLINDER BOX", "body", (m - .30, m + .30), (W - GIRDER - .5, W - GIRDER - .02), (z + .60, head + .05), .02, both=True)
    for d in bars(v, e0 + 1.6, e1 - 1.6, 2.4, .5):                     # the bars the load stands on
        s.box("LOAD BAR", "body", (d - .15, d + .15), (-W + GIRDER, W - GIRDER), (f - .24, f), .014)
        s.box("LOAD BAR PIN", "steel", (d - .06, d + .06), (W - .001, W + .03), (f - .16, f - .04), .010, both=True)
    s.box("POWER PACK", "black", (v.rear - 1.35, v.rear - .15), (-w + .25, -w + 1.20), (z + .002, z + .80), .035, 2)
    s.box("POWER PACK GRILLE", "dark", (v.rear - 1.20, v.rear - .30), (-w + .242, -w + .252), (z + .16, z + .64), .004, 0)
    far = [plate("w", "body", [(s.x(d), h) for d, h in (*[(d, h + .15) for d, h in up], *[(d, h - .15) for d, h in down[::-1]])], SIDE, y - GIRDER / 2, y + GIRDER / 2) for y in (W - GIRDER / 2, -W + GIRDER / 2)]
    return s.ready([(ax[0] - p / 2, e0, w, z - .5, z), (e1, v.rear, w, z - .5, z)], far)


# --------------------------------------------------------------------------------------------- the drawbar
def module_bar(v):
    """A straight drawbar that steers the lines behind it, a power pack over it."""
    s = Bench(v, "body")
    z, L, f = v.pin, v.bar_long, HEAVY
    y = min(1.05, .36 * v.wide)
    s.add(revolve("EYE", "steel", [(.030, -.045), (.075, -.045), (.075, .045), (.030, .045)], 24, "z", closed=True).moved(t=(0, 0, z)))
    s.box("EYE HEAD", "body", (.055, .36), (-.075, .075), (z - .075, z + .075), .015, 2)
    for q in (1, -1):
        s.tube("DRAWBAR", "body", [(.30, q * .05, z), (L - .60, q * y * .72, z), (L - .16, q * y, f - .34), (L + .01, q * y, f - .34)], .080, 10)
    if v.level != "light":
        s.tube("DRAWBAR BRACE", "body", [(L * .62, -y * .50, z), (L * .62, y * .50, z)], .055, 8)
    s.box("DRAWBAR HEAD", "body", (L - .16, L + .012), (-y - .16, y + .16), (f - .50, f - .19), .012)
    if v.level != "light":
        s.tube("STEER RAM", "chrome", [(L * .35, .0, z + .13), (L - .30, .30, f - .30)], .035, 10)
    s.tube("STEER RAM", "black", [(L * .35, .0, z + .13), (L * .62, .13, z + .16)], .055, 12)
    if L > PACK:                                                      # the motor and the pumps, on a frame over the drawbar
        full = v.level != "light"
        s.box("POWER PACK FRAME", "body", (L - 1.35, L - .02), (-.62, .62), (f - .10, f - .02), .010)
        for q in (1, -1) if full else ():
            s.box("POWER PACK FRAME", "body", (L - 1.32, L - 1.20), (q * .30 - .05, q * .30 + .05), (z + .05, f - .10), .008)
        s.box("POWER PACK", "black", (L - 1.32, L - .06), (-.58, .58), (f - .02, f + .82), .04, 2)
        s.box("POWER PACK GRILLE", "dark", (L - 1.18, L - .20), (.572, .588), (f + .12, f + .66), .004, 0, both=True)
        if full:
            s.tube("POWER PACK PIPE", "castiron", [(L - .30, .30, f + .80), (L - .30, .30, f + 1.02), (L - .24, .30, f + 1.07)], .032, 10)
    for k, (y1, m) in enumerate(((-.10, "red_hose"), (0, "black"), (.10, "yellow_hose")) if s.near else ()):
        s.tube("DRAWBAR HOSE", m, [(-.10, y1, z + .24), (.05, y1, z + .15), (.35, y1 * .6, z + .11), (L * .5, y1 * .6 - .10, z + .11), (L - .5, y1 * .6 - .2, z + .12), (L - .14, y1 * .6 - .2, f - .30)], .012, 6)
    return s.ready([(.1, L, .5, z - .08, z + .08)] + ([(L - 1.32, L - .06, .58, f - .02, f + .82)] if L > PACK else []))


def _marks_between(q, d):
    k = q.deck_at(d)
    if k and k.z > 1.0 and k.name == "bogie":
        return (HEAVY - .10, 0.0)
    kind = q.own("frame", q.F).get("kind")
    if d < q.neck:
        return (q.pin + .12, .50)
    if kind == "spacer":
        return (q.floor - .32, .45)
    return (q.floor - .10, 0.0) if kind == "flat" else (q.floor - .10, 0.0) if kind == "vessel" else (q.floor - .20, .45)


_LOOK = Field("build", "How it is built", (Option("new", "New: closed box edges", 3), Option("old", "Older: open channel edges with ribs", 1)))
_ONE_TWO = Field("side", "Rows", (Option("one", "One row", 3), Option("two", "Two rows side by side", 1)))
_BED = Field("kind", "Between the modules", (Option("flat", "A flat low bed", 3), Option("vessel", "Two beams for a tank or a vessel, open in the middle", 1), Option("spacer", "A long beam that pulls out", 1), Option("drum", "A narrow beam for cable drums", .5)))
_HEAVY_NOSE = lambda q: {"head_z": q.pin + .12, "lamp_z": q.pin + .12, "lamp_y": 1.13, "bar": True, "out": .04} if q.semi else {"lamp_z": HEAVY - .10}                    # noqa: E731
_USUAL = {"body": "open", "permit": "yes", "guards": "none", "lamps": "small", "ahead": lambda q: 1.10 if q.C.how == "fifth_wheel" else 3.20, "steering": "lines", "stand": "prop", "spacing": 1.50}
_ALL = {"axle": ("swing",), "tyres": ("215/75R17.5x2",), "over": .20, "over_pin": -1.0, "fronts": ("heavy", "bar_front"), "legs": lambda q: .66, "girder": .42, "out": .06, "nose": _HEAVY_NOSE, "weight": .3}

MODULES = (
    Coupling("module_bar", "Drawbar of heavy modules, it steers their lines", module_bar, weight=.2, asks=("pin", "bar_long", "wide"), how="drawbar", height=(.55, 1.05, .82), ahead=(2.0, 5.0, 3.20), fold=60.0, wide=(2.40, 6.0),
             needs=(("heavy_lines", "That drawbar is for heavy modules"),)),
    Front("bar_front", "Straight, behind the drawbar of the modules", None, weight=.2, couples=("module_bar",), stands=(), high=lambda q: HEAVY + 1.10 if -q.ahead > PACK else 0.0),
    Chassis("module_rows", "Heavy modules, one row or two side by side", rows, asks=("floor", "wide", "axles", "pitch", "rear"), fields=(_ONE_TWO, _LOOK), lay=lay_rows, numbers={"floor": (.90, 1.55, .005, HEAVY)}, lines=(2, 20), rows=_rows,
            under=lambda q: q.floor - .555, gives=("floor", "boards", "heavy_lines"), tare=lambda q, n: 3.6 * n * len(_rows(q)) + (4.5 if q.semi else 2.5),
            usual={**_USUAL, "width": lambda q: 6.0 if _two(q) else 3.0, "axles": 8}, marks=lambda q, d: (q.pin + .12, .50) if d < q.neck else (q.floor - .10, 0.0), **_ALL),
    Chassis("between", "Heavy modules with a bed or a beam between them", between, asks=("floor", "wide", "axles", "front_lines", "pitch", "rear", "pull", "joint", "laid", "widen", "bars"), fields=(_BED, TUBES, _LOOK), lay=lay_between,
            numbers={"bed": (6.0, 16.0, .1, 9.6), "floor": (.35, 1.40, .005, .55)}, lines=(2, 12), front_lines=(2, 12), pull=(12.0, 12.0, .5), widens=3.0, under=lambda q: .2, marks=_marks_between, gives=("floor", "bed", "boards", "deep", "walls", "own_wide", "pulls", "heavy_lines", "front_steers"),
            tare=lambda q, n: 3.6 * (n + q.nf) + (4.5 if q.semi else 2.5) + .85 * q.bed, usual={**_USUAL, "width": 3.0, "axles": 5, "axles_front": 3, "floor": lambda q: HEAVY if q.own("frame", q.F)["kind"] == "spacer" else .72 if q.own("frame", q.F)["kind"] == "drum" else .55}, **_ALL),
    Chassis("girders", "Two girders between heavy modules, the load hangs in them", girder, asks=("floor", "wide", "axles", "front_lines", "pitch", "rear", "laid", "widen", "bars"), fields=(_LOOK,), lay=lay_girder, follows=follow_girder,
            numbers={"bed": (8.0, 17.0, .1, 11.0), "floor": (.50, 1.60, .05, .55)}, lines=(4, 14), front_lines=(4, 14), widens=4.6, under=lambda q: .2, marks=lambda q, d: (q.pin + .12, .50) if d < q.neck else (HEAVY - .10, 0.0) if q.deck_at(d) and q.deck_at(d).name == "bogie" else (q.floor - .12, 0.0),
            top=lambda q: q.floor + 2.52, gives=("floor", "bed", "boards", "deep", "walls", "own_wide", "heavy_lines", "front_steers"), tare=lambda q, n: 3.6 * (n + q.nf) + (4.5 if q.semi else 2.5) + 38.0,
            usual={**_USUAL, "width": 3.0, "axles": 8, "axles_front": 8}, **{**_ALL, "weight": .1}),
)
