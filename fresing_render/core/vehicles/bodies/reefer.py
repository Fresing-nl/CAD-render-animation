"""Refrigerated body: thick insulated walls, stainless rear frame, its cooling unit over the cab or under the floor (task 0883g).

With the unit over the cab its ``open`` space is checked against the cab's height; else the unit hangs on the frame (``chassis/cooling.py``).
"""
from __future__ import annotations

import numpy as np

from .. import kit
from ..kit import rbox, rect
from . import _fittings as H, _inside as I, _places as S
from ..truck_frame import Body, Field, Option
from ._closed import CARGO, FLOOR, OPEN, REAR, SUB, Closed, base, bearing, front, height, roof, side_door, wall

USUAL, WIDE, UNIT = 2.65, 2.60, (1.82, .64, .66)         # the unit: wide, deep, high (REF-bodies-closed.md)


def high(v):
    return v.height or USUAL


def unit(b, d1, z1, wide=UNIT[0], deep=UNIT[1], tall=UNIT[2]):
    """The cooling unit on the front wall, of no make: a round-edged shell over a dark frame, two fans behind a grille of slats, louvres in its cheeks, two doors with their catches below,
    a panel with its lamp, and what goes down from it: two lagged pipes and a cable."""
    h, z0, a, close = wide / 2, z1 - tall, d1 - deep, b.v.close
    b.zone = 0
    if not b.near:
        b.box("COOLER", "plate_white", (a + .03, d1), (-h, h), (z0, z1), 0, seg=0)
        b.box("COOLER GRILLE", "black", (a + .025, a + .04), (-h + .12, h - .12), (z0 + .235, z1 - .115), 0, seg=0)
        b.zone = 1
        return
    b.box("COOLER FRAME", "chassis", (a + .10, d1), (-h + .06, h - .06), (z0 - .03, z1 - .06), .010)
    g0, g1, gy = z0 + .235, z1 - .115, h - .12                               # the grille's opening
    if close:                                                                # the shell with the grille's opening cut in it
        M = kit.manifold(rbox("", "", (deep - .07, wide, tall - .16), (-(a + .05 + d1 - .02) / 2, 0, (z0 + .16 + z1) / 2), .075, 5)) - kit.manifold(rbox("", "", (.16, 2 * gy, g1 - g0), (-(a + .05), 0, (g0 + g1) / 2), .025, 3))
        shell = kit.solid("COOLER", "plate_white", M, 32)
        b.put(shell)
        b.box("COOLER GRILLE", "dark", (a + .115, a + .125), (-gy, gy), (g0, g1), 0, seg=0)
        for y in (-gy / 2, gy / 2):
            H.fan(b, a + .082, y, (g0 + g1) / 2, (g1 - g0) / 2 - .012, -1, guard=False)
    else:
        b.box("COOLER", "plate_white", (a + .05, d1 - .02), (-h, h), (z0 + .16, z1), .075, seg=2)
        b.box("COOLER GRILLE", "black", (a + .040, a + .09), (-gy, gy), (g0, g1), .02)
        for y in (-gy / 2, gy / 2):
            b.rod("FAN", "dark", [(a + .034, y, (g0 + g1) / 2), (a + .041, y, (g0 + g1) / 2)], (g1 - g0) / 2 - .012, 12)
    b.box("COOLER", "plate_white", (a + .02, d1 - .10), (-h + .03, h - .03), (z0, z0 + .150), .045, seg=b.v.pick(4, 1, 1))
    for z in np.arange(g0 + .020, g1 - .010, .030 if close else .060):       # the slats: thin, leaning, inside the shell's edge
        b.across("COOLER SLAT", "black", [(a + .076, z + .004), (a + .052, z - .012), (a + .052, z - .0155), (a + .076, z + .001)] if close else [(a + .050, z), (a + .030, z - .016), (a + .030, z - .022), (a + .050, z - .010)], -gy, gy)
    for y in (-.02, 0, .02) if close else (0,):
        b.box("COOLER SLAT", "black", (a + (.050 if close else .028), a + .078), (y * 25 - .004, y * 25 + .004), (g0, g1), .001)
    for d in np.arange(a + .17, d1 - .12, .034 if close else .11):           # its cheeks
        if close:
            b.upright("COOLER SLAT", "black", [(d, h - .004), (d + .020, h - .004), (d + .026, h + .005), (d + .023, h + .005)], z0 + .27, z1 - .14, both=True)
        else:
            b.box("COOLER SLAT", "black", (d, d + .028), (h - .010, h + .004), (z0 + .27, z1 - .14), .004, both=True)
    q = a + .02
    b.box("COOLER SEAM", "dark", (q - .0012, q + .020), (-.002, .002), (z0 + .012, z0 + .140), 0, seg=0)
    b.box("COOLER CATCH", "black", (q - .006, q + .010), (.52, .60), (z0 + .055, z0 + .095), .006, both=True)
    b.box("COOLER PANEL", "black", (q - .003, q + .010), (.18, .34), (z0 + .045, z0 + .105), .006)
    b.box("COOLER PANEL", "mark_green", (q - .0045, q), (.195, .215), (z0 + .068, z0 + .080), .001)
    if close:
        for y in (.52, .60):
            b.box("COOLER CATCH", "steel", (q - .009, q - .004), (y - .001 - .034 * (y > .55), y + .035 * (y < .55)), (z0 + .071, z0 + .079), .002, both=True)
        b.box("COOLER PANEL", "gloss", (q - .0042, q), (.228, .328), (z0 + .056, z0 + .094), .001)
        b.box("COOLER FRAME", "chassis", (d1 - .010, d1), (h - .070, h - .008), (z0 - .03, z1 - .08), .002, both=True)
        b.rivets([(d1 - .010, s * (h - .030), z) for s in (1, -1) for z in np.arange(z0 + .02, z1 - .1, .12)], .009, both=False, look="front", mat="steel")
    low = -.02                                                                # the pipes, lagged in black, and the cable: down the wall, clipped to it
    for y, r, m in ((h - .20, .019, "black"), (h - .25, .013, "black"), (h - .29, .007, "grey")):
        pts = [(d1 - .10, y, z0 + .01), (d1 - .06, y, z0 - .05), (d1 - .004 - r, y, z0 - .13), (d1 - .004 - r, y, low)]
        if deep < UNIT[1]:                     # a van has only 50 mm behind the cab, run inside the insulated front wall
            pts = [(d1 - .10, y, z0 + .01), (d1 - .055, y, z0 - .026), (d1 + .026, y, z0 - .086), (d1 + .026, y, low)]
        b.rod("COOLER PIPE", m, pts, r, 10 if close else 5, spline=5 if close else 0)
    for z in np.arange(low + .15, z0 - .16, .42 if close else .84):
        b.box("COOLER PIPE", "galv", (d1 + .002, d1 + .050) if deep < UNIT[1] else (d1 - .044, d1 - .001), (h - .305, h - .172), (z - .010, z + .010), .003)
    b.zone = 1


def evaporator(b, d0, z1):
    """The cold end of the unit, under the roof inside: a housing that slopes back, three fans, the tray and its drain."""
    zt, zb, y, close = z1, z1 - .26, .82, b.v.close
    o = [(d0, zt), (d0 + .60, zt), (d0 + .62, zt - .03), (d0 + .60, zb + .07), (d0 + .50, zb + .02), (d0, zb)]
    b.across("EVAPORATOR", "plate_white", o, -y, y, bevel=.008 if close else 0)
    for q in (-.52, 0, .52):
        H.fan(b, d0 + .622, q, z1 - .118, .088, 1)
    b.across("EVAPORATOR TRAY", "stainless", [(d0, zb - .003), (d0 + .50, zb + .017), (d0 + .605, zb + .067), (d0 + .612, zb + .060), (d0 + .50, zb + .004), (d0, zb - .018)], -y - .006, y + .006)
    b.rod("EVAPORATOR DRAIN", "plate_white", [(d0 + .06, y - .06, zb - .004), (d0 + .06, y - .06, FLOOR + .01)], .012, 10)
    b.rod("DRAIN CUP", "stainless", [(d0 + .06, y - .06, FLOOR - .002), (d0 + .06, y - .06, FLOOR + .016)], (.045, .036), b.v.pick(18, 9, 4))
    if close:
        for q in (-.26, .26):                                                # its panels' joints, screws
            b.box("EVAPORATOR SEAM", "grey", (d0 + .10, d0 + .622), (q - .001, q + .001), (zb + .02, zt), 0, seg=0)
        b.rivets([(d0 + .6205 - .125 * (z1 - .03 - z), s * q, z) for s in (1, -1) for q in (.39, .655, .79) for z in (z1 - .045, z1 - .175)], .005, both=False, look="x")


def two_rooms(b, d):
    """The wall between the two rooms, .08 m thick, with a wide door, and the second evaporator behind it."""
    y, z1, a, t = b.h - .067, b.top - .09, .55, min(FLOOR + 2.0, b.top - .24)
    hole = rect(-a, FLOOR + .012, a, t, .02, 2)
    b.put(kit.plate("COLD WALL", "plate_white", rect(-y, FLOOR, y, z1, 0, 1), kit.FRONT, -d - .04, -d + .04, 0, "body", (hole,)))
    b.put(kit.plate("COLD WALL FRAME", "stainless", rect(-a - .06, FLOOR + .002, a + .06, t + .06, .02, 1), kit.FRONT, -d - .046, -d + .046, 0, "body", (hole,)))
    b.put(kit.plate("COLD DOOR", "plate_white", rect(-a + .006, FLOOR + .018, a - .006, t - .006, .02, 1), kit.FRONT, -d - .052, -d + .030))
    b.box("COLD DOOR GRIP", "stainless", (d + .050, d + .085), (a - .16, a - .12), (FLOOR + .90, FLOOR + 1.20), .006)
    for z in (FLOOR + .30, t - .30):
        b.box("COLD DOOR HINGE", "stainless", (d + .040, d + .060), (-a - .05, -a + .16), (z - .025, z + .025), .005)
    evaporator(b, d + .045, b.top - .088)
    b.box("STRIP RAIL", "stainless", (d - .075, d - .053), (-a - .03, a + .03), (t - .045, t), .003)              # eight strips on a rail before the door
    w = 2 * a / 7.2
    for k in range(8):
        q = -a - .02 + (2 * a + .04 - w) * k / 7
        b.box("STRIP CURTAIN", "milk", (d - .068 + .006 * (k % 2), d - .065 + .006 * (k % 2)), (q, q + w), (FLOOR + .02, t - .040), 0, seg=0)


def guard(b, half):
    """Bars that keep the load off the front wall, so that the air can come back behind it."""
    for y in np.linspace(-half + .10, half - .10, b.v.pick(9, 5, 3)):
        b.box("AIR GUARD", "alu", (.080, .156), (y - .015, y + .015), (FLOOR + .10, FLOOR + 1.30), .003)
    for z in (FLOOR + .10, FLOOR + 1.27):
        b.box("AIR GUARD", "alu", (.155, .167), (-half + .06, half - .06), (z, z + .05), .002)


def duct(b, d0, d1):
    """The cold air's way over the load: a flat duct of cloth under the roof, open at its sides."""
    z, w = b.top - .090, .325
    n = max(2, round((d1 - d0) / (.30 if b.v.close else 1.2)))
    b.run("AIR DUCT", "plate_white", [(-w, z), (-w, z - .06), (-w + .07, z - .115), (0, z - .125), (w - .07, z - .115), (w, z - .06), (w, z)], d0, d1)
    for d in np.linspace(d0 + .05, d1 - .05, n):
        b.run("AIR DUCT RIB", "grey", [(-w - .002, z), (-w - .002, z - .061), (-w + .069, z - .117), (0, z - .127), (w - .069, z - .117), (w + .002, z - .061), (w + .002, z)], d - .006, d + .006)


def rooms(b, v, first, last, behind) -> list:
    """[(from, to), …] that can be filled: ``first`` metres behind the front wall, ``last`` before the rear, ``behind`` the wall between two rooms (its door needs the room)."""
    if v.rooms != "two" or v.partition != "none":
        return [(first, b.L - last)]
    d = I.split_at(v)
    return [(first, d - .14), (d + .045 + behind, b.L - last)]


def meat(b, d0, d1, y):
    """Rails for hanging meat under the roof, their hangers, hooks that slide on them."""
    top = b.top - .088
    n = b.v.pick(5, 5, 3)
    at = np.linspace(-y + .28, y - .28, n)
    for w in at:
        b.box("MEAT RAIL", "galv", (d0, d1), (w - .006, w + .006), (top - .20, top - .14), .002, seg=1)
        for d in np.arange(d0 + .25, d1 - .1, .19 if b.v.close else .60):
            b.rod("MEAT HOOK", "stainless", [(d, w - .016, top - .150), (d, w, top - .132), (d, w + .016, top - .150), (d, w + .014, top - .27), (d, w - .02, top - .31), (d, w - .04, top - .28)], .005, 5 if b.v.close else 3)
    for d in np.linspace(d0 + .10, d1 - .10, max(3, round((d1 - d0) / 1.2))):
        b.box("MEAT RAIL BEAM", "alu", (d - .025, d + .025), (-y + .013, y - .013), (top - .062, top - .001), .004)
        for w in at:
            b.box("MEAT RAIL HANGER", "galv", (d - .02, d + .02), (w - .010, w + .010), (top - .16, top - .058), 0, seg=0)


def make(v, w=WIDE, size=UNIT, door=None):
    b = Closed(v, high(v), w)
    behind, beside = v.open in ("rear", "all"), v.open in ("side", "all")
    metal = "stainless" if v.look == "steel" else "alu"
    things, holes, rim = S.Things(b, v), {}, "stainless" if v.frame == "usual" else v.frame
    base(b, floor="alu", sill=metal, ribs=.079)
    front(b, wall=.075, trim="body", r=.035)
    S.cut_front(b, things)
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            hole = holes[name] = things.holes(name) if v.places is not None else (side_door(b, b.L * .42 if door is None else door, min(b.top - .24, FLOOR + 2.02), share=1.0 if beside else 0.0),) if v.side_door in (name, "both") else ()
            (wall if v.places is None else S.side_wall)(b, "plain", hole, thick=.052)
            if b.near and v.look == "steel":                                 # a bump rail and a scuff plate along the foot
                for a, e in S.spans(.12, b.L - .10, hole, .216, .46):
                    b.across("SCUFF PLATE", "stainless", rect(a, .216, e, .46, .01, 1), b.h - .013, b.h - .009, both=True)
                    b.rivets([(d, b.h - .009, z) for d in np.arange(a + .05, e - .03, .20) for z in (.232, .445)], .0055, mat="stainless")
                for a, e in S.spans(.12, b.L - .10, hole, .47, .51):
                    b.box("BUMP RAIL", "stainless", (a, e), (b.h - .012, b.h + .004), (.47, .51), .006, both=True)
    roof(b, trim="body", wall=.075, bows=False)
    S.cut_roof(b, things)
    fr = S.rear_of(b, v, things, behind, rim, (b.h - .0085, .190), post=.085, head=.18, **({"leaf": .078, "metal": rim if rim != "alu" else "stainless", "hinges": 5} if v.rear == "double" else {}))
    if b.near:
        b.box("DOOR STAY", "stainless", (b.L - .090, b.L + .003), (-fr[0], fr[0]), (FLOOR + .011, FLOOR + .0135), .001)       # the scuff plate on the sill
    boxes = [((0, b.L), (-b.h, b.h), (.04, b.top))]
    if v.unit == "front":
        unit(b, .006, b.top - .06, *size)
        boxes.append(((-size[1], 0), (-size[0] / 2, size[0] / 2), (b.top - .06 - size[2], b.top - .06)))
    if b.near and S.shows(v):                                        # the evaporator under the roof
        evaporator(b, .08, b.top - .088)
    if S.shows(v):
        if v.rooms == "two" and v.partition == "none" and b.near:            # frozen at the front, chilled behind: a thick wall with a door, a second cold end
            two_rooms(b, I.split_at(v))
        if v.meat == "yes" and v.cargo == "none" and b.near:
            for p, q in rooms(b, v, .80, .30, .80):
                meat(b, p, q, b.h - .069)
        I.inside(b, v, .069, .081, holes, fr[0], fr[2], cold=True)
        for p, q in rooms(b, v, .70, .2, 1.10):
            I.load(b, v, p, q, 2.42)
        if b.near:
            guard(b, b.h - .069)
            if v.meat != "yes" and v.lights != "round" and v.partition == "none" and not [i for i in v.places or () if i["wall"] == "roof"]:
                for p, q in rooms(b, v, .72, .9, .72):
                    duct(b, p, q)
    things.draw()
    m = b.finish(boxes, logo=-.0115)
    if v.places is not None:
        things.sticker(m)
    return m


def check(v, lay):
    yield from S.nothing_opens(v)
    yield from I.check(v, high(v))
    if v.rooms == "two" and v.partition != "none":
        yield "Two rooms have their own thick wall between them: choose no partition wall", ("body_partition",)
    if v.rooms == "two" and v.deck != "none":
        yield "The second floor would go through the wall between the two rooms", ("body_deck",)
    if v.meat == "yes" and v.deck != "none":
        yield "Under meat rails there is no room for a second floor", ("body_deck",)
    if v.meat == "yes" and v.cargo != "none":
        yield "Meat rails hang where the load stands: leave it empty", ("body_cargo",)
    if v.unit == "front":
        room, need = lay.frame_z + SUB + high(v) - .06 - lay.top, UNIT[2] + .06
        if room < need - 1e-6:
            yield f"A cooling unit over the cab needs {need:.2f} m above the cab; {max(0, room):.2f} m are free", ("body_unit", "roof", "body_height", "cab")
    elif "cooler" not in lay.tags and lay.many("left")[1] and lay.many("right")[1]:
        yield "The cooling unit has no place: put it over the cab, or on a side of the frame", ("body_unit", "right", "left")


def walls(v, lay):
    t = SUB + high(v) - .06
    return S.walls(v, lay, high(v), WIDE, top=.24, unit=(UNIT[0] / 2, t - UNIT[2], t) if v.unit == "front" else None)


def stands(v):
    return [["door", {"wall": w, "at": round(v.bed * .42, 3)}] for w in ("right", "left") if v.side_door in (w, "both")]


def usual(own):
    return REAR if own.get("unit") != "under" else {**REAR, "right": ("cooler", "side_guard")}


FIELDS = (Field("unit", "Cooling unit", (Option("front", "Over the cab", 5), Option("under", "Under the floor", 2))),
          Field("look", "Finish", (Option("smooth", "Smooth", 3), Option("steel", "Stainless rails", 2))),
          Field("rear", "Rear", (Option("double", "Two doors", 4), Option("roller", "Roller door", 1), S.CLOSED)),
          Field("side_door", "Door in the side", (Option("none", "None", 4), Option("right", "On the right", 2), Option("left", "On the left", .3), Option("both", "On both sides", .2))),
          height(2.2, 3.0), OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)), CARGO, S.PLACES,
          Field("rooms", "Rooms", (Option("one", "One", 1), Option("two", "Two, each with its own cold", 0)), group=I.MORE), Field("meat", "Meat rails", (Option("none", "None", 1), Option("yes", "Rails with hooks", 0)), group=I.MORE),
          *(f for f in I.fields() if f.id != "skin"))
MODULE = Body("reefer", "Refrigerated body", make, version=3, weight=4, fields=FIELDS, length=(4.2, 9.6, .05, 7.2), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: WIDE, floor_at=FLOOR, bearing=bearing, conditioned=True,
              gives=("floor", "closed", "cold"), mass=lambda v: 1.1 + .27 * v.bed + I.heavier(v), asks=("bed", "tyres_up", "side_steps"), over_tyres=.10, usual=usual, check=check,
              walls=walls, stands=stands, short=("side_door",), says=lambda v: I.says(v, high(v)))
