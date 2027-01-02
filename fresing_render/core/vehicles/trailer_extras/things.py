"""Things beside, under, before and behind the bed (task 0884a, from the twenty of 0836d1; in detail: 0884d; more of them: 0884e – h).

Side things: written for the left, x = 0 their front end, z = 0 the edge of the bed (``hang`` = its height above the road). Rear things: x = 0 the
rear edge. Edge things: x = 0 their middle, both sides at once."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import rams, trailer_parts as TP
from .. import trailer_walls as TW
from ..chassis import _steel as S
from ..kit import bar, circle, rounded
from ..spec import Field, Number, Option
from ..trailer_chassis import _under as U
from ..trailer_chassis._kit import FRONT, SIDE, Bench, Door, opened, plate, rbox, revolve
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


def _hang_rail(s, v, y0, y1, L, both=False):
    """An angle lengthwise under the bed's bearers: what hangs there is bolted to it."""
    if s.near and v.ledge:
        s.box("HANGER RAIL", s.frame, (0, L), (y0, y1), (-.137, -.129), .001, both=both)
        s.box("HANGER RAIL", s.frame, (0, L), (y0, y0 + .006), (-.165, -.129), .001, both=both)


def _post(s, d, y, z0, z1):
    """A pressed post behind a guard: a channel, its lower end cut slanting, a foot plate with two bolts at its top."""
    if not s.near:
        return s.box("GUARD POST", s.frame, (d - .025, d + .025), (y - .037, y), (z0, z1), .004)
    for a in (d - .027, d + .022):
        s.side_plate("GUARD POST", s.frame, [(a, z0), (a + .005, z0), (a + .005, z1), (a, z1)], (y - .040, y), both=False)
    s.box("GUARD POST", s.frame, (d - .027, d + .027), (y - .005, y), (z0, z1), 0, 0)
    s.box("GUARD FOOT", s.frame, (d - .045, d + .045), (y - .075, y), (z1 - .008, z1), .002)
    U.bolts(s, "GUARD BOLT", [(d + q, y - .055, z1 - .008) for q in (-.034, .034)], (0, 0, -1), .017, .010)


def side_guard(v):
    s = Bench(v)
    y, (z0, z1), L = v.wide / 2 - .06, _reach(v), v.long
    for q in np.linspace(z0 + .05, z1 - .05, int(v.bars)) if v.bars != "1" else (((z0 + z1) / 2),):
        if s.near:                                                    # an open light-metal section, two grooves in its face, black end caps
            f = .018
            face = [(.05, f - .004), (.046, f), (.020, f), (.017, f - .003), (.013, f - .003), (.010, f), (-.010, f), (-.013, f - .003), (-.017, f - .003), (-.020, f), (-.046, f), (-.05, f - .004)] if s.close else [(.05, f), (-.05, f)]
            sec = face + [(-.05, -.012), (-.034, -.012), (-.034, -.009), (-.046, -.009), (-.046, f - .007), (.046, f - .007), (.046, -.009), (.034, -.009), (.034, -.012), (.05, -.012)]
            s.add(bar("SIDE GUARD", "alu", [(-L + .012, y, q), (-.012, y, q)], sec if s.close else [(.05, f), (-.05, f), (-.05, -.012), (.05, -.012)], (0, 0, 1.0), angle=30))
            for d in (0, L - .014):
                s.box("GUARD CAP", "black", (d, d + .014), (y - .013, y + .019), (q - .051, q + .051), .004)
        else:
            s.box("SIDE GUARD", "alu", (0, L), (y - .012, y + .018), (q - .05, q + .05), .008)
    top = -.135 if v.ledge else -.22
    _hang_rail(s, v, y - .075, y - .018, L)
    for q in np.linspace(min(.18, L / 4), L - min(.18, L / 4), max(2, round(L / 1.3))):
        _post(s, q, y - .013, z0 + .02, top)
        if s.near and not v.ledge:                                    # an arm from the beam to each post
            s.box("GUARD ARM", s.frame, (q - .03, q + .03), (v.girder + .003, y - .010), (-.222, -.172), .004)
        if s.close:
            U.bolts(s, "GUARD BOLT", [(q, y + .015, z) for z in (np.linspace(z0 + .05, z1 - .05, int(v.bars)) if v.bars != "1" else ((z0 + z1) / 2,))], (0, 1, 0), .019, .006)
    if not s.near:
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
    _hang_rail(s, v, y - .080, y - .006, L)
    for q in np.linspace(min(.25, L / 3), L - min(.18, L / 3), max(2, round(L / 1.3))):
        _post(s, q, y - .001, z0 + .10, z1)
        if s.close:
            U.bolts(s, "SKIRT SCREW", [(q, y + .020, z) for z in np.linspace(z0 + .14, z1 - .05, 4)], (0, 1, 0), .013, .004)
    if s.close:                                                       # a rubber strip along the lower edge
        s.box("SKIRT RUBBER", "rubber", (cut + .02, L), (y + .003, y + .012), (z0 - .035, z0 + .010), .003)
    return s.ready()


def _box_z(v):
    h = min(.54, v.hang - .20 - .34)
    return -.20 - h, -.20


def _tool_box(s, v, y0, y1, z0, z1):
    """A plastic box: ribs on its shell, a door with a joint round it, a rain lip, toggle latches with a lock, two steel straps with nuts."""
    L, c = v.length, s.close
    s.add(rbox("TOOL BOX", "black", (L, y1 - y0, z1 - z0), (-L / 2, (y0 + y1) / 2, (z0 + z1) / 2), .035, 3 if c else 2))
    S.lipped(s, "TOOL BOX LID", "black", -.045, -L + .045, y1 - .001, z0 + .045, z1 - .050, thick=.016, r=.030)
    s.box("TOOL BOX LIP", "black", (.03, L - .03), (y1 - .004, y1 + .022), (z1 - .040, z1 - .030), .003)
    for q in (.22, .78):
        s.add(rbox("TOOL BOX CATCH", "stainless", (.050, .010, .095), (-L * q, y1 + .018, z0 + .115), .004, 1), rbox("TOOL BOX CATCH", "black", (.034, .012, .050), (-L * q, y1 + .026, z0 + .105), .004, 1))
    for q in np.linspace(.10, L - .10, max(2, round(L / .35))) if c else ():
        s.box("TOOL BOX RIB", "black", (q - .018, q + .018), (y1 + .010, y1 + .0185), (z0 + .19, z1 - .075), .004)
        s.box("TOOL BOX RIB", "black", (q - .018, q + .018), (y0 + .04, y1 - .04), (z0 - .006, z0 + .004), .003)
    if c:
        s.add(S.turned("TOOL BOX LOCK", "steel", [(0, 0), (.012, 0), (.013, .005), (0, .006)], (-L * .5, y1 + .015, z0 + .10), (-L * .5, 9, z0 + .10), 12))
    _hang_rail(s, v, y0 + .038, y0 + .10, L)
    for d in (.09, L - .15):                                          # the straps it hangs in
        o, t, w = [(y0 - .001, z0 - .001), (y1 + .0005, z0 - .001)], .006, .040
        s.box("BOX STRAP", "galv", (d, d + w), (o[0][0], y1 - .035), (z0 - t - .001, z0), .001)
        s.box("BOX STRAP", "galv", (d, d + w), (y0 - t, y0), (z0 - t - .001, z1 + .002), .001)
        s.box("BOX STRAP", "galv", (d, d + w), (y0 - t, y1 - .035), (z1, z1 + t), .001)
        s.box("TOOL BOX HOLDER", s.frame, (d - .01, d + w + .01), (y0 + .04, y0 + .048), (z1 + t, -.15), .001)
        s.box("TOOL BOX HOLDER", s.frame, (d - .01, d + w + .01), (y0 + .048, y1 - .10), (z1 + t, z1 + t + .006), .001)
        U.bolts(s, "BOX BOLT", [(d + w / 2, y0 + .10, z1 + t + .006), (d + w / 2, y1 - .14, z1 + t + .006)], (0, 0, 1), .019, .012)
        if not v.ledge:
            s.box("GUARD ARM", s.frame, (d, d + w), (v.girder + .01, y0 + .10), (-.19, -.15), .004)
    return s.ready()


def tool_box(v):
    s, (z0, z1), y1 = Bench(v), _box_z(v), v.wide / 2 - .095
    y0 = max(v.girder + .10, y1 - .48)
    if s.near:
        return _tool_box(s, v, y0, y1, z0, z1)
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
    if s.near:
        L, n = v.length, 32 if s.close else 14
        s.add(S.turned("COOLER TANK", "alu", [(0, .010), (r * .86, .010), (r * .88, .0), (r * .97, .0), (r, .012), (r, L - .012), (r * .97, L), (r * .88, L), (r * .86, L - .010), (0, L - .010)], (0, y, z), (-9, y, z), n),
              S.turned("TANK CAP", "black", [(0, 0), (.045, 0), (.045, .025), (.036, .034), (0, .034)], (-.22, y + r * .62, z + r * .74), (-.22, y + r * 1.24, z + r * 1.48), n // 2))
        for q in (.2, L - .2):
            s.add(S.turned("TANK STRAP", "stainless", [(r + .001, 0), (r + .005, 0), (r + .005, .045), (r + .001, .045)], (-q + .022, y, z), (-9, y, z), n))
        U.hose(s, "FUEL HOSE", "black", [(L * .45, y - r * .3, z + r * .95), (L * .45, y - r * .5, z + r + .05), (L * .40, y - r, -.17), (L * .30, max(.3, y - r - .2), -.18)], .008)
    else:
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
    for d in (.25, L - .25) if s.near else ():
        for z in (z0 + .06, z1 - .12):
            s.box("GUARD ARM", s.frame, (d - .03, d + .03), (v.girder + .003, .66), (z, z + .05), .004)
    s.box("VALVE CABINET BACK", "dark", (.07, L - .07), (y - .005, y + .003), (z0 + .06, z1 - .05), .002)
    for k in range(5):
        d = .29 + k * .38
        s.add(revolve("VALVE", "alu", [(0, .035), (.055, .035), (.062, .028), (.062, .015), (.075, .010), (.075, 0)], 16, "y").moved(t=(s.x(d), y, z0 + .28)))
        s.box("VALVE LEVER", ("lens_red", "yellow_hose", "mark_green", "lens_red", "black")[k], (d - .012, d + .012), (y + .005, y + .030), (z0 + .40, z0 + .50), .004)
    return s.ready()


# --------------------------------------------------------------------------------------------- under the bed
def _pallet_box(s, v, z0, z1, y, L):
    """Open at both sides behind a flap of light-metal planks: floor, back walls, posts at the corners, hinges below, two bolts to shut it."""
    e = .035
    for d in (0, L - e):
        for q in (y - e, -y):
            s.box("PALLET BOX POST", "alu", (d, d + e), (q, q + e), (z0, z1), .004)
        s.box("PALLET BOX WALL", "alu", (d + .014, d + .021), (-y + e, y - e), (z0 + .03, z1 - .03), 0, 0)
        for z in (z0, z1 - e):
            s.box("PALLET BOX RAIL", "alu", (d, d + e), (-y + e, y - e), (z, z + e), .003)
    for z, q in ((z0, 1), (z1 - e, 1)):
        s.box("PALLET BOX RAIL", "alu", (e, L - e), (y - e, y), (z, z + e), .003, both=True)
    s.box("PALLET BOX FLOOR", "alu", (e, L - e), (-y + e, y - e), (z0 + .010, z0 + .016), 0, 0)
    a, b = z0 + .040, z1 - .040
    n = max(2, round((b - a) / .13))
    h = (b - a) / n
    for k in range(n):                                                # the planks of the flap, a groove between them
        s.box("PALLET BOX FLAP", "alu", (.045, L - .045), (y - .014, y + .012), (a + k * h + .002, a + (k + 1) * h - .002), .004, both=True)
        if s.close:
            s.box("PALLET BOX RIB", "alu", (.05, L - .05), (y + .0115, y + .0145), (a + (k + .5) * h - .010, a + (k + .5) * h + .010), .001, both=True)
    s.box("PALLET BOX", "dark", (.05, L - .05), (y - .020, y - .015), (a, b), 0, 0, both=True)
    s.box("HANGER RAIL", s.frame, (0, L), (y - .125, y - .060), (-.158, -.129), .001, both=True)
    for d in (.16, L - .16):
        s.box("PALLET BOX HINGE", "galv", (d - .03, d + .03), (y - .001, y + .017), (z0 + .015, a + .07), .003, both=True)
        s.box("PALLET BOX BOLT", "galv", (d - .02, d + .02), (y + .012, y + .024), (b - .11, b + .030), .004, both=True)
        s.box("PALLET BOX GRIP", "black", (d - .010, d + .010), (y + .022, y + .046), (b - .075, b - .045), .004, both=True)
        s.box("PALLET BOX HOLDER", s.frame, (d - .03, d + .03), (y - .12, y - .112), (z1 - .002, -.15), .002, both=True)
        s.box("PALLET BOX HOLDER", s.frame, (d - .04, d + .04), (y - .13, y - .012), (z1 - .004, z1 + .006), .002, both=True)
        s.box("PALLET BOX HOLDER", s.frame, (d - .03, d - .024), (y - .112, y - .07), (z1 - .002, -.15), .001, both=True)
        U.bolts(s, "BOX BOLT", [(d, y - .112, z) for z in (z1 + .05, -.20) if z1 + .02 < z < -.16], (0, 1, 0), .019, .010, both=True)
    if v.full:
        for p in s.m.parts:
            if p.name in ("PALLET BOX FLAP", "PALLET BOX RIB", "PALLET BOX", "PALLET BOX BOLT", "PALLET BOX GRIP"):
                p.node = "pallet_left" if p.V[0, 1] > 0 else "pallet_right"
        for sign, name in ((1, "pallet_left"), (-1, "pallet_right")):
            s.m.doors[name] = Door((0., sign * (y + .012), a), "x", -sign * 93)
            for d in (.16, L - .16):
                s.tube("FLAP PIN", "steel", [(d + r, sign * (y + .012), a) for r in (-.05, .05)], .009, 12)
                s.box("HINGE LEAF", "galv", (d - .024, d + .024), (sign * (y + .012), sign * (y + .018)), (a, a + .09), .002, node=name)
        for z in (z0 + .017, z0 + .162):
            if z + .144 > b:
                break
            for k in (-1, 1):
                q = k * .49
                for h in (0., .12):
                    for j in range(5):
                        u = q + (j - 2) * .16
                        s.box("PALLET PLANK", "wood", (.08, L - .08), (u - .066, u + .066), (z + h, z + h + .022), .003)
                for d in (.15, L / 2, L - .15):
                    for u in (q - .31, q, q + .31):
                        s.box("PALLET BLOCK", "wood", (d - .07, d + .07), (u - .07, u + .07), (z + .022, z + .12), .002)
        return s.ready([(0, L, y, z0, z1)], (), {} if v.split else dict(zip(s.m.doors, v.flaps)))
    return s.ready([(0, L, y, z0, z1)])


def pallet_box(v):
    """A rack for empty pallets across the frame, below the beams, a flap on each side."""
    s = Bench(v)
    z0, z1, y, L = .42 - v.hang, v.under - .02 - v.hang, v.wide / 2 - .105, v.length
    if s.near:
        return _pallet_box(s, v, z0, z1, y, L)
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
        s.tube("SPARE CARRIER", s.frame, [(d, -v.girder + .02, -.22), (d, -v.girder + .04, low), (d, v.girder - .04, low), (d, v.girder - .02, -.22)], .016, v.pick(10, 6, 6))
    if s.near and v.girder > .40:                                     # its winch: a rope from the wheel's middle over a drum, turned by a crank from the left
        c, m, top = s.close, r + .02, max(z + v.tyre_w / 2 + .06, -.27)
        for q in (-.09, .09):
            s.box("SPARE WINCH BEAM", s.frame, (m + q - .02, m + q + .02), (-v.girder + .006, v.girder - .006), (top + .045, top + .085), .003)
        s.add(S.turned("SPARE WINCH", "steel", [(0, 0), (.060, 0), (.060, .008), (.030, .010), (.030, .090), (.060, .092), (.060, .100), (0, .100)], (-m, -.05, top), (-m, 9, top), 18 if c else 8))
        s.tube("SPARE WINCH SHAFT", "steel", [(m, .05, top), (m, v.girder + .045, top)], .011, 8 if c else 5)
        s.tube("SPARE WINCH ROPE", "steel", [(m, .03, top), (m, .012, z)], .005, 6 if c else 4)
        s.box("SPARE WINCH PLATE", "castiron", (m - .10, m + .10), (-.035, .035), (z - .010, z + .012), .006)
        for q in (-.055, .055):
            s.box("SPARE WINCH EAR", s.frame, (m - .07, m + .07), (q - .004 + (.004 if q > 0 else -.004), q + .004 + (.004 if q > 0 else -.004)), (top - .045, top + .046), .002)
    return s.ready()


def air_tanks(v):
    s = Bench(v)
    z, y = min(.84 - v.hang, -.34), min(.42, v.girder - .11)
    for q in range(int(v.number)):
        d = .13 + .34 * q
        if not s.near:
            s.tube("AIR TANK", s.frame, [(d, -y, z), (d, y, z)], .125, v.pick(20, 14, 8))
            s.box("TANK HOLDER", s.frame, (d - .02, d + .02), (y - .10, y - .06), (z + .115, -.12), .003, both=True)
            continue
        R, n, L = .125, 26 if s.close else 12, 2 * y
        s.box("TANK BEAM", s.frame, (d - .03, d + .03), (-v.girder + .006, v.girder - .006), (z + R + .045, z + R + .085), .003)
        s.add(S.turned("AIR TANK", s.frame, [(0, 0), (R * .55, .006), (R * .88, .032), (R, .066), (R, L - .066), (R * .88, L - .032), (R * .55, L - .006), (0, L)], (-d, -y, z), (-d, 9, z), n))
        for m in (y - .10, -y + .10):                                 # a band round it, its two ends up to a member under the bed
            s.add(S.turned("AIR TANK STRAP", "stainless", [(R, 0), (R + .004, 0), (R + .004, .034), (R, .034)], (-d, m - .017, z), (-d, 9, z), n))
            s.box("TANK HOLDER", s.frame, (d - .055, d + .055), (m - .022, m + .022), (z + R - .012, z + R + .012), .003)
            s.box("TANK HOLDER", s.frame, (d - .004, d + .004), (m - .022, m + .022), (z + R, z + R + .050), .001)
        if s.close:
            s.add(*[S.turned("AIR TANK SEAM", s.frame, [(R, 0), (R + .003, .003), (R + .003, .010), (R, .013)], (-d, q, z), (-d, 9, z), 26) for q in (-y + .066, y - .079)],
                  S.turned("DRAIN VALVE", "steel", [(.010, 0), (.010, .018), (.018, .020), (.018, .027), (0, .027)], (-d, .06, z - R), (-d, .06, -9), 8),
                  S.turned("AIR FITTING", "steel", [(.013, 0), (.013, .022), (0, .022)], (-d + .06, -.08, z + R * .86), (-d + .06, -.08, 9), 8))
            U.hose(s, "AIR HOSE", "black", [(d - .06, -.08, z + R * .86 + .018), (d - .06, -.10, z + R + .06), (d - .03, -.20, z + R + .05), (d + .02, -y + .02, z + R + .03)], .007)
    return s.ready()


def hose_tubes(v):
    """Two long tubes for a tank's hoses."""
    s = Bench(v)
    y, L = v.wide / 2 - .16, v.length
    for z in (.58, .78):
        z -= v.hang
        if s.near:                                                    # closed at both ends, a lid that swings, a hasp, straps round both
            n = 28 if s.close else 12
            s.add(S.turned("HOSE TUBE", "alu", [(0, 0), (.090, 0), (.090, .035), (.085, .037), (.085, L - .037), (.090, L - .035), (.090, L), (0, L)], (0, y, z), (-9, y, z), n))
            s.box("HOSE TUBE HASP", "galv", (-.010, .05), (y + .080, y + .094), (z - .018, z + .018), .003)
            for q in (.3, L - .3):
                s.add(S.turned("TANK STRAP", "stainless", [(.0855, 0), (.089, 0), (.089, .04), (.0855, .04)], (-q + .02, y, z), (-9, y, z), n))
        else:
            s.tube("HOSE TUBE", "alu", [(0, y, z), (L, y, z)], .085, v.pick(20, 14, 8))
    for q in (.3, L - .3):
        s.box("TANK HOLDER", s.frame, (q - .02, q + .02), (y - .06, y - .02), (.85 - v.hang, -.10), .003)
        if s.near and not v.ledge:
            s.box("GUARD ARM", s.frame, (q - .02, q + .02), (v.girder + .003, y - .02), (-.18, -.13), .003)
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
    rams.arms(s, (-.75, h + .02), (.02, z0 + .04), (.52, -.52), r=.04)
    for y in (.52, -.52):
        s.tube("TAIL LIFT RAM", "steel", [(-.80, y * .8, h + .12), (-.02, y * .8, h + .18)], .030, 8)
    s.tube("TAIL LIFT TUBE", "chassis", [(-.75, -.75, h + .02), (-.75, .75, h + .02)], .075, 12)
    return s.ready([(.03, .09, w, z0, z0 + 1.72)] if not _lowered(v) else [(.05, 1.77, w, z0, z0 + .06)], shares={"tail_lift": 1.0} if _lowered(v) else None)


def _lowered(v) -> bool:
    """Down before the rear doors open (``trailer_bodies/_closed.OPEN``)."""
    return v._got.get("doors") == "open"


def _hook(s, v, z):
    """The truck's own drawbar coupling (0883e), in a beam between two carriers; beside it the hose heads and sockets for the next trailer."""
    c, g = s.close, v.girder
    n = 24 if c else 12
    U.across(s, "HOOK BEAM", s.frame, rounded([(-g, z - .14), (g, z - .14), (g, z + .14), (-g, z + .14)], .02, 2), -.076, .014, [(q * g * .62, z, .045) for q in (1, -1)])
    for q in (z - .14, z + .126):
        s.box("HOOK BEAM", s.frame, (-.150, -.074), (-g, g), (q, q + .014), .002)
    s.box("HOOK PLATE", "castiron", (-.062, -.040), (-.105, .105), (z - .085, z + .085), .012)
    U.bolts(s, "HOOK BOLT", [(-.040, a * .080, z + b * .060) for a in (1, -1) for b in (1, -1)], (1, 0, 0), .030, .018)
    s.add(rbox("HOOK", "castiron", (.075, .11, .17), (.020, 0, z + .010), .018, 2 if c else 1))
    R = lambda hy, hz: S.ring(hy, hz, 2.8, n, 0, z)                                                   # noqa: E731 – the mouth: a hollow funnel
    s.add(S.loft("HOOK MOUTH", "castiron", [(.022, R(.060, .048)), (.0, R(.075, .058)), (-.052, R(.150, .100)), (-.058, R(.156, .106)), (-.060, R(.150, .100)), (-.052, R(.142, .094)), (-.004, R(.060, .044)), (.010, R(.050, .036))], angle=35, caps=False),
          S.turned("HOOK PIN", "steel", [(0, 0), (.022, .004), (.025, .02), (.025, .19), (0, .19)], (-.022, 0, z - .095), (-.022, 0, 9), 14 if c else 7),
          S.turned("HOOK HEAD", "castiron", [(.040, 0), (.046, .01), (.046, .055), (.030, .075), (0, .078)], (.012, 0, z + .09), (.012, 0, 9), n))
    s.tube("HOOK LEVER", "castiron", [(-.012, .03, z + .125), (-.012, .085, z + .135), (-.02, .20, z + .16), (-.02, .24, z + .165)], .011, 8 if c else 5)
    for y in (1, -1):
        s.side_plate("HOOK CARRIER", s.frame, [(-.155, z + .15), (-.06, z + .15), (-.06, z - .15), (-.13, z - .15), (-.34, -.20), (-.34, -.14), (-.10, -.14)], sorted((y * (g - .012), y * (g + .002))), both=False)
    U.bolts(s, "HOOK BOLT", [(-.12, g + .002, z + q) for q in (-.09, 0, .09)], (0, 1, 0), .024, .014, both=True)
    for q, mat in ((g * .56, "red_hose"), (g * .80, "yellow_hose")):
        s.add(S.turned("COUPLING HEAD", mat, [(0, 0), (.028, 0), (.036, .008), (.036, .030), (.022, .036), (.022, .05), (0, .05)], (.062, q, z + .06), (-9, q, z + .06), n // 2 * 1), rbox("SOCKET", "black", (.045, .080, .085), (.040, -q, z + .06), .008, 1), rbox("SOCKET LID", "black", (.010, .074, .066), (.012, -q, z + .075), .003, 1))
    return s.ready()


def hook(v):
    """A jaw under the rear edge for the eye of the next trailer. z = 0 the bed."""
    s, z = Bench(v), HOOK - v.hang
    if s.near:
        return _hook(s, v, z)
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
        if s.close:
            s.box("STAKE COLLAR", "steel", (-.052, .052), (y - .117, y - .018), (.002, .010), .003, both=True)
            s.box("STAKE GROOVE", "dark", (-.006, .006), (y - .0305, y - .0290), (.10, h - .06), 0, 0, both=True)
    s.box("STAKE", "steel", (-.04, .04), (y - .105, y - .030), (-.02, h), .010, both=True)
    if v.near:
        s.box("STAKE HEAD", "black", (-.044, .044), (y - .109, y - .026), (h, h + .02), .008, both=True)
    return s.ready()


def ring(v):
    """A ring for the straps."""
    s, y = Bench(v), v.wide / 2
    if s.close:                                                       # a pressed cup let into the rail, its ring lies in it on a bridge
        s.add(plate("LASHING PLATE", "galv", rounded([(-.058, -.118), (.058, -.118), (.058, -.014), (-.058, -.014)], .012, 2), SIDE, y - .02, y + .006, holes=[rounded([(-.040, -.104), (.040, -.104), (.040, -.028), (-.040, -.028)], .012, 2)]), both=True)
        s.box("LASHING CUP", "dark", (-.040, .040), (y - .004, y + .0012), (-.104, -.028), 0, 0, both=True)
        s.box("LASHING BRIDGE", "galv", (-.045, .045), (y, y + .016), (-.066, -.050), .004, both=True)
        s.add(bar("LASHING RING", "steel", [(-.030, y + .012, -.050), (-.034, y + .013, -.098), (0, y + .013, -.114), (.034, y + .013, -.098), (.030, y + .012, -.050)], [(.006 * np.cos(a), .006 * np.sin(a)) for a in np.arange(6) * np.pi / 3], (0, 1.0, 0)), both=True)
        return s.ready()
    s.box("LASHING PLATE", "galv", (-.05, .05), (y - .023, y + .007), (-.11, -.02), .004, both=True)
    if v.near:
        s.tube("LASHING RING", "steel", [(-.035, y + .009, -.06), (-.040, y + .013, -.12), (0, y + .015, -.145), (.040, y + .013, -.12), (.035, y + .009, -.06)], .007, 5, both=True)
    return s.ready()


RAIL, GAP = 1.15, .02


def lashing_rail(v):
    """A perforated rail below the edge, for hooks anywhere along the bed: a piece of 1.13 m each."""
    s, y, a = Bench(v), v.wide / 2, RAIL / 2 - GAP / 2
    z0, z1 = -.265, -.175
    holes = [rounded([(d - .024, z0 + .028), (d + .024, z0 + .028), (d + .024, z1 - .024), (d - .024, z1 - .024)], .012, 2) for d in (np.arange(10) - 4.5) * .110] if s.close else ()
    s.add(plate("LASHING RAIL", "galv", [(-a, z0), (a, z0), (a, z1), (-a, z1)], SIDE, y - .060, y - .054, holes=holes), both=True)
    if s.near:
        for d in (-.30, .30):
            s.box("LASHING RAIL HOLDER", "galv", (d - .02, d + .02), (y - .068, y - .060), (z1 - .03, -.14), .001, both=True)
    return s.ready()


def tape(v):
    """White reflecting tape along both sides, in pieces of 1.10 m (R48 6.21: in sight from the side)."""
    s, y = Bench(v), v.wide / 2
    s.lamp("CONTOUR TAPE", "tape_side.L", "tape_white", (1.10, .0016, .050), (0, y + .0008, -.118), (0, 1, 0), 0, "lens_white", both=True)
    if s.close:
        for d in (-.275, .275):
            s.box("TAPE MARK", "galv", (d - .010, d + .010), (y + .0016, y + .0020), (-.128, -.108), 0, 0, both=True)
    return s.ready()


def chocks(v):
    """Two wheel chocks in their holder, a clip over them."""
    s, y1 = Bench(v), v.wide / 2 - .13
    z0, c = max(.50 - v.hang, -.62), s.close
    o = [(.02, 0), (.40, 0), (.40, .030), (.36, .070), (.28, .165), (.22, .225), (.165, .240), (.13, .225), (.02, .035)]
    h = [[(.12, .035), (.27, .035), (.225, .120), (.17, .175), (.155, .165)]]
    for k in range(2):
        a, b = y1 - .17 - k * .19, y1 - k * .19
        s.side_plate("WHEEL CHOCK", "yellow_hose", o, (a, b), both=False, bevel=.006 if c else 0)
        if s.near:
            s.side_plate("WHEEL CHOCK HOLLOW", "dark", h[0], (a - .001, b + .001), both=False)
        for d, z in ((.345, .090), (.30, .145), (.25, .200)) if c else ():
            s.box("WHEEL CHOCK RIB", "yellow_hose", (d - .010, d + .010), (a + .006, b - .006), (z - .007, z + .007), .003)
    top = -.15 if v.ledge else -.20
    if not s.near:
        s.m.parts = [p.moved(t=(0, 0, z0)) for p in s.m.parts]
        s.box("CHOCK HOLDER", s.frame, (.18, .23), (y1 - .40, y1 - .39), (z0 - .01, top), 0, 0)
        return s.ready()
    s.m.parts = [p.moved(t=(0, 0, z0)) for p in s.m.parts]
    s.box("CHOCK HOLDER", s.frame, (.0, .42), (y1 - .39, y1 + .012), (z0 - .010, z0 - .002), .003)
    s.box("CHOCK HOLDER", s.frame, (.0, .42), (y1 + .006, y1 + .012), (z0 - .010, z0 + .030), .002)
    s.box("CHOCK HOLDER", s.frame, (.18, .24), (y1 - .398, y1 - .390), (z0 - .010, top), .002)
    s.box("CHOCK HOLDER", s.frame, (.18, .24), (y1 - .39, y1 - .33), (top - .008, top), .002)
    s.tube("CHOCK CLIP", "steel", [(.10, y1 - .392, z0 + .23), (.10, y1 - .36, z0 + .262), (.10, y1 + .012, z0 + .262), (.10, y1 + .020, z0 + .18)], .006, 6 if c else 4)
    if not v.ledge:
        s.box("GUARD ARM", s.frame, (.18, .24), (v.girder + .01, y1 - .33), (top - .05, top), .004)
    return s.ready()


_SIDE = ("wide", "hang", "girder", "ledge", "paint")
_NO_BEAM = (("-spine", "The beam in the middle leaves no room for that"),)
_LOW = (("low", "Ramps need a bed of at most 1.00 m"), ("open", "Ramps are for an open bed"), ("-bogie", "Ramps need a bed: here the load lies on two beams"))
_BARS = Field("bars", "Bars", (Option("2", "Two", 3), Option("3", "Three", 1), Option("1", "One", .5)))
MODULES = (
    Thing("side_guard", "Side guard", side_guard, weight=5, asks=(*_SIDE, "long"), fields=(_BARS,), fills=True, tall=.28),
    Thing("skirt", "Smooth skirts", skirt, weight=2, asks=(*_SIDE, "long"), fills=True, over=True, tall=.40, needs=(("floor", "Skirts hang from the edge of a bed"),)),
    Thing("tool_box", "Tool box", tool_box, weight=2, asks=_SIDE, fields=(Number("length", "Length", .5, 1.6, .05, "m"),), room=lambda v: v.length, grow="length", likes=.90, tall=.24, behind=True),
    Thing("lockers", "Row of lockers", lockers, weight=.4, asks=_SIDE, fields=(Number("length", "Length", .6, 6.0, .05, "m"),), room=lambda v: v.length, grow="length", likes=3.40, tall=.30, needs=(("floor", "Lockers hang from the edge of a bed"),),
          close=False),
    Thing("fuel_tank", "Fuel tank of the cooling machine", fuel_tank, weight=0, asks=_SIDE, fields=(Number("length", "Length", .8, 1.6, .05, "m"),), room=lambda v: v.length, grow="length", likes=1.35, tall=.62,
          needs=(("cooler", "That tank is for a cooling machine"),)),
    Thing("valves", "Valve cabinet", valves, weight=0, asks=("wide", "hang", "girder", "paint"), room=lambda v: 2.10, tall=.58, needs=(("liquid", "Valves are for a tank"),)),
    Thing("hose_tubes", "Tubes for hoses", hose_tubes, weight=0, asks=("wide", "hang", "girder", "ledge", "paint"), fields=(Number("length", "Length", 1.5, 4.5, .05, "m"),), room=lambda v: v.length, grow="length", likes=2.50, tall=.60,
          needs=(("liquid", "Tubes for hoses are for a tank"),)),
    Thing("pallet_box", "Pallet box", pallet_box, full=True, weight=2, where="under", asks=("flaps", "wide", "hang", "under", "paint"), fields=(Number("length", "Length", .85, 2.5, .05, "m"),), room=lambda v: v.length, grow="length", likes=1.30,
          lanes=("side", "middle"), tall=.66, behind=True, needs=(("floor", "A pallet box hangs under a bed"), *_NO_BEAM)),
    Thing("spare_wheel", "Spare wheel", spare_wheel, weight=2, where="under", asks=("tyre_r", "tyre_w", "rim_r", "rim", "hang", "girder", "under", "paint"), room=lambda v: 2 * v.tyre_r + .04, lanes=("middle",), tall=.56, needs=(*_NO_BEAM, ("-funnels", "The funnels of a silo leave no room for that"))),
    Thing("air_tanks", "Air tanks", air_tanks, weight=5, where="under", asks=("hang", "girder", "paint"), fields=(Field("number", "Number", (Option("2", "Two", 2), Option("1", "One", 1))),),
          room=lambda v: .26 + .34 * (int(v.number) - 1), lanes=("middle",), tall=.32, needs=(*_NO_BEAM, ("-funnels", "The funnels of a silo leave no room for that"), ("-wheel_wells", "Its beams lie where they would hang"))),
    Thing("headboard", "Headboard", headboard, weight=2, where="front", asks=("wide", "paint"), fields=(Number("high", "Height", .3, 2.0, .01, "m"),), room=lambda v: .06, high=lambda v: _BOARD(v) + .02,
          needs=(("floor", "A headboard stands on a bed"),)),
    Thing("power_unit", "Power unit", power_unit, weight=1, where="neck", room=lambda v: .65, high=lambda v: .53),
    Thing("winch", "Winch", winch, weight=1, where="neck", room=lambda v: .47, high=lambda v: .33),
    Thing("ramps", "Ramps", ramps, weight=1, where="rear", asks=("wide", "hang", "ramps"), states=(Field("ramps", "Ramps", (Option("up", "Up", 1), Option("down", "Down", 0))),), room=lambda v: _flat(v) if v.ramps == "down" else .12,
          high=lambda v: .30 if v.ramps == "down" else _long(v), slots=("floor",), special=lambda v: v.ramps == "down", needs=_LOW, moving={"ramps": "Ramps"}),
    Thing("tail_lift", "Tail lift, folded up", tail_lift, weight=1, where="rear", asks=("wide", "hang", "doors"), room=lambda v: 1.78 if _lowered(v) else .10, high=lambda v: 0.0 if _lowered(v) else 1.46, slots=("floor", "low"), moving={"tail_lift": "Tail lift", "tail_arm": "Tail lift arms"}, needs=(("level", "A tail lift needs a level bed"),)),
    Thing("hook", "Coupling for a second trailer", hook, weight=0, where="rear", asks=("hang", "girder", "paint"), room=lambda v: .06, slots=("low", "hook"), couplings=lambda v: {"drawbar": (-.03, HOOK)}, gives=("second",),
          needs=(("floor", "The coupling is fixed under a bed"), ("-light", "Behind a car goes one trailer, not two"), ("-heavy_lines", "Behind heavy modules no second trailer goes")), close=False),
    Thing("stakes", "Stakes", stake, weight=2, where="edge", asks=("wide",), fields=(Number("high", "Height", .4, 2.4, .05, "m"),), step=2.15, high=lambda v: _STAKE(v) + .02),
    Thing("rings", "Lashing rings", ring, weight=3, where="edge", asks=("wide",), step=1.15),
    Thing("lashing_rail", "Lashing rail", lashing_rail, weight=1, where="edge", asks=("wide",), step=RAIL, joined=True),
    Thing("tape", "Reflecting tape", tape, weight=2, where="edge", asks=("wide",), step=RAIL, joined=True),
    Thing("chocks", "Wheel chocks", chocks, weight=1.5, asks=_SIDE, room=lambda v: .43, tall=.47, behind=True),
)
