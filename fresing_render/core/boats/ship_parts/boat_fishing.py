"""Two fishing boats of steel (task 0892f): the beam trawler of 26.4 m – wheelhouse forward on the raised bow, a mast with two booms amidships, a winch, beams with their nets – and the
cutter of 25 m – wheelhouse ahead of the middle under a whaleback, net drums and trawl doors at the stern. One hull drawing, two of everything else. Sizes: ``_craft.Draft``;
where they come from: ``tasks/0892/REF-boats.md`` (f)."""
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
LINES = (
    ((0, 0, .96), (8, 0, .96), (17, 0, 1.0), (20.5, 0, 1.42), (23, 0, 1.85), (25.45, 0, 2.38)),
    ((0, 3.15, .90), (2, 3.40, .90), (6, 3.55, .90), (15, 3.55, .92), (18, 3.44, 1.08), (20.5, 3.08, 1.38), (22.5, 2.42, 1.70), (24, 1.58, 2.02), (25.0, .72, 2.26), (25.45, 0, 2.38)),
    ((0, 3.08, .30), (2, 3.34, .26), (6, 3.52, .22), (15, 3.50, .22), (18, 3.30, .34), (20.5, 2.74, .60), (22.5, 1.90, .88), (24, 1.05, 1.12), (24.9, .36, 1.28), (25.15, 0, 1.36)),
    ((0, 2.85, -.14), (2, 3.14, -.36), (6, 3.44, -.60), (15, 3.42, -.60), (18, 3.04, -.45), (20.5, 2.24, -.22), (22.5, 1.32, .02), (24, .58, .24), (24.7, .16, .38), (24.85, 0, .44)),
    ((0, 1.75, -.26), (2, 2.35, -.72), (6, 3.00, -1.45), (15, 3.10, -1.60), (18, 2.55, -1.50), (20.5, 1.62, -1.34), (22.5, .78, -1.10), (24, .24, -.80), (24.55, 0, -.60)),
    ((0, .85, -.34), (3.2, 1.00, -.80), (4.6, .72, -1.45), (6, 1.40, -1.95), (10, 2.10, -2.22), (15, 2.10, -2.26), (18, 1.52, -2.26), (20.5, .78, -2.20), (22.5, .32, -2.02), (23.9, .10, -1.60), (24.4, 0, -1.10)),
    ((0, .10, -.42), (3.2, .13, -.92), (3.9, .15, -1.35), (4.4, .16, -2.62), (8, .17, -2.72), (19.5, .15, -2.72), (22, .12, -2.52), (23.4, .06, -2.05), (24.3, 0, -1.40)),
    ((0, 0, -.44), (3.2, 0, -.95), (3.9, 0, -1.40), (4.4, 0, -2.68), (8, 0, -2.75), (19.5, 0, -2.75), (22, 0, -2.56), (23.4, 0, -2.08), (24.3, 0, -1.42)),
)
#: the raised bow's upper edge
FORE = ((17.6, 3.52, 3.30), (19.5, 3.44, 3.34), (21.5, 3.10, 3.46), (23.2, 2.45, 3.62), (24.6, 1.62, 3.80), (25.6, .82, 3.95), (26.3, 0, 4.08))
#: the cutter's whaleback: lower, shorter, round on top
WHALE = ((19.4, 3.32, 3.05), (21, 3.10, 3.12), (22.6, 2.58, 3.24), (24, 1.86, 3.40), (25.2, 1.0, 3.56), (26.0, 0, 3.70))
RAIL = 2.02                                              # the bulwark's edge aft
TRAWLER = Draft((26.4, 7.10, 3.65, 2.75), LINES, (12.0, 17.0), (1.0, 10.0), 128, props=(2.55, 0, -1.72, .80), carve=lambda b, M: C.rounded_stern(b, M, .55) + C.raised(b, FORE[0][0], FORE))
CUTTER = Draft((26.1, 7.10, 3.65, 2.75), LINES, (6.0, 12.0), (1.0, 11.5), 120, props=(2.55, 0, -1.72, .80), carve=lambda b, M: C.rounded_stern(b, M, .55) + C.raised(b, WHALE[0][0], WHALE, .28))
RUST = "ochre"
INK = "house"                                            # masts and booms: white or the house's colour


# --------------------------------------------------------------------------------------------- what both have
def _hull(v, b, parts, edge, f1):
    got, V, T, tree = C.hull_parts(b)
    parts += got
    ports = [(q, .62, .22) for q in np.arange(2.2, f1 - 1.0, 1.75)]
    C.bulwark(b, parts, .02, [(0, RAIL), (f1 - 3, RAIL), (f1, RAIL + .06)], .02, ins="hull", ports=ports, f1=f1 + .12, corner=.55, cap=("black", .038), stays=.74, n=(64, 38, 12))
    top = [(edge[0][0], edge[0][2] + .02), (edge[1][0] + 1.0, edge[1][2] + .35), (edge[3][0], edge[3][2] + .86), (edge[-1][0], edge[-1][2] + 1.02)]
    C.bulwark(b, parts, edge[1][0] - .4, top, .10, .30, ins="hull", stern=False, edge=edge, cap=("black", .034), stays=.70, n=(44, 26, 9))
    tree = C.tree(parts)
    # rubber along her: the deck's edge, and a half-round lower down
    f = np.linspace(.6, 24.0, by(46, 26, 9))
    parts += F.both(K.strip([(b.X(q), b.on(1, q)[0], b.on(1, q)[1] - .10) for q in f], .13, .19, 4.4))
    if not light():
        parts += C.rubbing(b, 1.0, 20.5, 2, .05, .10, "hull", -.05, name="HULL BAR")
        for q in np.arange(3.2, 16, 1.15):                                                       # upright wear bars where the gear comes over the side
            P = [(b.X(q), b.side(q, z) + .012, z) for z in (.74, .45, .12, -.12)]
            parts += F.both([tube("HULL BAR", "hull", P, .022, by(6, 4, 3))])
        for s in (1, -1):                                                                        # scuppers, anodes
            parts += [cyl("SCUPPER", "dark", (b.X(q), s * (b.side(q, .62) - .02), .62), (b.X(q), s * (b.side(q, .62) + .012), .62), .05, 10) for q in (4.9, 9.2, 13.6)]
            parts += [box("ANODE", "anode", (.42, .06, .12), (b.X(q), s * (b.side(q, -1.2) + .01), -1.2), .02) for q in (6.5, 12.5)]
    # the stem's plate and its anchor
    line = [(b.X(a), -.0, z) for a, z in ((24.4, -1.1), (24.85, .44), (25.15, 1.36), (25.45, 2.38), (edge[-1][0] - .02, edge[-1][2]))]
    parts.append(tube("STEM BAR", "hull", line, .055, by(9, 6, 4)))
    if not light():
        for s in (1, -1):
            q = F.on_side(tree, b.X(24.55), 2.95, s)(0, 0)
            if q:
                P, n = E(q[0]), E(q[1])
                u = np.cross([1.0, 0, 0], n) * -s
                u = u * np.sign(u[2]) / np.linalg.norm(u)
                R = np.stack([-u, np.cross(n, -u), n], 1)
                parts += [p.moved(R=R, t=P + n * .03 - u * .1) for p in F.anchor((0, 0, 0), 0, .95, "gear") if "ROLLER" not in p.name]
                parts += [tube("ANCHOR RING", "hull", [P + u * .26 + n * .02 + .13 * (np.cross(n, u) * math.cos(a) + u * math.sin(a)) for a in np.linspace(0, C.TAU, 18, endpoint=False)], .032, by(8, 6, 4), closed=True),
                          cyl("ANCHOR RING", "dark", P + u * .26, P + u * .26 + n * .014, .12, 14)]
    return V, T, tree


def _foredeck(b, parts, edge):
    """Windlass, bitts and a hatch on the raised bow."""
    z = lambda f: float(np.interp(f, [e[0] for e in edge], [e[2] for e in edge])) + .04            # noqa: E731
    f0 = edge[2][0]
    parts += F.winch((b.X(f0 + 1.3), .10, z(f0 + 1.3)), 0, 1.05, "gear", "steel")
    for s in (1, -1):
        parts += K.bitts((b.X(f0 + .5), s * 1.75, z(f0 + .5)), 90, 1.0)
        parts += K.fairlead((b.X(f0 + 2.0), s * 1.62, z(f0 + 2.0) + .02), 60 * s, .9) if not light() else []
    if not light():
        parts += K.hatch((b.X(f0 - .4), .0, z(f0 - .4)), .75, .75, .30, 0, "house", "house") + K.coil((b.X(f0 + .7), -.75, z(f0 + .7)), .32, 6, .036, "rope_new", 2) + F.vent((b.X(f0 + .1), 1.1, z(f0)), .6, .06, 0, "house")
        parts += [tube("CHAIN", "steel", [(b.X(f0 + 1.3) + .2, .1, z(f0 + 1.3) + .40), (b.X(f0 + 2.6), .2, z(f0 + 2.6) + .10)], .024, 6)]


def _deck_life(b, parts, f0, f1, seed=0):
    """What a fishing deck gathers: fish boxes in stacks, baskets, ropes, a hose, floats."""
    z = b.deckz + .05
    if light():
        return
    yy = b.on(1, f1)[0] - .75
    for k, (df, s, n) in enumerate(((0, 1, 5), (.86, 1, 3), (0, -1, 4))):
        for q in range(n):
            m = ("crate_blue", "crate_tan", "crate_blue", "yellow")[(k + q + seed) % 4]
            parts += _fishbox((b.X(f1) - .5 - df, s * yy, z + q * .235), 90 + 3 * math.sin(q * 2.1 + k), m)
    parts += K.coil((b.X(f0 + .7), -b.on(1, f0)[0] + .85, z), .36, 7, .040, "rope", 5 + seed) + K.coil((b.X(f0 + 1.6), b.on(1, f0)[0] - .85, z), .30, 6, .034, "rope_new", 8 + seed)
    parts += K.hose(F._soft([(b.X(f1) - .2, -1.0, z + .4), (b.X(f1) - .5, -1.0, z + .02), (b.X(f1) - 1.6, -.7, z + .02), (b.X(f1) - 2.0, -1.5, z + .02), (b.X(f1) - 1.2, -1.9, z + .02)], .25), .022, "crate_blue")
    for k in range(3):
        parts.append(kit.revolve("FLOAT", ("orange", "yellow", "orange")[k], [(.0001, -.13), (.09, -.10), (.13, 0), (.09, .10), (.0001, .13)], by(18, 10, 5), "z", 50).moved(t=(b.X(f0 + .25 + .3 * k), b.on(1, f0)[0] - .7 - .12 * (k % 2), z + .12)))


def _fishbox(at, turn, mat, l=.80, w=.45, h=.23):
    """A plastic fish box: open at the top, ribs, a rim."""
    M = S.box((-l / 2, l / 2), (-w / 2, w / 2), (0, h)) - S.box((-l / 2 + .02, l / 2 - .02), (-w / 2 + .02, w / 2 - .02), (.02, 1))
    out = [part("FISH BOX", mat, *H.arrays(M), 30)]
    if close():
        out += [box("FISH BOX", mat, (l + .02, .014, .03), (0, s * (w / 2 + .004), h - .02), .003) for s in (1, -1)] + [box("FISH BOX", mat, (.03, .012, h - .05), (x, s * (w / 2 + .004), h / 2 - .01), .002) for s in (1, -1) for x in (-.25, 0, .25)]
    return F.turned(out, z=turn, t=at)


def _winch(b, parts, f, z, drums, rope="steel"):
    """The trawl winch: ``drums`` [(y, width)] on one axle, brakes, a gear box, its foundation."""
    x = b.X(f)
    n = by(28, 16, 7)
    wide = max(abs(y) + w / 2 for y, w in drums) + .25
    parts += [box("TRAWL WINCH FOOT", "gear", (1.35, 2 * wide, .10), (x, 0, z + .05), .01), cyl("TRAWL WINCH AXLE", "steel", (x, -wide, z + .78), (x, wide, z + .78), .075, by(14, 9, 5))]
    for y, w in drums:
        parts += [cyl("TRAWL WINCH DRUM", rope, (x, y - w / 2, z + .78), (x, y + w / 2, z + .78), .44, n)]
        if close():
            m = int(w / .045)
            parts += [tube("TRAWL WIRE", rope, [(x + .445 * math.cos(a), y - w / 2 + .02 + (w - .04) * a / (C.TAU * m), z + .78 + .445 * math.sin(a)) for a in np.linspace(0, C.TAU * m, 14 * m)], .013, 4)]
        for s in (1, -1):
            parts.append(cyl("TRAWL WINCH FLANGE", "gear", (x, y + s * (w / 2), z + .78), (x, y + s * (w / 2 + .035), z + .78), .66, n, bevel=.008))
        parts.append(tube("TRAWL WINCH BRAKE", "dark", [(x + .60 * math.cos(a), y + w / 2 + .10, z + .78 + .60 * math.sin(a)) for a in np.linspace(.2, 5.9, by(22, 12, 6))], .035, by(6, 5, 3)))
    if not light():
        for y in {round(q, 2) for y, w in drums for q in (y - w / 2 - .2, y + w / 2 + .2)}:
            parts.append(part("TRAWL WINCH STAND", "gear", *H.arrays(H.side_prism([(x - .5, z + .08), (x + .5, z + .08), (x + .16, z + .95), (x - .16, z + .95)], y - .02, y + .02)), 28))
        parts += [box("TRAWL WINCH GEAR", "gear", (.8, .45, .85), (x + .1, 0, z + .60), .05), cyl("TRAWL WINCH MOTOR", "gear", (x + .5, 0, z + .85), (x + .95, 0, z + .85), .20, by(18, 10, 5), bevel=.02)]


def _roof_gear(b, parts, moves, lamps, f0, f1, z, mast_f, y1, tall=3.6):
    """On a wheelhouse roof: a mast of tubes with radars and lamps, rails, domes, aerials."""
    X = b.X
    x = X(mast_f)
    m = by(12, 8, 4)
    for s in (1, -1):
        parts.append(tube("MAST", INK, F._soft([(x, s * .62, z - .02), (x - .05, s * .62, z + tall * .52), (x - .10, s * .16, z + tall * .80), (x - .10, s * .10, z + tall)], .25), .052, m))
        parts += [tube("MAST", INK, [(x + .85, s * .62, z), (x - .03, s * .62, z + tall * .45)], .032, m)] if not light() else []
    for k, h in enumerate((.36, .60)):
        parts += K.shelf((x + .34, 0, z + tall * h), .62, 1.1 - .3 * k, INK, brace=close())
        got, mv = K.radar((x + .34, 0, z + tall * h + .02), (1.75, 1.15)[k], f"radar_{k + 1}", (30, -50)[k])
        parts += got
        moves.update(mv)
    parts += [tube("MAST YARD", INK, [(x - .10, s * .95, z + tall * .74), (x - .10, -s * .95, z + tall * .74)], .024, by(9, 6, 4)) for s in (1,)]
    parts += K.whip((x - .1, .9, z + tall * .74), 3.4, (-.2, 0), .010) + K.whip((x - .1, -.9, z + tall * .74), 2.6, (-.15, 0), .010)
    if not light():
        parts += K.wind_vane((x - .1, .45, z + tall * .75)) + K.mushroom((x - .1, -.5, z + tall * .75), .07, .15) + F.horn((x + .45, 0, z + tall * .30))
        parts += K.dome((X(f0) + .55, y1 * .62, z), .34, .72) + K.dome((X(f0) + .55, -y1 * .62, z), .24, .50) + K.camera((X(f1) - .3, .9, z + .05), 0)
        for s in (1, -1):
            parts += K.rail([(X(f0) + .12, s * (y1 - .22), z), (X(f1) - 1.0, s * (y1 - .22), z)], .78, (.5,), 1.1, .019, "house")
    with kit.at_level("close" if close() else "light"):
        lamps += [F.nav(parts, "side.L", "side_red", (X(f1) - .9, y1 + .02, z + .16), board=True), F.nav(parts, "side.R", "side_green", (X(f1) - .9, -y1 - .02, z + .16), board=True),
                  F.nav(parts, "masthead", "masthead", (x + .02, 0, z + tall + .1)), F.nav(parts, "stern", "stern", (X(f0) - .06, 0, z - .35), (-1, 0, 0)), F.nav(parts, "anchor", "round_white", (x - .10, 0, z + tall + .42))]
    lamps += [K.flood(parts, f"flood.{k}", (X(f0) + .05, s * (y1 - .35), z + .30), (-1, .15 * s, -.65), .26, .18) for k, s in enumerate((1, -1))]
    with kit.at_level("close" if close() else "light"):
        p, mv = F.search(parts, "search", (X(f1) - .55, .0, z + .02), .16)
    lamps.append(p)
    moves.update(mv)


def _fishing_lights(parts, lamps, x, y, z, over, under):
    """The two all-round lights of a boat with her gear in the water: green or red over white."""
    with kit.at_level("close" if close() else "light"):
        for k, (kind, h) in enumerate(((over, 1.0), (under, 0))):
            lamps.append(F.nav(parts, f"fishing.{k}", kind, (x, y, z + h), function="ram", d=.12, h=.15))


# --------------------------------------------------------------------------------------------- the trawler's gear
BOOM = (11.45, 1.35, 3.62, 13.2)                          # where a boom turns: f, y, z; how long it is


def _boom(v, b, parts, moves, s):
    """A boom with its topping wire, the beam that hangs from it and the net behind the beam, at the angle of what she does."""
    n = "boom_" + ("p" if s > 0 else "s")
    a = {"stowed": 80, "towing": 13, "hauling": 38}[v.gear]
    A = E([b.X(BOOM[0]), s * BOOM[1], BOOM[2]])
    d = E([0, s * math.cos(math.radians(a)), math.sin(math.radians(a))])
    tip = A + d * BOOM[3]
    C.lattice(parts, A + d * .35, tip - d * .25, .52, .30, INK, 1.0, .042, n, 3, (1, 0, 0), "BOOM")
    parts += [cyl("BOOM HEEL", "gear", A - [.22, 0, 0], A + [.22, 0, 0], .11, by(16, 10, 5), n), cyl("BOOM END", INK, tip - d * .5, tip + d * .12, .10, by(12, 8, 4), n)]
    parts += C.block(tip - [0, 0, .28], .20, "gear", n, (1, 0, 0)) + C.block(tip - d * .6 + [-.2, 0, -.22], .15, "gear", n, (1, 0, 0))
    moves[n] = Move(tuple(A), (float(s), 0, 0), "turn", -(a - 5), 84 - a, title="Boom, " + ("port" if s > 0 else "starboard"))
    top = E([b.X(10.5), s * .42, 10.55])                                                         # the topping wires run to the mast's head
    for o in (-.05, .05):
        parts += C.wires([top + [o, 0, 0], tip + d * -.35 + [o, 0, .05]], .010, "steel", name="TOPPING WIRE")
    parts += C.wires([tip + [.15, 0, 0], (b.X(17.4), s * 3.2, 3.5)], .009) + C.wires([tip - [.15, 0, 0], (b.X(1.4), s * 2.9, 3.9)], .009)
    parts += C.wires([(b.X(9.15), s * 1.0, 1.75), (b.X(10.9), s * .75, 3.9), tip - [0, 0, .42]], .011, "dark", name="WARP")
    if v.gear == "towing":                                                                       # the warp goes down aft into the water
        parts += C.wires([tip - [0, 0, .42], tip + [-6.2, s * .1, -tip[2] - 1.4]], .012, "dark", name="WARP")
        return
    if v.gear == "hauling":
        c = tip - [0, 0, 0] - [0, 0, 4.6]
        parts += C.wires([tip - [0, 0, .42], c + [0, 0, 1.5]], .012, "dark", name="WARP")
        _beam(b, parts, c, s, hang=True)
    else:
        _beam(b, parts, E([b.X(6.2), s * (b.on(1, 6.2)[0] - .62), b.deckz + .42]), s, hang=False)
        parts += C.wires([tip - [0, 0, .42], tip - [0, 0, 2.2], (b.X(8.2), s * 2.6, 2.4)], .011, "dark", name="WARP")


def _beam(b, parts, c, s, hang):
    """A beam of 4.5 m on its two shoes, tickler chains, the net and its bag. ``hang``: it hangs from the boom; else it lies along the bulwark, the net on it."""
    h = 2.25
    n = by(18, 10, 5)
    parts += [cyl("BEAM", "gear", c - [h, 0, 0], c + [h, 0, 0], .135, n, bevel=.01)]
    for q in (-h, h):                                                                            # the shoes: plates with a round nose, sliding on their edge
        P = kit.rounded([(-.42, -.62), (.20, -.62), (.42, -.40), (.18, .16), (-.18, .16), (-.36, -.30)], .10, by(5, 3, 1))
        M = H.prism([(y * (1 if s > 0 else -1), z) for y, z in P], -.03, .03).transform(E([[0, 0, 1.0, c[0] + q], [1.0, 0, 0, c[1]], [0, 1.0, 0, c[2]]]))
        parts.append(part("BEAM SHOE", "steel", *H.arrays(M), 28))
        if not light():
            parts.append(tube("BEAM SHOE", "steel", [(c[0] + q, c[1] + (y if s > 0 else -y), c[2] - .63) for y in (-.44, .16)] + [(c[0] + q, c[1] + (.42 if s > 0 else -.42), c[2] - .42)], .05, 6))
    if hang:
        for q in (-h * .92, 0, h * .92):                                                         # the bridle
            parts += [tube("CHAIN", "steel", [c + [q, 0, .1], c + [0, 0, 1.5]], by(.018, .018, .026), by(6, 4, 3))]
        sag = lambda q, d: [c + [h * .95 * u, -s * .05, -.62 - d * (1 - u * u)] for u in np.linspace(-1, 1, by(17, 9, 5))]                  # noqa: E731
        parts += [tube("TICKLER CHAIN", "steel", sag(0, d), .022, by(5, 4, 3)) for d in ((.35, .6, .9, 1.2) if not light() else (.8,))]
        P = [c + [h * .9 * u, -s * .1, -.15 - .35 * (1 - u * u)] for u in np.linspace(-1, 1, 9)]
        parts += C.netting("NET", "net", P, [.10, .22, .26, .22, .10], seed=1 + s, folds=6)
        parts += C.netting("NET", "net", [c + [0, -s * .12, -.4], c + [-.15, -s * .16, -1.3], c + [-.25, -s * .15, -2.3], c + [-.28, -s * .10, -3.2]], [.62, .34, .24, .26], seed=3 + s, folds=9, deep=.34)
        parts += C.netting("NET BAG", "net_warm", [c + [-.28, -s * .10, -3.1], c + [-.30, -s * .10, -3.5], c + [-.30, -s * .10, -4.1], c + [-.30, -s * .10, -4.35]], [.24, .48, .52, .10], seed=5 + s, folds=5, deep=.10)
        if not light():                                                                          # the cod end is laced shut, a rope round its neck
            parts += [tube("LACING", "rope", [c + [-.29 + .27 * math.cos(a), -s * .10 + .27 * math.sin(a), -3.12] for a in np.linspace(0, C.TAU, 14)], .022, 6), tube("LACING", "rope", [c + [-.30, -s * .10, -4.30], c + [-.27, -s * .10, -4.62], c + [-.34, -s * .07, -4.86]], .016, 5)]
        return
    P = [c + [u * 2.0, -s * (.05 + .07 * math.sin(3 * u)), .20 + .05 * math.cos(4 * u)] for u in np.linspace(-1, 1, 9)]
    parts += C.netting("NET", "net", P, [.12, .27, .30, .26, .30, .24, .12], seed=2 + s, folds=7)
    parts.append(C.bundle("NET BAG", "net_warm", [c + [-1.7, -s * .55, -.12], c + [-.8, -s * .62, -.14], c + [.2, -s * .58, -.16]], [.16, .26, .20], seed=4 + s, folds=5))
    if not light():
        parts += [tube("TICKLER CHAIN", "steel", [c + [2.1 - .4 * k, -s * .40, -.36], c + [1.2 - .3 * k, -s * (.75 + .06 * k), -.39], c + [.2 - .3 * k, -s * (.55 + .1 * k), -.39]], .022, by(5, 4, 3)) for k in range(4)]


def _mast(b, parts, lamps):
    """The gantry mast on the deckhouse's after end: two legs, a cross beam where the booms turn, a lattice pole with a ladder over it."""
    X, z = b.X, b.deckz
    m = by(18, 10, 5)
    x = X(10.95)
    for s in (1, -1):
        parts += [tube("MAST", INK, [(x, s * 1.62, z - .02), (x, s * 1.35, 4.0), (x - .2, s * .42, 10.4)], [.17, .16, .11], m), box("MAST FOOT", INK, (.62, .62, .03), (x, s * 1.62, z + .03), .006)]
        parts += [tube("MAST", INK, [(x - 2.0, s * 1.5, z), (x - .02, s * 1.35, 4.0)], .085, m)] if not light() else []
        parts.append(part("BOOM FOOT", INK, *H.arrays(H.side_prism([(X(BOOM[0]) - .55, 3.40), (X(BOOM[0]) + .24, 3.40), (X(BOOM[0]) + .24, 3.72), (X(BOOM[0]) - .55, 3.95)], s * BOOM[1] - .06, s * BOOM[1] + .06)), 28))
    parts += [cyl("MAST BEAM", INK, (x, -1.45, 4.0), (x, 1.45, 4.0), .13, m), cyl("MAST BEAM", INK, (x - .2, -.8, 10.4), (x - .2, .8, 10.4), .10, m), tube("MAST", INK, [(x - .2, 0, 10.4), (x - .2, 0, 13.6)], [.10, .05], m)]
    if not light():
        for k in range(6):                                                                        # bars between the legs: every second one slants
            q, r = 4.0 + 6.4 * k / 6, 4.0 + 6.4 * (k + 1) / 6
            y = lambda h: 1.35 - .93 * (h - 4.0) / 6.4                                            # noqa: E731
            xx = lambda h: x - .2 * (h - 4.0) / 6.4                                               # noqa: E731
            parts += [tube("MAST BAR", INK, [(xx(q), y(q), q), (xx(r), -y(r), r)], .038, by(8, 5, 4)), tube("MAST BAR", INK, [(xx(r), y(r), r), (xx(r), -y(r), r)], .034, by(8, 5, 4))]
        parts += F.ladder((x + .17, -1.0, 4.2), (x + .02, -.18, 12.4), .34)
        for s in (1, -1):
            parts += C.block((x - .2, s * .62, 10.05), .17, "gear", turn=(1, 0, 0))
            parts += [tube("STAY", "steel", [(x - .2, s * .5, 10.3), (X(17.5), s * 1.9, 6.3)], .010, 5), tube("STAY", "steel", [(x - .2, s * .5, 10.3), (X(1.25), s * 2.3, 4.0)], .010, 5)]
    _fishing_lights(parts, lamps, x - .2, 0, 12.35, "round_green", "round_white")
    with kit.at_level("near" if close() else "light"):
        lamps += [K.flood(parts, f"mast.{k}", (x - .32, s * .9, 6.9), (-1, .35 * s, -.9), .26, .18) for k, s in enumerate((1, -1))]


def _gallows(b, parts, f, high, half, mat=INK, shelf=False):
    """A frame over the stern: two legs, a round-cornered beam, stays ahead."""
    z = b.deckz
    x = b.X(f)
    parts.append(tube("GALLOWS", mat, F._soft([(x, half, z), (x - .12, half - .06, high), (x - .12, -half + .06, high), (x, -half, z)], .35), .13, by(16, 10, 5)))
    if not light():
        parts += F.both([tube("GALLOWS", mat, [(x + 1.7, half + .05, z), (x - .06, half - .03, high * .74)], .07, by(12, 8, 4)), box("MAST FOOT", mat, (.5, .5, .03), (x, half, z + .03), .005)])
        for s in (1, -1):
            parts += C.block((x - .15, s * (half - .7), high - .38), .20, "gear", turn=(1, 0, 0)) + C.block((x - .15, s * (half - 1.35), high - .34), .14, "gear", turn=(1, 0, 0))


CREW = {"stowed": ((7.9, 1.0, None, 200, "WALKING", "OFFSHORE", 1.80, 1), (4.0, -.7, None, 20, "STANDING", "OFFSHORE", 1.76, 2)),
        "towing": ((9.9, -1.9, None, 180, "OPERATOR", "OFFSHORE", 1.80, 1), (5.0, .6, None, 90, "STANDING", "OFFSHORE", 1.78, 0)),
        "hauling": ((9.9, -1.9, None, 180, "OPERATOR", "OFFSHORE", 1.80, 1), (6.8, 2.2, None, 90, "POINTING", "OFFSHORE", 1.78, 0), (6.0, -2.3, None, -90, "STANDING", "OFFSHORE", 1.74, 3))}


def trawler(v, b, parts, moves, lamps):
    V, T, tree = _hull(v, b, parts, FORE, FORE[0][0])
    C.marks(b, v, parts, tree, (22.7, 2.60), 1.50, .30, .14, (1.6, 13.0, 21.6))
    C.number(b, "HV 482", parts, tree, 20.0, 2.55, .42)
    _foredeck(b, parts, FORE)
    _mast(b, parts, lamps)
    _gallows(b, parts, 1.35, 4.0, 2.55)
    z = b.deckz + .05
    _winch(b, parts, 9.15, z, ((1.0, .66), (-1.0, .66), (1.95, .34), (-1.95, .34)))
    for s in (1, -1):
        _boom(v, b, parts, moves, s)
        parts += K.bitts((b.X(2.6), s * (b.on(1, 2.6)[0] - .42), z), 0, 1.0) + K.bitts((b.X(16.6), s * (b.on(1, 16.6)[0] - .36), z), 0, .9)
    parts += K.hatch((b.X(5.6), 0, z), 1.5, 1.3, .62, 0, "house", "house") + (K.manhole((b.X(3.2), 1.1, z), .30) + K.manhole((b.X(3.2), -1.1, z), .30) if not light() else [])
    # the pen where the catch is dropped, and its belt to the door
    if not light():
        q = b.X(7.6)
        for s in (1, -1):
            parts += [part("FISH PEN", "alu", *H.arrays(S.box((q - .75, q + .55), (s * 1.95 - .55, s * 1.95 + .55), (z, z + .52)) - S.box((q - .72, q + .52), (s * 1.95 - .52, s * 1.95 + .52), (z + .06, z + 2))), 30)]
    _deck_life(b, parts, 2.0, 4.6)
    if v.people == "crew":
        C.people(b, CREW[v.gear], parts)
    return V, T


def trawler_house(v, b, parts, moves, lamps):
    """A low deckhouse from the mast to the raised bow, the wheelhouse on top of its forward end."""
    X, z = b.X, b.deckz
    low = K.House([C.ring(b, z - .04, [(17.9, 2.30), (11.55, 2.30)]), C.ring(b, 3.34, [(17.9, 2.24), (11.55, 2.24)])], .10, .06)
    for k, f in enumerate((12.9, 14.5, 16.1)):                                                    # round windows, a door on either side aft
        for i, s in ((0, 1), (2, -1)):
            w = low.wall(0, i)
            u, q = C.spot(w, X(f), 2.30)
            a = np.linspace(0, C.TAU, by(18, 12, 8), endpoint=False)
            low.pane(0, i, 0, 0, 0, 0, shape=[(u + .17 * math.cos(t), q + .17 * math.sin(t)) for t in a], r=.02, rim=.045, stand=.016)
    aft = low.wall(0, 1)
    low.leaf(0, 1, aft.w * .27, .22, .72, 1.80, "door_deck", (.60, .86), title="Deckhouse door")
    low.corner_beads(0)
    if not light():
        low.bits += K.louvre(aft, aft.w * .56, 1.1, .7, .8) + K.wall_lamp(aft, aft.w * .27, 2.2) + K.hose_reel(aft, aft.w * .84, 1.0) + K.extinguisher(aft, aft.w * .44, 1.0)
        for i in (0, 2):
            low.bits += K.grab(low.wall(0, i), .4, low.wall(0, i).w - .4, 1.0, "railing") + K.wall_lamp(low.wall(0, i), low.wall(0, i).w * .5, 2.0) + K.wall_box(low.wall(0, i), low.wall(0, i).w * .30, .5, .4, .5, .14)
    moves.update(low.moves)
    parts += low.parts()
    parts.append(C.slab("HOUSE DECK", "deck", [(X(f), y) for f, y in ((11.35, -2.42), (17.6, -2.42), (17.6, 2.42), (11.35, 2.42))], 3.30, 3.37))
    for s in (1, -1):
        parts += K.rail([(X(11.5), s * 2.30, 3.37), (X(16.9), s * 2.30, 3.37)], .95, (.35, .67), 1.25, .021, "house")
        parts += K.raft((X(14.3), s * 1.62, 3.37), 0, 1.35, .33, "house", .30)
    parts += K.rail([(X(11.5), -.95, 3.37), (X(11.5), 2.30, 3.37)], .95, (.35, .67), 1.1, .021, "house")
    parts += F.ladder((X(11.42), -1.62, z + .05), (X(11.42), -1.62, 3.42), .42)
    # the wheelhouse
    c = K.House([C.ring(b, 3.30, [(21.0, 1.45), (20.2, 2.30), (16.9, 2.36)]), C.ring(b, 4.42, [(20.9, 1.40), (20.1, 2.22), (16.95, 2.28)]), C.ring(b, 5.55, [(21.30, 1.50), (20.45, 2.30), (16.85, 2.30)]),
                 C.ring(b, 5.92, [(21.36, 1.52), (20.5, 2.34), (16.8, 2.34)])], .06, .05, bands={1: "frit"})
    kw = dict(rim=.045, r=.09, stand=.018)
    c.panes(1, 5, 3, .15, .98, .10, .10, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .15, .98, .09, .1, **kw)
    for i in (1, 3):
        c.panes(1, i, 3, .15, .98, .12, .12, **kw)
    w = c.wall(1, 2)
    for u in (.10, .36, .64, .90):
        c.pane(1, 2, w.w * u - .42, .25, w.w * u + .42, .95, **kw)
    a = c.wall(0, 1)
    c.corner_beads(0)
    if not light():
        for i in (5, 0, 4):
            q = c.wall(1, i)
            c.bits += K.wiper(q, (q.w * .5, 1.08), (q.w * .5 + .10, .88), (q.w * .5 + .22, .32))
        c.bits += K.grab(c.wall(0, 1), .3, c.wall(0, 1).w - .2, .95, "railing") + K.grab(c.wall(0, 3), .2, c.wall(0, 3).w - .3, .95, "railing")
        for i in (1, 3):
            c.bits += K.sign(c.wall(0, i), c.wall(0, i).w * .4, .40, .3, .2, "white", "red")
    moves.update(c.moves)
    parts += c.parts()
    roof = K.ring_out(C.ring(b, 0, [(21.5, 1.56), (20.62, 2.42), (16.62, 2.42)]).outline, .02)
    parts.append(C.slab("ROOF", "house", roof, 5.90, 6.06, .06))
    parts += K.moulding([(*q, 5.92) for q in roof], .022, closed=True)
    C.bridge(b, parts, 16.9, 20.95, 2.25, 1.75, 4.05, 5.85, (.0, -1.0), 2.6, .55, 0.0 if v.helm == "yes" else None, table=True)
    # funnel, stairs up to her
    if not light():
        parts += [box("FUNNEL", "funnel", (.95, .85, 1.55), (X(13.1), 0, 4.14), .07), box("FUNNEL", "black", (1.0, .9, .10), (X(13.1), 0, 4.93), .03)] + [cyl("EXHAUST", "steel", (X(13.1) + q, .15, 4.9), (X(13.1) + q - .10, .15, 5.55), .085, 12) for q in (-.2, .15)]
        parts += K.cooler((X(15.9), 0, 3.37), 0) + K.hatch((X(15.0), -.2, 3.37), .7, .7, .2, 0, "house", "house")
        for s in (1, -1):
            parts += K.buoy((X(17.6), s * 2.42, 3.95), (0, s, 0), .32)
    else:
        parts += [box("FUNNEL", "funnel", (.95, .85, 1.6), (X(13.1), 0, 4.14), .07)]
    _roof_gear(b, parts, moves, lamps, 16.7, 21.4, 6.06, 18.3, 2.34)


# --------------------------------------------------------------------------------------------- the cutter's gear
def cutter(v, b, parts, moves, lamps):
    V, T, tree = _hull(v, b, parts, WHALE, WHALE[0][0])
    C.marks(b, v, parts, tree, (22.75, 2.50), 1.50, .28, .14, (1.6, 12.0, 21.6))
    C.number(b, "HV 63", parts, tree, 20.55, 2.40, .42)
    _foredeck(b, parts, WHALE)
    X, z = b.X, b.deckz + .05
    # two net drums, one behind and over the other, on the stern's gantry
    _gallows(b, parts, 1.15, 5.3, 2.45)
    n = by(30, 16, 7)
    for k, (f, h, r) in enumerate(((3.3, 2.0, .92), (5.9, 2.0, .80))):
        x, name = X(f), f"net_drum_{k + 1}"
        for s in (1, -1):
            parts += [cyl("DRUM FLANGE", "gear", (x, s * 1.62, h), (x, s * 1.67, h), 1.22, n, name, bevel=.01), part("DRUM STAND", "gear", *H.arrays(H.side_prism([(x - .7, z), (x + .7, z), (x + .2, h + .2), (x - .2, h + .2)], s * 1.80 - .05, s * 1.80 + .05)), 28)]
            parts += [tube("DRUM SPOKE", "gear", [(x, s * 1.70, h), (x + 1.18 * math.cos(a), s * 1.70, h + 1.18 * math.sin(a))], .03, by(6, 4, 3), name) for a in np.linspace(0, C.TAU, 8, endpoint=False)] if not light() else []
        full = r * (.62 if v.gear == "towing" else 1.0)
        parts += [C.bundle("NET ON DRUM", "net" if k == 0 else "net_warm", [(x, y, h) for y in np.linspace(-1.58, 1.58, 7)], [full * q for q in (.88, 1, .95, 1.03, .96, 1, .9)], name, 2 + k, 9, .09, by(36, 18, 7)), cyl("DRUM AXLE", "steel", (x, -1.95, h), (x, 1.95, h), .10, by(14, 8, 5), name)]
        moves[name] = Move((x, 0, h), (0, 1, 0), free=True, title=f"Net drum {k + 1}")
    # the trawl doors at her stern
    for s in (1, -1):
        y = s * 2.55
        out = v.gear == "towing"
        at = E([X(.02) - .34, y, 1.35]) if not out else E([X(.02) - .5, y * 1.12, .55])
        M = kit.m3.Manifold.hull_points(E([(q * .55, y_ * .10, h) for q, h in ((-.9, -.75), (-1.1, -.2), (-1.0, .75), (.9, .75), (1.1, 0), (.9, -.75)) for y_ in (-1, 1)]))
        parts.append(part("TRAWL DOOR", "gear", *H.arrays(M.rotate([0, 0, 90 if not out else 72 * s]).translate(at.tolist())), 28))
        if not light():
            parts += [box("TRAWL DOOR", "steel", (.10, 1.1, .16), at + [0, 0, -.76], .02), tube("CHAIN", "steel", [at + [.10, 0, .5], at + [.22, 0, .9], (X(1.05), s * 1.75, 4.9)], .018, 5)]
        parts += C.wires([(X(8.6), s * 1.05, 1.75), (X(1.05), s * 1.72, 5.0), at + [0, 0, .8]], .011, "dark", name="WARP")
        if out:
            parts += C.wires([at + [-.1, 0, -.2], at + [-7.5, s * 1.6, -2.4]], .012, "dark", name="WARP")
        parts += K.bitts((X(2.3), s * (b.on(1, 2.3)[0] - .40), z), 0, 1.0) + K.bitts((X(12.4), s * (b.on(1, 12.4)[0] - .36), z), 0, .9)
    if v.gear == "towing":                                                                       # the net runs off the drum over the stern
        parts += C.netting("NET", "net", [(X(3.0), 0, 2.55), (X(1.5), 0, 2.35), (X(.3), 0, 2.15), (X(-.6), 0, 1.2), (X(-2.0), 0, -.3)], [.55, .42, .40, .46, .55], seed=6, folds=9)
    _winch(b, parts, 8.6, z, ((1.05, .85), (-1.05, .85)))
    # a pole mast ahead of the house carries nothing heavy; the lattice boom amidships lands the catch
    x = X(11.6)
    parts += [tube("MAST", INK, [(x, 0, z), (x, 0, 9.6), (x, 0, 11.6)], [.17, .12, .05], by(18, 10, 5))]
    a = {"stowed": 14, "towing": 14, "landing": 32}[v.gear]
    A = E([x - .22, 0, 3.2])
    turn = 0 if v.gear != "landing" else 68
    d = E([-math.cos(math.radians(a)) * math.cos(math.radians(turn)), math.cos(math.radians(a)) * math.sin(math.radians(turn)), math.sin(math.radians(a))])
    tip = A + d * 6.6
    C.lattice(parts, A, tip, .36, .24, INK, .8, .032, "landing_boom", 3, (0, 0, 1), "BOOM")
    moves["landing_boom"] = Move((x, 0, 3.2), (0, 0, 1), "turn", -100, 100, title="Landing boom")
    parts += [cyl("BOOM HEEL", "gear", (x, 0, 3.0), (x, 0, 3.4), .24, by(18, 10, 5))]
    parts += C.wires([(x, 0, 9.4), tip], .010, name="TOPPING WIRE", node="landing_boom")
    parts += [tube("STAY", "steel", [(x, 0, 9.4), (X(f), y, h)], by(.010, .012, .02), by(5, 4, 3)) for f, y, h in ((1.1, 1.8, 5.3), (1.1, -1.8, 5.3), (18.5, 1.6, 6.7), (18.5, -1.6, 6.7))]
    if v.gear == "landing":
        parts += C.wires([tip, tip - [0, 0, 2.3]], .009, node="landing_boom")
        for k in range(4):
            parts += [q.moved(t=tip - [0, 0, 3.6 - .236 * k]) for q in _node(_fishbox((0, 0, 0), 20, ("crate_blue", "yellow")[k % 2]), "landing_boom")]
        parts += [tube("SLING", "orange", [tip - [0, 0, 2.3], tip - [q, .25 * s, 3.62]], .012, 5, "landing_boom") for q in (-.35, .35) for s in (1, -1)]
    _fishing_lights(parts, lamps, x, 0, 10.4, "round_green", "round_white")
    if not light():
        parts += F.ladder((x + .2, 0, 1.2), (x + .14, 0, 9.4), .32)
        lamps += [K.flood(parts, f"mast.{k}", (x - .2, s * .35, 7.4), (-1, .3 * s, -.9), .26, .18) for k, s in enumerate((1, -1))]
        parts += K.hatch((X(10.4), -1.55, z), 1.1, 1.1, .55, 0, "house", "house")
    _deck_life(b, parts, 6.4, 11.2, 1)
    if v.people == "crew":
        C.people(b, {"stowed": ((7.3, 1.3, None, 160, "WALKING", "OFFSHORE", 1.80, 1), (10.4, 1.8, None, 200, "STANDING", "OFFSHORE", 1.76, 2)), "towing": ((4.5, 2.3, None, 180, "STANDING", "OFFSHORE", 1.80, 1), (7.2, -2.2, None, 180, "OPERATOR", "OFFSHORE", 1.76, 2)),
                     "landing": ((9.6, 2.3, None, 120, "POINTING", "OFFSHORE", 1.80, 1), (7.4, 2.0, None, 80, "STANDING", "OFFSHORE", 1.76, 2))}[v.gear], parts)
    return V, T


def _node(parts, node):
    for p in parts:
        p.node = node
    return parts


def cutter_house(v, b, parts, moves, lamps):
    """One block over her whole breadth but the side decks, a taller wheelhouse on it, round panes low, square ones aft."""
    X, z = b.X, b.deckz
    c = K.House([C.ring(b, z - .04, [(20.2, 1.7), (19.4, 2.45), (13.1, 2.50)]), C.ring(b, 3.30, [(20.2, 1.66), (19.3, 2.38), (13.1, 2.42)])], .16, .06)
    for f in (14.4, 16.0, 17.6):
        for i in (1, 3):
            u, q = C.spot(c.wall(0, i), X(f), 2.35)
            c.pane(0, i, u - .28, q - .22, u + .28, q + .22, r=.10, rim=.05, stand=.016)
    a = c.wall(0, 2)
    c.leaf(0, 2, a.w * .30, .22, .72, 1.80, "door_deck", (.60, .86), title="Deckhouse door")
    c.pane(0, 2, a.w * .60, 1.30, a.w * .60 + .75, 1.85, r=.10, rim=.05, stand=.016)
    if not light():
        c.bits += K.wall_lamp(a, a.w * .30, 2.2) + K.hose_reel(a, a.w * .88, .9) + K.louvre(a, a.w * .07, 1.2, .45, .6)
        for i in (1, 3):
            c.bits += K.grab(c.wall(0, i), .3, c.wall(0, i).w - .3, .95, "railing") + K.wall_box(c.wall(0, i), c.wall(0, i).w * (.12 if i == 1 else .84), .5, .4, .5, .14)
    c.corner_beads(0)
    moves.update(c.moves)
    parts += c.parts()
    parts.append(C.slab("HOUSE DECK", "deck", [(X(f), y) for f, y in ((12.4, -2.60), (19.5, -2.60), (20.45, -1.75), (20.45, 1.75), (19.5, 2.60), (12.4, 2.60))], 3.26, 3.33))
    if not light():
        parts += F.both([K.cyl("PILLAR", "house", (X(12.55), 2.45, z), (X(12.55), 2.45, 3.28), .05, 10)])
    w = K.House([C.ring(b, 3.28, [(18.95, 1.2), (18.1, 2.05), (14.6, 2.10)]), C.ring(b, 4.62, [(18.95, 1.15), (18.05, 1.98), (14.6, 2.02)]), C.ring(b, 5.72, [(19.35, 1.22), (18.38, 2.05), (14.35, 2.05)]),
                 C.ring(b, 6.02, [(19.40, 1.24), (18.42, 2.08), (14.30, 2.08)])], .05, .05, bands={1: "frit"})
    kw = dict(rim=.045, r=.09, stand=.018)
    w.panes(1, 5, 3, .16, .96, .08, .10, **kw)
    for i in (0, 4):
        w.panes(1, i, 1, .16, .96, .10, .1, **kw)
    for i in (1, 3):
        w.panes(1, i, 3, .16, .96, .12, .14, **kw)
    a = w.wall(1, 2)
    w.panes(1, 2, 3, .16, .96, .16, .14, **kw)
    if not light():
        for i in (5, 0, 4):
            q = w.wall(1, i)
            w.bits += K.wiper(q, (q.w * .5, 1.06), (q.w * .5 + .08, .86), (q.w * .5 + .18, .32))
        for i in (1, 3):
            w.bits += K.sign(w.wall(0, i), w.wall(0, i).w * .5, .7, .3, .2, "white", "green") + K.grab(w.wall(0, i), .2, w.wall(0, i).w - .2, 1.05, "railing")
    parts += w.parts()
    roof = C.ring(b, 0, [(19.55, 1.30), (18.52, 2.18), (14.1, 2.18)]).outline
    parts.append(C.slab("ROOF", "house", roof, 6.0, 6.16, .06))
    C.bridge(b, parts, 14.6, 18.95, 1.95, 1.55, 4.25, 5.96, (0.0, .95), 2.1, .5, 0.0 if v.helm == "yes" else None, table=True)
    for s in (1, -1):
        parts += K.rail([(X(12.55), s * 2.48, 3.33), (X(19.3), s * 2.48, 3.33)], .95, (.35, .67), 1.25, .021, "house")
        parts += K.buoy((X(16.6), s * 2.14, 3.95), (0, s, 0), .32)
    parts += K.rail([(X(12.55), -2.48, 3.33), (X(12.55), 1.3, 3.33)], .95, (.35, .67), 1.2, .021, "house", low=False)
    parts += K.raft((X(13.4), 1.35, 3.33), 90, 1.3, .32, "house", .28) + F.ladder((X(12.42), 1.9, z + .05), (X(12.42), 1.9, 3.4), .42)
    if not light():
        parts += [box("FUNNEL", "funnel", (.8, .9, 1.5), (X(13.6), -1.3, 4.05), .07), box("FUNNEL", "black", (.85, .95, .1), (X(13.6), -1.3, 4.82), .03), cyl("EXHAUST", "steel", (X(13.6), -1.3, 4.8), (X(13.5), -1.3, 5.45), .10, 12)]
    _roof_gear(b, parts, moves, lamps, 14.2, 19.45, 6.16, 16.2, 2.08, 3.0)


INDOORS = C.indoors
SHIPS = {"trawler": (24, 31), "cutter": (23, 30)}
PEOPLE = pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5)))
HELM = pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House")
_FAR = (("BULWARK", "hull", 0, 17.6, 3.5, .9, 2.0), ("HULL BOW", "hull", 17.6, 23.6, 2.9, 1.0, 3.9), ("HULL BOW", "hull", 23.6, 26.2, 1.0, 2.0, 4.6))
MODULES = (
    C.hull("trawler_hull", "Trawler: raised bow, mast with two booms, trawl winch", TRAWLER, trawler, lambda v: (.2, .5, {"stowed": .4, "towing": 11.5, "hauling": 9.0}[v.gear], 17.0, .02), ((.9, 1.9, -2.8, 2.8, .9, 4.1), (8.3, 11.4, -2.4, 2.4, .9, 14)),
           (*_FAR, ("MAST", "house", 10.6, 11.1, .3, .9, 13.4)), True, SHIPS["trawler"], limits=(100900, 37400, 4000),
           fields=(pick("gear", "Her nets", (("stowed", "Booms up, beams on deck"), ("towing", "Towing: booms out, nets under water", .7), ("hauling", "Hauling: beams at the booms' ends", .7)), "Hull"), PEOPLE)),
    C.house("trawler_house", "Deckhouse with the wheelhouse on its forward end", TRAWLER, trawler_house, (11.55, 21.4), 5.0, TRAWLER.deck,
            ((11.4, 17.9, -2.5, 2.5, .9, 4.4), (16.6, 21.5, -2.45, 2.45, 3.3, 6.2), (16.8, 21.4, -2.4, 2.4, 6.1, 7.0), (17.9, 19.3, -1.0, 1.0, 7.0, 13.3), (12.4, 13.7, -.5, .5, 4.4, 5.7)), 19, (20.3, 5.35),
            (("HOUSE", "house", 11.6, 21.0, 2.3, .9, 4.4), ("GLASS BAND", "frame", 16.9, 21.1, 2.28, 4.45, 5.5), ("HOUSE", "house", 16.8, 21.3, 2.35, 5.5, 6.05), ("MAST", "house", 18.2, 18.4, .3, 6.05, 9.6)), SHIPS["trawler"], (9.85, 13.5), (HELM,), True,
            ((18.4, .8, 5.7, 40), (20, -.8, 5.7, 40), (14, 0, 3.1, 40)), limits=(58800, 20000, 1800)),
    C.hull("cutter_hull", "Cutter: whaleback bow, two net drums, trawl doors at the stern", CUTTER, cutter, lambda v: ({"towing": 8.2}.get(v.gear, .9), .6, 1.2 if v.gear != "landing" else 3.2, 12.0, .02), ((.4, 9.5, -2.6, 2.6, .9, 5.4), (11.3, 12.0, -.4, .4, .9, 12)),
           (*_FAR, ("MAST", "house", 11.5, 11.8, .15, .9, 11.4), ("DRUM", "net", 2.4, 6.8, 1.6, 1.1, 3.0)), True, SHIPS["cutter"], limits=(74800, 30900, 3100),
           fields=(pick("gear", "Her nets", (("stowed", "On the drums"), ("towing", "A net going out over the stern", .7), ("landing", "Landing the catch", .7)), "Hull"), PEOPLE)),
    C.house("cutter_house", "House over her breadth, a tall wheelhouse on it", CUTTER, cutter_house, (13.1, 20.2), 5.0, CUTTER.deck,
            ((12.4, 20.4, -2.6, 2.6, .9, 4.35), (14.1, 19.5, -2.3, 2.3, 4.3, 6.2), (14.2, 19.4, -2.2, 2.2, 6.1, 7.1), (15.8, 17.2, -1.0, 1.0, 7.1, 12.6), (13.1, 14.1, -1.85, -.8, 4.3, 5.6)), 18, (18.2, 5.5),
            (("HOUSE", "house", 13.1, 20.0, 2.45, .9, 4.6), ("GLASS BAND", "frame", 14.6, 19.0, 2.0, 4.6, 5.7), ("HOUSE", "house", 14.3, 19.4, 2.1, 5.7, 6.15), ("MAST", "house", 16.1, 16.3, .3, 6.1, 9.1)), SHIPS["cutter"], (7.1, 10.5), (HELM,), True,
            ((15.8, .8, 5.8, 40), (17.8, -.8, 5.8, 40), (15.5, 0, 3.1, 40)), limits=(46800, 16200, 1700)),
)
