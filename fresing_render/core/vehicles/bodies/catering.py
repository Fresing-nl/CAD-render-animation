"""Airport catering truck (task 0893b): a box on scissors that rises to an aircraft's door, a platform with rails before it over the cab, legs on the road, trolleys inside.
Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..kit import Door
from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R
from ._closed import FLOOR, REAR, SUB, W, Closed, bearing, height
from ._inside import MORE

UNDER = .34                              # what the folded scissors need between the frame and the box
ARM, TOP = .055, UNDER - .02


def high(v) -> float:
    return v.height or R.tall(v, 2.40, UNDER)


def raised(v) -> float:
    """How far the box is up now, metres."""
    if v.open != "all":
        return 0.0
    return v.up if v.up is not None else round(max(.5, 3.40 - v.frame_z - UNDER - FLOOR), 2)


def most(v) -> float:
    return round((v.bed - .9) * .82, 2)


def make(v):
    b = Closed(v, high(v))
    up = raised(v)
    room = min(1.98, b.top - .22 - S.BASE)
    way = R.item("shutter", "front", b.half - .65, 0.0, 1.30, round(room, 2), 1.0 if up else 0.0)
    things, holes, fr = R.shell(b, v, (way,), behind=v.open == "rear", inner="plate_white", floor="alu")
    platform(b, v, up)
    if S.shows(v):
        inside(b, v, holes)
        R.lamps(b, 2, .55)
    things.draw()
    for i, p in enumerate(b.out):                                            # so far all of it rides on the scissors
        if p.node == "body":
            b.out[i] = p.moved(node="lift_box")
    for n, d in list(b.doors.items()):
        if not d.on:
            b.doors[n] = Door(d.pivot, d.how, d.far, "lift_box")
    b.doors["lift_box"], b.shares["lift_box"] = Door((0, 0, 0), "slide", (0, 0, 1)), UNDER + up
    b.lamps[:] = [replace(q, at=(q.at[0], q.at[1], q.at[2] + UNDER + up)) for q in b.lamps]
    scissors(b, v, up)
    if up:
        for d in (.30, b.L - .40):
            b.box("SCISSOR FRAME", "chassis", (d - .06, d + .06), (-b.h + .06, b.h - .06), (.0, .10), .006)
        R.legs(b, (.30, b.L - .40))
    lift = UNDER + up
    boxes = [((0, b.L), (-b.h, b.h), (lift + .04, lift + b.top)), ((.1, b.L - .1), (-.5, .5), (0, lift + .05))]
    m = b.finish(boxes, logo=-.0115)
    if m.logo:
        things.sticker(m)
    m.logo = [(s, x, z + lift, w, h, y) for s, x, z, w, h, y in m.logo]
    return m


def scissors(b, v, up):
    """Two pairs of arms one over the other's side, their pins and rollers, two rams, the frames above and below."""
    L, lift = b.L, UNDER + up
    z0, z1 = .10, lift + .02
    long = min(L - .9, most(v) / .82)
    d0 = (L - long) / 2
    rise = z1 - z0
    n = 1
    run = math.sqrt(max(.01, long * long - rise * rise)) / n
    for y in (.40,):
        for z, name in ((.05, "SCISSOR FRAME"), (z1 + .035, "SCISSOR FRAME")):
            b.box(name, "chassis", (d0 - .15, d0 + long + .15), (y - .05, y + .05), (z - .05 if z < .1 else z - .035, z + .035), .006, both=True)
    for q, w, k in ((.40, .5, 0), (.33, -.5, 1)):
        a, e = (d0, z0), (d0 + run, z1)
        if k:
            a, e = (d0, z1), (d0 + run, z0)
        ux, uz = (e[0] - a[0]) / long, (e[1] - a[1]) / long
        o = [(a[0] - uz * ARM * s, a[1] + ux * ARM * s) for s in (-1, 1)] + [(e[0] - uz * ARM * s, e[1] + ux * ARM * s) for s in (1, -1)]
        b.across("SCISSOR ARM", "galv", o, q - .030, q + .030, both=True)
    if not b.near:
        return
    for d, z in ((d0, z0), (d0, z1), (d0 + run, z0), (d0 + run, z1), (d0 + run / 2, (z0 + z1) / 2)):
        b.rod("SCISSOR PIN", "steel", [(d, -.455, z), (d, .455, z)], .030, b.v.pick(18, 10, 4))
    for z in (z0, z1):
        b.rod("SCISSOR ROLLER", "steel", [(d0 + run, .36, z), (d0 + run, .44, z)], .050, b.v.pick(20, 10, 4), both=True)
    a, e = (d0 + .35, .06), (d0 + run * .66, z0 + rise * .66 - .02)          # the rams, from the lower frame to the rising arm
    m = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
    b.rod("SCISSOR RAM", "black", [(a[0], .20, a[1]), (m[0], .20, m[1])], .055, b.v.pick(20, 10, 4), both=True)
    b.rod("SCISSOR RAM ROD", "chrome", [(m[0], .20, m[1]), (e[0], .20, e[1])], .034, b.v.pick(16, 8, 4), both=True)
    b.rod("SCISSOR RAM", "steel", [(e[0], -.36, e[1]), (e[0], .36, e[1])], .028, 10)
    b.rod("SCISSOR RAM", "steel", [(a[0], -.36, a[1]), (a[0], .36, a[1])], .028, 10)


def platform(b, v, up):
    """The platform before the box, over the cab: it slides out to the aircraft's door; rails, a soft edge."""
    if v.bridge == "no":
        return
    out = (v.bridge_out or 90) / 100 if up else 0.0
    deep, w, z = 1.15, b.h - .10, FLOOR + .03
    d1, d0 = .02 - out, .02 - out - deep
    z = b.top + .06 if not up else z
    if not up:                                                               # on the road it lies on the box's roof
        d0, d1 = .10, .10 + deep
    b.box("BRIDGE", "alu", (d0, max(d1, d0 + deep) + (out if up else 0)), (-w, w), (z - .06, z), .006)
    b.box("BRIDGE EDGE", "black", (d0 - .10, d0 + .01), (-w, w), (z - .10, z + .01), .035, seg=b.v.pick(4, 2, 1))
    if not b.near:
        return
    e = d0 + deep + (out if up else 0)
    if b.v.close:
        for d in np.arange(d0 + .10, e - .04, .12):
            b.box("BRIDGE TREAD", "alu", (d - .006, d + .006), (-w + .06, w - .06), (z - .001, z + .004), 0, seg=0)
    rail = 1.05 if up else .10
    for y in (w - .03,):
        for d in np.linspace(d0 + .05, e - .05, 3):
            b.rod("BRIDGE RAIL", "yellow_hose", [(d, y, z - .01), (d, y, z + rail)], .019, 10, both=True)
        for h in (rail * .5, rail) if up else (rail,):
            b.rod("BRIDGE RAIL", "yellow_hose", [(d0 + .05, y, z + h), (e - .05, y, z + h)], .019, 10, both=True)
    if up:
        for y in (.55,):                                                     # beams that carry it, from under the box
            b.box("BRIDGE BEAM", "chassis", (d0 + .12, 1.0), (y - .04, y + .04), (.045, z - .055), .004, both=True)
    else:
        for d in (d0 + .2, d1 - .2):
            b.box("BRIDGE FOOT", "galv", (d - .04, d + .04), (-w + .1, w - .1), (b.top - .045, z - .055), .004)


def inside(b, v, holes):
    """Trolleys in rows, held by a rail; two passages."""
    if not b.near or v.cargo == "none":
        return
    y = b.h - R.IN
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            for a, e in S.spans(.40, b.L - .35, holes[name], FLOOR, FLOOR + 1.1):
                for k in range(int((e - a) / .325)):
                    d = a + .325 * k
                    b.box("TROLLEY", "alu", (d + .010, d + .312), (y - .82, y - .02), (FLOOR + .10, FLOOR + 1.03), .006, both=True)
                    b.box("TROLLEY DOOR", "plate_white", (d + .022, d + .300), (y - .826, y - .815), (FLOOR + .14, FLOOR + .97), .004, both=True)
                    b.box("TROLLEY TOP", "dark", (d + .008, d + .314), (y - .83, y - .01), (FLOOR + 1.028, FLOOR + 1.045), .004, both=True)
                    if b.v.close:
                        b.box("TROLLEY CATCH", "red_hose" if k % 3 else "mark_green", (d + .12, d + .20), (y - .838, y - .824), (FLOOR + .90, FLOOR + .93), .003, both=True)
                        for q in (d + .05, d + .27):
                            for u in (y - .76, y - .08):
                                b.rod("TROLLEY WHEEL", "rubber", [(q - .012, u, FLOOR + .050), (q + .012, u, FLOOR + .050)], .050, 12, both=True)
                                b.box("TROLLEY WHEEL", "steel", (q - .016, q + .016), (u - .016, u + .016), (FLOOR + .046, FLOOR + .102), .002, both=True)
                    else:
                        b.box("TROLLEY WHEEL", "dark", (d + .03, d + .29), (y - .78, y - .06), (FLOOR, FLOOR + .101), 0, both=True, seg=0)
                b.box("TROLLEY RAIL", "alu", (a, e), (y - .012, y + .002), (FLOOR + 1.12, FLOOR + 1.18), .004, both=True)


def wants(own) -> float:
    return round(max(6.0, own["up"] / .82 + .92 if own.get("up") and own["open"] == "all" else 0), 2)


def check(v, lay):
    if v.up is not None and v.open != "closed" and v.up > most(v) + 1e-6:
        yield f"The scissors of a body of {lay.bed:.2f} m lift {most(v):.2f} m at most, {v.up:.2f} m are asked for", ("body_length", "body_up", "wheelbase")


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    out["front"] = replace(out["front"], closed="The way to the aircraft goes through the front wall")
    return out


FIELDS = (Field("open", "Stands", (Option("closed", "Down, closed", 12), Option("rear", "Down, open at the rear", 0), Option("all", "Lifted to the aircraft", 0))), Number("up", "Lifted by", 0, 5.6, .05, "m", True), height(2.1, 2.6),
          Field("rear", "Rear", (Option("roller", "Roller door", 3), Option("double", "Two doors", 1), S.CLOSED)), Field("cargo", "Inside", (Option("trolleys", "Trolleys", 3), Option("none", "Empty", 1))), S.PLACES,
          Field("bridge", "Platform at the front", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Number("bridge_out", "Platform slides out by", 0, 120, 10, "cm", True, MORE))
MODULE = Body("catering", "Airport catering", make, version=1, weight=0, fields=FIELDS, length=(4.2, 7.8, .05, 6.0), wants=wants, high=lambda v: UNDER + SUB + high(v) + S.tops(v) + (.20 if getattr(v, "bridge", "yes") == "yes" else 0), width=lambda v: W, floor_at=FLOOR + UNDER, bearing=bearing,
              gives=("closed",), mass=lambda v: 2.4 + .42 * v.bed, asks=("bed", "frame_z"), usual=REAR, standing=lambda v: v.open == "all", check=check, walls=walls, says=lambda v: {"bridge_out": 90})
