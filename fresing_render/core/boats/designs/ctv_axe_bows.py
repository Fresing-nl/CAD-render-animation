"""Crew transfer vessel, 26 m: two deep, plumb axe bows, the house amidships on its own frame, a glass wheelhouse on top (task 0837c1)."""
from dataclasses import replace

import numpy as np

from ...vehicles.kit import rbox, tube
from ...vessel_kinds import BY_KEY
from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin, Ring
from ..model import Model
from ..spec import Design, Size

Y0, DECK, BOW, STERN = 3.86, 2.45, 12.95, -12.9
HULL = (
    H.Line(((STERN, .0, -.55), (-8, .0, -.95), (0, .0, -1.28), (7, .0, -1.55), (11.2, .0, -1.78), (12.6, .0, -1.72)), .13, 6),
    H.Line(((STERN, 1.02, -.20), (-6, 1.10, -.22), (0, 1.06, -.2), (6, .72, -.1), (10.4, .27, .05), (12.9, .035, .2)), .02, 2),
    H.Line(((STERN, 1.14, .75), (-2, 1.16, .75), (4, 1.0, .85), (9, .60, 1.05), (12.98, .07, 1.3)), 0, 2),
    H.Line(((STERN, 1.16, DECK), (-1, 1.16, DECK), (5, 1.10, 2.62), (10, .80, 3.02), (13.0, .24, 3.30))),
)
CROSS = ((STERN, 1.05), (6.6, 1.05), (9.6, 1.75), (11.35, 1.95), (11.35, 3.10), (10, 3.0), (5, 2.62), (-1, DECK), (STERN, DECK))
edge, top = S.edge(HULL, Y0), S.sheer(HULL)


def make(sp, level="near"):
    M = S.catamaran(HULL, Y0, .95, CROSS)
    M = M - S.box((STERN - 1, STERN + 1.1), (-6, 6), (.55, 6))
    V, T = H.arrays(M)
    parts = S.hull_parts(M, .55)
    moves, lamps = {}, []
    xs = np.linspace(STERN + 1.15, 12.4, 12 if F.light() else 36)
    parts += F.both(F.fender([(x, edge(x), top(x) - .22) for x in xs], .17, .28))
    # the push bow: a block between the stems, over both of them
    parts += F.bow_fender(11.30, 3.35, 1.75, 3.36, .75, 5)
    parts += F.both([rbox("STEM PAD", "rubber", (.34, .62, 1.5), (13.08, Y0, 2.58), .14, 3)])
    parts += [rbox("BOW STEP", "yellow", (.55, 1.5, .05), (11.62, 0, 3.40), .01, 1), rbox("BOW STEP", "grit", (1.0, 1.9, .30), (11.0, 0, 3.20), .02, 1)]
    for s in (-1, 1):
        parts += [tube("BOW BAR", "yellow", F._soft([(10.6, s * 1.05, 3.05), (10.6, s * 1.05, 4.25), (11.7, s * 1.05, 4.25), (11.7, s * 1.05, 3.38)], .12), .026, 8)]
        parts += F.rail([(11.5, s * 1.35, 3.1), (11.5, s * 3.0, 3.12), (12.55, s * (Y0 + .05), top(12.5)), (9.6, s * (edge(9.6) - .12), top(9.6)), (4.4, s * (edge(4.4) - .12), top(4.4))], 1.0)
        parts += F.bitts((11.6, s * Y0, top(11.6)), 0) + F.bitts((4.9, s * 4.45, top(4.9)), 0) + F.bitts((-10.9, s * 4.5, DECK), 0)
        parts += F.hatch((8.8, s * 3.4, top(8.8) - .02)) + F.hatch((-8.6, s * 3.4, DECK), .8, .8)
        parts += F.rail([(-6.2, s * 4.88, DECK), (STERN + 1.2, s * 4.88, DECK), (STERN + 1.2, s * 1.1, DECK)], 1.0)
    # the house stands clear of the deck on rubber feet
    parts += [F.cyl("HOUSE FOOT", "rubber", (x, s * y, DECK - .02), (x, s * y, DECK + .22), .16, 14) for x in (-5.2, -2.2, .9, 3.2) for y in (2.6,) for s in (-1, 1)]
    z0, z1 = DECK + .20, DECK + 2.45
    c = Cabin([Ring(z0, ((-5.8, -3.35), (2.9, -3.35), (4.1, -2.3), (4.1, 2.3), (2.9, 3.35), (-5.8, 3.35))),
               Ring(z1, ((-5.8, -3.35), (2.9, -3.35), (4.1, -2.3), (4.1, 2.3), (2.9, 3.35), (-5.8, 3.35)))], .22)
    for i in (0, 4):
        c.window(0, i, .05, .46, .94, .80, r=.10)                                             # one long dark band
    for i in (1, 3):
        c.window(0, i, .10, .46, .90, .80, r=.10)
    c.window(0, 2, .05, .46, .34, .80, r=.10)
    c.window(0, 2, .66, .46, .95, .80, r=.10)
    c.door(0, 2, .5, .85, 1.95, title="Door to the foredeck")
    c.door(0, 5, .5, .85, 1.95, title="Door aft")
    parts += c.parts()
    moves.update(c.moves)
    parts += [rbox("HOUSE EDGE", "band", (9.95, 6.85, .16), (-.85, 0, z1 + .05), .07, 2), rbox("HOUSE TOP", "deck", (9.6, 6.4, .02), (-.85, 0, z1 + .135), .01, 0)]
    # an eight-sided wheelhouse, glass all round
    w0, w1, w2 = z1 + .1, z1 + .75, z1 + 2.25
    A = lambda a, b, e: ((-3.0 - e * .3, -b + .9), (-2.1 - e * .3, -b), (.9, -b), (1.9 + e, -b + 1.0), (1.9 + e, b - 1.0), (.9, b), (-2.1 - e * .3, b), (-3.0 - e * .3, b - .9))   # noqa: E731
    b = Cabin([Ring(w0, A(0, 2.0, 0)), Ring(w1, A(0, 2.05, .05)), Ring(w2, A(0, 2.05, .05))], .08)
    for i, n in ((0, 1), (1, 3), (2, 1), (3, 2), (4, 1), (5, 3), (6, 1), (7, 2)):
        b.row(1, i, n, .05, .92, .05 if n == 1 else .025, .03)
    parts += b.parts()
    parts += [rbox("WHEELHOUSE ROOF", "house", (5.9, 4.75, .15), (-.55, 0, w2 + .05), .07, 2), rbox("SUN BROW", "house", (.75, 3.4, .07), (2.45, 0, w2 + .03), .03, 1)]
    if not F.light():
        parts += F.helm(1.55, 0, w0 + .05, 2.6, (0,)) + F.seat((-1.4, 1.0, w0 + .05), 180) + F.seat((-1.4, -1.0, w0 + .05), 180)
    r = w2 + .12
    # a raked fin for a mast
    fin = H.side_prism([(-2.6, r - .02), (-1.2, r - .02), (-2.35, r + 2.3), (-2.95, r + 2.3)], -.13, .13)
    parts += H.faces(fin, "MAST FIN", lambda q, n: np.full(len(q), "house", object), 28)
    parts += [rbox("MAST WING", "house", (.45, 2.3, .05), (-2.35, 0, r + 1.55), .02, 1), rbox("MAST SHELF", "house", (.9, .55, .05), (-1.65, 0, r + 1.02), .02, 1), tube("MAST TOP", "house", [(-2.8, 0, r + 2.25), (-2.85, 0, r + 3.7)], .035, 8)]
    got, mv = F.radar((-1.45, 0, r + 1.05), 1.3)
    parts += got
    moves.update(mv)
    parts += F.dome((-2.35, 1.0, r + 1.57), .2, .22) + F.dome((-2.35, -1.0, r + 1.57), .2, .22) + F.whip((-2.4, -.6, r + 1.55), 2.2, lean=.3) + F.whip((-2.4, .6, r + 1.55), 2.2, lean=.3) + F.horn((1.2, .7, r + .1))
    lamps += S.lights(parts, (.6, 2.38, w2 - .02), (-1.95, 0, r + 1.72), (-3.62, 0, w2 - .05), (-2.85, 0, r + 3.82), (-2.80, .15, r + 2.45))
    for s in (-1, 1):
        lamps += [F.flood(parts, f"flood.fore.{s}", (2.2, s * 1.3, r + .14), (1, 0, -.5)), F.flood(parts, f"flood.aft.{s}", (-3.3, s * 1.7, r + .14), (-1, 0, -.55))]
        parts += F.raft((-5.0, s * 2.4, z1 + .14), 0) + F.rail([(-3.3, s * 3.2, z1 + .13), (-5.7, s * 3.2, z1 + .13), (-5.7, s * .9, z1 + .13)], .95)
        parts += F.lifebuoy((-5.88, s * 2.6, DECK + 1.35), (-1, 0, 0))
        got, mv = F.jet((STERN + .02, s * Y0, -.05), .28, "jet_" + "sp"[s > 0], .85)
        parts += got
        moves.update(mv)
    p, mv = F.search(parts, "search", (1.5, -.7, r + .02))
    lamps.append(p)
    moves.update(mv)
    parts += F.ladder((-6.05, -2.4, DECK), (-5.86, -2.4, z1 + .15), .5)
    if sp["load"] in ("crane", "both"):
        got, mv, _ = F.crane((-7.0, 4.15, DECK), .95, (180, 72, -152))
        parts += got
        moves.update(mv)
    if sp["load"] in ("container", "both"):
        parts += F.container((-9.0, 0, DECK + .02), 2.99, 2.44, 2.59, turn=90)
    S.names(parts, sp, V, T, (8.6, 1.9), (0, 1.55), .46, keel=-1.6, marks=(9.4, -11.2))
    return Model(parts, (V, T), lamps, moves, logo=[((-1.4, s * 3.37, z0 + .52), (0, s, 0), 2.6, .62) for s in (-1, 1)], deck=(4.6, 10.4, -3.0, 3.0, 2.75))


def floats(sp):
    return replace(BY_KEY["CTV"], length=26.0, beam=10.1, depth=4.0, lwl=25.6, bwl=9.95, demi=2.2, draught=1.75, weight=78.0, cruise=24.0)


DESIGN = Design("ctv_axe_bows", "Axe bows, house amidships", "ctv", lambda sp: Size(-13.85, 13.3, 10.4, 11.4, 1.78), make, floats, weight=2, scheme="WHITE",
                about="Two deep knife bows that cut through the waves; the house stands on rubber feet between a deck fore and a deck aft.")
