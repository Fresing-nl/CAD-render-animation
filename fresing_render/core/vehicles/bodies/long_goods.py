"""Steel and pipe carrier (task 0883h): a strong bed with posts in pockets, bunks of wood, a high wall behind the cab."""
import numpy as np

from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import FILL, GUARDED, HALF, MORE, Bed, bed, cargo, flat_floor, full, headboard, stake

TOP = .30


BEHIND = .90                                # a load may stand out so far


def posts(L, n=None):
    n = int(n) if n else max(3, round((L - .5) / 1.25) + 1)
    return [float(d) for d in np.linspace(.42, L - .30, n)]


def lies(v):
    """The load from where to where, its height above its bunks."""
    h = (v.post_height or 1.20) * full(v)
    return .16, v.length - .02 if v.load_long is None else .16 + v.load_long, h


def make(v):
    s, L, h = Bed(v), v.length, v.post_height or 1.20
    bed(s, 0.0, L, 2 * HALF, TOP, "body" if v.look == "paint" else "chassis", "wood" if v.look == "wood" else "galv", .19, rings=False, step=.42)
    headboard(s, 2 * HALF, TOP, v.head_height or max(1.40, h + .10), "mesh", mat="body", post="body")
    mat = "galv" if v.look != "paint" else "body"
    at = posts(L, v.post_pairs)
    half = HALF - .14
    for d in at:
        for q in (1, -1):
            stake(s, d, q * (HALF - .014), TOP, TOP + h, mat, .09, .08)
        if s.near:                                                                     # an anchor for a chain beside every post
            s.box("CHAIN POCKET", "steel", (d + .16, d + .26), (HALF - .010, HALF + .0), (TOP - .13, TOP - .05), .004, both=True)
    bunks = v.bunks == "yes"
    for d in at if bunks else ():
        s.box("BUNK WOOD", "wood", (d + .12, d + .22), (-half, half), (TOP, TOP + .09), .006)
    z, (a, b, h) = TOP + (.091 if bunks else .002), lies(v)
    top = 0
    if v.cargo == "pipes":
        r = v.load_thick / 200 if v.load_thick else {True: .20, False: .14}[(v.post_height or 1.20) > 1.0]
        G.pipes(s, a, b, half, z, max(h - .10, 2 * r + .001), r)
        top = z + max(h - .12, 2 * r)
    elif v.cargo == "beams":
        size, h = (v.load_thick or 30) / 100, h + 1e-6
        k = max(1, int((h - .02) / (size + .08))) if v.load_thick or v.fill else 2 if h > .9 else 1
        G.beams(s, a, b, half, z, k, size, size)
        top = z + (size + .08) * k
    elif v.cargo == "bars":
        G.bundles(s, a, b, half, z)
        top = z + .36
    if top:
        G.over(s, [d + .35 for d in at[:-1] if d + .5 < b][::2 if len(at) > 3 else 1], HALF, TOP, top, half * (.9 if v.cargo != "bars" else .95))
    return s.finish([(0, L, HALF, .10, TOP), (0, .08, HALF, TOP, TOP + 1.4)] + ([(a, b, half, TOP, top)] if top else []))


def _front(v):
    return v.head_height or max(1.40, (v.post_height or 1.20) + .10)


def _tall(v):
    """How high the load reaches above the floor."""
    if v.cargo == "empty":
        return 0
    size = (v.load_thick or 30) / 100
    return .10 + max(lies(v)[2], size + .08 if v.cargo == "beams" else size if v.load_thick else .40)


def check(v, lay):
    if v.cargo != "empty" and v.load_long and lies(v)[1] - v.length > BEHIND + .01:
        yield f"A load of {v.load_long:g} m stands out more than {BEHIND:.2f} m behind this body", ("body_load_long", "body_length")
    if v.cargo == "bars" and v.load_thick:
        yield "Reinforcing bars lie in bundles: they have a thickness of their own", ("body_load_thick", "body_cargo")


MODULE = Body("long_goods", "Steel and pipes", make, weight=1.5, length=(5.0, 9.6, .05, 7.6), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("wood", "Wooden floor", 3), Option("steel", "Steel floor", 1), Option("paint", "Painted", 1))), Number("post_height", "Post height", .80, 1.80, .10),
                      cargo(("pipes", "Steel pipes"), ("beams", "Steel beams"), ("bars", "Reinforcing bars")),
                      Number("load_long", "Length of the load", 2.0, 10.0, .5), Number("load_thick", "Thickness of each piece", 10, 60, 5, "cm"), FILL,
                      Number("post_pairs", "Pairs of posts", 2, 9, 1, "", group=MORE), Field("bunks", "Wood under the load", (Option("yes", "Yes", 1), Option("none", "None", 0)), group=MORE),
                      Number("head_height", "Front wall's height", .60, 2.20, .05, group=MORE)),
              reach=lambda v: max(0.0, lies(v)[1] - v.length) if v.cargo != "empty" else 0.0, grows=lambda v: v.load_long + .16 - BEHIND if v.load_long and v.cargo != "empty" else 0.0, check=check,
              says=lambda v: {"fill": 100, "load_thick": 30 if v.cargo == "beams" else 40 if (v.post_height or 1.2) > 1 else 28, "post_pairs": len(posts(v.bed)), "head_height": _front(v), "load_long": max(2.0, v.bed - .2)},
              high=lambda v: TOP + max(_front(v), (v.post_height or 1.20), _tall(v)) + .02, mass=lambda v: .6 + .24 * v.bed, least=lambda v: 5.0, floor=flat_floor(TOP, 2.0))
