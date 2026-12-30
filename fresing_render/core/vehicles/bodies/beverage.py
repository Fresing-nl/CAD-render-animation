"""Beverage body: crates on pallets behind a wall that swings up, or behind roller shutters bay by bay (task 0883g). How many bays, how
far each stands open, a rear and a roof that take doors, hatches … (0893b)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..kit import rect
from ..truck_frame import Body, Field, Number, Option
from . import _places as S
from ._closed import FLOOR, REAR, SUB, W, Closed, base, bearing, front, height, pallets, rear, roof
from ._inside import MORE

USUAL = 2.40
MOST = 6                                                  # bays in a side
PIVOT = (.72, .62)                                        # the swinging wall's hinge: this far from the middle, this far under the roof


def high(v):
    return v.height or USUAL


def swing(b, share):
    """The whole side as one stiff wall on two arms: it swings out and up and comes to lie flat above the roof's edge."""
    h, z0, z1, a, e, node = b.h, .055, b.top - .135, .075, b.L - .115, "wall_l"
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


def bays(v, L=None) -> np.ndarray:
    """Where the posts between the bays stand, metres behind the front wall."""
    L = v.length if L is None else L
    n = int(v.bays) if v.bays else min(MOST, max(2, round(L / 1.75)))
    w = np.ones(n)
    if v.bay_width == "front":
        w[0] = .62
    elif v.bay_width == "rear":
        w[-1] = .62
    return .06 + np.concatenate([[0], np.cumsum(w)]) / w.sum() * (L - .16)


def open_by(v, k) -> float:
    """How far shutter ``k`` (from 0) stands open: its own number, else as the body stands."""
    own = getattr(v, f"bay{k + 1}")
    if own is not None:
        return own / 100
    return 1.0 if v.open in ("side", "all") and k % 3 != 2 else 0.0


def shown(v) -> bool:
    """Can one look in from a side?"""
    n = len(bays(v, v.bed)) - 1
    return v.open in ("side", "all") or v.look != "swing" and any(open_by(v, k) > .02 for k in range(n)) or v.look == "swing" and swung(v) > 0


def swung(v) -> float:
    return (1.0 if v.open in ("side", "all") else 0.0) if v.swing is None else v.swing / 100


def shutters(b, v):
    """Bays between posts, each with a shutter of slats; open ones are rolled up under the roof."""
    at, h, z0, z1 = bays(v), b.h, .215, b.top - .15
    for d in at[1:-1]:
        if not b.near:
            b.box("BAY POST", "alu", (d - .045, d + .045), (h - .08, h), (.06, z1 + .02), 0, both=True, seg=0)
            continue
        b.upright("BAY POST", "alu", [(d - .045, h - .08), (d - .045, h - .010), (d - .035, h), (d + .035, h), (d + .045, h - .010), (d + .045, h - .08)], .06, z1 + .02, both=True)
    pitch = .058 if b.v.close else .28
    for k, (a, e) in enumerate(zip(at, at[1:])):
        a, e = a + .048, e - .048
        if b.near:
            b.box("SHUTTER BOX", "alu", (a - .01, e + .01), (h - .20, h - .012), (z1 - .16, z1 + .02), .012, both=True)
        up = open_by(v, k)
        zb = z0 + (z1 - .20 - z0) * up
        zs = np.linspace(zb + .06, z1 - .15, max(1, int((z1 - .15 - zb) / pitch)) + 1) if b.near else np.array([zb, z1 - .15])
        o = [(h - .040, zs[0])]
        for u, w in zip(zs, zs[1:]):
            o += [(h - .026, u + .003), (h - .019, u + (w - u) * .3), (h - .019, u + (w - u) * .75), (h - .026, w - .003)]
        b.run("SHUTTER", "body" if b.v.look == "shutters" else "alu", [*o, (h - .040, zs[-1])], a, e, both=True)
        b.box("SHUTTER FOOT", "alu", (a, e), (h - .045, h - .012), (zb, zb + .065), .006, both=True)
        if b.near:
            b.box("SHUTTER GRIP", "black", ((a + e) / 2 - .10, (a + e) / 2 + .10), (h - .014, h + .010), (zb + .018, zb + .046), .007, both=True)
            b.box("SHUTTER STRAP", "black", ((a + e) / 2 - .015, (a + e) / 2 + .015), (h - .016, h - .010), (zb - .20 if up > .15 else zb - .02, zb + .02), 0, both=True, seg=0)


def make(v):
    b = Closed(v, high(v))
    side, behind = shown(v), v.open in ("rear", "all")
    things = S.Things(b, v)
    base(b)
    front(b)
    S.cut_front(b, things)
    roof(b, wall=.02)
    S.cut_roof(b, things)
    if v.look == "swing":
        swing(b, swung(v))
    else:
        shutters(b, v)
    fr = S.rear_wall(b, things, "alu") if v.rear == "wall" else rear(b, v.rear, behind)
    if side or behind or S.shows(v):
        if v.middle == "yes":
            b.box("MIDDLE WALL", "alu", (.05, b.L - .12), (-.015, .015), (FLOOR, FLOOR + 1.1), .004)
        if v.cargo != "none":
            pallets(b, .18, b.L - .25, min(1.9, b.top - .5), kind="crates")
    if v.rear == "wall":
        S.tape_wall(b, things, fr[0], FLOOR + .10, fr[2] - .07)
    elif not behind and v.rear == "double":
        from ..parts import lamp_box
        p, q = lamp_box("CONTOUR TAPE", "tape_rear.L", "tape_red", (.002, fr[0] - .10, .05), (-b.L - .010, fr[0] / 2, FLOOR + .10), (-1, 0, 0), 0, "lens_red")
        b.pair([p], [q])
    things.draw()
    boxes = [((0, b.L), (-b.h, b.h), (.04, b.top))]
    return b.finish(boxes, logo=-.0035 if v.look == "swing" and not swung(v) else False)


def check(v, lay):
    n = len(bays(v, lay.bed)) - 1
    if v.look != "swing":
        if v.bays and (lay.bed - .16) / v.bays < .85:
            yield f"{int(v.bays)} bays in {lay.bed:.2f} m would be {(lay.bed - .16) / v.bays:.2f} m wide each; a shutter needs 0.85 m", ("body_bays", "body_length")
        for k in range(n, MOST):
            if getattr(v, f"bay{k + 1}"):
                yield f"This side has {n} bays: there is no shutter {k + 1}", (f"body_bay{k + 1}",)


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    for i in ("left", "right"):
        out[i] = replace(out[i], closed="The whole side opens: doors, windows and hatches go in the front wall, the roof and a closed rear wall (Rear)")
    return out


def says(v):
    n = len(bays(v, v.bed)) - 1
    return {"bays": n, "swing": round(100 * swung(v)), **{f"bay{k + 1}": round(100 * open_by(v, k)) for k in range(MOST) if k < n}}


FIELDS = (Field("look", "Sides", (Option("swing", "Wall that swings up", 3), Option("shutters", "Roller shutters, painted", 2), Option("alu", "Roller shutters, aluminium", 1))),
          height(2.2, 2.8), Field("open", "Stands", (Option("closed", "Closed", 12), Option("side", "Sides open", 0), Option("rear", "Open at the rear", 0), Option("all", "Everything open", 0))),
          Field("cargo", "Inside", (Option("crates", "Crates on pallets", 3), Option("none", "Empty", 1))),
          Field("rear", "Rear", (Option("double", "Two doors", 1), Option("roller", "Roller door", 0), S.CLOSED)), S.PLACES,
          Number("bays", "Shutters in each side", 2, MOST, 1, ""), Field("bay_width", "Their widths", (Option("equal", "All the same", 1), Option("front", "A narrow one at the front", 0), Option("rear", "A narrow one at the rear", 0)), group=MORE),
          Number("swing", "Swinging wall open", 0, 100, 5, "%", True, MORE), *(Number(f"bay{k + 1}", f"Shutter {k + 1} open", 0, 100, 5, "%", True, MORE) for k in range(MOST)),
          Field("middle", "Wall along the middle", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE))
MODULE = Body("beverage", "Beverage body", make, version=3, weight=1.5, fields=FIELDS, length=(4.8, 9.6, .05, 7.3), high=lambda v: SUB + high(v) + S.tops(v), standing=lambda v: v.open in ("side", "all") or swung(v) > 0, width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .6 + .26 * v.bed, asks=("bed",), usual=REAR, check=check, walls=walls, says=says)
