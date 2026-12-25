"""Crew transfer vessel, 30 m (task 0837c1, taken apart in 0890a): reverse bows, a closed bulwark round the foredeck; two storeys and a bridge with wings on top."""
import numpy as np

from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin
from ..ship_forms import Plan
from ...vehicles.kit import tube
from ._boat import TWO, house, hull

Y0, DECK, BOW, STERN = 3.95, 2.85, 14.2, -14.9
HULL = (
    H.Line(((STERN, .0, -.85), (-9, .0, -1.35), (0, .0, -1.6), (9, .0, -1.6), (13.2, .0, -1.45), (14.9, .0, -.9)), .15, 6),
    H.Line(((STERN, 1.30, -.35), (-6, 1.36, -.40), (3, 1.28, -.3), (9, .84, -.1), (13, .30, .1), (15.15, .02, .15)), .03, 3),
    H.Line(((STERN, 1.45, 1.35), (0, 1.45, 1.35), (6, 1.36, 1.42), (11, .95, 1.6), (14.55, .16, 1.75)), 0, 1),
    H.Line(((STERN, 1.55, 1.50), (0, 1.55, 1.50), (6, 1.47, 1.56), (11, 1.08, 1.74), (14.50, .22, 1.88)), 0, 1),
    H.Line(((STERN, 1.55, DECK), (0, 1.55, DECK), (6, 1.50, DECK), (11, 1.26, DECK), (14.2, .55, DECK))),
)
CROSS = ((STERN, 1.35), (8.6, 1.35), (11.6, 1.95), (BOW, 2.05), (BOW, DECK), (STERN, DECK))


def _cut(f, M):
    return M - S.box((f.stern - 1, f.X(STERN + 1.0)), (-9, 9), (f.Z(.70), 9))


def _gear(v, f, t, parts, moves):
    edge = f.edge0
    xs = np.linspace(STERN + 1.05, 14.1, 12 if F.light() else 36)
    parts += F.both(F.fender(t.P([(x, edge(x), DECK - .20) for x in xs]), .18, .30))
    parts += F.bow_fender(*f.across(BOW - .05, 4.45, 1.55, DECK + .55), .72, 6)
    # a bulwark round the foredeck, its top falling towards the house
    q = np.linspace(2.4, 14.0, 4 if F.light() else 14)
    for s in (-1, 1):
        lo = [t.A(x, s * (edge(x) - .10), DECK) for x in q]
        W = np.array([[(x, y, z), (x, y - s * .05, z + h), (x, y - s * .11, z + h), (x, y - s * .06, z)] for (x, y, z), h in zip(lo, np.interp(q, [2.4, 4.2, 14.0], [.10, .80, .95]))])
        n = len(W)
        VV = W.reshape(-1, 3)
        TT = [w for i in range(n - 1) for k in range(4) for w in ((i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4), (i * 4 + k, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k))]
        TT += [(0, 3, 2), (0, 2, 1), (n * 4 - 4, n * 4 - 3, n * 4 - 2), (n * 4 - 4, n * 4 - 2, n * 4 - 1)]
        parts += H.faces(H.solid(VV, TT if s < 0 else [w[::-1] for w in TT]), "BULWARK", lambda c, nn: np.full(len(c), "hull", object), 40)
        parts += [tube("BULWARK CAP", "rail", t.P([(x, s * (edge(x) - .18), DECK + h + .03) for x, h in zip(q, np.interp(q, [2.4, 4.2, 14.0], [.10, .80, .95]))]), .035, 8)]
        parts += [tube("BOW BAR", "yellow", F._soft(t.P([(12.9, s * 1.05, DECK), (12.9, s * 1.05, DECK + 1.2), (14.2, s * 1.05, DECK + 1.2), (14.2, s * 1.05, DECK + .58)]), .12), .026, 8)]
        parts += F.rail(t.P([(14.0, s * 1.35, DECK + .1), (14.0, s * 4.3, DECK + .1)]), 1.0)
        parts += F.bitts(t.A(12.6, s * 4.4, DECK), 80) + F.bitts(t.A(2.8, s * 4.8, DECK), 0) + F.bitts(t.A(-13.0, s * 4.8, DECK), 0)
        parts += F.hatch(t.A(10.9, s * 3.9, DECK)) + F.hatch(t.A(-12.6, s * 2.6, DECK), .8, .8)
        parts += [t.box("DECK LINE", "yellow", (9.6, .10, .006), (7.9, s * .95, DECK + .004), 0, 0)]
        parts += F.rail(t.P([(-11.6, s * 5.35, DECK), (STERN + 1.1, s * 5.35, DECK), (STERN + 1.1, s * 1.2, DECK)]), 1.0)
    parts += [t.box("BOW STEP", "yellow", (.6, 1.6, .05), (14.35, 0, DECK + .58), .01, 1), t.box("BOW STEP", "grit", (1.1, 2.0, .30), (13.6, 0, DECK + .15), .02, 1), t.box("BOW STEP", "grit", (1.0, 1.9, .24), (13.95, 0, DECK + .42), .02, 1)]


def _house(v, t, parts, moves, lamps):
    z1, z2 = DECK + 2.4, DECK + 4.6
    c = Cabin([t.ring(DECK, ((-11.2, -4.35), (1.4, -4.35), (1.9, -3.6), (1.9, 3.6), (1.4, 4.35), (-11.2, 4.35))), t.ring(z1, ((-11.2, -4.35), (1.4, -4.35), (1.9, -3.6), (1.9, 3.6), (1.4, 4.35), (-11.2, 4.35)))], .10)
    d = Cabin([t.ring(z1 + .08, ((-8.4, -3.55), (.0, -3.55), (.6, -2.8), (.6, 2.8), (.0, 3.55), (-8.4, 3.55))), t.ring(z2, ((-8.4, -3.55), (.0, -3.55), (.6, -2.8), (.6, 2.8), (.0, 3.55), (-8.4, 3.55)))], .10)
    for w, n in ((c, 7), (d, 5)):
        w.row(0, 0, n, .45, .82, .05, .055)
        w.row(0, 4, n, .45, .82, .05, .055)
        w.row(0, 2, 4 if w is d else 2, .45, .82, .04 if w is d else .05, .05 if w is d else .36)
    c.door(0, 2, .5, .9, 2.0, title="Door to the foredeck")
    c.door(0, 5, .5, .9, 2.0, title="Door aft")
    d.door(0, 5, .3, .8, 1.95, title="Upper door aft")
    for w in (c, d):
        parts += w.parts()
        moves.update(w.moves)
    parts += [t.box("HOUSE EDGE", "house", (13.6, 9.0, .10), (-4.7, 0, z1 + .04), .04, 2), t.box("HOUSE TOP", "deck", (13.3, 8.7, .02), (-4.7, 0, z1 + .10), .01, 0)]
    # the bridge: windows leaning out, wings over the sides
    parts += [t.box("BRIDGE DECK", "house", (8.9, 10.2, .14), (-3.0, 0, z2 + .06), .05, 2)]
    b0, b1, b2 = z2 + .12, z2 + .95, z2 + 2.45
    Q = lambda y, e: ((-5.6, -y), (.2 + e, -y), (1.0 + e, -y + 1.4), (1.0 + e, y - 1.4), (.2 + e, y), (-5.6, y))                                 # noqa: E731
    b = Cabin([t.ring(b0, Q(2.95, 0)), t.ring(b1, Q(2.95, 0)), t.ring(b2, Q(3.12, .45))], .07)
    b.row(1, 0, 4, .05, .93, .025, .02)
    b.row(1, 4, 4, .05, .93, .025, .02)
    for i in (1, 3):
        b.window(1, i, .05, .05, .95, .93)
    b.row(1, 2, 3, .05, .93, .02, .025)
    b.row(1, 5, 2, .05, .93, .08, .32)
    parts += b.parts()
    r = b2 + .13
    parts += [t.box("BRIDGE ROOF", "house", (7.6, 6.7, .16), (-2.1, 0, b2 + .05), .07, 2)]
    if not F.light():
        parts += F.helm(.62, 0, b0 + .05, 3.6, (-.9, .9))
    for s in (-1, 1):
        parts += F.rail(t.P([(.9, s * 3.4, z2 + .13), (.9, s * 5.0, z2 + .13), (-1.4, s * 5.0, z2 + .13), (-1.4, s * 4.95, z2 + .13), (-7.3, s * 4.95, z2 + .13), (-7.3, s * 1.0, z2 + .13)]), 1.0)
        parts += [t.box("WING CONSOLE", "house", (.45, .5, 1.0), (.45, s * 4.55, z2 + .62), .05, 2)]
        parts += F.raft(t.A(-9.6, s * 3.2, z1 + .12), 0) + F.raft(t.A(-9.6, s * 2.3, z1 + .12), 0)
        parts += F.rail(t.P([(-8.5, s * 4.3, z1 + .1), (-11.3, s * 4.3, z1 + .1), (-11.3, s * .8, z1 + .1)]), 1.0)
        parts += F.louvre(t.A(-10.5, s * 4.36, DECK + 1.0), 1.0, .9, 90 * s)
        parts += F.lifebuoy(t.A(-6.8, s * 5.02, z2 + .7), (0, s, 0))
        lamps += [F.flood(parts, f"flood.fore.{s}", t.A(1.7, s * 2.2, r + .14), (1, 0, -.6)), F.flood(parts, f"flood.aft.{s}", t.A(-5.7, s * 2.4, r + .14), (-1, 0, -.6))]
        # a two-legged mast
        parts += [tube("MAST", "house", t.P([(-3.4, s * 1.1, r), (-3.6, s * .75, r + 2.3)]), .075, 12), tube("MAST STAY", "house", t.P([(-4.7, s * 1.1, r), (-3.55, s * .82, r + 1.7)]), .045, 10)]
    parts += [t.box("MAST SHELF", "house", (.6, 2.6, .05), (-3.5, 0, r + 1.3), .02, 1), t.box("MAST SHELF", "house", (.7, 2.0, .05), (-3.55, 0, r + 2.3), .02, 1), tube("MAST TOP", "house", t.P([(-3.6, 0, r + 2.3), (-3.6, 0, r + 4.0)]), .04, 8)]
    got, mv = F.radar(t.A(-3.35, 0, r + 1.34), 1.5)
    parts += got
    moves.update(mv)
    got, mv = F.radar(t.A(-3.35, 0, r + 2.34), 1.0, "radar2")
    parts += got
    moves.update(mv)
    parts += F.dome(t.A(-1.0, 1.9, r), .42, .42) + F.dome(t.A(-1.0, -1.9, r), .3, .3) + F.whip(t.A(-5.2, 2.6, r), 3.2, lean=.3) + F.whip(t.A(-5.2, -2.6, r), 3.2, lean=.3) + F.whip(t.A(-3.5, 1.15, r + 1.3), 1.6) + F.horn(t.A(.7, 1.2, r + .1))
    lamps += S.lights(parts, t.A(-.4, 3.42, b2 - .02), t.A(-3.15, -.75, r + 2.44), t.A(-5.95, 0, b2 - .05), t.A(-3.6, 0, r + 4.12), t.A(-3.6, .15, r + 2.6))
    p, mv = F.search(parts, "search", t.A(.6, -1.1, r + .02), .16)
    lamps.append(p)
    moves.update(mv)
    parts += F.ladder(t.A(-11.55, 3.4, DECK), t.A(-11.25, 3.4, z1 + .1), .55) + F.ladder(t.A(-8.75, -2.6, z1 + .1), t.A(-7.45, -2.6, z2 + .12), .6)


PLAN = Plan(HULL, DECK, Y0, .94, CROSS, _cut, spots={"jet": tuple((STERN + .02, s * Y0, -.1, .334, .5) for s in (1, -1))}, main=(STERN + 1.1, 13.0))
MODULES = (
    hull("reverse_bows", "Two hulls, reverse bows", PLAN, _gear, (.0, .0, .18, 0, 0), (8.8, 1.74), 1.75, (10.6, -13.2), .46, .2, family="two", ships=TWO),
    house("two_storeys_wings", "Two storeys, a bridge with wings", _house, (-11.2, 1.9), 9.0, DECK, ((-11.8, 2.1, -4.5, 4.5, DECK, 6.4), (-9.0, 1.5, -5.15, 5.15, 6.4, 8.6), (-6.1, 1.9, -3.5, 3.5, 8.6, 10.2), (-6.1, 1.2, -2.7, 2.7, 10.2, 14.23)),
          16.0, (1.2, 8.8), long=(11.0, 18.0, PLAN.size[0]), cut=-9.0, logo=[((-4.9, s * 4.37, DECK + .62), (0, s, 0), 3.2, .7) for s in (-1, 1)]),
)
