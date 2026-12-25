"""Curtain side: cloth from the roof to the sill, on straps, smooth, or over drop sides; pushed to the front when open (task 0883g)."""
from __future__ import annotations

import numpy as np

from ..truck_frame import Body, Field, Option
from ._closed import CARGO, FLOOR, OPEN, REAR, SUB, W, Closed, base, bearing, bunch, cloth, cloth_roof, front, height, loading, rear, tape

USUAL, BOARD = 2.60, .60


def high(v):
    return v.height or USUAL


def drop_sides(b, h=BOARD, down=False):
    """Boards of hollow aluminium between short posts: their latches, their hinges along the floor."""
    n = max(1, round((b.L - .2) / 2.45))
    at = np.linspace(.09, b.L - .10, n + 1)
    y, z0 = b.h - .012, FLOOR + .035
    for k, (a, e) in enumerate(zip(at, at[1:])):
        node = f"side_{k + 1}_l"
        rows = 3 if b.near else 1
        for q in range(rows):
            z = z0 + h * q / rows
            b.box("DROP SIDE", "alu", (a + .045, e - .045), (y - .026, y), (z + .002, z + h / rows - .002), .005, both=True, node=node)
            if b.v.close:
                b.box("DROP SIDE", "alu", (a + .046, e - .046), (y - .002, y + .0035), (z + h / rows / 2 - .012, z + h / rows / 2 + .012), .002, both=True, node=node)
        if b.near:
            for d in np.linspace(a + .35, e - .35, 3):
                b.box("SIDE HINGE", "galv", (d - .03, d + .03), (y - .002, y + .010), (z0 - .07, z0 + .11), .004, both=True, node=node)
            for d in (a + .10, e - .10):
                b.box("SIDE LATCH", "galv", (d - .03, d + .03), (y - .002, y + .014), (z0 + h - .17, z0 + h - .03), .006, both=True, node=node)
        b.hinge(node, (0, y + .006, z0 - .03), "x", -174, 1.0 if down else 0.0)
    for d in at[1:-1] if b.near else ():
        b.box("STANCHION", "galv", (d - .040, d + .040), (y - .034, y - .002), (FLOOR - .05, b.top - .12), .006, both=True)


def make(v, w=W, board=BOARD, more=None):
    """``w``, ``board``: a van's; ``more(b)`` draws what stands before it -> its boxes for the far shape (task 0887e)."""
    b = Closed(v, high(v), w)
    behind, sides = v.open in ("rear", "all"), {"left": (1,), "both": (1, -1), "all": (1, -1)}.get(v.open, ())
    base(b)
    front(b, mat="body")
    arc = [(b.h - .050 + .048 * np.sin(a), b.top - .050 + .048 * np.cos(a)) for a in np.linspace(0, np.pi / 2, 5 if b.near else 3)]
    b.run("CANT RAIL", "alu", [(b.h - .10, b.top - .008), *arc, (b.h - .002, b.top - .155), (b.h - .014, b.top - .155), (b.h - .014, b.top - .045), (b.h - .10, b.top - .030)], .05, b.L - .09, both=True)
    cloth_roof(b)
    fr = rear(b, "double", behind, head=.18)
    low = FLOOR + board + .02 if v.look == "boards" else .080
    for s in (1, -1):
        with b.only(s):
            if v.look == "boards":
                drop_sides(b, board, s in sides)
            if s in sides:
                bunch(b, .10, b.h - .020, low, b.top - .13, min(.75, .10 * b.L))
                if v.look != "boards":
                    n = max(1, round(b.L / 3.3))
                    for d in np.linspace(.09, b.L - .10, n + 1)[1:-1]:
                        b.box("STANCHION", "galv", (d - .045, d + .045), (b.h - .10, b.h - .03), (FLOOR - .05, b.top - .12), .008, both=True)
            else:
                cloth(b, .085, b.L - .100, b.h - .014, low, b.top - .13, .62 if v.look == "straps" else .74 if v.look == "boards" else 1.24, v.look != "smooth", .016 if v.look != "smooth" else .006)
                if v.look == "smooth":                                       # pulled tight by a rail along its foot
                    b.box("CURTAIN RAIL", "alu", (.085, b.L - .10), (b.h - .020, b.h + .004), (.070, .135), .008, both=True)
    if v.look != "smooth":
        tape(b, b.h + .0045, .175)
    if not behind:
        from ..parts import lamp_box
        p, q = lamp_box("CONTOUR TAPE", "tape_rear.L", "tape_red", (.002, fr[0] - .10, .05), (-b.L - .010, fr[0] / 2, FLOOR + .10), (-1, 0, 0), 0, "lens_red")
        b.pair([p], [q])
    loading(b, v, .16, b.L - .2, behind or bool(sides))
    boxes = [((0, b.L), (-b.h, b.h), (.04, b.top)), *more(b)] if more else ()
    return b.finish(boxes, logo=.006 if not sides else False)


FIELDS = (Field("look", "Sides", (Option("straps", "Curtain with straps", 5), Option("boards", "Curtain over drop sides", 2), Option("smooth", "Smooth, tight curtain", 1.5))),
          height(2.2, 3.0), OPEN(Option("left", "Left side open", 0), Option("both", "Both sides open", 0), Option("all", "Everything open", 0)), CARGO)
MODULE = Body("curtain", "Curtain side", make, weight=5, fields=FIELDS, length=(4.2, 9.6, .05, 7.3), high=lambda v: SUB + high(v), width=lambda v: W, floor=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .55 + .20 * v.bed, asks=("bed",), usual=REAR)
