"""Road works: a deck with drop sides, lockers, cones and signs, the arrow board that folds up behind, and the crash cushion at the rear as a thing of its own (task 0883i)."""
from __future__ import annotations

from ...lamps import Lamp
from ..truck_frame import Body, Field, Option, Thing
from ._special import SUB, Shop, circle, floor, math, np, plate, rails_strong, rounded, tagged_lamp, FRONT

DECK = SUB + .14


def arrow(b, d, z, up, on, w=2.30, h=2.10):
    """The board: slanting stripes along its foot, an arrow of 13 round lamps in a black field, two large flashing lamps above."""
    with b.move("arrow_board", (d, 0, z), "y", -90.0, 0.0 if up else 90.0):
        b.box("ARROW BOARD", "alu", (d, d + .05), (-w / 2, w / 2), (z, z + h), .010)
        b.box("ARROW FIELD", "black", (d + .049, d + .058), (-w / 2 + .10, w / 2 - .10), (z + .46, z + h - .10), 0)
        b.stripes("front", (-w / 2 + .03, w / 2 - .03), (z + .05, z + .40), d + .05, step=.16, out=-1)
        for q in (-w / 2, w / 2 - .04):
            b.box("BOARD FRAME", "alu", (d - .05, d + .06), (q, q + .04), (z, z + h), .006)
        for q in (z, z + .43, z + h - .04):
            b.box("BOARD FRAME", "alu", (d - .05, d + .06), (-w / 2, w / 2), (q, q + .035), .006)
        zc = z + .46 + (h - .56) / 2
        s = {"left": 1, "right": -1}.get(on, 1)
        tip = [(.80, 0), (.52, .26), (.52, -.26), (.24, .50), (.24, -.50), (.50, 0), (.20, 0), (-.10, 0), (-.40, 0), (-.70, 0)]
        for k, (y, zz) in enumerate(tip):
            tagged_lamp(b, "ARROW LAMP", f"arrow_{k + 1}", .072, (d + .058, s * y, zc + zz), on != "off")
        for y in (.75, -.75):
            b.lathe("FLASH LAMP HOUSING", "black", [(0, .0), (.16, 0), (.18, .03), (.18, .10), (0, .10)], (d + .02, y, z + h + .16), "x", 24)
            tagged_lamp(b, "FLASH LAMP", "arrow_flash." + ("L" if y > 0 else "R"), .145, (d + .02, y, z + h + .16), on != "off")
            b.box("FLASH LAMP FOOT", "alu", (d - .03, d + .02), (y - .03, y + .03), (z + h - .02, z + h + .10), 0)
        if b.near:
            for q in (-.6, 0, .6):
                b.box("BOARD RIB", "alu", (d - .035, d), (q - .02, q + .02), (z + .03, z + h - .03), .004)


def make(v):
    b, L = Shop(v), v.length
    W, n = 2.50, 5 if v.close else 2
    y = W / 2
    b.subframe()
    lock = .95 if v.style == "lockers" else 0.0                         # a cabinet across behind the cab
    b.box("DECK", "plywood", (.05, L - .04), (-y + .06, y - .06), (DECK - .03, DECK), 0)
    if b.near:
        for d in np.arange(.3, L - .1, .55):
            b.box("CROSS BEARER", "chassis", (d - .025, d + .025), (-y + .05, y - .05), (SUB, DECK - .03), 0)
    b.box("EDGE BEAM", "chassis", (.0, L), (y - .055, y), (DECK - .13, DECK + .012), .010, both=True)
    b.box("REAR BEAM", "chassis", (L - .05, L), (-y, y), (DECK - .13, DECK + .012), .010)
    if lock:
        for s in (1, -1):
            b.lockers("CABINET", "body", .04, .04 + lock, DECK, DECK + 1.72, y, 1.2, 1, s, v.doors == "open", "cabinet", hinge="front", inside=shelves)
        b.box("CABINET ROOF", "body", (.02, .06 + lock), (-y - .01, y + .01), (DECK + 1.72, DECK + 1.76), .015)
    else:
        for q in (-1.18, -.4, .4, 1.18):
            b.beam("HEADBOARD POST", "body", (.04, q, SUB), (.04, q, DECK + 1.2), .07, .06)
        for z in np.arange(DECK + .06, DECK + 1.15, .20):
            b.box("HEADBOARD", "alu", (.03, .055), (-y + .02, y - .02), (z, z + .19), .006)
    a = lock + .08 if lock else .08
    # ---- drop sides between posts
    m = max(1, round((L - a) / 2.0))
    w = (L - .08 - a) / m
    for k in range(m + 1):
        d = a + k * w
        b.box("SIDE POST", "steel", (d - .03, d + .03), (y - .065, y - .002), (DECK - .02, DECK + .42), .006, both=True)
    for k in range(m):
        for s in (1, -1):
            nm = f"side_{k + 1}" + (".L" if s > 0 else ".R")
            d0, d1 = a + k * w + .038, a + (k + 1) * w - .038
            with b.move(nm, ((d0 + d1) / 2, s * (y - .03), DECK + .015), "x", s * 175.0, 0.0):
                for q in range(2):
                    z = DECK + .02 + q * .20
                    b.sheet("DROP SIDE", "alu", rounded([(d0, z), (d1, z), (d1, z + .192), (d0, z + .192)], .012, 2), "side", s * (y - .045), s * (y - .018), .005)
                    if b.close:
                        for zz in (.05, .10, .15):
                            b.box("SIDE GROOVE", "alu", (d0 + .02, d1 - .02), (s * (y - .018) - .003, s * (y - .018) + .003), (z + zz - .004, z + zz + .004), 0)
                for d in (d0 + .10, d1 - .10):
                    b.box("SIDE CATCH", "steel", (d - .035, d + .035), (s * (y - .018) - .010, s * (y - .018) + .010), (DECK + .30, DECK + .40), .004)
    for s in (1, -1):
        with b.move("tail" + (".L" if s > 0 else ".R"), (L - .02, s * .6, DECK + .015), "y", -175.0, 0.0):
            b.box("TAIL BOARD", "alu", (L - .045, L - .018), (.02 if s > 0 else -y + .07, y - .07 if s > 0 else -.02), (DECK + .02, DECK + .41), .006)
    # ---- what it carries: cones in stacks, signs in their rack, beacons, barriers
    if v.carries == "cones" and L - a > 1.2:
        k = 0
        for d in np.arange(a + .40, min(L - 1.3, a + 2.4), .50):
            for yy in (.85, .37, -.11):
                b.cone(d, yy, DECK, .75, 5 - k % 3)
                k += 1
        for q in range(5):                                                # signs upright in a rack at the right
            yy = -.60 - q * .11
            d = a + .30 + .12 * q
            b.box("SIGN FOOT", "rubber", (d, d + .85), (yy - .04, yy + .04), (DECK, DECK + .10), .01)
            o = circle(d + .42, DECK + .78, .30, 32) if q % 2 else rounded([(d + .06, DECK + .50), (d + .78, DECK + .50), (d + .42, DECK + 1.12)], .05, 4)
            i = circle(d + .42, DECK + .78, .235, 32) if q % 2 else rounded([(d + .17, DECK + .56), (d + .67, DECK + .56), (d + .42, DECK + .99)], .04, 4)
            b.sheet("SIGN", "lens_red", o, "side", yy - .003, yy + .003)
            b.sheet("SIGN", "plate_white", i, "side", yy - .0045, yy + .0045)
            b.pipe("SIGN POST", "galv", [(d + .42, yy - .02, DECK + .05), (d + .42, yy - .02, DECK + .60)], .02, 8)
        b.box("SIGN RACK", "galv", (a + .25, a + 1.75), (-1.16, -.52), (DECK + .34, DECK + .37), 0) if False else None
        for d in (a + .28, a + 1.70):
            b.pipe("SIGN RACK", "galv", [(d, -.50, DECK), (d, -.50, DECK + .55), (d, -1.17, DECK + .55), (d, -1.17, DECK)], .018, 8, bend=.05)
    # ---- the arrow board on its mast behind
    d = L - .30
    up = v.board != "folded"
    if v.board != "none":
        z = DECK + .95
        for q in (-.85, .85):
            b.beam("BOARD MAST", "body", (d - .08, q, DECK), (d - .08, q, z), .08, .08)
        b.beam("BOARD MAST", "body", (d - .08, -.89, z - .02), (d - .08, .89, z - .02), .07, .07)
        arrow(b, d, z + .04, up, {"left": "left", "right": "right"}.get(v.board, "off"))
        for q in (-.55, .55):
            if up:
                b.ram((d - .85, q, DECK + .10), (d - .04, q, z + .55), .035, .5)
            else:
                b.ram((d - .85, q, DECK + .10), (d - .55, q, z + .02), .035, .1)
    b.side_markers(y + .002, DECK - .06)
    b.tape(.2, L - .1, y + .002, DECK - .11, .025)
    b.tape_rear(L + .001, .3, 1.2, DECK - .06)
    top = DECK + 1.76 if lock else DECK + 1.2
    b.beacon(.10 if not lock else .5, 1.0, top, "body_beacon", both=True)
    b.work_lamp(.14 if not lock else lock + .08, .70, top - .16, "deck_work", both=True)
    b.boxes = [((L, W, .55), (-L / 2, 0, DECK + .14)), *([((lock, W, 1.7), (-lock / 2, 0, DECK + .86))] if lock else [((.06, W, 1.2), (-.04, 0, DECK + .6))])]
    if lock:
        b.logo = [(s, -.04 - lock / 2, DECK + 1.25, .6, .4, y - .002) for s in (1, -1)]
    _ = (FRONT, Lamp, math, plate)
    return b.done(1)


def shelves(b, k, d0, d1, z0, z1, y0, y1):
    """The inside of a cabinet: shelves, boxes, lamps, a coil of rope."""
    for q, z in enumerate((z0 + .42, z0 + .84, z0 + 1.22)):
        b.box("SHELF", "galv", (d0, d1), (y0 + .02, y1 - .02), (z, z + .02), 0)
        for j in range(2):
            d = d0 + .08 + j * (d1 - d0) / 2
            b.box("CRATE", ("orange_plate", "grey", "yellow_hose")[(q + j) % 3], (d, d + (d1 - d0) / 2 - .14), (y1 - .42, y1 - .06), (z + .02, z + .24), .012)
    b.lathe("ROPE", "yellow_hose", [(.10, 0), (.20, .02), (.20, .14), (.10, .16)], ((d0 + d1) / 2, y1 - .28, z0), "z", 18)


def cushion(v):
    """The crash cushion: two boxes of aluminium honeycomb hinged to each other, folded up behind the truck or lying down in line."""
    b = Shop(v)
    down = v.pose == "down"
    g = -v.frame_z
    b.box("CUSHION FRAME", "chassis", (.0, .10), (-1.0, 1.0), (g + .34, g + .62), .012)
    b.beam("CUSHION ARM", "chassis", (-.55, .42, -.16), (.05, .42, g + .50), .10, .14, both=True)
    W, H, A = 2.36, .62, 1.85

    def boxes(name, d0, d1, end):
        z0, z1 = g + .28, g + .28 + H
        b.box(name, "yellow_hose", (d0 + .02, d1 - .02), (-W / 2 + .03, W / 2 - .03), (z0 + .02, z1 - .02), .010)
        for d in (d0, d1 - .05) if b.near else ():
            b.box("CUSHION RIM", "alu", (d, d + .05), (-W / 2, W / 2), (z0, z1), .008)
        for d in np.arange(d0 + .30, d1 - .15, .30) if b.near else ():
            b.box("CUSHION FOLD", "yellow_hose", (d - .02, d + .02), (-W / 2 + .015, W / 2 - .015), (z0 + .008, z1 - .008), .006)
        if end:
            b.stripes("front", (-W / 2 + .03, W / 2 - .03), (z0 + .04, z1 - .04), d1, step=.18, out=-1)
            for nm, kind, y, mat, fn in (("cushion_tail.L", "tail", 1.0, "lens_red", ""), ("cushion_turn.L", "indicator", .84, "lens_amber", "left")):
                b.lamp("CUSHION LAMP", nm, kind, (.03, .12, .09), (-(d1 + .012), y, z0 + .12), (-1, 0, 0), .01, mat, both=True, function=fn)
    with b.move("cushion", (.12, 0, g + .34), "y", 92.0, 0.0 if down else 92.0):
        boxes("CRASH CUSHION", .12, .12 + A, False)
        with b.move("cushion_2", (.12 + A, 0, g + .28 + H), "y", 178.0, 0.0 if down else 178.0):
            boxes("CRASH CUSHION", .12 + A + .02, .12 + 2 * A, True)
    for q in (.7, -.7) if not down else ():
        b.ram((.02, q, g + .60), (.10, q, g + 1.2), .035, .4)
    b.boxes = [((2 * A, W, H), (-.12 - A, 0, g + .28 + H / 2))] if down else [((1.3, W, A), (-.77, 0, g + .3 + A / 2))]
    return b.done(2)


def floors(v):
    a = 1.05 if v.style == "lockers" else .10
    return [floor(DECK, a, v.length - (.45 if v.board != "none" else .08), 2.34, rails_strong(a, v.length, 1.5), 2.0)]


def high(v):
    return DECK + (1.92 if v.style == "lockers" else 1.36)               # as on the road, the board folded


FLOORS = {"road_works": floors}
MODULES = (
    Body("road_works", "Road works, with an arrow board", make, weight=2, length=(3.6, 6.6, .05, 5.2), high=high, width=lambda v: 2.50, usual={"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}, gives=("open", "works"), least=lambda v: 3.0,
         fields=(Field("style", "Behind the cab", (Option("lockers", "Cabinet", 6), Option("board", "Headboard", 4))), Field("carries", "Load", (Option("cones", "Cones and signs", 7), Option("empty", "Empty", 3))),
                 Field("board", "Arrow board", (Option("folded", "Folded down", 8), Option("left", "Up, pointing left", 0), Option("right", "Up, pointing right", 0), Option("none", "None", 2))), Field("doors", "Cabinet", (Option("shut", "Shut", 9), Option("open", "Open", 0)))),
         mass=lambda v: 1.0 + .26 * v.bed, asks=("bed",)),
    Thing("crash_cushion", "Crash cushion", cushion, weight=1, where="rear", slots=("low", "floor"), asks=("frame_z",), room=lambda v: 3.86 if v.pose == "down" else 1.50, mass=.9, gives=("works",),
          needs=(("works", "A crash cushion belongs on a truck for road works"),), fields=(Field("pose", "Stands", (Option("up", "Folded up", 9), Option("down", "Down, at work", 0))),)),
)
