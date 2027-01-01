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
    """Room for a wheelchair: beside a door, on the right, a stretch without seats -> (x0, x1, side), the seats left."""
    P = room.P
    if room.style not in ("shell", "back") or len(P.doors) < 2:
        return None, benches, seats
    first = len(P.doors) // 2 - (1 if len(P.doors) > 2 else 0)
    free = lambda a, b: a > -P.L + .20 and all(b < x - h or a > x + h for x, h in P.doors)        # noqa: E731
    got = [(x - h - 1.61, x - h - .16) for x, h in (P.doors[first], *P.doors) if free(x - h - 1.61, x - h - .16)]
    if not got:
        return None, benches, seats
    (x0, x1), side = got[0], -1
    inside = lambda q: x0 - .30 < q[0] < x1 + .20 and q[1] * side > 0                         # noqa: E731
    if any(a < x1 and b > x0 for a, b, *_ in P.housings()):
        return None, benches, seats
    benches = {**benches, side: [q for q in benches[side] if not inside(q)]}
    seats = [q for q in seats if not inside(q)]
    return (x0, x1, side), benches, seats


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
    low = min(.86, room.P.sill - .06)                                                     # its feet stand on the wall under the window
    y = side * (min(room.wall.half(f + .86), room.wall.half(f + low)) - .055)
    yw = side * (room.wall.half(f + low) + .004)
    room.put(tube("ROOM BAY RAIL", room.st["post"], M.through([(x0 + .22, yw, f + low), (x0 + .22, y, f + low), *([(x0 + .22, y, f + .86)] if low < .80 else []), (x1 - .12, y, f + .86 if low < .80 else f + low), *([(x1 - .12, y, f + low)] if low < .80 else []), (x1 - .12, yw, f + low)], .03), .015, 14))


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
        knee = x if turn else x + .55 * way
        if any(a - .2 < knee < b + .2 and (turn or lid > z + .02 and abs(y) + .2 > side) for a, b, side, lid in P.housings()):
            continue                                                                       # the box over the wheel leaves no room for the feet
        who.append((True, x, y, z, turn, way, None))
    y, z = rail(P)
    grip = z - .205 - room.bed
    for i, (x, h) in enumerate(P.doors):
        if room.L - abs(x) < 1.1 or P.bed - P.entry > .12:
            continue
        n = {"few": 1, "many": 3}[room.v.people]                                     # round the post, a step apart
        spots = [(x - .40, -.08, 0, 1, (.33, .08, 1.22)), (x + .03, .47, -1, 1, (.38, .02, 1.28)), (x + .42, .06, 0, -1, (.35, .06, 1.34))]
        for q in [spots[(i + j) % 3] for j in range(n)]:
            who.append((False, q[0], q[1], room.bed, *q[2:]))
    from .eyes import places as looks                                                     # nobody where a camera may stand
    free = [e.at for e in looks(P)]
    who = [q for q in who if all(np.hypot(q[1] - x, q[2] - y) > (.62 if q[0] else .72) for x, y, _z in free)]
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
    got = placed(P, v) if v.inside != "empty" else None
    F.boxes(room, got)
    W.walls(room, holes)
    W.ends(room, P.shut)
    O.ceiling(room, lit)
    D.doors(room)
    Q.posts(room)
    bay = None
    if v.inside != "empty":
        bay, benches, seats = bay_of(room, got.benches, got.seats)
        s.put(*C.chairs(room, seats, benches), *C.under_benches(room, benches), *C.legs(room, [q for q in got.legs if not (bay and bay[0] - .45 < q[0] < bay[1] + .35 and q[1] * bay[2] > 0)], 0), *folk(room, seats, benches))
        if bay:
            backstop(room, bay)
    G.signs(room, bay)
    if JOINED[0]:
        # Each moving leaf needs its own centre and side for the train's door keys.
        inside = s.out[first:]
        s.out[first:] = I.merged([p for p in inside if not p.name.startswith("ROOM LEAF")])
        s.out.extend(p for p in inside if p.name.startswith("ROOM LEAF"))


__all__ = ["fill"]
