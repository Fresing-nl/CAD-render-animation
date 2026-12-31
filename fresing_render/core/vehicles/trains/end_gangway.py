"""Between two cars (task 0905d1): folded bellows round the passage half way to the next car, its frame, a bridge plate, cables that hang in bows. x = 0 where the car ends, out to +x."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, cross, part, prism, rbox, rounded, solid, tube
from ..parts import lamp_box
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
    w = 1.05 if v.wide > 2.75 else .70
    s.put(M.slab("PASSAGE WALL", "rail_wall", M.rect(-w, z0 - .10, w, z1 + .16), FRONT, -.004, .006, 0, holes=[M.rect(-.46, z0 + .02, .46, z1 - .02)], seg=1))          # one looks through its panes into the next car
    for k in (1, -1):
        s.put(M.slab("PASSAGE DOOR", "rail_shell", M.rect(min(k * .008, k * .47), z0, max(k * .008, k * .47), z1, .012, 2), FRONT, .006, .020, v.pick(.003, 0, 0), seg=1),
              M.slab("PASSAGE PANE", "pane", M.rect(min(k * .10, k * .38), z0 + .55, max(k * .10, k * .38), z1 - .14, .05, v.pick(5, 2, 1)), FRONT, .020, .022, 0))
        s.close(tube("PASSAGE HANDLE", "stainless", [(.020, k * .055, z0 + .85), (.055, k * .055, z0 + .88), (.055, k * .055, z0 + 1.22), (.020, k * .055, z0 + 1.25)], .010, 8, spline=3))
    s.box("PASSAGE FLOOR", "zinc", (.01, max(.05, v.reach - .02)), (-.62, .62), (z0 - .05, z0 - .035), 0, 0)


def fold_line(x0, x1, pitch, deep, out=False):
    """(x, how far back) along pleats: narrow sewn ridges to the passage, round valleys behind; both ends are ridges."""
    n = max(2, round((x1 - x0) / pitch))
    w = (x1 - x0) / n
    one = [(0, 0), (.05, .10), (.17, .42), (.32, .82), (.42, .97), (.50, 1.0), (.58, .97), (.68, .82), (.83, .42), (.95, .10)]
    return [(x0 + (k + a) * w, b * deep) for k in range(n) for a, b in one] + [(x1, 0.0)], [x0 + k * w for k in range(n + 1)]


def through(s, v, half, z0, z1, d):
    """The passage as one walks through it (level "Full", task 0905h): from the wall of this car to the middle between the two, where the next car's own begins. The pleats inside
    with their seams, a sheet frame on the car, hoops of aluminium at the middle, two plates that lie over the next car's – the left one on top, the right one under –, so that no
    bend opens the floor, side panels that do the same, rails. Drawn turned round it is the other half."""
    f, tram = v.floor, v.floor < .6
    way, high = (.78, 2.12) if tram else (.50, 1.98)                                  # the opening in the car's own wall (``body_car``, ``body_tram``)
    a = way + (.085 if tram else .11)
    mid, top = d + .012, min(f + high + .02, z1 - .085)                                # where the two halves meet
    foot = f - .055
    o = ring(a, foot, top, .13, 9)
    c = np.array([0, (foot + top) / 2])

    def at(e, q=o):
        """The ring ``e`` further out."""
        w = q - c
        k = np.array([1 + e / a, 1 + e / ((top - foot) / 2)])
        return w * k + c
    # ---- the pleats: one cloth, seen from inside, its back 3 mm behind; a bead sewn along every ridge
    line, ridges = fold_line(.040, mid - .030, .046, .040)
    ring_at = lambda x, e: np.column_stack([np.full(len(o), x), at(e)])                 # noqa: E731
    s.put(sleeve("PASSAGE PLEATS", "room_fold", [*[ring_at(x, e) for x, e in line], *[ring_at(x, e + .003) for x, e in line[::-1]]], 50))
    low = at(0)[:, 1] < f + .01
    arch = np.roll(np.arange(len(o)), -int(np.flatnonzero(low & ~np.roll(low, -1))[0]) - 1)[:int((~low).sum())]               # the ring from the floor over the top to the floor
    P = at(0)[arch]
    for x in ridges[1:-1]:
        s.put(tube("PASSAGE SEAM", "room_rubber", np.column_stack([np.full(len(P), x), P]), .0032, 6))
    # ---- the car's side: a sheet lining in the wall's opening, a frame plate, the clamp that holds the pleats, screws
    hole = np.array([(-way + .003, f - .010), (way - .003, f - .010), (way - .003, f + high - .003), (-way + .003, f + high - .003)])
    hole = np.asarray(rounded(hole, [.001, .001, .097, .097], 6))
    inner = M.grown(hole, -.0025)
    s.put(solid("PASSAGE LINING", "room_panel", prism(cross(hole) - cross(inner), FRONT, -.066, .002), 30),
          M.slab("PASSAGE PLATE", "room_panel", at(.030), FRONT, .0005, .005, .0015, holes=[inner], seg=1))
    clamp = at(.012)
    s.put(M.slab("PASSAGE CLAMP", "room_alu", clamp, FRONT, .005, .040, .004, holes=[at(-.020)], seg=2))
    s.put(M.slab("PASSAGE RUBBER", "room_rubber", at(.010), FRONT, .040, .046, .002, holes=[at(-.012)], seg=1))
    Q = at(-.004)[arch]
    away = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    for t in np.arange(.12, away[-1] - .08, .24):
        y, z = np.interp(t, away, Q[:, 0]), np.interp(t, away, Q[:, 1])
        s.put(M._revolved("PASSAGE SCREW", "room_steel", [(0, .0018), (.0045, .0014), (.0060, 0), (0, 0)], 12, 30).moved(np.array([[0, -1., 0], [1, 0, 0], [0, 0, 1]]).T @ np.diag([-1., -1, 1]), (.0400, y, z)))
    # ---- the middle: this car's hoop, a soft edge where it meets the other's
    s.put(M.slab("PASSAGE HOOP", "room_alu", at(.030), FRONT, mid - .034, mid - .006, .004, holes=[at(-.022)], seg=2), M.slab("PASSAGE SEAL", "room_rubber", at(.026), FRONT, mid - .006, mid - .0005, .002, holes=[at(-.018)], seg=1))
    # ---- the floor: a sill, a hinge, the plate with its ribs
    w = a - .046
    s.put(M.slab("PASSAGE SILL", "room_alu", M.rect(-way + .008, f - .008, way - .008, f - .0005, .001, 1), FRONT, -.064, .012, .0006, seg=1), tube("PASSAGE HINGE", "room_steel", [(.020, -w, f - .002), (.020, w, f - .002)], .0060, 12),
          *[tube("PASSAGE HINGE GAP", "room_dirt", [(.020, y - .0006, f - .002), (.020, y + .0006, f - .002)], .0062, 12) for y in np.arange(-w + .10, w - .05, .10)])
    over, lap = .0062, .172                                                             # (a tram of 7.2 m in a bend of 18 m opens 2 × 0.164 at its edge)
    for side, z in ((1, f + over), (-1, f + .0005)):                                    # the left plate lies on the next car's right one
        n = int((w - .010) / .022)
        y0, step = .004, (w - .010) / n
        comb = [(y0, z - .0042)]
        for i in range(n):
            q = y0 + i * step
            comb += [(q + step * .30, z), (q + step * .36, z + .0012), (q + step * .64, z + .0012), (q + step * .70, z)] if i else [(y0, z), (q + step * .36, z + .0012), (q + step * .64, z + .0012), (q + step * .70, z)]
        comb += [(w, z), (w, z - .0042)]
        cs = cross([(side * y, h) for y, h in comb])
        tip = mid + lap
        plate_ = prism(cs, FRONT, .026, tip)
        cut = cross([(tip - .20, side * -.01), (tip + .01, side * -.01), (tip + .01, side * .046)])                      # its corner beside the middle is taken off: there the two turn in a bend
        s.put(solid("PASSAGE FLOOR", "room_steel", plate_ - prism(cut, TOP, z - .02, z + .02), 30))
        s.put(rbox("PASSAGE FLOOR EDGE", "room_rubber" if side < 0 else "room_grit", (.020, w - .062, .0052), (tip - .004, side * (w + .056) / 2, z - .0008), .0016, 1))
    s.put(M.slab("PASSAGE BED", "chassis", M.rect(-w + .004, f - .030, w - .004, f - .0110, .004, 2), FRONT, .030, mid - .040, .002, seg=1),
          *[rbox("PASSAGE BRUSH", "room_rubber", (mid - .044, .040, .006), (.036 + (mid - .044) / 2, k * (w + .021), f - .006), .002, 1) for k in (1, -1)])
    # ---- side panels up to the hip, a rubber foot; the left one runs inside the next car's right one
    for side, y in ((1, a - .046), (-1, a - .034)):
        o2 = rounded([(.048, f + .115), (mid + .185, f + .115), (mid + .185, f + 1.02), (.048, f + 1.02)], [.004, .030, .030, .004], 5)
        s.put(M.slab("PASSAGE SIDE", "room_panel", o2, SIDE, side * y - .0025, side * y + .0025, .002, seg=1), tube("PASSAGE SIDE EDGE", "room_alu", [(.050, side * y, f + 1.021), (mid + .155, side * y, f + 1.021)], .0050, 10),
              M.slab("PASSAGE SIDE FOOT", "room_rubber", rounded([(.048, f + .012), (mid + .180, f + .012), (mid + .180, f + .150), (.048, f + .150)], .004, 2), SIDE, side * (y - .0055) - .0030, side * (y - .0055) + .0030, .002, seg=1))
        for x, z in ((.062, f + .22), (.062, f + .56), (.062, f + .92)):
            s.put(M._revolved("PASSAGE SCREW", "room_steel", [(0, .0016), (.0050, .0012), (.0065, 0), (0, 0)], 12, 30).moved(np.diag([1., -side, 1]), (x, side * (y - .0025), z)))
    # ---- a rail at each side on the car's clamp, a lamp above, a line that says one shall not stand here
    for side in (1, -1):
        y = side * (a - .030)
        s.put(tube("PASSAGE RAIL", "room_steel", [(.030, y, f + 1.12), (.078, y - side * .012, f + 1.14), (.080, y - side * .012, f + 1.60), (.030, y, f + 1.62)], .0115, 14, spline=5),
              *[M._revolved("PASSAGE RAIL FOOT", "room_steel", [(0, .007), (.012, .006), (.019, .002), (.019, 0), (0, 0)], 18, 30).moved(np.array([[0, -1., 0], [1, 0, 0], [0, 0, 1]]).T @ np.diag([-1., -1, 1]), (.0400, y, z)) for z in (f + 1.12, f + 1.62)])
    z = top - .010
    s.put(rbox("PASSAGE LAMP CASE", "room_alu", (.040, 2 * a - .56, .012), (.066, 0, z - .008), .003, 2))
    p, q = lamp_box("PASSAGE LAMP", "inside_way", "inside", (.028, 2 * a - .59, .004), (.066, 0, z - .0155), (0, 0, -1), .0015, "white_lamp")
    s.put(p)
    s.lamps.append(q)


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
        if v.full:                                                                   # one walks through it: the cloth outside with its own back, the passage in it
            line, ridges = fold_line(.030, d + .011, .052, -.040)
            at = lambda x, e: np.column_stack([np.full(len(o), x), (o - mid) * (1 + (e - .015) / half) + mid])                   # noqa: E731
            s.put(sleeve("BELLOWS", "bellows", [*[at(x, e + .012) for x, e in line], *[at(x, e + .008) for x, e in line[::-1]]], 50))
            through(s, v, half, z0, z1, d)
        hole = lambda x, e: np.column_stack([np.full(len(o), x), (o - mid) * (1 - e / half) + mid])                       # noqa: E731
        if not v.full:
            s.put(sleeve("BELLOWS", "bellows", [*rings, *[hole(x, .10 + (.03 if k % 2 else 0)) for k, x in enumerate(xs[::-1])]], 24))
        if v.full:
            pass
        elif tram:
            s.box("PASSAGE FLOOR", "rail_floor", (-.02, d + .012), (-half + .12, half - .12), (v.floor - .03, v.floor), 0, 0)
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
    if tram and v.close and not v.full:                                              # inside a light portal round the passage, a lamp in its top
        frame = cross(ring(half - .085, z0 + .13, z1 - .085, .12, 7)) - cross(ring(half - .165, z0 - .30, z1 - .165, .10, 7))         # (open at the foot: no ``holes``, they must lie inside)
        s.put(solid("PASSAGE PORTAL", "rail_linen", prism(frame, FRONT, -.10, .012), 30))
        s.box("PASSAGE LAMP", "white_lamp", (-.085, -.045), (-.42, .42), (z1 - .176, z1 - .164), .003, 0)
    if tram:                                                                         # low over the street there is no room: a tram's wires go from roof to roof
        z = max(z1 + .14, v.high - .27)
        if v.close:                                                                  # a damper from roof to roof, so that the bodies do not nod
            s.put(tube("ROOF DAMPER", "greypaint", [(-.06, 0, z + .02), (d * .72, 0, z + .02)], .042, 18), tube("ROOF DAMPER", "zinc", [(-.10, 0, z + .02), (-.05, 0, z + .02)], .024, 12), tube("ROOF DAMPER", "worn", [(d * .70, 0, z + .02), (d + .012, 0, z + .02)], .022, 14))
        for y in (.30, .37, .44, -.30, -.37, -.44):                              # the same on both sides: the next car's meet them
            s.put(M.hose([(-.10, y, z), (.02, y, z + .015), (d * .6, y, z - .035), (d + .012, y, z - .045)], .016))
            s.close(tube("HOSE COUPLING", "zinc", [(d - .040, y, z - .0445), (d + .012, y, z - .045)], .0215, 12))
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


MODULES = (Head("gangway", "Gangway to the next car", gangway, version=4, weight=5, kinds=("rail_coach", "rail_metro", "rail_tram"), asks=("wide", "floor", "high", "reach"), mass=.2, full=True),)
