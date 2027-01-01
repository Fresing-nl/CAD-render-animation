"""What turns on a walking excavator's ring (task 0908b): a short round upper part. The counterweight is a thick shell that hugs the engine from behind, over it the
hood in one curve with its doors, grilles and gaps, right in front the tank with the steps; the frame with the two plates the boom hangs in.

The large surfaces are one body, drawn upright and even, cut into its pieces and only then bent (``Bend``): so a gap, a door, a grille and a letter follow the same
curve. Places are metres from the ring's middle at scale 1 = 14 t, z = 0 the ring's upper face.
"""
from __future__ import annotations

import math

import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import BOTH, drawn, pick, tube
from ..kit import FRONT, SIDE, TOP, Model, rbox, rounded
from . import excavator_house as H
from ._kit import Body, Drive, Weight
from .walker_frame import PAINT, edge, every, few, sign, sign_wide, upright

K, m3 = X.K, X.m3
W, REAR, ROUND, FRONT_AT, TOP_AT = 1.20, 1.45, .98, -.425, .95        # half as wide, how far its rear reaches, its rear corners' radius, where the hood begins, how high it is
AHEAD = .30                                                           # so far the round body would go on under the cab
SPLIT = [(-.30, .20), (-.43, .245), (-.88, .455), (-1.70, .455)]     # between counterweight and hood, seen from the side


class Bend:
    """The way from the upright body to the real one: its flanks lean in, its top falls to the rear, where it leans forward too."""
    def __init__(self, v):
        self.k = dict(v.n).get("leg", 1.0)
        self.cx, _y, self.z0 = v.ring
        self.mid = v.arm[1]

    def __call__(self, P) -> np.ndarray:
        P = np.asarray(P, float)
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        t = np.clip((z - .30) / .66, 0, 1.1) ** 2                      # (leaning more and more: never back again)
        r = np.clip((-.42 - x) / 1.05, 0, 1.1) ** 2.2
        return np.stack([x + .085 * t * r, y * (1 - .070 * t), z - .165 * t * r - .020 * (y / W) ** 2 * t], 1) * self.k + [self.cx, 0, self.z0]

    def turn(self, P, N) -> np.ndarray:
        """Which way a surface looks once it is bent."""
        e = 1e-4
        J = np.stack([(self(P + e * d) - self(P - e * d)) / (2 * e) for d in np.eye(3)], 2)      # J[i, :, j] = d place / d j
        n = np.linalg.solve(np.transpose(J, (0, 2, 1)), np.asarray(N, float)[:, :, None])[:, :, 0]
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]

    def part(self, p):
        return X.Part(p.name, p.mat, self(p.V), p.T, self.turn(p.V, p.N), p.node)

    def at(self, P, N) -> tuple:
        P, N = np.asarray(P, float)[None], np.asarray(N, float)[None]
        return self(P)[0], self.turn(P, N)[0]

    # ---- along the rear: s = metres to the right of its middle, round the corners and on along the flanks
    def on(self, s, z, out=0.0) -> tuple:
        """A place on the upright body's side and the way out there, bent."""
        q, a = (1 if s > 0 else -1), abs(s)
        flat, arc = W - ROUND, ROUND * math.pi / 2
        if a <= flat:
            p, n = (-REAR, -q * a), (-1.0, 0.0)
        elif a <= flat + arc:
            t = (a - flat) / ROUND
            p, n = (-REAR + ROUND - ROUND * math.cos(t), -q * (flat + ROUND * math.sin(t))), (-math.cos(t), -q * math.sin(t))
        else:
            p, n = (-REAR + ROUND + a - flat - arc, -q * W), (0.0, -float(q))
        P, N = self.at((*p, z), (*n, 0.0))
        return P + N * out, N

    def laid(self, ps, s0, z0) -> list:
        """Flat thin pieces (u to the right, v up) laid on the side."""
        out = []
        for p in every(ps):
            got = [self.on(s0 + a / self.k, z0 + b / self.k, c) for a, b, c in p.V]
            out.append(X.Part(p.name, p.mat, np.array([g[0] for g in got]), p.T, np.array([g[1] for g in got]) if np.ptp(p.V[:, 2]) < 1e-6 else p.N, p.node))
            if np.ptp(p.V[:, 2]) > 1e-6:
                out[-1] = K.part(p.name, p.mat, out[-1].V, p.T, 40)
        return out


def outline(n, d=0.0) -> list:
    """Its plan, ``n`` steps round each rear corner, ``d`` further in: from ahead of its front, where ``Shell`` cuts it straight, round the rear."""
    t = np.linspace(0, math.pi / 2, n + 1)
    arc = np.stack([-REAR + ROUND - (ROUND - d) * np.sin(t), -(W - ROUND) - (ROUND - d) * np.cos(t)], 1)
    P = np.concatenate([[(FRONT_AT + AHEAD, -(W - d))], arc])
    return [*map(tuple, P), *map(tuple, P[::-1] * [1, -1])]


class Shell:
    """The rounded body behind the cab: whole, as a skin and as thinner bodies inside it."""
    def __init__(self, z0=.02, z1=TOP_AT, rims=(.05, .115)):
        self.z, self.rims = (z0, z1), rims
        self.n, self.seg = pick(24, 9, 3), pick(9, 3, 1)
        self.curve = X.Curve(outline(96), 0, TOP, z0, z1, rims) if X.near() else None

    def body(self, d=0.0):
        """It, ``d`` further in."""
        far = d > .03
        M = X.cushion(outline(max(4, self.n // 2) if far else self.n, d), 0, TOP, self.z[0] + d, self.z[1] - d, tuple(max(r - d, .003) for r in self.rims) if d else self.rims, 1, max(1, self.seg // 2) if far else self.seg)
        return M.trim_by_plane((-1.0, 0, 0), d - FRONT_AT)

    def piece(self, name, mat, M, B, true=True, long=0.0):
        """A piece cut out of it, in triangles short enough to be bent."""
        M = M.refine_to_length(long or pick(.17, .36, .9)) if X.near() else M
        p = X.solid(name, mat, M, 32)
        if true and self.curve is not None:
            p = X.true(p, self.curve)
        return B.part(p)


def side(o, a, b):
    return X.prism(o if not isinstance(o, (np.ndarray, list)) else X.cross(np.asarray(o, float)), SIDE, a, b)


def flap(B, S, holes, way=SIDE, a=-2.0, b=2.0, deep=.030, pitch=.032) -> list:
    """What fills an opening in the skin: slats along the same curve, slanting, over a dark back."""
    room = X.prism(holes, way, a, b)
    ring = S.body(.010) - S.body(.010 + deep)
    out = [S.piece("GRILLE", "dark", (S.body(.044) - S.body(.052)) ^ X.prism(holes.offset(.02, m3.JoinType.Round), way, a, b), B, False)]
    box = np.array(room.bounding_box())
    pitch = pitch if K.close() else 2.8 * pitch
    if way is TOP:                                                    # slats lie across
        q = np.arange(box[0] + pitch / 2, box[3], pitch)
        cuts = [X.prism(X.cross([(c - .006, S.z[1] - .05), (c + .002, S.z[1] - .05), (c + .010, S.z[1]), (c + .002, S.z[1])]), SIDE, -2, 2) for c in q]
    else:
        q = np.arange(box[2] + pitch / 2, box[5], pitch)
        cuts = [m3.Manifold.cube((5.0, 5.0, .0075 if K.close() else .012), True).translate((0, 0, float(c))) for c in q]
    got = ring ^ room ^ m3.Manifold.batch_boolean(cuts, m3.OpType.Add)
    out.append(S.piece("GRILLE", "blackpaint", got, B, False))
    return out


# --------------------------------------------------------------------------------------------- the frame that turns
@drawn
def house(v):
    B = Bend(v)
    k, mid = B.k, B.mid
    x, z = lambda q: B.cx + q * k, lambda q: B.z0 + q * k             # noqa: E731
    f = H.Frame(v)
    f.mid, f.half, f.boom, f.ram = mid, W * k, v.arm_wide / 2, .2725 * k
    out = [*tub(B, x, z), *feet(v, f, x, z), *H.middle(f), *tank(v, B, x, z), *hood(B)]
    if X.near():
        out += rails(B, x, z)
    m = Model(every(out))
    m.boxes = [((.9 * k, 2 * W * k, .8 * k), (x(-.9), 0, z(.45))), ((1.4 * k, .60 * k, .7 * k), (x(.3), -.88 * k, z(.40)))]
    return m


def tub(B, x, z) -> list:
    """The turning frame itself: a flat boat under cab, boom and tank, its lower edge round, cut back in the middle where the boom and its cylinders go down; the plate over the ring with its screws."""
    k = B.k
    o, rr = [(FRONT_AT + .01, -W + .012), (1.085, -W + .012), (1.085, -.60), (.66, -.55), (.66, .17), (1.265, .22), (1.265, W - .012), (FRONT_AT + .01, W - .012)], [.056, .16, .056, .06, .06, .056, .16, .056]
    o = [(a * k + B.cx, b * k) for a, b in o]
    r = [q * k for q in rr]
    if not X.near():
        return [X.slab("FRAME", PAINT, o, TOP, z(.0), z(.12), 0)]
    out = [X.pressed("FRAME", PAINT, o, r, TOP, z(.0), z(.120), (.055 * k, .010), n=pick(8, 4, 1), seg=pick(6, 3, 1))]
    out.append(X.slab("FRAME", "chassis", X.circle(B.cx, 0, .50 * k, pick(48, 20, 8)), TOP, z(-.008), z(.01), 0))
    # a towing eye and a step under the cab, their screws
    for q in BOTH:
        a = 1.265 if q > 0 else 1.085
        out += [X.slab("STEP", PAINT, rounded([(x(a - .002), q * (W - .16) * k), (x(a + .075), q * (W - .19) * k), (x(a + .075), q * (W - .50) * k), (x(a - .002), q * (W - .53) * k)][::q], [0, .03 * k, .03 * k, 0], 4), TOP, z(.030), z(.038), edge(.002), seg=1)]
        out += few(H.grip(rounded([(x(a + .004), q * (W - .19) * k), (x(a + .062), q * (W - .21) * k), (x(a + .062), q * (W - .48) * k), (x(a + .004), q * (W - .50) * k)][::q], .012, 2), z(.0375), PAINT, "STEP", .060))
    # signs along its edge, a battery switch under a guard
    out += few(p.moved(*K.against((x(.55), W * k - .0118, z(.075)), (0, 1, 0))) for p in K.sticker("load", .085))
    out += few(X.turned("BATTERY SWITCH", "lens_red", [(0, 0), (.026, 0), (.026, .010), (.010, .014), (.010, .030), (0, .030)], 16).moved(t=(x(-.20), (W - .012) * k, z(.070))),
               X.slab("BATTERY SWITCH", "signal", X.circle(x(-.20), z(.070), .040, 20), SIDE, (W - .013) * k, (W - .012) * k + .001, 0))
    return out


def feet(v, f, x, z) -> list:
    """The two plates the boom hangs in, from its pin back to the counterweight, their ribs, the pin; the cross box its two cylinders stand on."""
    k, mid = f.k / .737, v.arm[1]
    px, pz = v.arm[0], v.arm[2]
    y0 = f.boom + .020 * k
    if not X.near():
        return [X.slab("ARM FOOT", PAINT, [(px + .28 * k, z(.10)), (px - .75 * k, z(.10)), (px - .30 * k, pz), (px, pz + .10 * k), (px + .11 * k, pz)], SIDE, *sorted((mid + q * y0, mid + q * (y0 + .034 * k))), 0) for q in BOTH]
    out = []
    for q in BOTH:
        o = rounded([(px + .30 * k, z(.115)), (px + .23 * k, z(.24)), (px + .125 * k, pz - .02 * k), (px + .105 * k, pz + .07 * k), (px + .03 * k, pz + .118 * k), (px - .06 * k, pz + .112 * k), (px - .17 * k, pz + .05 * k), (px - .50 * k, z(.30)), (px - .78 * k, z(.19)), (px - .78 * k, z(.115))],
                    [0, .18 * k, .08 * k, .07 * k, .07 * k, .07 * k, .16 * k, .5 * k, .05 * k, 0], pick(8, 3, 1))
        a, b = sorted((mid + q * y0, mid + q * (y0 + .026 * k)))
        out.append(X.slab("ARM FOOT", PAINT, o, SIDE, a, b, edge(.004), seg=1))
        ring = [(0, y0 + .025 * k), (.110 * k, y0 + .025 * k), (.110 * k, y0 + .036 * k), (.105 * k, y0 + .041 * k), (0, y0 + .041 * k)]
        out.append(X.turned("ARM FOOT", PAINT, ring if q > 0 else [(r, -w) for r, w in ring[::-1]], pick(32, 14, 6)).moved(t=(px, mid, pz)))
        P = np.asarray(o, float)
        strip = P[(P[:, 0] < px - .10 * k) & (P[:, 1] > z(.195))]
        if len(strip) > 2:                                             # a flat strip welded on its falling strip
            strip = strip[np.argsort(-strip[:, 0])]
            t = X.shifted(strip, .012 * k)
            out.append(X.slab("ARM FOOT", PAINT, np.concatenate([strip, t[::-1]]), SIDE, *sorted((mid + q * (y0 - .018 * k), mid + q * (y0 + .055 * k))), edge(.002), seg=1))
            out += X.bead(strip, mid + q * (y0 + .026 * k), -1, q, .006, PAINT)
        for d, h in ((.10, .33), (-.42, .22)):
            out.append(X.slab("ARM FOOT", PAINT, rounded([(mid + q * (y0 + .024 * k), z(.115)), (mid + q * (y0 + .14 * k), z(.115)), (mid + q * (y0 + .14 * k), z(.145)), (mid + q * (y0 + .045 * k), z(h)), (mid + q * (y0 + .024 * k), z(h))], [0, 0, .015, .05, 0], pick(4, 2, 1)), FRONT, px + d * k - .006, px + d * k + .006, edge(.002), seg=1))
    out += X.pin("ARM PIN", (px, mid, pz), y0 + .058 * k, .044 * k, 1, 200, mat="zinc")
    out += [p for q in BOTH for p in X.shim((px, 0, pz), .046 * k, .085 * k, *sorted((mid + q * (f.boom + .0165 * k), mid + q * (y0 - .0005))))]
    out += few(p.moved(*K.against((px - .33 * k, mid + q * (y0 + .0268 * k), z(.235)), (0, q, 0))) for q in BOTH for p in K.sticker("warn", .095 * k))
    return out


def lifted(ps, B) -> list:
    """Pieces drawn upright, bent as the shell is."""
    return [B.part(p) for p in every(ps)]


def fine(B, name, mat, corners, radii, frame, w0, w1, r):
    """``pressed`` in triangles short enough to be bent. (A corner of a smaller radius than ``r`` makes its end face fold over itself.)"""
    M = X.cushion(corners, radii, frame, w0, w1, r, pick(9, 4, 1), pick(6, 3, 1))
    q = X.solid(name, mat, M.refine_to_length(pick(.16, .34, .9)) if X.near() else M, 32)
    return B.part(X.true(q, X.Curve(corners, radii, frame, w0, w1, r)) if X.near() else q)


def tank(v, B, x, z) -> list:
    """Right beside the boom: the tank with its filler cap and level glass, before it the box one climbs up on, both leaning in as the hood does."""
    k, yi, yo = B.k, -.545, -W
    P = lambda pts: [(a, b) for a, b in pts]                          # noqa: E731
    if not X.near():
        return [X.slab("TANK", "body", [(x(a), z(b)) for a, b in ((-.40, .12), (1.06, .12), (1.04, .42), (.56, .46), (.50, .84), (-.40, .86))], SIDE, yo * k, yi * k, 0)]
    t_o, t_r = P([(FRONT_AT + .012, .128), (.545, .128), (.520, .845), (FRONT_AT + .012, .845)]), [.062, .062, .10, .062]
    b_o, b_r = P([(.556, .128), (1.075, .128), (1.030, .400), (.945, .455), (.552, .455)]), [.042, .045, .08, .08, .042]
    out = [fine(B, "TANK", "body", t_o, t_r, SIDE, yo, yi, .060), fine(B, "TOOL BOX", "body", b_o, b_r, SIDE, yo, yi, .040)]
    # in the box a step let in, open to the outside and to the front
    if K.close():
        o = rounded([(.70, .165), (.955, .165), (.935, .315), (.70, .315)], .035, 5)
        out += lifted([X.slab("STEP", "dark", o, SIDE, yo - .0008, yo + .001, 0)], B)
        out += lifted([X.slab("STEP", PAINT, K.grown(o, .016), SIDE, yo - .010, yo + .003, .004, seg=2, holes=[o]), rbox("STEP", PAINT, (.236, .030, .012), (.826, yo - .013, .176), .003, 1)], B)
        # its lid's gap, two rubber latches, the hinges
        side_ = rounded(b_o, b_r, 40)
        for s in BOTH:
            at, n = K.hit(K.ext(side_, SIDE, yo, yi, .040), (1.6, (yi + yo) / 2 + s * .17, .33), (-1, 0, 0))
            w = K.against(*B.at(at, n))
            out += [p.moved(*w) for p in H.latch((0, 0, 0), (0, 0, 1), (0, 1, 0))]
        gap = np.array([K.hit(K.ext(side_, SIDE, yo, yi, .040), (1.6, y, .245), (-1, 0, 0))[0] for y in np.linspace(yo + .045, yi - .045, 10)])
        out.append(tube("LID GAP", "dark", B(gap + [.0005, 0, 0]), .0035, 5))
        out += [p for s in BOTH for p in every(X.hinge(B([(.60, (yi + yo) / 2 + s * .19, .4545)])[0], (0, 1, 0), (0, 0, 1), .07))]
    top = lambda a, b, o=0.0: B([(a, b, .845 + o)])[0]                # noqa: E731
    g = rounded([(.94, yo + .07), (.63, yo + .07), (.63, yi - .06), (.94, yi - .06)], .03, 4)
    out += lifted(H.grip(g, .4535, pitch=.075), B)
    g = rounded([(.46, yo + .10), (.05, yo + .10), (.05, yi - .10), (.46, yi - .10)], .03, 4)
    out += lifted(H.grip(g, .8435, pitch=.075), B)
    cap = top(-.12, yo + .19)
    out += [p.moved(t=cap) for p in (X.revolve("FILLER CAP", "blackpaint", [(0, .0), (.070, .0), (.070, .012), (.056, .016), (.056, .046), (.050, .054), (0, .054)], pick(30, 12, 5), "z", 32), *few(rbox("FILLER CAP", "blackpaint", (.09, .016, .016), (0, 0, .060), .005, 1), tube("LOCK", "zinc", [(.040, 0, .050), (.040, 0, .066)], .008, 8)))]
    out += few(X.revolve("OIL TANK LID", "body", [(0, -.004), (.085, -.004), (.085, .010), (.072, .012), (.066, .020), (0, .020)], 36, "z").moved(t=top(-.12, yi - .15)), *(X.screw(top(-.12, yi - .15) + [.077 * math.cos(q * math.pi / 3), .077 * math.sin(q * math.pi / 3), .010], (0, 0, 1), .009, "zinc", washer=False) for q in range(6)))
    out += lifted(few(X.slab("LEVEL GLASS", "blackpaint", rounded([(.36, .42), (.415, .42), (.415, .66), (.36, .66)], .014, 4), SIDE, yo - .010, yo + .002, .002), X.slab("LEVEL GLASS", "pane", rounded([(.372, .445), (.403, .445), (.403, .635), (.372, .635)], .010, 4), SIDE, yo - .0115, yo - .0095, 0)), B)
    # a door in the tank's flank over the pump and the batteries: a gap round it, a latch, its hinges
    if K.close():
        o = rounded([(-.36, .20), (.24, .20), (.22, .70), (-.36, .70)], .035, 6)
        o = np.concatenate([np.linspace(p, q, max(1, int(np.linalg.norm(q - p) / .06)) + 1, endpoint=False) for p, q in zip(o, np.roll(o, -1, 0))])
        out.append(tube("DOOR GAP", "dark", B(np.column_stack([o[:, 0], np.full(len(o), yo + .0008), o[:, 1]])), .0032, 5, closed=True))
        out += placed(H.latch((0, 0, 0), (0, 0, 1), (0, 1, 0)), B, (.165, yo, .46), (0, -1, 0))
        for zz in (.30, .60):
            at, n = B.at((-.362, yo, zz), (0, -1, 0))
            out += X.hinge(at + n * .0005, (0, 0, 1), n, .070)
        out += placed(K.sticker("load", .10), B, (.02, yo - .0004, .30), (0, -1, 0)) + placed(K.sticker("warn", .085), B, (.44, yo - .0004, .26), (0, -1, 0))
    out += extinguisher(np.array([x(.60), (yi - .10) * k, z(.50)]), k)
    return out


def placed(ps, B, at, to) -> list:
    """A small flat piece on a flank of the upright body, bent with it as a whole."""
    w = K.against(*B.at(at, to))
    return [p.moved(*w) for p in every(ps)]


def extinguisher(at, k) -> list:
    """The fire extinguisher in its cradle on the step box, before the tank."""
    x, y, z = at
    return few(X.revolve("EXTINGUISHER", "gasred", [(0, 0), (.045, 0), (.052, .008), (.052, .255), (.044, .282), (.020, .298), (.016, .312), (0, .312)], 24, "z", 35).moved(t=(x, y, z - .04)), tube("EXTINGUISHER", "blackpaint", [(x, y, z + .27), (x, y, z + .300), (x + .045, y, z + .318)], .009, 8),
               rbox("EXTINGUISHER", "blackpaint", (.085, .018, .010), (x + .010, y, z + .298), .002, 1), tube("EXTINGUISHER", "hose", K.through([(x, y + .018, z + .27), (x + .03, y + .060, z + .24), (x + .035, y + .062, z + .10)], .03), .008, 7),
               *(X.revolve("EXTINGUISHER", "blackpaint", [(.0515, 0), (.0545, 0), (.0545, .020), (.0515, .020)], 24, "z").moved(t=(x, y, z + q)) for q in (.03, .15)), rbox("EXTINGUISHER", "blackpaint", (.012, .05, .24), (x - .056, y, z + .09), .002, 1))


def rails(B, x, z) -> list:
    """What one holds on to: beside the steps up to the tank, and round the tank's top."""
    out, k = [], B.k
    P = lambda *q: [tuple(p) for p in B(np.array(q, float))]          # noqa: E731
    yo = -W + .075
    foot = lambda q: (B([q])[0], (0, 0, 1), (0, 1, 0))                           # noqa: E731
    out += H.rail(P((.985, yo, .435), (.930, yo, .95), (.560, yo, 1.40), (.10, yo, 1.40), (.10, yo, .842)), r=.0145, bend=.11, mat="blackpaint", feet=[foot((.10, yo, .8445))])
    out += H.rail(P((.735, yo, 1.185), (.10, yo, 1.125)), r=.011, bend=.02, mat="blackpaint")
    # a mirror on it, its glass to the rear
    at = B([(.86, yo, 1.06)])[0]
    w = K.against(at + np.array([.07, -.07, .10]) * k, (-1.0, -.10, -.05))
    o = rounded([(-.075, -.13), (.075, -.13), (.075, .13), (-.075, .13)], .035, pick(7, 3, 1))
    out += [tube("MIRROR ARM", "blackpaint", [at, at + [.05, -.045, .02], at + [.075, -.07, .07]], .009, pick(8, 5, 3)), X.slab("MIRROR", "plastic", o, K.FLAT, -.045, 0, .018).moved(*w), X.slab("MIRROR GLASS", "chrome", K.grown(o, -.012), K.FLAT, -.002, .0008, 0).moved(*w)]
    return out


# --------------------------------------------------------------------------------------------- hood and engine
SIDE_GRILLE = [(-.545, .455), (-.875, .565), (-1.075, .565), (-1.045, .735), (-.545, .735)]
DOOR = [(-.470, .315), (-.880, .500), (-1.205, .500), (-1.165, .795), (-.470, .795)]


def above(d, a=-2.5, b=2.5):
    """The room over the line between counterweight and hood, ``d`` clear of it."""
    P = np.array(SPLIT) + [0, d]
    return side([(1.0, P[0][1]), *P, (-1.8, P[-1][1]), (-1.8, 3.0), (1.0, 3.0)], a, b)


def openings() -> tuple:
    """(the side doors, their grilles, the rear grille, the one on top) as cross sections, in the way each is cut."""
    cs = lambda o, r: X.cross(rounded(np.array(o), r, pick(6, 3, 1)))      # noqa: E731
    return cs(DOOR, [.05, .09, .06, .07, .05]), cs(SIDE_GRILLE, [.05, .10, .05, .05, .05]), cs([(-.62, .535), (.62, .535), (.56, .755), (-.56, .755)], .05), cs([(-1.02, -.60), (-.62, -.60), (-.62, .02), (-1.02, .02)], .05)


def grow(c, d):
    return c.offset(d, m3.JoinType.Round, 2.0, 24)


def hood(B) -> list:
    """The hood over the engine: one curve from flank to flank, a door cut into each side, its hinges and latches."""
    S = Shell()
    if not X.near():
        P = B(np.array([(FRONT_AT, W, .25), (-.9, 1.09, .455), (-REAR, .3, .455), (FRONT_AT, W, TOP_AT), (-.9, 1.02, TOP_AT), (-REAR + .06, .3, TOP_AT)]))
        o, t = np.concatenate([P[:3], P[2::-1] * [1, -1, 1]]), np.concatenate([P[3:], P[:2:-1] * [1, -1, 1]])
        T = [q for i in range(6) for q in ((i, (i + 1) % 6, 6 + (i + 1) % 6), (i, 6 + (i + 1) % 6, 6 + i))] + [(6, 6 + i, 7 + i) for i in range(1, 5)]
        return [K.part("HOOD", "body", np.concatenate([o, t]), np.array(T)[:, ::-1], 40)]
    d, g, back, top = openings()
    skin = (S.body() - S.body(.032)) ^ above(.0045)
    out = [S.piece("HOOD", "body", skin - side(grow(d, .004), -3, 3) - X.prism(back, FRONT, -2.2, -1.0) - X.prism(top, TOP, .7, 1.2), B)]
    out.append(S.piece("ENGINE DOOR", "body", ((S.body() - S.body(.026)) ^ side(grow(d, -.004), -3, 3)) - side(g, -3, 3), B))
    if K.close():
        for q in BOTH:
            for zz in (.42, .70):
                at, n = B.at((-.466, q * W, zz), (0, q, 0))
                out += X.hinge(at + n * .0005, (0, 0, 1), n, .075)
            out += [p.moved(*K.against(*B.on(-q * (.22 + ROUND * math.pi / 2 - .68), .655))) for p in H.latch((0, 0, 0), (0, 0, 1), (0, 1, 0))]
            t = B.on(-q * .80, .495)                                  # what holds the hood down on the counterweight
            out += [p.moved(*K.against(*t)) for p in (X.slab("HOOD LATCH", "rubber", rounded([(-.022, -.040), (.022, -.040), (.022, .052), (-.022, .052)], .009, 3), K.FLAT, -.004, .012, edge(.004), seg=1), tube("HOOD LATCH", "zinc", [(-.017, .030, .010), (-.017, -.062, .010), (.017, -.062, .010), (.017, .030, .010)], .0035, 6))]
    P = B([(-.62, .25, TOP_AT - .002), (-.62, .25, TOP_AT + .04), (-.86, .25, TOP_AT + .045), (-.86, .25, TOP_AT - .002)])
    return out + H.rail([tuple(q) for q in P], r=.010, bend=.03, mat="blackpaint")


@drawn
def diesel(v):
    """What one sees of the engine: dark behind its grilles, the exhaust through the hood, the air cleaner's pot."""
    B, S = Bend(v), Shell()
    ex = np.array(v.exhaust, float)
    p0 = B([((ex[0] - B.cx) / B.k, ex[1] / B.k, TOP_AT)])[0]
    if not X.near():
        return Model([tube("EXHAUST", "blackpaint", [p0 - [0, 0, .1], p0 + [-.02, 0, .42]], .045, 4)])
    _d, g, back, top = openings()
    holes = ((g, SIDE, -3, 3), (back, FRONT, -2.2, -1.0), (top, TOP, .7, 1.2))
    out = [S.piece("ENGINE", "dark", S.body(.050) ^ above(-.02), B, False, .40)]
    for c, way, a, b in holes:
        out += flap(B, S, c, way, a, b)
        out += few(S.piece("GRILLE FRAME", "blackpaint", (S.body(-.0035) - S.body(.010)) ^ X.prism(grow(c, .012) - grow(c, -.004), way, a, b), B, False)) if K.close() else []
    r = .042 * B.k
    out.append(X.revolve("EXHAUST", "blackpaint", [(0, -.03), (r + .040, -.03), (r + .040, .010), (r + .018, .026), (r + .008, .030), (0, .030)], pick(32, 14, 6), "z").moved(t=p0))
    pts = K.through([p0, p0 + [0, 0, .22], p0 + [-.012, 0, .34], p0 + [-.085, 0, .43]], .025 if K.close() else .09)
    out += X.open_pipe("EXHAUST", "stainless", pts, r, .003, .14, pick(24, 11, 5))
    out += few(X.revolve("EXHAUST", "blackpaint", [(r + .011, .055), (r + .014, .055), (r + .014, .235), (r + .011, .235)], 28, "z").moved(t=p0))
    # the air cleaner's pot
    a0 = B([(-.80, .62, TOP_AT)])[0]
    out.append(X.revolve("AIR CLEANER", "blackpaint", [(0, -.03), (.046, -.03), (.046, .055), (.082, .075), (.090, .090), (.090, .175), (.080, .200), (.045, .214), (0, .218)], pick(28, 12, 6), "z", 35).moved(t=a0))
    for i in range(14):
        t = i * math.pi / 7
        out += few(rbox("AIR CLEANER", "dark", (.004, .010, .055), (.0895, 0, 0), 0, 0).moved(np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.0]]), a0 + [0, 0, .133]))
    return Model(every(out))


# --------------------------------------------------------------------------------------------- the counterweight
@drawn
def weight(v):
    """A thick cast shell round the engine's foot from door to door, lamps let in at both corners, an eye on each side, its name behind."""
    B = Bend(v)
    k = B.k
    if not X.near():
        P = B(np.array([(FRONT_AT, W, .02), (-.95, 1.06, .02), (-REAR, .3, .02)]))[:, :2]
        return Model([X.slab("COUNTERWEIGHT", PAINT, np.concatenate([P, P[::-1] * [1, -1]]), TOP, B.z0 + .02 * k, B.z0 + .46 * k, 0)])
    S = Shell()
    M = S.body() - above(-.0045)
    lamps = [(q, .30) for q in (-1, 1)]
    out = []
    p = S.piece("COUNTERWEIGHT", PAINT, M, B)
    out.append(p)
    # its lamps: a black house in each corner with red, amber and white in it
    for q, zc in lamps:
        s = q * 1.02
        o = rounded([(-.135, -.052), (.135, -.052), (.135, .052), (-.135, .052)], .024, pick(5, 2, 1))
        w = K.against(*B.on(s, zc))
        out.append(X.slab("TAIL LAMP", "blackpaint", o, K.FLAT, -.03, .012, .004, seg=pick(2, 1, 1)).moved(*w))
        for a, b, mat in ((-.125, -.045, "lens_red"), (-.040, .040, "lens_amber"), (.045, .125, "lens_white")):
            a, b = (a, b) if q < 0 else (-b, -a)
            out.append(X.slab("TAIL LAMP", mat, rounded([(a, -.040), (b, -.040), (b, .040), (a, .040)], .014, pick(4, 1, 1)), K.FLAT, .010, .020, .005, seg=pick(2, 1, 1), both=False).moved(*w))
    # a towing pin in its mouth, in the middle at the bottom
    P, n = B.on(0, .115)
    w = K.against(P, n)
    out += [X.slab("TOW MOUTH", PAINT, rounded([(-.10, -.055), (.10, -.055), (.10, .055), (-.10, .055)], .028, pick(5, 2, 1)), K.FLAT, -.01, .032, .010, seg=pick(3, 1, 1), holes=[rounded([(-.065, -.030), (.065, -.030), (.065, .030), (-.065, .030)], .016, pick(4, 2, 1))]).moved(*w),
            X.slab("TOW MOUTH", "dark", [(-.07, -.034), (.07, -.034), (.07, .034), (-.07, .034)], K.FLAT, .0005, .003, 0).moved(*w), *few(tube("TOW PIN", "zinc", [(0, -.050, .018), (0, .085, .018)], .013, 12).moved(*w), tube("TOW PIN", "zinc", [(0, .085, .018), (0, .092, .018)], .024, 12).moved(*w))]
    # an eye of thick bar on each side
    for q in BOTH:
        P, n = B.on(q * 1.42, .335)
        at = [P + n * -.01 + np.array([0, 0, .055]), P + n * .050 + np.array([0, 0, .05]), P + n * .072, P + n * .050 - np.array([0, 0, .05]), P - n * .01 - np.array([0, 0, .055])]
        out.append(tube("LIFTING EYE", PAINT, K.through(at, .02 if K.close() else .05), .0125, pick(10, 5, 4)))
    # the camera over the name, its number, signs
    P, n = B.on(0, .415)
    w = K.against(P, n - [0, 0, .25])
    out += few(p.moved(*w) for p in (X.slab("CAMERA", "blackpaint", rounded([(-.036, -.028), (.036, -.028), (.036, .028), (-.036, .028)], .010, 4), K.FLAT, -.03, .038, .007, seg=2), X.slab("CAMERA", "blackpaint", [(-.040, .024), (.040, .024), (.040, .031), (-.040, .031)], K.FLAT, -.02, .060, edge(.002), seg=1), X.turned("CAMERA", "pane", [(0, 0), (.016, 0), (.014, .005), (0, .007)], 18).moved(np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1, 0]]), (0, 0, .038))))
    high = .125 * k                                                   # (in upright pieces, so that they bend with the casting)
    let = [p.moved(t=(-sign_wide("FR 14 W", high) / 2, -high / 2, .004)) for p in sign("FR 14 W", high, "white")]
    out += B.laid(let, -.44, .275)                                    # (beside the tow mouth, not over it)
    out += few(*B.laid([p.moved(t=(0, 0, .0015)) for p in K.sticker("warn", .10)], .44, .275))
    m = Model(every(out))
    m.boxes = [((.6 * k, 1.9 * k, .45 * k), (B.cx - 1.15 * k, 0, B.z0 + .24 * k))]
    return m


ASKS = ("ring", "width", "n", "arm", "arm_wide", "exhaust")
MODULES = (Body("walker", "Short round upper part", house, weight=5, asks=ASKS, base="walk_frame"), Drive("walker_diesel", "Diesel under a round hood", diesel, weight=5, asks=ASKS), Weight("walker_shell", "Shell round the engine", weight, weight=5, asks=ASKS))
