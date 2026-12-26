"""Crew transfer vessel, 24 m (task 0837c1, taken apart in 0890a): two hulls with a long working foredeck, the house aft with the wheelhouse on top."""
import numpy as np

from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin
from ..ship_forms import Plan
from ...vehicles.kit import tube
from ._boat import TWO, house, hull

Y0, DECK, BOW, STERN = 3.12, 2.25, 12.05, -12.3
HULL = (
    H.Line(((STERN, .0, -.80), (-7, .0, -1.20), (1, .0, -1.40), (7.5, .0, -1.38), (10.6, .0, -1.12), (11.7, .0, -.35)), .10, 5),
    H.Line(((STERN, 1.22, -.42), (-7, 1.30, -.42), (0, 1.26, -.25), (6, .92, .12), (10, .40, .62), (12.05, .0, 1.05)), .02, 4),
    H.Line(((STERN, 1.38, 2.0), (0, 1.38, 2.0), (6, 1.33, 2.02), (9.6, 1.02, 2.08), (12.3, .42, 2.2)), 0, 1),
    H.Line(((STERN, 1.38, DECK), (0, 1.38, DECK), (6, 1.34, DECK), (9.6, 1.06, DECK), (12.3, .46, DECK))),
)
CROSS = ((STERN, 1.02), (7.6, 1.02), (10.6, 1.62), (BOW, 1.75), (BOW, DECK), (STERN, DECK))


def _cut(f, M):
    return M - S.box((f.stern - 1, f.X(STERN + .85)), (-9, 9), (f.Z(.62), 9))         # the step at the stern over the jets


def _gear(v, f, t, parts, moves):
    edge = f.edge0
    # rubbers along the side, the big one at the bow
    xs = np.linspace(STERN + .9, 11.9, 12 if F.light() else 34)
    side = [(x, edge(x) + .0, 2.08) for x in xs]
    parts += F.both(F.fender(side, .16, .24))
    parts += F.both(F.fender(t.P([(x, edge(x) - .02, 1.30) for x in np.linspace(STERN + .92, 4.0, 14)]), .10, .14))
    parts += F.bow_fender(*f.across(BOW - .05, 3.62, 1.05, DECK + .22), .62)
    # deck: the way to the turbine, hatches, rails
    parts += [t.box("BOW STEP", "yellow", (.50, 1.5, .05), (BOW - .35, 0, DECK + .245), .01, 1), t.box("BOW STEP", "grit", (.9, 1.9, .24), (BOW - .55, 0, DECK + .11), .02, 1)]
    for s in (-1, 1):
        parts += [tube("BOW BAR", "yellow", t.P([(BOW - .95, s * 1.0, DECK), (BOW - .95, s * 1.0, DECK + 1.15), (BOW - .10, s * 1.0, DECK + 1.15), (BOW - .10, s * 1.0, DECK + .25)]), .024, 8)]
        parts += F.rail(t.P([(BOW - .12, s * 1.25, DECK + .2), (BOW - .12, s * 3.40, DECK + .2), (9.8, s * (edge(9.8) - .12), DECK), (1.5, s * (edge(1.5) - .10), DECK)]), 1.0)
        parts += F.bitts(t.A(10.7, s * 2.9, DECK), 90) + F.bitts(t.A(3.2, s * 4.05, DECK), 0) + F.bitts(t.A(-10.6, s * 3.9, DECK), 0)
        parts += F.hatch(t.A(7.4, s * 3.1, DECK)) + F.hatch(t.A(-10.2, s * 2.4, DECK), .8, .8)
        parts += F.vent(t.A(1.9, s * 3.0, DECK), .5, .07, 180)
    parts += [t.box("DECK LINE", "yellow", (9.2, .10, .006), (6.4, s * .95, DECK + .004), 0, 0) for s in (-1, 1)]
    for s in (-1, 1):
        parts += F.rail(t.P([(-8.9, s * 4.35, DECK), (STERN + .95, s * 4.35, DECK), (STERN + .95, s * 1.2, DECK)]), 1.0)
        parts += [F.cyl("EXHAUST", "steel", t.A(STERN + .86, s * 3.5, 1.15), t.A(STERN + .60, s * 3.5, 1.15), .13, 16)]


def _house(v, t, parts, moves, lamps):
    c = Cabin([t.ring(DECK, ((-8.6, -3.75), (1.1, -3.75), (1.55, -2.7), (1.55, 2.7), (1.1, 3.75), (-8.6, 3.75))),
               t.ring(4.62, ((-8.5, -3.62), (.75, -3.62), (1.15, -2.6), (1.15, 2.6), (.75, 3.62), (-8.5, 3.62)))], .16)
    c.row(0, 0, 5, .44, .80, .10, .035)
    c.row(0, 4, 5, .44, .80, .10, .035)
    for i in (1, 3):
        c.window(0, i, .16, .44, .84, .80)
    c.window(0, 2, .06, .46, .30, .80)
    c.window(0, 2, .70, .46, .94, .80)
    c.door(0, 2, .5, .85, 1.95, title="Door to the foredeck")
    c.door(0, 5, .30, .8, 1.95, title="Door aft")
    parts += c.parts()
    moves.update(c.moves)
    up = 4.62
    parts += [t.box("HOUSE EDGE", "house", (9.95, 7.5, .09), (-3.75, 0, up + .03), .04, 2), t.box("HOUSE TOP", "deck", (9.7, 7.25, .02), (-3.75, 0, up + .085), .01, 0)]
    # the wheelhouse
    z1, z2 = up + .55, up + 2.45
    b = Cabin([t.ring(up + .05, ((-4.6, -2.30), (.15, -2.30), (.78, -1.35), (.78, 1.35), (.15, 2.30), (-4.6, 2.30))),
               t.ring(z1 + .40, ((-4.6, -2.30), (.15, -2.30), (.78, -1.35), (.78, 1.35), (.15, 2.30), (-4.6, 2.30))),
               t.ring(z2, ((-4.45, -2.10), (-.62, -2.10), (-.02, -1.22), (-.02, 1.22), (-.62, 2.10), (-4.45, 2.10)))], .13)
    b.row(1, 0, 3, .06, .90, .03, .03)
    b.row(1, 4, 3, .06, .90, .03, .03)
    for i in (1, 3):
        b.window(1, i, .07, .06, .93, .90)
    b.row(1, 2, 2, .06, .90, .02, .03)
    b.row(1, 5, 2, .06, .90, .06, .30)
    parts += b.parts()
    parts += [t.box("WHEELHOUSE ROOF", "house", (5.15, 4.65, .13), (-2.20, 0, z2 + .05), .06, 2)]
    if not F.light():
        parts += F.helm(.10, 0, up + .15, 2.9, (-.75, .75))
        parts += [t.box("SEATS", "seat", (.55, .5, .9), (-3.6, y, up + .75), .05, 1) for y in (-1.2, 1.2)]
        for y in (-.62, .62):
            parts += [tube("WIPER", "black", t.P([(.50, y, z1 + .62), (.24, y + .30, z1 + 1.10)]), .012, 5)]
    # behind the wheelhouse: rafts, the stairs, rails
    for s in (-1, 1):
        parts += F.raft(t.A(-6.2, s * 2.9, up + .1), 0)
        parts += F.rail(t.P([(-4.7, s * 3.55, up + .08), (-8.5, s * 3.55, up + .08), (-8.5, s * 1.0, up + .08)]), .95)
        parts += F.rail(t.P([(.3, s * 3.45, up + .08), (-4.7, s * 3.55, up + .08)]), .95)
        parts += F.lifebuoy(t.A(-1.0, s * 3.70, DECK + 1.0), (0, s, 0))
        parts += F.louvre(t.A(-7.6, s * 3.72, DECK + 1.1), .9, .8, 90 * s)
    parts += F.ladder(t.A(-8.95, 2.7, DECK), t.A(-8.62, 2.7, up + .1), .5)
    r = z2 + .12
    parts += [tube("MAST", "house", t.P([(-3.1, s * .55, r), (-2.75, s * .22, r + 1.7)]), .055, 10) for s in (-1, 1)] + [tube("MAST", "house", t.P([(-3.9, 0, r), (-2.8, 0, r + 1.7)]), .055, 10),
             t.box("MAST SHELF", "house", (.65, .75, .04), (-2.75, 0, r + 1.72), .015, 1), t.box("MAST SHELF", "house", (.6, 1.6, .035), (-2.95, 0, r + 1.02), .015, 1),
             tube("MAST TOP", "house", t.P([(-2.75, 0, r + 1.7), (-2.75, 0, r + 3.3)]), .035, 8)]
    got, mv = F.radar(t.A(-2.60, 0, r + 1.74), 1.25)
    parts += got
    moves.update(mv)
    parts += F.dome(t.A(-1.2, 1.35, r)) + F.dome(t.A(-3.0, .62, r + 1.04), .15, .16) + F.whip(t.A(-4.2, 1.8, r), 2.6, lean=.2) + F.whip(t.A(-4.2, -1.8, r), 2.6, lean=.2) + F.whip(t.A(-4.2, -1.2, r), 1.5) + F.horn(t.A(-.4, -.9, r + .09))
    lamps += S.lights(parts, t.A(-.75, 2.38, z2 - .02), t.A(-2.38, 0, r + 1.34), t.A(-4.70, 0, z2 - .12), t.A(-2.75, 0, r + 3.42), t.A(-2.75, .16, r + 2.0))
    for s in (-1, 1):
        lamps += [F.flood(parts, f"flood.fore.{s}", t.A(.20, s * 1.7, r + .14), (1, 0, -.55)), F.flood(parts, f"flood.aft.{s}", t.A(-4.8, s * 1.7, r + .14), (-1, 0, -.55))]
    p, mv = F.search(parts, "search", t.A(-.35, .75, r))
    lamps.append(p)
    moves.update(mv)


PLAN = Plan(HULL, DECK, Y0, .92, CROSS, _cut, spots={"jet": tuple((STERN + .02, s * Y0, -.12, .30, .5) for s in (1, -1))}, main=(STERN + .95, 11.3))
MODULES = (
    hull("long_foredeck", "Two hulls, long foredeck", PLAN, _gear, (.0, .3, .16, 0, 0), (6.6, 1.45), 1.35, (9.0, -10.5), .44, family="two", ships=TWO),
    house("cabin_wheelhouse_on_top", "Cabin with the wheelhouse on top", _house, (-8.6, 1.55), 7.5, DECK, ((-9.2, 1.55, -3.95, 3.95, DECK, 5.8), (-5.7, .8, -2.75, 2.75, 5.8, 7.7), (-4.7, .2, -2.0, 2.0, 7.7, 10.69)),
          7.5, (.3, 6.2), long=(8.0, 14.0, PLAN.size[0]), cut=-4.8, logo=[((-3.8, s * 3.72, DECK + .62), (0, s, 0), 2.4, .6) for s in (-1, 1)]),
)
