"""Curtain sides (task 0884e): cloth in straps, smooth or old; a cloth roof that stays, slides or lifts; drop boards; what stands inside. x = 0 the bed's front edge, z = 0 the bed."""
from __future__ import annotations

import numpy as np

from ..trailer_chassis._kit import Bench, Door
from ..trailer_frame import Body
from . import _closed as C

LIFTS = .50                              # metres a roof lifts for loading (Krone Mega Liner: 500)
BOARDS = .80                             # height of the drop boards (600 – 800)
POSES = {**C.OPEN, "roof_up": {"up": {"roof_up": 1.0}}, "drop": {"right": {"boards_r": 1.0}, "both": {"boards_l": 1.0, "boards_r": 1.0}}}
AWAY = {"closed": (False, False), "right": (False, True), "left": (True, False), "both": (True, True)}


def _boards(s, v, a, b, y):
    """Fields of aluminium planks between posts, each on hinges along the floor; one part a side."""
    n = max(2, round((b - a) / 3.2))
    at = np.linspace(a, b, n + 1)
    for k, node in ((1, "boards_l"), (-1, "boards_r")):
        ys = lambda p, q: (min(k * p, k * q), max(k * p, k * q))       # noqa: E731, B023
        for d0, d1 in zip(at[:-1], at[1:]):
            rows = 4 if s.near else 1
            h = (BOARDS - .02) / rows
            for r in range(rows):
                s.box("DROP BOARD", "alu", (d0 + .055, d1 - .055), ys(y - .030, y - .004), (.020 + r * h + .002, .020 + (r + 1) * h - .002), .005, node=node)
            for q in (d0 + .050, d1 - .085):
                s.box("BOARD END", "alu", (q, q + .035), ys(y - .032, y), (.018, BOARDS), .004, node=node)
            for q in np.linspace(d0 + .4, d1 - .4, 3):
                s.box("BOARD HINGE", "galv", (q - .05, q + .05), ys(y - .006, y + .010), (-.010, .13), .004, node=node)
            for q in (d0 + .14, d1 - .14):
                s.box("BOARD LATCH", "galv", (q - .045, q + .045), ys(y - .006, y + .008), (BOARDS - .15, BOARDS - .04), .004, node=node)
        s.m.doors[node] = Door((0.0, k * (y + .006), -.004), "x", -178.0 * k)
    for q in at:
        s.box("BOARD POST", "alu", (q - .046, q + .046), (y - .055, y), (-.13, BOARDS + .02), .008, both=True)


def make(v):
    s = Bench(v, zone=1)
    L, H, w = v.long, v.height, v.wide
    y, boards, up = w / 2, v.boards == "yes", v.roof == "lift"
    on = "roof_up" if up else "body"
    away = AWAY[v.curtains]
    # front wall: a smooth or a ribbed sheet between two corner posts, plywood inside
    s.box("BOX FRONT", "body", (.008, .040), (-y + .06, y - .06), (-.12, H - .10), .003)
    s.box("BOX LINING", "plywood", (.040, .055), (-y + .10, y - .10), (.0, min(1.6, H - .2)), 0, 0)
    if v.cloth == "old" and s.near:
        for q in np.linspace(-y + .35, y - .35, 4):
            s.box("FRONT RIB", "body", (-.016, .010), (q - .040, q + .040), (.02, H - .16), .008)
    s.box("CORNER POST", "alu", (0, .12), (y - .10, y), (-.13, H - .012), .035, v.pick(4, 3, 1), both=True)
    s.box("FRONT SILL", "alu", (.001, .06), (-y + .10, y - .10), (-.13, .03), .008)
    running = v.full and v.roof == "slide" and not boards and v.cloth == "straps"
    if running:
        from . import _sliding
        _sliding.running_gear(s)
    else:
        # the roof: rails with the curtain's track, bows, cloth
        s.box("CANT RAIL", "alu", (.02, L - .102), (y - .075, y - .002), (H - .135, H - .002), .022, v.pick(4, 2, 1), both=True, node=on)
        s.box("CANT RAIL", "alu", (.002, .10), (-y + .03, y - .03), (H - .125, H - .001), .022, v.pick(4, 2, 1), node=on)
        if s.near:
            s.box("CURTAIN TRACK", "dark", (.13, L - .11), (y - .040, y - .016), (H - .1365, H - .128), 0, 0, both=True, node=on)
            s.box("RAIL LIP", "alu", (.02, L - .102), (y - .010, y + .004), (H - .150, H - .100), .004, both=True, node=on)
        C.cloth_roof(s, v, .08, L - .10, H, w - .14, v.roof != "cloth" and v._got.get("roof_open") == "open" and not up, on)
        # posts that slide along the rail, laths between them
        n = max(1, round(L / 3.6))
        for q in range(1, n + 1):
            d = L * q / (n + 1)
            s.box("SIDE POST", "galv", (d - .045, d + .045), (y - .100, y - .050), (.010, H - .13), .006, both=True)
            s.box("POST FOOT", "galv", (d - .065, d + .065), (y - .104, y - .034), (-.02, .16), .006, both=True)
            if up:
                s.box("POST TUBE", "steel", (d - .034, d + .034), (y - .092, y - .058), (H - .75, H - .12), .004, both=True, node=on)
        if up:
            s.box("POST TUBE", "steel", (.03, .09), (y - .080, y - .030), (H - .75, H - .10), .004, both=True, node=on)
            s.box("POST TUBE", "steel", (L - .085, L - .035), (y - .070, y - .025), (H - .75, H - .10), .004, both=True, node=on)
            s.m.doors["roof_up"] = Door((s.x(L / 2), 0.0, H), "slide", (0.0, 0.0, LIFTS))
        laths = [z for z in (.62, 1.18, 1.74, 2.30) if z < H - .35 and not (boards and z < BOARDS + .1)]
        for z in laths:
            s.box("LATH", "alu", (.13, L - .11), (y - .085, y - .064), (z - .055, z + .055), .004, both=True)
        if boards:
            _boards(s, v, .06, L - .055, y)
        foot = BOARDS - .05 if boards else -.115
        C.curtain(s, v, .115, L - .085, y - (.024 if not boards else .010), foot, H - .115, away, v.cloth, on)
    if v.load == "rolls":
        C.rolls(s, .12, L - .2, w, H - .22)
    elif v.load == "coils":
        a, b, deep = v.trough or (.2, L - .2, 0.0)
        n = 2 if b - a < 6.8 else 3
        C.coils(s, [a + (b - a) * (k + .5) / n for k in range(n)], -deep, .92)
    elif v.load != "none":
        C.pallets(s, .10, L - .10, w, H - .45, v.load)
    C.rear_doors(s, v, L, w, 0.0, H, mat="alu" if boards or v.cloth == "old" else "body", frame="alu", head=.135)
    C.lamps(s, v, 1.10)
    if v.cloth != "old":
        s.zone = 0
        s.tape(.2, L - .2, -.055, y + .0025, (L + .012, 1.20, -.055))
    C.buffers(s, L, w, -.14, .26)
    if running:
        _sliding.finish(s)
        motion = {} if v.split else _sliding.motion(L, *v.opening)
        return s.ready([(0, L, y, -.14, H)], (), motion)
    return C.ready(s, v, y, poses=POSES)


def _says(v):
    if v.load == "coils" and not v.trough:
        yield "Steel coils stand in an open well: this frame has none, or its lids are on", "body_load", "frame", "frame_lids"
    if v._got.get("drop", "up") != "up" and v.boards == "yes":
        need = AWAY[v.curtains]
        if not need[1] or v.drop == "both" and not need[0]:
            yield "The curtain hangs before the drop boards: it opens first", "curtains", "drop"


ROOF = C.choice("roof", "Roof", ("cloth", "Cloth, fixed", 5), ("slide", "Cloth, slides open", 2), ("lift", "Lifts for loading", 1))
MODULE = Body(
    "curtain", "Curtain sides", make, full=True, version=2, weight=6, asks=("long", "height", "wide", "trough", "opening"), width=None, high=lambda v: v.height + (LIFTS if v.roof == "lift" and v.roof_up == "up" else 0),
    height=(2.0, 3.10, .01, 2.73), dense=1.9, edge="alu", mass=lambda v: 1.9 + (.35 if v.boards == "yes" else 0), needs=C.LEVEL, usual={**C.GUARDED, "under": ("air_tanks",)},
    fields=(C.choice("boards", "Drop boards", ("no", "No", 3), ("yes", "Yes", 1)), C.choice("cloth", "Curtain", ("straps", "With straps", 5), ("clean", "Smooth, one lever at the end", 2), ("old", "Older, many straps with ratchets", 2)), ROOF,
            C.choice("load", "Inside", ("none", "Empty", 2), ("half", "Half full, pallets", 1), ("pallets", "Full, pallets", 2), ("rolls", "Paper rolls", .4), ("coils", "Steel coils", .1), group="Load")),
    states=(C.DOORS, C.choice("curtains", "Curtains", ("closed", "Closed", 6), ("right", "Right one open", 1), ("left", "Left one open", .5), ("both", "Both open", .5)),
            C.choice("roof_open", "Sliding roof", ("closed", "Closed", 6), ("open", "Slid to the front", 1)), C.choice("roof_up", "Lifting roof", ("down", "Down", 6), ("up", "Lifted", .5)),
            C.choice("drop", "Drop boards", ("up", "Up", 6), ("right", "Right ones down", 1), ("both", "All down", .5))),
    only={"roof_open": ("roof", ("slide",)), "roof_up": ("roof", ("lift",)), "drop": ("boards", ("yes",))}, poses=POSES, says=_says,
    special=lambda v: v.doors == "open" or v.roof == "lift" and v.roof_up == "up" or v.boards == "yes" and v.drop != "up",
    side=lambda v: max(C.at_doors(v), .05 if v.boards == "yes" and v.drop != "up" else 0), moving={**C.REAR_DOORS, "roof_up": "Roof that lifts", "boards_l": "Drop boards, left", "boards_r": "Drop boards, right"})
