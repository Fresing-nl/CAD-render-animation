"""Between two cars (task 0905d1): folded bellows round the passage half way to the next car, its frame, a bridge plate, cables that hang in bows. x = 0 where the car ends, out to +x."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, cross, part, prism, solid, tube
from ..train_frame import Head
from ._look import LIMITS, Look, drawn


def ring(half, z0, z1, r, n):
    out = []
    for cy, cz, a0 in ((half - r, z0 + r, 270), (half - r, z1 - r, 0), (-half + r, z1 - r, 90), (-half + r, z0 + r, 180)):
        out += [(cy + r * np.cos(t), cz + r * np.sin(t)) for t in np.radians(np.linspace(a0, a0 + 90, n))]
    return np.array(out)


def sleeve(name, mat, rings, angle):
    """A skin over rings that come back to where they began."""
    Q = np.asarray(rings, float)
    k, n = Q.shape[:2]
    a, i = np.meshgrid(np.arange(k), np.arange(n), indexing="ij")
    A, B, C, D = a * n + i, a * n + (i + 1) % n, ((a + 1) % k) * n + (i + 1) % n, ((a + 1) % k) * n + i
    T = np.concatenate([np.stack([A, B, C], -1).reshape(-1, 3), np.stack([A, C, D], -1).reshape(-1, 3)])
    V = Q.reshape(-1, 3)
    if np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle)


def door(s, v, z0, z1):
    """The end wall inside the passage: two sliding leaves with tall panes, a light floor plate, a lamp's glow above."""
    s.box("PASSAGE WALL", "rail_wall", (-.004, .006), (-1.05, 1.05) if v.wide > 2.75 else (-.70, .70), (z0 - .10, z1 + .16), 0, 0)
    for k in (1, -1):
        s.put(M.slab("PASSAGE DOOR", "rail_shell", M.rect(min(k * .008, k * .47), z0, max(k * .008, k * .47), z1, .012, 2), FRONT, .006, .020, v.pick(.003, 0, 0), seg=1),
              M.slab("PASSAGE PANE", "pane", M.rect(min(k * .10, k * .38), z0 + .55, max(k * .10, k * .38), z1 - .14, .05, v.pick(5, 2, 1)), FRONT, .020, .022, 0))
        s.close(tube("PASSAGE HANDLE", "stainless", [(.020, k * .055, z0 + .85), (.055, k * .055, z0 + .88), (.055, k * .055, z0 + 1.22), (.020, k * .055, z0 + 1.25)], .010, 8, spline=3))
    s.box("PASSAGE FLOOR", "zinc", (.01, max(.05, v.reach - .02)), (-.62, .62), (z0 - .05, z0 - .035), 0, 0)


@drawn
def gangway(v):
    s, low = Look(v, LIMITS["head"], 1), v.floor < .9
    d = max(.1, v.reach - .012)
    half, z0, z1 = min(.86, v.wide * .33) if v.wide > 2.75 else v.wide * .30, v.floor - .12, min(v.floor + 2.20, v.high - .22)
    tram = v.floor < .6 or v.wide < 2.55 and v.high < 3.2                            # a tram: folds as wide as the body, open from end to end (task 0905d2)
    if tram:
        half, z0, z1 = v.wide / 2 - .10, v.floor - .14, min(v.floor + 2.44, v.high - .30)
    if v.wide > 2.6 and v.high > 3.6:                                                # wide open passages of today reach nearly from wall to wall
        half = min(1.16, v.wide / 2 - .26)
    if tram and not v.near:
        z0 -= .045                                                                   # the frame's foot is the lowest of a car that hangs between two others
    o = ring(half, z0, z1, .16, v.pick(7, 4, 2))
    mid = np.array([0, (z0 + z1) / 2])
    n = max(3, round(d / v.pick(.052, .085, .3)))
    rings, xs = [], np.linspace(.03 if v.near else 0, d, 2 * n + 1)
    for k, x in enumerate(xs):
        q = (o - mid) * (1 - ((.055 / half) if k % 2 else 0)) + mid
        rings.append(np.column_stack([np.full(len(q), x), q]))
    if not v.near:
        s.put(M.loft("BELLOWS", "bellows", rings, angle=24))
    else:                                                                            # open to look through: folds outside and in, and the door in the car's end wall
        hole = lambda x, e: np.column_stack([np.full(len(o), x), (o - mid) * (1 - e / half) + mid])                       # noqa: E731
        s.put(sleeve("BELLOWS", "bellows", [*rings, *[hole(x, .10 + (.03 if k % 2 else 0)) for k, x in enumerate(xs[::-1])]], 24))
        if tram:
            s.box("PASSAGE FLOOR", "rail_floor", (-.02, d), (-half + .12, half - .12), (v.floor - .03, v.floor), 0, 0)
        else:
            door(s, v, z0 + .12, min(z1 - .13, z0 + .12 + 2.0))
    foot = z0 - (.045 if tram and v.near else 0)
    s.boxes.append(((d, 2 * half, z1 - foot), (d / 2, 0, (foot + z1) / 2)))
    if low and not tram:                                                             # a tram's wires go from roof to roof (below)
        # A suspended tram section has no wheels. Its lowest cable stays visible at every distance.
        y, bottom = (1.06, z0 - .17) if half < .95 else (.66, z0 - .31)
        s.boxes.append(((d, .032, .032), (d / 2, y, bottom + .016)))
        if not v.near:
            s.put(tube("CABLE", "blackpaint", [(0, y, bottom + .26), (d, y, bottom + .016)], .016, 4))
    if not v.near:
        return s.ready()
    e = .045
    s.put(M.slab("PASSAGE FRAME", "chassis", ring(half + e, z0 - e, z1 + e, .19, v.pick(7, 4, 2)), FRONT, 0, .034, .004, holes=[ring(half - .10, z0 + .10, z1 - .10, .10, 5)], seg=1),
          M.slab("PASSAGE FRAME", "zinc", ring(half + .012, z0 - .012, z1 + .012, .17, v.pick(7, 4, 2)), FRONT, d - .022, d, .003, holes=[ring(half - .10, z0 + .10, z1 - .10, .10, 5)], seg=1))
    if tram and v.close:                                                             # inside a light portal round the passage, a lamp in its top
        frame = cross(ring(half - .085, z0 + .13, z1 - .085, .12, 7)) - cross(ring(half - .165, z0 - .30, z1 - .165, .10, 7))         # (open at the foot: no ``holes``, they must lie inside)
        s.put(solid("PASSAGE PORTAL", "rail_linen", prism(frame, FRONT, -.10, .012), 30))
        s.box("PASSAGE LAMP", "white_lamp", (-.085, -.045), (-.42, .42), (z1 - .176, z1 - .164), .003, 0)
    if tram:                                                                         # low over the street there is no room: a tram's wires go from roof to roof
        z = max(z1 + .14, v.high - .27)
        if v.close:                                                                  # a damper from roof to roof, so that the bodies do not nod
            s.put(tube("ROOF DAMPER", "greypaint", [(-.06, 0, z + .02), (d, 0, z + .02)], .042, 18), tube("ROOF DAMPER", "zinc", [(-.10, 0, z + .02), (-.05, 0, z + .02)], .024, 12))
        for y in (.30, .37, .44, -.36, -.43):
            s.put(M.hose([(-.10, y, z), (.02, y, z + .015), (d * .6, y, z - .035), (d, y, z - .045)], .016))
            s.close(M.slab("SOCKET", "blackpaint", M.rect(y - .030, z - .03, y + .030, z + .03, .008, 2), FRONT, -.13, -.07, .004, seg=1))
    for y, sag in () if tram else ((.98, .20), (1.06, .26), (-1.02, .22)) if half < .95 else ((.55, .16), (.66, .22), (-.60, .18)):          # wires to the next car
        z = z0 - .08 if half > .95 else z0 + .10
        s.put(M.hose([(-.01, y, z), (.08, y, z - .02), (d * .6, y, z - sag * .8), (d, y, z - sag)], .016))
        s.close(M.slab("SOCKET", "blackpaint", M.rect(y - .05, z - .05, y + .05, z + .05, .012, 2), FRONT, 0, .045, .004, seg=1))
    if v.close:
        for y in (-half - .02, half + .02):
            for z in np.linspace(z0 + .2, z1 - .2, 5):
                s.put(M.bolt((.034, y, z), (1, 0, 0), .012))
    return s.ready()


MODULES = (Head("gangway", "Gangway to the next car", gangway, version=4, weight=5, kinds=("rail_coach", "rail_metro", "rail_tram"), asks=("wide", "floor", "high", "reach"), mass=.2),)
