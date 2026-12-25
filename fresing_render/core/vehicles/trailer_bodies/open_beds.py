"""Bodies on open trailers (task 0884f): boards that fold down, bunks for timber, the two cranes of a side loader. x = 0 the bed's front edge, z = 0 its top."""
from __future__ import annotations

import math

import numpy as np

from ..spec import Field, Number, Option
from ..kit import FRONT
from ..trailer_chassis._kit import Bench, Door, plate
from ..trailer_frame import Body
from . import _tools as G


# --------------------------------------------------------------------------------------------- boards all round
def _bays(v):
    return max(1, round((v.long - .2) / 2.55))


def boards(v):
    """Fields of boards between posts that lift out; each field folds down on its own."""
    s = Bench(v, zone=1)
    L, w, h = v.long, v.wide / 2, v.height
    n, look = _bays(v), {"alu": "alu", "wood": "wood", "steel": "body"}[v.look]
    at = np.linspace(.13, L - .06, n + 1)
    for k, d in enumerate(at):
        s.box("BOARD POST", "body", (d - .04, d + .04), (w - .075, w - .002), (-.10, h + (.02 if v.look != "steel" else .0)), .010, both=True)
        if s.near:
            s.box("POST HEAD", "galv", (d - .030, d + .030), (w - .065, w - .012), (h + .005, h + .05), .006, both=True)
    s.box("FRONT WALL", look, (.02, .055), (-w + .05, w - .05), (.012, max(h, .9)), .006)
    for y in (-w + .06, 0, w - .06):
        s.box("FRONT WALL POST", "body", (.0, .075), (y - .04, y + .04), (-.05, max(h, .9) + .05), .010)
    planks = {"alu": max(2, round(h / .2)), "wood": max(2, round(h / .16)), "steel": 1}[v.look]
    for k in range(n):
        a, b = at[k] + .04, at[k + 1] - .04
        for y, side in ((w, "l"), (-w, "r")):
            G.board(s, f"board_{k + 1}{side}", a, b, y, .014, h, look, planks)
        if v.look == "steel" and s.near:                                 # pressed: upright ribs
            for d in np.arange(a + .2, b - .1, .35):
                for y, side in ((w, "l"), (-w, "r")):
                    s.box("BOARD RIB", "body", (d - .04, d + .04), (y - .004, y + .012) if y > 0 else (y - .012, y + .004), (.06, h - .06), .006, node=f"board_{k + 1}{side}")
    G.end_board(s, "board_rear", L - .012, 2 * w - .16, .014, h, look, planks)
    return s.ready([(0, L, w, 0, h)])


def _board_names(n=6):
    side = {"l": "left", "r": "right"}
    return {**{f"board_{k + 1}{q}": f"Drop board {k + 1}, {side[q]}" for k in range(n) for q in side}, "board_rear": "Drop board at the rear"}


_DOWN = {("boards", "left"): {f"board_{k + 1}l": 1.0 for k in range(6)}, ("boards", "all"): {n: 1.0 for n in _board_names()}}


# --------------------------------------------------------------------------------------------- bunks for timber
BUNK = .17


def _bays_of(v):
    if v.bays:
        return int(v.bays)
    return max(1, min(4, round((v.seat[1] - v.seat[0]) / 4.2)))


def bunks(v):
    """Pairs of stakes on beams across, two under each pile; a grid at the front keeps the logs from the cab."""
    s = Bench(v, "body")
    w, h, (a, b) = v.wide / 2, v.height, (v.seat[0] + v.ahead, v.seat[1] + v.ahead)
    n = _bays_of(v)
    pitch = (b - a) / n
    look = {"steel": "body", "alu": "alu"}[v.look]
    for k in range(n):
        for d in (a + pitch * (k + .22), a + pitch * (k + .78)):
            if v.pulled and v.pulled[0] - .15 < d < v.pulled[1] + .15:              # (nothing stands on the beams that slide: beside them)
                d = v.pulled[0] - .15 if d < sum(v.pulled) / 2 else v.pulled[1] + .15
            s.box("BUNK", look, (d - .07, d + .07), (-w + .02, w - .02), (.004, BUNK - .03), .012)
            s.box("BUNK GRIP", "steel", (d - .012, d + .012), (-w + .16, w - .16), (BUNK - .03, BUNK), .004)
            if s.near:
                for y in np.arange(-w + .2, w - .15, .10 if v.close else .3):   # teeth
                    s.box("BUNK TOOTH", "steel", (d - .012, d + .012), (y - .012, y + .012), (BUNK - .004, BUNK + .010), .003, 0)
                s.box("BUNK CLAMP", "steel", (d - .10, d + .10), (.36, .52), (-.05, .004), .006, both=True)
            foot = [(d - .06, .02), (d + .06, .02), (d + .038, h + BUNK), (d - .038, h + BUNK)]
            s.side_plate("STAKE", look, foot, (w - .085, w - .018), bevel=.006)
            if v.look == "steel" and s.near:
                s.side_plate("STAKE GUSSET", look, [(d - .055, .10), (d + .055, .10), (d + .02, .45), (d - .02, .45)], (w - .125, w - .085))
            if v.close:
                s.box("STAKE CAP", "black", (d - .042, d + .042), (w - .088, w - .015), (h + BUNK, h + BUNK + .012), .004, both=True)
                s.box("STRAP WINCH", "galv", (d - .05, d + .05), (w - .10, w - .02), (-.09, .0), .008, both=True)
    f = .06                                                            # the front: a frame with bars
    top = h + BUNK - .15
    s.box("FRONT GRID", look, (f - .04, f + .04), (w - .16, w - .06), (.0, top), .012, both=True)
    s.box("FRONT GRID", look, (f - .04, f + .04), (-w + .06, w - .06), (top - .08, top), .012)
    s.box("FRONT GRID", look, (f - .04, f + .04), (-w + .06, w - .06), (.004, .10), .010)
    for y in np.linspace(-w + .16, w - .16, 9 if s.near else 3)[1:-1]:
        s.box("FRONT GRID", look, (f - .02, f + .02), (y - .02, y + .02), (.08, top - .06), .004)
    for z in np.linspace(.1, top - .08, 5 if s.near else 2)[1:-1]:
        s.box("FRONT GRID", look, (f - .015, f + .015), (-w + .15, w - .15), (z - .02, z + .02), .004)
    return s.ready([(f - .04, f + .04, w - .06, 0, top), *((a + pitch * (k + q) - .07, a + pitch * (k + q) + .07, w - .02, 0, .16) for k in range(n) for q in (.22, .78))][:5])


# --------------------------------------------------------------------------------------------- the side loader's two cranes
P, E, T = (.66, .34), (-.80, 1.42), (.98, 2.16)          # (y, z) of the lower hinge, the elbow, the hook, folded; z = 0 the locks
OUT_LOW, OUT_UP = -88.0, 104.0
REACH = 1.12                             # how far the leg slides out


def _arm(s, name, a, b, d, wide, thick, node, material="body"):
    """A box arm between two hinges in the plane across the trailer."""
    (y0, z0), (y1, z1) = a, b
    L = math.hypot(y1 - y0, z1 - z0)
    u = np.array([y1 - y0, z1 - z0]) / L
    n = np.array([-u[1], u[0]])
    p = lambda f, g: tuple(np.array(a) + u * f * L + n * g)                                          # noqa: E731
    out = [p(-.05, thick * .5), p(.10, thick * .85), p(.45, thick), p(.92, thick * .6), p(1.05, thick * .5), p(1.05, -thick * .5), p(.92, -thick * .6), p(-.05, -thick * .6)]
    s.add(plate(name, material, out, FRONT, s.x(d + wide / 2), s.x(d - wide / 2), .010 if s.near else 0, node))
    for q in (a, b):
        s.tube("CRANE PIN", "steel", [(d - wide / 2 - .03, q[0], q[1]), (d + wide / 2 + .03, q[0], q[1])], .055, s.v.pick(24, 14, 6), node=node)


def side_cranes(v):
    """One in front of the container, one behind it: a foot across, a leg that slides out, two arms with their rams, chains."""
    s = Bench(v, "body", zone=1)
    box = v.load_box
    a, b = (box[0] + v.ahead, box[1] + v.ahead) if box else (.70, v.long - .70)
    ground = -v.floor
    for tag, d, q in (("f", a - .355, -1), ("r", b + .355, 1)):
        low, up, sup, foot, chain = (f"{n}_{tag}" for n in ("crane_low", "crane_up", "support", "foot", "chain"))
        s.box("CRANE BASE", "body", (d - .30, d + .30), (-1.12, 1.10), (.01, .30), .02, 2)
        for y in (-.50, .50):
            s.box("CRANE SHOE", "steel", (d - .32, d + .32), (y - .13, y + .13), (-.10, .02), .010)
        s.side_plate("CRANE BRACKET", "body", [(d - .20, .28), (d + .20, .28), (d + .10, .46), (d - .10, .46)], (P[0] - .16, P[0] - .10), both=False)
        s.box("CRANE CONTROL", "black", (d - .10, d + .10), (-1.20, -1.08), (.05, .50), .02, 2)
        # the leg: slides out to the left, its foot goes down to the road
        s.box("SUPPORT BEAM", "body", (d - .10, d + .10), (-.10, 1.24), (.05, .25), .010, node=sup)
        s.box("SUPPORT HEAD", "body", (d - .13, d + .13), (1.06, 1.26), (-.42, .30), .015, node=sup)
        s.box("SUPPORT FOOT", "steel", (d - .075, d + .075), (1.085, 1.235), (-.52, .10), .010, node=foot)
        s.box("FOOT PLATE", "chassis", (d - .20, d + .20), (1.02, 1.265), (-.555, -.52), .010, node=foot)
        s.m.doors[sup] = Door((s.x(d), 1.1, .15), "slide", (0.0, REACH, 0.0))
        s.m.doors[foot] = Door((s.x(d), 1.16, -.3), "slide", (0.0, 0.0, round(ground + .555, 3)), sup)
        # the arms
        _arm(s, "CRANE ARM", P, E, d, .24, .13, low)
        _arm(s, "CRANE BOOM", E, T, d, .17, .11, up)
        s.m.doors[low] = Door((s.x(d), *P), "x", OUT_LOW)
        s.m.doors[up] = Door((s.x(d), *E), "x", OUT_UP, low)
        if s.near:                                                       # each arm carries its own ram
            for (y0, z0), (y1, z1), nd, h in ((P, E, low, .19), (E, T, up, .16)):
                L = math.hypot(y1 - y0, z1 - z0)
                u = np.array([y1 - y0, z1 - z0]) / L
                n = np.array([-u[1], u[0]]) * (-1 if nd == low else 1)
                pt = lambda f: (d, *(np.array((y0, z0)) + u * f * L + n * h))                       # noqa: E731
                s.tube("CRANE RAM", "chassis", [pt(.16), pt(.58)], .060, v.pick(24, 14, 6), node=nd)
                s.tube("CRANE ROD", "chrome", [pt(.58), pt(.84)], .036, v.pick(20, 12, 6), node=nd)
                for f in (.15, .85):
                    s.box("RAM EYE", "body", (d - .05, d + .05), tuple(sorted((pt(f)[1] - .06, pt(f)[1] + .06))), (pt(f)[2] - .06, pt(f)[2] + .06), .012, node=nd)
        for k, col in ((0, "black"), (1, "black")) if v.close else ():
            s.tube("CRANE HOSE", col, [(d + .10 + k * .025, P[0], P[1] + .05), (d + .14 + k * .025, (P[0] + E[0]) / 2, (P[1] + E[1]) / 2 + .16), (d + .13 + k * .025, E[0] + .04, E[1] - .06)], .011, 8, node=low, spline=3)
        s.box("CHAIN HEAD", "steel", (d - .06, d + .06), (T[0] - .05, T[0] + .05), (T[1] - .22, T[1] - .04), .015, node=chain)
        n = 9 if s.near else 1
        for side in (-.10, .10):
            for k in range(n):
                z = T[1] - .24 - .055 * k
                s.box("CHAIN", "steel", (d + side - (.018 if k % 2 else .006), d + side + (.018 if k % 2 else .006)), (T[0] - (.006 if k % 2 else .018), T[0] + (.006 if k % 2 else .018)), (z - (.06 if n > 1 else .50), z), .004, 0, node=chain)
        s.m.doors[chain] = Door((s.x(d), *T), "x", -(OUT_LOW + OUT_UP), up)
    return s.ready([(d - .3, d + .3, 1.1, 0, 1.6) for d in (a - .355, b + .355)])


_OUT = {("cranes", "out"): {f"{n}_{t}": 1.0 for n in ("crane_low", "crane_up", "support", "foot", "chain") for t in ("f", "r")}}
_CRANES = {f"{n}_{t}": f"{where} crane: {what}" for t, where in (("f", "Front"), ("r", "Rear"))
           for n, what in (("crane_low", "lower arm"), ("crane_up", "upper arm"), ("support", "leg, sliding out"), ("foot", "leg, down to the road"), ("chain", "chains"))}
_GUARDED = {"left": ("side_guard",), "right": ("side_guard",)}
MODULES = (
    Body("boards", "Open bed with drop boards", G.opens(_DOWN)(boards), weight=1.5, asks=("long", "wide", "height"), height=(.30, 1.20, .05, .60), closed=False, edge="painted", dense=2.2, within=.17, gives=("open",),
         fields=(Field("look", "Boards", (Option("alu", "Aluminium", 3), Option("steel", "Pressed steel", 2), Option("wood", "Older, of wood", 1))),), high=lambda v: max(v.height, .9) + .06,
         states=(Field("boards", "Drop boards", (Option("up", "Up", 1), Option("left", "Down on the left", 0), Option("all", "All down", 0))),), away=_DOWN, special=lambda v: v.boards != "up",
         aside=lambda v: .20 if v.boards != "up" else 0.0, back=lambda v: .20 if v.boards == "all" else 0.0, needs=(("level", "Drop boards need a level bed"), ("-coil_well", "Beside the well there is no room for them")),
         usual={**_GUARDED, "under": ("air_tanks",)}, mass=.6, moving=_board_names()),
    Body("bunks", "Bunks with stakes, for timber", bunks, weight=1, asks=("long", "wide", "height", "ahead", "seat", "pulled"), fields=(Number("bays", "Piles, one behind the other", 1, 5, 1, ""), Field("look", "Stakes", (Option("steel", "Steel", 2), Option("alu", "Aluminium", 1)))),
         height=(1.20, 2.70, .05, 2.35), closed=False, rest=BUNK, bays=_bays_of, high=lambda v: v.height + BUNK + .02, dense=2.4, needs=(("bunk_beams", "Bunks need the frame made for them"),), usual=_GUARDED, mass=1.4),
    Body("side_cranes", "Two cranes that lift a container to the side", G.opens(_OUT)(side_cranes), weight=1, asks=("long", "ahead", "floor", "load_box"), closed=False, high=lambda v: 2.30 if v.cranes != "out" else 3.45, dense=2.0,
         states=(Field("cranes", "Its own cranes", (Option("folded", "Folded", 1), Option("out", "Out to the left, legs down", 0))),), away=_OUT, special=lambda v: v.cranes == "out",
         aside=lambda v: 1.98 if v.cranes == "out" else 0.0, needs=(("side_lift", "These cranes need the frame made for them"),), usual={"left": ("side_guard",), "right": ("side_guard",)}, mass=5.5, moving=_CRANES),
)
