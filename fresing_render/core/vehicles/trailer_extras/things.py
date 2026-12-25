"""Things beside, under, before and behind the bed (task 0884a, from the twenty of 0836d1; in detail and more of them: 0884d – h).

Side things: written for the left, x = 0 their front end, z = 0 the edge of the bed (``hang`` = its height above the road). Rear things: x = 0 the
rear edge. Edge things: x = 0 their middle, both sides at once."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import trailer_parts as TP
from .. import trailer_walls as TW
from ..kit import rounded
from ..spec import Field, Number, Option
from ..trailer_chassis._kit import SIDE, Bench, Door, opened, plate, rbox, revolve
from ..trailer_frame import Thing


# --------------------------------------------------------------------------------------------- along the sides
def _reach(v):
    """(lower, upper) edge of a side guard above the road, as from the bed's edge."""
    return .42 - v.hang, max(.62, min(.95, v.hang - .20)) - v.hang


def _to_beam(s, v, y, z, n0=.35):
    """No edge to hang from: arms from the beams to where the thing hangs."""
    if not v.ledge:
        for q in np.linspace(n0, max(n0, v.long - n0), max(2, round(v.long / 1.3))) if v.long > .8 else (v.long / 2,):
            s.box("GUARD ARM", s.frame, (q - .03, q + .03), (v.girder + .01, y), (z, z + .05), .006)


def side_guard(v):
    s = Bench(v)
    y, (z0, z1), L = v.wide / 2 - .06, _reach(v), v.long
    for q in np.linspace(z0 + .05, z1 - .05, int(v.bars)) if v.bars != "1" else (((z0 + z1) / 2),):
        s.box("SIDE GUARD", "alu", (0, L), (y - .012, y + .018), (q - .05, q + .05), .008)
    top = -.16 if v.ledge else -.22
    for q in np.linspace(min(.18, L / 4), L - min(.18, L / 4), max(2, round(L / 1.3))):
        s.box("GUARD POST", s.frame, (q - .025, q + .025), (y - .05, y - .012), (z0 + .02, top), .004)
    _to_beam(s, v, y - .012, -.22)
    return s.ready([(0, L, 0, 0, 0)][:0])


def skirt(v):
    """Smooth from the legs to the wheels and behind them, over everything that hangs there."""
    s = Bench(v)
    y, L, z0, z1 = v.wide / 2 - .05, v.long, .40 - v.hang, -.145
    cut = min(.22, L / 4)
    s.side_plate("SIDE SKIRT", "body", rounded([(cut, z0), (L, z0), (L, z1), (0, z1), (0, z0 + .30)], [.10, .03, .01, .01, .14], 5), (y, y + .020), both=False, bevel=.004)
    for q in np.linspace(0, L, max(2, round(L / 1.0)) + 1)[1:-1]:
        s.box("SKIRT JOINT", "black", (q - .003, q + .003), (y + .014, y + .022), (z0 + .01, z1 - .01), 0, 0)
    for q in np.linspace(min(.25, L / 3), L - min(.18, L / 3), max(2, round(L / 1.3))):
        s.box("GUARD POST", s.frame, (q - .025, q + .025), (y - .020, y - .002), (z0 + .10, z1), .004)
    return s.ready()


def _box_z(v):
    h = min(.54, v.hang - .20 - .34)
    return -.20 - h, -.20


def tool_box(v):
    s, (z0, z1), y1 = Bench(v), _box_z(v), v.wide / 2 - .095
    y0 = max(v.girder + .10, y1 - .48)
    s.box("TOOL BOX", "black", (0, v.length), (y0, y1), (z0, z1), .022, 2)
    s.box("TOOL BOX LID", "black", (.03, v.length - .03), (y1 - .005, y1 + .012), (z0 + .03, z1 - .03), .010, 1)
    for q in (.25, .75):
        s.box("TOOL BOX CATCH", "steel", (v.length * q - .025, v.length * q + .025), (y1 + .01, y1 + .024), (z1 - .11, z1 - .05), .004)
    for q in (.10, v.length - .16):                                    # two straps up to the bed
        s.box("TOOL BOX HOLDER", s.frame, (q, q + .06), (y0 + .06, y0 + .10), (z1 - .02, -.15), .004)
        if not v.ledge:
            s.box("GUARD ARM", s.frame, (q, q + .06), (v.girder + .01, y0 + .10), (-.19, -.15), .004)
    return s.ready()


def lockers(v):
    """A row of lockers in the colour of the body, a lid each."""
    s, y, z0, z1 = Bench(v), v.wide / 2 - .030, .36 - v.hang, -.150
    y0, n = max(.72, v.girder + .10), max(1, round(v.length / 1.15))
    s.box("LOCKER", "body", (0, v.length), (y0, y), (z0, z1), .02, 1)
    for k in range(n):
        a, b = v.length * k / n, v.length * (k + 1) / n
        s.box("LOCKER LID", "body", (a + .010, b - .010), (y - .004, y + .022), (z0 + .02, z1 - .015), .012, 1)
        if s.near:
            s.box("LOCKER CUP", "black", ((a + b) / 2 - .06, (a + b) / 2 + .06), (y + .018, y + .0235), (z1 - .11, z1 - .05), .004)
            s.box("LOCKER GRIP", "stainless", ((a + b) / 2 - .045, (a + b) / 2 + .045), (y + .020, y + .028), (z1 - .087, z1 - .067), .003)
    return s.ready()


def fuel_tank(v):
    """The cooling machine's own fuel."""
    s = Bench(v)
    r = min(.26, (v.wide / 2 - .17 - v.girder) / 2)                     # (a narrow bed: clear of the beam)
    z, y = .74 - v.hang, v.wide / 2 - .09 - r
    s.tube("COOLER TANK", "alu", [(0, y, z), (v.length, y, z)], r, v.pick(28, 20, 10))
    for q in (.2, v.length - .2):
        s.box("TANK HOLDER", s.frame, (q - .03, q + .03), (y - .03, y + .03), (z + r - .02, -.15), .004)
    return s.ready()


def valves(v):
    """A tank's valves in their cabinet, a lever each."""
    s = Bench(v)
    L, y = 2.10, v.wide / 2 - .075
    z0, z1 = .50 - v.hang, min(1.10, v.hang - .15) - v.hang
    s.box("VALVE CABINET", "stainless", (0, L), (.65, y), (z0, z1), .02, 2)
    s.box("VALVE CABINET BACK", "dark", (.07, L - .07), (y - .005, y + .003), (z0 + .06, z1 - .05), .002)
    for k in range(5):
        d = .29 + k * .38
        s.add(revolve("VALVE", "alu", [(0, .035), (.055, .035), (.062, .028), (.062, .015), (.075, .010), (.075, 0)], 16, "y").moved(t=(s.x(d), y, z0 + .28)))
        s.box("VALVE LEVER", ("lens_red", "yellow_hose", "mark_green", "lens_red", "black")[k], (d - .012, d + .012), (y + .005, y + .030), (z0 + .40, z0 + .50), .004)
    return s.ready()


# --------------------------------------------------------------------------------------------- under the bed
def pallet_box(v):
    """A rack for empty pallets across the frame, below the beams, a flap on each side."""
    s = Bench(v)
    z0, z1, y, L = .42 - v.hang, v.under - .02 - v.hang, v.wide / 2 - .105, v.length
    s.box("PALLET BOX", "alu", (0, L), (-y, y), (z0, z1), .012, 1)
    s.box("PALLET BOX FLAP", "alu", (.04, L - .04), (y - .005, y + .015), (z0 + .04, z1 - .04), .006, 1, both=True)
    for q in np.arange(z0 + .10, z1 - .06, .09):
        s.box("PALLET BOX RIB", "alu", (.08, L - .08), (y + .010, y + .020), (q - .008, q + .008), 0, 0, both=True)
    for q in (.12, L - .18):
        s.box("PALLET BOX HOLDER", s.frame, (q, q + .06), (y - .12, y - .08), (z1 - .01, -.15), .004, both=True)
    return s.ready([(0, L, y, z0, z1)])


def spare_wheel(v):
    """Lying in its basket between the beams."""
    s, z, r = Bench(v), .74 - v.hang, v.tyre_r
    if v.tyre_w < .24:
        z = .60 - v.hang
    if v.girder < r + .03:                                            # narrow beams: it hangs below them
        z = min(z, v.under - v.tyre_w / 2 - .03 - v.hang)
    R = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])
    got = TP._wheel(TP.Tyre(r, v.tyre_w, v.rim_r, 0, 0), v.near, "steel", 32)
    s.add([replace(p.moved(R, (s.x(r + .02), 0, z)), node="body", name="SPARE " + p.name) for p in got])
    low = z - v.tyre_w / 2 - .025
    for d in (r + .02 - .28, r + .02 + .28):
        s.tube("SPARE CARRIER", s.frame, [(d, -v.girder + .02, -.22), (d, -v.girder + .04, low), (d, v.girder - .04, low), (d, v.girder - .02, -.22)], .016, 6)
    return s.ready()


def air_tanks(v):
    s = Bench(v)
    z, y = min(.84 - v.hang, -.34), min(.42, v.girder - .11)
    for q in range(int(v.number)):
        d = .13 + .34 * q
        s.tube("AIR TANK", s.frame, [(d, -y, z), (d, y, z)], .125, v.pick(20, 14, 8))
        s.box("TANK HOLDER", s.frame, (d - .02, d + .02), (y - .10, y - .06), (z + .115, -.12), .003, both=True)
    return s.ready()


def hose_tubes(v):
    """Two long tubes for a tank's hoses."""
    s = Bench(v)
    y, L = v.wide / 2 - .16, v.length
    for z in (.58, .78):
        s.tube("HOSE TUBE", "alu", [(0, y, z - v.hang), (L, y, z - v.hang)], .085, v.pick(20, 14, 8))
    for q in (.3, L - .3):
        s.box("TANK HOLDER", s.frame, (q - .02, q + .02), (y - .06, y - .02), (.85 - v.hang, -.10), .003)
    return s.ready()


# --------------------------------------------------------------------------------------------- on the bed's front, on the neck
def headboard(v):
    s = Bench(v)
    TW.headboard(s, 0.0, 0.0, _BOARD(v), v.wide, max(2, round(_BOARD(v) / .25)), "alu", "body" if v.paint == "body" else "chassis")
    return s.ready([(-.03, .04, v.wide / 2 - .03, 0, _BOARD(v))])


def power_unit(v):
    """The motor and the pump for the hydraulics."""
    s = Bench(v)
    s.box("HYDRAULIC BOX", "body", (0, .65), (-1.10, -.15), (0, .52), .03, 2)
    s.box("HYDRAULIC LID", "black", (.04, .61), (-1.06, -.19), (.515, .53), .006)
    return s.ready([(0, .65, 1.1, 0, .5)][:0])


def winch(v):
    """An electric winch with its rope, looking to the rear."""
    s = Bench(v)
    s.box("WINCH BASE", "chassis", (0, .46), (-.34, .34), (0, .05), .006)
    s.tube("WINCH DRUM", "steel", [(.23, -.17, .19), (.23, .17, .19)], .085, v.pick(28, 20, 8))
    for y in (-.19, .19):
        s.tube("WINCH FLANGE", "chassis", [(.23, y - .012, .19), (.23, y + .012, .19)], .135, v.pick(28, 20, 8))
    s.tube("WINCH MOTOR", "black", [(.23, .20, .19), (.23, .33, .19)], .080, v.pick(20, 14, 8))
    s.box("WINCH GEARBOX", "black", (.13, .33), (-.33, -.20), (.09, .29), .02, 2)
    s.tube("WINCH ROPE", "steel", [(.31, 0, .15), (.47, 0, .10)], .008, 6)
    return s.ready()


def _high(usual):
    return lambda v: v.high or usual


_BOARD, _STAKE = _high(1.25), _high(1.10)


# --------------------------------------------------------------------------------------------- at the rear
def ramps(v):
    """Two ramps on hinges at the rear edge: up on the road, down for a machine to drive on. z = 0 the bed."""
    s, down, z, w = Bench(v, "body"), v.ramps == "down", v.hang, v.wide / 2
    L = _long(v)
    parts = []
    for sgn in (1, -1):
        y = sgn * min(.80, w - .45)
        for q in ((-.36, .36) if v.near else ()):
            parts.append(rbox("RAMP SIDE", "body", (.10, .05, L - .18), (s.x(.06), y + q, -.05 + (L - .18) / 2), .008, 1, "ramps"))
        if not v.near:
            parts.append(rbox("RAMP SIDE", "body", (.10, .76, L - .18), (s.x(.06), y, -.05 + (L - .18) / 2), .0, 0, "ramps"))
        for h in np.arange(.12, L - .24, .16) if v.near else ():
            parts.append(rbox("RAMP RUNG", "body", (.045, .70, .035), (s.x(.085), y, -.05 + h), .004, 0, "ramps"))
        parts.append(rbox("RAMP PLATE", "wood", (.030, .68, L - .40), (s.x(.04), y, L / 2 - .10), .003, 0, "ramps"))
        parts.append(plate("RAMP TOE", "body", [(s.x(.01), L - .25), (s.x(.11), L - .25), (s.x(.03), L), (s.x(.01), L)], SIDE, y - .38, y + .38, node="ramps"))
        s.tube("RAMP RAM", "chrome" if down else "steel", [(-.30, y - sgn * .48, -.16), (.30 if down else .06, y - sgn * .48, .02 if down else .55)], .032, 10)
        s.tube("RAMP HINGE", "steel", [(.04, y - .40, -.06), (.04, y + .40, -.06)], .035, 10)
    # as far down as its toe lies on the road
    turn = 90 + np.degrees(np.arcsin(min(.8, (z - .06) / (L + .06))))
    s.m.doors["ramps"] = Door((s.x(.04), 0.0, -.06), "y", round(float(turn), 2))
    for r in parts:
        r.zone = 0
    s.add(opened(parts, s.m.doors, {"ramps": 1.0}) if down else parts)
    far = opened([rbox("w", "body", (.10, 2 * w - .19, L - .02), (s.x(.06), 0, L / 2 - .06), 0, 0, "ramps")], s.m.doors, {"ramps": 1.0 if down else 0})
    return s.ready((), far)


def _long(v):
    return round(min(2.8, max(1.5, v.hang * 3.25)), 3)


def _flat(v):
    """How far a ramp that is down reaches behind the rear edge."""
    L = _long(v)
    return round(.04 + float(np.sqrt(max(0, (L + .06) ** 2 - (v.hang - .06) ** 2))) + .02, 3)


def tail_lift(v):
    """Folded up against the doors: a ribbed plate, its arms and rams below."""
    s, z0, w = Bench(v), -.26, v.wide / 2 - .09
    s.box("TAIL LIFT", "alu", (.03, .085), (-w, w), (z0, z0 + 1.72), .012, node="tail_lift")
    s.m.doors["tail_lift"] = Door((s.x(.05), 0.0, z0), "y", 90.0)                       # down it lies flat; before the doors open
    for q in range(14 if v.near else 0):
        s.box("TAIL LIFT RIB", "alu", (.083, .092), (-w + .06, w - .06), (z0 + .12 + q * .11, z0 + .145 + q * .11), .003, node="tail_lift")
    h = .66 - v.hang
    for y in (.52, -.52):
        s.tube("TAIL LIFT ARM", "chassis", [(-.75, y, h), (-.20, y, h - .06), (.05, y, z0 - .02)], .045, 8)
        s.tube("TAIL LIFT RAM", "steel", [(-.80, y * .8, h + .12), (-.02, y * .8, h + .18)], .030, 8)
    s.tube("TAIL LIFT TUBE", "chassis", [(-.75, -.75, h + .02), (-.75, .75, h + .02)], .075, 12)
    return s.ready([(.03, .09, w, z0, z0 + 1.72)] if not _lowered(v) else [(.05, 1.77, w, z0, z0 + .06)], shares={"tail_lift": 1.0} if _lowered(v) else None)


def _lowered(v) -> bool:
    """Down before the rear doors open (``trailer_bodies/_closed.OPEN``)."""
    return v._got.get("doors") == "open"


def hook(v):
    """A jaw under the rear edge for the eye of the next trailer. z = 0 the bed."""
    s, z = Bench(v), HOOK - v.hang
    s.box("HOOK BEAM", s.frame, (-.16, -.06), (-v.girder, v.girder), (z - .14, z + .14), .010)
    s.box("HOOK", "black", (-.07, .06), (-.13, .13), (z - .09, z + .09), .030, 2)
    s.tube("HOOK PIN", "steel", [(.03, 0, z - .13), (.03, 0, z + .14)], .024, 10)
    for y in (1, -1):
        s.side_plate("HOOK CARRIER", s.frame, [(-.14, z + .10), (-.08, z + .10), (-.10, -.14), (-.34, -.14)], (y * v.girder - .02, y * v.girder + .02), both=False)
    return s.ready()


HOOK = .82                               # as the trucks' drawbar couplings (0883a)


# --------------------------------------------------------------------------------------------- along the edge of the bed
def stake(v):
    """A stake in its pocket."""
    s, y, h = Bench(v, "body"), v.wide / 2, _STAKE(v)
    if v.near:
        s.box("STAKE POCKET", "body", (-.07, .07), (y - .06, y + .004), (-.17, .006), .006, both=True)
    s.box("STAKE", "steel", (-.04, .04), (y - .105, y - .030), (-.02, h), .010, both=True)
    if v.near:
        s.box("STAKE HEAD", "black", (-.044, .044), (y - .109, y - .026), (h, h + .02), .008, both=True)
    return s.ready()


def ring(v):
    """A ring for the straps."""
    s, y = Bench(v), v.wide / 2
    s.box("LASHING PLATE", "galv", (-.05, .05), (y - .023, y + .007), (-.11, -.02), .004, both=True)
    if v.near:
        s.tube("LASHING RING", "steel", [(-.035, y + .009, -.06), (-.040, y + .013, -.12), (0, y + .015, -.145), (.040, y + .013, -.12), (.035, y + .009, -.06)], .007, 5, both=True)
    return s.ready()


_SIDE = ("wide", "hang", "girder", "ledge", "paint")
_NO_BEAM = (("-spine", "The beam in the middle leaves no room for that"),)
_LOW = (("low", "Ramps need a bed of at most 1.00 m"), ("open", "Ramps are for an open bed"))
_BARS = Field("bars", "Bars", (Option("2", "Two", 3), Option("3", "Three", 1), Option("1", "One", .5)))
MODULES = (
    Thing("side_guard", "Side guard", side_guard, weight=5, asks=(*_SIDE, "long"), fields=(_BARS,), fills=True, tall=.28, close=False),
    Thing("skirt", "Smooth skirts", skirt, weight=2, asks=(*_SIDE, "long"), fills=True, over=True, tall=.40, needs=(("floor", "Skirts hang from the edge of a bed"),), close=False),
    Thing("tool_box", "Tool box", tool_box, weight=2, asks=_SIDE, fields=(Number("length", "Length", .5, 1.6, .05, "m"),), room=lambda v: v.length, grow="length", likes=.90, tall=.24, behind=True, close=False),
    Thing("lockers", "Row of lockers", lockers, weight=.4, asks=_SIDE, fields=(Number("length", "Length", .6, 6.0, .05, "m"),), room=lambda v: v.length, grow="length", likes=3.40, tall=.30, needs=(("floor", "Lockers hang from the edge of a bed"),),
          close=False),
    Thing("fuel_tank", "Fuel tank of the cooling machine", fuel_tank, weight=0, asks=_SIDE, fields=(Number("length", "Length", .8, 1.6, .05, "m"),), room=lambda v: v.length, grow="length", likes=1.35, tall=.62,
          needs=(("cooler", "That tank is for a cooling machine"),), close=False),
    Thing("valves", "Valve cabinet", valves, weight=0, asks=("wide", "hang", "paint"), room=lambda v: 2.10, tall=.58, needs=(("liquid", "Valves are for a tank"),), close=False),
    Thing("hose_tubes", "Tubes for hoses", hose_tubes, weight=0, asks=("wide", "hang", "paint"), fields=(Number("length", "Length", 1.5, 4.5, .05, "m"),), room=lambda v: v.length, grow="length", likes=2.50, tall=.60,
          needs=(("liquid", "Tubes for hoses are for a tank"),), close=False),
    Thing("pallet_box", "Pallet box", pallet_box, weight=2, where="under", asks=("wide", "hang", "under", "paint"), fields=(Number("length", "Length", .85, 2.5, .05, "m"),), room=lambda v: v.length, grow="length", likes=1.30,
          lanes=("side", "middle"), tall=.66, behind=True, needs=(("floor", "A pallet box hangs under a bed"), *_NO_BEAM), close=False),
    Thing("spare_wheel", "Spare wheel", spare_wheel, weight=2, where="under", asks=("tyre_r", "tyre_w", "rim_r", "rim", "hang", "girder", "under", "paint"), room=lambda v: 2 * v.tyre_r + .04, lanes=("middle",), tall=.56, needs=(*_NO_BEAM, ("-funnels", "The funnels of a silo leave no room for that")), close=False),
    Thing("air_tanks", "Air tanks", air_tanks, weight=5, where="under", asks=("hang", "girder", "paint"), fields=(Field("number", "Number", (Option("2", "Two", 2), Option("1", "One", 1))),),
          room=lambda v: .26 + .34 * (int(v.number) - 1), lanes=("middle",), tall=.32, needs=(*_NO_BEAM, ("-funnels", "The funnels of a silo leave no room for that")), close=False),
    Thing("headboard", "Headboard", headboard, weight=2, where="front", asks=("wide", "paint"), fields=(Number("high", "Height", .3, 2.0, .01, "m"),), room=lambda v: .06, high=lambda v: _BOARD(v) + .02,
          needs=(("floor", "A headboard stands on a bed"),), close=False),
    Thing("power_unit", "Power unit", power_unit, weight=1, where="neck", room=lambda v: .65, high=lambda v: .53, close=False),
    Thing("winch", "Winch", winch, weight=1, where="neck", room=lambda v: .47, high=lambda v: .33, close=False),
    Thing("ramps", "Ramps", ramps, weight=1, where="rear", asks=("wide", "hang", "ramps"), states=(Field("ramps", "Ramps", (Option("up", "Up", 1), Option("down", "Down", 0))),), room=lambda v: _flat(v) if v.ramps == "down" else .12,
          high=lambda v: .30 if v.ramps == "down" else _long(v), slots=("floor",), special=lambda v: v.ramps == "down", needs=_LOW, moving={"ramps": "Ramps"}, close=False),
    Thing("tail_lift", "Tail lift, folded up", tail_lift, weight=1, where="rear", asks=("wide", "hang", "doors"), room=lambda v: 1.78 if _lowered(v) else .10, high=lambda v: 0.0 if _lowered(v) else 1.46, slots=("floor", "low"), moving={"tail_lift": "Tail lift"}, needs=(("level", "A tail lift needs a level bed"),), close=False),
    Thing("hook", "Coupling for a second trailer", hook, weight=0, where="rear", asks=("hang", "girder", "paint"), room=lambda v: .06, slots=("low", "hook"), couplings=lambda v: {"drawbar": (-.03, HOOK)}, gives=("second",),
          needs=(("floor", "The coupling is fixed under a bed"), ("-light", "Behind a car goes one trailer, not two")), close=False),
    Thing("stakes", "Stakes", stake, weight=2, where="edge", asks=("wide",), fields=(Number("high", "Height", .4, 2.4, .05, "m"),), step=2.15, high=lambda v: _STAKE(v) + .02, close=False),
    Thing("rings", "Lashing rings", ring, weight=3, where="edge", asks=("wide",), step=1.15, close=False),
)
