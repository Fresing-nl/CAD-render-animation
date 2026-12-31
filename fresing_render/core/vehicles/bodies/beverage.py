"""Beverage body: crates on pallets behind a wall that swings up, or behind roller shutters bay by bay (task 0883g)."""
from __future__ import annotations

import numpy as np

from ..kit import rect
from ..truck_frame import Body, Field, Option
from ._closed import FLOOR, REAR, SUB, W, Closed, base, bearing, front, height, pallets, rear, roof, tape

USUAL = 2.40
PIVOT = (.72, .62)                                        # the swinging wall's hinge: this far from the middle, this far under the roof


def high(v):
    return v.height or USUAL


def swing(b, share):
    """The whole side as one stiff wall on two arms: it swings out and up and comes to lie flat above the roof's edge."""
    h, z0, z1, a, e, node = b.h, b.hem(.055), b.top - .135, .075, b.L - .115, "wall_l"
    b.across("BOX WALL", "body", rect(a, z0, e, z1, .02, 3), h - .034, h - .004, both=True, node=node)
    for z in (z0, z1 - .075):
        b.box("WALL FRAME", "alu", (a - .004, e + .004), (h - .042, h + .004), (z, z + .075), .008, both=True, node=node)
    for d in (a - .004, e - .066):
        b.box("WALL FRAME", "alu", (d, d + .070), (h - .042, h + .003), (z0 + .07, z1 - .07), .008, both=True, node=node)
    if b.near:
        for d in np.linspace(a, e, max(2, round(b.L / 1.25)) + 1)[1:-1]:
            b.box("WALL RIB", "alu", (d - .025, d + .025), (h - .066, h - .034), (z0 + .07, z1 - .07), .005, both=True, node=node)
        for d in (b.L * .30, b.L * .70):
            b.box("WALL HANDLE", "black", (d - .09, d + .09), (h + .002, h + .022), (z0 + .022, z0 + .052), .008, both=True, node=node)
            b.box("WALL CATCH", "stainless", (d - .16, d - .11), (h + .002, h + .018), (z0 - .02, z0 + .060), .005, both=True, node=node)
    py, pz = PIVOT[0], b.top - PIVOT[1]
    for d in (.090, b.L - .135):
        s = np.array([(py, pz), (h - .05, pz + .02)])
        b.run("WALL ARM", "galv", [(s[0, 0] - .04, pz - .045), (h - .036, pz - .10), (h - .036, pz + .10), (s[0, 0] - .04, pz + .045)], d - .010, d + .010, both=True, node=node)
        b.rod("ARM PIN", "steel", [(d - .03, py, pz), (d + .03, py, pz)], .028, 12, both=True)
        b.rod("GAS SPRING", "black", [(d + .025, .20, pz - .85), (d + .025, .48, pz - .42)], .022, 10, both=True)
        b.rod("GAS SPRING", "steel", [(d + .025, .47, pz - .435), (d + .025, .80, pz + .02)], .010, 8, both=True)
    b.hinge(node, (0, py, pz), "x", 90, share)


def shutters(b, is_open):
    """Bays between posts, each with a shutter of slats; open ones are rolled up under the roof."""
    n = max(2, round(b.L / 1.75))
    at, h, z0, z1 = np.linspace(.06, b.L - .10, n + 1), b.h, .215, b.top - .15
    for d in at[1:-1]:
        if not b.near:
            b.box("BAY POST", "alu", (d - .045, d + .045), (h - .08, h), (max(.06, b.tyre_at(d, .05)), z1 + .02), 0, both=True, seg=0)
            continue
        b.upright("BAY POST", "alu", [(d - .045, h - .08), (d - .045, h - .010), (d - .035, h), (d + .035, h), (d + .045, h - .010), (d + .045, h - .08)], max(.06, b.tyre_at(d, .05)), z1 + .02, both=True)
    pitch = .058 if b.v.close else .28
    for k, (a, e) in enumerate(zip(at, at[1:])):
        a, e = a + .048, e - .048
        if b.near:
            b.box("SHUTTER BOX", "alu", (a - .01, e + .01), (h - .20, h - .012), (z1 - .16, z1 + .02), .012, both=True)
        up = is_open and k % 3 != 2
        zb = z1 - .20 if up else z0
        zs = np.linspace(zb + .06, z1 - .15, max(1, int((z1 - .15 - zb) / pitch)) + 1) if b.near else np.array([zb, z1 - .15])
        o = [(h - .040, zs[0])]
        for u, w in zip(zs, zs[1:]):
            o += [(h - .026, u + .003), (h - .019, u + (w - u) * .3), (h - .019, u + (w - u) * .75), (h - .026, w - .003)]
        b.run("SHUTTER", "body" if b.v.look == "shutters" else "alu", [*o, (h - .040, zs[-1])], a, e, both=True)
        b.box("SHUTTER FOOT", "alu", (a, e), (h - .045, h - .012), (zb, zb + .065), .006, both=True)
        if b.near:
            b.box("SHUTTER GRIP", "black", ((a + e) / 2 - .10, (a + e) / 2 + .10), (h - .014, h + .010), (zb + .018, zb + .046), .007, both=True)
            b.box("SHUTTER STRAP", "black", ((a + e) / 2 - .015, (a + e) / 2 + .015), (h - .016, h - .010), (zb - .20 if up else zb - .02, zb + .02), 0, both=True, seg=0)


def make(v):
    b = Closed(v, high(v))
    side, behind = v.open in ("side", "all"), v.open in ("rear", "all")
    base(b)
    front(b)
    roof(b, wall=.02)
    if v.look == "swing":
        swing(b, 1.0 if side else 0.0)
    else:
        shutters(b, side)
    fr = rear(b, "double", behind)
    if side or behind:
        b.box("MIDDLE WALL", "alu", (.05, b.L - .12), (-.015, .015), (FLOOR, FLOOR + 1.1), .004)
        if v.cargo != "none":
            pallets(b, .18, b.L - .25, min(1.9, b.top - .5), kind="crates")
    if not behind:
        from ..parts import lamp_box
        p, q = lamp_box("CONTOUR TAPE", "tape_rear.L", "tape_red", (.002, fr[0] - .10, .05), (-b.L - .010, fr[0] / 2, FLOOR + .10), (-1, 0, 0), 0, "lens_red")
        b.pair([p], [q])
    boxes = [((0, b.L), (-b.h, b.h), (.04, b.top))]
    return b.finish(boxes, logo=-.0035 if v.look == "swing" and not side else False)


FIELDS = (Field("look", "Sides", (Option("swing", "Wall that swings up", 3), Option("shutters", "Roller shutters, painted", 2), Option("alu", "Roller shutters, aluminium", 1))),
          height(2.2, 2.8), Field("open", "Stands", (Option("closed", "Closed", 12), Option("side", "Sides open", 0), Option("rear", "Open at the rear", 0), Option("all", "Everything open", 0))),
          Field("cargo", "Inside", (Option("crates", "Crates on pallets", 3), Option("none", "Empty", 1))))
MODULE = Body("beverage", "Beverage body", make, weight=1.5, fields=FIELDS, length=(4.8, 9.6, .05, 7.3), high=lambda v: SUB + high(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .6 + .26 * v.bed, asks=("bed", "tyres_up"), over_tyres=.10, usual=REAR)
