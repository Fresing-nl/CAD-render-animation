"""Flat bed (task 0883h)."""
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import GUARDED, Bed, bed, cargo, flat_floor, headboard

TOP = .28
LOOK = {"wood": ("chassis", "plywood", "alu"), "alu": ("alu", "alu", "alu"), "steel": ("body", "galv", "body")}


def laid(s, what, d0, d1, w, z):
    if what == "pallets":
        G.pallets(s, d0, d1, w, z)
    elif what == "drums":
        G.drums(s, d0, d1, z)
    elif what == "pipes":
        for d in (d0 + .5, (d0 + d1) / 2, d1 - .5):
            s.box("DUNNAGE", "wood", (d - .05, d + .05), (-w / 2 + .17, w / 2 - .17), (z, z + .08), .004)
        G.pipes(s, d0 + .02, d1 - .05, w / 2 - .195, z + .08, .70)
        G.over(s, [d0 + .8, (d0 + d1) / 2, d1 - .8], w / 2, z, z + .74, w / 2 - .195)


def make(v):
    s, L, w = Bed(v), v.length, v.width or 2.55
    rail, floor, wall = LOOK[v.look]
    bed(s, 0.0, L, w, TOP, rail, floor)
    if v.head != "none":
        headboard(s, w, TOP, {"boards": 1.10, "mesh": 1.45, "low": .45}[v.head], "mesh" if v.head == "mesh" else "boards", mat=wall, post=rail)
    laid(s, v.cargo, .12, L - .06, w, TOP + .001)
    if w > 2.56 and s.near:
        s.marker_boards(L + .02, w / 2 - .17, TOP - .20)
    boxes = [(0, L, w / 2, .10, TOP)] + ([(0, .08, w / 2, TOP, TOP + 1.0)] if v.head != "none" else []) + ([(.15, L - .1, 1.15, TOP, TOP + 1.1)] if v.cargo != "empty" else [])
    return s.finish(boxes)


HIGH = {"empty": 0, "pallets": 1.36, "drums": 2.02, "pipes": .80}
MODULE = Body("flat", "Flat bed", make, weight=4, length=(3.0, 9.6, .05, 6.2), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("wood", "Wooden floor", 3), Option("alu", "Aluminium", 2), Option("steel", "Painted steel", 1))),
                      Field("head", "Front wall", (Option("boards", "Boards", 3), Option("mesh", "High, with bars", 2), Option("low", "Low", 1), Option("none", "None", .5))),
                      Number("width", "Width", 2.30, 3.50, .05), cargo(("pallets", "Pallets"), ("drums", "Cable drums"), ("pipes", "Steel pipes"))),
              high=lambda v: TOP + .02 + max({"boards": 1.10, "mesh": 1.45, "low": .45, "none": .02}[v.head], HIGH[v.cargo]), width=lambda v: v.width or 2.55,
              mass=lambda v: .25 + .17 * v.bed, floor=lambda v: flat_floor(TOP, half=(v.width or 2.55) / 2)(v))
