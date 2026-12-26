"""How the doors of a bus go (task 0888f; sizes and times: REF-buses.md, part 3). ``doors.py`` draws the leaves, here is what they hang on.

``leaves(kind, two, x0, m, x1)`` -> the leaves to draw: [(node, front end, rear end)]; a folding one is two halves. ``hang(b, kind, node, a, c, z0, z1,
two)`` gives a drawn leaf its hinges, and draws what carries it: the arm it swings out on, the hanger it slides along. The nodes: ``leaf_a``, ``leaf_b``
the leaves; ``fold_`` the outer half of a folding one; ``arm_`` what a leaf that swings out hangs on; ``hang_`` what carries one that slides.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import Door as Hinge
from ._kit import flat, rbox

SECONDS = {"swing_in": 2.5, "folding": 2.0, "swing_out": 4.0, "plug": 3.0}       # from shut to open
OUT = .11                               # metres an open leaf lies outside the side
PILLAR = (.09, .17)                     # the arm's pillar: metres from the leaf's edge into the opening, metres behind the face


def leaves(kind, two, x0, m, x1) -> list:
    got = [("leaf_a", x0, m), ("leaf_b", m, x1)] if two else [("leaf_a", x0, x1)]
    if kind != "folding":
        return got
    out = []
    for node, a, c in got:
        h = (a + c) / 2
        out += [(node, a, h), ("fold" + node[4:], h, c)] if node == "leaf_a" else [(node, h, c), ("fold" + node[4:], a, h)]
    return out


def hang(b, kind, node, a, c, z0, z1, two) -> None:
    v, y = b.v, b.v.half
    side = node[-2:]
    way = 1 if side == "_a" else -1                                   # the end it hangs on: 1 = the front one
    edge = a if way > 0 else c
    if node.startswith("fold"):                                       # the outer half folds back against the first, face to face
        b.doors[node] = Hinge((edge, y - .008, z0), "z", -156.0 * way, "leaf" + side)
    elif kind in ("swing_in", "folding"):                             # turns with a pillar inside the bus, behind its edge
        b.doors[node] = Hinge((edge - way * .035, y - .105, z0), "z", (85.0 if kind == "swing_in" else 80.0) * way, "")
    else:
        if not two:                                                   # one leaf goes back: before it hangs the mirror
            way, edge = -1, c
        far = a - c - .02
        if kind == "plug":                                            # out, then along the side
            b.doors["hang" + side] = Hinge((edge, y, z0), "slide", (0.0, OUT, 0.0), "", (0.0, .28))
            b.doors[node] = Hinge((edge, y, z0), "slide", (way * far, 0.0, 0.0), "hang" + side, (.18, 1.0))
            x = edge - way * .07
            for z in (z0 + .16, z1 - .05) if b.near else (z1 - .05,):
                b.add(rbox("DOOR HANGER", "black", (.07, .13, .035), (x, y - .115, z), .006 if b.near else 0, 1 if b.near else 0, node="hang" + side))
                if b.near:
                    b.add(rbox("DOOR RAIL", "alu", (a - c - .08, .014, .026), ((a + c) / 2, y - .056, z), .003, 1, node=node))
        else:
            swing_out(b, node, edge, way, far, z0, z1)


def swing_out(b, node, edge, way, far, z0, z1, attach=.05) -> None:
    """The leaf ``node`` on an arm that turns about a pillar at ``edge``; the leaf turns back on it, so it stays along the side. It goes
    ``far`` metres along (``way`` 1 = forward) and ``OUT`` metres out: out first, round the edge, then along."""
    v, y, side = b.v, b.v.half, node[-2:]
    px, py, h = edge - way * PILLAR[0], y - PILLAR[1], PILLAR[1] - attach
    u = (far + ((h + OUT) ** 2 - h * h) / far) / 2                    # as long shut as open: the leaf's hinge lies u metres into the opening
    turn = math.degrees(math.atan2(h, -u) - math.atan2(h + OUT, far - u)) * way
    b.doors["arm" + side] = Hinge((px, py, z0), "z", -turn, "")
    b.doors[node] = Hinge((px - way * u, py + h, z0), "z", turn, "arm" + side)
    q = math.radians(turn)
    bow = [(0.0, 0.0), (.02, .10), (.05, .18), (.10, h + OUT), (far - u, h + OUT)]        # open: out of the opening, round its edge, along the side
    shut = [(px + way * (x * math.cos(q * way) - t * math.sin(q * way)), py + x * math.sin(q * way) + t * math.cos(q * way)) for x, t in bow]
    if not b.near:                                                    # far away: a strip, so that there is something to hang on
        (p, q), z = (shut[0], shut[-1]), (z0 + z1) / 2
        b.add(flat("DOOR ARM", "black", [(*p, z), (*q, z), (*q, z + .04), (*p, z + .04)], "arm" + side))
        return
    b.rail("DOOR PILLAR", "alu", [(px, py, z0 + .04), (px, py, z1 - .02)], .017, 10)
    b.out[-1].node = "arm" + side
    for z in (z0 + .30, z1 - .14):
        b.rail("DOOR ARM", "black", [(*p, z) for p in shut], .013, 6)
        b.out[-1].node = "arm" + side
        b.add(rbox("DOOR ARM FOOT", "black", (.09, .03, .06), (px - way * u, y - .052, z), .004, 1, node=node))


def turned(points, pivot, deg):
    """Points (n, 2) turned about ``pivot``: for tests."""
    q, p = math.radians(deg), np.asarray(points, float) - pivot
    return p @ np.array([[math.cos(q), math.sin(q)], [-math.sin(q), math.cos(q)]]) + pivot
