"""Steel work boat, 14.5 m: a round-shouldered steel hull, wheelhouse forward, a low aft deck with a crane, tyres along her side (0837c1)."""
from dataclasses import replace

import numpy as np

from ...vehicles.kit import rbox, tube
from ...vessel_kinds import BY_KEY
from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin, Ring
from ..model import Model
from ..spec import Design, Size

STERN, BOW, DECK = -7.15, 7.2, .82
HULL = (
    H.Line(((STERN, .0, -.10), (-5.6, .0, -.50), (-4.2, .0, -1.18), (0, .0, -1.36), (4.6, .0, -1.28), (6.2, .0, -.75), (6.75, .0, .2)), .04, 4),
    H.Line(((STERN, 1.70, .02), (-5.0, 1.92, -.35), (-2, 2.02, -.72), (2, 1.86, -.72), (4.6, 1.12, -.42), (6.1, .40, .05), (6.85, .0, .5)), .02, 2),
    H.Line(((STERN, 1.98, .28), (-5.0, 2.24, .10), (-2, 2.34, -.05), (2, 2.22, .0), (4.6, 1.55, .32), (6.1, .72, .74), (6.98, .0, 1.05)), 0, 2),
    H.Line(((STERN, 2.02, 1.42), (-5.0, 2.32, 1.38), (-1, 2.44, 1.42), (2, 2.38, 1.72), (4.6, 1.92, 2.12), (6.3, 1.02, 2.42), (7.25, .0, 2.60))),
)
edge, top, out = S.edge(HULL), S.sheer(HULL), S.side_y(HULL)
FORE = 1.42                                            # the raised foredeck starts at x = 1.9


def make(sp, level="near"):
    M = H.solid(*H.loft(HULL, 0, 1, 22 if F.light() else 46))
    M = M - (S.inside(HULL, .08, DECK) ^ S.box((STERN + .10, 1.8), (-9, 9), (0, 9))) - (S.inside(HULL, .08, FORE) ^ S.box((1.7, 9), (-9, 9), (0, 9)))
    # freeing ports and the opening in the bulwark for the crew
    for x in (-5.4, -3.6, -1.8, .2):
        M = M - S.box((x - .28, x + .28), (-4, 4), (DECK + .03, DECK + .19))
    V, T = H.arrays(M)
    parts = S.hull_parts(M, DECK)
    moves, lamps = {}, []
    xs = np.linspace(STERN + .02, 7.0, 12 if F.light() else 34)
    parts += F.both([tube("BULWARK CAP", "hull", [(x, max(.0, edge(x) - .045), top(x) + .01) for x in xs], .055, 10)])
    parts += F.both(F.fender([(x, out(x, top(x) - .52), top(x) - .52) for x in np.linspace(STERN + .02, 6.6, 12 if F.light() else 30)], .13, .20))
    parts += [tube("STERN CAP", "hull", [(STERN + .05, y, 1.43) for y in (-2.0, 2.0)], .055, 10)]
    for x in (-6.0, -4.2, -2.4, -.6, 1.2):
        parts += F.both(F.tyre((x, out(x, top(x) - .62) + .22, top(x) - .62), (0, 1, 0), .36, .20))
    parts += [rbox("BOW PAD", "rubber", (.30, .75, 1.05), (7.18, 0, 1.92), .13, 3)]
    # wheelhouse on the raised foredeck
    z0, z1, z2 = FORE - .02, 2.62, 3.72
    c = Cabin([Ring(DECK, ((.35, -1.42), (3.35, -1.42), (4.05, -.95), (4.05, .95), (3.35, 1.42), (.35, 1.42))), Ring(z1, ((.35, -1.42), (3.35, -1.42), (4.05, -.95), (4.05, .95), (3.35, 1.42), (.35, 1.42))),
               Ring(z2, ((.40, -1.36), (3.55, -1.36), (4.30, -.92), (4.30, .92), (3.55, 1.36), (.40, 1.36)))], .06)
    c.row(1, 0, 3, .05, .88, .04, .04)
    c.row(1, 4, 3, .05, .88, .04, .04)
    for i in (1, 3):
        c.window(1, i, .08, .05, .92, .88)
    c.row(1, 2, 2, .05, .88, .04, .05)
    c.row(1, 5, 2, .05, .88, .07, .10)
    c.door(0, 5, .36, .75, 1.72, title="Wheelhouse door")
    parts += c.parts()
    moves.update(c.moves)
    parts += [rbox("WHEELHOUSE ROOF", "house", (4.55, 3.15, .12), (2.32, 0, z2 + .04), .05, 2)]
    if not F.light():
        parts += F.helm(3.85, 0, 1.55, 1.9, (0,), .85)
        for y in (-.5, .5):
            parts += [tube("WIPER", "black", [(4.13, y, z1 + .12), (4.27, y + .28, z1 + .62)], .012, 5)]
    r = z2 + .10
    # funnel, mast, roof gear
    parts += [rbox("FUNNEL", "funnel", (.62, .52, 1.35), (.05 - .45, s * 1.30, DECK + .67), .08, 3) for s in (1,)] + [F.cyl("EXHAUST", "steel", (-.40, 1.30, DECK + 1.3), (-.40, 1.30, DECK + 3.4), .085, 16), F.cyl("EXHAUST", "steel", (-.40, 1.30, DECK + 3.36), (-.62, 1.30, DECK + 3.62), .085, 16)]
    parts += [tube("MAST", "house", [(1.0, 0, r), (.85, 0, r + 2.5)], .06, 12), tube("MAST STAY", "house", [(1.9, 0, r), (.92, 0, r + 1.5)], .035, 8), rbox("MAST SHELF", "house", (.55, .36, .04), (1.18, 0, r + 1.15), .012, 1), rbox("MAST YARD", "house", (.08, 1.6, .06), (.88, 0, r + 1.9), .02, 1)]
    got, mv = F.radar((1.28, 0, r + 1.17), 1.0)
    parts += got
    moves.update(mv)
    parts += F.dome((.88, .7, r + 1.93), .13, .14) + F.whip((.88, -.7, r + 1.93), 1.8) + F.whip((.9, 1.2, r), 2.4) + F.horn((3.6, .5, r + .09)) + F.raft((2.2, -.75, r), 0, .95, .25)
    parts += [tube("ROOF RAIL", "rail", [(.3, s * 1.45, r), (.3, s * 1.45, r + .28), (4.0, s * 1.40, r + .28), (4.0, s * 1.40, r)], .018, 8) for s in (-1, 1)]
    lamps += S.lights(parts, (3.0, 1.62, z2 - .02), (1.08, -.12, r + 2.0), (.10, 0, z2 - .02), (.85, 0, r + 2.6), (.86, .13, r + 1.3 - .15))
    for s in (-1, 1):
        lamps += [F.flood(parts, f"flood.aft.{s}", (.15, s * 1.0, r + .11), (-1, 0, -.6), .22, .15), F.flood(parts, f"flood.fore.{s}", (4.45, s * .8, r + .11), (1, 0, -.6), .2, .13)]
    p, mv = F.search(parts, "search", (3.9, -.4, r + .01), .12)
    lamps.append(p)
    moves.update(mv)
    # the working deck
    if sp["load"] == "gear":
        parts += [rbox("GEAR BOX", "box", (1.2, 1.0, .8), (-5.0, 1.0, DECK + .41), .03, 1), tube("COIL OF ROPE", "rope", [(-4.9 + .38 * np.cos(t), -1.1 + .38 * np.sin(t), DECK + .06 + .012 * t) for t in np.linspace(0, 10 * np.pi, 100)], .036, 7), rbox("GEAR BOX", "orange", (.9, .55, .5), (-5.9, .7, DECK + .26), .04, 2)]
    got, mv, _ = F.crane((-1.45, -1.55, DECK), .92, (180, 74, -150))
    parts += got
    moves.update(mv)
    parts += F.tow_post((-2.5, 0, DECK), .95, .12) + F.winch((-1.0, 0, DECK), 180, 1.1) + F.hatch((-3.9, 0, DECK), .9, .9)
    parts += [tube("TOW BEAM", "gear", F._soft([(-6.6, -1.85, DECK), (-6.6, -1.85, 2.35), (-6.6, 1.85, 2.35), (-6.6, 1.85, DECK)], .35), .075, 12), tube("TOW ROLLER", "steel", [(STERN + .06, -.75, 1.50), (STERN + .06, .75, 1.50)], .10, 16)]
    parts += F.anchor((6.1, 0, FORE + .30), 0, 1.1) + F.winch((5.2, 0, FORE), 90, .6) + F.lifebuoy((.26, -.95, 2.05), (-1, 0, 0), .28)
    for s in (-1, 1):
        parts += F.bitts((-5.9, s * 1.75, DECK), 0, .45, .08) + F.bitts((4.9, s * 1.05, FORE), 20 * -s, .36, .065) + F.vent((.1, s * 1.75 - (.35 if s > 0 else 0), DECK), .9, .07, 180)
    S.props(parts, moves, -5.75, 0, -.88, .44, -.36, nozzle=True)
    S.names(parts, sp, V, T, (3.1, .80), (0, .82), .30, .15, keel=-1.36, marks=(5.3, -5.0), top=lambda x: top(x) - .45)
    return Model(parts, (V, T), lamps, moves, logo=[((-.4, 1.57, DECK + .85), (0, 1, 0), .42, .42)], deck=(-6.2, -2.8, -1.7, 1.7, DECK))


def floats(sp):
    return replace(BY_KEY["MULTICAT"], length=14.6, beam=4.9, depth=2.15, lwl=13.6, bwl=4.7, draught=1.36, below=.1, block=.48, weight=44.0, gm=.9, cruise=8.0, top=9.0, propulsion="1 propeller in a nozzle")


DESIGN = Design("work_boat", "Steel work boat", "small", lambda sp: Size(-7.2, 7.35, 5.65, 7.6, 1.45), make, floats, weight=2, scheme="BLACK",
                about="The slow, strong one: a crane, a towing post and old tyres all round.")
