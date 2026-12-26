"""Boats for the water's own sake (task 0892f): a motor yacht of 12.6 m with a flying bridge, a sailing yacht of 12.3 m with her sails set or put away, a launch of 8 m with a
small wheelhouse. Smooth skins, teak, dark acrylic. Sizes: ``_craft.Draft``; ``tasks/0892/REF-boats.md`` (f) says where they come from."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, close, cyl, light
from ..model import Move
from ...vehicles import kit
from ...vehicles.kit import part, tube
from . import _craft as C
from ._craft import Draft, pick

E = np.array
m3 = kit.m3
PEOPLE = pick("people", "People on board", (("crew", "Under way"), ("none", "Nobody", .5)))
DECKS = pick("floor", "Deck", (("teak", "Teak"), ("white", "Non-slip, light", .6)))


def _deck(v):
    return "teak" if v.floor == "teak" else "gel_deck"


# --------------------------------------------------------------------------------------------- the motor yacht
MOTOR = (
    ((0, 0, 1.32), (3, 0, 1.38), (6, 0, 1.54), (9, 0, 1.82), (11, 0, 2.04), (12.6, 0, 2.18)),
    ((0, 1.93, 1.28), (3, 2.08, 1.33), (6, 2.13, 1.48), (9, 1.80, 1.75), (10.4, 1.32, 1.92), (11.6, .70, 2.06), (12.3, .26, 2.14), (12.6, 0, 2.18)),
    ((0, 1.92, .74), (3, 2.06, .74), (6, 2.06, .82), (9, 1.58, 1.02), (10.4, 1.02, 1.17), (11.5, .42, 1.30), (12.0, .12, 1.36), (12.2, 0, 1.39)),
    ((0, 1.86, .68), (3, 2.00, .68), (6, 2.00, .76), (9, 1.52, .96), (10.4, .96, 1.11), (11.4, .38, 1.24), (11.95, .10, 1.31), (12.15, 0, 1.34)),
    ((0, 1.72, -.14), (3, 1.80, -.14), (6, 1.70, -.04), (9, 1.12, .22), (10.4, .60, .42), (11.3, .20, .58), (11.8, 0, .68)),
    ((0, 1.62, -.18), (3, 1.70, -.18), (6, 1.60, -.08), (9, 1.02, .16), (10.4, .52, .36), (11.25, .15, .53), (11.7, 0, .62)),
    ((0, .85, -.50), (3, .90, -.56), (6, .84, -.52), (9, .50, -.24), (10.4, .22, .06), (11.1, .06, .26), (11.45, 0, .38)),
    ((0, 0, -.78), (3, 0, -.92), (6, 0, -.96), (9, 0, -.78), (10.4, 0, -.34), (11.1, 0, .06), (11.45, 0, .36)),
)
COCKPIT = .92


def _motor_cut(b, M):
    return C.rounded_stern(b, M, .35)


MOTOR_YACHT = Draft((12.6, 4.26, 2.30, .96), MOTOR, (3.2, 6.6), (.5, 2.4), 9.2, _motor_cut, (1.35, .95, -.82, .29), power=1.15)


def motor_yacht(v, b, parts, moves, lamps):
    X = b.X
    well = S.box((X(.42), X(2.62)), (-b.Y(1.66), b.Y(1.66)), (COCKPIT, 9)) + S.box((X(-.5), X(.6)), (.95, b.Y(1.45)), (COCKPIT, 9))
    got, V, T, tree = C.hull_parts(b, [(well, "gel_house", _deck(v))], hull="gel", deck=_deck(v), z=1.2, angle=30)
    parts += got
    # the bathing platform with its ladder and dinghy chocks
    P = kit.rounded([(X(-1.05), -1.72), (X(.10), -1.86), (X(.10), 1.86), (X(-1.05), 1.72)], [.35, .02, .02, .35], by(6, 4, 2))
    parts += [C.slab("PLATFORM", "gel_house", P, .22, .37, .03), C.slab("PLATFORM DECK", _deck(v), H.inset(P, .06), .36, .385)]
    parts += [box("STEP", "gel_house", (.32, .52, .28), (X(.02), b.Y(1.2), .52), .03), box("STEP DECK", _deck(v), (.28, .46, .015), (X(.02), b.Y(1.2), .667), .003)]
    # portlights along the hull: long dark panes
    for f0, f1, z in ((4.1, 5.5, 1.12), (6.0, 7.3, 1.21), (8.7, 9.5, 1.42)):
        for s in (1, -1):
            f = np.linspace(f0, f1, by(9, 5, 2))
            up = [(X(q), s * (b.side(q, z + .11) + .006), z + .11 + (q - f0) * .06) for q in f]
            lo = [(X(q), s * (b.side(q, z - .11) + .006), z - .11 + (q - f0) * .06) for q in f]
            parts += [q for q in C.arch("PORTLIGHT", "frit", [up, lo] if s > 0 else [up, lo], .004)]
    parts += C.rubbing(b, .3, 11.9, 1, .045, .075, "gel_house", -.045) + (C.rubbing(b, .3, 11.9, 1, .062, .022, "chrome", -.045, name="RUBBING BAR") if not light() else [])
    # rails from the cockpit to the pulpit
    R = b.round(4.0, by(34, 20, 8), d=.10)
    parts.append(tube("RAIL TOP", "chrome", F._soft([R[0] + [-.15, 0, 0], *(R + [0, 0, .62]), R[-1] + [-.15, 0, 0]], .2), .0135 * by(1, 1, 1.6), by(8, 6, 4)))
    if not light():
        parts.append(tube("RAIL ROW", "chrome", R + [0, 0, .32], .007, 5))
        parts += [tube("RAIL POST", "chrome", [q, q + [0, 0, .62]], .012, by(7, 5, 4)) for q in F.along(R, 1.15)[0][1:-1]]
    # the bow: roller with the anchor, windlass, sun bed, hatches
    zf = lambda f: b.deck(f, 0)                                                                       # noqa: E731
    parts += [box("BOW ROLLER", "chrome", (.75, .16, .05), (X(12.62), 0, 2.21), .01)] + F.anchor((X(12.70), 0, 2.28), 180, .42, "chrome")
    if not light():
        parts += [cyl("WINDLASS", "chrome", (X(11.75), 0, zf(11.75)), (X(11.75), 0, zf(11.75) + .17), .10, 16, bevel=.02), tube("CHAIN", "steel", [(X(11.85), 0, zf(11.85) + .10), (X(12.45), 0, 2.26)], .012, 5)]
        parts += C.hatch_glass((X(10.95), 0, zf(10.95) + .01), .55, .55)
        for f, s in ((11.2, 1), (11.2, -1), (6.8, 1), (6.8, -1), (.55, 1), (.55, -1)):
            parts += F.cleat((X(f), s * (b.on(1, f)[0] - .10), b.on(1, f)[1] + .01), 12 * -s if f > 8 else 0, "chrome")
    if not light():
        for s in (1, -1):
            parts.append(C.cushion((X(9.55), X(10.55)), (.04, .74) if s > 0 else (-.74, -.04), zf(10.0) + .02, "cushion", .10, .04))
    # the cockpit: a bench across the stern, table, steps, coamings
    y = b.Y(1.62)
    parts += [box("BENCH", "gel_house", (.55, y + .85, .40), (X(.74), (.85 - y) / 2, COCKPIT + .20), .03), C.cushion((X(.48), X(1.0)), (-y + .04, .80), COCKPIT + .40, "cushion", .10, .04), box("BENCH BACK", "cushion", (.12, y + .72, .34), (X(.50), (.80 - y) / 2 + .02, COCKPIT + .66), .04)]
    if not light():
        parts += [box("TABLE", "varnish", (.62, .95, .035), (X(1.42), -.40, COCKPIT + .70), .015), cyl("TABLE", "chrome", (X(1.42), -.40, COCKPIT), (X(1.42), -.40, COCKPIT + .70), .035, 12)]
        parts += C.flag((X(.18), -b.Y(1.2), 1.30), 1.15)
        for f, s in ((3.2, 1), (6.2, 1), (3.2, -1)) if v.fenders == "out" else ():
            q = b.on(1, f)
            parts += C.ball_fender((X(f), s * (b.side(f, .9) + .17), .92), .13, .62, "canvas", .30)
    C.marks(b, v, parts, tree, None, .92, .26, .12)
    if v.people == "crew":
        C.people(b, ((1.1, -.55, COCKPIT, 0, "SITTING", "OFFICE", 1.70, 1), (10.35, .38, zf(10.2) + .0, 175, "SITTING", "OFFICE", 1.66, 2)), parts)
    return V, T


FLY = 3.10                                                # the flying bridge's floor


def motor_house(v, b, parts, moves, lamps):
    X = b.X
    # the saloon: a low wall, a band of raked glass all round, open to the cockpit through a glass door
    c = K.House([C.ring(b, .90, [(9.55, .62), (8.5, 1.36), (2.62, 1.62)]), C.ring(b, 2.06, [(9.18, .60), (8.12, 1.30), (2.62, 1.56)]), C.ring(b, 2.92, [(7.52, .56), (6.66, 1.16), (2.40, 1.44)]),
                 C.ring(b, 3.02, [(7.42, .55), (6.6, 1.15), (2.36, 1.43)])], .10, .05, "gel_house", "gel_house", bands={1: "frit"})
    c.drop = .75
    kw = dict(rim=.03, r=.07, stand=.008)
    c.panes(1, 5, 2, .06, .98 * c.wall(1, 5).h - .05, .06, .07, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .06, c.wall(1, i).h - .07, .09, .1, **kw)
    for i in (1, 3):
        w = c.wall(1, i)
        q = lambda x, z: (X(x), z)                                                                   # noqa: E731
        for A in (((2.85, 2.13), (4.55, 2.13), (4.55, 2.86), (2.78, 2.86)), ((4.72, 2.13), (6.35, 2.13), (5.95, 2.86), (4.72, 2.86)), ((6.52, 2.13), (7.82, 2.13), (6.62, 2.80), (6.30, 2.80))):
            C.glaze(c, 1, i, [q(*p) for p in A], **kw)
    aft = K.face((X(2.60), 1.50, .92), (0, -1, 0), (0, 0, 1), 3.0, 2.0)
    c.leaf(aft, None, 1.02, .10, .80, 1.82, "door_saloon", (.06, .94), title="Saloon door")
    c.pane(aft, None, 1.62, .95, 2.75, 1.86, **kw)
    parts += c.parts()
    if not light():                                                                                   # wipers, grab rails
        w = c.wall(1, 5)
        parts += K.wiper(w, (w.w * .28, .05), (w.w * .28 + .05, .30), (w.w * .28 + .12, .88)) + K.wiper(w, (w.w * .72, .05), (w.w * .72 + .05, .30), (w.w * .72 + .12, .88))
        P = [(X(f), 1.24 - (f - 3) * .05, 3.10) for f in (3.0, 6.0)]
        C.bridge(b, parts, 2.7, 8.6, 1.42, .95, 1.25, 2.90, (.0,), 1.3, 1.2, None, .75, False)
        for s in (1, -1):
            parts += [box("SETTEE", "cushion", (2.2, .55, .42), (X(4.1), s * 1.0, 1.46), .05), box("SETTEE", "cushion", (2.2, .12, .42), (X(4.1), s * 1.24, 1.86), .04)]
        parts += [box("TABLE", "varnish", (1.0, .55, .04), (X(4.1), .42, 1.92), .015), cyl("TABLE", "chrome", (X(4.1), .42, 1.25), (X(4.1), .42, 1.92), .04, 10)]
    # the flying bridge: its floor covers the cockpit, a coaming that leans, seats, the wheel, a targa arch
    deckmat = "teak" if v.floor == "teak" else "gel_deck"
    out = [(7.55, .62), (6.75, 1.30), (4.0, 1.62), (1.6, 1.66), (.95, 1.45)]
    P = kit.rounded(K.mirrored([(X(f), y) for f, y in out]), .28, by(6, 4, 2))
    parts += [C.slab("FLYBRIDGE", "gel_house", P, 2.98, FLY + .03, .03), C.slab("FLYBRIDGE DECK", deckmat, H.inset(P, .16), FLY, FLY + .045)]
    n = by(40, 22, 9)
    a = np.linspace(0, 1, n)
    foot = K.mirrored([(X(f), y) for f, y in ((7.05, .55), (6.35, 1.12), (4.6, 1.42), (2.6, 1.50))])
    foot = E([foot[3], foot[2], foot[1], foot[0], foot[7], foot[6], foot[5], foot[4]])                # port aft -> front -> starboard aft
    foot = F._soft([(*q, 0) for q in foot], .5)[:, :2] if not light() else foot
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(foot, axis=0), axis=1))]
    line = np.stack([np.interp(a * s_[-1], s_, foot[:, k]) for k in (0, 1)], 1)
    h = .62 * np.clip(1.15 - np.abs(2 * a - 1) ** 6 * 1.0, .25, 1)
    A = np.column_stack([line, np.full(n, FLY + .02)])
    B = np.column_stack([line + (line - [X(3.4), 0]) * [.075, .055], FLY + .02 + h])
    got, _n = C.loop_wall(A, B, .055, "gel_house", "gel_house", "COAMING", closed=False)
    parts += got
    q = slice(int(n * .26), int(n * .74))                                                             # its windscreen
    top = B[q] + [-.16, 0, .30]
    parts += [p for p in C.arch("FLY SCREEN", "clear", [B[q] + [0, 0, -.02], top], .008)] + [tube("FLY SCREEN RAIL", "chrome", np.concatenate([[B[q][0]], top, [B[q][-1]]]), .012, by(8, 6, 4))]
    z = FLY + .04
    parts += [box("HELM", "gel_house", (.55, 1.25, .78), (X(6.05), -.35, z + .39), .08), C.cushion((X(4.0), X(5.35)), (.55, 1.25), z + .42, "cushion", .10, .04), box("BENCH", "gel_house", (1.4, .72, .42), (X(4.68), .90, z + .21), .04), box("BENCH BACK", "cushion", (1.35, .12, .38), (X(4.68), 1.27, z + .66), .04)]
    parts += [box("SUN BED", "gel_house", (1.55, 2.3, .30), (X(2.35), 0, z + .15), .04)] + [C.cushion((X(1.62), X(3.08)), (s * .57 - .55, s * .57 + .55), z + .30, "cushion", .10, .04) for s in (1, -1)]
    if not light():
        parts += F.turned(F.wheel((0, 0, 0), .19, 30), t=(X(5.74), -.35, z + .72)) + K.chair((X(5.15), -.35, z), 0, .95, True, True, "cushion")
        parts += [box("SCREEN", "screen", (.03, .42, .26), (X(5.90), -.55, z + .92), .01), box("THROTTLE", "chrome", (.09, .10, .12), (X(5.8), .10, z + .84), .02)]
        R = [(X(3.0), 1.52, FLY + .03), (X(1.75), 1.56, FLY + .03), (X(1.12), 1.35, FLY + .03), (X(1.12), -1.35, FLY + .03), (X(1.75), -1.56, FLY + .03), (X(3.0), -1.52, FLY + .03)]
        parts += K.rail(F._soft(R, .3), .72, (.5,), 1.0, .013, "chrome")
    for s in (1, -1):                                                                                 # what holds its after end
        parts.append(tube("PILLAR", "gel_house", [(X(1.35), s * 1.42, 3.0), (X(.85), s * b.Y(1.72), 1.30)], .055, by(12, 8, 4)))
    # the arch: two broad legs that lean aft, radar, dome, lamps on it
    leg = lambda s: [(X(3.05), s * 1.44, FLY), (X(2.30), s * 1.34, 4.35), (X(2.16), s * .95, 4.72), (X(2.12), 0, 4.78)]                                     # noqa: E731
    path = F._soft(leg(1) + leg(-1)[2::-1], .4)
    parts.append(C.carry("ARCH", "gel_house", path, [(.05, -.22), (.05, .22), (-.05, .26), (-.05, -.18)], np.tile([0, 1.0, .001], (len(path), 1)) if False else np.stack([0 * path[:, 0], path[:, 1], np.maximum(path[:, 2] - 3.4, .05)], 1), angle=40))
    x = X(2.18)
    parts += [cyl("RADAR DOME", "white", (x + .05, 0, 4.86), (x + .05, 0, 5.08), .30, by(26, 14, 7), bevel=.06)] + K.dome((x, .72, 4.76), .20, .42) + K.whip((x, -.80, 4.74), 2.2, (-.3, 0), .008) + K.whip((x, 1.02, 4.62), 1.6, (-.25, 0), .008)
    parts += [tube("MAST", "gel_house", [(x - .10, 0, 4.80), (x - .22, 0, 5.62)], .028, by(10, 6, 4))]
    if v.top == "bimini":
        H_ = [C.hoop(X(f), 1.42, 4.70, 5.22 + d, None, 0, 5) for f, d in ((5.9, -.05), (4.9, .04), (3.9, .05), (2.75, 0))]
        parts += C.arch("BIMINI", "canvas", H_, .008)
        parts += [tube("BIMINI BOW", "chrome", q, .013, by(8, 5, 4)) for q in (H_[0], H_[-1])] + [tube("BIMINI BOW", "chrome", [(X(4.4), s * 1.44, 3.72), (X(f), s * 1.42, 4.70)], .013, by(8, 5, 4)) for s in (1, -1) for f in (5.9, 2.75)]
    with kit.at_level("close" if close() else "light"):
        lamps += [F.nav(parts, "side.L", "side_red", (X(6.62), 1.42, 3.22), d=.07, h=.08), F.nav(parts, "side.R", "side_green", (X(6.62), -1.42, 3.22), d=.07, h=.08), F.nav(parts, "masthead", "masthead", (x - .10, 0, 5.40), d=.07, h=.09),
                  F.nav(parts, "stern", "stern", (X(.96), 0, 3.02), (-1, 0, 0), d=.07, h=.08), F.nav(parts, "anchor", "round_white", (x - .22, 0, 5.70), d=.07, h=.09)]
    if v.helm == "yes":
        parts += C.folk((X(5.28), -.35, z), 0, "OPERATOR", 1.80, 1)


# --------------------------------------------------------------------------------------------- the sailing yacht
SAIL = (
    ((0, 0, 1.20), (3, 0, 1.24), (6, 0, 1.32), (9, 0, 1.44), (12.3, 0, 1.56)),
    ((0, 1.70, 1.14), (2, 1.93, 1.14), (5, 2.09, 1.18), (7.5, 1.95, 1.26), (9.4, 1.48, 1.35), (10.9, .84, 1.46), (11.8, .34, 1.53), (12.3, 0, 1.57)),
    ((0, 1.64, .66), (2, 1.88, .60), (5, 2.05, .58), (7.5, 1.86, .60), (9.4, 1.32, .66), (10.9, .64, .73), (11.75, .20, .78), (12.17, 0, .81)),
    ((0, 1.38, .22), (2, 1.66, .10), (5, 1.84, .04), (7.5, 1.60, .02), (9.4, 1.04, .04), (10.9, .40, .08), (11.65, .08, .12), (11.92, 0, .14)),
    ((0, .95, .06), (2, 1.24, -.14), (5, 1.42, -.30), (7.5, 1.18, -.33), (9.4, .68, -.26), (10.9, .20, -.12), (11.55, .03, -.02), (11.75, 0, .02)),
    ((0, .42, .00), (2, .62, -.25), (5, .74, -.46), (7.5, .60, -.48), (9.4, .32, -.38), (10.9, .08, -.18), (11.5, .01, -.06), (11.7, 0, -.02)),
    ((0, 0, -.02), (2, 0, -.29), (5, 0, -.52), (7.5, 0, -.54), (9.4, 0, -.42), (10.9, 0, -.20), (11.5, 0, -.07), (11.7, 0, -.03)),
)
KEEL = 1.92
SOLE, SEAT = .50, .92                                     # the cockpit's floor, its seats


def _fin(b, M):
    X = b.X
    up = m3.CrossSection([C.foil(2.35, .13, by(14, 9, 5))])
    fin = up.extrude(1.22, scale_top=(.72, .62)).rotate([180, 0, 0]).translate([X(7.45), 0, -.40])      # (its nose stands still: it leans aft)
    bulb = m3.Manifold.sphere(1.0, by(28, 16, 8)).scale([1.22, .235, .20]).translate([X(6.45), 0, -KEEL + .20])
    skeg = m3.CrossSection([C.foil(.55, .12, 7)]).extrude(.25).translate([X(1.75), 0, -.30]) if False else None
    M = M + fin + bulb
    return M + skeg if skeg is not None else M


SAILING_YACHT = Draft((12.3, 4.18, 3.10, KEEL), SAIL, (4.2, 7.0), (4.4, 5.0), 7.6, _fin, None, ballast=.10)


def _coachroof(b):
    """The low cabin top: a body that runs down to the foredeck. -> solid, its side's outline as f(f) -> (y at the foot, y at the top, z of the top)"""
    F0, F1 = 4.05, 9.55
    def at(f):
        u = (f - F0) / (F1 - F0)
        y = 1.32 * (1 - max(0, u - .15) ** 1.9 * .82)
        z = b.deck(f) + .46 * (1 - u ** 2.6) + .02
        return y, y - .13 * (1 - u) - .02, z
    f = np.linspace(F0, F1, by(22, 13, 6))
    L = [[(b.X(q), 0, at(q)[2] + .055 * (1 - (q - F0) / 9)) for q in f], [(b.X(q), at(q)[1] * .62, at(q)[2] + .035) for q in f], [(b.X(q), at(q)[1], at(q)[2]) for q in f], [(b.X(q), at(q)[1] + .035, at(q)[2] - .05) for q in f], [(b.X(q), at(q)[0], b.deck(q) - .06) for q in f],
         [(b.X(q), 0, b.deck(q) - .12) for q in f]]
    return K.shell(L, len(f) - 1), at


def sailing_yacht(v, b, parts, moves, lamps):
    X = b.X
    foot = S.box((X(-.5), X(3.95)), (-.62, .62), (SOLE, 9)) - S.box((X(-1), X(.10)), (-.62, .62), (0, .50))
    seats = H.prism(kit.rounded([(X(1.55), -1.34), (X(3.98), -1.30), (X(3.98), 1.30), (X(1.55), 1.34)], .12, by(4, 3, 1)), SEAT, 9)
    roof, at = _coachroof(b)
    got, V, T, tree = C.hull_parts(b, [(seats, "gel_house", _deck(v)), (foot - seats.translate([0, 0, 0]) if False else foot, "gel_house", _deck(v))], hull="gel", deck=_deck(v), z=.9, angle=32)
    parts += got
    parts += C.painted(roof, hull="gel_house", deck="gel_house", name="COACHROOF", angle=24)
    # cove line and toe rail; long dark windows
    parts += F.both([C.carry("COVE LINE", "gel_band", b.rim(.35, 11.9, by(40, 22, 8), 2, -.004, .28), [(-.004, -.018), (.003, -.018), (.003, .018), (-.004, .018)])]) if not light() else []
    R = b.rim(.1, 12.2, by(44, 24, 8), 1, .03, 0)
    parts += F.both([C.carry("TOE RAIL", "alu", R, [(-.012, -.01), (.012, -.01), (.010, .055), (-.010, .055)])])
    for f0, f1 in ((4.35, 6.05), (6.30, 7.75)):
        f = np.linspace(f0, f1, by(10, 6, 2))
        for s in (1, -1):
            row = lambda k, s=s: [(X(q), s * (at(q)[0] * (1 - k) + (at(q)[1] + .035) * k + .006), (b.deck(q) + .0) * (1 - k) + (at(q)[2] - .05) * k) for q in f]        # noqa: E731
            parts += C.arch("CABIN WINDOW", "frit", [row(.84), row(.34)], .004)
    if not light():
        for f in (5.2, 7.2, 8.4):
            parts += C.hatch_glass((X(f), 0, at(f)[2] + .045), .52 if f < 8 else .46, .52 if f < 8 else .46)
        parts += C.hatch_glass((X(10.2), 0, b.deck(10.2) + .01), .55, .55)
        parts += F.both([tube("HAND RAIL", "varnish" if v.floor == "teak" else "chrome", [(X(q), at(q)[1] - .16, at(q)[2] + (.075 if k % 2 else .03)) for k, q in enumerate(np.linspace(5.1, 8.1, 13))], .014, 6)])
    # the way below: sliding hatch, wash boards
    parts += [box("SLIDING HATCH", "gel_house", (.85, .78, .055), (X(4.55), 0, at(4.5)[2] + .07), .02), box("WASH BOARDS", "frit", (.03, .62, .74), (X(4.02), 0, SEAT + .32), .008)]
    # coamings, winches, wheels, table
    for s in (1, -1):
        P = [(X(3.95), s * 1.42, 1.18), (X(2.6), s * 1.45, 1.18), (X(1.45), s * 1.36, 1.17)]
        parts += [C.carry("COAMING", "gel_house", P, [(-.10, -.05), (.10, -.05), (.07, .20), (-.05, .22)], np.tile([0, float(s), 0], (3, 1)))]
        parts += C.yacht_winch((X(2.35), s * 1.45, 1.38), .085, .19) + C.yacht_winch((X(4.35), s * .78, at(4.35)[2] + .03), .06, .14)
        if not light():
            parts.append(C.cushion((X(2.0), X(3.85)), (s * .98 - .30, s * .98 + .30), SEAT + .015, "cushion", .05, .02))
        y = s * (.0 if v.wheels == "one" else .88)
        if s > 0 or v.wheels != "one":
            z0 = SOLE if v.wheels == "one" else 1.12
            parts += [box("WHEEL POST", "gel_house", (.24, .24, .85 if v.wheels == "one" else .30), (X(1.12), y, z0 + (.42 if v.wheels == "one" else .10)), .05), cyl("COMPASS", "black", (X(1.12), y, z0 + (.84 if v.wheels == "one" else .24)), (X(1.12), y, z0 + (.95 if v.wheels == "one" else .34)), .085, by(16, 9, 5), bevel=.03)]
            parts += F.turned(F.wheel((0, 0, 0), .52 if v.wheels == "one" else .42, 8), t=(X(.92), y, z0 + (.62 if v.wheels == "one" else .16)))
    if not light():
        parts += [box("TABLE", "varnish", (1.0, .22, .05), (X(2.55), 0, SOLE + .72), .02), box("TABLE", "gel_house", (.75, .12, .70), (X(2.55), 0, SOLE + .35), .03)]
    # rails: pulpit, stanchions with wires, pushpit
    r, m = .0125 * by(1, 1, 1.6), by(8, 6, 4)
    zz = lambda f: b.on(1, f)[1] + .05                                                               # noqa: E731
    e = lambda f, d=.07: (X(f), b.on(1, f)[0] - d, zz(f))                                            # noqa: E731
    P = E([e(10.55), e(11.1), e(11.75, .10)])
    top = [*(P + [0, 0, .64]), (X(12.32), .12, zz(12.2) + .66)]
    parts.append(tube("PULPIT", "chrome", F._soft([P[0], *top, *[(x, -y, z) for x, y, z in top[::-1]], P[0] * [1, -1, 1]], .12), r, m))
    parts += F.both([tube("PULPIT", "chrome", [P[2], P[2] + [.02, 0, .64]], r, m), tube("PULPIT", "chrome", [P[0] + [0, 0, .32], P[1] + [0, 0, .32], P[2] + [.01, 0, .33]], r * .8, m)])
    parts += F.both(C.stanchions(b.rim(1.6, 10.55, by(20, 14, 6), 1, .07, .05), .62, 1.75))
    P = E([e(1.6), e(.7), e(.12, .12)])
    parts += F.both([tube("PUSHPIT", "chrome", F._soft([P[0], *(P + [0, 0, .64]), (X(.02), .70, zz(0) + .64), (X(.02), .70, zz(0))], .14), r, m)] + ([tube("PUSHPIT", "chrome", P + [0, 0, .32], r * .8, m)] if not light() else []))
    # the bow: a short sprit with the anchor, furling drum
    parts += [box("BOW SPRIT", "gel_house", (1.0, .26, .10), (X(12.42), 0, 1.60), .04)] + F.anchor((X(12.68), 0, 1.50), 180, .36, "chrome")
    if not light():
        for f, s in ((11.0, 1), (11.0, -1), (6.4, 1), (6.4, -1), (.35, 1), (.35, -1)):
            parts += F.cleat((X(f), s * (b.on(1, f)[0] - .09), zz(f)), 0, "chrome")
        parts += C.flag((X(.10), -1.0, zz(0)), 1.2, -18)
        parts += F.both([q for q in C.ball_fender((X(1.0), b.on(1, 1.0)[0] - .16, zz(1) + .36), .11, .55, "canvas", .05)])          # fenders kept in the pushpit
    # the sprayhood over the way below
    if v.hood == "up":
        a = [C.hoop(X(5.05), 1.02, at(5.0)[2] - .02, at(5.0)[2] + .03, rake=0), C.hoop(X(4.75), 1.12, at(4.6)[2] - .05, at(4.5)[2] + .42), C.hoop(X(4.30), 1.24, 1.38, 2.32), C.hoop(X(3.72), 1.28, 1.36, 2.42)]
        parts += C.arch("SPRAYHOOD", "canvas", a, .01, angle=60)
        k = len(a[0])
        w = [q[int(k * .28):int(k * .72) + 1] for q in (a[0] * .30 + a[1] * .70, a[1] * .35 + a[2] * .65)]
        parts += C.arch("SPRAYHOOD WINDOW", "frit", [w[0] + [.022, 0, .012], w[1] + [.020, 0, .014]], .004) + [tube("SPRAYHOOD BOW", "chrome", a[3] + [0, 0, .01], .014, m)]
    _rig(v, b, parts, moves, lamps, at)
    # the rudder
    P = E([X(3.42), 0, -.80])                                                                          # her engine's leg with a folding propeller
    leg = m3.CrossSection([C.foil(.30, .30, by(12, 8, 5)) + [P[0] + .20, 0]]).extrude(.60).translate([0, 0, -.80])
    parts += [C.plain(leg, "SAIL DRIVE", "alu", 40), cyl("SAIL DRIVE", "alu", P + [-.20, 0, 0], P + [.20, 0, 0], .055, by(16, 10, 5), r2=.03)]
    if not light():
        parts += F.turned(F.propeller((0, 0, 0), .19, 2, "prop")[0], t=tuple(P - [.23, 0, 0]))
        moves["prop"] = Move(tuple(P - [.23, 0, 0]), (1, 0, 0), free=True, title="Propeller")
    got, mv = F.rudder((X(1.25), 0, -.18), 1.42, .62, .13, "rudder", "gel")
    parts += got
    moves.update(mv)
    C.marks(b, v, parts, tree, None, .62, .24, .11)
    if v.people == "crew":
        C.people(b, ((.62, 0 if v.wheels == "one" else .88, SOLE if v.wheels == "one" else 1.16, 0, "OPERATOR", "OFFICE", 1.80, 1, True), (3.0, 1.02, SOLE + .02, -90, "SITTING", "OFFICE", 1.70, 2, True), (2.35, -1.02, SOLE + .02, 90, "SITTING", "OFFICE", 1.76, 0, True)), parts)
    return V, T


MAST_F, MAST_TOP, GOOSE, BOOM_L = 7.55, 19.4, 2.85, 4.75


def _rig(v, b, parts, moves, lamps, at):
    X = b.X
    x, z0 = X(MAST_F), at(MAST_F)[2]
    n = by(18, 10, 5)
    rk = lambda z: x - (z - z0) * .012                                                               # noqa: E731   (it leans aft a little)
    P = [(rk(z), 0, z) for z in (z0 - .05, 6, 12, 16.5, MAST_TOP)]
    parts += [tube("MAST", "alu", P, [.105, .105, .10, .085, .060], n, flat=.68), box("MAST FOOT", "alu", (.34, .26, .05), (x, 0, z0 + .06), .01)]
    head = E([rk(MAST_TOP), 0, MAST_TOP])
    w = lambda *q, r=.0045: C.wires(list(q), r)                                                       # noqa: E731
    for z, y in ((7.35, 1.18), (12.6, .88)):
        parts += F.both([tube("SPREADER", "alu", [(rk(z), .05, z), (rk(z) - .28, y, z + .06)], .026, by(8, 6, 4), flat=.5)])
    f = MAST_F - .30
    ch = E([X(f), b.on(1, f)[0] - .10, b.on(1, f)[1] + .06])
    S1, S2 = E([rk(7.35) - .28, 1.18, 7.41]), E([rk(12.6) - .28, .88, 12.66])
    for s in (1, -1):
        m = E([1, s, 1])
        parts += w(ch * m, S1 * m, S2 * m, (rk(17.0), s * .04, 17.0)) + w((ch + [.10, -.10, 0]) * m, (rk(7.3), s * .05, 7.2)) + w((ch + [-.28, -.10, 0]) * m, (rk(7.3), s * .05, 7.1)) + w(S1 * m, (rk(12.5), s * .05, 12.4))
        parts += w((X(.15), s * 1.25, 1.2), (X(1.6), 0, 5.6))
    parts += w((X(1.6), 0, 5.6), head)
    stay = E([X(12.2), 0, 1.86]), E([rk(17.4) + .08, 0, 17.4])
    parts += [cyl("FURLER", "alu", stay[0] - [0, 0, .14], stay[0] + [-.03, 0, .06], .11, by(16, 9, 5))] + w((X(12.25), 0, 1.60), stay[0]) + w(*stay, r=.012)
    d = stay[1] - stay[0]
    # boom, vang, sheet
    a = math.radians(14 if v.sails == "set" else 0)
    g = E([rk(GOOSE) - .12, 0, GOOSE])
    u = E([-math.cos(a), -math.sin(a), .035])
    end = g + u * BOOM_L
    parts += [tube("BOOM", "alu", [g, end], .085, n, "boom", flat=1.0)] + [cyl("BOOM", "alu", end, end + u * .03, .087, n, "boom")]
    moves["boom"] = Move((rk(GOOSE), 0, GOOSE), (0, 0, 1), "turn", -70 - math.degrees(a), 70 - math.degrees(a), title="Boom")
    parts += [tube("VANG", "alu", [(rk(2) - .1, 0, z0 + .16), g + u * 1.35 - [0, 0, .08]], .030, by(8, 6, 4), "boom")]
    q = g + u * (BOOM_L - 1.15)
    for k in (-.10, .10):
        parts += [tube("MAIN SHEET", "rope", [q - [0, 0, .08], (X(3.92) + .1, k * 5, at(4.2)[2] + .10)], .007, by(6, 5, 3), "boom")]
    lead = "gel_band"
    if v.sails == "set":
        tack, clew = g + E([-.02, 0, .16]), end - u * .15 + [0, 0, .10]
        hd = E([rk(18.9) - .09, 0, 18.9])
        got, A = C.sail("MAIN SAIL", tack, clew, hd, .085, .72, hd + E([-.42, -.12, -.05]), node="boom", side=1 if False else -1, twist=.09)
        parts += got
        if not light():
            for t in (.18, .38, .58, .76, .90):                                                         # battens
                parts.append(tube("BATTEN", "louvre", [C.on_sail(A, q_, t) + [0, .012, 0] for q_ in np.linspace(.02, .99, 9)], .010, 4, "boom", flat=.4))
            parts += [box("SAIL MARK", lead, (.03, .01, .01), (0, 0, 0), .001)] if False else []
        got, A = C.sail("GENOA", stay[0] + d * .012, (X(5.05), -1.42, 2.55), stay[1] - d * .03, .115, -.18, side=-1, twist=.06)
        parts += got
        c = A[0, -1]
        parts += [tube("SHEET", "rope", [c, (X(3.4), -1.62, 1.28), (X(2.35), -1.47, 1.45)], .008, by(6, 5, 3)), tube("SHEET", "rope", F._soft([c, (X(7.7), .25, 2.0), (X(7.8), 1.2, 1.75), (X(3.4), 1.62, 1.28), (X(2.35), 1.47, 1.45)], .3), .008, by(6, 5, 3))]
        t = np.linspace(.0, 1, by(20, 12, 5))
        parts.append(tube("LEECH", lead, [A[int(round(k * (len(A) - 1))), -1] for k in t], .010, by(6, 4, 3)))
    else:
        R = np.linspace(.075, .03, 6)
        parts += [tube("ROLLED GENOA", "canvas", [stay[0] + d * t for t in np.linspace(.015, .965, 6)], R, by(14, 9, 5))]
        P = [g + u * (BOOM_L * t) + E([0, 0, .26 + .05 * math.sin(6 * t)]) for t in np.linspace(.0, .97, 8)]
        parts += [C.bundle("SAIL BAG", "canvas", P, [.24, .25, .23, .21, .19, .17, .14, .10], "boom", 3, 2, .10)] + [C.bundle("SAIL BAG", "canvas", [g + [.06, 0, -.05], g + [.05, 0, .55], (rk(4.4), 0, 4.4)], [.20, .20, .12], "boom", 1, 2, .06)]
        for s in (1, -1):
            top = E([rk(7.35) - .20, s * .75, 7.36])
            for t in (.30, .60, .90):
                parts += C.wires([top, g + u * BOOM_L * t + E([0, s * .15, .20])], .003, "rope", "boom", "LAZY JACK")
    if not light():
        parts += K.wind_vane((head[0] - .02, 0, head[2] + .02)) + K.whip((head[0] + .04, 0, head[2]), .9, (0, 0), .005) + [cyl("RADAR DOME", "white", (rk(9.2) + .34, 0, 9.1), (rk(9.2) + .34, 0, 9.32), .24, 18, bevel=.05), box("RADAR SHELF", "alu", (.40, .10, .04), (rk(9.2) + .20, 0, 9.07), .01)]
    with kit.at_level("close" if close() else "light"):
        lamps += [F.nav(parts, "side.L", "side_red", (X(12.0), .30, 2.28), d=.06, h=.07), F.nav(parts, "side.R", "side_green", (X(12.0), -.30, 2.28), d=.06, h=.07), F.nav(parts, "stern", "stern", (X(.02), .45, 1.70), (-1, 0, 0), d=.06, h=.07),
                  F.nav(parts, "anchor", "round_white", tuple(head + [0, 0, .10]), d=.06, h=.08), F.nav(parts, "masthead", "masthead", (rk(10.6) + .14, 0, 10.6), d=.06, h=.08)]


# --------------------------------------------------------------------------------------------- the launch
LAUNCH = C.scaled(MOTOR, 8.0 / 12.6, 2.80 / 4.26, .60, -.02, .62)
HARBOUR_LAUNCH = Draft((8.0, 2.80, 1.335, .615), LAUNCH, (1.6, 4.0), (.4, 2.0), 1.9, lambda b, M: C.rounded_stern(b, M, .22), (.85, 0, -.56, .22), power=1.15)
WELL = .34


def launch(v, b, parts, moves, lamps):
    X = b.X
    well = C.well(b, .16, WELL, .42, 2.95)
    got, V, T, tree = C.hull_parts(b, [(well, "gel_house", "gel_deck")], hull="gel", deck="gel_deck", z=.55, angle=30)
    parts += got
    P = kit.rounded([(X(-.55), -1.08), (X(.10), -1.16), (X(.10), 1.16), (X(-.55), 1.08)], [.2, .02, .02, .2], by(5, 3, 2))
    parts += [C.slab("PLATFORM", "gel_house", P, .12, .22, .02), C.slab("PLATFORM DECK", "teak", H.inset(P, .05), .21, .232)]
    # a heavy rubber round her: she lies alongside many times a day
    f = np.linspace(.18, 7.72, by(44, 26, 9))
    parts += F.both(K.strip([(X(q), b.on(1, q)[0], b.on(1, q)[1] - .055) for q in f], .085, .12, 9, flats=None))
    parts += K.strip([(X(.0), y, .70) for y in (-.92, 0, .92)], .07, .11, 9, out=(-1, 0, 0), flats=None)
    # engine box, bench, cleats, rail on the bow
    parts += [box("ENGINE BOX", "gel_house", (1.0, .95, .46), (X(1.05), 0, WELL + .23), .05), C.cushion((X(.58), X(1.52)), (-.44, .44), WELL + .46, "canvas", .08, .03)]
    for s in (1, -1):
        parts += [box("BENCH", "gel_house", (1.9, .34, .38), (X(1.55), s * .93, WELL + .19), .03), C.cushion((X(.62), X(2.48)), (s * .93 - .16, s * .93 + .16), WELL + .38, "canvas", .07, .03)]
    R = b.round(4.3, by(28, 16, 8), d=.09)
    parts.append(tube("RAIL TOP", "chrome", F._soft([R[0] + [-.35, 0, 0], *(R + [0, 0, .50]), R[-1] + [-.35, 0, 0]], .2), .0135 * by(1, 1, 1.7), by(8, 6, 4)))
    if not light():
        parts += [tube("RAIL POST", "chrome", [q, q + [0, 0, .50]], .012, by(7, 5, 4)) for q in F.along(R, .85)[0][1:-1]]
        for q, s in ((7.0, 1), (7.0, -1), (3.4, 1), (3.4, -1), (.35, 1), (.35, -1)):
            parts += F.cleat((X(q), s * (b.on(1, q)[0] - .08), b.on(1, q)[1] + .01), 0, "chrome")
        parts += C.hatch_glass((X(6.25), 0, b.deck(6.25) + .005), .46, .46) + K.coil((X(6.75), .0, b.deck(6.75) + .01), .13, 5, .016, "rope_new", 3) + C.flag((X(.08), -.6, .78), .85)
        for q, s in ((1.2, 1), (3.6, 1), (5.3, 1)):
            parts += C.ball_fender((X(q), s * (b.side(q, .4) + .15), .38), .10, .48, "fender", .32)
    parts += F.anchor((X(7.55), 0, b.deck(7.5) + .06), 180, .26, "chrome") if not light() else []
    C.marks(b, v, parts, tree, (5.6, .62), None, .16, .09, mat="mark")
    if v.people == "crew":
        C.people(b, ((1.9, .92, WELL, -90, "SITTING", "OFFICE", 1.72, 2, True), (1.2, -.92, WELL, 90, "SITTING", "OFFICE", 1.68, 0, True)), parts)
    return V, T


def launch_house(v, b, parts, moves, lamps):
    """A wheelhouse for two: front panes that lean forward, a sliding door aft, a targa with the lamps."""
    X = b.X
    c = K.House([C.ring(b, WELL - .02, [(5.35, .55), (4.75, .92), (2.85, .98)]), C.ring(b, 1.42, [(5.10, .52), (4.62, .86), (2.85, .92)]), C.ring(b, 2.12, [(5.34, .55), (4.78, .88), (2.72, .88)]), C.ring(b, 2.20, [(5.37, .56), (4.80, .89), (2.70, .89)])],
                .06, .04, "gel_house", "gel_house", bands={1: "frit"})
    kw = dict(rim=.03, r=.06, stand=.010)
    c.panes(1, 5, 2, .06, .62, .06, .06, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .06, .62, .07, .1, **kw)
    for i in (1, 3):
        c.panes(1, i, 2, .06, .62, .08, .08, **kw)
    aft = K.face((X(2.845), .92, WELL), (0, -1, 0), (0, 0, 1), 1.84, 1.85)
    c.leaf(aft, None, .62, .04, .62, 1.62, "door_aft", (.45, .92), title="Door")
    c.pane(aft, None, 1.08, 1.12, 1.72, 1.66, **kw)
    if not light():
        for i in (5,):
            w = c.wall(1, i)
            for u in (.27, .73):
                c.bits += K.wiper(w, (w.w * u, .66), (w.w * u + .04, .54), (w.w * u + .10, .16))
        for i in (1, 3):
            c.bits += K.grab(c.wall(0, i), .3, c.wall(0, i).w - .2, .92, "chrome", .013)
    parts += c.parts()
    parts.append(C.slab("ROOF", "gel_house", [(X(f), y) for f, y in K.mirrored([(5.55, .55), (4.95, .98), (2.35, .98)])], 2.18, 2.27, .05))
    if not light():
        parts.append(tube("ROOF RAIL", "chrome", F._soft([(X(2.55), .82, 2.27), (X(2.55), .82, 2.36), (X(4.7), .82, 2.36), (X(4.7), .82, 2.27)], .06), .012, 7))
        parts.append(tube("ROOF RAIL", "chrome", F._soft([(X(2.55), -.82, 2.27), (X(2.55), -.82, 2.36), (X(4.7), -.82, 2.36), (X(4.7), -.82, 2.27)], .06), .012, 7))
        C.bridge(b, parts, 2.9, 5.25, .84, .72, .62, 2.14, (.36, -.36), 1.0, .25, None, .82)
    x = X(3.2)
    parts += [tube("TARGA", "chrome", F._soft([(x + .25, .75, 2.26), (x, .66, 2.72), (x, -.66, 2.72), (x + .25, -.75, 2.26)], .12), .024, by(10, 7, 4)), tube("MAST", "chrome", [(x, 0, 2.72), (x - .10, 0, 3.35)], .018, by(8, 6, 4))]
    parts += [cyl("RADAR DOME", "white", (x, 0.0, 2.75), (x, 0, 2.94), .22, by(22, 12, 6), bevel=.05)] + K.whip((x, -.6, 2.72), 1.7, (-.3, 0), .007) + (F.horn((X(4.9), .3, 2.27)) if not light() else [])
    with kit.at_level("close" if close() else "light"):
        lamps += [F.nav(parts, "side.L", "side_red", (X(4.4), .93, 2.36), d=.06, h=.07), F.nav(parts, "side.R", "side_green", (X(4.4), -.93, 2.36), d=.06, h=.07), F.nav(parts, "masthead", "masthead", (x + .02, 0, 3.12), d=.06, h=.07),
                  F.nav(parts, "stern", "stern", (X(2.33), 0, 2.22), (-1, 0, 0), d=.05, h=.06), F.nav(parts, "anchor", "round_white", (x - .10, 0, 3.42), d=.06, h=.08)]
        p, mv = F.search(parts, "search", (X(5.0), 0, 2.27), .08)
    lamps.append(p)
    moves.update(mv)
    if v.helm == "yes":
        parts += C.folk((X(4.15), -.36, .62), 0, "OPERATOR", 1.78, 1)


INDOORS = C.indoors
HELM = pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House")
MODULES = (
    C.hull("motor_yacht_hull", "Motor yacht: chined hull, cockpit, bathing platform", MOTOR_YACHT, motor_yacht, (1.1, .75, .22, 2.9, .02), far=(("HULL BOW", "gel", 8.6, 11.8, .9, .9, 2.1), ("PLATFORM", "gel_house", -1.0, .1, 1.7, .2, .38)), ships=(10, 16), limits=(80000, 30000, 2700),
           fields=(DECKS, PEOPLE, pick("fenders", "Fenders", (("in", "Stowed"), ("out", "Hung out", .5))))),
    C.house("motor_yacht_house", "Saloon with raked glass, a flying bridge on it", MOTOR_YACHT, motor_house, (2.6, 9.55), 2.9, MOTOR_YACHT.deck, ((2.6, 6.4, -1.66, 1.66, .9, 3.0), (6.4, 9.6, -1.3, 1.3, .9, 3.0), (.8, 7.6, -1.75, 1.75, 2.9, 4.6), (1.6, 3.2, -1.5, 1.5, 4.5, 7.0)), 1.7, (5.6, 4.7),
            (("HOUSE", "gel_house", 2.6, 9.0, 1.4, 1.3, 2.1), ("GLASS BAND", "frit", 2.6, 8.0, 1.35, 2.1, 2.95), ("FLYBRIDGE", "gel_house", 1.0, 7.4, 1.55, 2.95, 3.7), ("ARCH", "gel_house", 2.0, 2.4, 1.2, 4.5, 4.8)), (10, 16), (5.4, 10.4),
            (HELM, pick("floor", "Deck", (("teak", "Teak"), ("white", "Non-slip, light", .6)), "House"), pick("top", "Over the flying bridge", (("open", "Nothing"), ("bimini", "A bimini", .7)), "House")), indoors=((4.2, .4, 2.8, 25), (6.2, 0, 2.7, 25)), limits=(90000, 36000, 3600)),
    C.hull("sailing_yacht_hull", "Sailing yacht: fin keel, coachroof, mast and sails", SAILING_YACHT, sailing_yacht, lambda v: (.15, .75, .05, 20.4, .02), ((3.9, 9.6, -1.4, 1.4, 1.1, 2.4), (7.2, 7.8, -.4, .4, 1.1, 19)),
           lambda v: (("COACHROOF", "gel_house", 4, 9, 1.0, 1.2, 1.7), ("MAST", "alu", 7.35, 7.55, .08, 1.7, 19.4), *((("MAIN SAIL", "sail", 4.8, 7.3, .02, 3.0, 13), ("MAIN SAIL", "sail", 6.2, 7.3, .02, 13, 18.6), ("GENOA", "sail", 7.8, 10.4, .02, 2.2, 11)) if v.sails == "set" else (("SAIL BAG", "canvas", 2.6, 7.4, .15, 2.8, 3.2),))),
           ships=(9.5, 15), limits=(170000, 66000, 6200), fields=(pick("sails", "Sails", (("set", "Set"), ("furled", "Put away", .8))), DECKS, pick("wheels", "Steering", (("one", "One wheel"), ("two", "Two wheels", .6))), pick("hood", "Sprayhood", (("up", "Up"), ("none", "None", .4))), PEOPLE)),
    C.hull("launch_hull", "Launch: a rubber round her, benches aft", HARBOUR_LAUNCH, launch, (.6, .25, .12, 1.8, .02), far=(("HULL BOW", "gel", 5.4, 7.4, .6, .6, 1.25),), ships=(6.5, 11), limits=(70000, 26000, 2700), fields=(PEOPLE,)),
    C.house("launch_house", "Wheelhouse for two, a sliding door aft", HARBOUR_LAUNCH, launch_house, (2.85, 5.35), 2.0, HARBOUR_LAUNCH.deck, ((2.7, 5.5, -1.0, 1.0, .34, 2.3), (2.7, 5.2, -.95, .95, 2.3, 3.1), (2.7, 3.4, -.7, .7, 3.1, 4.5)), .45, (4.5, 1.9),
            (("HOUSE", "gel_house", 2.8, 5.3, .92, .4, 1.45), ("GLASS BAND", "frit", 2.8, 5.2, .87, 1.45, 2.1), ("ROOF", "gel_house", 2.4, 5.5, .95, 2.1, 2.28)), (6.5, 11), None, (HELM,), indoors=((4.0, 0, 2.05, 15),), limits=(50000, 20000, 2100)),
)
