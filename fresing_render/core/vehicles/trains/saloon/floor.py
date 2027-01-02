"""The floor (task 0905h): sheet laid in rolls with welded joints, turned up at the walls, a rib of metal on its edge; sills with a track at the doors, grit before them, boxes over the wheels,
wells with steps where a door is lower than the floor, hatches."""
from __future__ import annotations

import numpy as np

from ... import machine_kit as M
from ...kit import FRONT, TOP, plate, rbox, rounded
from . import _room as R

UP, BEND = .092, .026                                                                 # how far the sheet goes up the wall, over which radius


def spans(room):
    """[(x0, x1, half, sort)] from end to end: "plain", "door", "well" (steps go down at both sides), "wheel" (boxes at both sides)."""
    P, a, b = room.P, room.x0 - .01, room.x1 + .01
    wall = room.wall.half(P.bed + .05)
    marks = {a, b}
    doors = [(x - h, x + h) for x, h in P.doors]
    boxes = P.housings()
    for p, q in doors + [w[:2] for w in boxes]:
        marks |= {min(max(p, a), b), min(max(q, a), b)}
    out, marks = [], sorted(marks)
    for p, q in zip(marks[:-1], marks[1:]):
        if q - p < .012:
            continue
        m = (p + q) / 2
        box = next((w for w in boxes if w[0] < m < w[1]), None)
        if box:
            out.append((p, q, box[2], "wheel"))
        elif any(u < m < w for u, w in doors):
            out.append((p, q, wall - P.well if P.bed - P.entry > .12 else wall + .05, "well" if P.bed - P.entry > .12 else "door"))
        else:
            out.append((p, q, wall, "plain"))
    return out


def floor(room):
    P, put, both, st, f = room.P, room.put, room.both, room.st, room.bed
    mat = st["floor"]
    for x0, x1, half, sort in spans(room):
        lean = room.wall.half(f + UP) - room.wall.half(f + .02) if sort == "plain" else 0.0
        if sort in ("plain", "wheel"):
            edge = R.soft([(half + lean - .003, f + UP), (half - .003, f), (0, f)], BEND, 5)
            line = np.concatenate([edge[:-1], [[-y, z] for y, z in edge[::-1]]])
            both(rbox("ROOM FLOOR TRIM", "room_alu", (x1 - x0, .004, .014), ((x0 + x1) / 2, half + lean - .005, f + UP - .003), .0015, 1))
        else:
            line = [(half, f), (-half, f)]
        put(R.run("ROOM FLOOR", mat, line, x0, x1, (0.0, f + 1.5)))
        if sort == "door":
            sill(room, x0, x1)
        elif sort == "well":
            well(room, x0, x1, half)
    joints(room)
    hatches(room)


def joints(room):
    """The welds between the rolls, across the car; clear of the doors' grit."""
    f, a, b = room.bed, room.x0, room.x1
    for x in np.arange(a + 1.05, b - .3, 1.20):
        half = min((h for p, q, h, _s in spans(room) if p - .01 <= x <= q + .01), default=1.0) - BEND - .004
        room.put(plate("ROOM FLOOR WELD", "room_dark", [(x - .0016, -half), (x + .0016, -half), (x + .0016, half), (x - .0016, half)], TOP, f, f + .0005))


def sill(room, x0, x1):
    """At a door: a ribbed plate with the track the leaves run in, before it a strip of grit."""
    P, f = room.P, room.bed
    y1 = room.P.S.half(f) - .036                                                         # under the leaves' inner side
    y0, w = y1 - .120, x1 - x0
    m = (x0 + x1) / 2
    line = [(y0, f + .0002), (y0 + .006, f + .0045)]
    for k in range(6):
        y = y0 + .012 + .0105 * k
        line += [(y, f + .0045), (y + .0015, f + .0062), (y + .0055, f + .0062), (y + .0070, f + .0045)]
    t = y1 - .034
    line += [(t, f + .0045), (t + .0004, f - .016), (t + .0136, f - .016), (t + .014, f + .0045), (y1, f + .0045)]
    room.both(R.run("ROOM DOOR SILL", "room_alu", line, x0 + .003, x1 - .003, (0.0, f + 2.0), angle=20),
              rbox("ROOM DOOR TRACK", "room_dirt", (w - .01, .0125, .002), (m, t + .007, f - .0145), 0, 0),
              rbox("ROOM DOOR GRIT", "room_grit", (w - .02, .058, .003), (m, y0 - .034, f + .0012), .001, 1))
    for x in np.linspace(x0 + .09, x1 - .09, 6):
        room.both(R.screw((x, y1 - .010, f + .0045), (0, 0, 1), .0042))


def well(room, x0, x1, half):
    """Steps down to a door that is lower than the floor: a riser and a tread with its yellow nosing each time, cheeks at both sides."""
    P, f, e = room.P, room.bed, room.P.entry
    y1 = room.wall.half(e + .3) + .030
    n = max(2, int(np.ceil((f - e) / .235)))
    rise, deep = (f - e) / n, (y1 - half) / (n - 1) if n > 1 else y1 - half
    m, w = (x0 + x1) / 2, x1 - x0
    for k in range(n):
        y, z = half + deep * k, f - rise * (k + 1)
        room.both(R.run("ROOM STEP RISER", "room_alu", [(y - .001, z + rise - .003), (y - .001, z)], x0, x1, (9.0, z + rise / 2)))
        for q in np.arange(z + .035, z + rise - .03, .016):
            room.both(rbox("ROOM STEP RIB", "room_alu", (w - .06, .0036, .006), (m, y + .0008, q), .0012, 1))
        if k < n - 1:
            room.both(R.run("ROOM STEP", room.st["floor"], [(y - .001, z), (y + deep, z)], x0, x1, (y, z + 1.0)))
        room.both(rbox("ROOM STEP NOSE", "room_alu", (w - .004, .046, .005), (m, y - .020, z + rise + .0012), .002, 1), rbox("ROOM STEP NOSE", "room_grit", (w - .02, .030, .002), (m, y - .024, z + rise + .0036), 0, 0),
                  rbox("ROOM STEP NOSE", "room_alu", (w - .004, .004, .026), (m, y + .0012, z + rise - .010), .0015, 1))
    for k, x in ((1, x0), (-1, x1)):
        p = M.slab("ROOM STEP CHEEK", room.st["panel"], rounded([(half - .002, e - .01), (y1, e - .01), (y1, f + UP), (half - .002, f + .001)], 0, 1), FRONT, x - .006 if k > 0 else x - .002, x + .002 if k > 0 else x + .006, 0)
        room.both(p)
    sill_low(room, x0, x1, e)


def sill_low(room, x0, x1, z):
    y1 = room.P.S.half(z) - .060
    y0, m, w = y1 - .10, (x0 + x1) / 2, x1 - x0
    room.both(rbox("ROOM DOOR SILL", "room_alu", (w - .006, .10, .006), (m, (y0 + y1) / 2, z + .002), .002, 1))
    for k in range(6):
        room.both(rbox("ROOM DOOR SILL RIB", "room_alu", (w - .02, .004, .002), (m, y0 + .012 + .0145 * k, z + .006), .0008, 1))


def boxes(room, got=None):
    """Over the wheels: a box with the floor's sheet on its top and rounded edges. ``got``: the seats on it, in a low tram the box reaches out below them."""
    P, f = room.P, room.bed
    for x0, x1, y0, lid in P.housings():
        a, b = max(x0, room.x0 - .01), min(x1, room.x1 + .01)
        for k in (1, -1):
            y = reach(got, x0, x1, y0, k) if lid - f > .25 else y0
            room.put(*[p if k > 0 else p.mirrored() for p in one_box(room, a, b, y, lid)])


def reach(got, x0, x1, y0, k):
    """How far into the aisle a tall box goes: below the seats on it, and as far as the feet of who sits there."""
    if got is None:
        return y0
    mine = [abs(y) - .25 for x, y, *_ in got.seats if x0 < x < x1 and y * k > 0] + [abs(y) - .66 for x, y, *_ in got.benches[k] if x0 - .2 < x < x1 + .2]
    return min([y0, *(max(.17, q) for q in mine)])


def one_box(room, a, b, y0, lid):
    """The box on the left side, from a to b."""
    st, f = room.st, room.bed
    y1 = room.wall.half(lid) - .001
    line = R.soft([(y0, f + UP - .02), (y0, lid), (y1, lid)], .022, 5)
    out = [R.run("ROOM WHEEL BOX", st["panel"], line, a, b, (0.0, lid + 1.0)), rbox("ROOM WHEEL BOX TRIM", "room_alu", (b - a - .01, .004, .030), ((a + b) / 2, y0 - .0022, lid - .034), .0015, 1)]
    for x in (a, b):
        if abs(x) < room.x1 - .02:
            out.append(M.slab("ROOM WHEEL BOX END", st["panel"], rounded([(y0 + .001, f), (y1 + .02, f), (y1 + .02, lid), (y0 + .001, lid)], [0, 0, 0, .022], 5), FRONT, x - .003, x + .003, .001, seg=1))
    if b - a > 1.2:                                                                      # a lid one lifts off to reach the wheel
        m = (a + b) / 2
        out.append(M.slab("ROOM WHEEL HATCH", st["panel"], rounded([(m - .42, f + .115), (m + .42, f + .115), (m + .42, lid - .065), (m - .42, lid - .065)], .02, 3), np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), y0 - .004, y0 + .001, .0015, seg=1))
        for x in (m - .38, m + .38):
            for z in (f + .135, lid - .085):
                out += _each(R.screw((x, y0 - .004, z), (0, -1, 0)))
    return out


def _each(p):
    return list(p) if isinstance(p, (list, tuple)) else [p]


def hatches(room):
    """Two lids in the aisle to reach what is below: an alu frame, the same sheet in it, four locks."""
    if room.style == "back":
        return
    f, st = room.bed, room.st
    at = [x for x in (room.L * .33, -room.L * .33) if all(abs(x - q) > h + .40 for q, h in room.P.doors)] or [(a[0] + b[0]) / 2 for a, b in zip(room.P.doors[:-1], room.P.doors[1:])][:2]
    for x in at:
        o, i = rounded([(x - .30, -.225), (x + .30, -.225), (x + .30, .225), (x - .30, .225)], .012, 3), rounded([(x - .288, -.213), (x + .288, -.213), (x + .288, .213), (x - .288, .213)], .008, 3)
        room.put(plate("ROOM HATCH FRAME", "room_alu", o, TOP, f - .002, f + .0012, holes=(i,)), plate("ROOM HATCH GAP", "room_dirt", i, TOP, f, f + .0004),
                 plate("ROOM HATCH", st["floor"], M.grown(i, -.0025), TOP, f, f + .0011))
        for u in (-1, 1):
            for w in (-1, 1):
                room.put(R.turned("ROOM HATCH LOCK", "room_steel", [(0, .0005), (.006, .0005), (.0065, .0016), (.013, .0014), (.014, 0)], "z", at=(x + u * .255, w * .185, f + .0011), n=16))


__all__ = ["boxes", "floor", "spans"]
