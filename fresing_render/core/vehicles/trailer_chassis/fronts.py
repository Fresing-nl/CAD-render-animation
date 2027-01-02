"""The front of a trailer: straight over the truck, a neck with a deck of its own, a goose neck (task 0884a, the twenty of 0836d1)."""
from __future__ import annotations

from ..trailer_frame import Front
from . import _under as U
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
    if s.near:                                                        # members where nothing hangs, the air and the cables down to the bed
        U.member(s, .95, .55, p + .02, t - .115, s.frame)
        U.lines(s, [(-v.ahead + .30, .49, p + .13), (min(1.7, n - .6), .49, p + .13), (n - .25, .49, (p + b) / 2 + .02), (n + v.slope * .75 + .30, .49, b - .13)])
        for q, z in ((n - .80, t - .02), (n - .05, b - .278)):
            U.weld(s, "WELD", s.frame, [(q, z), (q + .55, z)], .575, 1, -1 if z > b else 1) if s.close else None
        if s.close:
            U.hose(s, "OIL HOSE", "black", [(-v.ahead + .30, -.49, p + .10), (min(1.7, n - .6), -.49, p + .10), (n - .25, -.49, (p + b) / 2), (n + v.slope * .75 + .30, -.49, b - .15)], .010)
    if v.slope:
        e = v.slope
        s.side_plate("SLOPE", "body", [(n, v.neck_z), (n + e, v.floor), (n + e, v.floor - .03), (n, v.neck_z - .03)], (-y + .061, y - .061), both=False)
        s.side_plate("SLOPE SIDE", "body", [(n, v.neck_z + .008), (n + .04, v.neck_z + .008), (n + e, v.floor + .008), (n + e, v.floor - .16), (n + e - .16, v.floor - .16), (n, v.neck_z - .16)], (y - .06, y), bevel=.004)
    else:
        s.box("STEP WALL", "body", (n - .012, n + .012), (-y + .035, y - .035), (v.floor, v.neck_z - .14), .003)
    e = v.slope or .02
    far = [plate("w", "body", [(-(n - .6), p), (-(n - .6), v.neck_z), (-n, v.neck_z), (-(n + e), v.floor), (-(n + e), v.floor - .28)], SIDE, -y * .8, y * .8)]
    return s.ready([(-v.ahead, n, y, v.neck_z - .16, v.neck_z)], far)


def _goose_more(s, v, out, node):
    """What is on the arms of a goose neck: ears and pins of the ram, lids with bolts, hoses along the arm, a sheet of tread plate, steps."""
    c, n, p, k = s.close, v.neck, v.pin + .025, v.neck - 2.60
    turned, X = U.S.turned, U.X
    for d, z, m in ((-.5, p + .495, s.frame), (1.75 + k, p - .095, s.frame)):
        s.add(turned("NECK PIN", "steel", [(0, 0), (.045, 0), (.045, .32), (0, .32)], X(d, -.16, z), X(d, 9, z), 18 if c else 8, node=node))
        for q in (-.135, .115):
            s.side_plate("NECK EAR", m, [(d - .11, z - .13), (d + .11, z - .13), (d + .08, z + .08), (d - .08, z + .08)], (q, q + .02), both=False, node=node)
    for d in (.70, 1.72 + k):                                         # the deck lies on two bars from arm to arm, the boxes on brackets
        s.box("DECK BAR", s.frame, (d - .04, d + .04), (-.48, .48), (p + .400, p + .446), .003, node=node)
    for d in (.55, 1.25):
        s.box("BOX BRACKET", s.frame, (d - .05, d + .05), (.76, .81), (p + .12, p + .20), .003, both=True, node=node)
    for y in (.77, -.77):                                             # lids over the openings in the arms
        for d in (2.02 + k + .16, n - .16):
            s.side_plate("NECK LID", s.frame, U.rounded([(d - .10, .20), (d + .10, .20), (d + .10, .37), (d - .10, .37)], .03, 3 if c else 1), sorted((y, y * 1.008)), both=False, node=node)
            if c:
                s.add(U.S.bolts("NECK BOLT", "steel", [X(d + a, y * 1.008, z) for a in (-.08, .08) for z in (.22, .35)], (0, y, 0), .018, .010, node))
    for y, z0, z1 in ((-1.18, p + .045, p + .525), (1.18, p + .045, p + .445)):         # a door on each box, its catches
        s.side_plate("BOX LID", "black", U.rounded([(.40, z0 + .05), (1.40, z0 + .05), (1.40, z1 - .05), (.40, z1 - .05)], .03, 3 if c else 1), sorted((y, y * 1.012)), both=False, node=node, bevel=.003 if c else 0)
        for d in (.62, 1.18):
            s.box("BOX CATCH", "stainless", (d - .02, d + .02), sorted((y * 1.010, y * 1.022)), (z0 + .07, z0 + .16), .003, node=node)
    if c:
        for j, q in enumerate((.42, .39, .36)):                       # oil, air and the lamps' cable on the inside of the left arm
            s.add(U.S.hose("OIL HOSE", ("black", "red_hose", "yellow_hose")[j], [X(1.50, q + .04, p + .40), X(2.0 + k, q + .02, p + .30 - .02 * j), X(2.12 + k, q, .55 - .02 * j), X(n - .05, q, .33 - .02 * j)], .011 if not j else .0065, node=node))
        s.add(U.S.tread("TREAD", "alu", -1.85 - k, -.68, -.44, .44, p + .465, .09, node))


def _goose(v, node="body"):
    """Two deep arms that lie over the truck and come down in front of a low bed."""
    s = Bench(v)
    n, p, k = v.neck, v.pin + .025, v.neck - 2.60
    out = [(-v.ahead, p), (1.55 + k, p), (2.02 + k, .62), (2.02 + k, .13), (n, .13), (n, .62), (n - .08, p + .105), (2.05 + k, p + .445), (.3, p + .445), (-v.ahead + .1, p + .245)]
    if v.full:
        out = [(min(d, n - .075), z) for d, z in out]
    for y in (.62, -.62):
        s.side_plate("NECK ARM", s.frame, out, (y - .15, y + .15), both=False, bevel=.012, node=node)
    if v.full:
        for d in (-v.ahead + .45, .70, n - .83):
            s.box("NECK BEAM", s.frame, (d - .08, d + .08), (-.50, .50), (p + .23, p + .445), .008, node=node)
        s.box("NECK DECK", "alu", (.64, n - .65), (-.46, .46), (p + .445, p + .465), .002, node=node)
        for d in (.55, 1.25):
            s.box("BOX BRACKET", "galv", (d - .04, d + .04), (.76, .86), (p + .10, p + .21), .004, both=True, node=node)
        return s, []
    for d, z0, z1 in ((-v.ahead + .53, p + .005, p + .185), (.7, p + .125, p + .405), (n - .30, .20, 1.15)):
        s.box("NECK BEAM", s.frame, (d - .16, d + .16), (-.62, .62), (z0, z1), .015, node=node)
    s.tube("NECK RAM", "chrome", [(.3, .0, p + .285), (1.75 + k, .0, p - .095)], .075, 16, node=node)
    s.tube("NECK RAM", "black", [(-.5, .0, p + .495), (.55, .0, p + .225)], .105, 16, node=node)
    s.box("NECK DECK", "alu", (.64 if s.near else -v.ahead + .15, 1.9 + k), (-.46, .46), (p + .445, p + .465), .002, 0, node=node)
    if s.near:
        _goose_more(s, v, out, node)
    s.box("HYDRAULIC BOX", "black", (.35, 1.45), (-1.18, -.80), (p + .045, p + .525), .03, 2, node=node)
    s.box("TOOL BOX", "black", (.35, 1.45), (.80, 1.18), (p + .045, p + .445), .03, 2, node=node)
    s.box("NECK STEP", s.frame, (2.02 + k, n), (.77, 1.25), (.40, .50), .008, both=True, node=node)
    return s, [plate("w", s.frame, [(-d, z) for d, z in out], SIDE, -.77, .77)]


def goose(v):
    s, far = _goose(v)
    return s.ready((), far)


def goose_off(v):
    """The same, and it comes off: two hooks over a shaft on the bed, two short legs under the arms (node "neck", slides away to the front)."""
    s, far = _goose(v, "neck")
    if v.full:
        from . import _detachable
        return _detachable.neck(v, s)
    n = v.neck
    s.m.doors["neck"] = Door((-n, 0.0, .60), "slide", (4.0, 0.0, 0.0))
    for y in (.62, -.62):
        s.side_plate("NECK HOOK", "steel", [(n - .14, .66), (n + .10, .66), (n + .12, .58), (n + .06, .50), (n + .02, .56), (n - .14, .54)], (y - .17, y - .155) if y < 0 else (y + .155, y + .17), both=False, node="neck")
    s.tube("HOOK SHAFT", "steel", [(n + .045, -.80, .54), (n + .045, .80, .54)], .035, 12)
    s.box("SHAFT HOLDER", s.frame, (n + .02, n + .08), (.80, .86), (.38, .60), .006, both=True)
    s.tube("NECK STAND", "chassis", [(1.75, .62, p_low(v)), (1.75, .62, .55)], .045, 10, both=True, node="neck")
    return s.ready((), far)


def p_low(v):
    return v.pin - .10


def _heavy_more(s, v):
    """On the neck of heavy modules: slats before the pack's cooler, doors, an exhaust, the ears of the rams, hoses to the modules, lids."""
    c, n, X, turned = s.close, v.neck, U.X, U.S.turned
    for z in range(9 if c else 4):
        q = 1.66 + z * (.036 if c else .08)
        s.box("GRILLE SLAT", "black", (-.38, .38), (.405, .416), (q, q + .014), 0, 0, both=True)
    for d in (-.14, .16):
        s.box("POWER PACK LATCH", "stainless", (d - .012, d + .012), (.405, .424), (1.545, 1.60), .003, both=True)
    s.add(turned("POWER PACK EXHAUST", "steel", [(0, 0), (.034, 0), (.034, .065), (.028, .065), (.028, .02), (0, .02)], X(-.38, .20, 2.105), X(-.38, .20, 9), 16 if c else 8),
          turned("POWER PACK CAP", "black", [(0, 0), (.045, 0), (.045, .03), (0, .036)], X(.35, -.22, 2.118), X(.35, -.22, 9), 16 if c else 8))
    for y in (.22, -.22):
        for d, z in ((1.05, 1.60), (n - .40, 1.10)):
            s.add(turned("NECK PIN", "steel", [(0, 0), (.040, 0), (.040, .27), (0, .27)], X(d, y - .135, z), X(d, 9, z), 16 if c else 8))
            for q in (y - .125, y + .105):
                s.side_plate("NECK EAR", s.frame, [(d - .10, z - .12), (d + .10, z - .12), (d + .07, z + .08), (d - .07, z + .08)], (q, q + .02), both=False)
        if c:
            U.hose(s, "OIL HOSE", "black", [(1.95, y, 1.46), (1.75, y + .02, 1.62), (1.30, y * .7, 1.70), (.60, y * .6, 1.66)], .012)
    if c:
        for y in (.72, -.72):
            U.bolts(s, "NECK BOLT", [(d, y, z) for d in (n - .30, n - .12) for z in (.72, .86, 1.0)], (0, y, 0), .030, .018)


def heavy(v):
    """The neck of heavy modules: over the truck and down to the first module, with the power pack on it."""
    s = Bench(v)
    n, a, deck_z = v.neck, v.ahead, v.bogie_z
    out = [(-a, 1.195), (n - 1.60, 1.195), (n - 1.0, .82), (n - .80, .60), (n, .60), (n, deck_z), (n - .40, 1.62), (n - .80, 1.78), (.2, 1.78), (-a, 1.50)]
    for y in (.56, -.56):
        s.side_plate("NECK ARM", s.frame, out, (y - .16, y + .16), both=False, bevel=.014)
    for d, z0, z1 in ((-a + .45, 1.195, 1.46), (.9, 1.45, 1.74), (n - 1.15, 1.35, 1.72), (n - .12, .62, 1.12)):
        s.box("NECK BEAM", s.frame, (d - .12, d + .12), (-.5, .5), (z0, z1), .015)
    for y in (.22, -.22):
        s.tube("NECK RAM", "black", [(n - 2.30, y, 1.60), (n - 1.35, y, 1.36)], .10, 16)
        s.tube("NECK RAM", "chrome", [(n - 1.35, y, 1.36), (n - .40, y, 1.10)], .07, 16)
    s.box("POWER PACK", "black", (-.55, .55), (-.40, .40), (1.50, 2.12), .04, 2)
    s.box("POWER PACK GRILLE", "dark", (-.40, .40), (.395, .407), (1.62, 2.0), .004, both=True)
    if s.near:
        _heavy_more(s, v)
    return s.ready([(-.55, .55, .40, 1.78, 2.12)], [plate("w", s.frame, [(-d, z) for d, z in out], SIDE, -.72, .72)])


def platform(v):
    """The front of a pole trailer: a short deck over the truck, a box below it that the beam comes out of."""
    s = Bench(v)
    n, z, p = v.neck, v.neck_z, v.pin + .015
    s.girder([(-v.ahead + .04, z - .04), (n, z - .04)], [(-v.ahead + .04, p), (n - 1.0, p), (n, z - .38)], .55)
    bearers(s, -v.ahead + .25, n - .2, z - .05, v.wide - .15)
    deck(s, -v.ahead, n, z, v.wide, floor="alu")
    s.side_plate("NECK", s.frame, [(n - 1.4, p + .005), (n - .8, p + .005), (n - .25, .98), (n + .6, .98), (n + .6, .52), (n - .25, .52)], (-.26, .26), both=False, bevel=.008)
    return s.ready([(-v.ahead, n, v.wide / 2, z - .16, z), (n - .5, n + .6, .26, .52, .98)])


MODULES = (
    Front("straight", "Straight, over the truck", None, weight=9, clear=lambda q: 3.4),
    Front("level", "Straight, behind a drawbar", None, weight=2, couples=("drawbar", "bar", "ball", "yard_bar"), stands=()),
    Front("step", "A neck with a deck of its own", step, weight=2, asks=("ahead", "neck", "neck_z", "floor", "pin", "wide", "paint", "slope"), length=(2.30, 4.50, .01, 2.62), deck=(1.25, 1.60, 1.36),
          clear=lambda q: q.neck - .10, legs_to=.33),
    Front("goose", "Goose neck", goose, weight=1, asks=("ahead", "neck", "pin", "paint"), length=(2.50, 3.60, .01, 2.60), clear=lambda q: q.neck - .60, stands=("ram",), legs_to=.92, high=lambda q: q.pin + .59, gives=("goose",)),
    Front("goose_off", "Goose neck that comes off", goose_off, full=True, weight=.6, asks=("deflection", "unhook", "floor", "ahead", "neck", "pin", "paint"), length=(2.50, 3.60, .01, 2.60), clear=lambda q: q.neck - .60, stands=("ram",), legs_to=.92, high=lambda q: q.pin + .59,
          gives=("goose", "neck_off")),
    Front("heavy", "Neck with power pack, for heavy modules", heavy, weight=.3, asks=("ahead", "neck", "bogie_z", "paint"), length=(3.35, 4.20, .01, 3.35), clear=lambda q: q.neck - 1.60, stands=("prop",), legs_to=.30, high=lambda q: 2.13,
          gives=("goose",)),
    Front("platform", "Short deck with a beam under it", platform, weight=.3, asks=("ahead", "neck", "neck_z", "pin", "wide", "paint"), length=(2.30, 3.40, .01, 2.60), deck=(1.30, 1.55, 1.36),
          clear=lambda q: q.neck - .75, legs_to=.33),
)
