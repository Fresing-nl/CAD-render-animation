"""The gear of a hopper dredger (task 0890e2; no Blender): the swinging frames that put a suction pipe over the side, their winches, the pipe with its joints and pump, the draghead. Metres.

Everything is drawn in the pipe module's own coordinates: x forward, y outboard, z up from the deck, and in one pose (``Pose``): the parts lie where the pose puts them, each on the node that
moves it, so a film starts from there. Sizes: ``tasks/0890/REF-ships.md`` family 5 and the two equipment sheets it links to."""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from . import fit as F, plain as PL, ship_kit as K
from ..vehicles.kit import FRONT, part, plate, rounded
from .cabin import ccw
from .hull import arrays

E = np.array
C, W = "workgear", "workpipe"                                            # what lifts is painted as a crane and worn; a pipe that goes into the sand keeps little paint


# ------------------------------------------------------------------------------------------------- shapes
def few(n) -> int:
    """How many sides a round thing has: seen from further away (the Normal model) about half."""
    return n if not PL.plain() or n < 9 else max(8, int(n * .5) // 2 * 2)


def cyl(name, mat, a, b, r, n=16, *own, **more):
    return PL.cyl(name, mat, a, b, r, few(n), *own, **more)


def tube(name, mat, P, r, n=8, *own, **more):
    return PL.tube(name, mat, P, r, few(n), *own, **more)


def beam(name, mat, a, b, w, h, side=(1.0, 0, 0), node="body", w1=None, h1=None):
    """A box section from a to b: ``w`` along ``side``, ``h`` across it; ``w1`` / ``h1`` at its far end."""
    a, b, s = E(a, float), E(b, float), E(side, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = s - d * (s @ d)
    s /= np.linalg.norm(s)
    u = np.cross(d, s)
    w1, h1 = w if w1 is None else w1, h if h1 is None else h1
    V = E([p + s * i * ww / 2 + u * j * hh / 2 for p, ww, hh in ((a, w, h), (b, w1, h1)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    T = E([(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])
    return F.outward(part(name, mat, V, T, 30, node))


def swept(name, mat, shape, x0, x1, node="body"):
    """An outline [(y, z)] (or a ``CrossSection``) from x0 to x1."""
    c = shape if isinstance(shape, m3.CrossSection) else m3.CrossSection([ccw(shape)])
    V, T = arrays(c.extrude(x1 - x0).rotate([90, 0, 90]).translate([x0, 0, 0]))
    return part(name, mat, V, T, 30, node)


def ribbon(P, w0, w1) -> list:
    """The outline of a bar along points [(y, z)], as thick as w0 at its foot and w1 at its end."""
    P = E(P, float)
    d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    h = (w0 + (w1 - w0) * s / s[-1])[:, None] / 2
    return [*map(tuple, P + n * h), *map(tuple, (P - n * h)[::-1])]


def bow(P, n=6):
    """A smooth line through points (Catmull-Rom)."""
    P = E(P, float)
    if K.light():
        return P
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        for t in np.arange(n) / n:
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return E([*out, P[-1]])


def bend(P, r, n=5) -> list:
    """A path whose corners are rounded with a radius, as pipes are bent."""
    P = [E(p, float) for p in P]
    if K.light():
        return P
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = (a - b), (c - b)
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        u, w = u / lu, w / lw
        half = math.acos(float(np.clip(u @ w, -1, 1))) / 2
        if half > 1.55:
            continue
        t = min(r / math.tan(half), .49 * lu, .49 * lw)
        q = t * math.tan(half)
        m = b + (u + w) / np.linalg.norm(u + w) * (q / math.sin(half))
        p0, p1 = b + u * t - m, b + w * t - m
        turn = math.pi - 2 * half
        k = max(2, int(math.ceil(n * turn / (math.pi / 2))))
        out += [m + (p0 * math.sin((1 - f) * turn) + p1 * math.sin(f * turn)) / math.sin(turn) for f in np.arange(k + 1) / k]
    return [*out, P[-1]]


def ring(name, mat, x, y, z, r, half, node, n=24):
    """A flange across the x-axis."""
    return cyl(name, mat, (x - half, y, z), (x + half, y, z), r, n, node)


def about(axis, deg):
    """The matrix of a turn."""
    a, (x, y, z) = math.radians(deg), E(axis, float) / np.linalg.norm(axis)
    c, s, q = math.cos(a), math.sin(a), 1 - math.cos(a)
    return E([[c + x * x * q, x * y * q - z * s, x * z * q + y * s], [y * x * q + z * s, c + y * y * q, y * z * q - x * s], [z * x * q - y * s, z * y * q + x * s, c + z * z * q]])


def turned_about(parts, at, axis, deg):
    R, at = about(axis, deg), E(at, float)
    return [p.moved(R, at - R @ at, node=p.node) for p in parts] if abs(deg) > 1e-9 else parts


def wheel(x, y, z, r, half, node="body", along="x", mat="gear"):
    """A sheave with its cheeks' pin."""
    d = E({"x": (1.0, 0, 0), "y": (0, 1.0, 0)}[along])
    p = E([x, y, z], float)
    n = 10 if K.light() else 28
    out = [cyl("SHEAVE", mat, p - d * half, p + d * half, r, n, node)]
    if not K.light():
        out += [] if PL.plain() else [cyl("SHEAVE", mat, p - d * half * 1.3, p - d * half * .5, r * 1.14, n, node), cyl("SHEAVE", mat, p + d * half * .5, p + d * half * 1.3, r * 1.14, n, node), cyl("SHEAVE PIN", "steel", p - d * half * 3, p + d * half * 3, r * .22, 12, node)]
    return out


# ------------------------------------------------------------------------------------------------- a frame that swings
def frame_line(k, W_) -> tuple:
    """The frame's own points in (y, z): its pin low at the ship's side, its knee inboard, its head over the pipe."""
    y0, y1 = W_ if isinstance(W_, tuple) else (-W_ / 2, W_ / 2)
    pin, knee = (y1 - .95 * k, .95 * k), (y0 + .95 * k, 5.1 * k)
    head = (y1 - 1.55 * k, 11.3 * k)
    return pin, knee, head


def swing_for(k, W_, out) -> float:
    """How far (degrees) the frame swings until its head has gone ``out`` metres over the side."""
    pin, _k, head = frame_line(k, W_)
    r, a0 = math.hypot(head[0] - pin[0], head[1] - pin[1]), math.atan2(head[0] - pin[0], head[1] - pin[1])
    return math.degrees(math.asin(min(.95, math.sin(a0) + out / r)) - a0)


def frame(x, k, W_, node, swing, heavy=1.0, gate=None, way=-1) -> list:
    """One frame: two legs on pins at the ship's side that run inboard under the pipe, a column inboard of it, an arm that bends over it with two sheaves at its end; what stands on the
    deck under it. ``swing`` = degrees it hangs out. ``gate`` = metres it leaves free to each side of its middle: then it is a portal of two arms, with what slides down the ship's side
    between them, its rope led up the leg on the side ``way``."""
    pin, knee, head = frame_line(k, W_)
    e, base = heavy, []
    in_ = W_[0] if isinstance(W_, tuple) else -W_ / 2
    neck = gate + .46 * k if gate else .80 * k * e
    foot = 1.62 * neck if gate else 2.55 * k * (1 + .25 * (e - 1))
    pairs = [(s * neck, .26 * k) for s in (-1, 1)] if gate else [(0.0, neck)]       # each arm: its middle, half its breadth
    P0 = (x, *pin)
    # on the deck: two pin bearings with their plates, a stop that takes the frame when it lies in
    for s in (-1, 1):
        xx = x + s * foot
        base += [swept("FRAME BEARING", C, [(pin[0] - .95 * k, 0), (pin[0] + .60 * k, 0), (pin[0] + .42 * k, pin[1] + .25 * k), (pin[0] - .42 * k, pin[1] + .25 * k)], xx + g - .06 * k, xx + g + .06 * k) for g in (-.42 * k, .42 * k)]
        base.append(PL.slab("FRAME FOOT", C, xx - .75 * k, xx + .75 * k, pin[0] - 1.1 * k, pin[0] + .66 * k, 0, .07, .01))
        base.append(cyl("FRAME PIN", "steel", (xx - .62 * k, *pin), (xx + .62 * k, *pin), .20 * k, 18))
    if K.light():
        arm = [beam("FRAME", C, (x + s * foot, *pin), (x + s * neck, *knee), .5 * k, .7 * k, node=node) for s in (-1, 1)] + [swept("FRAME", C, ribbon([knee, (knee[0] - .1 * k, 9.4 * k), head], 1.2 * k, .8 * k), x + c - h, x + c + h, node) for c, h in pairs]
        return base + turned_about(arm, P0, (-1, 0, 0), swing)
    o = neck if gate else 1.5 * k
    base += [beam("FRAME STOP", C, (x + s * o, in_ + .30 * k, 0), (x + s * (o - (0 if gate else .4 * k)), in_ + .36 * k, 4.1 * k), .34 * k, .40 * k) for s in (-1, 1)]
    o = o if gate else 1.2 * k
    base += [PL.slab("FRAME STOP", C, x - o - .15 * k, x + o + .15 * k, in_ + .16 * k, in_ + .56 * k, 3.98 * k, 4.36 * k, .03)] + [PL.slab("FRAME BUFFER", "rubber", x + c - h, x + c + h, in_ + .55 * k, in_ + .72 * k, 4.02 * k, 4.32 * k, .03) for c, h in pairs]
    if not gate:
        base += [beam("FRAME STOP", C, (x + s * 1.3 * k, in_ + .33 * k, 2.4 * k), (x + s * 1.3 * k, in_ + 2.0 * k, .05), .20 * k, .22 * k) for s in (-1, 1)]
    arm = []
    for s in (-1, 1):
        a, b = E([x + s * foot, *pin]), E([x + s * neck, *knee])
        m = a + (b - a) * .55 + [0, 0, -.18 * k]
        arm += [beam("FRAME LEG", C, a, m, .52 * k, .62 * k, node=node, w1=.56 * k, h1=.98 * k), beam("FRAME LEG", C, m - (m - a) * .03, b + (b - m) * .10, .56 * k, .98 * k, node=node, w1=.50 * k, h1=1.10 * k)]
        arm += [cyl("FRAME BOSS", C, (x + s * foot - .30 * k, *pin), (x + s * foot + .30 * k, *pin), .42 * k, 22, node)]
    # the column and the arm over the pipe: a box with its flanges standing out, holes in its web
    line = bow([(knee[0] + .10 * k, knee[1] - .55 * k), (knee[0] - .12 * k, 7.4 * k), (knee[0] + .28 * k, 9.7 * k), (knee[0] + 1.25 * k, 11.35 * k), (head[0] - .25 * k, 12.0 * k), (head[0] + .55 * k, 11.75 * k)], 2 if PL.plain() else 8)
    w0, w1 = (1.10 if gate else 1.45) * k * e ** .5, .72 * k
    web = m3.CrossSection([ccw(ribbon(line, w0, w1))])
    n = len(line)
    holes = m3.CrossSection.batch_boolean([m3.CrossSection.circle(r * k * (.8 if gate else 1), 10 if PL.plain() else 20).translate(tuple(line[int(q * n)])) for q, r in ((.16, .30), (.30, .30), (.44, .27), (.60, .22))], m3.OpType.Add)
    rim = web - web.offset(-.13 * k, m3.JoinType.Miter)
    for c, h in pairs:
        arm += [swept("FRAME ARM", C, web - holes if not PL.plain() else web, x + c + s * (h - .09 * k) - .05 * k, x + c + s * (h - .09 * k) + .05 * k, node) for s in (-1, 1)]
        arm.append(swept("FRAME ARM", C, rim, x + c - h, x + c + h, node))
        arm.append(PL.slab("FRAME YOKE", C, x + c - h - (.12 if gate else .50) * k, x + c + h + (.12 if gate else .50) * k, knee[0] - .42 * k, knee[0] + (.40 if gate else .55) * k, knee[1] - .55 * k, knee[1] + .20 * k, .05, node))
    if gate:                                                           # what ties both arms: two beams inboard of the slide, one that carries the sheaves
        arm += [PL.slab("FRAME TIE", C, x - neck, x + neck, y - .24 * k, y + .24 * k, z - .30 * k, z + .30 * k, .04, node) for y, z in ((knee[0] - .10 * k, 7.9 * k), (knee[0] + .20 * k, 9.7 * k))]
        arm += [PL.slab("FRAME TIE", C, x - neck, x + neck, head[0] - .34 * k, head[0] + .34 * k, head[1] + .42 * k, head[1] + .98 * k, .05, node)]
    # the rope: along the leg to the knee, then under the arm to its end
    d = np.gradient(line, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    thick = (w0 + (w1 - w0) * far / far[-1])[:, None] / 2 + .15 * k
    under = [q for q in line + np.stack([d[:, 1], -d[:, 0]], 1) * thick if q[1] > knee[1] + .7 * k and q[0] < head[0] - .62 * k]
    under = under[::max(1, len(under) // 6)]
    for g in (-.36 * k * e, .36 * k * e):                              # two sheaves at its end, one half way where the rope turns
        arm += wheel(x + g, head[0], head[1] - .05 * k, .50 * k, .07 * k, node)
        arm += [swept("SHEAVE CHEEK", C, [(head[0] - .30 * k, head[1] + .75 * k), (head[0] + .30 * k, head[1] + .75 * k), (head[0] + .16 * k, head[1] - .25 * k), (head[0] - .16 * k, head[1] - .25 * k)], x + g + q - .025 * k, x + g + q + .025 * k, node) for q in (-.17 * k, .17 * k) if not PL.plain()]
        if gate:
            continue
        arm += wheel(x + g, knee[0] + .35 * k, knee[1] + .55 * k, .34 * k, .06 * k, node)
        arm.append(tube("FRAME ROPE", "steel", [(x + g, pin[0], pin[1] + .1), (x + g, knee[0] + .70 * k, knee[1] + .45 * k), *[(x + g, *q) for q in under], (x + g, head[0] - .50 * k, head[1])], .032, 5, node))
    if not gate:
        # The return leg terminates in a socket bolted to the deck at the hinge.
        post = (x - .36 * k, pin[0])
        base.append(cyl("ROPE SOCKET", "gear", (*post, 0), (*post, pin[1] + .1), .12 * k, 10))
    if gate:                                                           # one rope up the outside of a leg, over a wheel at the knee into the hollow arm
        xo = x + way * (neck + .62 * k)
        arm += wheel(xo, knee[0], knee[1] + .10 * k, .34 * k, .06 * k, node) + [cyl("SHEAVE PIN", "steel", (x + way * neck, knee[0], knee[1] + .10 * k), (xo + way * .12 * k, knee[0], knee[1] + .10 * k), .09 * k, 12, node)]
        arm.append(tube("FRAME ROPE", "steel", [(x + way * (foot + .80 * k), pin[0], pin[1] + .1), (xo, knee[0] + .34 * k, knee[1] + .10 * k)], .032, 5, node))
    # what one climbs up it by, a lamp, hoses
    y, xs = knee[0] - .92 * k, neck + pairs[-1][1] if gate else neck
    arm += [] if PL.plain() else [p.moved(node=node) for p in F.ladder((x - way * (xs + .22), knee[0] + .05 * k, knee[1] + .3 * k), (x - way * (xs + .22), knee[0] + .05 * k, 10.6 * k), .40)]
    if not PL.plain():
        # Follow the outer flange between two hose headers fixed across it.
        edge = E(ribbon(line, w0, w1)[:len(line)])
        normal = np.stack([-d[:, 1], d[:, 0]], 1)
        route = edge + normal * .085 * k
        centre = x + pairs[0][0]
        for point in (route[0], route[-1]):
            arm.append(cyl("FRAME HEADER", "gear", (centre - .24 * k, *point),
                           (centre + .24 * k, *point), .10 * k, 10, node))
        for g in ((-.1, 0, .1) if gate else (-.2, -.1, 0, .1)):
            arm.append(tube("FRAME HOSE", "rubber", [(centre + g * k, *pt) for pt in route],
                            .035 * k, 6, node))
    arm += [PL.rbox("FRAME LAMP", "gear", (.34, .28, .26), (x + xs + .22, head[0] - .3 * k, head[1] + .35 * k), .03, 1, node), PL.slab("FRAME LAMP", "white", x + xs + .08, x + xs + .36, head[0] - .3 * k - .10, head[0] - .3 * k + .10, head[1] + .35 * k - .155, head[1] + .35 * k - .13, 0, node)]
    return base + turned_about(arm, P0, (-1, 0, 0), swing)


def head_at(x, k, W_, swing) -> np.ndarray:
    """Where the frame's rope leaves its head."""
    pin, _k, head = frame_line(k, W_)
    R, p = about((-1, 0, 0), swing), E([x, *pin])
    return p + R @ (E([x, head[0], head[1] - .55 * k]) - p)


def hoist_winch(x, y, k, way=-1) -> list:
    """A winch of one drum, its rope going ``way`` along x; its axis across the ship."""
    n = 10 if K.light() else 30
    r, half = .95 * k, .95 * k
    z = 1.12 * k
    out = [cyl("WINCH ROPE", "steel", (x, y - half, z), (x, y + half, z), .80 * r, n), *[cyl("WINCH FLANGE", C, (x, y + s * half - .05 * k, z), (x, y + s * half + .05 * k, z), 1.12 * r, n) for s in (-1, 1)],
           PL.slab("WINCH BED", C, x - 1.5 * k, x + 1.5 * k, y - 1.35 * k, y + 1.35 * k, 0, .14 * k, .02)]
    if K.light():
        return out
    out += [K.side("WINCH FRAME", C, [(x - 1.2 * k, .1 * k), (x + 1.2 * k, .1 * k), (x + .36 * k, 1.45 * k), (x - .36 * k, 1.45 * k)], y + s * 1.18 * k - .06 * k, y + s * 1.18 * k + .06 * k) for s in (-1, 1)]
    m = z - .15 * k
    out += [cyl("WINCH SHAFT", "steel", (x, y - 1.36 * k, z), (x, y + 1.36 * k, z), .13 * k, 12), PL.rbox("WINCH GEAR", C, (1.0 * k, .42 * k, 1.2 * k), (x - way * .95 * k, y - 1.10 * k, .74 * k), .10 * k, 2),
            cyl("WINCH MOTOR", "gear", (x - way * 1.05 * k, y - .86 * k, m), (x - way * 1.05 * k, y + .35 * k, m), .34 * k, 22), cyl("WINCH MOTOR", "gear", (x - way * 1.05 * k, y + .35 * k, m), (x - way * 1.05 * k, y + .50 * k, m), .27 * k, 18), PL.rbox("WINCH BOX", "gear", (.3 * k, .5 * k, .3 * k), (x - way * 1.05 * k, y - .2 * k, m + .42 * k), .03, 1)]
    return out


# ------------------------------------------------------------------------------------------------- the pipe
def pipe_run(s0, s1, k, node, name="SUCTION PIPE", first=True) -> list:
    """A length of pipe along -x from s0 to s1, its flanges, the jet water pipe on its back with its clamps, a cable at its side."""
    r = .55 * k
    out = [cyl(name, W, (-s0, 0, 0), (-s1, 0, 0), r, 10 if K.light() else 32, node)]
    if K.light():
        return out
    n = max(1, round((s1 - s0) / (9.5 * k)))
    for i, s in enumerate(np.linspace(s0, s1, n + 1)):
        out += [ring("PIPE FLANGE", W, -s + g, 0, 0, r * 1.26, (.08 if PL.plain() else .035) * k, node, 28) for g in ((0,) if PL.plain() else (-.05 * k, .05 * k))]
        if not PL.plain():
            out += [cyl("PIPE BOLT", "steel", (-s - .13 * k, r * 1.16 * math.cos(a), r * 1.16 * math.sin(a)), (-s + .13 * k, r * 1.16 * math.cos(a), r * 1.16 * math.sin(a)), .035 * k, 6, node) for a in np.arange(12) * math.pi / 6]
    z, j = r + .34 * k, .19 * k
    out.append(tube("JET PIPE", W, [(-s0 - .3 * k, 0, z), (-s1 + .3 * k, 0, z)], j, 14, node))
    # The plate cradles the jet pipe. Cut the seat around its outside
    # instead of running the pipe through a solid rectangular plate.
    outline = [(-.26 * k, r - .05 * k), (.26 * k, r - .05 * k), (.26 * k, z + .10 * k), (-.26 * k, z + .10 * k)]
    seat = [(j * math.cos(a), z + j * math.sin(a)) for a in np.arange(28) * math.pi / 14]
    for s in np.arange(s0 + 1.6 * k, s1 - .8 * k, (6.2 if PL.plain() else 3.1) * k):
        out.append(plate("PIPE CLAMP PLATE", W, outline, FRONT, -s - .06 * k, -s + .06 * k, node=node, holes=[seat]))
        if not PL.plain():
            out.append(ring("JET FLANGE", W, -s - .8 * k, 0, z, j * 1.35, .04 * k, node, 14))
    out.append(tube("PIPE CABLE", "rubber", [(-s0, .80 * r, .75 * r), (-s1, .80 * r, .75 * r)], .055 * k, 6, node))
    return out


def eye(s, k, node) -> list:
    """Where a hoist holds the pipe: two rings round it with a pin over it, on two plates."""
    r, z = .55 * k, 1.42 * k
    out = [cyl("HOIST PIN", "steel", (-s, -.42 * k, z), (-s, .42 * k, z), .11 * k, 14, node)]
    if K.light():
        return out
    out += [ring("PIPE RING", C, -s + g, 0, 0, r * 1.20, .10 * k, node, 28) for g in (-.62 * k, .62 * k)]
    out += [K.side("HOIST PLATE", C, [(-s - .75 * k, .30 * k), (-s + .75 * k, .30 * k), (-s + .20 * k, z + .2 * k), (-s - .20 * k, z + .2 * k)], y - .045 * k, y + .045 * k, node) for y in (-.33 * k, .33 * k)]
    return out


def joint(s, k, node_a, node_b) -> list:
    """The joint in the middle of the pipe: a rubber sleeve between two flanges, a cardan ring of steel round it that carries the load, the jet water led round it in a loop of hose."""
    r = .55 * k
    if K.light():
        return [cyl("PIPE JOINT", "rubber", (-s + 1.2 * k, 0, 0), (-s - 1.2 * k, 0, 0), r * 1.25, 10, node_a)]
    q = np.linspace(-1, 1, 5 if PL.plain() else 15)
    out = [F.outward(F.revolve("PIPE JOINT", "rubber", [(0, -.95 * k), *[(r * (1.16 + .12 * math.cos(9.4 * t)) * (1 + .10 * math.cos(t * 1.5)), .95 * k * float(t)) for t in q], (0, .95 * k)], few(32), "x", 60)).moved(t=(-s, 0, 0), node=node_a)]
    for g, node in ((1.35 * k, node_a), (-1.35 * k, node_b)):
        out += [ring("JOINT FLANGE", C, -s + g, 0, 0, r * 1.55, .10 * k, node, 32)]
        t = 1 if g > 0 else -1
        for a in (-1, 1):                                              # a fork reaches over the sleeve from each side, one upright, one flat
            y, z = (0, a * r * 1.62) if t > 0 else (a * r * 1.62, 0)
            w = (.10 * k, .55 * k)
            size = (1.75 * k, w[1], w[0] * 1.6) if t > 0 else (1.75 * k, w[0] * 1.6, w[1])
            out.append(PL.rbox("JOINT FORK", C, size, (-s + t * .68 * k, y, z), .03, 1, node))
            d = E([0, 0, 1.0]) if t > 0 else E([0, 1.0, 0])
            c = E([-s, y, z])
            out.append(cyl("JOINT PIN", "steel", c - d * .20 * k, c + d * .20 * k, .20 * k, 16, node))
    z = r + .34 * k
    a = np.linspace(0, math.pi, 5 if PL.plain() else 9)
    out.append(tube("JET HOSE", "rubber", [(-s + 2.9 * k, 0, z), (-s + 2.5 * k, 0, z), *[(-s + 1.9 * k * math.cos(t), 0, z + .25 * k + 1.15 * k * math.sin(t)) for t in a], (-s - 2.5 * k, 0, z), (-s - 2.9 * k, 0, z)], .24 * k, 14, node_a, spline=3))
    return out


def pump(s0, s1, k, node) -> list:
    """The pump in the pipe: a round pump house, its motor in a tube behind it, both in a cage of heavy plate that the pipe runs into at both ends."""
    x0, x1, h = -s1, -s0, 1.36 * k
    m = (x0 + x1) / 2
    plate = m3.CrossSection([ccw([(x0, -.5 * k), (x0 + 1.1 * k, -h), (x1 - 1.1 * k, -h), (x1, -.5 * k), (x1, .5 * k), (x1 - 1.1 * k, h), (x0 + 1.1 * k, h), (x0, .5 * k)])])
    if not K.light():                                                  # an open cage: one sees the pump and its motor in it
        bars = [x0 + .75 * k, *np.linspace(x0 + 1.9 * k, x1 - 3.3 * k, 2 if s1 - s0 < 7 * k else 3), x1 - .75 * k]
        plate = plate - m3.CrossSection.batch_boolean([m3.CrossSection([[tuple(q) for q in rounded([(p + .16 * k, -h + .26 * k), (q - .16 * k, -h + .26 * k), (q - .16 * k, h - .26 * k), (p + .16 * k, h - .26 * k)], .28 * k, 1 if PL.plain() else 4)]]) for p, q in zip(bars, bars[1:])], m3.OpType.Add) ^ plate.offset(-.24 * k, m3.JoinType.Miter)
    out = []
    for s in (-1, 1):
        V, T = arrays(plate.extrude(.18 * k).rotate([90, 0, 0]).translate([0, s * 1.02 * k + .09 * k, 0]))
        out.append(part("PUMP CAGE", W, V, T, 30, node))
    if K.light():
        return out + [cyl("PUMP MOTOR", "gear", (x0 + .6 * k, 0, 0), (x1 - .6 * k, 0, 0), .95 * k, 10, node)]
    out += [PL.slab("PUMP CAGE", W, x - .12 * k, x + .12 * k, -1.02 * k, 1.02 * k, z - .10 * k, z + .10 * k, .02, node) for x in np.linspace(x0 + 1.2 * k, x1 - 1.2 * k, 5) for z in (-h + .08 * k, h - .08 * k)]
    xp = x1 - 1.9 * k
    out += [cyl("PUMP HOUSE", W, (xp, -.48 * k, 0), (xp, .48 * k, 0), 1.16 * k, 36, node), cyl("PUMP LID", C, (xp, .40 * k, 0), (xp, .60 * k, 0), .78 * k, 30, node), cyl("PUMP LID", "steel", (xp, .60 * k, 0), (xp, .74 * k, 0), .26 * k, 18, node)]
    out += [cyl("PUMP BOLT", "steel", (xp + .98 * k * math.cos(a), .44 * k, .98 * k * math.sin(a)), (xp + .98 * k * math.cos(a), .56 * k, .98 * k * math.sin(a)), .05 * k, 6, node) for a in np.arange(0 if PL.plain() else 16) * math.pi / 8]
    out += [cyl("PUMP MOTOR", "gear", (x0 + 1.0 * k, 0, .08 * k), (xp - 1.0 * k, 0, .08 * k), .74 * k, 32, node)] + [ring("PUMP MOTOR RIB", "gear", x, 0, .08 * k, .84 * k, .05 * k, node, 32) for x in np.arange(x0 + 1.3 * k, xp - 1.1 * k, (1.2 if PL.plain() else .42) * k)]
    out += [cyl("SUCTION PIPE", W, (x0 - .2 * k, 0, -.55 * k * 0), (x0 + 1.2 * k, 0, 0), .55 * k, 28, node), cyl("SUCTION PIPE", W, (x1 - 1.0 * k, 0, 0), (x1 + .2 * k, 0, 0), .55 * k, 28, node)]
    # A header on the cage feeds three bosses on the motor barrel.
    out.append(PL.slab("PUMP HEADER", "gear", m - .8 * k, m + 1.0 * k, .68 * k, .98 * k,
                       h - .22 * k, h - .04 * k, .02, node))
    for g in (-.6, .1, .8):
        xx = min(m + (g - .4) * k, xp - 1.15 * k)
        out.append(cyl("PUMP UNION", "steel", (xx, .50 * k, .48 * k), (xx, .80 * k, .48 * k),
                       .09 * k, 10, node))
        # Turn into the union along its axis, leaving room for the inside of the bend.
        path = [(m + g * k, .76 * k, h - .22 * k), (xx, .97 * k, .72 * k),
                (xx, .97 * k, .48 * k), (xx, .80 * k, .48 * k)]
        out.append(tube("PUMP HOSE", "rubber", bend(path, .12 * k), .05 * k, 6, node))
    z = h + .24 * k
    out.append(tube("JET PIPE", W, [(x0 - .4 * k, 0, .89 * k), (x0 + .5 * k, 0, z), (x1 - .5 * k, 0, z), (x1 + .4 * k, 0, .89 * k)], .30 * k, 14, node))
    return out


def draghead(k, node, wide=3.4) -> list:
    """The draghead, level, its neck at (0, 0, 0): a broad box open below, a visor that hangs in it on a pin, teeth and jets in a row, a heel that slides over the ground."""
    b = wide * k / 2
    if K.light():
        return [PL.slab("DRAGHEAD", W, -4.6 * k, -1.0 * k, -b, b, -1.45 * k, .3 * k, 0, node), beam("DRAGHEAD NECK", W, (.2 * k, 0, 0), (-1.4 * k, 0, -.3 * k), 1.0 * k, 1.0 * k, (0, 1, 0), node, 2.2 * k, 1.3 * k)]
    # the neck: round where it meets the pipe, broad where it meets the box
    n = 16 if PL.plain() else 28
    a = np.arange(n) / n * 2 * math.pi
    lines = []
    for t in np.linspace(0, 1, 7):
        q = t * t * (3 - 2 * t)
        e = 2 + 6 * q                                                 # from a circle to a box with round corners
        c, s = np.cos(a), np.sin(a)
        y, z = np.sign(c) * np.abs(c) ** (2 / e) * (.55 * k + (b * .94 - .55 * k) * q), np.sign(s) * np.abs(s) ** (2 / e) * (.55 * k + (.62 * k - .55 * k) * q)
        lines.append(np.column_stack([np.full(n, -2.0 * k * t), y, z - .50 * k * q]))
    V = np.concatenate([*lines, [lines[0].mean(0)], [lines[-1].mean(0)]])
    i, j, m = np.arange(n), (np.arange(n) + 1) % n, len(lines)
    T = np.concatenate([np.concatenate([np.stack([q * n + i, q * n + j, (q + 1) * n + j], 1), np.stack([q * n + i, (q + 1) * n + j, (q + 1) * n + i], 1)]) for q in range(m - 1)] + [np.stack([np.full(n, m * n), j, i], 1), np.stack([np.full(n, m * n + 1), (m - 1) * n + i, (m - 1) * n + j], 1)])
    out = [F.outward(part("DRAGHEAD NECK", W, V, T, 40, node))]
    out += [ring("PIPE FLANGE", W, g, 0, 0, .70 * k, .04 * k, node, 28) for g in (.02 * k, .12 * k)]
    # the box: side plates, a sloping roof with ribs
    sd = [(-1.8 * k, .22 * k), (-3.2 * k, .12 * k), (-3.7 * k, -.55 * k), (-3.2 * k, -1.32 * k), (-1.5 * k, -1.40 * k), (-1.1 * k, -1.10 * k), (-1.7 * k, -.3 * k)]
    out += [K.side("DRAGHEAD SIDE", W, sd, s * b - .07 * k, s * b + .07 * k, node) for s in (-1, 1)]
    out += [K.side("DRAGHEAD ROOF", W, [(-1.7 * k, .16 * k), (-3.15 * k, .06 * k), (-3.62 * k, -.55 * k), (-3.50 * k, -.62 * k), (-3.08 * k, -.08 * k), (-1.7 * k, .02 * k)], -b, b, node)]
    out += [K.side("DRAGHEAD RIB", W, [(-1.9 * k, .10 * k), (-3.2 * k, 0), (-2.5 * k, .42 * k)], y - .035 * k, y + .035 * k, node) for y in np.linspace(-b * .75, b * .75, 5)]
    out += [PL.slab("DRAGHEAD HEEL", "steel", -1.75 * k, -1.05 * k, -b, b, -1.46 * k, -1.22 * k, .05, node)]
    # the visor on its pin, two rams, its teeth
    vs = [(-2.9 * k, .02 * k), (-3.9 * k, -.10 * k), (-4.75 * k, -.85 * k), (-4.60 * k, -1.44 * k), (-4.42 * k, -1.44 * k), (-4.50 * k, -.92 * k), (-3.8 * k, -.30 * k), (-2.9 * k, -.16 * k)]
    out += [K.side("VISOR", W, vs, -b * .93, b * .93, node)] + [K.side("VISOR SIDE", W, [(-2.95 * k, .04 * k), (-3.9 * k, -.08 * k), (-4.76 * k, -.85 * k), (-4.60 * k, -1.44 * k), (-3.5 * k, -1.36 * k)], s * b * .93 - .05 * k, s * b * .93 + .05 * k, node) for s in (-1, 1)]
    out.append(cyl("VISOR PIN", "steel", (-3.0 * k, -b * 1.12, -.08 * k), (-3.0 * k, b * 1.12, -.08 * k), .13 * k, 14, node))
    for y in (-b * .45, b * .45):
        a_, c_ = E([-1.7 * k, y, .42 * k]), E([-4.0 * k, y, .02 * k])
        d = (c_ - a_) / np.linalg.norm(c_ - a_)
        out += [cyl("VISOR RAM", C, a_, a_ + d * 1.35 * k, .13 * k, 14, node), cyl("VISOR ROD", "chrome", a_ + d * 1.3 * k, c_, .07 * k, 10, node), PL.slab("VISOR LUG", W, -1.85 * k, -1.55 * k, y - .10 * k, y + .10 * k, .02 * k, .50 * k, .02, node), PL.slab("VISOR LUG", W, -4.12 * k, -3.88 * k, y - .10 * k, y + .10 * k, -.25 * k, .12 * k, .02, node)]
    for y in np.linspace(-b * .86, b * .86, 9 if PL.plain() else 13):
        out.append(K.side("TOOTH", "steel", [(-4.62 * k, -1.30 * k), (-4.36 * k, -1.36 * k), (-4.30 * k, -1.86 * k)], y - .07 * k, y + .07 * k, node))
    out.append(tube("JET PIPE", W, [(.1 * k, 0, .89 * k), (-1.5 * k, 0, .80 * k), (-1.75 * k, b * .3, .55 * k), (-1.75 * k, b * .62, .20 * k)], .15 * k, 10, node, spline=4))
    out.append(tube("JET PIPE", W, [(-1.5 * k, 0, .80 * k), (-1.75 * k, -b * .3, .55 * k), (-1.75 * k, -b * .62, .20 * k)], .15 * k, 10, node, spline=4))
    return out


def elbow(k, node) -> list:
    """What slides down the ship's side: a heavy plate in two rails, the bend that takes the pipe into it, the round joint the pipe turns in. The pipe's joint is at (0, 0, 0), the plate
    inboard of it."""
    y0 = -1.50 * k
    out = [PL.slab("SLIDE", C, -1.75 * k, 1.75 * k, y0 - .30 * k, y0 + .06 * k, -2.0 * k, 2.4 * k, .05, node)]
    if K.light():
        return out + [cyl("SUCTION BEND", W, (0, y0, 0), (0, .5 * k, 0), .75 * k, 10, node)]
    out += [PL.slab("SLIDE EDGE", "steel", s * 1.60 * k - .22 * k, s * 1.60 * k + .22 * k, y0 - .52 * k, y0 + .16 * k, -2.0 * k, 2.4 * k, .04, node) for s in (-1, 1)]
    out += [PL.slab("SLIDE RIB", C, -1.45 * k, 1.45 * k, y0 + .02 * k, y0 + .34 * k, z - .07 * k, z + .07 * k, .01, node) for z in (-1.8 * k, -1.2 * k, 1.3 * k, 2.2 * k)]
    out += [cyl("SUCTION BEND", W, (0, y0 - .1 * k, 0), (0, -.55 * k, 0), .78 * k, 34, node), cyl("TURNING GLAND", C, (0, y0 + .30 * k, 0), (0, y0 + .52 * k, 0), 1.02 * k, 34, node), cyl("TURNING GLAND", C, (0, -.72 * k, 0), (0, -.55 * k, 0), .96 * k, 34, node)]
    out += [cyl("GLAND BOLT", "steel", (.90 * k * math.cos(a), y0 + .24 * k, .90 * k * math.sin(a)), (.90 * k * math.cos(a), y0 + .60 * k, .90 * k * math.sin(a)), .045 * k, 6, node) for a in np.arange(0 if PL.plain() else 16) * math.pi / 8]
    out += [PL.slab("SLIDE LUG", C, g - .10 * k, g + .10 * k, y0 - .25 * k, y0 + 1.75 * k, 1.75 * k, 2.35 * k, .03, node) for g in (-.62 * k, .62 * k)]
    out += [cyl("HOIST PIN", "steel", (-.75 * k, 0, 2.05 * k), (.75 * k, 0, 2.05 * k), .12 * k, 14, node)]
    return out


def knee_bend(k, node) -> list:
    """The first piece of the pipe that turns with it: a hollow box round the joint, narrowing into the pipe."""
    out = [cyl("TRUNNION", W, (0, -.56 * k, 0), (0, .62 * k, 0), .86 * k, 12 if K.light() else 36, node)]
    if not K.light():
        out += [cyl("TRUNNION LID", C, (0, .60 * k, 0), (0, .76 * k, 0), .70 * k, 30, node), cyl("TRUNNION LID", "steel", (0, .74 * k, 0), (0, .86 * k, 0), .22 * k, 16, node)]
        out.append(tube("JET PIPE", W, bend([(-2.4 * k, 0, .89 * k), (-1.5 * k, 0, .89 * k), (-1.15 * k, 0, .30 * k)], .3 * k, 4), .19 * k, 14, node))
        out.append(beam("TRUNNION ARM", W, (-.2 * k, 0, 0), (-2.1 * k, 0, 0), 1.10 * k, 1.66 * k, (0, 1, 0), node, 1.05 * k, 1.05 * k))
    return out


def rope(a, b, k, node, gap=.36, block=True, head_spacing=None) -> list:
    """The hoist's two ropes from a frame's head to a pin, with the yellow block over the pin."""
    a, b = E(a, float), E(b, float)
    d = (a - b) / np.linalg.norm(a - b)
    x = E([1.0, 0, 0])
    x = x - d * (x @ d)
    x /= np.linalg.norm(x)
    top = b + d * 1.05 * k
    # The upper wheels have fixed transverse axes even when the pipe slopes.
    offset = x * gap * k if head_spacing is None else E([head_spacing, 0, 0])
    out = [tube("HOIST ROPE", "steel", [top + x * s * .30 * k, a + s * offset], .034, 5, node) for s in (-1, 1)]
    if block and not K.light():
        out += [beam("HOIST BLOCK", "yellow", b + d * .05 * k, top + d * .28 * k, .74 * k, .26 * k, x, node, .52 * k, .22 * k), *[cyl("SHEAVE", "gear", top + x * s * .02 + np.cross(d, x) * -.10 * k, top + x * s * .02 + np.cross(d, x) * .10 * k, .34 * k, 22, node) for s in (1,)]]
    return out
