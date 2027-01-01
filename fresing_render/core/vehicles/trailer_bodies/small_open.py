"""Open bodies behind a car (task 0884i): the box with its boards, tarpaulin or lid; the car trailer; the one for a small excavator; rails for motorcycles.
Real sizes: tasks/0884/REF-trailers.md i. x = 0 the bed's front edge, z = 0 its top."""
from __future__ import annotations

import math

import numpy as np

from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench, revolve
from ..trailer_chassis.small import winch
from ..trailer_frame import Body
from . import _small as K, _tools as G

OWN = (("own_floor", "It stands on the light frame without a floor"),)
_opt = lambda i, label, *o: Field(i, label, tuple(Option(*q) for q in o))                              # noqa: E731


# --------------------------------------------------------------------------------------------- the open box
def _hood_high(v):
    return {"none": 0.0, "flat": .035, "high": max(.95, v.height + .75), "mesh": v.height + .62, "lid": .10}[v.top]


def car_box(v):
    s = Bench(v, zone=1)
    L, w, h = v.long, v.wide / 2, v.height
    look = {"alu": "alu", "steel": "galv", "wood": "plywood"}[v.look]
    s.box("BOX FLOOR", "plywood", (.01, L - .01), (-w + .01, w - .01), (-.004, .012), .002, 0)
    planks = {"alu": max(1, round(h / .175)), "steel": 1, "wood": 1}[v.look]
    for d in (.028, L - .028):                                        # corner posts
        s.box("BOX POST", "galv", (d - .024, d + .024), (w - .044, w + .002), (-.06, h + .004), .006, both=True)
    for q, n in ((1, "board_l"), (-1, "board_r")):
        G.board(s, n, .055, L - .055, q * w, .014, h - .014, look, planks, thick=.025)
        if v.look == "steel" and s.near:                              # pressed lines in the sheet
            for z in (h * .33, h * .66):
                s.box("BOARD RIB", "galv", (.10, L - .10), K.span(q, w - .004, w + .008), (z - .022, z + .022), .008, node=n)
    G.end_board(s, "board_f", .030, 2 * w - .10, .014, h - .014, look, planks, far=172.0)
    G.end_board(s, "board_rear", L - .004, 2 * w - .10, .014, h - .014, look, planks)
    if s.near:
        for d in np.linspace(.35, L - .35, max(2, round(L / .7))):    # hooks for the net and the straps
            s.tube("ROPE HOOK", "galv", [(d, w + .001, -.01), (d, w + .024, -.015), (d, w + .024, .012)], .005, 6, both=True)
    if v.filled != "none":
        G.heap(s, .06, L - .06, w - .035, h * .72, h * 1.18 if v.top != "flat" else h * .95, v.filled, peaks=1 if L < 2.6 else 2, lumps=.03)
    if v.top == "flat":
        s.box("TARP FLAT", "tarp", (-.012, L + .012), (-w - .010, w + .010), (h - .11, h + .012), .018, 2)
        for d in np.arange(.15, L - .05, .34) if s.near else ():      # rubber loops down to the hooks
            s.box("TARP LOOP", "black", (d - .010, d + .010), (w + .010, w + .016), (h - .24, h - .07), .002, 0, both=True)
    elif v.top == "high":
        K.hood(s, -.010, L + .010, 2 * w + .024, h - .12, _hood_high(v), r=.09)
        s.box("TARP WINDOW", "tarp", (L + .004, L + .012), (-.30, .30), (_hood_high(v) - .52, _hood_high(v) - .20), .003, 0)
    elif v.top == "mesh":
        z0, z1, t = h + .01, _hood_high(v), .005
        for a, b, y in ((.03, L - .03, w - .022), (.03, L - .03, -w + .022)):
            for z in np.linspace(z0 + .015, z1 - .015, max(3, round((z1 - z0) / (.10 if s.near else .3)))):
                s.tube("MESH WIRE", "galv", [(a, y, z), (b, y, z)], t if .1 < z - z0 < z1 - z0 - .1 else .011, 5 if s.near else 3)
            for d in np.linspace(a, b, max(3, round((b - a) / (.10 if s.v.close else .20 if s.near else .8)))):
                s.tube("MESH WIRE", "galv", [(d, y, z0), (d, y, z1)], t if a + .02 < d < b - .02 else .013, 5 if s.near else 3)
        for d in (.03, L - .03):
            for z in np.linspace(z0 + .015, z1 - .015, max(3, round((z1 - z0) / (.10 if s.near else .3)))):
                s.tube("MESH WIRE", "galv", [(d, -w + .022, z), (d, w - .022, z)], t if .1 < z - z0 < z1 - z0 - .1 else .011, 5 if s.near else 3)
            for y in np.linspace(-w + .1, w - .1, max(3, round(2 * w / (.10 if s.v.close else .20 if s.near else .8)))):
                s.tube("MESH WIRE", "galv", [(d, y, z0), (d, y, z1)], t, 5 if s.near else 3)
    elif v.top == "lid":                                              # aluminium, hinged at the front, on two gas struts
        s.box("BOX LID", "alu", (-.005, L + .02), (-w - .012, w + .012), (h + .012, h + .055), .016, 2, node="lid")
        for d in np.linspace(.3, L - .3, 3) if s.near else ():
            s.box("LID RIB", "alu", (d - .05, d + .05), (-w + .05, w - .05), (h + .055, h + .066), .005, node="lid")
        s.box("LID LATCH", "black", (L + .018, L + .034), (-.06, .06), (h - .03, h + .03), .006, node="lid")
        s.m.doors["lid"] = G.Door((s.x(0), 0, h + .012), "y", -58.0)
    top = h + _hood_high(v) if v.top in ("flat", "lid") else max(h, _hood_high(v))
    return s.ready([(0, L, w, 0, top)])


_BOARDS = {"board_f": "Front board", "board_l": "Side board, left", "board_r": "Side board, right", "board_rear": "Rear board", "lid": "Lid"}
_BOX_AWAY = {("box_open", "rear"): {"board_rear": 1.0}, ("box_open", "both"): {"board_f": 1.0, "board_rear": 1.0}, ("box_open", "lid"): {"lid": 1.0}}


# --------------------------------------------------------------------------------------------- the car trailer
def _tracks(v):
    """(middle of a track, its width)."""
    m = min(.72, v.wide / 2 - .30)
    return m, .50 if v.deck == "tracks" else 2 * (v.wide / 2 - .06)


def car_tracks(v):
    s = Bench(v, zone=1)
    L, w = v.long, v.wide / 2
    y, k = _tracks(v)
    if v.deck == "tracks":                                            # two of pressed steel with holes
        for q in (y, -y):
            s.box("TRACK", "galv", (.02, L - .01), (q - k / 2, q + k / 2), (-.004, .004), 0, 0)
            for e in (-k / 2, k / 2):
                s.box("TRACK EDGE", "galv", (.02, L - .01), (q + e - .008, q + e + .008), (-.04, .040), .004)
            for d in np.arange(.12, L - .06, .10 if v.close else .25) if s.near else ():
                for e in np.linspace(-k * .34, k * .34, 4):
                    s.add(revolve("TRACK HOLE", "dark", [(0, .0008), (.030, .0008), (.030, 0)], 10, "z").moved(t=(s.x(d + (.05 if e > 0 else 0)), q + e, .0045)))
    else:                                                             # closed with aluminium planks
        n = max(6, round(k / .20)) if s.near else 1
        for a, b in zip(np.linspace(-k / 2, k / 2, n + 1)[:-1], np.linspace(-k / 2, k / 2, n + 1)[1:]):
            s.box("DECK PLANK", "alu", (.02, L - .01), (a + .002, b - .002), (-.020, .006), .003)
    s.box("CAR RAIL", "alu", (0, L), (w - .030, w), (-.09, .075), .010, both=True)
    s.box("CAR RAIL", "alu", (0, .035), (-w + .03, w - .03), (-.09, .075), .010)
    for d in (.45, L * .5, L - .45) if s.near else ():                # eyes for the wheel straps
        s.tube("LASHING LUG", "steel", [(d - .04, w - .05, .0), (d - .04, w - .05, .045), (d + .04, w - .05, .045), (d + .04, w - .05, .0)], .007, 6, both=True)
    s.tube("WHEEL STOP", "galv", [(.40, y - .24, .0), (.30, y - .24, .20), (.30, y + .24, .20), (.40, y + .24, .0)], .020, 10, both=True)
    if v.winch == "yes":
        s.box("WINCH POST", "galv", (.09, .16), (-.04, .04), (-.06, .34), .008)
        winch(s, .12, 0, .40)
    share = {}
    n = min(2.1, L - .6)
    for q, i in ((y, "ramp_l"), (-y, "ramp_r")):
        share.update(K.slide_ramp(s, i, L - n, L - .02, q, -.060, min(.36, k), K.GROUND(v)))
    if v.spare == "yes":
        s.add([p.moved(t=(s.x(.20), .30, v.tyre_r + .02)) for p in _spare(s, v)])
    return s.ready([(0, L, w, -.08, .06)])


def _spare(s, v):
    """The spare wheel, standing at the front rail."""
    r, t, k = v.tyre_r, v.tyre_w, v.rim_r
    n = s.v.pick(32, 18, 8)
    return [revolve("SPARE TYRE", "rubber", [(k, -t / 2), (r * .93, -t / 2), (r, -t * .32), (r, t * .32), (r * .93, t / 2), (k, t / 2)], n, "x", closed=True),
            revolve("SPARE RIM", "rim", [(k, -t * .4), (k, t * .4), (k * .8, t * .3), (k * .6, t * .12), (0, t * .16), (0, t * .10), (k * .6, t * .06), (k * .78, t * .22)], n, "x")]


# --------------------------------------------------------------------------------------------- for a small excavator
def _ramp_high(v):
    return min(1.45, max(.85, (v.floor + .06) * 2.6))


def digger_bed(v):
    s = Bench(v, "galv", zone=1)
    L, w, h = v.long, v.wide / 2, v.height
    K.tread_floor(s, .02, L - .02, 2 * w - .04, .006, "galv")
    for q in (1, -1):                                                 # low sides, a rail on top
        s.box("PLANT SIDE", "body" if v.look == "painted" else "galv", (.024, L - .03), K.span(q, w - .010, w - .002), (-.02, h - .004), .002, 0)
        s.box("PLANT RAIL", "galv", (.0, L), K.span(q, w - .045, w + .002), (h - .045, h), .008)
        for d in np.linspace(.03, L - .03, max(3, round(L / .62))):
            s.box("PLANT POST", "galv", (d - .022, d + .022), K.span(q, w - .040, w - .004), (-.05, h - .01), .004)
        for d in np.linspace(.55, L - .55, 3) if s.near else ():
            s.tube("LASHING LUG", "steel", [(d - .045, q * (w - .055), .0), (d - .045, q * (w - .055), .055), (d + .045, q * (w - .055), .055), (d + .045, q * (w - .055), .0)], .009, 6)
    s.box("PLANT RAIL", "galv", (.0, .045), (-w + .04, w - .04), (h - .045, h), .008)
    s.box("PLANT SIDE", "body" if v.look == "painted" else "galv", (.017, .028), (-w + .03, w - .03), (-.02, h - .004), .002, 0)
    a, b = .10, .52                                                   # the rest for the digger's bucket: between two posts over the drawbar's end
    if v.bucket == "yes":
        for y in (.23, -.23):
            s.side_plate("BUCKET REST", "body" if v.look == "painted" else "galv", [(a, .0), (b, .0), (b, .10), (a + .10, h + .22), (a, h + .22)], (y - .005, y + .005), both=False)
        s.box("BUCKET REST", "galv", (a + .002, a + .012), (-.23, .23), (.02, h + .20), .002, 0)
        s.tube("BUCKET BAR", "steel", [(b - .06, -.24, .06), (b - .06, .24, .06)], .020, 10)
    for y, n in (((w * .5, "ramp_l"), (-w * .5, "ramp_r")) if v.gate == "two" else ((0, "ramp"),)):
        W = 2 * w - .05 if v.gate == "one" else .46
        if y:                                                         # (drawn in the middle, then moved to its side)
            k = len(s.m.parts)
            K.rear_ramp(s, n, L + .05, W, .0, _ramp_high(v), "galv", K.GROUND(v), mesh=True)
            s.m.parts[k:] = [p.moved(t=(0, y, 0)) for p in s.m.parts[k:]]
            q = s.m.doors[n]
            s.m.doors[n] = G.Door((q.pivot[0], y, q.pivot[2]), q.how, q.far, q.on)
        else:
            K.rear_ramp(s, n, L + .05, W, .0, _ramp_high(v), "galv", K.GROUND(v), mesh=True)
    if s.near:                                                        # rods that hold the ramp up
        for q in (1, -1):
            s.box("RAMP CATCH", "steel", (L - .05, L + .02), K.span(q, w - .035, w - .005), (.30 if h < .34 else h - .10, .36 if h < .34 else h - .04), .005)
    return s.ready([(0, L, w, -.05, h), (L, L + .05, w, 0, _ramp_high(v))])


# --------------------------------------------------------------------------------------------- motorcycles
def bike_rails(v):
    s = Bench(v, zone=1)
    L, w, n = v.long, v.wide / 2, int(v.rails)
    at = np.linspace(-(n - 1) / 2, (n - 1) / 2, n) * min(.62, (2 * w - .30) / max(1, n - .5))
    if v.deck == "closed":
        s.box("BED PLATE", "alu", (.02, L - .02), (-w + .01, w - .01), (-.006, .006), .002, 0)
        s.box("BED EDGE", "alu", (0, L), (w - .03, w), (-.06, .05), .008, both=True)
        s.box("BED EDGE", "alu", (0, .03), (-w + .03, w - .03), (-.06, .05), .008)
    for y in at:
        for q in (-.085, .085):
            s.box("BIKE RAIL", "galv", (.05, L), (y + q - .004, y + q + .004), (.0, .075), .002, 0)
        s.box("BIKE RAIL", "galv", (.05, L), (y - .085, y + .085), (.004, .010), .0, 0)
        for d, z in ((.10, .58), (.42, .36)):                         # the hoop the front wheel stands in
            s.tube("WHEEL HOOP", "galv" if v.look == "bare" else "body", [(d + .20, y - .10, .01), (d, y - .10, z), (d, y + .10, z), (d + .20, y + .10, .01)] if d < .2 else [(d, y - .10, .01), (d, y - .10, z), (d, y - .09, z), (d + .02, y - .10, .02)], .014, 8 if s.near else 4)
        if s.near:
            for q in (-.10, .10):
                s.tube("HOOP TIE", "galv", [(.10, y + q, .52), (.42, y + q, .34), (.62, y + q, .02)], .010, 6)
    for d in (.35, L - .35) if s.near else ():
        s.tube("LASHING LUG", "steel", [(d - .04, w - .06, .0), (d - .04, w - .06, .045), (d + .04, w - .06, .045), (d + .04, w - .06, .0)], .007, 6, both=True)
    K.slide_ramp(s, "ramp", L - min(1.7, L - .4), L - .02, 0.0, -.062, .24, K.GROUND(v))
    return s.ready([(0, L, w, -.06, .04)])


_RAMP = lambda name, label, *nodes: ((Field(name, label, (Option("up", "Up, for the road", 1), Option("down", "Down, to load", 0))),), {(name, "down"): {n: 1.0 for n in nodes}})      # noqa: E731
_CARS, _CARS_AWAY = _RAMP("loading", "Ramps", "ramp_l", "ramp_r", "ramp_l_out", "ramp_r_out")
_DIG, _DIG_AWAY = _RAMP("loading", "Ramps", "ramp", "ramp_l", "ramp_r")
_BIKE, _BIKE_AWAY = _RAMP("loading", "Ramps", "ramp", "ramp_out")
_OUT = {"ramp": "Ramp", "ramp_l": "Ramp, left", "ramp_r": "Ramp, right", "ramp_out": "Ramp, pulled out", "ramp_l_out": "Left ramp, pulled out", "ramp_r_out": "Right ramp, pulled out"}
_down = lambda v: v.loading == "down"                                  # noqa: E731
_lies = lambda v, n, z=.06: math.sqrt(max(.01, n * n - (v.floor - z) ** 2))      # noqa: E731
_names = lambda *n: {i: _OUT[i] for i in n}                            # noqa: E731

MODULES = (
    Body("small_box", "Open box with boards", G.opens(_BOX_AWAY)(car_box), weight=.4, asks=("long", "wide", "height"), height=(.28, .80, .01, .35), closed=False, dense=.45, within=.08, gives=("open",), needs=OWN,
         fields=(_opt("look", "Boards", ("alu", "Aluminium planks", 2), ("steel", "Galvanised sheet", 2), ("wood", "Brown plywood", 1)),
                 _opt("top", "On top", ("none", "Nothing", 3), ("flat", "A flat tarpaulin", 2), ("high", "A high tarpaulin", 2), ("mesh", "Mesh sides, for leaves and branches", 1), ("lid", "An aluminium lid", 1)),
                 Field("filled", "Loaded with", tuple(Option(*o) for o in G.FILLED[:-1]))),
         high=lambda v: max(v.height, _hood_high(v)) + (.05 if v.top == "mesh" else .02 if v.top != "lid" else 0) if v.top not in ("flat", "lid") else v.height + (.08 if v.box_open != "lid" else math.sin(math.radians(58)) * v.long + .10),
         states=(_opt("box_open", "Boards and lid", ("shut", "Shut", 1), ("rear", "Rear board down", 0), ("both", "Front and rear boards down", 0), ("lid", "Lid up", 0)),), away=_BOX_AWAY, special=lambda v: v.box_open != "shut",
         aside=lambda v: .02, back=lambda v: .10 if v.box_open in ("rear", "both") else .035, mass=lambda v: .05 + .02 * v.long, moving=_BOARDS),
    Body("car_tracks", "Bed for cars, with ramps under it", G.opens(_CARS_AWAY)(car_tracks), weight=.3, asks=("long", "wide", "floor", "tyre_r", "tyre_w", "rim_r"), closed=False, dense=.55, gives=("open", "cars"), needs=OWN,
         fields=(_opt("deck", "Floor", ("tracks", "Two tracks", 1), ("closed", "Closed, aluminium", 1)), _opt("winch", "Winch", ("yes", "Yes", 2), ("no", "No", 1)), _opt("spare", "Spare wheel", ("no", "None", 1), ("yes", "At the front", 1))),
         high=lambda v: .72 if v.spare == "yes" else .52 if v.winch == "yes" else .24, states=_CARS, away=_CARS_AWAY, special=_down, back=lambda v: _lies(v, min(2.1, v.long - .6)) + .02 if _down(v) else 0.0, mass=.18,
         usual={"edge": ()}, moving=_names("ramp_l", "ramp_r", "ramp_l_out", "ramp_r_out")),
    Body("digger_bed", "Bed for a small excavator", G.opens(_DIG_AWAY)(digger_bed), weight=.3, asks=("long", "wide", "height", "floor"), height=(.12, .45, .01, .20), closed=False, dense=.9, within=.10, gives=("open", "plant"), needs=OWN,
         fields=(_opt("look", "Sides", ("galvanised", "Galvanised", 1), ("painted", "Painted", 1)), _opt("gate", "Ramp", ("one", "One, as wide as the bed", 1), ("two", "Two narrow ones", 1)), _opt("bucket", "Rest for the bucket", ("yes", "Yes", 2), ("no", "No", 1))),
         high=lambda v: max(v.height + .24, _ramp_high(v)) if not _down(v) else v.height + .24, states=_DIG, away=_DIG_AWAY, special=_down, back=lambda v: _lies(v, _ramp_high(v), 0) + .08 if _down(v) else .07, mass=.28, moving=_names("ramp", "ramp_l", "ramp_r")),
    Body("bike_rails", "Rails for motorcycles", G.opens(_BIKE_AWAY)(bike_rails), weight=.3, asks=("long", "wide", "floor"), closed=False, dense=.35, gives=("open", "bikes"), needs=OWN,
         fields=(Field("rails", "Rails", (Option("2", "Two", 2), Option("1", "One", 1), Option("3", "Three", 1))), _opt("deck", "Floor", ("open", "Open, only the rails", 1), ("closed", "A closed plate", 1)), _opt("look", "Hoops", ("bare", "Galvanised", 1), ("painted", "Painted", 1))),
         high=lambda v: .60, states=_BIKE, away=_BIKE_AWAY, special=_down, back=lambda v: _lies(v, min(1.7, v.long - .4)) + .02 if _down(v) else 0.0, mass=.06, moving=_names("ramp", "ramp_out")),
)
