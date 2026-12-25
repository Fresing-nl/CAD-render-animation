"""Crew transfer vessel, 19 m: one low house right behind a short foredeck, an open deck aft, propellers and rudders (task 0837c1)."""
from dataclasses import replace

import numpy as np

from ...vehicles.kit import rbox, tube
from ...vessel_kinds import BY_KEY
from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin, Ring
from ..model import Model
from ..spec import Design, Size

Y0, DECK, BOW, STERN = 2.52, 1.62, 9.0, -9.2
HULL = (
    H.Line(((STERN, .0, -.34), (-6, .0, -.62), (-1, .0, -1.0), (4.6, .0, -1.0), (7.4, .0, -.62), (8.7, .0, .15)), 0, 3),
    H.Line(((STERN, .92, -.10), (-2, .98, -.12), (3, .82, .10), (6.6, .46, .48), (9.05, .0, 1.0)), .03, 3),
    H.Line(((STERN, 1.0, .06), (-2, 1.06, .04), (3, .92, .24), (6.6, .56, .60), (9.05, .0, 1.06)), 0, 1),
    H.Line(((STERN, 1.10, DECK), (-1, 1.10, DECK), (4, 1.02, 1.68), (7, .78, 1.82), (9.3, .30, 1.98))),
)
CROSS = ((STERN, .72), (5.0, .72), (7.8, 1.25), (BOW, 1.40), (BOW, 1.95), (7, 1.82), (4, 1.68), (-1, DECK), (STERN, DECK))
edge, top = S.edge(HULL, Y0), S.sheer(HULL)


def make(sp, level="near"):
    M = S.catamaran(HULL, Y0, .9, CROSS)
    V, T = H.arrays(M)
    parts = S.hull_parts(M, 1.62)
    moves, lamps = {}, []
    xs = np.linspace(STERN + .05, 8.6, 12 if F.light() else 30)
    parts += F.both(F.fender([(x, edge(x), top(x) - .16) for x in xs], .15, .22))
    parts += F.both(F.fender([(STERN + .0, 3.45, DECK - .16), (STERN, .9, DECK - .16)], .12, .2, out=(-1, 0, 0)))
    parts += F.bow_fender(BOW - .05, 2.86, .92, 2.16, .50, 4)
    parts += [rbox("BOW STEP", "yellow", (.42, 1.2, .05), (BOW - .30, 0, 2.19), .01, 1), rbox("BOW STEP", "grit", (.8, 1.5, .20), (BOW - .50, 0, 2.06), .02, 1)]
    for s in (-1, 1):
        parts += F.rail([(BOW - .1, s * .75, 2.0), (BOW - .1, s * 2.7, 2.0), (6.8, s * (edge(6.8) - .1), top(6.8)), (4.6, s * (edge(4.6) - .1), top(4.6))], .98)
        parts += F.rail([(-2.6, s * 3.5, DECK), (-8.95, s * 3.5, DECK), (-8.95, s * .8, DECK)], .98)
        parts += F.bitts((7.4, s * 2.6, top(7.4)), 80, .32, .06) + F.bitts((-8.3, s * 3.05, DECK), 0, .32, .06)
        parts += F.hatch((-3.8, s * 2.3, DECK), .7, .7) + F.hatch((7.5, s * 1.5, top(7.4) - .02), .55, .55)
        parts += [rbox("SWIM STEP", "alu", (.62, 1.5, .05), (STERN - .30, s * Y0, .30), .015, 1), tube("SWIM STEP", "alu", [(STERN - .55, s * Y0 + .7, .28), (STERN - .02, s * Y0 + .7, -.02)], .03, 8),
                  tube("SWIM STEP", "alu", [(STERN - .55, s * Y0 - .7, .28), (STERN - .02, s * Y0 - .7, -.02)], .03, 8)]
        parts += F.ladder((STERN - .06, s * Y0, .30), (STERN - .06, s * Y0, DECK - .05), .44)
        parts += [F.cyl("EXHAUST", "steel", (STERN + .1, s * 1.55, .55), (STERN - .12, s * 1.55, .53), .09, 16)]
    # one house: the cabin steps up into the wheelhouse
    z0, z1, z2 = 1.60, 2.62, 4.02
    lowO = ((-2.2, -2.72), (4.2, -2.72), (5.1, -1.9), (5.1, 1.9), (4.2, 2.72), (-2.2, 2.72))
    c = Cabin([Ring(z0, lowO), Ring(z1, ((-2.2, -2.68), (3.95, -2.68), (4.75, -1.85), (4.75, 1.85), (3.95, 2.68), (-2.2, 2.68))),
               Ring(z2, ((-2.2, -2.30), (2.25, -2.30), (2.95, -1.60), (2.95, 1.60), (2.25, 2.30), (-2.2, 2.30)))], .16)
    c.row(1, 0, 4, .10, .84, .035, .025)
    c.row(1, 4, 4, .10, .84, .035, .025)
    for i in (1, 3):
        c.window(1, i, .06, .08, .94, .86)
    c.row(1, 2, 3, .08, .86, .015, .02)
    c.door(0, 5, .5, .85, 1.92, title="Door aft")
    c.window(1, 5, .08, .25, .34, .84)
    c.window(1, 5, .66, .25, .92, .84)
    parts += c.parts()
    moves.update(c.moves)
    parts += [rbox("ROOF EDGE", "house", (5.55, 4.75, .12), (.22, 0, z2 + .03), .05, 2)]
    parts += [rbox("BROW", "black", (.10, 3.1, .07), (2.98, 0, z2 - .02), .02, 1)]
    for s in (-1, 1):
        parts += [tube("GRAB RAIL", "rail", [(x, s * 2.80, 2.50) for x in (-1.9, 0, 2.0, 3.6)], .02, 8), tube("ROOF RAIL", "rail", [(-2.2, s * 2.2, z2 + .09), (-2.2, s * 2.2, z2 + .34), (1.0, s * 2.2, z2 + .34), (1.4, s * 2.2, z2 + .09)], .02, 8)]
        parts += [tube("WIPER", "black", [(4.42, s * .95 + .1, 2.86), (3.72, s * .95 + .55, 3.42)], .012, 5)]
    if not F.light():
        parts += F.helm(3.45, 0, 1.72, 2.6, (-.7, .7), .9)
        for x in (-1.5, -.5, .5):
            parts += [q for y in (-1.6, -1.0, 1.0, 1.6) for q in F.seat((x, y, 1.72), 0, k=.95)]
    # an arch as a mast, folded back over the roof
    r = z2 + .09
    parts += [tube("ARCH", "house", F._soft([(-1.6, -1.9, r), (-2.0, -1.55, r + 1.25), (-2.0, 1.55, r + 1.25), (-1.6, 1.9, r)], .3), .075, 12),
                          rbox("ARCH SHELF", "house", (.55, .7, .04), (-1.95, 0, r + 1.34), .015, 1), tube("MAST", "house", [(-2.05, .0, r + 1.3), (-2.15, 0, r + 2.75)], .032, 8)]
    got, mv = F.radar((-1.80, 0, r + 1.36), 1.0)
    parts += got
    moves.update(mv)
    parts += F.dome((-1.98, 1.0, r + 1.31), .20, .22) + F.whip((-2.0, -1.2, r + 1.3), 2.3, lean=.35) + F.whip((-2.0, 1.45, r + 1.3), 2.3, lean=.35) + F.horn((2.2, .9, r + .1)) + F.raft((.4, 0, r + .02), 90, 1.0, .26)
    lamps += S.lights(parts, (1.9, 2.36, z2 - .02), (-1.84, -.55, r + 1.40), (-2.32, 0, z2 - .02), (-2.15, 0, r + 2.88), (-2.12, .16, r + 1.55))
    for s in (-1, 1):
        lamps += [F.flood(parts, f"flood.fore.{s}", (2.75, s * 1.15, r + .13), (1, 0, -.5), .2, .13), F.flood(parts, f"flood.aft.{s}", (-2.1, s * 1.3, r + 1.12), (-1, 0, -.6), .2, .13)]
    p, mv = F.search(parts, "search", (2.3, -.6, r + .02), .11)
    lamps.append(p)
    moves.update(mv)
    parts += F.lifebuoy((-2.26, 1.75, 2.35), (-1, 0, 0), .27) + F.lifebuoy((-2.26, -1.75, 2.35), (-1, 0, 0), .27)
    if sp["load"] in ("crane", "both"):
        got, mv, _ = F.crane((-3.2, -2.95, DECK), .72, (180, 70, -150))
        parts += got
        moves.update(mv)
    if sp["load"] in ("container", "both"):
        parts += F.container((-6.6, 0, DECK + .02), 1.98, 1.97, 1.97)
    S.props(parts, moves, -7.9, Y0, -.95, .36, -.50)
    S.names(parts, sp, V, T, (5.0, .98), (0, .95), .32, .14, keel=-1.0, marks=(6.0, -8.3))
    return Model(parts, (V, T), lamps, moves, logo=[((.4, s * 2.71, 2.16), (0, s, 0), 1.9, .5) for s in (-1, 1)], deck=(-8.7, -2.6, -3.0, 3.0, DECK))


def floats(sp):
    return replace(BY_KEY["CTV"], length=19.2, beam=7.4, depth=2.65, lwl=17.6, bwl=7.05, demi=1.95, draught=.9, below=.41, weight=24.0, propulsion="2 propellers")


DESIGN = Design("ctv_wheelhouse_forward", "Wheelhouse forward, deck aft", "ctv", lambda sp: Size(-9.85, 9.5, 7.6, 8.2, 1.35), make, floats, weight=2, scheme="RED",
                about="The small, older kind: everybody in one low house near the bow, the gear on an open deck behind it.")
