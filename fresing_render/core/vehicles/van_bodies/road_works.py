"""Road works (task 0887e): a drop side bed with cones and signs, and an arrow board of lamps that stands up behind it."""
from __future__ import annotations

import math

import numpy as np

from ..bodies import drop_side as D
from ..bodies._open import flat_floor, ram, revolve
from ..kit import TOP as LYING, Door, circle, plate
from ..modular import Values
from ..truck_frame import Field, Option
from . import flat
from ._kit import SIDES, WIDE, body, one

TOP = D.TOP
BOARD = (1.80, 2.30)                         # the board: wide, tall
HINGE = TOP + .98                            # it lies on the front wall and a frame at the rear


def side(v):
    return v.side_height or .40


def arrow():
    """Where the lamps of an arrow to the lower left stand: (y, z), the board's middle = 0. + y is the vehicle's left."""
    q = [(.55 - .22 * k, .55 - .22 * k) for k in range(6)]                 # the shaft, from the upper left …
    tip = q[-1]
    return q + [(tip[0], tip[1] + .24 * k) for k in (1, 2)] + [(tip[0] + .24 * k, tip[1]) for k in (1, 2)]


def board(s, L, up, way):
    """The board lying over the load, or up. Drawn lying, its face to the sky: it turns up about its rear edge."""
    n0, zone, s.zone = s.count, s.zone, 2
    w, t = BOARD
    e, z = L - .10, HINGE + .05                                           # its hinge
    s.box("ARROW BOARD", "plate_white", (e - t, e - .04), (-w / 2, w / 2), (z, z + .030), .006)
    s.box("BOARD EDGE", "alu", (e - t - .012, e - .028), (w / 2 - .006, w / 2 + .012), (z - .012, z + .036), .004, both=True)
    for d in (e - t, e - .04):
        s.box("BOARD EDGE", "alu", (d - .012, d + .012), (-w / 2, w / 2), (z - .012, z + .036), .004)
    f = z + .0305
    n = 9
    for k in range(n) if s.near else (0, 4, 8):                            # red and white bars down both edges
        d = e - t + .04 + (t - .12) * k / n
        s.box("BOARD BAR", "lens_red", (d, d + (t - .12) / n * .5), (w / 2 - .20, w / 2 - .015), (f, f + .002), 0, both=True)
    ring = [(x, y) for x, y in circle(0, 0, .46, s.v.pick(56, 28, 10))]
    c = e - .60                                                           # the blue disc, low on the board when it is up
    s.add(plate("KEEP SIDE DISC", "disc_blue", [(s.x(c) + x, y) for x, y in ring], LYING, f + .001, f + .006))
    k = -1 if way == "right" else 1
    a = np.array([(-.055, -.30), (.055, -.30), (.055, .08), (.18, .08), (0, .33), (-.18, .08), (-.055, .08)])
    r = math.radians(45)                                                 # white arrow, down to the side one passes
    a = a @ np.array([[math.cos(r), math.sin(r)], [-math.sin(r), math.cos(r)]])
    s.add(plate("KEEP SIDE ARROW", "plate_white", [(s.x(c) + p, k * q) for p, q in a], LYING, f + .0055, f + .009))
    for j, (y, h) in enumerate(arrow()):                                  # the arrow of lamps above it
        d = e - 1.66 - h * .76
        at = (s.x(d), -k * y, f)
        s.add(revolve("ARROW LAMP RING", "black", [(0, 0), (.075, 0), (.075, .022), (.062, .026), (.062, .012), (0, .012)], s.v.pick(24, 12, 5), "z").moved(t=at))
        s.lamp("ARROW LAMP", f"beacon_arrow_{j + 1}", "beacon", (.085, .085, .012), (d, at[1], f + .018), (-1, 0, 0), .004, "lens_amber")
    s.lamp("BOARD BEACON", "beacon_board.L", "beacon", (.09, .16, .16), (e - t - .05, w / 2 - .12, z + .06), (1, 0, 0), .03, "lens_amber", both=True)
    if s.near:
            s.box("BOARD BACK", "alu", (e - t + .06, e), (.45 - .03, .45 + .03), (z - .050, z - .001), .004, both=True)
    for p in s.m.parts[n0:]:
        p.node = "board"
    s.zone = zone
    s.m.doors["board"] = Door((s.x(e), 0, z - .02), "y", 92.0)
    s.pin("BOARD SHAFT", e, (-.62, .62), z - .02, .022)
    for d in (e, .30):                                                    # the frames it lies on
        s.box("BOARD FRAME", "body", (d - .03, d + .03), (.56, .62), (TOP + .004, z - .035), .006, both=True)
        s.box("BOARD FRAME", "body", (d - .03, d + .03), (-.56, .56), (z - .11, z - .055), .006)
    a, foot = math.radians(92.0), (e - .10, TOP + .35)
    head = (e - .55, z - .03) if not up else (e - .55 * math.cos(a), z - .02 + .55 * math.sin(a))
    long = math.hypot(foot[0] - head[0], foot[1] - head[1])
    ram(s, foot, head, .028, 1, min(.85, .42 / long))


def cones(s, d, y, z, n):
    """A stack of traffic cones."""
    m = s.v.pick(24, 12, 5)
    for k in range(n if s.near else 1):
        q = z + .055 * k
        s.box("CONE FOOT", "rubber", (d - .19, d + .19), (y - .19, y + .19), (q, q + .028), .010)
        if k == n - 1 or not s.near:
            q = q if s.near else z + .055 * (n - 1)
            s.add(revolve("CONE", "cone", [(0, .75), (.028, .745), (.052, .60)], m, "z").moved(t=(s.x(d), y, q)), revolve("CONE BAND", "plate_white", [(.052, .60), (.085, .40)], m, "z").moved(t=(s.x(d), y, q)),
                  revolve("CONE", "cone", [(.085, .40), (.145, .028)], m, "z").moved(t=(s.x(d), y, q)))
        else:
            s.add(revolve("CONE", "cone", [(.137, .076), (.145, .028)], m, "z").moved(t=(s.x(d), y, q)))


def make(v):
    want = flat.of(Values(v._module, {**v._got, "look": "alu", "stakes": "low", "sides": "closed", "cargo": "empty"}, v.level, v.split))
    return D.make(want, flat.wide(v), lambda s: on_it(s, v))


def on_it(s, v):
    L = v.length
    board(s, L, v.board == "up", v.way)
    if v.cargo == "cones":
        w = flat.wide(v) / 2 - .06
        for j, y in enumerate((w - .24, 0.0, -w + .24)):
            for i in range(max(1, int((L - 1.1) / .42))):
                cones(s, .75 + .42 * i, y, TOP + .003, (3, 2, 4)[(i + j) % 3])
    return [((L - .16, L - .06, BOARD[0] / 2, HINGE, HINGE + BOARD[1]) if v.board == "up" else (L - BOARD[1] - .1, L - .1, BOARD[0] / 2, HINGE + .03, HINGE + .12))], {"board": 1.0 if v.board == "up" else 0.0}


MODULE = body("road_works", "Road works with arrow board", make, weight=1.2, length=(2.6, 4.6, .05, 3.5), gives=("floor", "open", "beacon"),
              fields=(one("board", "Arrow board", ("down", "Lying", 1), ("up", "Up", 0)), one("way", "Pass it on its", ("left", "Left", 1), ("right", "Right", 1)), SIDES, WIDE, Field("cargo", "On it", (Option("cones", "Cones", 3), Option("empty", "Empty", 1)))),
              high=lambda v: HINGE + (.22 if v.board == "down" else BOARD[1] + .16), width=flat.wide, mass=lambda v: .28 + .07 * v.bed, least=lambda v: .4, standing=lambda v: v.board == "up", reach=lambda v: .06, floor=lambda v: flat_floor(TOP, .4, flat.wide(v) / 2)(v))
