"""Low loaders (task 0884g): a low bed with wells for a digger's arm or for the wheels, a deep bed that pulls out, with a small bogie before it.

Real sizes (tasks/0884/REF-trailers.md, part g): 2.55 / 2.75 / 3.00 m wide, bed at 0.785 m (0.71 on the smallest tyres), lines 1.36 or 1.51 m apart, 2 – 8 of
them; deep beds 0.22 – 0.50 m thick, 1 – 3 lines in front, 2 – 6 behind; one or two pulls. x = 0 the king pin, z = 0 the road.
"""
from __future__ import annotations

import math

import numpy as np

from ..spec import Field, Option
from ..trailer_frame import Axle, Chassis, Deck, Lay
from ._heavy import LOOK, SMALL, TUBES2, bars, bolts, boom_well, edge, hoses, lines_under, over_axles, planks, spots, steel_deck, tubes
from ._kit import SIDE, Bench, plate

NOSE = lambda q: {"head_z": q.pin + .12, "lamp_z": q.pin + .12, "lamp_y": 1.13, "bar": True, "out": .04}                    # noqa: E731


# --------------------------------------------------------------------------------------------- the axles
def low_arm(v):
    """A line without anything across the middle: on each side two arms under the beam, a post the wheels turn about, a ram."""
    s = Bench(v, "body")
    z, up = v.tyre_r - .012, v.hang - .06
    y = (v.inner if v.twin else v.track) - v.tyre_w / 2 - .085
    if not v.near:
        s.box("AXLE POST", "body", (-.10, .10), (y - .30, y + .02), (.24, up), .0, 0, both=True)
        return s.ready()
    s.side_plate("ARM HOLDER", "body", [(-.24, up), (.24, up), (.17, .24), (-.17, .24)], (y - .30, y - .20))
    for h, k in ((.235, .15), (min(up - .05, z + .20), .11)):
        s.box("AXLE ARM", "castiron", (-k, k), (y - .24, y - .02), (h - .028, h + .028), .012, both=True)
    s.tube("AXLE POST", "castiron", [(0, y, .19), (0, y, min(up, z + .26))], .058, 14, both=True)
    s.tube("AXLE", "castiron", [(0, y, z), (0, v.track - .09, z)], .060, 12, both=True)
    if not v.many:
        s.tube("AXLE RAM", "black", [(.16, y - .15, up), (.14, y - .09, z + .02)], .046, 12, both=True)
        s.tube("AXLE RAM", "chrome", [(.14, y - .09, z + .02), (.13, y - .06, .27)], .030, 10, both=True)
        s.tube("STEER ROD", "steel", [(-.19, y - .02, z - .05), (-.19, y - .30, z - .05), (-.19, .06, z - .05)], .019, 8, both=True)
        s.box("STEER LEVER", "castiron", (-.22, 0), (y - .03, y + .03), (z - .075, z - .025), .008, both=True)
        s.tube("BRAKE CYLINDER", "black", [(-.10, y - .05, z + .17), (-.27, y - .05, z + .19)], .062, 12, both=True)
    return s.ready()


# --------------------------------------------------------------------------------------------- the low bed behind a neck with a deck
def lay_low(q):
    own, slope = q.own("frame", q.F), .55
    b = q.neck + (slope if own["slope"] == "slope" else 0.0)
    rear = q.whole - q.ahead + q.pull
    ax = q.group(rear)
    e0 = ax[0] - q.tyre.r - .30                                       # where the bed over the axles begins
    flat = e0 - q.pull - b
    c = round(b + max(.6, .52 * flat), 4)
    n = int(own.get("tubes") or 1)
    if e0 < b + .10:
        q.clash(f"The first wheels stand {b + .10 - e0:.2f} m too far ahead, under the neck: a longer bed, or fewer axles", "length", "overhang", "axles", "spacing", "neck")
    elif q.pull and flat < 2.2:
        q.clash(f"Between the neck and the axles are {max(0.0, flat):.2f} m of bed: to pull out it needs 2.20 m", "pull", "axles", "length", "neck")
    elif q.pull and q.pull / n > flat + 2.4:
        q.clash(f"One tube slides out {flat + 2.4:.1f} m at most here, not {q.pull / n:.1f} m", "pull", "frame_tubes", "length", "axles")
    g = boom_well(q) if own["boom"] == "well" else 0.0
    decks = [Deck(q.front_d, q.neck, q.neck_z, "neck"), Deck(b, rear, q.floor)]
    if q.pull:
        decks[1:] = [Deck(b, c, q.floor), Deck(round(c + q.pull, 4), rear, q.floor)]
    free = ((q.neck + .75, c), (round(c + q.pull, 4), rear - .35)) if q.pull else ((q.neck + .75, rear - .35),)
    return Lay(tuple(decks), rear, ax, free, split=(c,), seat=(round(b + .55, 4), round((ax[0] + ax[-1]) / 2, 4)), laid=(g, .50, round(b, 4)))


def low(v, open_wheels=False):
    s = Bench(v, "body")
    (g, zw, b), z, w, r, c, e, look = v.laid, v.floor, v.wide / 2, v.rear, v.joint[0], v.pull, v.build
    ax, e0 = v.axles, v.axles[0] - v.tyre_r - .30
    yb, lo, over = max(g / 2, .30) + .105, z - .34, z - .20            # the two beams: their middle, lower edge under the bed and over the axles
    zw = max(zw, z - .33)
    a = b - .30 if v.slope else b - .05
    back = [(r - .06, z - .03), (r - .06, over), (e0 + .35, over), (e0 - .05, lo)]
    if e:
        s.side_plate("BED BEAM", "body", [(a, z - .03), (c, z - .03), (c, lo), (a, lo)], (yb - .085, yb + .085), bevel=.006)
        s.side_plate("BED BEAM", "body", [(c + e, z - .03), *back, (c + e, lo)], (yb - .085, yb + .085), bevel=.006)
        s.box("BEAM MOUTH", "body", (c - .14, c + .015), (yb - .11, yb + .11), (lo - .025, z - .012), .010, both=True)
        tubes(s, c, e, int(v.tubes), lo + .012, z - .045, .085, (yb, -yb), .010, min(.45, e0 - c - e))
        hoses(s, c, c + e, .02, z - .12, [c + e * k / int(v.tubes) for k in range(1, int(v.tubes))])
        s.box("HOSE TRAY", "body", (c, c + e), (-.03, .11), (z - .30, z - .285), .003, 0)
    else:
        s.side_plate("BED BEAM", "body", [(a, z - .03), *back, (a, lo)], (yb - .085, yb + .085), bevel=.006)
    for p, q in ((b, c), (c + e, e0)) if e else ((b, e0),):
        for d in spots(p, q, .55, .06):
            s.box("CROSS BEARER", "body", (d - .030, d + .030), (-w + .05, w - .05), (z - .150, z - .046), .004)
        planks(s, p + .02, q, z, w - .086, mat="wood" if look != "new" else "plywood")
        edge(s, p, q, z, w, look)
        for d in ((p, p + .05), (q - .05, q)) if e else ((p, p + .05),):
            s.box("BED END", "body", d, (-w + .085, w - .085), (z - .16, z + .006), .008)
    s.box("BED END", "body", (e0 - .03, e0 + .03), (-w + .085, w - .085), (z - .10, z + .004), .006)
    over_axles(s, v, e0, r, ax, z, g, zw, yb, open_wheels, look)
    for d in ([(p + q) / 2 for p, q in zip(ax, ax[1:])] + [ax[-1] + v.tyre_r + .16]):
        if d < r - .15:
            s.box("CROSS MEMBER BEAM", "body", (d - .05, d + .05), (g / 2 + .02, w - .10), (z - .13, z - .018), .006, both=True)
            if g:
                s.box("CROSS MEMBER BEAM", "body", (d - .05, d + .05), (-g / 2, g / 2), (zw - .10, zw - .021), .004)
            else:
                s.box("CROSS MEMBER BEAM", "body", (d - .05, d + .05), (-.2, .2), (z - .13, z - .018), .004)
    for q in (1, -1):                                                 # along the beams, inside
        lines_under(s, a + .3, (c if e else e0) - .1, q * (yb - .087), z - .10)
        if e:
            lines_under(s, c + e + .1, e0 - .1, q * (yb - .087), z - .10)
    bolts(s, [(d + x, over + .03) for d in ax for x in (-.16, -.06, .06, .16)], yb + .084, yb + .100)
    if v.pack and v.bars:                                             # timbers: the load stands over the wheels
        s.box("LOAD TIMBER", "wood", (max(b + .02, min(v.bars) - .28), min(r - .02, max(v.bars) + .28)), (max(.42, g / 2 + .02), .70), (z + .002, z + v.pack), .008, both=True)
    if s.near:                                                        # the valves for the axles' height and steering, a lever each
        s.box("VALVE BOX", "black", (e0 - .62, e0 - .12), (w - .24, w - .05), (z - .36, z - .175), .015, 2)
        for k in range(4):
            s.box("VALVE LEVER", ("lens_red", "yellow_hose", "mark_green", "black")[k], (e0 - .55 + .11 * k, e0 - .53 + .11 * k), (w - .052, w - .025), (z - .29, z - .20), .003, 0)
    boxes = [(b, r, w, z - .16, z)] if not e else [(b, c, w, z - .16, z), (c + e, r, w, z - .16, z), (c, c + e, yb + .08, lo + .03, z - .06)]
    return s.ready(boxes)


def low_open(v):
    return low(v, True)


# --------------------------------------------------------------------------------------------- the deep bed
BOGIE = 1.0                              # the deck over the wheels of a deep loader


def _bogie_z(q):
    return max(BOGIE, round(2 * q.tyre.r - .012 + .19, 3))


def lay_deep(q):
    b0, p, n = q.neck, q.pitch, int(q.own("frame", q.F).get("tubes") or 1)
    over = q.N.id == "heavy"                                          # a neck that ends over the wheels
    if q.nf and not over:
        q.clash("Axles before the bed need the neck that ends over them: the one with the power pack", "axles_front", "front")
    if over and not q.nf:
        q.clash("That neck ends over axles before the bed: one line at least", "front", "axles_front")
    r = q.tyre.r
    front = tuple(round(b0 + r + .22 + k * p, 4) for k in range(q.nf))
    f1 = round(front[-1] + r + .20, 4) if front else b0
    d0 = round(f1 + (.75 if front else 0.0), 4)                       # the bed itself, between its slopes
    d1 = round(d0 + q.bed + q.pull, 4)
    ax = tuple(round(d1 + .60 + r + .16 + k * p, 4) for k in range(q.n))
    rear = round(ax[-1] + r + .30, 4)
    c = round(d0 + q.bed / 2, 4)
    if q.pull / n > q.bed - .8:
        q.clash(f"One tube slides out {q.bed - .8:.1f} m at most from a bed of {q.bed:.1f} m, not {q.pull / n:.1f} m", "pull", "bed", "frame_tubes")
    z = _bogie_z(q)
    bed = [Deck(d0, d1, q.floor, "bed")] if not q.pull else [Deck(d0, c, q.floor, "bed"), Deck(round(c + q.pull, 4), d1, q.floor, "bed")]
    decks = [*([Deck(b0, f1, z, "bogie")] if front else []), *bed, Deck(round(d1 + .60, 4), rear, z, "bogie")]
    return Lay(tuple(decks), rear, (*front, *ax), (), split=(c,), laid=(d0, d1, boom_well(q), f1))


def _bed(s, v, d0, d1, z, w, kind, look, ends=(True, True)):
    """A deep bed: flat; open at the sides for tracks; or two beams with nothing between them for a tank."""
    lo = max(.115, z - (.26 if kind == "flat" else .34))
    if kind == "vessel":
        s.box("BED SIDE BEAM", "body", (d0, d1), (w - .24, w), (lo, z + .06), .016, 2, both=True)
        for d in bars(v, d0, d1, 1.6, .35):                           # cross bars that slide to where they are needed
            s.box("BED CROSS BAR", "body", (d - .07, d + .07), (-w + .24, w - .24), (z - .11, z), .008)
            s.box("BAR SHOE", "steel", (d - .11, d + .11), (w - .25, w - .235), (z - .13, z + .03), .004, both=True)
        for d in spots(d0, d1, .95, .3) if s.near else ():
            s.box("LASHING POCKET", "dark", (d - .05, d + .05), (w - .003, w + .0015), (z - .06, z + .02), 0, 0, both=True)
    elif kind == "digger":
        s.box("BED SPINE", "body", (d0, d1), (.0 + .30, .56), (lo, z), .014, both=True)
        s.box("BED SPINE FLOOR", "steel", (d0 + .1, d1 - .1), (-.31, .31), (z - .09, z - .075), .002, 0)
        for d in spots(d0, d1, .72, .15):
            s.side_plate("BED ARM", "body", [(d - .045, z - .055), (d + .045, z - .055), (d + .035, lo + .04), (d - .035, lo + .04)], (.55, w - .10))
            s.box("BED CROSS BAR", "body", (d - .04, d + .04), (-.31, .31), (lo + .02, lo + .12), .004)
        s.box("TRACK BOARD", "wood", (d0 + .05, d1 - .05), (.62, w - .10), (z - .050, z), .004, 0, both=True)
        for y in np.linspace(.62, w - .10, 5)[1:-1] if s.near else ():
            s.box("FLOOR JOINT", "dark", (d0 + .06, d1 - .06), (y - .004, y + .004), (z, z + .0012), 0, 0, both=True)
        s.box("BED SIDE BAR", "body", (d0, d1), (w - .085, w), (z - .085, z + .012), .010, both=True)
    else:
        s.box("BED BEAM", "body", (d0, d1), (.34, .58), (lo, z - .045), .012, both=True)
        for d in spots(d0, d1, .62, .12):
            s.box("BED BEARER", "body", (d - .04, d + .04), (-w + .08, w - .08), (lo + .03, z - .046), .004)
        planks(s, d0 + .10, d1 - .10, z, w - .086, mat="wood")
        s.box("TRACK STRIP", "steel", (d0 + .10, d1 - .10), (.36, .56), (z - .006, z + .004), .002, 0, both=True)
        edge(s, d0, d1, z, w, look, min(.165, z - lo + .01))
    for there, a, b in ((ends[0], d0 - .02, d0 + .12), (ends[1], d1 - .12, d1 + .02)):
        if there:
            s.box("BED END", "body", (a, b), (-w + .10, w - .10), (lo - .01, z + .03), .012)
    return lo


def deep(v):
    s = Bench(v, "body")
    (d0, d1, g, f1), z, zb, w, r, look, kind, e, c = v.laid, v.floor, v.bogie_z, v.wide / 2, v.rear, v.build, v.kind, v.pull, v.joint[0]
    n0, back = v.front_lines, v.axles[v.front_lines:]
    yb, zw = g / 2 + .105, max(.70, zb - .32)
    if e:
        lo = _bed(s, v, d0, c, z, w, kind, look, (True, True))
        _bed(s, v, c + e, d1, z, w, kind, look, (True, True))
        ys = (w - .12, -w + .12) if kind == "vessel" else (.45, -.45)
        tubes(s, c, e, int(v.tubes), lo + .010, z - .050, .105, ys, .012, .30)
        hoses(s, c, c + e, .0, z - .10)
        s.box("HOSE TRAY", "body", (c, c + e), (-.05, .09), (lo + .02, lo + .035), .003, 0)
    else:
        lo = _bed(s, v, d0, d1, z, w, kind, look)
    # the bogie behind it: a slope up, a deck with a well for a digger's arm
    k = d1 + .60
    side = [(d1, lo), (d1 + .26, lo), (k + .10, .60), (r - .35, .64), (r - .06, zb - .24), (r - .06, zb - .03), (k, zb - .03), (d1, z + .03)]
    s.side_plate("BOGIE BEAM", "body", side, (yb - .085, yb + .085), bevel=.008)
    s.side_plate("BOGIE SLOPE", "body", [(d1, z + .03), (k, zb), (k, zb - .03), (d1, z - .01)], (g / 2 + .02, w - .05))
    if s.near:
        for j in range(5):                                            # strips on the slope: tracks climb it
            q = (j + .5) / 5
            s.box("GRIP STRIP", "galv", (d1 + .60 * q - .012, d1 + .60 * q + .012), (g / 2 + .06, w - .12), (z + .03 + (zb - z - .03) * q - .006, z + .03 + (zb - z - .03) * q + .010), 0, 0, both=True)
    over_axles(s, v, k, r, back, zb, g, zw, yb, False, look)
    for q in (1, -1):
        lines_under(s, k + .2, r - .4, q * (yb + .087), zb - .06)
    bolts(s, [(d + x, zb - .21) for d in back for x in (-.16, -.06, .06, .16)], yb + .084, yb + .100)
    s.box("MUD FLAP", "black", (r - .13, r - .12), (.80, w - .04), (.18, zb - .24), .003, both=True)
    far = [plate("w", "body", [(-d, h) for d, h in ((d1, lo), (d1, z), (k, zb), (r, zb), (r, zb - .24), (k + .1, .60))], SIDE, -w, w)]
    boxes = [(d0, d1, w, lo, z)]
    if n0:                                                            # the bogie before it, and the slope down to the bed
        b0 = v.neck
        s.box("FRONT BOGIE BEAM", "body", (b0 - .02, f1), (.36, .56), (.60, zb - .03), .012, both=True)
        s.box("STEEL DECK", "body", (b0, f1), (-w + .086, w - .086), (zb - .020, zb), .004, 0)
        edge(s, b0, f1, zb, w, look, .050)
        for d in (b0 + .001, f1 - .061):
            s.box("BOGIE END", "body", (d, d + .06), (-w + .086, w - .086), (zb - .12, zb + .004), .008)
        down = [(f1 - .05, zb - .02), (f1 + .02, zb - .02), (d0, z + .03), (d0, lo), (d0 - .24, lo), (f1 - .05, .62)]
        s.side_plate("FRONT SLOPE BEAM", "body", down, (.36, .56), bevel=.008)
        s.side_plate("FRONT SLOPE", "body", [(f1, zb), (d0, z + .03), (d0, z - .01), (f1, zb - .03)], (-w + .05, w - .05), both=False)
        boxes.append((b0, f1, w, .72, zb))
        far.append(plate("w", "body", [(-d, h) for d, h in ((f1, zb), (d0, z), (d0, lo), (f1, .62))], SIDE, -w, w))
    return s.ready(boxes, far)


def _marks_deep(q, d):
    if d < q.neck:
        return (q.pin + .12, .50)
    k = q.deck_at(d)
    return (k.z - .030 if k.z > .9 else k.z - .095, 0.0) if k else (q.floor + .02, 0.0) if not q.pull or not q.at.split[0] < d < q.at.split[0] + q.pull else (q.floor - .12, .56)


_SLOPE = Field("slope", "Down to the bed", (Option("slope", "A slope", 1), Option("wall", "A step", 1)))
_BOOM = Field("boom", "Between the wheels", (Option("well", "A well for a digger's arm", 2), Option("flat", "Closed", 1)))
_FLAT = Field("boom", "Between the wheels", (Option("flat", "Closed", 2), Option("well", "A well for a digger's arm", 1)))
_KIND = Field("kind", "The deep bed", (Option("flat", "Flat, with a floor", 3), Option("digger", "For tracks: open at the sides", 1), Option("vessel", "Two beams, open in the middle, for a tank", .5)))
_ASKS = ("neck", "rear", "floor", "wide", "axles", "tyre_r", "tyre_w", "pull", "joint", "laid", "bars", "pack")
_USUAL = {"body": "open", "guards": "none", "lamps": "small", "frame_paint": "body", "permit": "yes", "steering": "led"}
_NECK = {"neck": 2.90, "legs_at": 2.38, "neck_z": 1.33, "overhang": 1.05}
_LOW_MARKS = lambda q, d: ((q.deck_at(d).z - (.115 if q.deck_at(d).name == "neck" or d < q.at.axles[0] - q.tyre.r - .35 else .025), 0.0) if q.deck_at(d) else (q.floor - .20, .52) if q.pull and d > q.at.split[0] else (q.floor - .10, 0.0))      # noqa: E731,E501

MODULES = (
    Axle("low_arm", "Low axles, each pair of wheels on its own arms", low_arm, weight=.6, asks=("tyre_r", "tyre_w", "twin", "track", "inner", "hang", "many"), gives=("turns",), guards=False,
         track=lambda t, w: (round(min(t.y, w / 2 - t.w / 2 - .002) + max(0.0, (w - 2.57) / 2), 4), round(min(t.y, w / 2 - t.w / 2 - .002) + max(0.0, (w - 2.57) / 2) - t.twin, 4) if t.twin else 0.0)),
    Chassis("low_well", "Low bed that pulls out, a well between the wheels", low, weight=1, asks=_ASKS, fields=(_SLOPE, _BOOM, LOOK, TUBES2), lay=lay_low, numbers={"length": (9.0, 16.5, .01, 13.6), "floor": (.70, 1.10, .005, .84)}, fronts=("step",),
            axle=("low_arm",), tyres=SMALL, lines=(2, 8), over=.055, pull=(7.0, 5.0, .5), widens=.60, legs=lambda q: q.neck_z - .24, girder=.55, under=lambda q: q.floor - .34, out=.02, marks=_LOW_MARKS,
            nose=lambda q: {"head_z": q.neck_z - .06, "lamp_z": q.neck_z + .02, "lamp_y": 1.12}, gives=("floor", "low", "pulls", "boards"), usual={**_USUAL, **_NECK, "width": 2.75, "axles": 4, "spacing": 1.36}, tare=lambda q, n: 3.5 + .25 * q.whole + 1.4 * n),
    Chassis("low_wheels", "Low bed, the wheels in wells in the floor", low_open, weight=.7, asks=_ASKS, fields=(_SLOPE, _FLAT, LOOK, TUBES2), lay=lay_low, numbers={"length": (8.0, 16.5, .01, 13.0), "floor": (.66, 1.00, .005, .71)}, fronts=("step",),
            axle=("low_arm",), tyres=SMALL, lines=(2, 6), over=-.075, pack=lambda q: max(0.0, round(math.ceil((2 * q.tyre.r + .01 - q.floor) * 100) / 100, 3)), pull=(7.0, 5.0, .5), widens=.60, legs=lambda q: q.neck_z - .24, girder=.55, under=lambda q: q.floor - .34, out=.02, marks=_LOW_MARKS,
            nose=lambda q: {"head_z": q.neck_z - .06, "lamp_z": q.neck_z + .02, "lamp_y": 1.12}, gives=("floor", "low", "pulls", "boards", "wheel_wells"), usual={**_USUAL, **_NECK, "width": 2.55, "axles": 3, "spacing": 1.36}, tare=lambda q, n: 3.2 + .25 * q.whole + 1.4 * n),
    Chassis("deep_pull", "Deep bed that pulls out, axles before it too", deep, weight=1, asks=("neck", "bed", "floor", "wide", "rear", "bogie_z", "axles", "front_lines", "tyre_r", "tyre_w", "pull", "joint", "laid", "bars"), fields=(_KIND, LOOK, TUBES2), lay=lay_deep,
            numbers={"bed": (4.0, 13.0, .05, 7.5), "floor": (.24, .55, .005, .40)}, fronts=("goose_off", "goose", "heavy"), axle=("low_arm", "beam"), tyres=SMALL, lines=(2, 6), front_lines=(0, 4), over=.18, pull=(6.0, 5.0, .5), widens=.60, legs=lambda q: 1.05,
            girder=.51, under=lambda q: .12, out=.04, nose=NOSE, marks=_marks_deep, gives=("floor", "bed", "boards", "deep", "pulls", "front_steers"),
            usual={**_USUAL, "stand": "ram", "neck": 3.40, "legs_at": 2.42, "width": 2.75, "ahead": 1.15, "axles": 3, "spacing": 1.36, "floor": .40}, tare=lambda q, n: 5.0 + .75 * q.bed + 2.0 * (n + q.nf)),
)
