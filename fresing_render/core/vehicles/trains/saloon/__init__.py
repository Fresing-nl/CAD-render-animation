"""The inside of a car one can stand in (task 0905h), for the level "Full": floor, walls, windows, ceiling, doors, seats, posts, signs, people – each in a file of its own, all from the car's
plan (``body_car.Plan`` / ``_city.City``), so that other cars can use them. ``fill`` draws it instead of ``body_car.inside``'s plain lining."""
from __future__ import annotations

import functools

import numpy as np

from ...parts import lamp_over
from .. import _inside as I
from . import doors as D, floor as F, posts as Q, roof as O, seats as C, signs as G, walls as W
from ._room import Room


def lamps(room):
    """The two lamps along the ceiling, as the other levels have them."""
    from ...kit import rbox
    out = {}
    x0, x1 = -room.L + .3, room.L - .3
    for k, y in enumerate((O.LAMP, -O.LAMP)):
        name = f"inside_0{k}"
        p = rbox("LAMP", "white_lamp", (x1 - x0, .13, .03), ((x0 + x1) / 2, y, room.top - .012), .004, 1)
        room.s.lamps.append(lamp_over(name, "inside", [p], (0, 0, -1)))
        out[1 if y > 0 else -1] = name + ":face"
    return out


def bay_of(room, benches, seats):
    """Room for a wheelchair: beside a door, on the right, three seats of a bench that fold up, or a stretch without seats -> (x0, x1, side), the seats left."""
    P = room.P
    if room.style not in ("shell", "back") or len(P.doors) < 2:
        return None, benches, seats, {}
    first = len(P.doors) // 2 - (1 if len(P.doors) > 2 else 0)
    free = lambda a, b: a > -P.L + .20 and all(b < x - h or a > x + h for x, h in P.doors)        # noqa: E731
    got = [(x - h - 1.61, x - h - .16) for x, h in (P.doors[first], *P.doors) if free(x - h - 1.61, x - h - .16)]
    if not got:
        return None, benches, seats, {}
    (x0, x1), side = got[0], -1
    inside = lambda q: x0 - .30 < q[0] < x1 + .20 and q[1] * side > 0                         # noqa: E731
    if any(a < x1 and b > x0 for a, b, *_ in P.housings()):
        return None, benches, seats, {}
    gone = [q for q in benches[side] if inside(q)]
    benches = {**benches, side: [q for q in benches[side] if not inside(q)]}
    seats = [q for q in seats if not inside(q)]
    return (x0, x1, side), benches, seats, {side: gone[:0]}


def backstop(room, bay):
    """What the wheelchair stands against, a rail along the wall, a button at its height."""
    from ... import machine_kit as M
    from ...kit import FRONT, rounded, tube
    x0, x1, side = bay
    f, y1 = room.bed, room.wall.half(room.bed + .8)
    m = side * (y1 - .40)
    pad = rounded([(m - .175, f + .40), (m + .175, f + .40), (m + .175, f + 1.32), (m - .175, f + 1.32)], .05, 5)
    x = x0 + .06
    room.put(M.slab("ROOM BAY PAD", room.st["cloth"], pad, FRONT, x + .012, x + .062, .018, seg=4), M.slab("ROOM BAY PAD BACK", room.st["trim"], M.grown(pad, .012), FRONT, x - .008, x + .014, .004, seg=2))
    for y in (m - .12, m + .12):
        room.put(*[p for p in R_post(room, [(x - .02, y, f), (x - .02, y, f + 1.26)])])
    y = side * (room.wall.half(f + .86) - .055)
    yw = side * (room.wall.half(f + .86) + .004)
    room.put(tube("ROOM BAY RAIL", room.st["post"], [(x0 + .22, yw, f + .86), (x0 + .22, y + side * .012, f + .86), (x0 + .235, y, f + .86), (x1 - .135, y, f + .86), (x1 - .12, y + side * .012, f + .86), (x1 - .12, yw, f + .86)], .015, 14))


def R_post(room, pts):
    from ._room import post
    return post(room.st["post"], pts, .015, 14, ends=(True, False))


JOINED = [True]                                                                      # one part for each material; a test looks at the parts by their names
MOST_PEOPLE = 420000                                                                 # triangles of everybody in one car together


@functools.lru_cache(96)
def person(k, sits, hold, most):
    from .._look import within
    from . import people as H
    ps = (H.sitting if sits else H.standing)(k, hold)
    return tuple(within(list(ps), most))


def folk(room, seats, benches):
    """Some of the seats taken, a few who stand and hold on: as the car's own choice says."""
    from .._city import FULL, rail, turned
    full, P = FULL[room.v.people], room.P
    if not full:
        return []
    rng, who = np.random.default_rng(int(room.L * 200) + 11), []                          # (sits, x, y, z, looks to: 0 along, 1 left, -1 right, way, what the hand holds)
    order = list(rng.permutation(12))
    places = [(q, 0) for q in seats] + [(q, -s) for s in (1, -1) for q in benches[s]]
    for i in sorted(rng.permutation(len(places))[:round(len(places) * full)]):
        (x, y, z, way), turn = places[i]
        who.append((True, x, y, z, turn, way, None))
    y, z = rail(P)
    grip = z - .205 - room.bed
    for i, (x, h) in enumerate(P.doors):
        if room.L - abs(x) < 1.1 or P.bed - P.entry > .12:
            continue
        n = {"few": 1, "many": 3}[room.v.people]
        spots = [(x - .40, -.08, 0, 1, (.33, .08, 1.22)), (x + .55 * h, .20, 1, 1, (.27, .0, grip)), (x + .42, .10, 0, -1, (.35, .10, 1.34))]
        for q in [spots[(i + j) % 3] for j in range(n)]:
            who.append((False, q[0], q[1], room.bed, *q[2:]))
    out, most = [], max(6000, min(22000, MOST_PEOPLE // max(1, len(who))))
    for i, (sits, x, y, z, turn, way, hold) in enumerate(who):
        ps = list(person(int(order[i % 12]), sits, hold, most // 1000 * 1000))
        out += I.many(turned(ps, turn) if turn else ps, [(x, y, z, way)])
    return out


def fill(s, A, P, v, holes):
    """The whole inside of one car."""
    from .._city import placed
    room = Room(s, A, P, v)
    first = len(s.out)
    lit = lamps(room)
    F.floor(room)
    F.boxes(room)
    W.walls(room, holes)
    W.ends(room, P.shut)
    O.ceiling(room, lit)
    D.doors(room)
    Q.posts(room)
    bay = None
    if v.inside != "empty":
        got = placed(P, v)
        bay, benches, seats, folds = bay_of(room, got.benches, got.seats)
        s.put(*C.chairs(room, seats, benches, folds), *C.under_benches(room, benches), *C.legs(room, got.legs, 0), *folk(room, seats, benches))
        if bay:
            backstop(room, bay)
    G.signs(room, bay)
    if JOINED[0]:
        s.out[first:] = I.merged(s.out[first:])


__all__ = ["fill"]
