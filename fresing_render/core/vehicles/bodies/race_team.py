"""Race team truck (task 0893b): the cars above, the workshop under them, an office at the front. On the road all is shut; half open its rear lift is down and its doors stand open;
fully set up the cars are out, their deck has gone up under the roof (one stands upright below), the office's side has slid out, the awning with its floor is up, flags and the roof's
rail stand. No real team's look. Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import interior_workshop
from ..kit import SIDE, plate
from ..truck_frame import Body, Field, Number, Option
from . import _car_way as C, _places as S, _rooms as R
from ._closed import FLOOR, SUB, W, Closed, bearing, height
from ._inside import MORE

LAMPS = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
RAIL = .05                               # the roof's rail lying down
SLIDE = (1.05, .75)                      # the office's side that slides out: from here to the partition less .15; how far
GEN = .78                                # the generator's room at the front


def high(v) -> float:
    return v.height or R.tall(v, 2.95, RAIL)


def office(v) -> float:
    """Where the office ends."""
    return GEN + (v.office or round(max(1.80, min(2.60, v.bed - GEN - .34 - 4.10)), 2))


def out_by(v) -> float:
    return v.awning_out or 5.0


def own_items(v, L) -> list:
    """The generator's louvres and its hatch; not to be moved."""
    return [R.item("vent", "left", .20, .20, .42, .60), R.item("vent", "right", .20, .20, .42, .60), R.item("vent", "left", .20, 1.70, .42, .30)]


def make(v):
    b = Closed(v, high(v))
    half, full = v.open in ("half", "set"), v.open == "set"
    s = 1 if v.side == "left" else -1                                        # the awning's side; the office slides out on the other one
    name, other = ("left", "right")[:: s]
    out = v.slide == "yes"
    a, e, z0, z1 = SLIDE[0], office(v) - .15, R.SILL, b.top - .34
    things, holes, _ = R.shell(b, v, own_items(v, b.L), cut={other: ((a, e, z0, z1),)} if out else None, rear=False, floor="grey")
    b.busy = b.square_edges = v.close and half  # many fittings share the budget with the workshop
    if out:
        with b.only(-s):
            R.slid_out(b, a, e, z0, z1, SLIDE[1], "slide_l", 1.0 if full else 0.0)
    C.rear(b, v, half, v.lift_at if half else "floor", 0)
    top, zu = b.top, C.deck_at(b.top)
    rest = top - .135                                                        # the inner deck's place under the roof
    if half or S.shows(v):
        office_(b, v, holes, full, s)
        if half:                                                             # (through the office's window one does not see further than its wall)
            shop(b, v, holes, full, s, zu, rest)
    # the roof: a rail that folds up, flags
    if v.rail == "yes" and b.near:
        node = "roof_rail_l"
        for d0, d1 in ((.35, b.L - .35),):
            for q in np.linspace(d0, d1, max(3, round((d1 - d0) / (1.5 if b.v.close else 2.2)) + 1)):
                b.rod("ROOF RAIL", "alu", [(q, b.h - .16, top + .012), (q, b.h - 1.12, top + .012)], .016, b.v.pick(8, 3, 3), both=True, node=node)
                if b.v.close:
                    b.box("ROOF RAIL", "galv", (q - .05, q + .05), (b.h - .20, b.h - .12), (top - .010, top + .020), .003, both=True)
            for y, r in ((b.h - 1.12, .019), (b.h - .66, .013)):
                b.rod("ROOF RAIL", "alu", [(d0, y, top + .012), (d1, y, top + .012)], r, b.v.pick(10, 5, 3), both=True, node=node)
        b.hinge(node, (0, b.h - .16, top + .012), "x", -90, 1.0 if full else 0.0)
    if full and not b.near:
        if v.awning == "yes":
            with b.only(s):
                R.tent(b, GEN + .15, b.L - .20, out_by(v), top - .10)
    elif full:
        road = R.road(b)
        if v.awning == "yes":
            with b.only(s):
                L0, L1 = GEN + .15, b.L - .20
                R.tent(b, L0, L1, out_by(v), top - .10, walls=v.awning_walls == "yes")
                if v.cargo == "cars":
                    R.car(b, L1 - 5.07, road + .032, s * (b.h + out_by(v) * .58), high=1.16, cover="red_hose")
        if v.flags == "yes":
            for k, d in enumerate((.22, b.L - .22)):
                for y in (1, -1):
                    b.rod("FLAG POLE", "alu", [(d, y * (b.h - .10), top + .012), (d, y * (b.h - .10), top + 2.60)], (.020, .012), b.v.pick(10, 4, 3))
                    b.box("FLAG FOOT", "galv", (d - .05, d + .05), (y * (b.h - .10) - .04, y * (b.h - .10) + .04), (top - .003, top + .05), .004)
                    flag(b, d + .02, y * (b.h - .10), top + 1.45, 1.05, .62, "body" if (k + (y > 0)) % 2 else "plate_white")
    if half:
        R.stairs(b, v, things, low=R.road(b) + .030 if full and v.awning == "yes" else None)
    return R.finish(b, v, things)


def flag(b, d, y, z, long, tall, mat):
    """A flag in a light wind."""
    from ._closed import sheet
    n = b.v.pick(16, 4, 2)
    U, H = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, 3), indexing="ij")
    for q, way in ((.0015, 1), (-.0015, -1)):
        V = np.stack([-(d + long * U), y + .10 * U * np.sin(U * 7.5) + q, z + tall * H - .10 * U * U], 2).reshape(-1, 3)
        b.put(sheet("FLAG", mat, V, n, 3, (0, way, 0)))


def office_(b, v, holes, full, s):
    """A desk along the side that slides out, chairs, a sofa on the other side, a screen."""
    m = office(v)
    R.wall_across(b, GEN)
    R.wall_across(b, m, door=s * .55, window=True, open=.0 if not full else .85, z1=b.top - .09)
    k = SLIDE[1] if full and v.slide == "yes" else 0
    with b.only(-s):
        node = "slide_l" if v.slide == "yes" else "body"
        y, f = (b.h - .012 - .045 - .001, FLOOR + R.SLID - .001) if v.slide == "yes" else (b.h - R.IN, FLOOR)
        a, e = SLIDE[0] + .06, m - .22
        R.desk(b, a, e, y, f, node, (a + .58,))
        b.shares.setdefault(node, 1.0 if k else 0.0)
    R.seat(b, a + .58, -s * (y - .82 + k), f, turn=-90 * s)
    with b.only(s):
        g = [q for q in holes["left" if s > 0 else "right"] if q[0] < m]
        free = max((q[1] for q in g if q[2] < FLOOR + .3), default=GEN) + .10
        if m - .10 - free > .7:
            R.sofa(b, free, m - .06)
    R.lamps(b, 1, .55, (GEN + .15, m - .12))


def shop(b, v, holes, full, s, zu, rest):
    """The workshop below the cars' deck, and the cars on it."""
    m = office(v)
    w0, w1 = m + .33, b.L - .95
    bench_wall = holes["left" if s < 0 else "right"]
    start, stop = max(S.spans(w0, w1, bench_wall, FLOOR, FLOOR + 1.55), key=lambda q: q[1]-q[0], default=(0, 0))
    with b.only(-s):
        if stop - start > .72:
            z = FLOOR + .93
            end = min(stop, start + 4.2)
            R.cupboards(b, start, end, FLOOR + .08, z - .038, .56, kind="drawers", wide=.70)
            if b.near:
                b.box("PLINTH", "dark", (start + .02, end - .02), (b.h - R.IN - .50, b.h - R.IN), (FLOOR, FLOOR + .081), 0, both=True, seg=0)
            R.bench_top(b, start, end, z, .62)
            for a_, e_ in S.spans(start + .06, end - .05, holes["left" if s < 0 else "right"], z + .04, z + .42):
                R.tools(b, a_, min(e_, start + 2.4), z + .05, min(z + .52, zu - C.THICK - .06))
                R.small_parts(b, max(a_, start + 2.45), min(e_, end - .10), z)
            R.vice(b, end - .30, b.h - R.IN - .62, z)
            if end - start >= 1.65:
                R.socket_tray(b, start + 1.1, b.h - R.IN - .30, z)
            duct = min(z + .60, (rest if full else zu) - C.THICK - .09)
            if duct > z + .39:
                R.trunking(b, start, end, z=duct, drops=np.arange(start + 2.7, end - .1, .7), low=z + .335)
            R.outlets(b, np.arange(start + 2.7, end - .1, .7), z + .29)
            if b.near and stop - end > .4:                                         # the air: bottle, reel, hose
                q = (end + stop) / 2
                b.rod("AIR BOTTLE", "red_hose", [(q, b.h - .27, FLOOR + .06), (q, b.h - .27, FLOOR + .95)], .16, 20, both=True)
                b.rod("AIR BOTTLE", "red_hose", [(q, b.h - .27, FLOOR + .94), (q, b.h - .27, FLOOR + 1.01)], (.16, .05), 20, both=True)
                b.rod("AIR BOTTLE", "black", [(q, b.h - .27, FLOOR), (q, b.h - .27, FLOOR + .07)], .13, 16, both=True)
                b.rod("AIR REEL", "yellow_hose", [(q, b.h - .062, FLOOR + 1.20), (q, b.h - .16, FLOOR + 1.20)], .125, 20, both=True)
                b.rod("AIR HOSE", "yellow_hose", [(q + .12, b.h - .11, FLOOR + 1.18), (q + .15, b.h - .12, FLOOR + .85), (q + .20, b.h - .30, FLOOR + .90), (q + .12, b.h - .22, FLOOR + 1.15)], .008, 8, both=True, spline=5)
                b.box("AIR REGULATOR", "blue_cap", (q - .035, q + .035), (b.h - .31, b.h - .24), (FLOOR + 1.03, FLOOR + 1.10), .008, both=True)
                b.rod("AIR PIPE", "blue_cap", [(q, b.h - .24, FLOOR + 1.06), (q, b.h - .085, FLOOR + 1.06), (q, b.h - .085, FLOOR + 1.14)], .008, 8, both=True)
                if b.v.close:
                    interior_workshop.air_reel(b, q, b.h, FLOOR)
                    R.strap(b, q - .17, q + .17, FLOOR + .57, .384)
                else:
                    b.box("BOTTLE STRAP", "strap", (q - .162, q + .162), (b.h - .435, b.h - R.IN), (FLOOR + .55, FLOOR + .59), .003, both=True)
                b.rod("AIR REEL", "black", [(q, b.h - R.IN, FLOOR + 1.20), (q, b.h - .18, FLOOR + 1.20)], .05, 14, both=True)
    with b.only(s):
        g = [q for q in holes["left" if s > 0 else "right"] if q[1] > m]
        for a_, e_ in S.spans(w0, b.L - .30, g, FLOOR, FLOOR + 1.2):
            if min(e_, w1) - a_ > .9:
                end_rack = min(e_ - .04, w1 - .03, a_ + 2.2)
                R.tyre_rack(b, a_ + .05, end_rack, FLOOR + .06, rows=1, r=.33)
                interior_workshop.parked(b, end_rack + .06, e_, b.h - R.IN, FLOOR)
                break
    with b.only(-s):
        if b.v.close and not any(h[1] > b.L - .35 for h in bench_wall):
            R.extinguisher(b, b.L - .20, FLOOR + .50)
    R.lamps(b, 2, .95, (m + .1, b.L - .3), z=(rest if full else zu) - C.THICK - .014, first=2)
    d0 = m + .08
    C.inner_deck(b, d0, b.L - .22, zu, 1.0 if full else 0.0, far=rest - zu)
    if v.cargo == "cars" and not full:
        for k, (d, long) in enumerate(C.lay(d0 + .05, b.L - .24, 1)):
            R.car(b, d, zu + .012, long=long, high=min(1.20, C.clear(b.top, 2)), cover=("red_hose", "plate_white")[k % 2], node="inner_deck", hold="straps")


def check(v, lay):
    need = office(v) + .32 + 4.10
    if lay.bed < need - 1e-6:
        yield f"Behind an office of {office(v) - GEN:.2f} m a car needs a body of {need:.2f} m, this one is {lay.bed:.2f} m long", ("axles", "body_length", "body_office", "wheelbase")
    if C.clear(SUB + high(v), 2) < C.LEAST:
        yield f"Over and under the cars' deck {C.clear(SUB + high(v), 2):.2f} m are left; a low car needs {C.LEAST:.2f} m: a higher body or a lower truck", ("body_height", "height", "tyre")


def walls(v, lay):
    out = S.walls(v, lay, high(v), W, top=.34)
    out["rear"] = replace(out["rear"], closed="The rear wall is the lift for the cars: nothing can be set in it")
    s, o = ("left", "right") if v.side == "left" else ("right", "left")
    for w in ("left", "right"):
        out[w] = R.keep(out[w], *own_items(v, lay.bed), why="the generator's room lies there")
    if v.slide == "yes":
        out[o] = replace(out[o], kept=(*out[o].kept, R.P.Keep(SLIDE[0] - .06, office(v) - .09, -1, 9, "the office's side slides out there")))
    if v.rail == "yes":
        out["roof"] = replace(out["roof"], closed="The roof's rail lies there")
    return out


def stands(v):
    m, room = office(v), round(min(1.99, SUB + high(v) - .36 - S.BASE), 3)
    s, o = ("left", "right") if v.side == "left" else ("right", "left")
    out = [["door", {"wall": s, "at": GEN + .22, "wide": .80, "high": room}]]
    if v.bed - m > 4.0:
        out.append(["double", {"wall": s, "at": round(m + .35, 2), "wide": 1.60, "high": room}])
    if m - GEN > 2.3:
        out.append(["window", {"wall": s, "at": round(GEN + 1.36, 2), "up": 1.05, "wide": .90, "high": .55}])
    return out


FIELDS = (Field("open", "Stands", (Option("closed", "Closed for the road", 12), Option("half", "Half open: lift down, doors open", 0), Option("set", "Fully set up", 0))),
          Field("cargo", "The car", (Option("cars", "With it, under a cover", 3), Option("none", "Not there", 1))),
          Field("side", "Awning and doors", (Option("right", "On the right", 3), Option("left", "On the left", 1))), height(2.6, 2.95), S.PLACES,
          Field("awning", "Awning", (Option("yes", "Yes", 3), Option("no", "No", 1)), group=MORE), Number("awning_out", "Awning, how far out", 3.0, 8.0, .5, "m", True, MORE),
          Field("awning_walls", "Awning's walls", (Option("no", "Open", 1), Option("yes", "Cloth at its front and rear end", 0)), group=MORE),
          Field("slide", "Office slides out", (Option("yes", "Yes", 3), Option("no", "No", 1)), group=MORE), Number("office", "Office, length", 1.8, 3.4, .1, "m", True, MORE),
          Field("flags", "Flags", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Field("rail", "Rail on the roof", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE),
          Field("lift_at", "The lift stands", (Option("road", "On the road", 1), Option("floor", "At the floor", 0)), group=MORE))
MODULE = Body("race_team", "Race team truck", make, version=1, weight=0, fields=FIELDS, length=(7.1, 9.6, .05, 9.0), high=lambda v: SUB + high(v) + max(S.tops(v), RAIL if v.rail == "yes" else 0), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: 2.6 + .30 * v.bed, asks=("bed", "frame_z"), usual=LAMPS, standing=lambda v: v.open != "closed", reach=lambda v: C.reach(v, SUB + high(v)) if v.open != "closed" else C.BEHIND + .05,
              check=check, walls=walls, stands=stands, fitted=True, says=lambda v: {"office": round(office(v) - GEN, 2), "awning_out": 5.0})
