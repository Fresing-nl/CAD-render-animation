"""Stage truck (task 0893b): a side opens in two halves – the upper one is the stage's roof, the lower one its floor, with a second leaf that folds out – on legs that stand on the
road; a truss with lamps, loudspeakers, a backdrop, stairs. Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .. import interior_fittings as fittings
from ..kit import rect
from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R
from ._closed import FLOOR, REAR, SUB, W, Closed, bearing, height
from ._inside import MORE

SIDE, SPLIT = (.30, .32), .56            # from the ends to the opening; how much of it is the floor's half
RISE = .056                              # the stage's boards above the opening's lower edge: the floor inside is raised as high


def shares(v) -> tuple:
    """How far (roof, floor, second leaf) stand open. One after the other: the roof first, then the floor under it, then the leaf – together the leaf would go through the roof."""
    p = 0 if v.open != "set" else 100 if v.set_by is None else v.set_by
    return tuple(round(min(1.0, max(0.0, (p - a) / (e - a))), 4) for a, e in ((0, 45), (45, 80), (80, 100)))


def high(v) -> float:
    return v.height or R.tall(v, 2.85)


def make(v):
    b = Closed(v, high(v))
    s = 1 if v.side == "left" else -1
    name, up = "left" if s > 0 else "right", v.open == "set"
    a, e, z0, z1 = SIDE[0], b.L - SIDE[1], FLOOR + .03, b.top - .17
    things, holes, _ = R.shell(b, v, cut={name: ((a, e, z0, z1),)}, inner="black", behind=v.open == "rear")
    m = round(z0 + (z1 - z0) * SPLIT, 3)
    with b.only(s):
        leaves(b, v, a, e, z0, m, z1)
        if shares(v)[2] == 1:
            out = (m - z0) + (m - z0 - .12 if v.deep == "two" else 0)
            show(b, v, a, e, z0, m, z1, out)
        elif shares(v)[1] == 1:                                              # the floor lies on its legs, the leaf still on it
            stage_legs(b, a, e, (b.h + (m - z0) - .12,), z0 - .011, ())
    if up or v.open == "rear" or S.shows(v):
        R.lamps(b, 2, .8)
        with b.only(1):
            b.box("STAGE PODIUM", "ply_floor", (a, e), (-b.h + R.IN + .002, b.h - R.IN - .055), (FLOOR, z0 + RISE), 0, seg=0)
            if b.v.close:                                                    # its sheets
                for d in np.arange(a + 1.22, e - .2, 1.22):
                    b.box("FLOOR JOINT", "dark", (d - .002, d + .002), (-b.h + .06, b.h - .11), (z0 + RISE - .001, z0 + RISE + .0006), 0, seg=0)
        with b.only(-s):
            R.trunking(b, .45 if not holes["left" if s < 0 else "right"] else 1.6, b.L - .5, drops=(b.L - .7,))
            R.extinguisher(b, b.L - .205, FLOOR + .55) if not any(h[1] > b.L - .35 for h in holes["left" if s < 0 else "right"]) else None
        if b.near and not up:                                                # on the road: cases on wheels, strapped along the wall
            with b.only(-s):
                far = holes["left" if s < 0 else "right"]
                for p, q in S.spans(a + .15, e - .1, far, FLOOR, FLOOR + 1.3):
                    n = int((q - p) / .84)
                    for k in range(n):
                        case(b, p + .84 * k, -s * (b.h - R.IN - .016 - .30), z0 + RISE, 1.0 if k % 3 else .7)
                    if n:
                        R.strap(b, p - .04, p + .84 * n + .02, z0 + RISE + .62, .62)
    if up:
        R.stairs(b, v, things)
    return R.finish(b, v, things)


def case(b, d, y, z, tall):
    """A case on wheels, its middle at ``y``: ply between aluminium edges, a lid with catches, sunk handles."""
    b.box("CASE", "black", (d, d + .80), (y - .30, y + .30), (z + .12, z + .12 + tall), 0, seg=0)
    b.box("CASE EDGE", "alu", (d - .003, d + .803), (y - .303, y + .303), (z + .12 + tall * .70, z + .12 + tall * .70 + .030), .003)
    for q in (d, d + .775):
        for w in (y - .302, y + .277):
            b.box("CASE EDGE", "alu", (q - .003, q + .028), (w, w + .025), (z + .118, z + .122 + tall), .003)
    for w in (y - .302, y + .277):
        for h in (z + .118, z + .097 + tall):
            b.box("CASE EDGE", "alu", (d - .001, d + .801), (w, w + .025), (h, h + .025), .003)
    if b.v.close:
        for w, o in ((y - .3035, -1), (y + .3035, 1)):
            for q in (d + .20, d + .60):
                b.box("CASE CATCH", "stainless", (q - .055, q + .055), tuple(sorted((w, w + o * .006))), (z + .12 + tall * .70 - .045, z + .12 + tall * .70 + .070), .003)
                b.box("CASE HANDLE", "dark", (q - .070, q + .070), tuple(sorted((w - o * .001, w + o * .002))), (z + .12 + tall * .36, z + .12 + tall * .36 + .085), .002)
                b.box("CASE HANDLE", "stainless", (q - .050, q + .050), tuple(sorted((w, w + o * .010))), (z + .12 + tall * .36 + .022, z + .12 + tall * .36 + .034), .003)
    for q in (d + .10, d + .70):
        for w in (y - .20, y + .20):
            b.rod("CASE WHEEL", "rubber", [(q, w - .02, z + .055), (q, w + .02, z + .055)], .055, 12)
            b.box("CASE WHEEL", "blue_cap" if b.v.close else "steel", (q - .02, q + .02), (w - .024, w + .024), (z + .05, z + .122), .003)


def leaves(b, v, a, e, z0, m, z1):
    """The two halves of the side, and the floor's second leaf folded inside."""
    y, f, t = b.h - .012, R.H.Face(b), .046
    lower, upper, tip = "stage_floor_l", "stage_roof_l", "stage_leaf_l"
    n = b.v.pick(3, 2, 1)
    b.across("STAGE FLOOR", "body", rect(a + .006, z0 + .004, e - .006, m - .003, .008, n), y - t, y + .002, both=True, node=lower)
    b.across("STAGE BOARDS", "ply_floor", rect(a + .03, z0 + .03, e - .03, m - .02, .004, 1), y - t - .012, y - t + .001, both=True, node=lower)
    b.across("STAGE ROOF", "body", rect(a + .006, m + .003, e - .006, z1 - .004, .008, n), y - t, y + .002, both=True, node=upper)
    if v.deep == "two":
        b.box("STAGE LEAF", "ply_floor", (a + .05, e - .05), (y - t - .049, y - t - .0126), (z0 + .12, m - .006), .003, both=True, node=tip)
    if b.near:
        for node, p, q in ((lower, z0 + .004, m - .003), (upper, m + .003, z1 - .004)):
            g = R.H.Face(b, node)
            g.ring("STAGE EDGE", "alu", a + .005, e - .005, p, q, .050, y - t - .004, y + .006, .010, n)
            for d in np.linspace(a + .25, e - .25, max(3, round((e - a) / 1.3))):
                b.box("STAGE RIB", "alu", (d - .025, d + .025), (y - t - .030 if node == upper else y - .001, y - t + .002 if node == upper else y + .009), (p + .04, q - .04), .004, both=True, node=node)
        f.ring("STAGE FRAME", "alu", a - .045, e + .045, z0 - .040, z1 + .045, .046, y - .036, y + .004, .02, n)
        f.ring("STAGE SEAL", "rubber", a - .002, e + .002, z0 - .002, z1 + .002, .007, y - .030, y + .007, .01, n)
        for d in np.linspace(a + .30, e - .30, max(3, round((e - a) / 1.4))):
            for z in (z0 - .010, z1 + .008):
                b.rod("STAGE HINGE", "steel", [(d - .08, y + .008, z), (d + .08, y + .008, z)], .012, b.v.pick(10, 3, 3), both=True)
        for d in (a + .35, e - .35):
            b.box("STAGE CATCH", "galv", (d - .04, d + .04), (y, y + .014), (m - .06, m + .06), .004, both=True, node=lower)
    over, under, tipped = shares(v)
    lean = 90 + (8 if v.roof_up is None else v.roof_up)
    b.hinge(lower, (a, y + .008, z0 - .010), "x", -90, under)
    b.hinge(upper, (a, y + .008, z1 + .008), "x", lean, over)
    if b.near:                                                               # the roof's rams, one at each end, inside
        py, pz, t_ = y + .008, z1 + .008, math.radians(lean * over)
        for d, w in ((a - .052, 1), (e + .052, -1)):
            eye = (y - t - .035, z1 - .46 * (z1 - m))
            foot = (y - t - .085, z1 - .98 * (z1 - m) - .10)
            u, h = eye[0] - py, eye[1] - pz
            tip_ = (py + u * math.cos(t_) - h * math.sin(t_), pz + u * math.sin(t_) + h * math.cos(t_))
            go = np.subtract(tip_, foot) / math.dist(tip_, foot)
            end = np.add(foot, go * (math.dist(eye, foot) - .06))
            d += w * .075
            b.rod("ROOF RAM", "black", [(d, *foot), (d, *end)], .024, b.v.pick(16, 8, 4), both=True)
            b.rod("ROOF RAM ROD", "chrome", [(d, *(end - go * .03)), (d, *tip_)], .013, b.v.pick(12, 6, 4), both=True)
            b.box("RAM FOOT", "galv", (d - .030, d + .030), (foot[0] - .090, foot[0] + .012), (foot[1] - .030, foot[1] + .012), .004, both=True)
            b.box("RAM BRACKET", "galv", (d - .028, d + .028), (eye[0] - .016, y - t + .002), (eye[1] - .024, eye[1] + .024), .004, both=True, node=upper)
    if v.deep == "two":
        b.hinge(tip, (a, y - t - .0125, m - .004), "x", -180, tipped)
        for w in ("l", "r"):
            if f"stage_leaf_{w}" in b.doors:
                b.doors[f"stage_leaf_{w}"] = replace(b.doors[f"stage_leaf_{w}"], on=f"stage_floor_{w}")


def stage_legs(b, a, e, rows, under, leaf):
    """Legs that fold down from the floor: square tubes one in the other with a pin through both, a screw foot on a plate, braces between them. ``rows`` = the y of those under the floor, ``leaf`` = under its
    second leaf."""
    low = R.road(b)
    ds = np.linspace(a + .15, e - .15, max(3, round((e - a) / 2.2) + 1) if b.near else 3)
    for q, top in (*((q, under) for q in rows), *((q, under + RISE - .0256) for q in leaf)):
        if not b.near:
            for d in ds:
                b.box("STAGE LEG", "galv", (d - .03, d + .03), (q - .03, q + .03), (low, top), 0, both=True, seg=0)
            continue
        m = (low + top) / 2
        for d in ds:
            b.box("STAGE LEG", "galv", (d - .075, d + .075), (q - .075, q + .075), (top - .008, top), 0, both=True, seg=0)
            b.box("STAGE LEG", "galv", (d - .030, d + .030), (q - .030, q + .030), (m - .06, top - .007), .004, both=True)
            b.box("STAGE LEG", "alu", (d - .024, d + .024), (q - .024, q + .024), (low + .085, m + .10), .003, both=True)
            b.rod("LEG SCREW", "steel", [(d, q, low + .014), (d, q, low + .12)], .014, b.v.pick(12, 3, 3), both=True)
            b.rod("LEG PLATE", "galv", [(d, q, low + .001), (d, q, low + .016)], .070, b.v.pick(20, 6, 4), both=True)
            b.rod("LEG PIN", "red_hose", [(d, q - .042, m - .02), (d, q + .042, m - .02)], .008, 8, both=True) if b.v.close else None
        for k, (p, w) in enumerate(zip(ds, ds[1:])):                         # a brace from the head of one leg to the foot of the next, clamped to both
            u, o = (top - .10, low + .22) if k % 2 == 0 else (low + .22, top - .10)
            b.rod("LEG BRACE", "galv", [(p, q - .048, u), (w, q - .048, o)], .0175, b.v.pick(10, 3, 3), both=True)
            for d, z in ((p, u), (w, o)) if b.v.close else ():
                b.box("BRACE CLAMP", "black", (d - .034, d + .034), (q - .062, q - .022), (z - .030, z + .030), .004, both=True)


def drape(b, d0, d1, y, z0, z1, deep=.030, across=False):
    """Heavy black cloth hanging in folds from a bar; ``across`` = d and y change places."""
    n = max(4, round(abs(d1 - d0) / (.040 if b.v.close else .30)))
    u = np.linspace(d0, d1, n + 1)
    w = y + deep * .5 * np.sin(np.arange(n + 1) * (math.pi / 2)) * (1 + .25 * np.sin(np.arange(n + 1) * 1.7))
    o = [*zip(u, w - .002), *zip(u[::-1], w[::-1] + .002)]
    b.upright("BACKDROP", "black", [(q, p) if across else (p, q) for p, q in o], z0, z1)


def show(b, v, a, e, z0, m, z1, out):
    """All that stands when it plays: the legs, the truss with its lamps, loudspeakers, monitors, microphones, stairs, the cloth round the floor, the backdrop with its wings."""
    s, y, low, t = b.sides[0], b.h, R.road(b), z0 + RISE
    far = y + out - .10
    stage_legs(b, a, e, (y + (m - z0) - .12,) if v.deep == "two" else (far,), z0 - .011, (far,) if v.deep == "two" else ())
    if v.skirt == "yes":
        b.box("STAGE SKIRT", "black", (a + .02, e - .02), (far + .102, far + .108), (low + .02, t - .040), 0, both=True, seg=0)
        for d in (a + .02, e - .026):
            b.box("STAGE SKIRT", "black", (d, d + .006), (y + .02, far + .108), (low + .02, z0 - .012), 0, both=True, seg=0)
    back, top = -s * (b.h - R.IN - .10), b.top - .155                        # three cloths that overlap, on a bar; a wing at each end
    if b.near:
        n = 3
        for k in range(n):
            p, q = a + .05 + (e - a - .10) * k / n - .06 * (k > 0), a + .05 + (e - a - .10) * (k + 1) / n + .06 * (k < n - 1)
            drape(b, p, q, back + s * .050 * (k % 2), t + .01, top)
        b.rod("BACKDROP BAR", "alu", [(a + .02, back + s * .025, top + .012), (e - .02, back + s * .025, top + .012)], .017, b.v.pick(10, 5, 3))
        for d in (a + .10, e - .10):
            drape(b, *sorted((back + s * .35, back + s * 1.25)), d, t + .01, top, across=True)
            b.rod("BACKDROP BAR", "alu", [(d, back + s * .30, top + .012), (d, back + s * 1.30, top + .012)], .017, b.v.pick(10, 5, 3))
    else:
        b.box("BACKDROP", "black", (a, e), tuple(sorted((back, back + s * .006))), (t, top), 0, seg=0)
    if not b.near:
        return
    tilt = math.radians(8 if v.roof_up is None else v.roof_up)
    long = z1 - m
    edge = (y + long * math.cos(tilt) - .16, z1 + long * math.sin(tilt))      # the roof's free end
    under = edge[1] - .30
    truss(b, a + .10, e - .10, edge[0], under)
    if v.lights == "yes":
        for k, d in enumerate(np.linspace(a + .55, e - .55, max(3, round((e - a) / .8)))):
            b.rod("STAGE LAMP", "black", [(d, edge[0] + .12, under - .10), (d, edge[0] + .10, under - .25)], .010, b.v.pick(6, 4, 3), both=True)
            b.rod("STAGE LAMP", "black", [(d, edge[0] + .11, under - .24), (d, edge[0] - .10, under - .36)], (.060, .095), b.v.pick(18, 6, 4), both=True)
            if b.v.close:
                fittings.spotlight(b, d, edge[0], under)
            b.rod("STAGE LAMP LENS", ("white_lamp", "lens_red", "lens_amber")[k % 3], [(d, edge[0] - .098, under - .359), (d, edge[0] - .108, under - .365)], .086, b.v.pick(18, 6, 4), both=True)
    for d in np.linspace(a + .40, e - .40, 4) if b.v.close else ():                                # clamped under the roof
        b.rod("TRUSS CLAMP", "steel", [(d, edge[0], under + .16), (d, edge[0], under + .275)], .012, b.v.pick(8, 4, 3), both=True)
    for d in (a + .16, e - .16):                                             # the props of the roof
        b.rod("ROOF PROP", "alu", [(d, edge[0], t + .004), (d, edge[0], under + .02)], .028, 12, both=True)
        b.box("ROOF PROP", "galv", (d - .09, d + .09), (edge[0] - .09, edge[0] + .09), (t, t + .012), .003, both=True)
    if v.sound == "yes":
        for d in (a + .42, e - .42 - .62):
            for k, h in enumerate((.62, .62, .78)):
                z = t + sum((.62, .62, .78)[:k])
                b.box("LOUDSPEAKER", "black", (d, d + .62), (y + .55, y + 1.15), (z, z + h - .004), b.v.pick(.012, .004, 0), both=True)
                b.box("LOUDSPEAKER GRILLE", "dark", (d + .03, d + .59), (y + 1.148, y + 1.158), (z + .03, z + h - .034), .004, both=True)
                r = .20 if k < 2 else .13
                b.rod("LOUDSPEAKER GRILLE", "grey", [(d + .31, y + 1.150, z + h / 2), (d + .31, y + 1.178, z + h / 2)], r, b.v.pick(26, 12, 5), both=True)
    for d in (a + (e - a) * .36, a + (e - a) * .62):                         # monitors that look at the player, a microphone before each
        q = min(far - .35, y + 1.15)
        o = [(q, t), (q + .36, t), (q + .36, t + .10), (q + .12, t + .34), (q, t + .26)]
        o = [(q + (.36 - (u - q)), z) for u, z in o][::-1]                   # its face to the player
        b.run("MONITOR", "black", o, d - .29, d + .29, both=True)
        b.run("MONITOR GRILLE", "dark", [(q + .0186, t + .1214), (q + .2186, t + .3214), (q + .2130, t + .3270), (q + .0130, t + .1270)], d - .26, d + .26, both=True)
        w = q - .55
        b.rod("MICROPHONE STAND", "black", [(d, w, t), (d, w, t + .018)], .125, b.v.pick(20, 9, 4), both=True)
        b.rod("MICROPHONE STAND", "black", [(d, w, t + .015), (d, w, t + 1.42)], .010, b.v.pick(8, 5, 3), both=True)
        b.rod("MICROPHONE", "black", [(d, w - .10, t + 1.47), (d, w + .06, t + 1.40)], (.018, .011), b.v.pick(10, 5, 3), both=True)
        b.rod("MICROPHONE", "steel", [(d, w - .145, t + 1.49), (d, w - .098, t + 1.469)], .025, b.v.pick(14, 6, 4), both=True)
    for d in (e - 1.15,):                                                    # steps up to it, before its front edge
        n, rise = 5, (t - low) / 5
        for k in range(n - 1):
            q = far + .115 + .27 * k
            b.box("STAGE STEP", "ply_floor", (d, d + .95), (q - .01, q + .29), (t - rise * (k + 1) - .030, t - rise * (k + 1)), .003, both=True)
        for w in (d + .01, d + .94):
            b.across("STAGE STEP", "black", [(w - .012, low), (w + .012, low), (w + .012, t - rise - .02), (w - .012, t - rise - .02)], far + .110, far + .145, both=True)
            o = [(far + .114, t - rise - .03), (far + .114, t - rise - .20), (far + .115 + .27 * (n - 1) - .06, low), (far + .115 + .27 * (n - 1) + .02, low), (far + .115 + .27 * (n - 1) + .02, low + rise - .03)]
            b.run("STAGE STEP", "black", o, w - .012, w + .012, both=True)
    if v.rail == "yes":                                                      # rails at both ends of the floor
        for d in (a + .05, e - .05):
            for q in np.linspace(y + .12, far, 3):
                b.rod("STAGE RAIL", "black", [(d, q, t), (d, q, t + 1.08)], .019, b.v.pick(10, 3, 3), both=True)
            for h in (.55, 1.08):
                b.rod("STAGE RAIL", "black", [(d, y + .12, t + h), (d, far, t + h)], .019, b.v.pick(10, 3, 3), both=True)


def truss(b, d0, d1, y, z, wide=.24):
    """A square truss along the stage."""
    k = wide / 2
    for q, h in ((-k, -k), (k, -k), (-k, k), (k, k)):
        b.rod("TRUSS", "alu", [(d0, y + q, z + h), (d1, y + q, z + h)], .025, b.v.pick(10, 4, 3), both=True)
    n = max(4, round((d1 - d0) / (.42 if b.v.close else .9)))
    at = np.linspace(d0 + .03, d1 - .03, n + 1)
    for i, (p, q) in enumerate(zip(at, at[1:])):
        w = 1 if i % 2 else -1
        for o in ([(p, y - k * w, z - k), (q, y + k * w, z - k)], [(p, y - k, z - k * w), (q, y - k, z + k * w)], [(p, y + k, z - k * w), (q, y + k, z + k * w)]):
            b.rod("TRUSS", "alu", o, .010, b.v.pick(6, 3, 3), both=True)


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    out[v.side] = replace(out[v.side], closed="This side is the stage: things go in the other side, the front and the rear wall")
    return out


def stands(v):
    if v.rear == "wall":
        return [["door", {"wall": "rear", "at": .80, "wide": .90, "high": 1.99}]]
    return [["door", {"wall": "left" if v.side == "right" else "right", "at": .50, "wide": .90, "high": 1.99}]]


FIELDS = (Field("side", "Stage", (Option("right", "On the right", 3), Option("left", "On the left", 1))), Field("open", "Stands", (Option("closed", "Closed", 12), Option("rear", "Open at the rear", 0), Option("set", "Stage set up", 0))),
          height(2.5, 2.95), Field("rear", "Rear", (Option("double", "Two doors", 1), Option("roller", "Roller door", 0), S.CLOSED)), S.PLACES,
          Field("deep", "Stage floor", (Option("two", "Two leaves, deep", 3), Option("one", "One leaf", 1)), group=MORE), Number("set_by", "Set up so far", 0, 100, 5, "%", True, MORE), Number("roof_up", "Roof's slope", 0, 25, 1, "°", True, MORE),
          Field("lights", "Lamps on the truss", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Field("sound", "Loudspeakers", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE),
          Field("skirt", "Cloth round the floor", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Field("rail", "Rails at its ends", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE))
MODULE = Body("stage", "Stage truck", make, version=1, weight=0, fields=FIELDS, length=(5.5, 9.6, .05, 8.0), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("closed",), mass=lambda v: 1.8 + .32 * v.bed, asks=("bed", "frame_z"), usual=REAR, standing=lambda v: v.open == "set", reach=lambda v: .95 if v.rear == "wall" and v.open == "set" else 0.0, walls=walls, stands=stands, fitted=True, says=lambda v: {"roof_up": 8, "set_by": 100})
