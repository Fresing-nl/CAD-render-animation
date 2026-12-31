"""The walls (task 0905h): panels with rolled edges and dark gaps from joint to joint, a deep moulding round every window, a rail under them, the cove with its lids up to the ceiling."""
from __future__ import annotations

import math

import numpy as np

from ... import machine_kit as M
from ...kit import FRONT, bar, cross, plate, rbox, rounded, tube
from .._side import box, grown, union
from . import _room as R

DEEP = .068                                                                          # from the lining to the pane


def bays(room, edge=.052):
    """What lies between the doors' frames: [(x0, x1)]."""
    q = [room.x0, *sorted(k for x, h in room.P.doors for k in (x - h - edge, x + h + edge)), room.x1]
    return [(a, b) for a, b in zip(q[::2], q[1::2]) if b - a > .03]


def heads(room):
    """Heights: (the window mouldings' lower edge, their upper edge = where the cove begins)."""
    P = room.P
    lo, hi = P.bed + P.sill, P.bed + P.head
    top = {"shell": P.door_z[1] + .022, "bench": hi + .045, "back": min(hi - .02, room.top - .085), "old": hi + .070}[room.style]
    return lo + .030, top


def cove(room):
    """The line across from the wall to the ceiling: [(y, z)] on the left, and where it ends (y)."""
    _lo, z = heads(room)
    w, cz = room.wall.half(z), room.top
    line, r, end = {
        "shell": ([(w + .012, z), (w - .085, z + .006), (w - .110, z + .050), (.86, cz - .012), (.835, cz)], [.022, .03, .012], .835),
        "bench": ([(w + .012, z), (w - .030, z + .004), (w - .046, z + .020), (.790, cz - .010), (.770, cz)], [.012, .02, .010], .770),
        "back": ([(w + .012, z), (w - .010, z + .002), (w - .060, cz - .004), (w - .085, cz)], [.02, .03], w - .085),
        "old": ([(w + .012, z), (w - .022, z + .003), (w - .034, z + .022), (.80, cz - .014), (.775, cz)], [.012, .02, .02], .775)}[room.style]
    return R.soft(line, r, 5), end


def walls(room, holes):
    P, W, st, S = room.P, room.wall, room.st, room.S
    lo, hi = heads(room)
    clear = [c for _o, cs, *_ in holes for c in cs]
    gone = union([grown(P.door(x, h), .004) for x, h in P.doors] + P.arches())
    ground = box(room.x0, W.at_z(P.bed) - .03, room.x1, W.at_z(hi) + .04) - union([grown(c, .016) for c in clear])
    if not gone.is_empty():
        ground = ground - gone
    W.sheet("ROOM GROUND", "room_dirt", ground, d=-.012)
    s0, s1, s2 = W.at_z(P.bed + .080), W.at_z(lo), W.at_z(hi)
    lower = "room_wood" if room.style == "old" else st["wall"]
    boxes = P.housings()
    for a, b in bays(room):
        mine = sorted([c for c in clear if c.bounds()[0] > a - .05 and c.bounds()[2] < b + .05], key=lambda c: c.bounds()[0])
        posts = [(p.bounds()[2] + q.bounds()[0]) / 2 for p, q in zip(mine[:-1], mine[1:])]
        cuts = [a, *posts, b]
        for p, q in zip(cuts[:-1], cuts[1:]):                                             # under the windows
            n = max(1, round((q - p) / 1.6))
            for k in range(n):
                u, w = p + (q - p) * k / n + .002, p + (q - p) * (k + 1) / n - .002
                f = max((lid for x0, x1, _y, lid in boxes if x0 < (u + w) / 2 < x1), default=0)
                c = box(u, W.at_z(f + .002) if f else s0, w, s1 - .003, .004, 2)
                if not gone.is_empty():
                    c = c - gone
                W.panel("ROOM WALL", lower, c, r=.003, deep=.010)
            upper(room, box(p + .002, s1 + .003, q - .002, s2, .004, 2) - gone if not gone.is_empty() else box(p + .002, s1 + .003, q - .002, s2, .004, 2), [c for c in mine if p - .05 < c.bounds()[0] and c.bounds()[2] < q + .05])
        rail(room, a, b, lo)
    for x, h in P.doors:                                                                 # over a door that ends under the cove
        z1 = W.at_z(P.door_z[1] - .02)
        if s2 - z1 > .03 and P.door_z[1] < room.top - .03:
            W.panel("ROOM DOOR HEAD", st["panel"], box(x - h - .050, z1, x + h + .050, s2, .004, 2) - gone, r=.003, deep=.010)
    coves(room)
    glazing(room, clear)


def upper(room, c, panes):
    """One pressed moulding round a window: the wall panel, its rounded lip and the reveal back to the pane, with the pane's rubber."""
    W = room.wall
    if not panes:
        return W.panel("ROOM WINDOW PANEL", room.st["panel"], c, r=.003, deep=.010)
    hole = union(panes)
    lip = grown(hole, .034, 24)
    face = c - lip
    W.panel("ROOM WINDOW PANEL", room.st["panel"], face, r=.0002, deep=.010)
    prof = [(.0345, 0.0), (.026, -.0008), (.018, -.0045), (.013, -.011), (.0105, -.020), (.006, -DEEP + .004)]
    W.ring("ROOM WINDOW REVEAL", room.st["panel"], hole, prof, aim=True)
    W.ring("ROOM WINDOW RUBBER", "room_rubber", hole, [(.0085, -DEEP + .013), (.0035, -DEEP + .016), (-.004, -DEEP + .0145), (-.0085, -DEEP + .006), (-.0085, -DEEP)], aim=True)


def rail(room, a, b, z):
    """Under the windows a flat rail of metal over the joint, screwed on."""
    W = room.wall
    if b - a < .25 or room.style == "back":
        return
    s = W.at_z(z)
    W.panel("ROOM WINDOW RAIL", "room_alu", box(a + .004, s - .011, b - .004, s + .011, .003, 2), d=.0035, r=.0015, deep=.004)
    for x in np.linspace(a + .06, b - .06, max(2, int((b - a) / .55))):
        R3, t = W.frame(1, x, z - .02, z + .02, .0035)
        room.both(R.screw(t, R3[:, 2], .0038))


def coves(room):
    """The lids along the ceiling's edge, one beside the other, each with two locks; closed at a door that reaches higher than they begin."""
    from .signs import on_cove
    P, st = room.P, room.st
    line, _end = cove(room)
    high = P.door_z[1] > heads(room)[1] + .01
    for a, b in (bays(room, .0) if high else [(room.x0, room.x1)]):
        n = max(1, round((b - a) / 1.75))
        for k in range(n):
            p, q = a + (b - a) * k / n + .002, a + (b - a) * (k + 1) / n - .002
            room.both(R.run("ROOM COVE", st["panel"], line, p, q, (0.0, None)))
        room.both(R.run("ROOM COVE GROUND", "room_dirt", line + [.006, .006], a, b, (0.0, None)))
        for x in (a, b):
            if abs(x) < room.x1 - .02:
                out = closed(room, line, room.top + .004)
                room.both(M.slab("ROOM COVE END", st["panel"], out, FRONT, x - .003, x + .003, .001, seg=1))
        if room.style == "shell":                                                        # two locks in every lid's lower edge
            for k in range(n):
                for u in (.16, .84):
                    for side in (1, -1):
                        Rm, t, tall = on_cove(room, a + (b - a) * (k + u) / n, side)
                        room.put(*R.laid([R.turned("ROOM COVE LOCK", "room_steel", [(0, .0005), (.005, .0005), (.0055, .0022), (.011, .0018), (.012, 0)], "z", at=(0, .014 - tall / 2, 0), n=16)], Rm, t))
    if high:
        doorheads(room)


def closed(room, line, top):
    """A lid's outline shut along the lining behind it, wherever that leans to."""
    z = np.linspace(top, line[0, 1], 7)[:-1]
    return np.concatenate([line, [[max(room.wall.half(q) + .008, line[-1, 0] + .001), q] for q in z]])


def doorheads(room):
    """Over a door as high as the ceiling's edge: a case for its drive, or only the ceiling's own edge in a round car."""
    P, cz = room.P, room.top
    zd = P.door_z[1] - .035
    if room.style == "bench":                                                            # along the round roof from the door's frame to the ceiling's edge
        z = np.linspace(P.door_z[1] + .012, cz - .014, 6)
        line = [(room.wall.half(q) + .001, q) for q in z] + [(cove(room)[1], cz)]
        for x, h in P.doors:
            room.both(R.run("ROOM DOOR CASE", room.st["panel"], np.array(line), max(x - h - .056, room.x0), min(x + h + .056, room.x1), (0.0, None)))
        return
    if cz - zd < .06:
        return
    w = room.wall.half(zd)
    e = cove(room)[1] if room.style == "old" else w - .185                                  # there the ceiling begins farther in
    line = R.soft([(w + .02, zd), (w - .150, zd + .004), (w - .170, zd + .040), *([(w - .180, cz - .010)] if e < w - .19 else []), (e, cz)], [.02, .03], 5)
    for x, h in P.doors:
        a, b = max(x - h - .10, room.x0), min(x + h + .10, room.x1)
        room.both(R.run("ROOM DOOR CASE", room.st["panel"], line, a, b, (0.0, None)))
        for q in (a, b):
            if abs(q) < room.x1 - .02:
                room.both(M.slab("ROOM DOOR CASE END", room.st["panel"], closed(room, line, cz), FRONT, q - .003, q + .003, .001, seg=1))


def glazing(room, clear):
    """In some cars the upper part of a window tilts in: its bar and the catch."""
    W = room.wall
    if room.style not in ("old", "bench"):
        return
    for i, c in enumerate(clear):
        x0, z0, x1, z1 = c.bounds()
        if x1 - x0 < .5 or (room.style == "bench" and i % 2):
            continue
        s = z1 - .235
        W.panel("ROOM TILT BAR", "room_alu", box(x0 - .004, s - .013, x1 + .004, s + .013), d=-DEEP + .020, r=.003, deep=.018)
        for x in (x0 + .16, x1 - .16):
            W.panel("ROOM TILT CATCH", "room_dark", box(x - .026, s + .004, x + .026, s + .030, .005, 3), d=-DEEP + .034, r=.003, deep=.012)


def across(room, off=0.0):
    """The lining's outline across the car, up to the ceiling: [(y, z)]."""
    W, f, cz = room.wall, room.bed, room.top
    z = np.linspace(f - .01, cz + .02, 40)
    y = np.array([W.half(q) for q in z]) + .012 - off
    return np.concatenate([np.stack([y, z], 1), np.stack([-y, z], 1)[::-1]])


def ends(room, shut, sides=(1, -1)):
    """The wall across at each end: panels beside and over the way through, its frame, a kick plate, where the car has one a door with a long pane."""
    P, st, f = room.P, room.st, room.bed
    a, h = P.way
    r = .07 if room.style != "old" else .12
    e = .032 if room.style != "old" else .018                                             # how wide the frame's lip is: under the old round roof there is little room
    way = rounded([(-a, f - .02), (a, f - .02), (a, f + h), (-a, f + h)], [0, 0, r, r], 6)
    O = across(room)
    whole = cross(O)
    for k in sides:
        x = k * (room.L - .100)
        at = lambda ps, x=x, k=k: [p.moved(np.diag([-k, 1.0, 1.0]) if k > 0 else None, (x, 0, 0)) for p in ps]          # noqa: E731  drawn looking to +x, its face at x = 0
        ps = []
        for c in (whole - cross(M.grown(way, e - .002))).decompose():
            for m, (lo, hi) in ((0, (f + .16, f + h + .034)), (1, (f + h + .038, room.top + .02))):
                q = c ^ cross([(-3, lo), (3, lo), (3, hi), (-3, hi)])
                ps += [M.slab("ROOM END PANEL", st["panel"], np.asarray(o), FRONT, -.012, 0, .0025, seg=1) for o in q.to_polygons() if len(o) > 2]
            q = c ^ cross([(-3, f), (3, f), (3, f + .156), (-3, f + .156)])
            ps += [M.slab("ROOM END KICK", "room_alu", np.asarray(o), FRONT, -.012, -.002, .001, seg=1) for o in q.to_polygons() if len(o) > 2]
        frame = [(-a, f), (-a, f + h - r), *way_top(a, f + h, r), (a, f + h - r), (a, f)]
        ps.append(bar("ROOM WAY FRAME", "room_alu", [(0, y, z) for y, z in frame], [(-e, .006), (.002 - e, -.006), (e - .002, -.006), (e, .006), (e, .030), (-e, .030)], up=[(0, -math.copysign(1, y) if z < f + h - r else -y / a * .3, 0 if z < f + h - r else -1) for y, z in frame], angle=30))
        ps.append(rbox("ROOM WAY SILL", "room_alu", (.070, 2 * a, .006), (-.010, 0, f + .002), .002, 1))
        if shut:
            ps += passage_door(room, a, h)
        for y in (-1, 1):                                                                # a grab rail beside it
            ps += R.post(st["post"], [(.006, y * (a + .09), f + .82), (.060, y * (a + .09), f + .86), (.060, y * (a + .09), f + 1.42), (.006, y * (a + .09), f + 1.46)], .0125, 12, 4, (False, False), "ROOM END RAIL")
        room.put(*at(ps))


def way_top(a, z, r=.07, n=6):
    t = np.linspace(0, math.pi / 2, n + 1)
    left = [(-a + r - r * math.cos(q), z - r + r * math.sin(q)) for q in t[1:]]
    return left + [(-y, w) for y, w in left[::-1]]


def passage_door(room, a, h):
    """A leaf with a long pane, its rubber, a handle at both sides, hinges, a closer."""
    f, w, t = room.bed, a - .034, h - .036
    leaf = rounded([(-w, f + .012), (w, f + .012), (w, f + t), (-w, f + t)], [.004, .004, .045, .045], 5)
    pane = rounded([(-w + .105, f + .62), (w - .105, f + .62), (w - .105, f + t - .16), (-w + .105, f + t - .16)], .05, 5)
    out = [M.slab("ROOM END DOOR", room.st["panel"], leaf, FRONT, -.052, -.020, .003, seg=1, holes=(pane,)), plate("ROOM END DOOR GLASS", "room_pane", M.grown(pane, .004), FRONT, -.039, -.033)]
    for x in (-.021, -.051):
        out.append(R.loop("ROOM END DOOR RUBBER", "room_rubber", [(x, y, z) for y, z in M.grown(pane, -.004)], .0065, 7))
    out += [rbox("ROOM END DOOR PLATE", "room_steel", (.003, .050, .210), (-.0185, w - .058, f + 1.02), .001, 1), tube("ROOM END DOOR HANDLE", "room_steel", [(-.018, w - .058, f + 1.05), (.028, w - .058, f + 1.05), (.034, w - .070, f + 1.05), (.034, w - .165, f + 1.045)], .0095, 12, spline=2),
            R.turned("ROOM END DOOR LOCK", "room_steel", [(0, .001), (.004, .001), (.005, .003), (.012, .0025), (.014, 0)], "x", at=(-.0175, w - .058, f + .965), n=16),
            rbox("ROOM END DOOR KICK", "room_alu", (.002, 2 * w - .04, .16), (-.0192, 0, f + .10), .0008, 1), rbox("ROOM END DOOR CLOSER", "room_alu", (.045, .240, .050), (.002, -w + .20, f + t - .055), .006, 2)]
    return out


__all__ = ["bays", "cove", "ends", "heads", "walls"]
