"""Steel work boat, 14 m (task 0837c1, taken apart in 0890a): a round-shouldered hull with a bulwark and tyres, a towing post and a winch; the wheelhouse forward."""
import numpy as np

from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin
from ..ship_forms import Lined, Plan
from ...vehicles.kit import tube
from ._boat import SMALL, house, hull

STERN, BOW, DECK = -7.15, 7.2, .82
HULL = (
    H.Line(((STERN, .0, -.10), (-5.6, .0, -.50), (-4.2, .0, -1.18), (0, .0, -1.36), (4.6, .0, -1.28), (6.2, .0, -.75), (6.75, .0, .2)), .04, 4),
    H.Line(((STERN, 1.70, .02), (-5.0, 1.92, -.35), (-2, 2.02, -.72), (2, 1.86, -.72), (4.6, 1.12, -.42), (6.1, .40, .05), (6.85, .0, .5)), .02, 2),
    H.Line(((STERN, 1.98, .28), (-5.0, 2.24, .10), (-2, 2.34, -.05), (2, 2.22, .0), (4.6, 1.55, .32), (6.1, .72, .74), (6.98, .0, 1.05)), 0, 2),
    H.Line(((STERN, 2.02, 1.42), (-5.0, 2.32, 1.38), (-1, 2.44, 1.42), (2, 2.38, 1.72), (4.6, 1.92, 2.12), (6.3, 1.02, 2.42), (7.25, .0, 2.60))),
)
FORE = 1.42                                            # the raised foredeck starts at x = 1.9


def _cut(f, M):
    """The deck inside the bulwark, the raised foredeck, freeing ports."""
    d, r, X = f.Z(DECK), f.Z(FORE), f.X
    M = M - (S.inside(f.lines, .08, d) ^ S.box((X(STERN + .10), X(1.8)), (-19, 19), (0, 19))) - (S.inside(f.lines, .08, r) ^ S.box((X(1.7), X(9) + 9), (-19, 19), (0, 19)))
    n = max(3, round((X(.2) - X(-5.4)) / 1.87) + 1)
    for x in np.linspace(X(-5.4), X(.2), n):
        M = M - S.box((x - .28, x + .28), (-19, 19), (d + .03, d + .19))
    return M


def _gear(v, f, t, parts, moves):
    edge, top = f.edge0, f.top0
    out = S.side_y(HULL)
    xs = np.linspace(STERN + .02, 7.0, 12 if F.light() else 34)
    parts += F.both([tube("BULWARK CAP", "hull", t.P([(x, max(.0, edge(x) - .045), top(x) + .01) for x in xs]), .055, 10)])
    parts += F.both(F.fender(t.P([(x, out(x, top(x) - .52), top(x) - .52) for x in np.linspace(STERN + .02, 6.6, 12 if F.light() else 30)]), .13, .20))
    parts += [tube("STERN CAP", "hull", t.P([(STERN + .05, y, 1.43) for y in (-2.0, 2.0)]), .055, 10)]
    for x in np.linspace(-6.0, 1.2, t.n(5)):
        parts += F.both(F.tyre(t.A(x, out(x, top(x) - .62) + .22, top(x) - .62), (0, 1, 0), .36, .20))
    parts += [t.box("BOW PAD", "rubber", (.30, .75, 1.05), (7.18, 0, 1.92), .13, 3)]
    parts += F.tow_post(t.A(-2.5, 0, DECK), .95, .12) + F.winch(t.A(-1.0, 0, DECK), 180, 1.1) + F.hatch(t.A(-3.9, 0, DECK), .9, .9)
    parts += [tube("TOW BEAM", "gear", F._soft(t.P([(-6.6, -1.85, DECK), (-6.6, -1.85, 2.35), (-6.6, 1.85, 2.35), (-6.6, 1.85, DECK)]), .35), .075, 12), tube("TOW ROLLER", "steel", t.P([(STERN + .06, -.75, 1.50), (STERN + .06, .75, 1.50)]), .10, 16)]
    parts += F.anchor(t.A(6.1, 0, FORE + .30), 0, 1.1) + F.winch(t.A(5.2, 0, FORE), 90, .6)
    for s in (-1, 1):
        parts += F.bitts(t.A(-5.9, s * 1.75, DECK), 0, .45, .08) + F.bitts(t.A(4.9, s * 1.05, FORE), 20 * -s, .36, .065) + F.vent(t.A(.1, s * 1.75 - (.35 if s > 0 else 0), DECK), .9, .07, 180)


def _house(v, t, parts, moves, lamps):
    z0, z1, z2 = FORE - .02, 2.62, 3.72
    c = Cabin([t.ring(DECK, ((.35, -1.42), (3.35, -1.42), (4.05, -.95), (4.05, .95), (3.35, 1.42), (.35, 1.42))), t.ring(z1, ((.35, -1.42), (3.35, -1.42), (4.05, -.95), (4.05, .95), (3.35, 1.42), (.35, 1.42))),
               t.ring(z2, ((.40, -1.36), (3.55, -1.36), (4.30, -.92), (4.30, .92), (3.55, 1.36), (.40, 1.36)))], .06)
    c.row(1, 0, 3, .05, .88, .04, .04)
    c.row(1, 4, 3, .05, .88, .04, .04)
    for i in (1, 3):
        c.window(1, i, .08, .05, .92, .88)
    c.row(1, 2, 2, .05, .88, .04, .05)
    c.row(1, 5, 2, .05, .88, .07, .10)
    c.door(0, 5, .36, .75, 1.72, title="Wheelhouse door")
    parts += c.parts()
    moves.update(c.moves)
    parts += [t.box("WHEELHOUSE ROOF", "house", (4.55, 3.15, .12), (2.32, 0, z2 + .04), .05, 2)]
    if not F.light():
        parts += F.helm(3.85, 0, 1.55, 1.9, (0,), .85)
        for y in (-.5, .5):
            parts += [tube("WIPER", "black", t.P([(4.13, y, z1 + .12), (4.27, y + .28, z1 + .62)]), .012, 5)]
    r = z2 + .10
    # funnel, mast, roof gear
    parts += [t.box("FUNNEL", "funnel", (.62, .52, 1.35), (.05 - .45, s * 1.30, DECK + .67), .08, 3) for s in (1,)] + [F.cyl("EXHAUST", "steel", t.A(-.40, 1.30, DECK + 1.3), t.A(-.40, 1.30, DECK + 3.4), .085, 16), F.cyl("EXHAUST", "steel", t.A(-.40, 1.30, DECK + 3.36), t.A(-.62, 1.30, DECK + 3.62), .085, 16)]
    parts += [tube("MAST", "house", t.P([(1.0, 0, r), (.85, 0, r + 2.5)]), .06, 12), tube("MAST STAY", "house", t.P([(1.9, 0, r), (.92, 0, r + 1.5)]), .035, 8), t.box("MAST SHELF", "house", (.55, .36, .04), (1.18, 0, r + 1.15), .012, 1), t.box("MAST YARD", "house", (.08, 1.6, .06), (.88, 0, r + 1.9), .02, 1)]
    got, mv = F.radar(t.A(1.28, 0, r + 1.17), 1.0)
    parts += got
    moves.update(mv)
    parts += F.dome(t.A(.88, .7, r + 1.93), .13, .14) + F.whip(t.A(.88, -.7, r + 1.93), 1.8) + F.whip(t.A(.9, 1.2, r), 2.4) + F.horn(t.A(3.6, .5, r + .09)) + F.raft(t.A(2.2, -.75, r), 0, .95, .25)
    parts += [tube("ROOF RAIL", "rail", t.P([(.3, s * 1.45, r), (.3, s * 1.45, r + .28), (4.0, s * 1.40, r + .28), (4.0, s * 1.40, r)]), .018, 8) for s in (-1, 1)]
    lamps += S.lights(parts, t.A(3.0, 1.62, z2 - .02), t.A(1.08, -.12, r + 2.0), t.A(.10, 0, z2 - .02), t.A(.85, 0, r + 2.6), t.A(.86, .13, r + 1.3 - .15))
    for s in (-1, 1):
        lamps += [F.flood(parts, f"flood.aft.{s}", t.A(.15, s * 1.0, r + .11), (-1, 0, -.6), .22, .15), F.flood(parts, f"flood.fore.{s}", t.A(4.45, s * .8, r + .11), (1, 0, -.6), .2, .13)]
    p, mv = F.search(parts, "search", t.A(3.9, -.4, r + .01), .12)
    lamps.append(p)
    moves.update(mv)
    parts += F.lifebuoy(t.A(.26, -.95, 2.05), (-1, 0, 0), .28)


PLAN = Plan(HULL, 1.42, cut=_cut, fine=(22, 46), spots={"prop": ((-5.75, 0, -.88, .44, -.36),)}, main=(-6.4, 1.6), floor=DECK)
MODULES = (
    hull("steel_work_boat", "Round steel hull, bulwark and tyres", PLAN, _gear, (.04, .08, .38, 1.25, 0), (3.1, .80), .82, (5.3, -5.0), .30, .15, ships=SMALL, top=.45,
         rooms=lambda v: tuple((f(x0), f(x1), -y, y, 0.0, 3.0) for f in (Lined(PLAN, v.length, v.beam, v.depth, v.draught).X,) for x0, x1, y in ((-6.75, -6.4, 1.95), (-2.75, -.45, .42)))),
    house("work_wheelhouse", "Wheelhouse with a mast, funnel beside it", _house, (.35, 4.05), 3.15, DECK, ((-.72, .32, .95, 1.65, DECK, 4.5), (.0, 4.65, -1.75, 1.75, DECK, 4.15), (.0, 4.3, -1.3, 1.3, 4.15, 7.55)), 3.5, (4.2, 3.2), ships=(8, 24),
          long=(3.2, 5.5, PLAN.size[0]), cut=1.95, logo=[((-.4, 1.57, DECK + .85), (0, 1, 0), .42, .42)]),
)
