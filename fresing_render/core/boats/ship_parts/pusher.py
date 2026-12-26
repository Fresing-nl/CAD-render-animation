"""Pusher (task 0892d): the square boat that pushes barges. Two tall knees at the bow with steps in them, coupling winches behind, a low deckhouse over nearly her whole length, and on
its front end a wheelhouse that goes up on a column to look over what she pushes."""
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from ...vehicles.kit import part, tube
from ._barge import Box, bollard, lids, rails, tyres
from ._harbour import house, hull, lifted, pick, risen, roof, slabs

E = np.array
RISE = 4.6


class Push(Box):
    """Drawn at 29.5 x 11.4 m."""
    base, corner, rake, flare, bilge, area, heavy = 29.5, (.9, .5), ((7.5, .72), (4.0, .60)), (.10, .10), .30, (.03, .13), 1.35

    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        self.kb = self.b / 5.54
        self.back, self.front = self.X(5.2), self.X(21.4)
        self.w = self.b - 1.05
        self.up = self.main + 2.55
        self.mid = self.front - 2.7
        self.knee = min(3.2, .56 * self.b)
        self.high = self.main + 2.9

    def spots(self):
        r = min(.82 * self.k ** .6, .40 * self.T)
        ys = (-.58, 0, .58) if self.B > 13 else (-.45, .45)
        return {"prop": tuple((self.X(2.3), y * self.b, -self.T + 1.16 * r, r, -.30 * self.T) for y in ys[::-1])}


def _gear(v, g, f, parts, moves, lamps):
    X, z0, b = g.X, g.main, g.b
    e = f.edge
    parts += G.bulwark(f, 0, 1, z0, z0 + .28, 0, transom=True, nose=True, n=40, stays=0, capr=.035)
    parts += G.both(K.strip(f.rim(z0 - .16, 0, 1, by(40, 20, 8), 0, transom=True)[0], .10, .20))
    parts += rails(f, z0 + .28, ((0.002, .93),), .78, 1.7, -.06)
    parts += tyres(f, z0 - .25, 2.6, .40, .24, .50, .06, .83) if v.fender == "tyres" else []
    # the two knees: boxes of plate, steps in the inner side, rubber on the face
    w = .95 * min(1.2, max(.75, g.kb))
    x1 = g.x1
    for s in (1, -1):
        y = s * g.knee
        S = [(x1 - 2.0, z0 - .02), (x1 - 1.35, -.55 * g.T), (x1 + .10, -.62 * g.T), (x1 + .22, 0), (x1 + .22, g.high), (x1 - .50, g.high), (x1 - .95, g.high - .5), (x1 - 2.0, z0 + .3)]
        parts += [part("PUSH KNEE", "hull", *G.arrays(G.H.side_prism(S, y - w / 2, y + w / 2)), 25)]
        parts += F.turned(G.pad_block((0, 0, 0), (.20, w * .82, g.high - .25)), t=(x1 + .21, y, g.high / 2 - .05))
        if not light():
            parts += [box("KNEE STEP", "signal", (.34, .06, .05), (x1 - .25, y - s * (w / 2 + .02), z), .01) for z in np.arange(z0 + .4, g.high - .2, .32)] + [tube("KNEE GRIP", "railing", [(x1 - .45, y - s * w * .4, g.high), (x1 - .45, y - s * w * .4, g.high + .75), (x1 - .05, y - s * w * .4, g.high + .75), (x1 - .05, y - s * w * .4, g.high)], .018, 7)]
        a = x1 - 3.3                                                                                        # its coupling winch, the wire forward past the knee
        parts += G.tow_winch((a, s * (g.b - 1.35), z0), .40, .22, 1, 180, motor=0) + G.roller((x1 - .75, s * (g.b - .62), z0 + .16), (x1 - .75, s * (g.b - .24), z0 + .16), .10)
        if v.barge != "wires":                                                                               # laid ready: over the roller, its eye on the knee
            parts += [tube("COUPLING WIRE", "gear", F._soft([(a + .3, s * (g.b - 1.35), z0 + .7), (x1 - .75, s * (g.b - .43), z0 + .29), (x1 - .20, s * (g.knee + w / 2 + .12), z0 + .22), (x1 - .30, s * (g.knee + w / 2 + .05), z0 + .75)], .12), .022, 7), cyl("WIRE HOOK", "signal", (x1 - .30, s * (g.knee + w / 2 - .02), z0 + .78), (x1 - .30, s * (g.knee + w / 2 + .16), z0 + .78), .05, 12)]
        parts += [box("WEAR PLATE", "steel", (1.7, .55, .012), (x1 - 1.6, s * (g.b - .43 - .55), z0 + .008), .003, seg=0)] + (bollard((x1 - 2.75, s * (g.b - .45), z0), .8) if g.L > 24 else [])
        if v.barge == "wires":
            parts += [tube("COUPLING WIRE", "gear", [(a + .3, s * (g.b - 1.35), z0 + .7), (x1 - .75, s * (g.b - .43), z0 + .30), (x1 + 5.5, s * (g.b - .3), z0 + .9)], .022, 6)]
    parts += G.both(K.bitts((x1 - 1.9, e(x1 - 1.9) - .50, z0), 0, 1.0, "gear")) + G.both(K.bitts((X(1.3), e(X(1.3)) - .50, z0), 0, 1.0, "gear")) + G.anchor_gear((x1 - 2.5, 0, z0), 0, .72)
    parts += _lid("RUDDER ROOM", X(2.6), 0, z0, 1.5, 2.4 * g.kb, .55)
    if not light():
        parts += lids([(X(1.3), -.35 * b), (X(1.3), .35 * b), (x1 - 3.5, .25 * b), (x1 - 3.5, -.25 * b)], z0) + K.coil((X(3.9), .55 * b, z0), .40, 6, .048, "rope", 3) + K.coil((x1 - 1.4, .05 * b, z0), .38, 6, .045, "rope_new", 5)
        parts += K.crate((X(3.9), -.55 * b, z0), 1.2, .8, .7, "crate_blue", "crate_blue", 90) + F.vent((X(4.6), .52 * b, z0), .95, .10, 180) + F.vent((X(4.6), -.3 * b, z0), .95, .10, 180)
    if v.people != "none":
        G.people(v, [(((x1 - 2.6, -.30 * b, z0, 40), (x1 - 4.2, .4 * b, z0, 40)), "OPERATOR", 1.80, 0), (((X(3.6), .25 * b, z0, 170),), "STANDING", 1.77, 2)], parts, z0)


def _house(v, g, parts, moves, lamps):
    a, c, w, z0, up = g.back, g.front, g.w, g.main, g.up
    O = [(c, -w + .35), (c, w - .35), (c - .35, w), (a, w), (a, -w), (c - .35, -w)]
    L = c - a

    def work(k):
        for s in (1, -1):
            i = G.facing(k, (0, s))
            q = k.wall(0, i)
            at = lambda x: (c - .35 - x) if s > 0 else (x - a)                                          # noqa: E731, B023
            G.side_door(k, i, at(a + .30 * L), .18, f"door_{'ps'[s < 0]}", "Side door", (.60, .84))
            for t in (.44, .55, .66, .77, .88):
                G.square(k, i, at(a + t * L), 1.62, .68, .62)
            k.bits += K.louvre(q, at(a + .10 * L), 1.0, 1.1, .9) + K.buoy(q.space(E([at(a + .22 * L), 1.5]), 0), q.n, .33) + K.extinguisher(q, at(a + .36 * L), .85)
        i = G.facing(k, (-1, 0))
        q = k.wall(0, i)
        G.side_door(k, i, q.w / 2, .18, "door_aft", "Door to the engine room", None)
        k.bits += K.hose_reel(q, q.w * .84, 1.0) + K.wall_box(q, q.w * .68, 1.3, .4, .5, .16, "louvre", "signal", 2.2)
        i = G.facing(k, (1, 0))
        q = k.wall(0, i)
        for t in (.2, .5, .8):
            G.square(k, i, q.w * t, 1.62, .68, .62)
    p, mv = G.deckhouse(O, z0 - .02, up, work, edge=.08)
    parts += p
    moves.update(mv)
    u = RISE if v.lift == "up" else 0.0
    e = w - .06
    if not light():
        for s in (1, -1):
            f = K.face((c - .5 if s > 0 else c - 3.5, s * (w + .004), up - .56), (-s, 0, 0), (0, 0, 1), 3, .4)
            parts += K.letters(v.name, .28, lambda s_, t_, f=f: (f.space(E([1.5 + s_, .14 + t_]), 0), f.n), "hull", "NAME")
    parts += [q for s in (1, -1) for q in K.rail([(a + .06, 1.78 if s > 0 else .92, up + .02), (a + .06, s * e, up + .02), (c - .40, s * e, up + .02), (c - .08, s * (e - .34), up + .02), (c - .08, s * 1.3, up + .02)], 1.0, step=1.6)]
    parts += K.stairs((a - 1.45, 1.35, z0), (a + .02, 1.35, up), .72, 9, "house")
    for s in (1, -1):
        parts += G.funnel((a + 1.6, s * (w - .95), up), 1.5, 1.0, 1.35, 0, .95, 0, .19)
    parts += K.raft((a + .48 * L, w - .45, up + .05), 0) + K.raft((a + .48 * L, .45 - w, up + .05), 0)
    parts += _lid("SKYLIGHT", a + .24 * L, 0, up, 2.6 * g.k ** .5, 1.5, .55, "house")
    if not light():
        parts += [box("LOCKER", "house", (.55, 1.1, .85), (a + .58 * L, s * (w - .85), up + .44), .02) for s in (1, -1)] + K.cooler((a + .40 * L, 0, up + .05), 180, 1.0, .75, .4)
        if L > 13:                                                                                          # a small boat and a car, as on every pusher
            parts += _skiff((a + .43 * L, -.45 * w, up + .30))
    # the wheelhouse on its column
    P, M, LL = [], {}, []
    W, H = min(2.05, w - .6), 2.15
    xc = g.mid
    zf = up + .30
    half = [(xc + H + .25, W * .55), (xc + H - .75, W), (xc - H + .45, W), (xc - H, W - .5)]
    p, mv, r, T = G.bridge(half, zf, zf + .82, zf + 2.02, .16, .16, .22, "aft", panes=1.45, over=.20, fascia="funnel", helm=v.helm == "yes", floor=zf)
    P += p
    M.update(mv)
    P += K.rail([(xc - H - 1.32, -.9, zf), (xc - H - 1.32, .9, zf)], 1.0, step=.9) + [box("LANDING", "grating", (1.40, 1.9, .05), (xc - H - .66, 0, zf - .03), .01)]
    roof(P, M, LL, xc - H + .4, xc + H - .5, W - .15, r, (xc - .5, r - .02), 3.2, side=xc + .8, search=2, radars=1, yards=((.5, 1.6), (.8, 2.2)), floods=3, tow=2, down=v.mast == "down", domes=1)
    P, M = lifted(P, M, "wheelhouse", u, "Wheelhouse, up and down", RISE, (xc, 0, zf))
    P += [box("LIFT COLUMN", "gear", (1.0, 1.25, RISE), (xc - .1, 0, zf + u - RISE / 2 - .02), .03, "wheelhouse"), box("LIFT BEAM", "house", (2 * H - .5, .55, .26), (xc, 0, zf + u - .13), .02, "wheelhouse")]
    parts += [box("LIFT GUIDE", "house", (1.55, 1.8, 1.05 if u else .26), (xc - .1, 0, up + (.52 if u else .13)), .04)]
    if u and not light():
        P += [box("LIFT RAIL", "steel", (.05, .12, RISE - .1), (xc - .1 + s * .52, .3, zf + u - RISE / 2), .004, "wheelhouse", 0) for s in (1, -1)]
        parts += F.ladder((xc - .95, -.2, up), (xc - .95, -.2, up + 1.0), .4) + K.hose([(xc + .75, .5, zf + u - .1), (xc + 1.0, .62, zf + u * .45), (xc + .85, .55, up + .1)], .045)
    parts += P
    moves.update(M)
    lamps += risen(LL, u)


def _lid(name, x, y, z, l, b, h, mat="deck"):
    """A big hatch: its coaming, two lids with a seam, hinges, clamps and handles."""
    out = [box(name, mat, (l, b, h), (x, y, z + h / 2), .04)] + [box(name + " LID", "grit" if mat == "deck" else mat, (l + .10, b / 2 + .04, .06), (x, y + s * (b / 4 + .025), z + h + .03), .015) for s in (1, -1)]
    if not light():
        out += [box("LID HINGE", "gear", (.16, .10, .05), (x + d * l * .32, y + s * (b / 2 + .05), z + h + .02), .008) for d in (1, -1) for s in (1, -1)] + [box("LID CLAMP", "steel", (.05, .05, .20), (x + s * (l / 2 + .07), y + d * b * .25, z + h - .05), .008) for d in (1, -1) for s in (1, -1)]
        out += [tube("LID GRIP", "railing", [(x - .14, y + s * b * .13, z + h + .05), (x - .14, y + s * b * .13, z + h + .13), (x + .14, y + s * b * .13, z + h + .13), (x + .14, y + s * b * .13, z + h + .05)], .012, 6) for s in (1, -1)]
    return K.boxed(out)


def _skiff(at):
    """A small open boat on two chocks."""
    x, y, z = at
    L = [(-1.7, .55), (-.6, .70), (.5, .66), (1.25, .42), (1.75, .04)]
    rows = [[(x + a - .10 * d, y + s * b * (1 - .42 * d), z + .55 * (1 - d) + .10 * max(0, a - .4)) for d in (0, .35, .7, 1)] for s in (1, -1) for a, b in L]
    A = E(rows, float).reshape(2, len(L), 4, 3)
    out = [K.sheet("BOAT", "white", A[k][:, j], A[k][:, j + 1], .02, E([(0, -s, 0)] * len(L), float)) for k, s in enumerate((1, -1)) for j in range(3)]
    return K.boxed([*out, box("BOAT BOTTOM", "white", (3.1, .75, .04), (x - .15, y, z + .02), .01), box("BOAT SEAT", "timber", (.28, 1.15, .04), (x - .6, y, z + .38), .008), box("BOAT SEAT", "timber", (.28, 1.05, .04), (x + .4, y, z + .38), .008), box("BOAT STERN", "white", (.04, 1.05, .52), (x - 1.70, y, z + .28), .01), *[box("BOAT CHOCK", "timber", (.10, 1.1, .30), (x + d, y, z - .14), .01) for d in (-1.0, .8)]])


def _rooms(v, g):
    a, c, w, up, x = g.back, g.front, g.w, g.up, g.mid
    u = RISE if v.lift == "up" else 0.0
    out = [(a - 1.5, a, .9, 1.8, g.main, up), (a - .3, c + .02, -w - .1, w + .1, g.main, up), (a, c, -w, w, up, up + 1.1), (x - 3.6, x - 2.2, -1.0, 1.0, up + u - .1, up + 1.3 + u), (a + .8, a + 2.4, -w, w, up, up + 2.7), (x - 3.0, x + 2.8, -2.45, 2.45, up + u, up + 3.3 + u), (x - 1.4, x + 1.3, -1.2, 1.2, up + 2.5 + u, up + 6.2 + u), (x - 3.0, x + 2.8, -2.45, 2.45, up + 2.5 + u, up + 5.8 + u)]
    out.append((x - 1.3, x + 1.2, -1, 1, up + u - RISE - .3, up + u))                                          # the column goes down into its well
    if v.mast == "down":
        out.append((x - 4.0, x + 1.4, -1.2, 1.2, up + 1.8 + u, up + 3.6 + u))
    return out


def _house_far(v, g):
    a, c, w, up, x = g.back, g.front, g.w, g.up, g.mid
    u = RISE if v.lift == "up" else 0.0
    return slabs(("HOUSE", "house", a, c, w, g.main, up), ("HOUSE", "house", x - 2.1, x + 2.3, 1.95, up + .3 + u, up + 1.12 + u), ("GLASS BAND", "frame", x - 2.1, x + 2.4, 2.0, up + 1.12 + u, up + 2.32 + u), ("ROOF", "funnel", x - 2.3, x + 2.6, 2.2, up + 2.32 + u, up + 2.5 + u), ("MAST", "house", x - .56, x - .44, .06, up + 2.5 + u, up + 5.6 + u),
                 *((("LIFT", "gear", x - .6, x + .4, .6, up, up + .3 + u),) if u else ()), *(("FUNNEL", "funnel", a + .9, a + 2.3, (s * (w - .95) - .5, s * (w - .95) + .5), up, up + 1.4) for s in (1, -1)))


def INDOORS(v):
    g = Push(v.length, v.beam, v.depth, v.draught)
    u = RISE if v.lift == "up" else 0.0
    return [(g.mid + d - (g.back + g.front) / 2, y, g.up + 2.1 + u - g.main, 90) for d in (-1.0, 1.0) for y in (-.8, .8)]


SHIPS = (17, 42)
MODULES = (
    hull("pusher_hull", "Square hull with two push knees", Push, _gear, lambda g, f: (g.x0 - .14, g.x1 + .50, g.b + .32, g.high + .80, g.T + .02), ships=SHIPS, far=lambda v, g: slabs(*(("PUSH KNEE", "hull", g.x1 - .8, g.x1 + .35, (s * g.knee - .45, s * g.knee + .45), 0, g.high) for s in (1, -1))),
         name=lambda g: (g.X(26.4), g.main - .58), stern=lambda g: (0, g.main - .82), size=.32, port=.14, limits=(90000, 38000, 4600),
         fields=(pick("fender", "Along the side", (("tyres", "Strip and tyres"), ("strip", "Rubber strip", .8))), pick("barge", "Coupling wires", (("none", "On the winches"), ("wires", "Forward to a barge", 0))), pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5))))),
    house("pusher_house", "Long low house, wheelhouse that rises", Push, _house, lambda g: (g.back, g.front), _rooms, lambda g: 30 * g.k * g.kb, lambda g: (g.mid + 1.2, g.up + 1.9), ships=SHIPS, far=_house_far, limits=(115000, 48000, 4600),
          fields=(pick("lift", "The wheelhouse is", (("down", "Down"), ("up", "Up, to look over barges", .3)), "House"), pick("mast", "Mast", (("up", "Upright"), ("down", "Laid down aft", .2)), "House"), pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"))),
)
