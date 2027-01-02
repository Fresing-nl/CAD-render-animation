"""Horse box (task 0893b): stalls at a slant with padded partitions, a ramp at the rear or in the side, windows for the horses, a cabin for the riders at the front.
Without horses. Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

import math
from types import SimpleNamespace
from dataclasses import replace

import numpy as np

from .. import interior_fittings as fittings
from ..kit import rect
from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R, livestock
from ._closed import FLOOR, SUB, W, Closed, bearing, height, rear_frame, sheet, tape
from ._inside import MORE

LAMPS = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
STALL, SLANT, RAMP = .92, 32, 1.90       # along the body per horse; how the stalls stand, degrees; the side ramp's opening along the body


def high(v) -> float:
    return v.height or 2.45


def horses(v, L=None) -> int:
    L = v.length if L is None else L
    return int(v.horses) if v.horses else max(1, min(6, int((L - cabin(v) - need(0, v.ramp_at)) / STALL + 1e-6)))


def cabin(v) -> float:
    return 0.0 if v.cabin == "no" else v.cabin_long or 2.4


def need(n, at) -> float:
    """Metres for so many stalls: they stand at a slant; by a side ramp the room to walk in as well."""
    return n * STALL + .85 + (RAMP + .15 if at == "side" else .10)


def make(v):
    b = Closed(v, high(v))
    down = v.open in ("ramp", "all")
    c, side = cabin(v), v.ramp_at == "side"
    d0 = c + .16
    hole = (d0, d0 + RAMP, FLOOR + .02, min(b.top - .20, FLOOR + 2.10))
    things, holes, _ = R.shell(b, v, cut={"right": (hole,)} if side else None, rear=False, floor="rubber", inner="plywood")
    if side:
        with b.only(-1):
            side_ramp(b, hole, down)
        fr = S.rear_wall(b, things, "alu")
        tape(b, b.h - .009, .188, None, b.h - .0105)
        S.tape_wall(b, things, fr[0], FLOOR + .10, fr[2] - .07)
    else:
        fr = rear_frame(b)
        livestock.ramp(b, fr, down, 2.20)
        tape(b, b.h - .009, .188, None, b.h - .0105)
    if down or S.shows(v):
        if c:
            R.wall_across(b, c, "plywood", door=-.02, window=True)
            living(b, v, holes, c)
        if down:
            stalls(b, v, c, side)
    if v.open == "all":
        R.stairs(b, v, things, rail=False)
    return R.finish(b, v, things)


def side_ramp(b, hole, down):
    """The ramp in the side, hinged at the floor, with a gate at each end when it is down."""
    a, e, z0, z1 = hole
    y, node, f = b.h - .012, "side_ramp_l", R.H.Face(b)
    b.across("RAMP", "body", rect(a + .006, z0 + .006, e - .006, z1 - .006, .02, b.v.pick(4, 2, 1)), y - .040, y + .002, both=True, node=node)
    b.across("RAMP FLOOR", "rubber", rect(a + .03, z0 + .03, e - .03, z1 - .03, .02, 1), y - .046, y - .039, both=True, node=node)
    if b.near:
        f.ring("RAMP FRAME", "alu", a - .045, e + .045, z0 - .045, z1 + .045, .046, y - .036, y + .006, .02, f.n(4, 2))
        for z in np.arange(z0 + .20, z1 - .10, .22):
            b.box("RAMP BATTEN", "alu", (a + .08, e - .08), (y - .070, y - .044), (z, z + .030), .005, both=True, node=node)
        for d in (a + .30, (a + e) / 2, e - .30):
            b.rod("RAMP HINGE", "steel", [(d - .07, y + .012, z0 - .008), (d + .07, y + .012, z0 - .008)], .013, 10, both=True)
        for d in (a + .09, e - .09):
            b.box("RAMP CATCH", "galv", (d - .025, d + .025), (y - .002, y + .020), (z1 - .16, z1 - .04), .006, both=True, node=node)
    long, drop = z1 - z0, b.v.frame_z + z0
    lean = livestock.slope(drop, long)
    b.hinge(node, (a, y + .012, z0), "x", -90 - math.degrees(lean), 1.0 if down else 0.0)
    m = (a + e) / 2
    livestock.toe(b, lambda d0, d1, z_0, z_1, name, mat, w, c=0.0: b.box(name, mat, (m + w[0], m + w[1]), (y + .006 - d1, y + .006 - d0), (z_0, z_1), c, both=True, node="side_toe_l", seg=1 if c else 0), (e - a) / 2 - .11, z1 - .02)
    b.hinge("side_toe_l", (a, y + .006 - .078, z1 - .017), "x", -180, 1.0 if down else 0.0)
    b.doors["side_toe_r"] = replace(b.doors["side_toe_r"], on="side_ramp_r")
    if down and b.near:
        co, si = math.cos(lean), math.sin(lean)
        at = lambda u, w: (y + .02 + u * co + w * si, z0 - u * si + w * co)                                         # noqa: E731
        for d in (a + .03, e - .03):
            for w in (.45, .90):
                b.rod("RAMP GATE", "galv", [(d, *at(.10, w)), (d, *at(long - .35, w))], .017, 8, both=True)
            p, q, k = at(.12, .06), at(long - .37, .06), .42
            b.run("RAMP PANEL", "alu", [p, q, (q[0] + k * si, q[1] + k * co), (p[0] + k * si, p[1] + k * co)], d - .003, d + .003, both=True)
            foot, w = at(long - .16, -.03), d + (.16 if d < m else -.16)
            b.box("RAMP FOOT", "galv", (w - .022, w + .022), (foot[0] - .022, foot[0] + .022), (R.road(b) + .010, foot[1] - .012), .003, both=True)
            b.box("RAMP FOOT", "galv", (w - .06, w + .06), (foot[0] - .06, foot[0] + .06), (R.road(b) + .001, R.road(b) + .012), .002, both=True)
            for u in (.10, long / 2 - .13, long - .35):
                b.rod("RAMP GATE", "galv", [(d, *at(u, -.02)), (d, *at(u, .90))], .017, 8, both=True)


def stalls(b, v, c, side):
    """Padded partitions at a slant, a chest and a head bar, hay nets, mangers."""
    n, y = horses(v), b.h - R.IN
    w = 2 * y / math.cos(math.radians(SLANT))
    first = c + (RAMP + .22 if side else .10)
    t = math.radians(SLANT)
    for k in range(n + 1):
        d = first + STALL * k
        # Fit the last slanted leaf including the two rear corners of its bolted foot.
        length, half = fittings.FOOT_HALF
        long = min(w * .66, (b.L - .12 - d - half * math.cos(t)) / math.sin(t) - length)
        if long < 1.10:
            break
        at = lambda u, o=0: (d + u * math.sin(t) + o * math.cos(t), -y + .06 + u * math.cos(t) - o * math.sin(t))              # noqa: E731,B023
        o = lambda u0, u1, q: [at(u0, -q), at(u1, -q), at(u1, q), at(u0, q)]                                                     # noqa: E731
        lift = .55
        if not b.near:
            # At Light the padded edge is too small to see. Keep all seven partitions for six stalls.
            ends = (at(0), at(long))
            points = np.array([(-x, y, FLOOR + z) for z in (lift, 1.42) for x, y in ends])
            b.put(sheet("STALL PARTITION", "rubber", points, 2, 2, (-1, 0, 0)))
        else:
            b.upright("STALL PARTITION", "rubber", o(.0, long, .022), FLOOR + lift, FLOOR + 1.42)
            for z in (FLOOR + lift, FLOOR + 1.42):
                b.rod("STALL FRAME", "galv", [(*at(0), z), (*at(long), z)], .021, 10)
            for u in (0, long):
                b.rod("STALL FRAME", "galv", [(*at(u), FLOOR + (.0 if u else lift)), (*at(u), FLOOR + (1.94 if u else 1.42))], .024, 10)
            b.upright("HEAD GRILLE", "galv", o(.0, .06, .012), FLOOR + 1.40, FLOOR + 1.95)
            for u in np.linspace(.12, .85, 6 if b.v.close else 3):
                b.rod("HEAD GRILLE", "galv", [(*at(u), FLOOR + 1.41), (*at(u), FLOOR + 1.93)], .008, 6)
            b.rod("HEAD GRILLE", "galv", [(*at(0), FLOOR + 1.94), (*at(long), FLOOR + 1.94)], .016, 8)
            if k < n:
                m = d + STALL * .55
                b.rod("TIE RING", "stainless", [(m, -y - .012, FLOOR + 1.28), (m, -y + .035, FLOOR + 1.28), (m + .03, -y + .035, FLOOR + 1.23), (m, -y + .02, FLOOR + 1.19)], .006, 6)
                b.box("MANGER", "black", (m - .22, m + .22), (-y - .002, -y + .24), (FLOOR + .85, FLOOR + 1.08), .05)
        if b.v.close:
            fittings.stall(b, at, o, long, FLOOR)
        if b.near and k < n and b.v.close:                                   # a halter on its hook by each stall, a net with hay
            m = d + STALL * .20
            b.rod("HALTER", ("case_red", "case_blue", "case_green")[k % 3], [(m, -y + .020, FLOOR + 1.70), (m - .05, -y + .022, FLOOR + 1.52), (m - .02, -y + .026, FLOOR + 1.36), (m + .03, -y + .026, FLOOR + 1.36), (m + .06, -y + .022, FLOOR + 1.52), (m + .01, -y + .020, FLOOR + 1.70)], .009, 6, spline=4)
            b.rod("HALTER", "galv", [(m, -y - .002, FLOOR + 1.70), (m, -y + .045, FLOOR + 1.70), (m, -y + .055, FLOOR + 1.73)], .005, 6)
    if v.floor == "straw":
        b.box("STRAW", "wood", (first - .05, b.L - .14), (-y, y), (FLOOR + .002, FLOOR + .050), 0, seg=0)


def saddle(b, m, y, o):
    """A saddle over its arm: a curved seat, higher at both ends, a flap down each side. ``o`` = its cross-section (along the body, height)."""
    for w0, w1, up in ((y - .53, y - .43, .030), (y - .431, y - .22, 0), (y - .221, y - .11, .045)):
        b.across("SADDLE", "dark", [*((m + u, z + up) for u, z in o), *((m + u * .92, z - .035) for u, z in o[::-1])], w0, w1)


def living(b, v, holes, c):
    """A bench, a table, a small kitchen."""
    g = [q for q in holes["right"] if q[1] < c + .1 and q[2] < FLOOR + .3]
    e = max((q[1] for q in g), default=.10) + .08
    with b.only(1):
        tack = c >= 2.2 and b.near
        R.sofa(b, .12, c - (.80 if tack else .10), .58)
        if tack:                                                             # an open locker by the wall to the horses, two saddles on their arms, a bridle
            a, e, y, z1 = c - .74, c - .055, b.h - R.IN, FLOOR + 1.92
            for d in (a, e - .018):
                b.box("TACK LOCKER", "wood", (d, d + .018), (y - .60, y - .001), (FLOOR, z1), 0, seg=0)
            b.box("TACK LOCKER", "wood", (a + .017, e - .017), (y - .60, y - .001), (z1 - .018, z1), 0, seg=0)
            b.box("TACK LOCKER", "wood", (a + .017, e - .017), (y - .60, y - .001), (FLOOR + .06, FLOOR + .078), 0, seg=0)
            m = (a + e) / 2
            b.box("SADDLE SPINE", "galv", (m - .025, m + .025), (y - .016, y - .001), (FLOOR + .40, FLOOR + 1.62), .002)
            for z in (FLOOR + .72, FLOOR + 1.28):
                b.rod("SADDLE ARM", "galv", [(m, y - .010, z), (m, y - .50, z)], .020, b.v.pick(10, 4, 3))
                o = [(u, z - .075 + .125 * math.cos(u / .24 * math.pi / 2) ** .8) for u in np.linspace(-.23, .23, b.v.pick(15, 7, 3))]
                saddle(b, m, y, o)
            if b.v.close:
                b.rod("BRIDLE", "dark", [(a + .02, y - .30, FLOOR + 1.72), (a + .035, y - .33, FLOOR + 1.45), (a + .035, y - .30, FLOOR + 1.22), (a + .035, y - .27, FLOOR + 1.45), (a + .02, y - .30, FLOOR + 1.72)], .008, 6)
    with b.only(-1):
        if c - .08 - e > .55:
            R.counter(b, e, c - .06, FLOOR + .06, FLOOR + .90, .54, "wood", "plate_white", sinks=((e + c) / 2,))
            b.box("PLINTH", "dark", (e, c - .06), (b.h - R.IN - .44, b.h - R.IN), (FLOOR - .001, FLOOR + .061), 0, both=True, seg=0) if b.near else None
            R.cupboards(b, e, c - .06, b.top - .62, b.top - .15, .34, "wood")
    if c > 1.9:
        R.table(b, .50, 1.40, .02, .55)
    R.lamps(b, 1, .50, (.20, c - .15))


def wants(own) -> float:
    n = own["horses"] or 3
    return max(5.6, (0 if own["cabin"] == "no" else own["cabin_long"] or 2.4) + need(n, own["ramp_at"]) + .10)


def check(v, lay):
    n = horses(v, lay.bed)
    least = cabin(v) + need(n, v.ramp_at)
    if lay.bed < least - 1e-6:
        yield f"{n} stalls" + (f" behind a cabin of {cabin(v):.2f} m" if cabin(v) else "") + f" need a body of {least:.2f} m, this one is {lay.bed:.2f} m long", ("axles", "body_length", "body_horses", "body_cabin_long", "body_cabin", "wheelbase")


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    if v.ramp_at == "side":
        out["right"] = replace(out["right"], kept=(*out["right"].kept, R.P.Keep(cabin(v) + .10, cabin(v) + RAMP + .22, -1, 9, "the ramp is there")))
        out["rear"] = replace(out["rear"], closed="")
    else:
        out["rear"] = replace(out["rear"], closed="The rear is the ramp: nothing can be set in it")
    return out


def stands(v):
    c, out = cabin(v), []
    if c > 1.2:
        out += [["door", {"wall": "right", "at": .30, "wide": .70, "high": round(min(1.90, SUB + high(v) - .23 - S.BASE), 2)}], ["window", {"wall": "left", "at": round(max(.24, c / 2 - .55), 2), "up": .95, "wide": 1.10, "high": .55}]]
    first = c + (RAMP + .15 if v.ramp_at == "side" else .10)
    for k in range(horses(v, v.bed)):
        d = round(first + STALL * k + .42, 2)
        if k % 2 == 0 and d + .70 < v.bed - .25 and (v.ramp_at != "side" or d > c + RAMP + .25):
            out.append(["window", {"wall": "right", "at": d, "up": 1.40, "wide": .60, "high": .40}])
    return out


FIELDS = (Number("horses", "Stalls", 1, 6, 1, ""), Field("cabin", "Cabin for the riders", (Option("yes", "Yes", 3), Option("no", "No", 1))),
          Field("ramp_at", "Ramp", (Option("rear", "At the rear", 2), Option("side", "In the right side", 2))),
          Field("open", "Stands", (Option("closed", "Closed", 12), Option("ramp", "Ramp down", 0), Option("all", "Ramp down, doors open", 0))), height(2.2, 2.9), S.PLACES,
          Number("cabin_long", "Cabin, length", 1.4, 3.6, .1, "m", True, MORE), Field("floor", "Floor", (Option("rubber", "Rubber", 1), Option("straw", "With straw", 0)), group=MORE))
MODULE = Body("horse_box", "Horse box", make, version=1, weight=0, fields=FIELDS, length=(4.8, 9.6, .05, 7.0), wants=wants, high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("closed",), mass=lambda v: 1.2 + .30 * v.bed, asks=("bed", "frame_z"), usual=LAMPS, standing=lambda v: v.open != "closed",
              reach=lambda v: livestock.reach(SimpleNamespace(ramp=2.20, height=high(v), frame_z=v.frame_z)) if v.open != "closed" and v.ramp_at == "rear" else 0.0,
              check=check, walls=walls, stands=stands, fitted=True, says=lambda v: {"horses": horses(v, v.bed), "cabin_long": 2.4})
