"""Crew transfer vessel, 26 m (task 0837c1, taken apart in 0890a): two deep, plumb axe bows; the house stands amidships on its own feet."""
import numpy as np

from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin
from ..ship_forms import Plan
from ...vehicles.kit import tube
from ._boat import TWO, house, hull

Y0, DECK, BOW, STERN = 3.86, 2.45, 12.95, -12.9
HULL = (
    H.Line(((STERN, .0, -.55), (-8, .0, -.95), (0, .0, -1.28), (7, .0, -1.55), (11.2, .0, -1.78), (12.6, .0, -1.72)), .13, 6),
    H.Line(((STERN, 1.02, -.20), (-6, 1.10, -.22), (0, 1.06, -.2), (6, .72, -.1), (10.4, .27, .05), (12.9, .035, .2)), .02, 2),
    H.Line(((STERN, 1.14, .75), (-2, 1.16, .75), (4, 1.0, .85), (9, .60, 1.05), (12.98, .07, 1.3)), 0, 2),
    H.Line(((STERN, 1.16, DECK), (-1, 1.16, DECK), (5, 1.10, 2.62), (10, .80, 3.02), (13.0, .24, 3.30))),
)
CROSS = ((STERN, 1.05), (6.6, 1.05), (9.6, 1.75), (11.35, 1.95), (11.35, 3.10), (10, 3.0), (5, 2.62), (-1, DECK), (STERN, DECK))


def _cut(f, M):
    return M - S.box((f.stern - 1, f.X(STERN + 1.1)), (-9, 9), (f.Z(.55), 9))


def _gear(v, f, t, parts, moves):
    edge, top = f.edge0, f.top0
    xs = np.linspace(STERN + 1.15, 12.4, 12 if F.light() else 36)
    parts += F.both(F.fender(t.P([(x, edge(x), top(x) - .22) for x in xs]), .17, .28))
    # the push bow: a block between the stems, over both of them
    parts += F.bow_fender(*f.across(11.30, 3.35, 1.75, 3.36), .75, 5)
    parts += F.both([t.box("STEM PAD", "rubber", (.34, .62, 1.5), (13.08, Y0, 2.58), .14, 3)])
    parts += [t.box("BOW STEP", "yellow", (.55, 1.5, .05), (11.62, 0, 3.40), .01, 1), t.box("BOW STEP", "grit", (1.0, 1.9, .30), (11.0, 0, 3.20), .02, 1)]
    for s in (-1, 1):
        parts += [tube("BOW BAR", "yellow", F._soft(t.P([(10.6, s * 1.05, 3.05), (10.6, s * 1.05, 4.25), (11.7, s * 1.05, 4.25), (11.7, s * 1.05, 3.38)]), .12), .026, 8)]
        parts += F.rail(t.P([(11.5, s * 1.35, 3.1), (11.5, s * 3.0, 3.12), (12.55, s * (Y0 + .05), top(12.5)), (9.6, s * (edge(9.6) - .12), top(9.6)), (4.4, s * (edge(4.4) - .12), top(4.4))]), 1.0)
        parts += F.bitts(t.A(11.6, s * Y0, top(11.6)), 0) + F.bitts(t.A(4.9, s * 4.45, top(4.9)), 0) + F.bitts(t.A(-10.9, s * 4.5, DECK), 0)
        parts += F.hatch(t.A(8.8, s * 3.4, top(8.8) - .02)) + F.hatch(t.A(-8.6, s * 3.4, DECK), .8, .8)
        parts += F.rail(t.P([(-6.2, s * 4.88, DECK), (STERN + 1.2, s * 4.88, DECK), (STERN + 1.2, s * 1.1, DECK)]), 1.0)


def _house(v, t, parts, moves, lamps):
    # the house stands clear of the deck on rubber feet
    parts += [F.cyl("HOUSE FOOT", "rubber", t.A(x, s * y, DECK - .02), t.A(x, s * y, DECK + .22), .16, 14) for x in (-5.2, -2.2, .9, 3.2) for y in (2.6,) for s in (-1, 1)]
    z0, z1 = DECK + .20, DECK + 2.45
    c = Cabin([t.ring(z0, ((-5.8, -3.35), (2.9, -3.35), (4.1, -2.3), (4.1, 2.3), (2.9, 3.35), (-5.8, 3.35))),
               t.ring(z1, ((-5.8, -3.35), (2.9, -3.35), (4.1, -2.3), (4.1, 2.3), (2.9, 3.35), (-5.8, 3.35)))], .22)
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
    parts += [t.box("HOUSE EDGE", "band", (9.95, 6.85, .16), (-.85, 0, z1 + .05), .07, 2), t.box("HOUSE TOP", "deck", (9.6, 6.4, .02), (-.85, 0, z1 + .135), .01, 0)]
    # an eight-sided wheelhouse, glass all round
    w0, w1, w2 = z1 + .1, z1 + .75, z1 + 2.25
    Q = lambda a, b, e: ((-3.0 - e * .3, -b + .9), (-2.1 - e * .3, -b), (.9, -b), (1.9 + e, -b + 1.0), (1.9 + e, b - 1.0), (.9, b), (-2.1 - e * .3, b), (-3.0 - e * .3, b - .9))   # noqa: E731
    b = Cabin([t.ring(w0, Q(0, 2.0, 0)), t.ring(w1, Q(0, 2.05, .05)), t.ring(w2, Q(0, 2.05, .05))], .08)
    for i, n in ((0, 1), (1, 3), (2, 1), (3, 2), (4, 1), (5, 3), (6, 1), (7, 2)):
        b.row(1, i, n, .05, .92, .05 if n == 1 else .025, .03)
    parts += b.parts()
    parts += [t.box("WHEELHOUSE ROOF", "house", (5.9, 4.75, .15), (-.55, 0, w2 + .05), .07, 2), t.box("SUN BROW", "house", (.75, 3.4, .07), (2.45, 0, w2 + .03), .03, 1)]
    if not F.light():
        parts += F.helm(1.55, 0, w0 + .05, 2.6, (0,)) + F.seat(t.A(-1.4, 1.0, w0 + .05), 180) + F.seat(t.A(-1.4, -1.0, w0 + .05), 180)
    r = w2 + .12
    # a raked fin for a mast
    fin = H.side_prism([(-2.6, r - .02), (-1.2, r - .02), (-2.35, r + 2.3), (-2.95, r + 2.3)], -.13, .13)
    parts += H.faces(fin, "MAST FIN", lambda q, n: np.full(len(q), "house", object), 28)
    parts += [t.box("MAST WING", "house", (.45, 2.3, .05), (-2.35, 0, r + 1.55), .02, 1), t.box("MAST SHELF", "house", (.9, .55, .05), (-1.65, 0, r + 1.02), .02, 1), tube("MAST TOP", "house", t.P([(-2.8, 0, r + 2.25), (-2.85, 0, r + 3.7)]), .035, 8)]
    got, mv = F.radar(t.A(-1.45, 0, r + 1.05), 1.3)
    parts += got
    moves.update(mv)
    parts += F.dome(t.A(-2.35, 1.0, r + 1.57), .2, .22) + F.dome(t.A(-2.35, -1.0, r + 1.57), .2, .22) + F.whip(t.A(-2.4, -.6, r + 1.55), 2.2, lean=.3) + F.whip(t.A(-2.4, .6, r + 1.55), 2.2, lean=.3) + F.horn(t.A(1.2, .7, r + .1))
    lamps += S.lights(parts, t.A(.6, 2.38, w2 - .02), t.A(-1.95, 0, r + 1.72), t.A(-3.62, 0, w2 - .05), t.A(-2.85, 0, r + 3.82), t.A(-2.80, .15, r + 2.45))
    for s in (-1, 1):
        lamps += [F.flood(parts, f"flood.fore.{s}", t.A(2.2, s * 1.3, r + .14), (1, 0, -.5)), F.flood(parts, f"flood.aft.{s}", t.A(-3.3, s * 1.7, r + .14), (-1, 0, -.55))]
        parts += F.raft(t.A(-5.0, s * 2.4, z1 + .14), 0) + F.rail(t.P([(-3.3, s * 3.2, z1 + .13), (-5.7, s * 3.2, z1 + .13), (-5.7, s * .9, z1 + .13)]), .95)
        parts += F.lifebuoy(t.A(-5.88, s * 2.6, DECK + 1.35), (-1, 0, 0))
    p, mv = F.search(parts, "search", t.A(1.5, -.7, r + .02))
    lamps.append(p)
    moves.update(mv)
    parts += F.ladder(t.A(-6.05, -2.4, DECK), t.A(-5.86, -2.4, z1 + .15), .5)


PLAN = Plan(HULL, DECK, Y0, .95, CROSS, _cut, spots={"jet": tuple((STERN + .02, s * Y0, -.05, .28, .5) for s in (1, -1))}, main=(STERN + 1.2, 10.4))
MODULES = (
    hull("axe_bows", "Two hulls, axe bows", PLAN, _gear, (.0, .25, .17, 0, 0), (8.6, 1.9), 1.55, (9.4, -11.2), .46, family="two", ships=TWO),
    house("cabin_on_feet", "Cabin on rubber feet, glass all round on top", _house, (-5.8, 4.1), 6.85, DECK, ((-6.3, 4.15, -3.45, 3.45, DECK, 6.0), (-3.8, 2.9, -2.6, 2.6, 6.0, 7.8), (-3.5, 1.8, -1.4, 1.4, 7.8, 11.17)),
          7.0, (1.9, 6.2), long=(8.0, 14.0, PLAN.size[0]), cut=-3.65, logo=[((-1.4, s * 3.37, DECK + .72), (0, s, 0), 2.6, .62) for s in (-1, 1)]),
)
