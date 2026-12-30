"""Airport catering truck (task 0893b): a box on scissors that rises to an aircraft's door, a bridge before it that comes down once it is above the cab, legs on the road, trolleys inside.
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
ARM = .050


def high(v) -> float:
    return v.height or R.tall(v, 2.40, UNDER)


def raised(v) -> float:
    """How far the box is up now, metres."""
    if v.open != "all":
        return 0.0
    return v.up if v.up is not None else round(min(most(v), max(.5, 3.40 - v.frame_z - UNDER - FLOOR, bridge_clears(v) + .05 if v.bridge == "yes" else 0)), 2)


def most(v) -> float:
    return round((v.bed - .9) * .82, 2)


def make(v):
    b = Closed(v, high(v))
    up = raised(v)
    room = min(1.98, b.top - .22 - S.BASE)
    way = R.item("shutter", "front", b.half - .65, 0.0, 1.30, round(room, 2), 1.0 if bridge_down(v, up) or up and v.bridge == "no" else 0.0)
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
            b.box("LEG BEAM", "chassis", (d - .06, d + .06), (.478, b.h - .272), (.004, .090), .006, both=True)
        R.legs(b, (.30, b.L - .40))
    lift = UNDER + up
    boxes = [((0, b.L), (-b.h, b.h), (lift + .04, lift + b.top)), ((.1, b.L - .1), (-.5, .5), (0, lift + .05))]
    m = b.finish(boxes, logo=-.0115)
    if m.logo:
        things.sticker(m)
    m.logo = [(s, x, z + lift, w, h, y) for s, x, z, w, h, y in m.logo]
    return m


def scissors(b, v, up):
    """Two pairs of arms beside each other, crossing in the middle: pinned to lugs at one end, on rollers at the other; the body's own beams and a frame on the truck's are their tracks.
    Two telescopic rams between that frame and the inner arms."""
    L, lift = b.L, UNDER + up
    z0, z1 = .120, lift - .075
    long = min(L - .9, most(v) / .82)
    d0 = (L - long) / 2
    rise = z1 - z0
    run = math.sqrt(long * long - rise * rise)
    n = b.v.pick
    b.box("SCISSOR FRAME", "chassis", (d0 - .15, d0 + long + .15), (.300, .480), (0, .058), .006, both=True)
    b.box("SCISSOR TRACK", "chassis", (d0 - .15, d0 + long + .15), (.300, .480), (lift - .014, lift - .005), 0, both=True, seg=0)
    for q, k in ((.425, 0), (.345, 1)):                                      # the outer arms rise to the rear, the inner ones to the front
        a, e = ((d0, z0), (d0 + run, z1)) if not k else ((d0, z1), (d0 + run, z0))
        ux, uz = (e[0] - a[0]) / long, (e[1] - a[1]) / long
        o = [(a[0] - uz * ARM * s - ux * .05, a[1] + ux * ARM * s - uz * .05) for s in (-1, 1)] + [(e[0] - uz * ARM * s + ux * .05, e[1] + ux * ARM * s + uz * .05) for s in (1, -1)]
        b.across("SCISSOR ARM", "galv", o, q - .028, q + .028, both=True)
    if not b.near:
        return
    for z, t0, t1 in ((z0, .050, z0 + .055), (z1, z1 - .055, lift - .010)):  # the pinned ends: a lug between the arms
        b.box("SCISSOR LUG", "chassis", (d0 - .055, d0 + .055), (.377, .393), (t0, t1), .003, both=True)
        b.rod("SCISSOR PIN", "steel", [(d0, .310, z), (d0, .462, z)], .026, n(16, 8, 4), both=True)
    b.rod("SCISSOR PIN", "steel", [(d0 + run / 2, -.462, (z0 + z1) / 2), (d0 + run / 2, .462, (z0 + z1) / 2)], .026, n(16, 8, 4))
    for z, q in ((z0, .345), (z1, .425)):                                    # the rolling ends
        b.rod("SCISSOR ROLLER", "steel", [(d0 + run, q - .050, z), (d0 + run, q - .030, z)], .058, n(20, 10, 4), both=True)
        b.rod("SCISSOR PIN", "steel", [(d0 + run, q - .056, z), (d0 + run, q + .036, z)], .022, n(14, 8, 4), both=True)
    foot = lambda u: (d0 + math.sqrt(long * long - u * u) * .30, z0 + u * .70)                               # noqa: E731  (where a ram takes hold of the inner arm)
    low, flat = (d0 + long * .30 + 1.05, .100), UNDER - .075 - z0
    e, shut = foot(rise), math.dist(foot(flat), low)
    way = np.subtract(e, low)
    now = float(np.linalg.norm(way))
    way = way / now
    at = lambda u: (low[0] + way[0] * u, low[1] + way[1] * u)                # noqa: E731
    stages, u, r = [(0.0, shut - .09, .052)], shut - .09, .040
    while now - u > .001 and len(stages) < 4:                                # each stage comes out by nearly its own length
        e_ = min(now, u + (shut - .12 if now - u > shut - .12 else now - u))
        stages.append((u - .03, e_, r))
        u, r = e_, r - .010
    for k, (p, q, r) in enumerate(stages):
        b.rod("SCISSOR RAM" if not k else "SCISSOR RAM ROD", "black" if not k else "chrome", [(at(p)[0], .20, at(p)[1]), (at(q)[0], .20, at(q)[1])], r, n(18, 9, 4), both=True)
    b.rod("SCISSOR RAM", "steel", [(e[0], -.374, e[1]), (e[0], .374, e[1])], .030, n(14, 7, 4))
    b.rod("SCISSOR RAM", "steel", [(low[0], -.300, low[1]), (low[0], .300, low[1])], .026, n(14, 7, 4))
    for y in (.13, .27):
        b.box("SCISSOR LUG", "chassis", (low[0] - .06, low[0] + .06), (y - .010, y + .010), (.0, low[1] + .05), .003, both=True)
    b.box("SCISSOR FRAME", "chassis", (low[0] - .06, low[0] + .06), (-.302, .302), (0, .045), .004)


DECK, SLIP = 1.15, .085                  # the bridge's deck, front to rear; how far before the front wall its hinge lies


def bridge_clears(v) -> float:
    """How far the box must be up before the bridge may come down: its lowest beam then passes over the cab and what stands on its roof."""
    return round(max(0.0, (v.cab_roof or 2.7) - v.frame_z + .10 + .16 - UNDER - FLOOR), 3)


def bridge_down(v, up) -> bool:
    return up > 0 and up >= bridge_clears(v) - 1e-6


def platform(b, v, up):
    """The bridge to the aircraft: on the road, and until the box is higher than the cab, it stands upright before the front wall; above the cab it comes down on two arms like a drawbridge, held by
    two wires, and a tray slides out of it with a soft edge. Rails at both sides, a gate at the end."""
    if v.bridge == "no":
        return
    down = bridge_down(v, up)
    out = (90 if v.bridge_out is None else v.bridge_out) / 100 * (DECK - .15) / 1.2 if down else 0.0
    w, z, node, tray, r = 1.10, FLOOR + .002, "bridge", "bridge_tray", b.v.pick(12, 6, 4)
    b.hinge(node, (-SLIP, 0, z - .030), "y", 90, 0.0 if down else 1.0)
    b.hinge(tray, (0, 0, 0), "slide", (1, 0, 0), out)
    b.doors[tray] = replace(b.doors[tray], on=node)
    e, a = -SLIP - .002, -SLIP - DECK                                        # drawn as it lies: from its hinge to its edge
    put, slid = dict(node=node), dict(node=tray)
    b.box("BRIDGE", "alu", (a, e), (-w, w), (z - .050, z), .003, **put)
    b.box("BRIDGE TRAY", "alu", (a - .010, e - .10), (-w + .10, w - .10), (z - .088, z - .056), .003, **slid)
    b.rod("BRIDGE BUMPER", "rubber", [(a - .055, -w + .06, z - .060), (a - .055, w - .06, z - .060)], .046, b.v.pick(18, 8, 4), **slid)
    if not b.near:
        return
    b.box("BRIDGE TRAY", "alu", (a - .030, a - .008), (-w + .08, w - .08), (z - .092, z - .024), .003, **slid)
    for s in (1, -1):
        b.box("BRIDGE BEAM", "chassis", (a + .04, e + .012), (s * (w - .060) - .030, s * (w - .060) + .030), (z - .130, z - .049), .004, **put)
        b.box("BRIDGE GUIDE", "chassis", (a + .02, e - .06), (s * (w - .095) - .006, s * (w - .095) + .006), (z - .100, z - .049), 0, seg=0, **put)
        b.box("BRIDGE LUG", "chassis", (-SLIP - .035, -.002), (s * (w + .018) - .012, s * (w + .018) + .012), (z - .115, z + .020), .003)
        b.rod("BRIDGE PIN", "steel", [(-SLIP, s * (w - .095), z - .030), (-SLIP, s * (w + .036), z - .030)], .018, r)
    if b.v.close:
        for d in np.arange(a + .06, e - .03, .10):
            b.box("BRIDGE TREAD", "alu", (d - .005, d + .005), (-w + .07, w - .07), (z - .001, z + .004), 0, seg=0, **put)
        for d in np.arange(a - .02 + .08, a + .8, .16) if out > .2 else ():
            b.box("BRIDGE TREAD", "alu", (d - .004, d + .004), (-w + .14, w - .14), (z - .057, z - .0525), 0, seg=0, **slid)
    y, tall = w - .030, 1.05
    if down:                                                                 # the rails stand: posts, a rail in the middle, a strip at the foot, a gate at the end
        for s in (1, -1):
            for d in np.linspace(a + .05, e - .05, 3):
                b.rod("BRIDGE RAIL", "yellow_hose", [(d, s * y, z - .01), (d, s * y, z + tall)], .019, r, **put)
            for h in (tall * .5, tall):
                b.rod("BRIDGE RAIL", "yellow_hose", [(a + .05, s * y, z + h), (e - .05, s * y, z + h)], .017 if h < tall else .019, r, **put)
            b.box("TOE STRIP", "yellow_hose", (a + .02, e - .02), (s * (y + .020) - .003, s * (y + .020) + .003), (z - .001, z + .120), 0, seg=0, **put)
            for d, k in ((a - .02, .0), (a + DECK - .22, .0)) if out > .45 else ():        # those of the tray stand inside them
                b.rod("BRIDGE RAIL", "galv", [(d, s * (y - .10), z - .056), (d, s * (y - .10), z + tall - .04)], .016, r, **slid)
            for h in (tall * .5 - .03, tall - .04) if out > .45 else ():
                b.rod("BRIDGE RAIL", "galv", [(a - .02, s * (y - .10), z + h), (a + DECK - .22, s * (y - .10), z + h)], .015, r, **slid)
        g = a - .02 if out > .45 else a + .05
        for h in (.52, 1.0):                                                 # the gate at the end: a bar at hand's height, one at the knee, on hooks
            b.rod("BRIDGE GATE", "red_hose", [(g, -y + (.115 if out > .45 else .015), z + h), (g, y - (.115 if out > .45 else .015), z + h)], .014, r, node=tray if out > .45 else node)
        for s in (1, -1):                                                    # the wires that hold it
            b.rod("BRIDGE WIRE", "steel", [(-.040, s * (w + .040), z + 1.80), (a + .10, s * (w + .012), z - .020)], .005, 6)
            b.rod("BRIDGE WIRE", "steel", [(a + .10, s * (w - .02), z - .020), (a + .10, s * (w + .022), z - .020)], .012, 8)
    else:                                                                    # folded flat on the deck
        for s in (1, -1):
            for k, q in enumerate((.03, .45, .87)):
                b.rod("BRIDGE RAIL", "yellow_hose", [(a + .06, s * (y - q), z + .021), (e - .06, s * (y - q), z + .021)], .017, r, **put)
            for d in (a + .06, (a + e) / 2, e - .06):
                b.rod("BRIDGE RAIL", "yellow_hose", [(d, s * (y - .01), z + .021), (d, s * (y - .89), z + .021)], .017, r, **put)
    for s in (1, -1):                                                        # the wires' drums at the head of the front posts
        b.box("WIRE HOUSING", "galv", (-.075, -.004), (s * (w + .040) - .035, s * (w + .040) + .035), (z + 1.76, z + 1.90), .008)


def restraint(b, a, e, y):
    """What holds a row of trolleys towards the way between them: a bar on uprights that turn down, a stop for the wheels."""
    n = max(1, round((e - a) / 1.3))
    b.box("TROLLEY BAR", "stainless", (a, e), (y - .040, y), (FLOOR + .735, FLOOR + .785), .004, both=True)
    b.box("WHEEL STOP", "stainless", (a, e), (y - .030, y + .006), (FLOOR, FLOOR + .045), .003, both=True)
    for d in np.linspace(a + .02, e - .02, n + 1):
        b.box("TROLLEY BAR", "stainless", (d - .018, d + .018), (y - .038, y - .002), (FLOOR, FLOOR + .74), .003, both=True)
        if b.v.close:
            b.box("BAR LATCH", "red_hose", (d - .016, d + .016), (y - .050, y - .039), (FLOOR + .70, FLOOR + .76), .003, both=True)


def trolley(b, d, y, half, k):
    """One, .302 m wide: its shell, the door between its frames, the handle, castors with a pedal, a pocket with its card. ``half`` = the short kind."""
    deep = .405 if half else .805
    a, e, f = d + .010, d + .312, y - .020 - deep
    b.box("TROLLEY", "alu", (a, e), (f, y - .020), (FLOOR + .125, FLOOR + 1.030), .006, both=True)
    b.box("TROLLEY TOP", "dark", (a - .002, e + .002), (f - .006, y - .014), (FLOOR + 1.028, FLOOR + 1.045), .004, both=True)
    b.box("TROLLEY DOOR", "plate_white", (a + .016, e - .016), (f - .008, f + .002), (FLOOR + .150, FLOOR + .975), .004, both=True)
    if not b.v.close:
        b.box("TROLLEY WHEEL", "dark", (a + .02, e - .02), (f + .04, y - .06), (FLOOR, FLOOR + .101), 0, both=True, seg=0)
        return
    b.box("TROLLEY CATCH", ("red_hose", "mark_green", "red_hose")[k % 3], (d + .12, d + .20), (f - .018, f - .006), (FLOOR + .990, FLOOR + 1.015), .003, both=True)
    b.box("TROLLEY CARD", "plate_white" if k % 4 else "yellow_hose", (d + .09, d + .23), (f - .0105, f - .007), (FLOOR + .80, FLOOR + .90), 0, both=True, seg=0)
    b.box("TROLLEY PEDAL", "red_hose", (d + .06, d + .13), (f - .030, f + .010), (FLOOR + .105, FLOOR + .120), .003, both=True)
    b.box("TROLLEY PEDAL", "mark_green", (d + .19, d + .26), (f - .030, f + .010), (FLOOR + .105, FLOOR + .120), .003, both=True)
    for q in (d + .055, d + .267):
        for u in (f + .075, y - .095):
            b.rod("TROLLEY WHEEL", "rubber", [(q - .012, u, FLOOR + .050), (q + .012, u, FLOOR + .050)], .050, 12, both=True)
            b.box("TROLLEY WHEEL", "steel", (q - .016, q + .016), (u - .016, u + .016), (FLOOR + .046, FLOOR + .127), .002, both=True)


def inside(b, v, holes):
    """Trolleys in rows with their backs to the wall, whole ones and pairs of halves; a bar before each row, a rub rail behind it, nets at the ends."""
    if not b.near or v.cargo == "none":
        return
    y, k = b.h - R.IN, 0
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            for a, e in S.spans(.40, b.L - .35, holes[name], FLOOR, FLOOR + 1.1):
                n = int((e - a) / .325)
                if n < 1:
                    continue
                for q in range(n):
                    d, k = a + .325 * q, k + 1
                    if (q * 2 + (s > 0)) % 7 == 5:                            # two short ones behind each other
                        trolley(b, d, y, True, k)
                        trolley(b, d, y - .420, True, k + 1)
                    elif (q * 3 + (s > 0)) % 11 != 9:                         # (one place stays empty)
                        trolley(b, d, y, False, k)
                restraint(b, a - .01, a + .325 * n + .01, y - .865)
                b.box("TROLLEY RAIL", "alu", (a, e), (y - .012, y + .002), (FLOOR + .93, FLOOR + .99), .003, both=True)
                b.box("LIGHT STRIP", "plate_white", (a, e), (y - .030, y + .002), (b.top - .175, b.top - .150), .004, both=True)
    R.grilles(b, [b.L * q for q in (.30, .66)])
    with b.only(1):
        R.extinguisher(b, .24, FLOOR + .70)


def wants(own) -> float:
    return round(max(6.0, own["up"] / .82 + .92 if own.get("up") and own["open"] == "all" else 0), 2)


def check(v, lay):
    if v.open == "all" and v.bridge == "yes" and not bridge_down(v, raised(v)):
        yield f"The platform comes down only above the cab: with this cab the box must be lifted {bridge_clears(v):.2f} m, it is {raised(v):.2f} m up. Lift it further, or leave the platform off", ("body_up", "body_bridge", "roof", "cab")
    if v.up is not None and v.open != "closed" and v.up > most(v) + 1e-6:
        yield f"The scissors of a body of {lay.bed:.2f} m lift {most(v):.2f} m at most, {v.up:.2f} m are asked for", ("body_length", "body_up", "wheelbase")


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    out["front"] = replace(out["front"], closed="The way to the aircraft goes through the front wall")
    return out


FIELDS = (Field("open", "Stands", (Option("closed", "Down, closed", 12), Option("rear", "Down, open at the rear", 0), Option("all", "Lifted to the aircraft", 0))), Number("up", "Lifted by", 0, 5.6, .05, "m", True), height(2.1, 2.6),
          Field("rear", "Rear", (Option("roller", "Roller door", 3), Option("double", "Two doors", 1), S.CLOSED)), Field("cargo", "Inside", (Option("trolleys", "Trolleys", 3), Option("none", "Empty", 1))), S.PLACES,
          Field("bridge", "Platform at the front", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Number("bridge_out", "Platform slides out by", 0, 120, 10, "cm", True, MORE))
MODULE = Body("catering", "Airport catering", make, version=1, weight=0, fields=FIELDS, length=(4.2, 7.8, .05, 6.0), wants=wants, high=lambda v: UNDER + SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR + UNDER, clear=.20, bearing=bearing,
              gives=("closed",), mass=lambda v: 2.4 + .42 * v.bed, asks=("bed", "frame_z", "cab_roof"), usual=REAR, standing=lambda v: v.open == "all", check=check, walls=walls, says=lambda v: {"bridge_out": 90})
