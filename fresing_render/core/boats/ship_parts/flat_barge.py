"""Flat barge (task 0892e): a towed deck with raked ends and skegs; as she is, with loading ramps that turn down onto a quay or a beach, or with side walls for stone and sand. Read from the makers'
drawings of 23 to 63 m and mixed; no yard's barge."""
import math
from dataclasses import replace

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, close, cyl, light
from ..hull import arrays, side_prism
from ..model import Move
from ...vehicles.kit import part, tube
from ._barge import Box, lamps as lights, tyres
from ._harbour import hull, pick, slabs
from .barges import PEOPLE

E = np.array


class Flat(Box):
    """Drawn at 63 x 16.5 m."""
    base, corner, flare, bilge, area = 63.0, (.6, .6), (.02, .02), .30, (.08, .92)

    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        self.b = B / 2 - .02
        self.x0, self.x1 = -L / 2 + .02, L / 2 - .02
        self.l = self.x1 - self.x0
        self.k = self.l / self.base
        self.up = min(.92, .47 * D / T)                                   # her ends' bottom lies so high
        self.q = min(1.0, max(.72, (B / 16.5) ** .5))                      # bollards and lugs: a small barge has lighter ones
        self.ramp = min(11.7, max(4.5, 2 * self.b - 4.6))                  # how wide the way for a ramp is
        self.panels = max(3, int(round(self.ramp / 1.5)))
        self.reach = min(8.0, max(4.5, .125 * L + .2))                     # a ramp's length
        self.wall = min(4.4, max(2.6, .27 * B))

    def form(self):
        m = min(4.9, .14 * self.L + .2)                                     # her ends rise over so many metres, longer or not
        from ..harbour_kit import Drawn
        S = G.block(self.b, self.T, self.D, self.x0, self.x1, self.corner, ((m, self.up), (m, self.up)), self.flare, self.bilge)
        return Drawn(S, self.D, self.T, ((-99, self.main),), (self.x0 + self.area[0] * self.l, self.x0 + self.area[1] * self.l), {}, self.cut, 1.0)

    def cut(self, form, M, fine):
        z = -self.T
        m = min(4.9, .14 * self.L + .2)
        for s in (1, -1):                                                  # two skegs under her stern keep her straight behind a tug
            y = s * .55 * self.b
            top = z + self.T * self.up
            M = M + side_prism([(self.x0 + .35, top - .02), (self.x0 + .35, z + .42), (self.x0 + 1.0, z + .04), (self.x0 + m + 1.6, z + .04), (self.x0 + m + 1.6, z + .5), (self.x0 + m * .5, top + .12)], y - .09, y + .09)
        if fine[1] >= 60:
            w = self.ramp / 2
            for x in (self.x0, self.x1):                                   # the recess a ramp hangs in
                d = 1 if x < 0 else -1
                M = M - G.S.box(sorted((x - d * .5, x + d * .32)), (-w, w), (self.main - .34, 99))
        return M


def bollard_pair(at, s, q):
    """Two posts on a flush box at her side, a rod through their heads."""
    x, y, z = at
    if light():
        return [cyl("BOLLARD", "gear", (x + d * q, y, z), (x + d * q, y, z + .8 * q), .18 * q, 5) for d in (-.40, .40)]
    out = [box("BOLLARD PLATE", "gear", (1.40 * q, .72 * q, .05), (x, y, z + .025), .008)]
    for d in (-.40, .40):
        c = x + d * q
        out += [cyl("BOLLARD", "gear", (c, y, z), (c, y, z + .80 * q), .165 * q, by(24, 12, 5)), cyl("BOLLARD HEAD", "gear", (c, y, z + .74 * q), (c, y, z + .80 * q), .20 * q, by(20, 10, 5)), tube("BOLLARD BAR", "gear", [(c, y - .30 * q, z + .62 * q), (c, y + .30 * q, z + .62 * q)], .035 * q, by(10, 6, 4))]
    if not light():
        out += [box("BOLLARD RIB", "gear", (.02, .60 * q, .20), (x + d * q, y, z + .12), 0, seg=0) for d in (-.62, .0, .62)]
    return K.boxed(out)


def oval_lid(at, q=1.0):
    """An oval flush lid with its bolts."""
    x, y, z = at
    n = by(28, 14, 8)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    line = lambda g: [(x + (.30 + g) * math.cos(t) + .12 * np.sign(math.cos(t)), y + (.24 + g) * math.sin(t)) for t in a]                    # noqa: E731
    from ..hull import prism
    out = [part("MANHOLE RING", "deck", *arrays(prism(line(.05), z - .01, z + .012)), 25), part("MANHOLE", "gear", *arrays(prism(line(0), z - .01, z + .024)), 25)]
    if K.close():
        out += [cyl("MANHOLE BOLT", "steel", (px, py, z + .02), (px, py, z + .038), .016, 6) for px, py in line(-.05)[::2]]
    return out


def tow_bracket(at, turn, q):
    """The lug a towing chain is made fast to: two cheeks, a pin."""
    out = [box("TOW BRACKET", "gear", (1.1, .62, .04), (0, 0, .02), .01)]
    for s in (1, -1):
        out.append(part("TOW BRACKET", "gear", *arrays(side_prism([(-.50, 0), (.42, 0), (.40, .34), (.20, .52), (.0, .50)], s * .17 - .025, s * .17 + .025)), 25))
    out += [cyl("TOW PIN", "steel", (.20, -.26, .33), (.20, .26, .33), .065, by(16, 9, 5))]
    return F.turned([p.moved(np.eye(3) * q) for p in K.boxed(out)], z=turn, t=at)


def ramp(parts, moves, node, x, z, d, g, deg, title):
    """Panels side by side on one hinge; ``d`` = 1 at the bow. ``deg``: up from level."""
    L, n, w = g.reach, g.panels, g.ramp / g.panels
    P = []
    for k in range(n):
        y = (k + .5) * w - g.ramp / 2
        b = w - .06
        S = [(.05, -.10), (L * .30, -.30), (L * .75, -.24), (L - .12, -.03), (L, .0), (L, .025), (0.0, .025), (0, -.10)]
        if light():
            P.append(box("RAMP", "gear", (L, b, .2), (L / 2, y, -.08), 0, seg=0))
            continue
        P.append(box("RAMP PLATE", "gear", (L - .02, b, .025), (L / 2, y, .012), .003, seg=0))
        P += [part("RAMP BEAM", "gear", *arrays(side_prism(S, y + q * (b / 2 - .06) - .02, y + q * (b / 2 - .06) + .02)), 25) for q in ((-1, 0, 1) if K.close() else (-1, 1))]
        P += [box("RAMP RIB", "gear", (.03, b - .12, .11), (q, y, -.055), 0, seg=0) for q in np.arange(.8, L - .6, 1.2 if K.close() else 2.4)]
        P += [box("RAMP GRIP", "steel", (.035, b * .84, .018), (q, y, .034), 0, seg=0) for q in np.arange(.35, L - .1, .30 if K.close() else .60)]
        P += [cyl("RAMP HINGE", "steel", (0, y + q * b * .30 - .12, -.05), (0, y + q * b * .30 + .12, -.05), .075, by(16, 9, 5)) for q in (-1, 1)]
        P += [tube("RAMP EYE", "steel", [(L * .82 + .10 * math.cos(t), y, .03 + .10 * math.sin(t)) for t in np.linspace(0, math.pi, by(9, 6, 4))], .018, by(8, 5, 4))]
    a = math.radians(deg)
    R = E([[math.cos(a) * d, 0, -math.sin(a) * d], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    parts += [p.moved(R, (x, 0, z), node=node) if d > 0 else F.outward(p.moved(R, (x, 0, z), node=node)) for p in K.boxed(P)]
    moves[node] = Move((x, 0, z - .05), (0, -d, 0), "turn", -15.0 - deg, 92.0 - deg, title=title)


def horns(parts, x, z, d, g, hinge, deg):
    """The posts beside a ramp, the pins that keep it upright and the wires that hold it: from a winch on each post over its head to an eye on the ramp's edge, ``deg`` degrees up from level."""
    a = math.radians(deg)
    for s in (1, -1) if not light() else ():
        y = s * (g.ramp / 2 + .30)
        head = E([x - d * .28, y - s * .20, z + 2.14])
        u, w = .62 * g.reach, .10
        eye = E([hinge[0] + d * (u * math.cos(a) - w * math.sin(a)), s * (g.ramp / 2 - .12), hinge[1] + u * math.sin(a) + w * math.cos(a)])
        foot = E([hinge[0] + d * u * math.cos(a), eye[1], hinge[1] + u * math.sin(a)])
        t = (eye - head) / np.linalg.norm(eye - head)
        parts += [cyl("RAMP SHEAVE", "steel", (head[0], y - s * .13, head[2]), (head[0], y - s * .27, head[2]), .13, by(18, 10, 5)), cyl("RAMP DRUM", "gear", (head[0], y - s * .15, z + .75), (head[0], y - s * .42, z + .75), .15, by(18, 10, 5)), cyl("RAMP DRUM", "steel", (head[0], y - s * .42, z + .75), (head[0], y - s * .45, z + .75), .22, by(20, 10, 5)),
                  tube("RAMP WIRE", "gear", [(head[0] - d * .13, head[1], z + .78), (head[0] - d * .13, head[1], head[2])], .016, by(6, 5, 3)), tube("RAMP WIRE", "gear", [head + [0, 0, .12], eye - t * .30], .018, by(6, 5, 3)), tube("RAMP SHACKLE", "signal", [eye - t * .34, eye], .035, by(8, 6, 4)),
                  tube("RAMP LUG", "gear", [foot, eye + (eye - foot) * .5], .055, by(8, 6, 4))]
    for s in (1, -1):
        y = s * (g.ramp / 2 + .30)
        parts += [box("RAMP POST", "gear", (.36, .30, 2.3), (x - d * .28, y, z + 1.15), .02), box("RAMP POST", "signal", (.37, .31, .30), (x - d * .28, y, z + 2.05), .02), cyl("RAMP LOCK", "steel", (x - d * .28, y + s * .22, z + 1.6), (x - d * .28, y - s * .34, z + 1.6), .06, by(14, 8, 5))]
        if not light():
            parts += [part("RAMP POST RIB", "gear", *arrays(side_prism([(x - d * .46, z), (x - d * 1.25, z), (x - d * .46, z + 1.5)], y - .02, y + .02)), 25)]


# --------------------------------------------------------------------------------------------- what lies on her
def heap(at, L, W, h, seed=5, many=(2500, 1300), least=.36):
    """Quarry stone tipped in a long heap: angular blocks of all sizes, each turned its own way, over a plain dark core (from far away the core alone)."""
    import manifold3d as m3
    x, y, z = at
    rnd = np.random.default_rng(seed)

    def high(p, q):                                                                                         # tipped load by load: a row of tops, sides as steep as stone lies
        d = np.minimum(L / 2 - np.abs(p), W / 2 - np.abs(q))
        d = np.minimum(d, .74 * (L / 2 + W / 2 - np.abs(p) - np.abs(q)))
        top = h * (.84 + .16 * np.cos(p * 2 * math.pi / max(2.6 * h, L / 9) + .7) * np.cos(q * 2.2 / max(W / 2, 1)) + .07 * np.sin(p * .9 + q * 1.7))
        return np.maximum(0, np.minimum(.80 * d, top) - .16 * np.clip(.80 * d - top + .8, 0, .8))
    n, m = by(56, 34, 10), by(18, 12, 6)
    p, q = np.meshgrid(np.linspace(-L / 2, L / 2, n), np.linspace(-W / 2, W / 2, m), indexing="ij")
    V = np.stack([x + p, y + q, z + high(p, q) - .02], -1).reshape(-1, 3)
    i = np.arange(n * m).reshape(n, m)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    out = [part("STONE", "stone" if light() else "dark", V, np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]), 8)]
    if light():
        return K.boxed(out)
    N = min(by(*many, 0), int(1.15 * L * W / (.55 * least ** 2)))
    size = max(least, 1.28 * math.sqrt(1.15 * L * W / N))
    nx = max(2, int(round(math.sqrt(N * L / W))))                                                           # one block to each field of a grid, moved about in it
    ny = max(2, int(N / nx))
    p, q = (e.ravel() for e in np.meshgrid((np.arange(nx) + .5) / nx - .5, (np.arange(ny) + .5) / ny - .5, indexing="ij"))
    N = len(p)
    p, q = p + rnd.uniform(-.55, .55, N) / nx, q + rnd.uniform(-.55, .55, N) / ny
    s = size * np.clip(rnd.lognormal(-.08, .34, N), .45, 1.9)
    p, q = np.clip(p * L, .75 * s - L / 2, L / 2 - .75 * s), np.clip(q * W, .75 * s - W / 2, W / 2 - .75 * s)             # none through a wall
    kind = rnd.integers(0, 4, N)
    e = rnd.normal(size=(N, 4))
    e /= np.linalg.norm(e, axis=1)[:, None]
    w_, a_, b_, c_ = e.T
    R = np.stack([1 - 2 * (b_ * b_ + c_ * c_), 2 * (a_ * b_ - c_ * w_), 2 * (a_ * c_ + b_ * w_), 2 * (a_ * b_ + c_ * w_), 1 - 2 * (a_ * a_ + c_ * c_), 2 * (b_ * c_ - a_ * w_), 2 * (a_ * c_ - b_ * w_), 2 * (b_ * c_ + a_ * w_), 1 - 2 * (a_ * a_ + b_ * b_)], 1).reshape(-1, 3, 3)
    u, w = np.clip((p / L + .5) * (n - 1), 0, n - 1.001), np.clip((q / W + .5) * (m - 1), 0, m - 1.001)                   # they lie on the core as it is drawn at this level
    k, o = u.astype(int), w.astype(int)
    H = V[:, 2].reshape(n, m)
    u, w = u - k, w - o
    floor = np.where(u >= w, H[k, o] * (1 - u) + H[k + 1, o] * (u - w) + H[k + 1, o + 1] * w, H[k, o] * (1 - w) + H[k, o + 1] * (w - u) + H[k + 1, o + 1] * u)
    C = np.stack([x + p, y + q, floor + .02 * s], 1)
    for k in range(4):                                                                                      # four blocks as they break: flat faces, sharp edges
        g = np.random.default_rng(40 + k)
        P = E([(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float) * g.uniform(.30, 1.0, (8, 3))
        P = np.concatenate([P, g.uniform(-1, 1, (3, 3)) * [1.25, 1.2, 1.1]])[: by(11, 7, 0)] * [.58, .44, .36]
        U, T = arrays(m3.Manifold.hull_points(P))
        o = np.nonzero(kind == k)[0]
        Q = np.einsum("nij,vj->nvi", R[o] * s[o][:, None, None], U) + C[o][:, None]
        out.append(part("STONE", "stone", Q.reshape(-1, 3), (np.asarray(T)[None] + (np.arange(len(o)) * len(U))[:, None, None]).reshape(-1, 3), 10))
    return K.boxed(out)


def lashed(parts, at, turn, k, z, ties):
    """Chains that hold a machine: ``ties`` = (its own point, the eye in the deck), in its own metres; ``z`` = the deck's height."""
    if light():
        return
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    put = lambda q: E([at[0] + k * (c * q[0] - s * q[1]), at[1] + k * (s * q[0] + c * q[1]), at[2] + k * q[2]])               # noqa: E731
    for a, b in ties:
        a, b = put(a), put((*b, 0))
        b[2] = z
        e = b + [0, 0, .09]
        m = e + (a - e) * .30                                                                               # the lever low down, where one can reach it
        n = e + (a - e) * .47
        parts += [G.chain(m, e, .030, "gear"), G.chain(a, n, .030, "gear"), tube("LASHING LEVER", "signal", [m - (n - m) * .08, n + (n - m) * .08], .045, by(8, 6, 4)), cyl("DECK EYE", "gear", (*b[:2], z - .01), (*b[:2], z + .025), .16, by(16, 8, 5)),
                  tube("DECK EYE", "steel", [b + [.09 * math.cos(t), 0, .02 + .09 * math.sin(t)] for t in np.linspace(0, math.pi, by(8, 5, 4))], .020, by(7, 5, 4))]
        if close():
            parts.append(tube("LASHING LEVER", "gear", [(m + n) / 2, (m + n) / 2 + [0, 0, .05], (m + n) / 2 + (n - m) * .8 + [0, 0, .10]], .018, 6))


#: where a crawler machine and a dump truck are held: their track ends, bumper and frame
DIGGER = tuple(((d * 2.24, s * 1.25, .50), (d * 3.75, s * 2.35)) for d in (1, -1) for s in (1, -1))
TRUCK = tuple(((4.40, s * .95, .95), (5.85, s * 2.15)) for s in (1, -1)) + tuple(((-4.36, s * .40, 1.10), (-5.75, s * 2.0)) for s in (1, -1))


def _wheel(at, r, w, mat="yellow"):
    x, y, z = at
    s = 1 if w > 0 else -1
    out = [cyl("TRUCK TYRE", "rubber", (x, y, z), (x, y + w, z), r, by(36, 20, 9), bevel=.12 * r), cyl("TRUCK RIM", mat, (x, y + w * .6, z), (x, y + w + s * .012, z), r * .55, by(24, 14, 7))]
    if K.close():
        out += [cyl("TRUCK HUB", mat, (x, y + w, z), (x, y + w + s * .06, z), r * .20, 14)]
        out += [box("TRUCK TREAD", "rubber", (.07 * r, abs(w) * .92, .10 * r), (0, 0, 0), 0, seg=0).moved(E([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]), (x + r * math.sin(a), y + w / 2, z + r * math.cos(a))) for a in np.arange(22) * 2 * math.pi / 22]
    return out


def _side(name, mat, P, y0, y1, r=.0):
    return part(name, mat, *arrays(side_prism(P, y0, y1)), 28)


def _cab(x0, x1, y0, y1, z0, z1, lean=.10):
    """A machine's cab: glass all round between dark posts, a roof, someone's seat."""
    out = [_side("CAB", "black", [(x0, z0), (x1 + .05, z0), (x1 + .10, z0 + .35), (x0, z0 + .35)], y0, y1), _side("CAB ROOF", "black", [(x0 - .05, z1 - .10), (x1 - lean + .08, z1 - .10), (x1 - lean, z1), (x0, z1)], y0 - .03, y1 + .03),
           _side("CAB GLASS", "glass", [(x0 + .05, z0 + .35), (x1 + .06, z0 + .35), (x1 - lean, z1 - .10), (x0 + .05, z1 - .10)], y0 + .03, y1 - .03)]
    if not light():
        for y in (y0 + .03, y1 - .03):
            out += [tube("CAB POST", "black", [(x0 + .04, y, z0 + .3), (x0 + .04, y, z1 - .05)], .045, by(8, 5, 4)), tube("CAB POST", "black", [(x1 + .06, y, z0 + .3), (x1 - lean, y, z1 - .05)], .045, by(8, 5, 4)), tube("CAB POST", "black", [((x0 + x1) / 2, y, z0 + .3), ((x0 + x1) / 2 - .05, y, z1 - .05)], .035, by(8, 5, 4))]
        out += [box("CAB SEAT", "seat", (.45, .45, .75), ((x0 + x1) / 2 - .15, (y0 + y1) / 2, z0 + .75), .05)]
    return out


def excavator(at, turn=0.0, k=1.0, mat="yellow"):
    """A crawler excavator of about 25 t: tracks, turned house, boom, stick, bucket on the ground, their rams."""
    out = []
    for s in (1, -1):
        y0, y1 = sorted((s * .98, s * 1.52))
        S = F._soft([(-1.95, 0, .02), (1.95, 0, .02), (2.32, 0, .30), (2.28, 0, .72), (1.95, 0, .95), (-1.95, 0, .95), (-2.28, 0, .72), (-2.32, 0, .30), (-1.95, 0, .02)], .15)
        out.append(_side("TRACK", "gear", [(p[0], p[2]) for p in S[:-1]], y0, y1))
        out.append(_side("TRACK FRAME", "black", [(-1.9, .28), (1.9, .28), (1.9, .74), (-1.9, .74)], y0 - .03, y1 + .03))
        if not light():
            out += [box("TRACK SHOE", "gear", (.05, .56, .035), (q, s * 1.25, z), 0, seg=0) for q in np.arange(-1.9, 1.95, .19 if K.close() else .38) for z in (.015, .965)]
            out += [cyl("TRACK WHEEL", "gear", (q, y0 - .05, z), (q, y1 + .05, z), r, by(22, 12, 6)) for q, z, r in ((-1.95, .49, .36), (1.95, .49, .36), *((x, .26, .15) for x in (-1.3, -.65, 0, .65, 1.3)))]
    out += [box("UNDERCARRIAGE", "gear", (2.6, 1.9, .45), (0, 0, .72), .04), cyl("SLEW RING", "gear", (0, 0, .9), (0, 0, 1.12), .70, by(30, 16, 8))]
    U = [_side("MACHINE HOUSE", mat, [(-2.75, 1.25), (-2.55, 1.12), (.35, 1.12), (.35, 2.15), (-1.6, 2.30), (-2.7, 2.15)], -1.42, .42), _side("MACHINE HOUSE", mat, [(-2.75, 1.25), (-2.55, 1.12), (1.35, 1.12), (1.35, 1.30), (-.65, 1.30), (-.65, 2.2), (-1.6, 2.30), (-2.7, 2.15)], .42, 1.42),
         _side("COUNTERWEIGHT", "gear", [(-3.02, 1.35), (-2.72, 1.08), (-2.55, 1.08), (-2.55, 2.05), (-2.90, 2.0)], -1.42, 1.42), *_cab(-.55, 1.15, .45, 1.38, 1.30, 2.95), cyl("EXHAUST", "black", (-1.7, -.7, 2.2), (-1.7, -.7, 2.85), .07, by(12, 8, 5))]
    a, b, c = E([.45, 1.55]), E([3.05, 4.35]), E([5.75, 3.55])                                      # boom foot, its knee, its end
    e = E([5.35, .62])                                                                             # the stick's end
    beam = lambda P: _side("BOOM", mat, P, -.52, -.12)                                               # noqa: E731
    U += [beam([a + (-.15, -.1), a + (.3, -.15), (3.15, 3.75), (5.8, 3.33), (5.85, 3.72), (3.1, 4.75), (2.55, 4.45), a + (-.2, .25)]), beam([(5.55, 3.95), (6.15, 4.15), (6.05, 3.35), e + (.22, -.02), e + (-.15, 0), (5.45, 3.2)])]
    U += [tube("RAM", "gear", [(.95, s * .30 - .32, 1.45), (2.05, s * .30 - .32, 2.75)], .085, by(12, 8, 5)) for s in (1, -1)] + [tube("RAM ROD", "chrome", [(1.95, s * .30 - .32, 2.63), (2.75, s * .30 - .32, 3.58)], .05, by(10, 7, 4)) for s in (1, -1)]
    U += [tube("RAM", "gear", [(3.35, -.32, 4.75), (4.85, -.32, 4.45)], .085, by(12, 8, 5)), tube("RAM ROD", "chrome", [(4.75, -.32, 4.47), (6.05, -.32, 4.08)], .05, by(10, 7, 4)), tube("RAM", "gear", [(6.12, -.32, 3.55), (5.75, -.32, 1.9)], .07, by(12, 8, 5)), tube("RAM ROD", "chrome", [(5.78, -.32, 2.0), (5.55, -.32, .95)], .04, by(10, 7, 4))]
    U += [_side("BUCKET", "gear", [e + (.25, .22), e + (-.2, .15), e + (-.75, -.15), e + (-1.02, -.55), e + (-.35, -.60), e + (.15, -.42), e + (.35, -.05)], -.95, .32)] + ([_side("BUCKET TOOTH", "steel", [(4.45, .10), (4.05, .02), (4.45, .0)], y - .05, y + .05) for y in np.linspace(-.85, .22, 5)] if not light() else [])
    U += [cyl("BOOM PIN", "steel", (*q[:1], -.58, q[1]), (q[0], -.06, q[1]), .08, by(14, 8, 5)) for q in (a, c + (.1, .1), e)] + ([tube("HANDRAIL", "railing", F._soft([(-2.4, -1.35, 2.2), (-2.4, -1.35, 3.0), (-.3, -1.35, 3.0), (-.3, -1.35, 2.15)], .1), .02, 5)] if not light() else [])
    return F.turned([p.moved(np.eye(3) * k) for p in K.boxed(out + F.turned(U, z=0))], z=turn, t=at)


def dumper(at, turn=0.0, k=1.0, mat="yellow", full=False):
    """An articulated dump truck: cab and bonnet on one axle, the tub on two."""
    out = []
    for x in (2.55, -1.15, -3.05):
        for s in (1, -1):
            out += _wheel((x, s * .82, .88), .88, s * .62, mat)
    out += [cyl("AXLE", "gear", (x, -.95, .88), (x, .95, .88), .17, by(14, 8, 5)) for x in (2.55, -1.15, -3.05)] + [cyl("BRAKE", "gear", (x, s * .70, .88), (x, s * .84, .88), .80, by(20, 12, 6)) for x in (2.55, -1.15, -3.05) for s in (1, -1)] + [_side("TRUCK CHOCK", "timber", [(x + d * a, h) for a, h in ((.30, 0), (.80, 0), (.80, .47))][::d], s * 1.13 - .2, s * 1.13 + .2) for x, d in ((2.55, 1), (-3.05, -1)) for s in (1, -1)] + [box("TUB SEAT", "gear", (.5, .8, .16), (x, 0, 1.43), .02) for x in (-3.2, -.2)]
    out += [box("FRAME", "gear", (3.6, .9, .5), (2.4, 0, 1.15), .04), box("FRAME", "gear", (5.2, .9, .45), (-1.8, 0, 1.15), .04), cyl("ARTICULATION", "steel", (.85, 0, .85), (.85, 0, 1.55), .22, by(18, 10, 6))]
    out += [_side("BONNET", mat, [(2.75, 1.45), (4.35, 1.10), (4.42, 1.75), (4.10, 2.05), (2.75, 2.25)], -.78, .78), *_cab(1.35, 2.75, -.95, .95, 1.5, 3.15, .12), box("MUDGUARD", mat, (1.9, .72, .06), (2.55, 1.13, 1.88), .02), box("MUDGUARD", mat, (1.9, .72, .06), (2.55, -1.13, 1.88), .02), box("BUMPER", "gear", (.25, 2.4, .45), (4.4, 0, .95), .04)]
    if not light():
        out += [box("GRILLE", "black", (.03, 1.2, .55), (4.40, 0, 1.42), .01)] + [box("HEAD LAMP", "clear", (.05, .22, .16), (4.40, s * .66, 1.70), .01) for s in (1, -1)] + [tube("MIRROR ARM", "black", [(2.7, s * .95, 2.7), (2.95, s * 1.45, 2.7), (2.95, s * 1.45, 2.3)], .02, 5) for s in (1, -1)] + [box("MIRROR", "black", (.06, .24, .45), (2.95, s * 1.45, 2.35), .02) for s in (1, -1)]
    P = [(.75, 1.75), (1.05, 2.85), (.80, 3.05), (-4.2, 2.55), (-4.75, 2.65), (-3.55, 1.45), (.2, 1.45)]
    out += [_side("TUB", mat, P, s * 1.42 - .04, s * 1.42 + .04) for s in (1, -1)] + [_side("TUB", mat, [(-4.75, 2.65), (-3.55, 1.45), (.2, 1.45), (.75, 1.75), (1.05, 2.85), (.93, 2.86), (.66, 1.83), (.15, 1.55), (-3.5, 1.55), (-4.62, 2.68)], -1.42, 1.42)]
    if not light():
        out += [box("TUB RIB", mat, (.12, .10, 1.15), (x, s * 1.50, 2.10), .01, seg=0) for s in (1, -1) for x in (-2.9, -1.7, -.5, .5)] + [box("TUB RAIL", mat, (5.0, .12, .12), (0, 0, 0), .01).moved(E([[.995, 0, -.0998], [0, 1, 0], [.0998, 0, .995]]), (-1.7, s * 1.46, 2.80)) for s in (1, -1)]
    if full:
        out += heap((-1.75, 0, 2.05), 4.7, 2.7, .95, 9, (230, 110), .28)
    return F.turned([p.moved(np.eye(3) * k) for p in K.boxed(out)], z=turn, t=at)


def _walls(parts, g, z0):
    """Walls of plate with uprights outside and a bar along the top; shut at the stern, open at the bow, their ends stepped down."""
    h, w = g.wall, g.b - (1.15 if g.b > 6 else .55)
    a, c = g.X(3.0), g.X(57.0)
    step = 2.4
    for s in (1, -1):
        P = [(a, z0), (c, z0), (c, z0 + .45 * h), (c - 1.6, z0 + h), (a, z0 + h)]
        parts += [_side("WALL", "hull", P, s * w - .02, s * w + .02), tube("WALL TOP", "hull", [(c, s * w, z0 + .45 * h), (c - 1.6, s * w, z0 + h), (a, s * w, z0 + h)], .09, by(12, 7, 4))]
        if not light():
            for x in np.arange(a + .1, c - 1.5, step):
                parts += [_side("WALL POST", "hull", [(x - .07, z0), (x + .07, z0), (x + .07, z0 + h), (x - .07, z0 + h)], *sorted((s * w, s * (w + .16)))), part("WALL STAY", "hull", *arrays(G.H.side_prism([(0, z0), (.75, z0), (.10, z0 + .62 * h), (0, z0 + .62 * h)], -.012, .012).rotate([0, 0, 90 * s]).translate([x, s * (w + .02), 0])), 25)]
            parts += [box("WALL BAR", "hull", (c - 1.7 - a, .07, .12), ((a + c - 1.7) / 2, s * (w + .05), z0 + q * h), .01, seg=0) for q in (.33, .66)]
            parts += [box("WALL WEAR", "steel", (c - a - 1.8, .012, .55), ((a + c - 1.8) / 2, s * (w - .026), z0 + .35), 0, seg=0)]
    parts += [box("WALL", "hull", (.04, 2 * w, h), (a, 0, z0 + h / 2), .0, seg=0), tube("WALL TOP", "hull", [(a, -w, z0 + h), (a, w, z0 + h)], .09, by(12, 7, 4))]
    if not light():
        for y in np.linspace(-w + .1, w - .1, max(4, int(2 * w / step) + 1)):
            parts += [box("WALL POST", "hull", (.16, .14, h), (a - .09, y, z0 + h / 2), .0, seg=0), _side("WALL STAY", "hull", [(a - .02, z0), (a - .78, z0), (a - .12, z0 + .62 * h), (a - .02, z0 + .62 * h)], y - .012, y + .012)]
        parts += [box("WALL BAR", "hull", (.07, 2 * w, .12), (a - .05, 0, z0 + q * h), .01, seg=0) for q in (.33, .66)]
        parts += F.ladder((a + 1.4, w + .22, z0), (a + 1.4, w + .22, z0 + h + .05), .42)
        parts += [box("LADDER FOOT", "hull", (.05, .22, .05), (a + 1.4 + d, w + .11, z0 + q * h), 0, seg=0) for d in (-.2, .2) for q in (.33, .66)]
    return a, c, w, h


def _draw(v, g, f, parts, moves, lamps):
    X, z0, b, q = g.X, g.main, g.b, g.q
    k = X(1) - X(0)
    walls = v.kind == "walls"
    # the pipe along her bilge and the plate's edge at the deck
    parts += G.both([tube("DECK EDGE", "hull", f.rim(z0 - .03, .0, 1, by(44, 20, 8), .005, True, True)[0], .045, by(8, 6, 4))])
    if v.fender == "tyres":
        parts += tyres(f, z0 - .30, 3.6, .46, .28, .22, .03, .97, (X(55.0) - 2.4, X(55.0) + 2.4))
    ends = [X(0) + 2.27, 0.0, -X(0) - 2.4] if g.L > 34 else [X(0) + 2.0, -X(0) - 2.0]
    if g.L > 75:
        ends[1:2] = [X(21), X(42)]
    for x in ends:
        parts += G.both(bollard_pair((x, f.edge(x) - .42 * q, z0), 1, q))
    # lugs for the towing chains, the way for a ramp at both ends with its lugs
    parts += G.both(tow_bracket((g.x1 - 1.05, min(b - .75, g.ramp / 2 + .95), z0), 32, q))
    w = g.ramp / 2
    if not light():
        for x, d in ((g.x0 + .32, 1), (g.x1 - .32, -1)):
            for y in np.linspace(-w + .25, w - .25, 2 * g.panels):
                parts.append(_side("RAMP LUG", "gear", [(x, z0 - .34), (x - d * .30, z0 - .34), (x - d * .30, z0 - .06), (x - d * .22, z0 - .01), (x, z0 - .01)], y - .03, y + .03))
            parts.append(cyl("RAMP PIN", "steel", (x - d * .20, -w + .1, z0 - .13), (x - d * .20, w - .1, z0 - .13), .045, by(12, 8, 5)))
        # lids, round and oval; plates for posts, twist locks
        for m in (3.9, 15.6, 26.1, 36.6, 58.0) if g.L > 34 else (6.0, 31.0, 57.0):
            parts += [e for s in (1, -1) for e in K.manhole((X(m), s * .18 * b, z0), .31, "gear")]
        for m in (9.0, 15.0, 25.0, 36.0, 45.0, 49.6) if g.L > 34 else (13.0, 40.0):
            parts += [e for s in (1, -1) for e in oval_lid((X(m), s * (b - .80), z0))]
        for x in np.arange(g.x0 + 1.2, g.x1 - .8, 1.2 if K.close() else 2.4):
            parts += [cyl("POST SOCKET", "gear", (x, s * (b - .17), z0 - .01), (x, s * (b - .17), z0 + .018), .075, by(14, 7, 5)) for s in (1, -1)]
        for m in (13.5, 55.3 if v.fender != "tyres" else 50.0):                                                # steps let into her side: dark holes with a rung
            for s in (1, -1):
                for j in range(int((g.main + .2) / .30)):
                    x, z = X(m) + (.14 if j % 2 else -.14), z0 - .36 - .30 * j
                    y = f.side(x, z)
                    parts += [cyl("STEP HOLE", "dark", (x, s * (y - .02), z), (x, s * (y + .004), z), .115, by(18, 10, 6)), tube("STEP RUNG", "steel", [(x - .11, s * (y + .006), z - .03), (x + .11, s * (y + .006), z - .03)], .013, 5)]
    if v.rails == "yes" and not walls:
        for s in (1, -1):
            for m0, m1 in (((4.6, 28.6), (34.6, 57.6)) if g.L > 34 else ((6.5, 56.0),)):
                xa, xb = X(m0), X(m1)
                parts += K.boxed([tube("RAIL POST", "rail", [(x, s * (b - .17), z0), (x, s * (b - .17), z0 + 1.05)], .024, by(8, 5, 4)) for x in np.linspace(xa, xb, max(2, int((xb - xa) / (1.8 if not light() else 4)) + 1))] + [tube("RAIL WIRE", "rail", [(xa, s * (b - .17), z0 + h), ((xa + xb) / 2, s * (b - .17), z0 + h - .02), (xb, s * (b - .17), z0 + h)], .009, 4) for h in (.52, 1.02)])
    a, c, wide = X(5.5), X(56.5), b - 1.5
    if walls:
        a, c, wide, high = _walls(parts, g, z0)
    # ramps
    deg = {"up": 82.0, "level": 0.0, "down": -10.0}[v.lie]
    if v.kind == "ramp":
        for d in ((1,) if v.ramps == "bow" else (1, -1)):
            x = d * (g.x1 - .12)
            ramp(parts, moves, "ramp_bow" if d > 0 else "ramp_stern", x, z0 - .08, d, g, deg if d > 0 or v.lie == "up" else 82.0, "Ramp at the bow" if d > 0 else "Ramp at the stern")
            horns(parts, x - d * .1, z0, d, g, (x, z0 - .08), deg if d > 0 or v.lie == "up" else 82.0)
    # the load
    m = (a + c) / 2
    if v.cargo == "stone":
        L = c - a - (6.0 if walls else 5.0) * min(1, g.k + .2)
        W, h = (2 * wide - .25, min(g.wall * .74, .42 * wide)) if walls else (1.42 * b, min(2.5, .26 * b + .4))
        parts += heap((m - (1.6 if walls else 0), 0, z0), L, W, h)
        if g.b > 6 and v.kind == "ramp":
            parts += excavator((X(51.5), .22 * b, z0), 165, .8)
            lashed(parts, (X(51.5), .22 * b, z0), 165, .8, z0, DIGGER)
    elif v.cargo == "machines":
        mats = [(X(17.0), .34 * b, 0), (X(29.5), -.36 * b, 0), (X(41.5), .32 * b, 0)] if g.b > 6 else [(X(36.0), 0, 0)]
        if g.b > 6:
            parts += excavator((*mats[0][:2], z0 + .10), 0, 1.0) + dumper((*mats[1][:2], z0 + .10), 0) + (dumper((*mats[2][:2], z0 + .10), 0, 1.0, "yellow", True) if g.L > 48 else [])
            for x, y, _ in mats[: 3 if g.L > 48 else 2]:
                parts += [box("DECK MAT", "timber", (1.0, 3.6, .10), (x + d, y, z0 + .05), .01, seg=0) for d in np.arange(-4.6, 4.7, 1.05)]
            parts += [e for x in (X(8.0),) for y in (-.45 * b, -.1 * b) for e in K.crate((x, y, z0), 1.6, 1.2, .95, "crate_tan", "crate_tan", 4)]
        else:
            parts += excavator((X(27.0), 0, z0 + .10), 0, .72) + [box("DECK MAT", "timber", (.8, 2.9, .10), (X(27.0) + d, 0, z0 + .05), .01, seg=0) for d in np.arange(-2.4, 2.5, .85)]
        for (x, y, _), k, ties in zip(mats, (1.0, 1.0, 1.0 if g.L > 48 else 0), (DIGGER, TRUCK, TRUCK)) if g.b > 6 else (((X(27.0), 0, 0), .72, DIGGER),):
            if k:
                lashed(parts, (x, y, z0 + .10), 0, k, z0, ties)
    if not light():
        parts += K.coil((X(1.4) + 2.4, .52 * b, z0), .42, 6, .05, "rope", 3) + (K.coil((X(60.0) - 1.5, -.45 * b, z0), .42, 6, .05, "rope_new", 5) if v.kind != "ramp" else [])
        for s in (1, -1):                                                                              # the towing chains, one to each lug, joined on deck
            y = min(b - .75, g.ramp / 2 + .95)
            if v.kind == "ramp":                                                                        # (stowed along her side, the way over the ramp stays free)
                parts += [G.chain((g.x1 - .95, s * y, z0 + .28 * q), (g.x1 - 1.9, s * (y + .05), z0 + .05), .035, "gear"), G.chain((g.x1 - 1.9, s * (y + .05), z0 + .05), (g.x1 - 4.2, s * (y + .1), z0 + .05), .035, "gear")]
                continue
            parts.append(G.chain((g.x1 - .95, s * y, z0 + .28 * q), (g.x1 - 1.6, s * (y - 1.5), z0 + .05), .035, "gear"))
            parts.append(G.chain((g.x1 - 1.6, s * (y - 1.5), z0 + .05), (g.x1 - 3.1, s * .9, z0 + .05), .035, "gear"))
    if v.people != "none":
        y = -.80 * b if not walls else -(b - .55)
        spots = [(X(50.0), y if not walls else -.3 * b, z0, 20), (X(12.0), .72 * b, z0, -120)] if not walls else [(X(58.5), -.35 * b, z0, 160), (X(1.6), .4 * b, z0, 10)]
        G.people(v, [((spots[0],), "OPERATOR", 1.80, 0), ((spots[1],), "STANDING", 1.77, 2)], parts, z0)
    # lamps on posts: she has nobody on board and no wheelhouse
    xm = X(61.4) if v.kind != "ramp" else g.x1 - 1.9
    ym = b - .95
    xs = X(33.5) if g.L > 34 else X(20.0)
    lamps += lights(parts, (xs, b - .28, z0 + 1.15), (xm, ym), (g.x0 + .05, z0 + .95), 3.6, z0, "gear", work=False)
    parts += [box("LAMP BOARD", "gear", (.5, .05, .4), (xs, s * (b - .31), z0 + 1.0), .01) for s in (1, -1)] + [box("LAMP BOARD POST", "gear", (.06, .06, 1.0), (xs, s * (b - .34), z0 + .5), .01) for s in (1, -1)]
    parts.append(cyl("STERN LAMP POST", "gear", (g.x0 + .09, 0, z0 - .4), (g.x0 + .09, 0, z0 + 1.0), .035, by(10, 7, 5)))


def _extent(v):
    g = Flat(v.length, v.beam, v.depth, v.draught)
    e = (g.reach + .1 if v.lie != "up" else 1.3) if v.kind == "ramp" else .14
    aft = 1.3 if v.kind == "ramp" and v.ramps == "both" else .08
    side = .43 if v.fender == "tyres" else .14
    high = max(3.8, (g.wall + (.9 if v.cargo == "stone" else .1)) if v.kind == "walls" else 0, g.reach + .2 if v.kind == "ramp" and (v.lie == "up" or v.ramps == "both") else 0, 5.0 if v.cargo == "machines" or v.cargo == "stone" and v.kind == "ramp" else 0)
    return g.x0 - aft, g.x1 + e, g.b + side, g.main + high, g.T + .02


def _far(v, g):
    z = g.main
    out = []
    if v.kind == "walls":
        w = g.b - 1.0
        out += [("WALL", "hull", g.X(3), g.X(56), (w - .1, w + .1), z, z + g.wall), ("WALL", "hull", g.X(3), g.X(56), (-w - .1, .1 - w), z, z + g.wall), ("WALL", "hull", g.X(3), g.X(3) + .2, w, z, z + g.wall)]
    if v.kind == "ramp" and v.lie == "up":
        out.append(("RAMP", "gear", g.x1, g.x1 + .4, g.ramp / 2, z, z + g.reach))
    if v.cargo != "none":
        out.append(("LOAD", "stone" if v.cargo == "stone" else "yellow", g.X(12), g.X(48), .55 * g.b, z, z + 1.7))
    return slabs(*out) if out else []


HULL = hull("flat_barge_hull", "Flat deck with raked ends", Flat, _draw, lambda g, f: (0, 0, 0, 0, 0), ships=(20, 95), name=lambda g: (g.X(55.0), g.main - .62), stern=lambda g: (0, g.main - 1.12) if g.main > 1.3 else None, size=.44, port=.20, marks=(lambda g: g.X(4.8), lambda g: g.X(31.5), lambda g: g.X(58.5)),
            far=_far, limits=(150000, 60000, 6600), auto={}, fields=(
                pick("kind", "The barge has", (("plain", "An open deck"), ("ramp", "Ramps", .7), ("walls", "Side walls", .7))), pick("ramps", "Ramps", (("bow", "At the bow"), ("both", "At both ends", .5))),
                pick("lie", "The ramp at the bow", (("up", "Stands upright"), ("level", "Lies level", 0), ("down", "Lies down, 10 degrees", 0))), pick("cargo", "On her deck", (("none", "Nothing"), ("stone", "Quarry stone"), ("machines", "Building machines", .8))),
                pick("fender", "Along the side", (("tyres", "Tyres"), ("none", "Nothing", .7))), pick("rails", "Rails", (("yes", "Yes"), ("no", "No", .8))), PEOPLE))

MODULES = (replace(HULL, extent=_extent),)
