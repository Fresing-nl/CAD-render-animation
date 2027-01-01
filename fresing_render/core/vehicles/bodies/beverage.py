"""Beverage body: crates on pallets behind a wall that swings up, or behind roller shutters bay by bay (task 0883g). How many bays, how
far each stands open, a rear and a roof that take doors, hatches … (0893b)."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..kit import rect
from ..truck_frame import Body, Field, Number, Option
from . import _fittings as H, _places as S
from ._closed import FLOOR, REAR, SUB, W, Closed, base, bearing, crates, front, height, pallet, pallets, rear, roof
from ._inside import MORE

USUAL = 2.40
MOST = 6                                                  # bays in a side
THICK, FOLD = .034, 174                                   # the side's panels: how thick; how far the lower one folds against the upper one, degrees


def high(v):
    return v.height or USUAL


def panels(b) -> tuple:
    """The side's two panels: hinge (y, z) at the roof's edge, how tall the upper one and the lower one are."""
    z0, z1 = FLOOR + .036, b.top - .137
    upper = round((z1 - z0) / 2, 4)
    return b.h + .004, z1, upper, z1 - z0 - upper


def folded(b, y, z, share, lower=False) -> tuple:
    """Where a point (y, z) of a panel is when the side is open by ``share``."""
    hy, hz, tall, _ = panels(b)
    turn = lambda p, c, a: (c[0] + (p[0] - c[0]) * math.cos(a) - (p[1] - c[1]) * math.sin(a), c[1] + (p[0] - c[0]) * math.sin(a) + (p[1] - c[1]) * math.cos(a))     # noqa: E731
    p = turn((y, z), (b.h - THICK, hz - tall), math.radians(-FOLD * share)) if lower else (y, z)
    return turn(p, (hy, hz), math.radians(90 * share))


def swing(b, share):
    """The side in two panels, one over the other, with a hinge all along between them. The upper one turns up about the roof's edge, the lower one folds in under it, led by a long link at
    each end; gas springs carry them. Open, both lie flat under the roof's edge, no higher than the body."""
    h, a, e, (hy, hz, tall, low) = b.h, .166, b.L - .160, panels(b)
    up, down, m, n = "wall_l", "wall_low_l", hz - tall, b.v.pick(3, 2, 1)
    b.hinge(up, (0, hy, hz), "x", 90, share)
    b.hinge(down, (0, h - THICK, m), "x", -FOLD, share)
    for k in ("l", "r"):
        b.doors["wall_low_" + k] = replace(b.doors["wall_low_" + k], on="wall_" + k)
    for node, z0, z1 in ((up, m + .003, hz - .004), (down, hz - tall - low, m - .003)):
        put = dict(both=True, node=node)
        b.across("BOX WALL", "body", rect(a + .02, z0 + .02, e - .02, z1 - .02, 0, 1), h - THICK, h - .004, **put)
        b.across("WALL LINING", "plate_white", rect(a + .05, z0 + .05, e - .05, z1 - .05, .01, 1), h - THICK - .0015, h - THICK + .001, **put) if b.near else None
        f = b_face(b, node)
        f.ring("WALL FRAME", "alu", a, e, z0, z1, .048, h - THICK - .0005, h + .003, .008, n)
        if b.v.close:
            f.heads([(d, h + .003, z) for d in np.arange(a + .10, e - .05, .25) for z in (z0 + .024, z1 - .024)], .006, "alu")
        for d in (b.L * .30, b.L * .70) if b.near else ():
            if node == down:
                b.box("WALL HANDLE", "black", (d - .09, d + .09), (h + .002, h + .024), (z0 + .012, z0 + .038), .008, **put)
                b.box("WALL CATCH", "stainless", (d - .16, d - .11), (h + .002, h + .016), (z0 - .040, z0 + .060), .005, **put)
    if not b.near:
        return
    b.rod("WALL HINGE", "steel", [(a + .05, h - THICK - .001, m), (e - .05, h - THICK - .001, m)], .0045, b.v.pick(8, 4, 3), both=True, node=up)
    for d in np.linspace(a + .30, e - .30, max(3, round(b.L / 1.1))):
        b.rod("WALL HINGE", "steel", [(d - .06, hy + .004, hz), (d + .06, hy + .004, hz)], .008, b.v.pick(10, 5, 3), both=True)
    place = lambda y, z, lower=False: folded(b, y, z, share, lower)                                           # noqa: E731
    for d, s in ((.128, 1), (b.L - .122, -1)):                               # (they lie in a recess beside the panels, nothing goes through them)
        q, w = d, d + s * .024
        b.box("END POST", "alu", tuple(sorted((d - s * .020, d + s * .042))), (h - .172, h - .160), (FLOOR, b.top - .13), 0, both=True, seg=0)
        foot, eye = (h - .105, hz - 1.18 * tall), (h - THICK - .032, hz - .40 * tall)                    # the spring: from the end wall to the upper panel
        top = place(*eye)
        go = np.subtract(top, foot)
        go = go / np.linalg.norm(go)
        shut = math.dist(foot, eye)
        mid = np.add(foot, go * shut * .92)
        b.rod("GAS SPRING", "black", [(q, *foot), (q, *mid)], .0135, b.v.pick(14, 7, 3), both=True)
        b.rod("GAS SPRING ROD", "chrome", [(q, *(mid - go * .02)), (q, *top)], .007, b.v.pick(10, 5, 3), both=True)
        b.box("SPRING FOOT", "galv", (q - .010, q + .010), (foot[0] - .060, foot[0] + .020), (foot[1] - .028, foot[1] + .012), .003, both=True)
        b.box("WALL BRACKET", "galv", tuple(sorted((q - s * .012, q + s * .050))), (h - THICK - .044, h - THICK + .012), (eye[1] - .020, eye[1] + .020), .003, both=True, node=up)
        p, c = (hy - .1048, hz - .05), (hy - .087, hz - tall - .070)                                       # the link: from the end wall to the lower panel
        r = place(*c, True)
        g = np.subtract(r, p)
        g = g / np.linalg.norm(g)
        o = [(p[0] - g[1] * .011, p[1] + g[0] * .011), (r[0] - g[1] * .011 + g[0] * .030, r[1] + g[0] * .011 + g[1] * .030), (r[0] + g[1] * .011 + g[0] * .030, r[1] - g[0] * .011 + g[1] * .030), (p[0] + g[1] * .011, p[1] - g[0] * .011)]
        b.run("FOLD LINK", "galv", o, w - .003, w + .003, both=True)
        b.box("LINK FOOT", "galv", tuple(sorted((w - s * .012, w - s * .0035))), (p[0] - .062, p[0] + .016), (p[1] - .016, p[1] + .016), .003, both=True)
        b.box("WALL BRACKET", "galv", tuple(sorted((w + s * .0035, w + s * .026))), (c[0] - .012, h - THICK + .012), (c[1] - .014, c[1] + .014), .002, both=True, node=down)
        b.rod("LINK PIN", "steel", [(w - s * .006, *r), (w + s * .010, *r)], .006, 8, both=True)


def b_face(b, node):
    return H.Face(b, node)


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
            b.box("BAY POST", "alu", (d - .045, d + .045), (h - .08, h), (max(.06, b.tyre_at(d, .05)), z1 + .02), 0, both=True, seg=0)
            continue
        b.upright("BAY POST", "alu", [(d - .045, h - .08), (d - .045, h - .010), (d - .035, h), (d + .035, h), (d + .045, h - .010), (d + .045, h - .08)], max(.06, b.tyre_at(d, .05)), z1 + .02, both=True)
    pitch = .058 if b.v.close else .28
    for k, (a, e) in enumerate(zip(at, at[1:])):
        a, e = a + .048, e - .048
        if b.near:
            b.box("SHUTTER BOX", "alu", (a, e), (h - .20, h - .012), (z1 - .16, z1 + .02), .012, both=True)
        up = open_by(v, k)
        zb = z0 + (z1 - .20 - z0) * up
        zs = np.linspace(zb + .06, z1 - .15, max(1, int((z1 - .15 - zb) / pitch)) + 1) if b.near else np.array([zb, z1 - .15])
        o = [(h - .033, zs[0])]
        for u, w in zip(zs, zs[1:]):
            o += [(h - .026, u + .003), (h - .019, u + (w - u) * .3), (h - .019, u + (w - u) * .75), (h - .026, w - .003)]
        b.run("SHUTTER", "body" if b.v.look == "shutters" else "alu", [*o, (h - .033, zs[-1])], a, e, both=True)
        b.box("SHUTTER FOOT", "alu", (a, e), (h - .034, h - .010), (zb, zb + .065), .006, both=True)
        if b.near:
            b.box("SHUTTER GRIP", "black", ((a + e) / 2 - .10, (a + e) / 2 + .10), (h - .014, h + .010), (zb + .018, zb + .046), .007, both=True)
            b.box("SHUTTER STRAP", "black", ((a + e) / 2 - .015, (a + e) / 2 + .015), (h - .014, h - .008), (zb - .20 if up > .15 else zb + .002, zb + .02), 0, both=True, seg=0)


def spine(b):
    """The wall along the middle: a sheet between a foot and a rail, uprights in it."""
    t = FLOOR + 1.1
    b.box("MIDDLE WALL", "alu", (.055, b.L - .125), (-.0095, .0095), (FLOOR, t), 0, seg=0)
    if not b.near:
        return
    for z in (FLOOR, t - .012):
        b.box("MIDDLE WALL", "alu", (.055, b.L - .125), (-.0125, .0125), (z, z + .050), .003)
    for d in np.arange(.70, b.L - .4, .70) if b.v.close else ():
        b.box("MIDDLE WALL", "alu", (d - .022, d + .022), (-.0125, .0125), (FLOOR + .049, t - .011), .002)


def load(b, v):
    """Two rows of pallets, one each side of the middle wall; behind shutters they stand between the posts."""
    if not b.near:
        return pallets(b, .21, b.L - .25, min(1.9, b.top - .5), kind="crates")
    at, spots = bays(v), []
    if v.look == "swing":
        n = int((b.L - .25 - .21) / .82)
        spots = [.21 + .82 * k + .41 for k in range(n)]
    else:
        for p, q in zip(at, at[1:]):
            a, e = max(.21, p + .050), min(b.L - .25, q - .050)
            n = int((e - a + 1e-6) / .81)
            spots += [a + (e - a) * (k + .5) / n for k in range(n)]
    layers = min(5, int((b.top - .137 - .24 - FLOOR - .144) / .29))
    for k, d in enumerate(spots):
        for s in (-1, 1):
            pick = (7 * k + 4 * (s > 0)) % 5
            pallet(b, d, s * .6135)
            crates(b, d, s * .6135, layers - (pick == 2), pick, k == len(spots) - 1)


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
    fr = S.rear_wall(b, things, "alu") if v.rear == "wall" else rear(b, v.rear, behind, **({"far": -95} if side and v.rear == "double" else {}))      # (open sides: the leaves do not lie along them)
    if side or behind or S.shows(v):
        if v.middle == "yes":
            spine(b)
        if v.cargo != "none":
            load(b, v)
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
MODULE = Body("beverage", "Beverage body", make, version=4, weight=1.5, fields=FIELDS, length=(4.8, 9.6, .05, 7.3), high=lambda v: SUB + high(v) + S.tops(v), standing=lambda v: v.open in ("side", "all") or swung(v) > 0, width=lambda v: W, floor_at=FLOOR, reach=lambda v: 1.30 if v.open == "all" and v.rear == "double" else 0.0, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .6 + .26 * v.bed, asks=("bed", "tyres_up"), over_tyres=.10, usual=REAR, check=check, walls=walls, says=says)
