"""Boats of rivers and canals (task 0892f): a tour boat under a long glass roof, a houseboat, a ferry for a river with a flap at either end, a fire boat with her monitors.
Sizes: ``_craft.Draft``; ``tasks/0892/REF-boats.md`` (f) says where they come from."""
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


def crowd(b, parts, places, k=1):
    """People in ``places`` = [(f, y, z, turn, pose)], every one dressed otherwise; ``k`` = every k-th place."""
    C.people(b, [(f, y, z, turn, pose, "OFFICE", 1.62 + .045 * ((i * 7) % 5), i) for i, (f, y, z, turn, pose) in enumerate(places) if i % k == 0], parts)


# --------------------------------------------------------------------------------------------- the tour boat
TOUR = Draft((18.2, 4.30, 1.58, .78), C.barge(18.2, 4.30, .80, .78, 4.4, 2.6, .42, .80, sheer=.16), (5.0, 11.5), (.6, 2.6), 33.0, None, (1.05, 0, -.40, .27))
AISLE = .06                                               # the floor inside, above the water


def tour_boat(v, b, parts, moves, lamps):
    X = b.X
    inside = S.box((X(3.05), X(14.35)), (-b.Y(1.78), b.Y(1.78)), (AISLE, 9)) + S.box((X(2.0), X(3.10)), (-.55, .55), (AISLE + .26, 9))
    got, V, T, tree = C.hull_parts(b, [(inside, "gel_house", "plank")], hull="gel", deck="gel_deck", z=.5, angle=30)
    parts += got
    parts += F.both([C.carry("BAND", "gel_band", b.rim(.35, 17.9, by(44, 24, 9), 1, -.004, -.20), [(-.004, -.035), (.003, -.035), (.003, .035), (-.004, .035)])]) if not light() else []
    f = np.linspace(.2, 17.95, by(46, 28, 10))
    parts += F.both(K.strip([(X(q), b.on(1, q)[0], b.on(1, q)[1] - .055) for q in f], .055, .10, 9, "black", flats=None))
    # benches on either side of an aisle, two to a table
    n = b.n(7, 3.4, 13.4, 3)
    at = np.linspace(X(3.75), X(13.35), n)
    d = (at[1] - at[0]) if n > 1 else 1.4
    seats = []
    for i, x in enumerate(at):
        for s in (1, -1):
            wall = float(np.interp(b.f(x) + .8, [2.95, 14.3, 15.45], [1.86, 1.62, .62])) * b.Y(1.0)
            y = s * min(1.18, wall - .70)                                                              # room for elbows beside the glass
            if light():
                parts.append(box("BENCH", "cushion", (.9, 1.0, .45), (x, y, AISLE + .24), 0))
                continue
            for q, way in ((-.50, 1), (.50, -1)):                                                     # facing each other over the table
                parts += [box("BENCH", "varnish", (.40, 1.02, .08), (x + q, y, AISLE + .40), .02), box("BENCH LEG", "varnish", (.30, .05, .38), (x + q, y - s * .44, AISLE + .19), .01), box("BENCH SEAT", "red", (.38, .98, .05), (x + q, y, AISLE + .455), .02),
                          box("BENCH BACK", "varnish", (.05, 1.02, .52), (x + q - way * .21, y, AISLE + .72), .02)]
                seats += [(b.f(x + q - way * .02), y + e, AISLE, 0 if way > 0 else 180, "SITTING") for e in (.24, -.24)]
            parts += [box("TABLE", "varnish", (.42, .92, .035), (x, y, AISLE + .74), .012), cyl("TABLE", "chrome", (x, y, AISLE), (x, y, AISLE + .73), .03, 10)]
    if v.people != "none" and not light():
        fine = close()
        with kit.at_level("near"):                                                                    # behind glass nobody counts fingers
            crowd(b, parts, seats[::1 if v.people == "full" else 3], (1 if fine else 4) if v.people == "full" else 1)
        C.people(b, ((1.5, -.6, None, 160, "STANDING", "OFFICE", 1.78, 3),), parts)
    # aft deck: a bench round the stern, rails, a life raft; mooring gear
    parts += K.rail(b.round(.35, by(20, 12, 6), d=.12)[:1].tolist() and [(X(2.9), b.Y(1.88), .84), (X(1.1), b.Y(1.78), .83), (X(.18), b.Y(1.45), .82), (X(.18), -b.Y(1.45), .82), (X(1.1), -b.Y(1.78), .83), (X(2.9), -b.Y(1.88), .84)], .95, (.33, .66), 1.1, .017, "chrome")
    if not light():
        for s in (1, -1):
            parts += [box("DECK SEAT", "varnish", (1.7, .38, .05), (X(1.5), s * 1.45, 1.24), .015), box("DECK SEAT", "gel_house", (1.6, .30, .40), (X(1.5), s * 1.45, 1.02), .02)]
            for q in (.55, 15.9):
                parts += F.cleat((X(q), s * (b.on(1, q)[0] - .14), b.on(1, q)[1] + .01), 0, "steel")
        parts += K.coil((X(16.4), .3, b.deck(16.4) + .01), .20, 5, .02, "rope", 2) + K.raft((X(.62), 0, .84), 90, 1.0, .25, "house", .2) + C.flag((X(.10), 0, .82), 1.2)
        for q in (4.2, 8.2, 12.4):
            parts += C.ball_fender((X(q), b.side(q, .4) + .15, .34), .11, .55, "fender", .4) if v.people != "full" else []
    C.marks(b, v, parts, tree, (14.6, .33), .52, .20, .11)
    return V, T


def tour_house(v, b, parts, moves, lamps):
    """One long room of glass: panes from the seat's edge to the roof, glass in the roof too; the skipper sits at its front with the head out of a hatch or under it."""
    X, y = b.X, 1.86
    c = K.House([C.ring(b, .76, [(15.45, .62), (14.3, 1.62), (2.95, y)]), C.ring(b, 1.02, [(15.35, .61), (14.22, 1.60), (2.95, y - .02)]), C.ring(b, 1.92, [(14.05, .56), (13.2, 1.46), (3.10, y - .18)]), C.ring(b, 1.99, [(13.95, .55), (13.15, 1.44), (3.14, y - .20)])],
                .16, .07, "gel_house", "gel_house", bands={1: "frit"})
    kw = dict(rim=.028, r=.07, stand=.008, glass="clear")
    c.panes(1, 5, 2, .05, .86 * c.wall(1, 5).h, .05, .06, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .05, c.wall(1, i).h - .06, .08, .1, **kw)
    n = b.n(8, 3, 13.5, 4)
    for i in (1, 3):
        c.panes(1, i, by(n, n, max(3, n // 2)), .05, c.wall(1, i).h - .06, .06, .055, **kw)
    aft = K.face((X(3.0), y - .06, .78), (0, -1, 0), (0, 0, 1), 2 * (y - .06), 1.2)
    c.pane(aft, None, .12, .30, 1.12, 1.08, **kw)
    c.pane(aft, None, 2 * (y - .06) - 1.12, .30, 2 * (y - .06) - .12, 1.08, **kw)
    c.leaf(aft, None, y - .06, .03, .74, 1.12, "door_aft", (.30, .90), title="Door to the after deck")
    moves.update(c.moves)
    parts += c.parts()
    # glass in the roof: long panes on either side of a spine with the hatches
    m = b.n(6, 3.6, 12.6, 3)
    x = np.linspace(X(3.55), X(12.75), m + 1)
    for a, e in zip(x, x[1:]) if not light() else ():
        for s in (1, -1):
            q = [(a + .05, s * .42), (e - .05, s * .42), (e - .05, s * 1.20), (a + .05, s * 1.20)]
            parts.append(C.slab("ROOF GLASS", "frit", kit.rounded(q, .06, 3), 2.10, 2.165, .008))
    if light():
        parts.append(box("ROOF GLASS", "frit", (X(12.7) - X(3.6), 2.4, .03), (X(8.15), 0, 2.15), 0))
    # the skipper's place: a windscreen over the roof, wheel, chair
    parts += [box("HELM", "varnish", (.42, .90, .82), (X(13.35), 0, AISLE + .42), .05)] if not light() else []
    if not light():
        parts += F.turned(F.wheel((0, 0, 0), .24, 25), t=(X(13.05), 0, AISLE + .92)) + K.chair((X(12.45), 0, AISLE), 0, .85) + [box("SCREEN", "screen", (.03, .30, .20), (X(13.25), .28, AISLE + .98), .01)]
        parts += F.horn((X(13.0), .7, 2.05)) + [tube("ROOF RAIL", "chrome", F._soft([(X(3.5), s * 1.42, 2.02), (X(3.6), s * 1.42, 2.12), (X(12.6), s * 1.36, 2.12), (X(12.7), s * 1.36, 2.02)], .06), .012, 6) for s in (1, -1)]
        if v.helm == "yes":
            parts += C.folk((X(12.50), 0, AISLE), 0, "SITTING", 1.76, 1)
    parts += [tube("LAMP POST", "gel_house", [(X(12.0), 0, 2.08), (X(11.95), 0, 2.50)], .02, by(8, 6, 4))]
    with kit.at_level("close" if close() else "light"):
        lamps += [F.nav(parts, "masthead", "masthead", (X(11.95) + .03, 0, 2.44), d=.07, h=.08), F.nav(parts, "side.L", "side_red", (X(13.0), 1.52, 1.97), d=.07, h=.08), F.nav(parts, "side.R", "side_green", (X(13.0), -1.52, 1.97), d=.07, h=.08),
                  F.nav(parts, "stern", "stern", (X(3.02), .7, 2.02), (-1, 0, 0), d=.07, h=.08), F.nav(parts, "anchor", "round_white", (X(11.95), 0, 2.56), d=.06, h=.08)]
        p, mv = F.search(parts, "search", (X(14.0), 0, 2.02), .09)
    lamps.append(p)
    moves.update(mv)


# --------------------------------------------------------------------------------------------- the houseboat
TUB = Draft((17.0, 5.40, 1.62, .98), tuple(tuple((f, y, z) for f, y, z in q) for q in (
    ((0, 0, .66), (17.0, 0, .66)), ((0, 2.66, .64), (.12, 2.70, .64), (16.88, 2.70, .64), (17.0, 2.66, .64)), ((0, 2.66, .10), (.12, 2.70, .10), (16.88, 2.70, .10), (17.0, 2.66, .10)),
    ((.0, 2.64, -.90), (.14, 2.69, -.90), (16.86, 2.69, -.90), (17.0, 2.64, -.90)), ((.05, 2.58, -.98), (16.95, 2.58, -.98)), ((.05, 0, -.98), (16.95, 0, -.98)))), (6.0, 10.0), (.3, 2.6), 52.0)
FLOOR = .80


def houseboat(v, b, parts, moves, lamps):
    X = b.X
    got, V, T, tree = C.hull_parts(b, (), hull="hull", deck="plank", z=.4, angle=30)
    parts += got
    # timber fenders and mooring rings
    for z in (.44, .12):
        P = [(X(.0) - .02, 2.70, z), (X(17.0) + .02, 2.70, z)]
        parts += [box("FENDER BEAM", "plank", (P[1][0] - P[0][0], .10, .14), (0, s * (b.Y(2.70) + .045), z), .02) for s in (1, -1)]
    parts += [box("FENDER BEAM", "plank", (.10, 2 * b.Y(2.70) + .18, .14), (X(f) + q, 0, .44), .02) for f, q in ((0, -.045), (17.0, .045))]
    if light():
        return V, T
    for f in (.8, 16.2):
        for s in (1, -1):
            parts += F.bitts((X(f), s * b.Y(2.42), .66), 0, .26, .05, "gear") + K.coil((X(f) + (.5 if f < 8 else -.5), s * b.Y(2.40), .665), .16, 4, .018, "rope", int(f) + s + 1)
    # the terrace aft: table, chairs, a parasol, pots; bicycles against the rail; a gangway to the quay
    R = [(X(2.9), -b.Y(2.55), .66), (X(.15), -b.Y(2.55), .66), (X(.15), b.Y(1.2), .66)]
    parts += K.rail(R, .95, (.33, .66), 1.25, .019, "house")
    tx, ty = X(1.45), -.75
    parts += [cyl("TABLE", "varnish", (tx, ty, 1.36), (tx, ty, 1.40), .48, 26, bevel=.01), cyl("TABLE", "frame", (tx, ty, .66), (tx, ty, 1.36), .035, 10), cyl("TABLE", "frame", (tx, ty, .66), (tx, ty, .69), .24, 18)]
    for a in (20, 140, 260):
        c = E([tx + .86 * math.cos(math.radians(a)), ty + .86 * math.sin(math.radians(a)), .66])
        parts += F.turned([box("CHAIR", "varnish", (.42, .42, .04), (0, 0, .45), .015), box("CHAIR", "varnish", (.04, .42, .42), (-.20, 0, .70), .015)] + [tube("CHAIR", "frame", [(x, y, 0), (x, y, .44)], .013, 6) for x in (-.18, .18) for y in (-.18, .18)], z=a + 180, t=c)
    if v.people == "home":
        for a, k in ((20, 1), (140, 2)):
            parts += C.folk((tx + .84 * math.cos(math.radians(a)), ty + .84 * math.sin(math.radians(a)), .66), a + 180, "SITTING", 1.64 + .1 * k, k + 1)
    if v.shade == "up":
        parts += [cyl("PARASOL", "varnish", (tx, ty, .66), (tx, ty, 3.05), .024, 10)] + C.arch("PARASOL", "sail", [[(tx + r * math.cos(t), ty + r * math.sin(t), z) for t in np.linspace(0, C.TAU, by(17, 11, 7))] for r, z in ((.02, 3.02), (.7, 2.88), (1.35, 2.66))], .008)
    for k, (f, y) in enumerate(((.55, 2.2), (1.1, 2.32), (2.6, 2.3), (15.9, 1.6), (16.3, -1.7))):
        parts += pot((X(f), b.Y(y), .66), .20 + .04 * (k % 3), .55 + .18 * (k % 2), k)
    parts += bicycle((X(2.1), -b.Y(2.30), .66), 4) + (bicycle((X(1.95), -b.Y(2.12), .66), -5, "red") if close() else [])
    g = X(3.6)
    parts += [box("GANGWAY", "plank", (.80, 2.3, .06), (g, b.Y(2.70) + 1.08, .74), .01)] + [tube("GANGWAY RAIL", "house", F._soft([(g + q, b.Y(2.72), .76), (g + q, b.Y(2.72), 1.66), (g + q, b.Y(2.70) + 2.15, 1.66), (g + q, b.Y(2.70) + 2.15, .76)], .08), .018, 8) for q in (-.38, .38)] if v.gangway == "out" else []
    C.marks(b, v, parts, tree, (14.0, .285), None, .14)
    return V, T


def pot(at, r, h, k=0):
    """A pot with a plant: leaves as a rough ball."""
    x, y, z = at
    rng = np.random.default_rng(k + 5)
    out = [kit.revolve("FLOWER POT", "brick", [(.001, 0), (r * .72, 0), (r, r * 1.5), (r * .9, r * 1.5), (r * .85, r * 1.35), (.001, r * 1.35)], by(18, 10, 5), "z", 40).moved(t=at)]
    n = by(46, 18, 0)
    V, T = [], []
    for _ in range(n):                                                                                # single leaves: a blade each, both sides
        d = rng.normal(size=3)
        d[2] = abs(d[2]) + .35
        d /= np.linalg.norm(d)
        q = E([x, y, z + r * 1.4]) + d * h * rng.uniform(.45, 1.0)
        s = np.cross(d, [.3, .2, 1]) * .055
        e = d * .15 + E([0, 0, -.04])
        i = len(V)
        V += [q - e, q + s, q + e, q - s]
        T += [(i, i + 1, i + 2), (i, i + 2, i + 3), (i + 2, i + 1, i), (i + 3, i + 2, i)]
        V += [E([x, y, z + r * 1.3]), E([x, y, z + r * 1.3]) + s * .12, q]
        T += [(i + 4, i + 5, i + 6), (i + 6, i + 5, i + 4)]
    if V:
        V, T = E(V), E(T)
        out.append(part("PLANT", "leaf", V[T].reshape(-1, 3), np.arange(3 * len(T)).reshape(-1, 3), 0))
    return out


def bicycle(at, lean=5, mat="black"):
    n, r = by(30, 14, 6), .34
    a = np.linspace(0, C.TAU, n, endpoint=False)
    out = []
    for x in (-.53, .53):
        out.append(tube("BICYCLE", "rubber", [(x + r * math.cos(t), 0, r + .015 + r * math.sin(t)) for t in a], .018, by(8, 5, 3), closed=True))
        out += [tube("BICYCLE", "steel", [(x + r * math.cos(t), 0, r + .015 + r * math.sin(t)), (x - r * math.cos(t), 0, r + .015 - r * math.sin(t))], .0025, 3) for t in np.linspace(0, math.pi, by(8, 3, 1), endpoint=False)]
    t = lambda *P, r=.015: tube("BICYCLE", mat, list(P), r, by(8, 5, 3))                                 # noqa: E731
    hub, seat, head, crank, front = (-.53, 0, .355), (-.20, 0, .86), (.36, 0, .92), (-.08, 0, .30), (.53, 0, .355)
    out += [t(hub, crank), t(hub, seat), t(crank, seat), t(crank, head), t((-.17, 0, .74), (.33, 0, .84)), t(head, front), t(head, (.32, 0, 1.05)), t((.18, .28, 1.05), (.32, .10, 1.08), (.32, -.10, 1.08), (.18, -.28, 1.05)), box("SADDLE", "black", (.25, .15, .06), (-.24, 0, .92), .02)]
    return F.turned(out, x=lean, t=at)


def houseboat_house(v, b, parts, moves, lamps):
    """Timber walls, big windows, a flat roof one can walk on: solar panels, a flue, a light over the stairs."""
    X, y, z0, z1 = b.X, 2.18, .60, 3.22
    wall = {"timber": "plank", "dark": "canvas", "painted": "house"}[v.wall]
    c = K.House([C.ring(b, z0, [(15.6, y), (3.1, y)], .02), C.ring(b, z1, [(15.6, y), (3.1, y)], .02)], .05, .02, wall, "house")
    kw = dict(rim=.055, r=.015, stand=.016, mat="frame")
    n = b.n(5, 3.1, 15.6, 3)
    for i in (0, 2):
        w = c.wall(0, i)
        at = (np.arange(n) + .5) * w.w / n
        for k, u in enumerate(at):
            wide = (.80, .52, .95, .48, .80, .6)[k % 6]
            low = (.35, 1.05, .35, 1.25, .35, .35)[k % 6]
            c.pane(0, i, u - wide, low, u + wide, 2.35, **kw)
            if wide > .7:
                c.bits += [box("GLAZING BAR", "frame", (.05, .05, 2.35 - low), tuple(w.space(np.array([u, (low + 2.35) / 2]))), .008)] if not light() else []
    a, f = c.wall(0, 1), c.wall(0, 3)
    c.leaf(0, 1, a.w * .30, .10, .88, 2.12, "door_terrace", (.12, .92), title="Terrace door")
    c.pane(0, 1, a.w * .48, .16, a.w * .92, 2.30, **kw)
    c.pane(0, 3, f.w * .12, .9, f.w * .46, 2.25, **kw)
    c.pane(0, 3, f.w * .54, .9, f.w * .88, 2.25, **kw)
    if not light():
        c.bits += K.wall_lamp(a, a.w * .12, 2.0) + K.wall_box(a, a.w * .965, 1.3, .22, .32, .10, "white")
    moves.update(c.moves)
    parts += c.parts()
    if not light() and v.wall == "timber":                                                            # the boards: thin strips that throw a shadow
        for s in (1, -1):
            for q in np.arange(z0 + .18, z1 - .1, by(.17, .34, 1)):
                parts.append(box("BOARD EDGE", "plank", (X(15.6) - X(3.1) + .02, .012, .014), ((X(15.6) + X(3.1)) / 2, s * (y + .004), q), 0)) if q < z0 + .30 or q > 2.98 else None
    R = [(X(15.95), -y - .32), (X(15.95), y + .32), (X(2.45), y + .32), (X(2.45), -y - .32)]
    parts += [C.slab("ROOF", "house", R, z1 - .02, z1 + .22, .02), C.slab("ROOF FELT", "grit", H.inset(R, .10), z1 + .20, z1 + .235)]
    m = b.n(6, 6.5, 13.5, 3)
    if v.roof != "bare":
        for x in np.linspace(X(6.6), X(12.8), m):
            for s in (1, -1):
                got = [box("SOLAR PANEL", "frit", (1.0, 1.62, .035), (0, 0, 0), .004), box("SOLAR FRAME", "alu", (1.03, 1.65, .028), (0, 0, -.006), .004)] + ([box("SOLAR LINE", "steel", (.006, 1.6, .002), (q, 0, .0185), 0) for q in np.linspace(-.42, .42, 6)] + [box("SOLAR LINE", "steel", (.98, .006, .002), (0, q, .0185), 0) for q in np.linspace(-.7, .7, 5)] if close() else [])
                parts += F.turned(got, y=-12, t=(x, s * 1.05, z1 + .38)) + ([box("SOLAR FOOT", "alu", (.04, 1.5, .24), (x - .44, s * 1.05, z1 + .33), 0)] if not light() else [])
    parts += [cyl("FLUE", "steel", (X(14.4), .9, z1 + .2), (X(14.4), .9, z1 + 1.15), .09, by(18, 10, 5)), cyl("FLUE", "steel", (X(14.4), .9, z1 + 1.22), (X(14.4), .9, z1 + 1.27), .15, by(18, 10, 5), r2=.05)]
    if not light():
        parts += C.hatch_glass((X(5.4), .4, z1 + .24), .9, .9, h=.16) + K.whip((X(14.9), -1.2, z1 + .2), 1.6, (0, 0), .012)
        parts += [pot((X(3.2), s * 1.9, z1 + .235), .2, .6, 9 + s) for s in (1, -1)][0]
        parts += [tube("CURTAIN", "sail", [(X(f), s * (y - .10), z) for z in (1.0, 2.9)], .10, 9, flat=.4) for f in (4.2, 9.0, 14.6) for s in (1, -1)]
        parts += [box("INSIDE FLOOR", "plank", (X(15.5) - X(3.2), 2 * y - .1, .02), ((X(15.5) + X(3.2)) / 2, 0, .70), 0), box("TABLE", "varnish", (1.6, .8, .05), (X(10.0), .3, 1.45), .01), box("SETTEE", "cushion", (.9, 2.2, .75), (X(6.2), -.6, 1.05), .08), box("KITCHEN", "white", (2.4, .6, .92), (X(12.6), -1.75, 1.16), .02)]
    with kit.at_level("close" if close() else "light"):
        lamps += [F.nav(parts, "anchor", "round_white", (X(2.7), 2.2, z1 + .30), d=.07, h=.09)]


# --------------------------------------------------------------------------------------------- the river ferry
FERRY = Draft((24.0, 9.0, 1.62, .72), tuple(tuple((f, y, z) for f, y, z in q) for q in (
    ((0, 0, .98), (24.0, 0, .98)), ((0, 3.9, .90), (1.2, 4.42, .90), (2.4, 4.50, .90), (21.6, 4.50, .90), (22.8, 4.42, .90), (24.0, 3.9, .90)), ((.10, 3.86, .45), (1.3, 4.40, .45), (2.5, 4.49, .45), (21.5, 4.49, .45), (22.7, 4.40, .45), (23.9, 3.86, .45)),
    ((.9, 3.74, -.05), (2.1, 4.34, -.30), (3.6, 4.46, -.50), (20.4, 4.46, -.50), (21.9, 4.34, -.30), (23.1, 3.74, -.05)), ((1.3, 3.70, -.22), (2.6, 4.20, -.50), (4.0, 4.30, -.72), (20.0, 4.30, -.72), (21.4, 4.20, -.50), (22.7, 3.70, -.22)),
    ((1.3, 0, -.22), (2.6, 0, -.50), (4.0, 0, -.72), (20.0, 0, -.72), (21.4, 0, -.50), (22.7, 0, -.22)))), (8.0, 16.0), (2.5, 21.5), 88.0, None, None)
LANE = 2.75                                               # half of the way for cars


def car(at, turn=0.0, mat="box", k=0):
    """A small family car of no make at all."""
    out = []
    low = [(-2.02, .34), (-1.98, .62), (-1.90, .88), (-.95, .96), (.95, .94), (1.75, .80), (2.02, .62), (2.05, .34)]
    top = [(-1.78, .90), (-1.30, 1.42), (-.95, 1.47), (.15, 1.46), (1.05, .93)]
    M = m3.CrossSection([kit.rounded(C.ccw(low), .10, by(5, 3, 1))]).extrude(1.76).rotate([90, 0, 0]).translate([0, .88, 0])
    for x in (-1.25, 1.25):
        M = M - m3.Manifold.cylinder(2.2, .36, .36, by(26, 14, 7), True).rotate([90, 0, 0]).translate([x, 0, .32])
    half = lambda z: .84 if z < 1 else .62 + .02 * (z < 1.45)                                         # noqa: E731
    P = [(x, s * half(z), z) for x, z in top for s in (1, -1)]
    cab = m3.Manifold.hull_points(E(P, float))
    out += [C.plain(M, "CAR", mat, 40), C.plain(cab, "CAR", mat, 40)]
    # its glass: two panes a side with the pillars between them, windscreen and rear window with the roof's edge round them
    wide = m3.Manifold.hull_points(E([(x, y * 1.010, z) for x, y, z in P], float))
    for q in ([(-1.46, .99), (-1.17, 1.385), (-.90, 1.40), (-.37, 1.40), (-.37, .99)], [(-.27, .99), (-.27, 1.40), (.12, 1.39), (.86, .99)]):
        M = m3.CrossSection([kit.rounded(C.ccw(q), .05, by(4, 2, 1))]).extrude(2.4).rotate([90, 0, 0]).translate([0, 1.2, 0])
        out.append(C.plain(wide ^ M, "CAR GLASS", "frit", 40))
    long = m3.Manifold.hull_points(E([(x + .012 * np.sign(x), y * .90, z - .010) for x, y, z in P], float))
    out.append(C.plain((long ^ S.box((-3, 3), (-2, 2), (1.0, 1.385))) - S.box((-1.30, .32), (-2, 2), (0, 3)), "CAR GLASS", "frit", 40))
    for x in (-1.25, 1.25):
        for s in (1, -1):
            out.append(cyl("CAR WHEEL", "rubber", (x, s * .66, .32), (x, s * .87, .32), .315, by(24, 13, 7), bevel=.03 if close() else 0))
            out.append(cyl("CAR RIM", "black" if close() else "gear", (x, s * .80, .32), (x, s * .874, .32), .215, by(22, 10, 5)))
            if close():                                                                               # five spokes in their ring
                out += [tube("CAR RIM", "steel", [(x + .20 * math.cos(a), s * .878, .32 + .20 * math.sin(a)) for a in np.linspace(0, C.TAU, 18, endpoint=False)], .016, 5, closed=True), cyl("CAR RIM", "steel", (x, s * .86, .32), (x, s * .884, .32), .05, 10)]
                out += [tube("CAR RIM", "steel", [(x + .03 * math.cos(a), s * .876, .32 + .03 * math.sin(a)), (x + .20 * math.cos(a), s * .876, .32 + .20 * math.sin(a))], .020, 5) for a in np.linspace(0, C.TAU, 5, endpoint=False) + .3]
    if not light():
        out += [box("CAR LAMP", "clear", (.06, .38, .13), (2.0, s * .60, .70), .02) for s in (1, -1)] + [box("CAR LAMP", "red", (.05, .30, .14), (-1.95, s * .66, .80), .02) for s in (1, -1)]
        out += [box("CAR PLATE", "yellow", (.02, .50, .11), (x, 0, .48), .004) for x in (2.055, -2.02)] + [box("CAR MIRROR", mat, (.12, .16, .11), (.72, s * .98, 1.0), .03) for s in (1, -1)]
        out += [box("CAR GRILLE", "black", (.03, .80, .12), (2.045, 0, .62), .01)]
    return F.turned(out, z=turn, t=at)


def river_ferry(v, b, parts, moves, lamps):
    X = b.X
    got, V, T, tree = C.hull_parts(b, (), hull="hull", deck="deck", z=.5, angle=30)
    parts += got
    z = .95
    # a heavy fender round her sides, side walls along the way
    parts += [box("FENDER BEAM", "fender", (X(21.5) - X(2.5), .14, .22), (0, s * (b.Y(4.50) + .05), .70), .04) for s in (1, -1)]
    ports = [S.box((x - .30, x + .30), (-9, 9), (z - .1, z + .13)) for x in np.linspace(X(3.5), X(20.5), b.n(7, 3, 21, 4))]
    for s in (1, -1):
        w = S.box((X(1.6), X(22.4)), (s * b.Y(4.40) - .035, s * b.Y(4.40) + .035), (z - .06, z + 1.05))
        for q in ports if not light() else ():
            w = w - q
        parts.append(C.plain(w, "BULWARK", "hull", 30))
        parts.append(tube("BULWARK CAP", "black", [(X(1.6), s * b.Y(4.40), z + 1.07), (X(22.4), s * b.Y(4.40), z + 1.07)], .045, by(10, 7, 4)))
        if not light():
            for x in np.linspace(X(1.9), X(22.1), b.n(14, 2, 22, 6)):
                parts += [C.screen("BULWARK STAY", "hull", [(x, s * (b.Y(4.40) - .03), z), (x, s * (b.Y(4.40) - .30), z), (x, s * (b.Y(4.40) - .07), z + 1.0), (x, s * (b.Y(4.40) - .03), z + 1.0)], .010)]
        # kerbs and the walkway for people on foot
        parts.append(box("KERB", "yellow", (X(20.6) - X(3.4), .12, .16), (0, s * LANE, z + .08), .02))
    # lines on the deck: lanes, stop lines, a hatched edge
    if not light():
        for q in (0, ):
            x = np.linspace(X(3.6), X(20.4), b.n(9, 3, 21, 5))
            parts += [box("LANE LINE", "white", (.9, .10, .006), (p, q, z + .035), 0) for p in x]
        parts += [box("STOP LINE", "white", (.25, 2 * LANE - .3, .006), (X(f), 0, z + .033), 0) for f in (2.7, 21.3)]
        for f in (4.4, 9.5, 14.5, 19.6):
            parts += K.hatch((X(f), -3.55, z), .62, .62, .10, 0, "deck")
        for f in (1.4, 22.6):
            for s in (1, -1):
                parts += K.bitts((X(f), s * 3.65, z - .02), 0, .8)
    # a flap at either end, on its own hinge, raised by two arms on a frame
    for n, e, title in (("ramp_aft", -1, "Ramp aft"), ("ramp_fore", 1, "Ramp ahead")):
        x0 = X(0) if e < 0 else X(24.0)
        down = v.ramps == ("aft" if e < 0 else "fore")
        flap(b, parts, moves, n, title, x0, e, z - .02, -13 if down else 24)
    # cars, bicycles, people on foot
    if v.traffic != "empty":
        m = b.n(3, 4, 20, 1)
        for i, x in enumerate(np.linspace(X(5.6), X(18.0), m)):
            for j, s in enumerate((1, -1)):
                if v.traffic == "full" or (i + j) % 2 == 0:
                    parts += car((x + .4 * j, s * 1.36, z + .03), 0, ("box", "white", "red", "engine", "steel", "crate_tan")[(2 * i + j) % 6], i)
    if v.people != "none" and not light():
        parts += bicycle((X(7.4), 3.35, z + .02), 0) + bicycle((X(9.6), 3.55, z + .02), 0, "red")
        crowd(b, parts, ((7.2, 3.80, z + .02, -20, "STANDING"), (9.4, 3.95, z + .02, 10, "STANDING"), (14.2, 3.6, z + .02, 90, "STANDING"), (14.9, 3.55, z + .02, 150, "STANDING")))
        C.people(b, ((22.2, 1.9, z + .02, 0, "STANDING", "WORKSHOP", 1.80, 1, True),), parts)
    C.marks(b, v, parts, C.tree(parts), (17.5, 1.42), None, .34)
    return V, T


def flap(b, parts, moves, node, title, x0, e, z, up):
    """A ramp 3.6 m long hung at the deck's end; ``up`` = degrees over level."""
    a = math.radians(up)
    W, Lr, t = 2 * LANE + .3, 3.6, .14
    def go(q):
        """A place on the flap (along, y, over it) in the boat."""
        q = np.atleast_2d(E(q, float))
        return np.column_stack([x0 + e * (q[:, 0] * math.cos(a) - q[:, 2] * math.sin(a)), q[:, 1], z + q[:, 0] * math.sin(a) + q[:, 2] * math.cos(a)])
    tilt = -up if e > 0 else 180 + up
    def lay(ps):
        return F.turned(ps, y=-up if e > 0 else up, t=(x0, 0, z), node=node)
    s = e
    ps = [box("RAMP", "deck", (Lr, W, t), (s * (Lr / 2 + .05), 0, -t / 2), .02), box("RAMP LIP", "steel", (.35, W - .1, .035), (s * (Lr + .18), 0, -.05), .01)]
    ps += [box("RAMP SIDE", "yellow", (Lr, .09, .30), (s * (Lr / 2 + .05), q * W / 2, .08), .02) for q in (1, -1)]
    if not light():
        ps += [box("RAMP TREAD", "steel", (.04, W - .5, .018), (s * x, 0, .006), .004) for x in np.arange(.35, Lr, by(.24, .5, 1))]
        ps += [tube("RAMP HINGE", "steel", [(0, y - .3, -.05), (0, y + .3, -.05)], .055, 12) for y in np.linspace(-W / 2 + .4, W / 2 - .4, 5)]
    parts += lay(ps)
    moves[node] = Move((x0, 0, z), (0, -1 if e > 0 else 1, 0), "turn", -20 - up, 75 - up, title=title)
    for q in (1, -1):                                                                                 # the frame with its cylinder
        y = q * (W / 2 + .32)
        foot, head = E([x0 - e * 1.25, y, z]), E([x0 - e * .95, y, z + 2.15])
        parts += [C.post("RAMP POST", "gear", tuple(foot), tuple(head), .26, .22, .20, .18), C.post("RAMP POST", "gear", tuple(foot + [-e * 1.0, 0, 0]), tuple(head - [e * .05, 0, .12]), .14, .14, .12, .12)]
        end = go((Lr * .62, y - q * .02, .10))[0]
        parts += C.wires([head + [0, 0, -.02], end], .014, "steel", "body", "RAMP CHAIN") + [cyl("RAMP PIN", "steel", end - [0, .16, 0], end + [0, .12, 0], .045, by(12, 8, 5), node), cyl("SHEAVE", "gear", head - [0, .05, 0], head + [0, .05, 0], .17, by(20, 12, 6))]


def ferry_house(v, b, parts, moves, lamps):
    """An engine house along starboard, the wheelhouse on top of it so she sees both ends; lamps on a mast."""
    X, z = b.X, .93
    y0, y1 = -4.10, -2.82
    low = K.House([C.Ring(z, tuple((X(f), y) for f, y in ((13.6, y1), (10.4, y1), (10.4, y0), (13.6, y0))), .06), C.Ring(3.18, tuple((X(f), y) for f, y in ((13.6, y1), (10.4, y1), (10.4, y0), (13.6, y0))), .06)], .06, .03)
    parts += side_house(low)
    moves.update(low.moves)
    top = [(14.0, -2.35), (10.0, -2.35), (10.0, -4.22), (14.0, -4.22)]
    parts.append(C.slab("PLATFORM", "house", [(X(f), y) for f, y in ((14.6, -2.10), (9.4, -2.10), (9.4, -4.30), (14.6, -4.30))], 3.16, 3.30, .02))
    R = lambda q, z_: C.Ring(z_, tuple((X(12.0) + (X(f) - X(12.0)) * q, -3.28 + (y + 3.28) * q) for f, y in top), .08)                             # noqa: E731
    c = K.House([R(.94, 3.28), R(.94, 4.20), R(1.0, 5.20), R(1.01, 5.50)], .05, .04, bands={1: "frit"})
    kw = dict(rim=.045, r=.07, stand=.016)
    for i, n in ((0, 3), (2, 3), (1, 2), (3, 2)):
        c.panes(1, i, n, .10, .90, .10, .10, **kw)
    w = c.wall(0, 0)
    moves.update(c.moves)
    parts += c.parts() + [C.slab("ROOF", "house", [(X(f), y) for f, y in ((14.3, -2.10), (9.7, -2.10), (9.7, -4.42), (14.3, -4.42))], 5.46, 5.60, .04)]
    if not light():
        parts += K.console(X(12.9), -3.30, 3.30, 1.4, .5, 3, .9) + K.chair((X(12.0), -3.25, 3.30), 0, .9) + [box("CEILING", "interior", (3.4, 1.6, .02), (X(12.0), -3.28, 5.44), 0), box("FLOOR", "interior", (3.4, 1.6, .02), (X(12.0), -3.28, 3.31), 0)]
        parts += K.rail([(X(14.0), -2.16, 3.30), (X(14.52), -2.16, 3.30), (X(14.52), -4.24, 3.30), (X(14.0), -4.24, 3.30)], .95, (.35, .67), 1.1, .019, "house") + K.rail([(X(10.0), -4.24, 3.30), (X(9.48), -4.24, 3.30), (X(9.48), -2.16, 3.30)], .95, (.35, .67), 1.1, .019, "house")
        parts += F.ladder((X(9.38), -3.75, z + .02), (X(9.38), -3.75, 3.35), .42) + F.horn((X(13.6), -2.50, 5.6)) + K.buoy((X(10.6), -2.78, 2.1), (0, 1, 0), .32)
        if v.helm == "yes":
            parts += C.folk((X(12.35), -3.25, 3.32), 0, "OPERATOR", 1.80, 1)
    x, y = X(12.0), -3.28
    parts += [tube("MAST", "house", [(x, y, 5.55), (x, y, 7.9)], [.07, .045], by(12, 8, 4)), box("YARD", "house", (.06, 1.3, .06), (x, y, 6.9), .01)] + K.whip((x + .5, y - .6, 5.6), 2.2, (0, 0), .012)
    got, mv = K.radar((x + .30, y, 6.15), 1.0)
    parts += got + [box("SHELF", "house", (.6, .22, .05), (x + .22, y, 6.13), .01)]
    moves.update(mv)
    with kit.at_level("close" if close() else "light"):
        lamps += [F.nav(parts, "ferry.green", "round_green", (x, y, 7.98), function="mast"), F.nav(parts, "ferry.white", "round_white", (x, y + .62, 7.0), function="mast"), F.nav(parts, "side.L", "side_red", (X(12.0), -2.10, 5.68)), F.nav(parts, "side.R", "side_green", (X(12.0), -4.42, 5.68)),
                  F.nav(parts, "stern", "stern", (X(9.68), -3.28, 5.68), (-1, 0, 0)), F.nav(parts, "anchor", "round_white", (x, y - .62, 7.0))]
        for n, e in (("flood.fore", 1), ("flood.aft", -1)):
            lamps.append(K.flood(parts, n, (x + e * 1.9, y + .8, 5.72), (e, .9, -1.0)))


def side_house(low):
    """The engine house's doors and grilles, on the side that looks at the deck."""
    w = low.wall(0, 0)
    low.leaf(0, 0, w.w * .22, .16, .68, 1.78, "door_engine", None, title="Engine house door")
    if not light():
        low.bits += K.louvre(w, w.w * .62, 1.35, .9, 1.1) + K.wall_lamp(w, w.w * .22, 2.02) + K.extinguisher(w, w.w * .42, 1.0) + K.sign(w, w.w * .88, 1.6, .3, .3, "white", "red")
    return low.parts()


# --------------------------------------------------------------------------------------------- the fire boat
FIRE_LINES = (
    ((0, 0, 1.22), (7, 0, 1.26), (13, 0, 1.55), (18, 0, 2.00), (22.0, 0, 2.42)),
    ((0, 2.86, 1.16), (5, 3.08, 1.18), (11, 3.10, 1.38), (15.5, 2.72, 1.70), (18.5, 1.92, 2.00), (20.8, .86, 2.27), (21.6, .32, 2.37), (22.0, 0, 2.42)),
    ((0, 2.84, .60), (5, 3.05, .58), (11, 3.02, .68), (15.5, 2.48, .88), (18.5, 1.52, 1.10), (20.6, .52, 1.30), (21.3, .14, 1.38), (21.6, 0, 1.42)),
    ((0, 2.72, .16), (5, 2.92, .10), (11, 2.84, .12), (15.5, 2.18, .26), (18.5, 1.14, .46), (20.4, .28, .62), (21.0, .04, .68), (21.2, 0, .70)),
    ((0, 2.40, -.26), (5, 2.62, -.42), (11, 2.42, -.44), (15.5, 1.62, -.26), (18.5, .70, -.02), (20.2, .12, .16), (20.7, 0, .22)),
    ((0, 1.25, -.70), (5, 1.40, -.98), (11, 1.24, -1.04), (15.5, .76, -.84), (18.5, .28, -.50), (20.0, .03, -.26), (20.4, 0, -.16)),
    ((0, 0, -.95), (5, 0, -1.35), (11, 0, -1.45), (15.5, 0, -1.30), (18.5, 0, -.92), (20.0, 0, -.46), (20.4, 0, -.18)),
)
FIRE = Draft((22.0, 6.20, 2.66, 1.45), FIRE_LINES, (8.0, 12.5), (1.0, 6.0), 47.0, lambda b, M: C.rounded_stern(b, M, .5), (1.55, 1.25, -1.10, .46))


def monitor(parts, moves, node, at, turn, tip, title, jet=0.0, k=1.0, mat="red"):
    """A water cannon: foot, elbow, barrel with its nozzle; it turns and its barrel tips. ``jet`` = how far it throws now (0 = it stands by)."""
    at = E(at, float)
    a, p = math.radians(turn), math.radians(tip)
    u = E([math.cos(a), math.sin(a), 0])
    s = E([-math.sin(a), math.cos(a), 0])
    piv = at + E([0, 0, .52 * k])
    d = u * math.cos(p) + E([0, 0, math.sin(p)])
    n = by(18, 11, 6)
    gun = node + "_barrel"
    parts += [cyl("MONITOR FOOT", mat, at, at + [0, 0, .20 * k], .10 * k, n), cyl("MONITOR FOOT", "steel", at, at + [0, 0, .03 * k], .17 * k, n), cyl("MONITOR RING", "steel", at + [0, 0, .20 * k], at + [0, 0, .25 * k], .135 * k, n, node)]
    parts += [tube("MONITOR ELBOW", mat, F._soft([at + E([0, 0, .24 * k]), at + E([0, 0, .34 * k]), piv + s * .26 * k + [0, 0, -.12 * k], piv + s * .26 * k, piv + s * .10 * k], .08 * k), .075 * k, n, node), cyl("MONITOR JOINT", "steel", piv + s * .15 * k, piv + s * .19 * k, .115 * k, n, node)]
    parts += [tube("MONITOR BARREL", mat, [piv - s * .0, piv + d * .62 * k, piv + d * 1.10 * k], [.085 * k, .070 * k, .056 * k], n, gun), cyl("MONITOR NOZZLE", "bronze", piv + d * 1.06 * k, piv + d * 1.30 * k, .078 * k, n, gun, r2=.092 * k), cyl("MONITOR JOINT", mat, piv - s * .12 * k, piv + s * .16 * k, .10 * k, n, gun)]
    moves[node] = Move(tuple(at), (0, 0, 1), "turn", -170, 170, title=title)
    moves[gun] = Move(tuple(piv), tuple(-s), "turn", -15 - tip, 75 - tip, on=node, title=title + ", up and down")
    if jet > 0:
        o = piv + d * 1.28 * k
        v0 = math.sqrt(jet * 9.81 / max(math.sin(2 * p), .3))
        t1 = (v0 * math.sin(p) + math.sqrt((v0 * math.sin(p)) ** 2 + 2 * 9.81 * o[2])) / 9.81
        t = np.linspace(0, t1, by(34, 20, 8))
        P = o + d * (v0 * t)[:, None] - E([0, 0, 1]) * (4.905 * t ** 2)[:, None]
        rng = np.random.default_rng(int(abs(turn)) + 3)
        for i in range(by(5, 3, 1)):                                                                  # the solid jet frays into strands that spread as they fly
            w = rng.normal(size=3) * .5
            r = (.050 + .26 * (t / t1) ** 1.7) * k * (1 if i == 0 else .62) * (1 + .16 * np.sin(np.arange(len(t)) * 2.3 + i) * np.clip(t / t1 - .2, 0, 1))
            parts.append(tube("WATER JET", "water", P + w * ((t / t1) ** 1.8 * jet * .034)[:, None] * (0 if i == 0 else 1), r, by(12, 8, 5), gun))
        q = P[-1]
        for i in range(by(26, 10, 0)):                                                                # where it falls: splashes
            z_ = rng.uniform(.10, .9)
            c = q + E([*(rng.normal(size=2) * jet * .035), 0])
            parts.append(kit.revolve("SPLASH", "water", [(.001, z_), (.05, z_ * .7), (.10, z_ * .3), (.22, .0), (.001, -.02)], 7, "z", 60).moved(t=(c[0], c[1], 0), node=gun))


def fire_boat(v, b, parts, moves, lamps):
    X, z = b.X, b.deckz
    got, V, T, tree = C.hull_parts(b, (), hull="hull", deck="deck", z=1.0, angle=28)
    parts += got
    C.bulwark(b, parts, 9.8, [(9.8, 1.45), (12, 2.0), (16, 2.50), (22.0, 3.22)], .10, .20, stern=False, t=.010, ports=[(q, .30, .11) for q in (12.6, 14.6, 16.6)], stays=.75, cap=("black", .034))
    parts += F.both(K.strip([(X(q), b.on(1, q)[0], b.on(1, q)[1] - .115) for q in np.linspace(.35, 21.2, by(50, 30, 10))], .15, .20, 3.0, flats=None))
    parts += K.strip([(X(0), y, 1.02) for y in (-2.3, 0, 2.3)], .15, .20, 2.4, out=(-1, 0, 0), flats=None)
    # a white band that rises towards the bow
    if not light():
        parts += F.both([C.carry("BAND", "white", [(X(q), b.side(q, .74 + .045 * (q - 5)) + .007, .74 + .045 * (q - 5)) for q in np.linspace(5, 16.5, by(30, 18, 6))], [(-.003, -.10), (.003, -.10), (.003, .10), (-.003, .10)])])
    R = [(X(9.6), b.Y(2.92), z + .10), (X(1.1), b.Y(2.72), z), (X(.18), b.Y(2.30), z), (X(.18), -b.Y(2.30), z), (X(1.1), -b.Y(2.72), z), (X(9.6), -b.Y(2.92), z + .10)]
    parts += K.rail(R, 1.0, (.35, .68), 1.25, .021, "house")
    # monitors: two on the after deck, one ahead (the big one rides on the house)
    run = v.monitors == "running"
    for s, n in ((1, "monitor_p"), (-1, "monitor_s")):
        parts += [cyl("MONITOR POST", "red", (X(7.05), s * 1.85, z), (X(7.05), s * 1.85, z + .72), .11, by(16, 10, 6))] + ([box("VALVE", "steel", (.3, .22, .2), (X(7.05), s * 1.85, z + .30), .03)] if not light() else [])
        monitor(parts, moves, n, (X(7.05), s * 1.85, z + .72), s * (62 if run else 172), 38 if run else 8, "Monitor aft, port" if s > 0 else "Monitor aft, starboard", 24 if run else 0)
    zb = b.deck(18.3)
    parts += [cyl("MONITOR POST", "red", (X(18.3), 0, zb - .02), (X(18.3), 0, zb + .60), .13, by(16, 10, 6))]
    monitor(parts, moves, "monitor_bow", (X(18.3), 0, zb + .60), 18 if run else 0, 32 if run else 6, "Monitor ahead", 34 if run else 0, 1.15)
    # pipes, hose cabinets, hydrants, hoses laid out
    if light():
        parts += [box("PUMP CASING", "red", (1.7, 1.3, .8), (X(5.4), 0, z + .4), 0)]
        return V, T
    parts += [box("PUMP CASING", "house", (1.7, 1.3, .95), (X(5.5), 0, z + .47), .05)] + K.hatch((X(5.5), 0, z + .94), .8, .8, .10, 0, "house", "house")
    for s in (1, -1):
        parts += [tube("FIRE MAIN", "red", F._soft([(X(6.35), s * .45, z + .30), (X(7.05), s * .45, z + .30), (X(7.05), s * 1.75, z + .30)], .12), .075, by(14, 9, 5))]
        parts += K.cabinet((X(5.5), s * .66, z + .50), (0, s, 0), .8, .7, .16)
        for k in range(4):                                                                            # outlets for hoses
            q = E([X(4.66), s * (.12 + .26 * (k % 2)), z + .32 + .34 * (k // 2)])
            parts += [cyl("OUTLET", "bronze", q, q + [-.20, 0, 0], .045, 12), cyl("OUTLET CAP", "alu", q + [-.20, 0, 0], q + [-.27, 0, 0], .058, 12)]
        parts += K.bitts((X(1.6), s * 2.1, z), 90, .8) + K.bitts((X(17.0), s * 1.35, b.deck(17.0, 1.35)), 90, .75)
    if v.monitors == "running":
        parts += [tube("FIRE HOSE", "red", F._soft([(X(4.42), .12, z + .32), (X(3.7), .15, z + .05), (X(2.6), .9, z + .04), (X(1.9), -.3, z + .04), (X(1.0), .4, z + .04), (X(.9), 1.5, z + .5)], .35), .036, 9)]
    parts += K.coil((X(2.6), -1.5, z + .01), .30, 5, .034, "red", 4) + K.raft((X(8.6), 0, z + .06), 90, 1.35, .33, "house", .30)
    for f in (15.6, 13.6):
        parts += K.hatch((X(f), 0, b.deck(f)), .62, .62, .16, 0, "deck") if f > 15 else []
    parts += K.manhole((X(3.2), 1.3, z + .012), .26, "steel")
    if v.people != "none":
        got = [(4.0, 1.25, None, 175, "POINTING", "OFFSHORE", 1.80, 1)]
        if run:
            got += [(6.35, 1.25, None, 60, "OPERATOR", "OFFSHORE", 1.84, 2), (1.35, 1.35, None, 120, "OPERATOR", "OFFSHORE", 1.78, 0), (17.4, 0, None, 10, "OPERATOR", "OFFSHORE", 1.80, 3)]
        else:
            got += [(3.2, -.6, None, 20, "STANDING", "OFFSHORE", 1.84, 2)]
        C.people(b, got, parts)
    C.marks(b, v, parts, C.tree(parts), (17.3, 2.20), .62, .30, .15, draught=(16.6, 1.2))
    return V, T


def fire_house(v, b, parts, moves, lamps):
    """A deckhouse with the wheelhouse half a storey up on it: glass all round, a platform with the big monitor over it."""
    X, z = b.X, 1.34
    low = K.House([C.ring(b, z - .14, [(15.2, 1.35), (14.2, 2.05), (9.3, 2.18)]), C.ring(b, 3.05, [(15.0, 1.30), (14.05, 1.98), (9.3, 2.10)])], .10, .06)
    for i in (1, 3):
        low.panes(0, i, 3, .95, 1.45, .7, .55, rim=.045, r=.09, stand=.016)
    a = low.wall(0, 2)
    low.leaf(0, 2, a.w * .30, .26, .72, 1.42, "door_deck", (.55, .88), title="Deckhouse door")
    if not light():
        low.bits += K.hose_reel(a, a.w * .72, .95) + K.wall_lamp(a, a.w * .52, 1.55) + K.louvre(low.wall(0, 1), low.wall(0, 1).w * .10, 1.1, .5, .6)
        for i in (1, 3):
            low.bits += K.grab(low.wall(0, i), .4, low.wall(0, i).w - .3, .80, "railing")
    low.corner_beads(0)
    moves.update(low.moves)
    parts += low.parts()
    parts.append(C.slab("HOUSE DECK", "deck", [(X(f), y) for f, y in ((9.1, -2.24), (14.2, -2.12), (15.15, -1.38), (15.15, 1.38), (14.2, 2.12), (9.1, 2.24))], 3.02, 3.10, .02))
    c = K.House([C.ring(b, 3.06, [(14.4, 1.00), (13.7, 1.62), (10.7, 1.70)]), C.ring(b, 3.86, [(14.3, .97), (13.6, 1.56), (10.75, 1.62)]), C.ring(b, 4.92, [(14.75, 1.05), (13.95, 1.66), (10.6, 1.66)]), C.ring(b, 5.20, [(14.8, 1.06), (14.0, 1.68), (10.55, 1.68)])], .06, .05, bands={1: "frit"})
    kw = dict(rim=.045, r=.08, stand=.018)
    c.panes(1, 5, 3, .10, .94, .08, .10, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .10, .94, .08, .1, **kw)
    for i in (1, 3):
        c.panes(1, i, 3, .10, .94, .10, .11, **kw)
    c.panes(1, 2, 3, .10, .94, .10, .11, **kw)
    if not light():
        for i in (5, 0, 4):
            q = c.wall(1, i)
            c.bits += K.wiper(q, (q.w * .5, 1.02), (q.w * .5 + .10, .84), (q.w * .5 + .20, .28))
    moves.update(c.moves)
    parts += c.parts()
    roof = K.ring_out(C.ring(b, 0, [(14.95, 1.08), (14.1, 1.75), (10.4, 1.75)]).outline, .02)
    parts.append(C.slab("ROOF", "house", roof, 5.18, 5.32, .05))
    C.bridge(b, parts, 10.75, 14.4, 1.62, 1.22, 3.14, 5.14, (.0, -.85), 1.9, .5, 0.0 if v.helm == "yes" else None, table=True)
    for s in (1, -1):
        parts += ([q for q in K.buoy((X(10.4), s * 1.76, 3.55), (0, s, 0), .32)] if not light() else [])
    parts += K.rail([(X(13.9), 2.02, 3.10), (X(9.2), 2.12, 3.10), (X(9.2), -2.12, 3.10), (X(13.9), -2.02, 3.10)], .90, (.35, .67), 1.2, .019, "house")
    # the platform with the big monitor, the mast behind it
    x = X(12.9)
    parts += [C.slab("MONITOR PLATFORM", "gear", kit.rounded([(x - .85, -.85), (x + .85, -.85), (x + .85, .85), (x - .85, .85)], .2, 3), 5.72, 5.80, .01)] + [cyl("PLATFORM LEG", "gear", (x + p * .6, q * .6, 5.28), (x + p * .6, q * .6, 5.74), .05, by(10, 7, 4)) for p in (-1, 1) for q in (-1, 1)] + [cyl("FIRE MAIN", "red", (x, 0, 5.28), (x, 0, 5.82), .11, by(16, 10, 5))]
    run = v.monitors == "running"
    monitor(parts, moves, "monitor_top", (x, 0, 5.80), -24 if run else 0, 36 if run else 8, "Monitor on the roof", 46 if run else 0, 1.35)
    m = X(10.95)
    parts += [tube("MAST", "gear", [(m, s * .55, 5.28), (m - .25, s * .30, 8.4)], .055, by(12, 8, 4)) for s in (1, -1)] + [tube("MAST BAR", "gear", [(m - .25 * q, .55 - .25 * q, 5.28 + 3.12 * q), (m - .25 * q, -.55 + .25 * q, 5.28 + 3.12 * q)], .035, by(8, 6, 4)) for q in (.25, .5, .75, 1.0)]
    parts += [box("YARD", "gear", (.08, 2.3, .06), (m - .13, 0, 6.85), .01)]
    got, mv = K.radar((m + .28, 0, 7.05), 1.25)
    parts += got + [box("SHELF", "gear", (.62, .30, .05), (m + .12, 0, 7.02), .01)]
    moves.update(mv)
    parts += K.dome((m - .5, 1.05, 5.32), .20, .42) + K.whip((m - .1, -1.05, 6.9), 2.4, (-.2, 0), .012) + K.whip((m - .1, 1.05, 6.9), 2.0, (-.2, 0), .012) + (F.horn((X(14.2), .8, 5.32)) if not light() else [])
    with kit.at_level("close" if close() else "light"):
        for n, q in (("blue.L", 1), ("blue.R", -1)):
            parts += [box("BLUE LAMP", "box", (.26, .46, .13), (X(14.05), q * 1.28, 5.40), .04)]
        lamps += [F.nav(parts, "masthead", "masthead", (m - .22, 0, 8.05)), F.nav(parts, "side.L", "side_red", (X(13.4), 1.82, 5.42)), F.nav(parts, "side.R", "side_green", (X(13.4), -1.82, 5.42)), F.nav(parts, "stern", "stern", (X(10.36), 0, 5.40), (-1, 0, 0)), F.nav(parts, "anchor", "round_white", (m - .27, 0, 8.50))]
        for n, q in (("ram.top", 8.30), ("ram.low", 7.45)):
            lamps.append(F.nav(parts, n, "round_red", (m + .10 - .25 * (q - 5.3) / 3.1, 0, q)))
        for n, s in (("flood.p", 1), ("flood.s", -1)):
            lamps.append(K.flood(parts, n, (X(10.5), s * 1.3, 5.42), (-1, .25 * s, -.55)))
        p, mv = F.search(parts, "search", (X(14.35), 0, 5.32), .15)
    lamps.append(p)
    moves.update(mv)


INDOORS = C.indoors
HELM = pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House")
RUN = (("ready", "Standing by"), ("running", "Throwing water", .6))
MODULES = (
    C.hull("tour_hull", "Tour boat: benches at tables, an open deck aft", TOUR, tour_boat, (.15, .1, .12, 2.6, .02), ((3.0, 14.4, -1.7, 1.7, .0, 1.9), (.5, 2.5, -1.6, 1.6, .8, 1.9)), ships=(13, 28), limits=(150000, 56000, 1100),
           fields=(pick("people", "Passengers", (("some", "Some"), ("full", "Full", .5), ("none", "Nobody", .5))),)),
    C.house("tour_house", "A long room of glass, glass in its roof", TOUR, tour_house, (2.95, 15.45), 3.80, TOUR.deck, ((2.95, 14.6, -1.9, 1.9, .76, 2.2), (14.5, 15.6, -.95, .95, .76, 2.2), (11.5, 14.4, -.5, .5, .0, 2.8)), 2.2, (12.6, 1.3),
            (("GLASS BAND", "frit", 3.1, 14.2, 1.70, 1.0, 1.95), ("ROOF", "gel_house", 3.0, 13.4, 1.5, 1.95, 2.14)), (13, 28), (7.0, 22.0), (HELM,), indoors=((4.5, 0, 1.85, 18), (8.0, 0, 1.85, 18), (11.5, 0, 1.85, 14)), limits=(39800, 16100, 900)),
    C.hull("houseboat_hull", "Houseboat: a concrete tub with a terrace", TUB, houseboat, (.12, .12, 2.6, 3.4, .0), ((.1, 2.9, -2.6, 2.6, .66, 3.1),), ships=(11, 26), limits=(24000, 10400, 400),
           fields=(pick("people", "People", (("home", "At home"), ("none", "Nobody", .6))), pick("shade", "Parasol", (("up", "Open"), ("none", "None", .6))), pick("gangway", "Gangway", (("out", "To the quay"), ("none", "None", .5))))),
    C.house("houseboat_house", "Timber house with a flat roof", TUB, houseboat_house, (3.1, 15.6), 4.4, TUB.deck, ((2.5, 15.9, -2.3, 2.3, .6, 3.5), (2.5, 15.9, -2.6, 2.6, 3.3, 4.95)), 9.0, (10, 2.2),
            (("HOUSE", "plank", 3.1, 15.6, 2.18, .6, 3.2), ("ROOF", "house", 2.5, 15.9, 2.45, 3.2, 3.42)), (11, 26), (6.5, 21.0),
            (pick("wall", "Walls", (("timber", "Bare timber"), ("dark", "Dark"), ("painted", "Painted", .6)), "House"), pick("roof", "Roof", (("solar", "Solar panels"), ("bare", "Bare", .5)), "House")), indoors=((5.5, 0, 2.95, 45), (10.0, 0, 2.95, 45), (13.8, 0, 2.95, 30)), limits=(22600, 7400, 1000)),
    C.hull("river_ferry_hull", "River ferry: a flat deck with a flap at either end", FERRY, river_ferry, (3.9, 3.9, .12, 3.4, .0), ((3.4, 20.6, -2.7, 4.4, .95, 2.7),), (("CARS", "box", 5, 19, 2.2, .95, 2.4),), True, (18, 42), limits=(79300, 25200, 7200),
           fields=(pick("traffic", "Cars", (("some", "Some"), ("full", "Full", .6), ("empty", "None", .6))), pick("ramps", "Flaps", (("up", "Both up"), ("fore", "Down ahead", .5), ("aft", "Down aft", .5))), pick("people", "People on deck", (("some", "Some"), ("none", "Nobody", .5))))),
    C.house("river_ferry_house", "Engine house with the wheelhouse on top, at starboard", FERRY, ferry_house, (9.4, 14.6), 7.6, FERRY.deck, ((9.4, 14.6, -4.38, -2.1, .93, 5.7), (11.0, 13.0, -4.0, -2.6, 5.6, 8.2)), 7.5, (12.6, 4.8),
            (("HOUSE", "house", 9.8, 14.2, .01, .93, 1.0),), (18, 42), None, (HELM,), indoors=((12.0, -3.28, 5.3, 20),), limits=(23300, 8100, 700)),
    C.hull("fire_boat_hull", "Fire boat: pumps and three monitors", FIRE, fire_boat, lambda v: (.2, .5, .25, 4.0, .05), ((4.5, 8.9, -2.3, 2.3, 1.2, 3.0), (17.6, 20, -.6, .6, 1.9, 4.0)), (("PUMP CASING", "red", 4.6, 7.2, 1.0, 1.2, 2.1), ("BULWARK", "hull", 11, 20.5, 1.3, 1.6, 2.7)), True, (16, 34), limits=(71400, 26900, 2200),
           fields=(pick("monitors", "Monitors", RUN), pick("people", "People on deck", (("crew", "Her crew"), ("none", "Nobody", .5))))),
    C.house("fire_boat_house", "Deckhouse, wheelhouse on it, a monitor over that", FIRE, fire_house, (9.3, 15.2), 4.4, FIRE.deck, ((9.1, 15.2, -2.25, 2.25, 1.2, 3.1), (9.2, 15.0, -2.1, 2.1, 3.1, 5.4), (10.2, 14.8, -1.2, 1.2, 5.3, 9.4)), 7.0, (13.6, 4.6),
            (("HOUSE", "house", 9.3, 15.0, 2.1, 1.3, 3.05), ("HOUSE", "house", 10.7, 14.4, 1.6, 3.05, 3.9), ("GLASS BAND", "frit", 10.7, 14.5, 1.6, 3.9, 4.9), ("ROOF", "house", 10.5, 14.9, 1.7, 4.9, 5.3), ("MAST", "gear", 10.7, 10.9, .35, 5.3, 8.4)), (16, 34), None,
            (pick("monitors", "Monitor on the roof", RUN, "House"), HELM), steel=True, indoors=((12.6, 0, 5.0, 25), (12.0, 0, 2.9, 25)), limits=(45900, 15400, 2000)),
)
