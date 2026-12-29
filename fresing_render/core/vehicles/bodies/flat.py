"""Flat bed (task 0883h; its loads, stakes, rings and rail 0893c)."""
import numpy as np

from ..truck_frame import Body, Field, Number, Option
from . import _goods as W, _loads as G
from ._open import FILL, GUARDED, MORE, RINGS, TRACK, Bed, bed, cargo, flat_floor, full, headboard, stake

TOP = .28
LOOK = {"wood": ("chassis", "plywood", "alu"), "alu": ("alu", "alu", "alu"), "steel": ("body", "galv", "body")}


def laid(s, what, d0, d1, w, z):
    if what == "pallets":
        G.pallets(s, d0, d1, w, z)
    elif what == "drums":
        G.drums(s, d0, d1, z)
    elif what == "pipes":
        for d in (d0 + .5, (d0 + d1) / 2, d1 - .5):
            s.box("DUNNAGE", "wood", (d - .05, d + .05), (-1.1, 1.1), (z, z + .08), .004)
        G.pipes(s, d0 + .02, d1 - .05, 1.08, z + .08, .70)
        G.over(s, [d0 + .8, (d0 + d1) / 2, d1 - .8], w / 2, z, z + .74, 1.08)
    elif what in W.GOODS:
        W.laid(s, what, d0, d1, w, z)


def reaches(v, d0, d1):
    """Where the load ends: "How full" says how much of the bed is taken. (A pipe is as long as the bed.)"""
    return d0 + max(1.3, (d1 - d0) * full(v)) if v.fill is not None and v.cargo != "pipes" else d1


def head_high(v):
    return 0.0 if v.head == "none" else v.head_height or {"boards": 1.10, "mesh": 1.45, "low": .45}[v.head]


def make(v):
    s, L, w = Bed(v), v.length, v.width or 2.55
    rail, floor, wall = LOOK[v.look]
    bed(s, 0.0, L, w, TOP, rail, floor, rings=True if v.rings_side is None else v.rings_side, track=v.track == "rail")
    if v.head != "none":
        headboard(s, w, TOP, head_high(v), "mesh" if v.head == "mesh" and head_high(v) > .55 else "boards", mat=wall, post=rail)
    end = reaches(v, .12, L - .06)
    laid(s, v.cargo, .12, end, w, TOP + .001)
    for d in np.linspace(.50, L - .10, int(v.side_stakes)) if (v.side_stakes or 0) > 1 else [L / 2] if v.side_stakes else ():
        for q in (1, -1):
            stake(s, float(d), q * (w / 2 - .014), TOP + .014, TOP + (v.side_stakes_high or 1.20), rail)
    if w > 2.56 and s.near:
        s.marker_boards(L + .02, w / 2 - .17, TOP - .20)
    boxes = [(0, L, w / 2, .10, TOP)] + ([(0, .08, w / 2, TOP, TOP + 1.0)] if v.head != "none" else []) + ([(.15, end - .04, 1.15, TOP, TOP + 1.1)] if v.cargo != "empty" else [])
    return s.finish(boxes)


HIGH = {"empty": 0, "pallets": 1.36, "drums": 2.02, "pipes": .80, **{i: g[1] + .03 for i, g in W.GOODS.items()}}
MODULE = Body("flat", "Flat bed", make, weight=4, length=(3.0, 9.6, .05, 6.2), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("wood", "Wooden floor", 3), Option("alu", "Aluminium", 2), Option("steel", "Painted steel", 1))),
                      Field("head", "Front wall", (Option("boards", "Boards", 3), Option("mesh", "High, with bars", 2), Option("low", "Low", 1), Option("none", "None", .5))),
                      Number("width", "Width", 2.30, 3.50, .05), cargo(("pallets", "Pallets"), ("drums", "Cable drums"), ("pipes", "Steel pipes"), *W.OPTIONS), FILL,
                      Number("head_height", "Front wall's height", .30, 2.20, .05, group=MORE), RINGS, TRACK, Number("side_stakes", "Stakes on each side", 0, 6, 1, "", group=MORE),
                      Number("side_stakes_high", "Height of the stakes", .40, 2.20, .10, group=MORE)),
              high=lambda v: TOP + .02 + max(head_high(v) or .02, HIGH[v.cargo], (v.side_stakes_high or 1.20) + .02 if v.side_stakes else 0),
              width=lambda v: max(v.width or 2.55, {"empty": 0, "rings": 2.52, "plasterboard": 2.52}.get(v.cargo, 2.42)), mass=lambda v: .25 + .17 * v.bed, floor=lambda v: flat_floor(TOP, half=(v.width or 2.55) / 2)(v),
              says=lambda v: {"fill": 100, "side_stakes": 0, "side_stakes_high": 1.2, "head_height": head_high(v) or 1.10})
