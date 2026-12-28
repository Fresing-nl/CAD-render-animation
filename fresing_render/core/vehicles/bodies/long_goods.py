"""Steel and pipe carrier (task 0883h): a strong bed with posts in pockets, bunks of wood, a high wall behind the cab."""
import numpy as np

from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import GUARDED, HALF, Bed, bed, cargo, flat_floor, headboard, stake

TOP = .30


def posts(L):
    n = max(3, round((L - .5) / 1.25) + 1)
    return [float(d) for d in np.linspace(.42, L - .30, n)]


def make(v):
    s, L, h = Bed(v), v.length, v.post_height or 1.20
    bed(s, 0.0, L, 2 * HALF, TOP, "body" if v.look == "paint" else "chassis", "wood" if v.look == "wood" else "galv", .19, rings=False, step=.42)
    headboard(s, 2 * HALF, TOP, max(1.40, h + .10), "mesh", mat="body", post="body")
    mat = "galv" if v.look != "paint" else "body"
    at = posts(L)
    half = HALF - .14
    for d in at:
        for q in (1, -1):
            stake(s, d, q * (HALF - .014), TOP, TOP + h, mat, .09, .08)
        if s.near:                                                                     # an anchor for a chain beside every post
            s.box("CHAIN POCKET", "steel", (d + .16, d + .26), (HALF - .010, HALF + .0), (TOP - .13, TOP - .05), .004, both=True)
    for d in at:
        s.box("BUNK WOOD", "wood", (d + .12, d + .22), (-half, half), (TOP, TOP + .09), .006)
    z, a, b = TOP + .091, .16, L - .02
    top = 0
    if v.cargo == "pipes":
        G.pipes(s, a, b, half, z, h - .10, {True: .20, False: .14}[h > 1.0])
        top = z + h - .12
    elif v.cargo == "beams":
        G.beams(s, a, b, half, z, 2 if h > .9 else 1)
        top = z + .38 * (2 if h > .9 else 1)
    elif v.cargo == "bars":
        G.bundles(s, a, b, half, z)
        top = z + .36
    if top:
        G.over(s, [d + .35 for d in at[:-1]][::2], HALF, TOP, top, half * (.9 if v.cargo != "bars" else .95))
    return s.finish([(0, L, HALF, .10, TOP), (0, .08, HALF, TOP, TOP + 1.4)] + ([(a, b, half, TOP, top)] if top else []))


MODULE = Body("long_goods", "Steel and pipes", make, weight=1.5, length=(5.0, 9.6, .05, 7.6), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("wood", "Wooden floor", 3), Option("steel", "Steel floor", 1), Option("paint", "Painted", 1))), Number("post_height", "Post height", .80, 1.80, .10),
                      cargo(("pipes", "Steel pipes"), ("beams", "Steel beams"), ("bars", "Reinforcing bars"))),
              high=lambda v: TOP + max(1.40, (v.post_height or 1.20) + .10) + .02, mass=lambda v: .6 + .24 * v.bed, least=lambda v: 5.0, floor=flat_floor(TOP, 2.0))
