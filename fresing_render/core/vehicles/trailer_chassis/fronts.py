"""The front of a trailer: straight over the truck, a neck with a deck of its own, a goose neck (task 0884a, the twenty of 0836d1)."""
from __future__ import annotations

from ..trailer_frame import Front
from ._kit import SIDE, Bench, Door, bearers, deck, plate


def step(v):
    """The neck of a stepped frame: girders, bearers and a deck of its own, two cheeks down to the bed behind it."""
    s = Bench(v)
    n, t, b, p = v.neck, v.neck_z - .040, v.floor - .045, v.pin + .015
    s.girder([(-v.ahead + .04, t), (n, t)], [(-v.ahead + .04, p), (min(1.7, n - .6), p), (n, max(b, v.neck_z - .36))], .55)
    s.side_plate("NECK", s.frame, [(n - .8, t), (n, t), (n + v.slope * .75 + .10, b), (n + .75 + v.slope * .6, b), (n + .75 + v.slope * .6, b - .28), (n - .05, b - .28), (n - .8, p + .005)], (.525, .575), bevel=.004)
    bearers(s, -v.ahead + .4, n - .2, t - .010, v.wide - .15)
    deck(s, -v.ahead, n, v.neck_z, v.wide, s.frame if s.frame == "body" else "body", "alu" if v.slope else "wood")
    y = v.wide / 2
    if v.slope:
        e = v.slope
        s.side_plate("SLOPE", "body", [(n, v.neck_z), (n + e, v.floor), (n + e, v.floor - .03), (n, v.neck_z - .03)], (-y + .061, y - .061), both=False)
        s.side_plate("SLOPE SIDE", "body", [(n, v.neck_z + .008), (n + .04, v.neck_z + .008), (n + e, v.floor + .008), (n + e, v.floor - .16), (n + e - .16, v.floor - .16), (n, v.neck_z - .16)], (y - .06, y), bevel=.004)
    else:
        s.box("STEP WALL", "body", (n - .012, n + .012), (-y + .035, y - .035), (v.floor, v.neck_z - .14), .003)
    e = v.slope or .02
    far = [plate("w", "body", [(-(n - .6), p), (-(n - .6), v.neck_z), (-n, v.neck_z), (-(n + e), v.floor), (-(n + e), v.floor - .28)], SIDE, -y * .8, y * .8)]
    return s.ready([(-v.ahead, n, y, v.neck_z - .16, v.neck_z)], far)


def _goose(v, node="body"):
    """Two deep arms that lie over the truck and come down in front of a low bed."""
    s = Bench(v, "body")
    n, p, k = v.neck, v.pin + .025, v.neck - 2.60
    out = [(-v.ahead, p), (1.55 + k, p), (2.02 + k, .62), (2.02 + k, .13), (n, .13), (n, .62), (n - .08, p + .105), (2.05 + k, p + .445), (.3, p + .445), (-v.ahead + .1, p + .245)]
    for y in (.62, -.62):
        s.side_plate("NECK ARM", "body", out, (y - .15, y + .15), both=False, bevel=.012, node=node)
    for d, z0, z1 in ((-v.ahead + .20, p + .005, p + .185), (.7, p + .125, p + .405), (n - .30, .20, 1.15)):
        s.box("NECK BEAM", "body", (d - .16, d + .16), (-.62, .62), (z0, z1), .015, node=node)
    s.tube("NECK RAM", "chrome", [(.3, .0, p + .285), (1.75 + k, .0, p - .095)], .075, 16, node=node)
    s.tube("NECK RAM", "black", [(-.5, .0, p + .495), (.55, .0, p + .225)], .105, 16, node=node)
    s.box("NECK DECK", "alu", (-v.ahead + .15, 1.9 + k), (-.46, .46), (p + .445, p + .465), .002, 0, node=node)
    s.box("HYDRAULIC BOX", "black", (.35, 1.45), (-1.18, -.80), (p + .045, p + .525), .03, 2, node=node)
    s.box("TOOL BOX", "black", (.35, 1.45), (.80, 1.18), (p + .045, p + .445), .03, 2, node=node)
    s.box("NECK STEP", "body", (2.02 + k, n), (.77, 1.25), (.40, .50), .008, both=True, node=node)
    return s, [plate("w", "body", [(-d, z) for d, z in out], SIDE, -.77, .77)]


def goose(v):
    s, far = _goose(v)
    return s.ready((), far)


def goose_off(v):
    """The same, and it comes off: two hooks over a shaft on the bed, two short legs under the arms (node "neck", slides away to the front)."""
    s, far = _goose(v, "neck")
    n = v.neck
    s.m.doors["neck"] = Door((-n, 0.0, .60), "slide", (4.0, 0.0, 0.0))
    for y in (.62, -.62):
        s.side_plate("NECK HOOK", "steel", [(n - .14, .66), (n + .10, .66), (n + .12, .58), (n + .06, .50), (n + .02, .56), (n - .14, .54)], (y - .17, y - .155) if y < 0 else (y + .155, y + .17), both=False, node="neck")
    s.tube("HOOK SHAFT", "steel", [(n + .045, -.80, .54), (n + .045, .80, .54)], .035, 12)
    s.box("SHAFT HOLDER", "body", (n + .02, n + .08), (.80, .86), (.38, .60), .006, both=True)
    s.tube("NECK STAND", "chassis", [(1.75, .62, p_low(v)), (1.75, .62, .55)], .045, 10, both=True, node="neck")
    return s.ready((), far)


def p_low(v):
    return v.pin - .10


def heavy(v):
    """The neck of heavy modules: over the truck and down to the first module, with the power pack on it."""
    s = Bench(v, "body")
    n, a, deck_z = v.neck, v.ahead, v.bogie_z
    k = n - 3.35                                                       # longer than usual: that much more room for the truck's rear end
    out = [(-a, 1.18), (1.75 + k, 1.18), (2.35 + k, .82), (2.55 + k, .60), (n, .60), (n, deck_z), (n - .40, 1.62), (n - .80, 1.78), (.2, 1.78), (-a, 1.50)]
    for y in (.56, -.56):
        s.side_plate("NECK ARM", "body", out, (y - .16, y + .16), both=False, bevel=.014)
    for d, z0, z1 in ((-a + .18, 1.18, 1.46), (.9, 1.45, 1.74), (2.2 + k, 1.35, 1.72), (n - .12, .62, 1.12)):
        s.box("NECK BEAM", "body", (d - .12, d + .12), (-.5, .5), (z0, z1), .015)
    for y in (.22, -.22):
        s.tube("NECK RAM", "black", [(1.05, y, 1.60), (2.0, y, 1.36)], .10, 16)
        s.tube("NECK RAM", "chrome", [(2.0, y, 1.36), (n - .40, y, 1.10)], .07, 16)
    s.box("POWER PACK", "black", (-.55, .55), (-.40, .40), (1.50, 2.12), .04, 2)
    s.box("POWER PACK GRILLE", "dark", (-.40, .40), (.395, .407), (1.62, 2.0), .004, both=True)
    return s.ready([(-.55, .55, .40, 1.78, 2.12)], [plate("w", "body", [(-d, z) for d, z in out], SIDE, -.72, .72)])


def platform(v):
    """The front of a pole trailer: a short deck over the truck, a box below it that the beam comes out of."""
    s = Bench(v, "body")
    n, z, p = v.neck, v.neck_z, v.pin + .015
    s.girder([(-v.ahead + .04, z - .04), (n, z - .04)], [(-v.ahead + .04, p), (n - 1.0, p), (n, z - .38)], .55)
    bearers(s, -v.ahead + .25, n - .2, z - .05, v.wide - .15)
    deck(s, -v.ahead, n, z, v.wide, floor="alu")
    s.side_plate("NECK", "body", [(n - 1.4, p + .005), (n - .8, p + .005), (n - .25, .98), (n + .6, .98), (n + .6, .52), (n - .25, .52)], (-.26, .26), both=False, bevel=.008)
    return s.ready([(-v.ahead, n, v.wide / 2, z - .16, z), (n - .5, n + .6, .26, .52, .98)])


MODULES = (
    Front("straight", "Straight, over the truck", None, weight=9, clear=lambda q: 3.4),
    Front("level", "Straight, behind a drawbar", None, weight=2, couples=("drawbar", "bar", "ball"), stands=()),
    Front("step", "A neck with a deck of its own", step, weight=2, asks=("ahead", "neck", "neck_z", "floor", "pin", "wide", "paint", "slope"), length=(2.30, 4.50, .01, 2.62), deck=(1.25, 1.60, 1.36),
          clear=lambda q: q.neck - .10, legs_to=.33, close=False),
    Front("goose", "Goose neck", goose, weight=1, asks=("ahead", "neck", "pin", "paint"), length=(2.50, 3.60, .01, 2.60), clear=lambda q: q.neck - .60, stands=("ram",), legs_to=.92, high=lambda q: q.pin + .59, gives=("goose",), close=False),
    Front("goose_off", "Goose neck that comes off", goose_off, weight=.6, asks=("ahead", "neck", "pin", "paint"), length=(2.50, 3.60, .01, 2.60), clear=lambda q: q.neck - .60, stands=("ram",), legs_to=.92, high=lambda q: q.pin + .59,
          gives=("goose", "neck_off"), close=False),
    Front("heavy", "Neck with power pack, for heavy modules", heavy, weight=.3, asks=("ahead", "neck", "bogie_z", "paint"), length=(3.35, 4.20, .01, 3.35), clear=lambda q: q.neck - 1.60, stands=("prop",), legs_to=.30, high=lambda q: 2.13,
          gives=("goose",), close=False),
    Front("platform", "Short deck with a beam under it", platform, weight=.3, asks=("ahead", "neck", "neck_z", "pin", "wide", "paint"), length=(2.30, 3.40, .01, 2.60), deck=(1.30, 1.55, 1.36),
          clear=lambda q: q.neck - .75, legs_to=.33, close=False),
)
