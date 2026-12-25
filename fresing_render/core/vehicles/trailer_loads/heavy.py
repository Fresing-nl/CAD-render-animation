"""Heavy and long loads (task 0884g): cable drums that turn, bundles of pipes and piles, a tank with round ends, a transformer, a concrete beam.
Invented, with real sizes (tasks/0884/REF-trailers.md, part g). x = 0 the load's front, z = 0 what it stands on."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..spec import Field, Number, Option
from ..trailer_chassis._heavy import spots
from ..trailer_chassis._kit import SIDE, Bench, Door, plate, revolve
from ..trailer_frame import Load

ROLL = .20                               # a drum in its cradle: its lowest point above the floor


# --------------------------------------------------------------------------------------------- cable drums
def drum(s, v, node, at, D, W, how, build, full, plain=False):
    """One drum, its shaft at ``at`` = (d, y, z); ``how`` "y": across the trailer, "x": along it. It turns as the part ``node``."""
    n, r, hub = v.pick(56, 28, 12), D / 2, .22 * D
    flange, axis = ("wood", "steel")[build == "steel"], how
    t = .10 if build == "wood" else .06
    m = (s.x(at[0]), at[1], at[2])
    core = W - 2 * t
    cable = hub + (r * .90 - hub) * {"full": 1.0, "half": .55, "empty": 0.0}[full]
    if build == "wood" or not s.near:
        for q in (1, -1):
            a, b = sorted((q * (W / 2 - t), q * W / 2))
            s.add(revolve("DRUM FLANGE", flange, [(.055, a), (r - .010, a), (r, a + .010), (r, b - .010), (r - .010, b), (.055, b)] if s.near else [(.055, a), (r, a), (r, b), (.055, b)], n, axis, node=node, closed=True).moved(t=m))
    else:                                                             # steel: a rim, spokes, a ring round the hub
        for q in (1, -1):
            a, b = sorted((q * (W / 2 - t), q * W / 2))
            for r0, r1 in ((r - .11, r), (hub - .02, hub + .08), (.055, .20)):
                s.add(revolve("DRUM FLANGE", "body", [(r0, a), (r1, a), (r1, b), (r0, b)], n, axis, node=node, closed=True).moved(t=m))
            s.add(revolve("DRUM FLANGE", "body", [(.10, a + .025), (r - .05, a + .025), (r - .05, b - .025), (.10, b - .025)], n, axis, node=node, closed=True).moved(t=m))
            for k in range(12):
                w = 2 * math.pi * k / 12
                p0, p1 = (.17 * math.cos(w), .17 * math.sin(w)), ((r - .08) * math.cos(w), (r - .08) * math.sin(w))
                y = (a + b) / 2 + q * .012
                s.tube("DRUM SPOKE", "body", [_at(at, how, p0, y), _at(at, how, p1, y)], .030, 6, node=node)
    if cable > hub:
        rows = max(2, min(26 if v.close else 14, round(core / max(.055, .035 * D)))) if s.near and not plain else 1
        if rows == 1:
            prof = [(hub, -core / 2), (cable, -core / 2), (cable, core / 2), (hub, core / 2)]
        else:                                                         # the outer turns, one beside the other
            c = core / rows
            prof = [(hub, -core / 2)]
            for k in range(rows):
                mid = -core / 2 + c * (k + .5)
                prof += [(cable - c / 2 + c / 2 * math.sin(a), mid - c / 2 * math.cos(a)) for a in ((.12, .8, math.pi / 2, math.pi - .8, math.pi - .12) if v.close else (.25, math.pi / 2, math.pi - .25))]
            prof.append((hub, core / 2))
        s.add(revolve("DRUM CABLE", "black", prof, n if s.near else 14, axis, node=node, closed=True).moved(t=m))
    else:
        s.add(revolve("DRUM CORE", flange if build == "wood" else "body", [(hub - .03, -core / 2), (hub, -core / 2), (hub, core / 2), (hub - .03, core / 2)], n, axis, node=node, closed=True).moved(t=m))
    if s.near and build == "wood":                                    # bolts and a cross bar of planks on each side
        for q in (1, -1):
            for k in range(8):
                w = 2 * math.pi * (k + .5) / 8
                p = (hub * .82 * math.cos(w), hub * .82 * math.sin(w))
                s.tube("DRUM BOLT", "galv", [_at(at, how, p, q * W / 2), _at(at, how, p, q * (W / 2 + .025))], .028, 6, node=node)
            s.add(revolve("DRUM PLATE", "galv", [(.055, q * W / 2), (.16, q * W / 2), (.16, q * (W / 2 + .012)), (.055, q * (W / 2 + .012))], 20, axis, node=node, closed=True).moved(t=m))
            for k in range(1, 6):                                     # the joints between its planks
                y = -r + D * k / 6
                half = math.sqrt(r * r - y * y) - .02
                s.tube("DRUM JOINT", "dark", [_at(at, how, (-half, y), q * (W / 2 + .001)), _at(at, how, (half, y), q * (W / 2 + .001))], .005, 4, node=node)
    s.m.doors[node] = Door(m, "y" if how == "y" else "x", 360.0)


def _at(at, how, p, along):
    """A place on a drum: ``p`` = across its shaft, ``along`` = along it, as (d, y, z)."""
    return (at[0] - p[0], at[1] + along, at[2] + p[1]) if how == "y" else (at[0] - along, at[1] + p[0], at[2] + p[1])


def _drums(v):
    return int(v.count), v.across or 2.4, v.wide or 1.4


def drums_size(v):
    n, D, W = _drums(v)
    if v.lies == "along":
        return (round(n * W + (n - 1) * .30 + .10, 4), D, round(D + ROLL, 4))
    return (round(n * D + (n - 1) * .20 + .10, 4), round(max(W + .14, .8), 4), round(D + ROLL, 4))


def drums_feet(v):
    """The bars across under each cradle."""
    n, D, _W = _drums(v)
    dx = (D / 2 + .115) * math.sin(math.radians(32)) + .14
    return None if v.lies == "along" else tuple(.05 + D / 2 + j * (D + .20) + q * dx for j in range(n) for q in (-1, 1))


def drums(v):
    s = Bench(v, "wood")
    n, D, W = _drums(v)
    whole, far = drums_size(v)[0], []
    a = math.radians(32)
    R, k = D / 2, .115                                                # two rollers under each flange
    dx, z = (R + k) * math.sin(a), ROLL + R - (R + k) * math.cos(a)
    for j in range(n):
        node = f"drum_{j + 1}"
        if v.lies == "along":
            m = .05 + W / 2 + j * (W + .30)
            drum(s, v, node, (m, 0, ROLL + R), D, W, "x", v.build, v.full)
            for q in (1, -1):
                y = min(q * dx, .36) if q > 0 else max(q * dx, -.36)
                z1 = ROLL + R - math.sqrt((R + .10) ** 2 - y * y)
                for d in (m - W / 2 + .05, m + W / 2 - .05):
                    s.tube("CRADLE ROLLER", "steel", [(d - .06, y, z1), (d + .06, y, z1)], .10, 16)
                    s.box("CRADLE BLOCK", "body", (d - .10, d - .065), (y - .10, y + .10), (0, z1 + .03), .008)
                    s.box("CRADLE BLOCK", "body", (d + .065, d + .10), (y - .10, y + .10), (0, z1 + .03), .008)
            for d in (m - W / 2 + .05, m + W / 2 - .05):
                s.box("CRADLE BEAM", "body", (d - .12, d + .12), (-.44, .44), (0, .055), .008)
            s.box("DRUM MOTOR", "black", (m - .16, m + .16), (-.34, -.16), (.056, .056 + min(.10, ROLL - .08)), .015)
            far.append(revolve("w", "wood", [(0, -W / 2), (R, -W / 2), (R, W / 2), (0, W / 2)], 12, "x", node=node).moved(t=(s.x(m), 0, ROLL + R)))
        else:
            m = .05 + R + j * (D + .20)
            drum(s, v, node, (m, 0, ROLL + R), D, W, "y", v.build, v.full)
            for y in (W / 2 - .05, -W / 2 + .05):
                s.box("CRADLE BEAM", "body", (m - dx - .22, m + dx + .22), (y - .12, y + .12), (0, .055), .008)
                for q in (1, -1):
                    s.tube("CRADLE ROLLER", "steel", [(m + q * dx, y - .06, z), (m + q * dx, y + .06, z)], .105, 16)
                    for e in (-.085, .085):
                        s.side_plate("CRADLE BLOCK", "body", [(m + q * dx - .17, .05), (m + q * dx + .17, .05), (m + q * dx + .06, z + .06), (m + q * dx - .06, z + .06)], sorted((y + e - .012, y + e + .012)), both=False)
            for q in (1, -1):
                s.box("CRADLE TIE", "body", (m + q * (dx + .14) - .05, m + q * (dx + .14) + .05), (-W / 2 + .1, W / 2 - .1), (0, .05), .006)
            for q in (1, -1) if s.near else ():                       # chains from its shaft to the bed
                for e in (1, -1):
                    s.tube("DRUM CHAIN", "steel", [(m + e * .04, q * (W / 2 + .03), ROLL + R - .06), (m + e * min(R * .8, dx + .16), q * (W / 2 + .05), .04)], .010, 5)
                s.tube("DRUM SHAFT", "steel", [(m, q * (W / 2 - .02), ROLL + R), (m, q * (W / 2 + .06), ROLL + R)], .050, 14, node=node)
            far.append(revolve("w", "wood", [(0, -W / 2), (R, -W / 2), (R, W / 2), (0, W / 2)], 14, "y", node=node).moved(t=(s.x(m), 0, ROLL + R)))
    if v.lies == "along":
        s.box("CRADLE BEAM", "body", (0, whole), (-.42, .42), (0, .030), .004)
    return s.ready((), far)


def _low(v):
    return v.across or 3.6, v.wide or 2.0


def drum_low(v):
    """One big drum on its shaft: two arms hold it."""
    s = Bench(v, "wood")
    D, W = _low(v)
    drum(s, v, "drum_1", (D / 2, 0, D / 2), D, W, "y", v.build, v.full)
    s.m.doors["drum_1"] = replace(s.m.doors["drum_1"], on="drum_arms")        # it goes down with the arms
    s.tube("DRUM SHAFT", "steel", [(D / 2, -W / 2 - .30, D / 2), (D / 2, W / 2 + .30, D / 2)], .062, 18, node="drum_1")
    return s.ready((), [revolve("w", "wood", [(0, -W / 2), (D / 2, -W / 2), (D / 2, W / 2), (0, W / 2)], 14, "y", node="drum_1").moved(t=(s.x(D / 2), 0, D / 2))])


def _drum_mass(n, D, W, full):
    return n * (.06 * D * D * W + {"full": 1.45, "half": .60, "empty": 0.0}[full] * D * D * W * .62)


# --------------------------------------------------------------------------------------------- pipes, piles
def _stack(v):
    """(across, beside one another, layers, metres from layer to layer, bottom of the first)."""
    t, w = v.thick or .60, v.width or 2.40
    n = max(1, int((w + 1e-6) / t))
    rows = int(v.layers) if n > 1 or v.what != "pipes" else 1         # (one pipe across: nothing lies in the gap between two)
    step = t * math.sqrt(3) / 2 if v.what == "pipes" else t + .06
    return t, n, rows, step


def pipes_size(v):
    t, n, rows, step = _stack(v)
    return (v.length or 12.0, round(n * t, 4) + (.10 if v.what == "pipes" else 0.0), round(.10 + t + (rows - 1) * step, 4))


def pipes(v):
    s = Bench(v, "steel")
    t, n, rows, step = _stack(v)
    L, W, H = pipes_size(v)
    at = spots(0, L, 3.2, min(1.2, L / 5))
    half = n * t / 2
    kinds = v.pick(28, 18 if n * rows < 14 else 12, 6)
    for j in range(rows):
        m = n - (j % 2 if v.what == "pipes" else 0)
        z = .10 + t / 2 + j * step
        for k in range(m):
            y = (k - (m - 1) / 2) * t
            if v.what == "pipes":
                wall = max(.008, t * .03)
                if s.near:
                    s.add(revolve("PIPE", "castiron", [(t / 2 - wall, 0), (t / 2 - .001, 0), (t / 2 - .001, L), (t / 2 - wall, L)], kinds, "x", closed=True).moved(t=(s.x(L), y, z)))
                else:
                    s.tube("PIPE", "castiron", [(0, y, z), (L, y, z)], t / 2 - .001, kinds)
            else:
                s.box("PILE", "plate_white", (0, L), (y - t / 2 + .012, y + t / 2 - .012), (z - t / 2, z + t / 2), .012)
        if v.what != "pipes" and j:
            for d in at:
                s.box("BATTEN", "wood", (d - .05, d + .05), (-half, half), (z - t / 2 - .06, z - t / 2), .004)
    for d in at:
        s.box("BATTEN", "wood", (d - .06, d + .06), (-W / 2, W / 2), (0, .10), .006)
        for q in (1, -1) if v.what == "pipes" else ():
            s.side_plate("PIPE WEDGE", "wood", [(d - .05, .10), (d + .05, .10), (d + .05, .10 + t * .22), (d - .05, .10 + t * .22)], sorted((q * (half - .02 + t * .02), q * (half + .048))), both=False)
    if s.near:                                                        # a strap over it at every batten
        top = H + .006
        w1 = half - (t / 2 if v.what == "pipes" and rows % 2 == 0 else 0)
        for d in at:
            pts = [(d + .09, half + .012, .03), (d + .09, half + .012, .10 + t * .55), (d + .09, max(.05, w1 - t * .30), top), (d + .09, -max(.05, w1 - t * .30), top), (d + .09, -half - .012, .10 + t * .55), (d + .09, -half - .012, .03)]
            s.tube("STRAP", "yellow_hose", pts, .012, 5)
    return s.ready([(0, L, W / 2, 0, H)])


# --------------------------------------------------------------------------------------------- a tank, a transformer, a beam
def _tank(v):
    return v.length or 9.0, v.across or 3.0


def tank_size(v):
    n, t = _tank(v)
    return (n, max(1.0, t), round(t + .32, 4))


def tank(v):
    """A vessel with round ends on two saddles of its own."""
    s = Bench(v, "alu")
    n, t = _tank(v)
    r, z = t / 2, t / 2 + .20
    dome = min(r * .5, n * .25)
    k = v.pick(12, 8, 3)
    arc = [math.pi / 2 * j / k for j in range(k + 1)]
    prof = [*[(r * math.sin(a), dome * (1 - math.cos(a))) for a in arc], *[(r * math.sin(a), n - dome * (1 - math.cos(a))) for a in arc[::-1]]]
    s.add(revolve("VESSEL", "galv", prof, v.pick(72, 48, 16), "x").moved(t=(s.x(n), 0, z)))
    for d in (n * .22, n * .78):
        w = r * .82
        pts = [(y, z - math.sqrt(max(0.0, (r - .004) ** 2 - y * y))) for y in np.linspace(-w, w, 21 if s.near else 9)]
        F = np.array([[0.0, 0, 1], [1, 0, 0], [0, 1, 0]])
        s.add(plate("VESSEL SADDLE", "body", [*pts, (w, 0), (-w, 0)], F, s.x(d + .16), s.x(d - .16)))
        s.box("VESSEL FOOT", "body", (d - .26, d + .26), (-w - .06, w + .06), (0, .035), .006)
        for e in (-.24, .24) if s.near else ():
            s.add(revolve("VESSEL BAND", "steel", [(r - .004, -.05), (r + .010, -.05), (r + .010, .05), (r - .004, .05)], 60, "x", closed=True).moved(t=(s.x(d + e), 0, z)))
    for d, h, q in ((n * .34, .12, .26), (n * .50, .12, .32), (n * .66, .12, .18)):         # nozzles with a blind plate
        if s.v.level != "light":
            s.tube("NOZZLE", "galv", [(d, 0, z + r - .08), (d, 0, z + r + h - .03)], q * .8, 20)
            s.tube("NOZZLE FLANGE", "steel", [(d, 0, z + r + h - .05), (d, 0, z + r + h)], q, 24)
    return s.ready([(dome * .5, n - dome * .5, r * .9, z - r * .85, z + r * .85)])


def _trafo(v):
    return v.length or 7.0, v.width or 2.8, v.height or 3.4


def transformer(v):
    """A transformer as it travels: its box with ribs, without its insulators."""
    s = Bench(v, "body")
    n, w, h = _trafo(v)
    y = w / 2
    s.box("TRANSFORMER", "grey", (.10, n - .10), (-y + .12, y - .12), (.12, h - .20), .05, 2)
    s.box("TRANSFORMER LID", "grey", (.02, n - .02), (-y + .04, y - .04), (h - .20, h - .15), .008)
    s.box("TRANSFORMER SKID", "grey", (0, n), (y * .45, y * .70), (0, .12), .012, both=True)
    for d in spots(.10, n - .10, .75 if v.level != "light" else 2.5, .18):
        s.box("TRANSFORMER RIB", "grey", (d - .035, d + .035), (y - .13, y), (.16, h - .21), .006, both=True)
        if v.level == "light":
            continue
        s.box("TRANSFORMER RIB", "grey", (d - .035, d + .035), (-y + .10, y - .10), (h - .15, h - .06), .006)
    for h1 in (.55, h * .55):
        s.box("TRANSFORMER RIB", "grey", (.10, n - .10), (y - .125, y - .04), (h1 - .03, h1 + .03), .004, both=True)
    for d in (n * .2, n * .5, n * .8):
        s.tube("BLIND FLANGE", "steel", [(d, y * .3, h - .17), (d, y * .3, h)], .20, v.pick(24, 18, 8))
        s.tube("BLIND FLANGE", "steel", [(d, -y * .35, h - .17), (d, -y * .35, h - .03)], .13, v.pick(20, 14, 8))
    for d in (.42, n - .42) if v.level != "light" else ():
        s.tube("LIFTING PIN", "steel", [(d, y - .13, h * .62), (d, y - .01, h * .62)], .085, 14, both=True)
    if s.near:
        s.box("SIGN", "plate_white", (n * .5 - .3, n * .5 + .3), (y - .121, y - .116), (h * .30, h * .30 + .22), 0, 0, both=True)
        s.tube("DRAIN TAP", "castiron", [(.02, .3, .32), (.12, .3, .32)], .06, 12)
    return s.ready([(0, n, y, 0, h)])


def _beam(v):
    return v.length or 24.0, v.high or 1.5


def beam(v):
    """A concrete beam for a bridge or a hall: a wide foot, a thin web, a flange."""
    s = Bench(v)
    n, h = _beam(v)
    w = beam_wide(h)
    F = np.array([[0.0, 0, 1], [1, 0, 0], [0, 1, 0]])
    out = [(-w / 2, 0), (w / 2, 0), (w / 2, h * .13), (.10, h * .27), (.10, h * .84), (w * .42, h * .92), (w * .42, h), (-w * .42, h), (-w * .42, h * .92), (-.10, h * .84), (-.10, h * .27), (-w / 2, h * .13)]
    s.add(plate("CONCRETE BEAM", "plate_white", out, F, s.x(n), s.x(0)))
    for d in (n * .18, n * .82):
        s.tube("LIFTING LOOP", "steel", [(d - .10, 0, h - .02), (d - .09, 0, h + .14), (d + .09, 0, h + .14), (d + .10, 0, h - .02)], .016, 6)
    for k, y in enumerate((-.12, -.06, 0, .06, .12)) if s.near else ():             # the ends of its steel wires
        s.tube("STEEL END", "castiron", [(-.05, y, h * .08), (n + .05, y, h * .08)], .010, 5)
    return s.ready([(0, n, w / 2, 0, h * .2), (0, n, .10, h * .2, h)])


def beam_wide(h):
    return round(min(.90, .30 + .30 * h), 3)


_FULL = Field("full", "Cable on it", (Option("full", "Full", 3), Option("half", "Half", 1), Option("empty", "None", 1)))
_BUILD = Field("build", "The drum is of", (Option("wood", "Wood", 2), Option("steel", "Steel, with spokes", 1)))
_BED = (("open", "It needs an open bed"), ("-beam", "It needs a bed: this frame has two beams that turn"))
MODULES = (
    Load("cable_drums", "Cable drums, each in its cradle", drums, weight=.3, fields=(Field("count", "How many", (Option("1", "One", 1), Option("2", "Two", 1), Option("3", "Three", 1))), Number("across", "Drum, across", 1.0, 4.4, .05), Number("wide", "Drum, wide", .6, 3.0, .05),
         Field("lies", "Its shaft lies", (Option("across", "Across the trailer", 3), Option("along", "Along the trailer", 1))), _FULL, _BUILD), size=drums_size, feet=drums_feet, needs=_BED, mass=lambda v: _drum_mass(*_drums(v), v.full),
         moving={"drum_1": "The first drum", "drum_2": "The second drum", "drum_3": "The third drum"}),
    Load("one_drum", "One big cable drum on its shaft", drum_low, weight=.1, on="shaft", fields=(Number("across", "Drum, across", 2.5, 5.0, .05), Number("wide", "Drum, wide", 1.0, 2.8, .05), _FULL, _BUILD), size=lambda v: (_low(v)[0], _low(v)[1], _low(v)[0]),
         needs=(("drum", "A drum on its shaft needs the trailer made for it"),), mass=lambda v: _drum_mass(1, *_low(v), v.full), moving={"drum_1": "The drum"}),
    Load("heavy_pipes", "Pipes or piles, in layers", pipes, weight=.3, fields=(Field("what", "What it is", (Option("pipes", "Steel pipes", 2), Option("piles", "Concrete piles, square", 1))), Number("length", "Length of the load", 3.0, 30.0, .1), Number("thick", "Thickness", .15, 1.5, .01),
         Number("width", "Width of the load", .6, 2.45, .05), Field("layers", "Layers", (Option("2", "Two", 2), Option("1", "One", 1), Option("3", "Three", 1)))), size=pipes_size, needs=_BED,
         mass=lambda v: (.75 if v.what == "pipes" else 2.4 * _stack(v)[0]) * _stack(v)[0] * _stack(v)[1] * _stack(v)[2] * (v.length or 12.0) * (.25 if v.what == "pipes" else 1.0)),
    Load("heavy_tank", "Tank with round ends, on its saddles", tank, weight=.2, fields=(Number("length", "Length of the load", 3.0, 30.0, .1), Number("across", "Across", 1.2, 5.6, .05)), size=lambda v: (*tank_size(v)[:2], round(tank_size(v)[2] + .12, 4)), feet=lambda v: (_tank(v)[0] * .22, _tank(v)[0] * .78), needs=_BED,
         mass=lambda v: .55 * _tank(v)[0] * _tank(v)[1]),
    Load("heavy_transformer", "Transformer, as large as you say", transformer, weight=.2, fields=(Number("length", "Length of the load", 2.0, 14.0, .1), Number("width", "Width of the load", 1.4, 5.0, .05), Number("height", "Height of the load", 1.5, 4.8, .05)), size=_trafo, rails=lambda v: _trafo(v)[1] * .2875, needs=_BED,
         mass=lambda v: 1.5 * _trafo(v)[0] * _trafo(v)[1] * _trafo(v)[2] * .8),
    Load("concrete_beam", "Concrete beam", beam, weight=.2, on="ends", fields=(Number("length", "Length of the load", 8.0, 60.0, .5), Number("high", "Height of the load", .6, 2.6, .05)), size=lambda v: (_beam(v)[0], beam_wide(_beam(v)[1]), round(_beam(v)[1] + .16, 4)),
         needs=(("beam", "A long beam lies on two turning beams"),), mass=lambda v: .9 * _beam(v)[0] * _beam(v)[1]),
)
