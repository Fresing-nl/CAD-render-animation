"""What the straddling machines are drawn with (task 0889e): welded box girders that taper, bolted joints, legs, ladders, railings, walkways, cabs you
look into, an engine house, winches, sheaves, ropes, big wheels in their forks. Everything counts from the machine's own zero, metres."""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from ..heavy_parts._kit import Bench, bolts, figure, ring, slab                                                          # noqa: F401 – the machines take these from here
from ..heavy_parts.pairs import wheel
from ..kit import FRONT, SIDE, TOP, bar, circle, join, part, plate, rbox, rect, revolve, rounded, tube                    # noqa: F401
from ..parts import fr_badge, seat

BED, GREY, STEEL = "body", "frame_grey", "steel"


def axes(d, up=(0, 0, 1)):
    """Columns: along d, across, and as near to ``up`` as it goes."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    y = np.cross(up, d)
    if np.linalg.norm(y) < 1e-6:
        y = np.cross((1, 0, 0), d)
    y /= np.linalg.norm(y)
    return np.stack([d, y, np.cross(d, y)], 1)


def girder(b, name, a, c, size, end=None, up=(0, 0, 1), mat=BED, lip=.03, cap=True, ribs=0, far=True):
    """A welded box girder from ``a`` to ``c``; ``size`` = (wide, high) at a, ``end`` at c. Its upper and lower plates stand out ``lip`` over the webs;
    ``ribs`` = stiffeners round it."""
    v = b.v
    a, c = np.asarray(a, float), np.asarray(c, float)
    L, R = np.linalg.norm(c - a), axes(c - a, up)
    (w0, h0), (w1, h1) = size, end or size
    t = min(.030, .10 * min(h0, h1))

    def fit(q, inset=0.0):                                          # a box of size (L, 1, 1) -> the girder's
        s = (q.V[:, 0] / L + .5).clip(0, 1)
        q.V[:, 1] *= (w0 + (w1 - w0) * s - inset)
        q.V[:, 2] *= (h0 + (h1 - h0) * s - inset)
        return part(name, mat, q.V, q.T, 30)

    def place(q):
        b.add(q.moved(R, (a + c) / 2))
    if not v.near:
        place(fit(rbox(name, mat, (L, 1, 1), (0, 0, 0), 0, 0)))
    else:
        place(fit(rbox(name, mat, (L, 1, 1), (0, 0, 0), 0, 0), 2 * t if v.close else .001))
        for s in (1, -1):                                           # the two flange plates
            x = np.array([-L / 2, L / 2, L / 2, -L / 2])
            y = np.array([-w0 / 2 - lip, -w1 / 2 - lip, w1 / 2 + lip, w0 / 2 + lip])
            q = slab(name, mat, np.stack([x, y], 1), TOP, -t / 2, t / 2, .006 if v.close else 0, sides=2)
            z0, z1 = s * (h0 - t) / 2, s * (h1 - t) / 2
            q.V[:, 2] += z0 + (z1 - z0) * (q.V[:, 0] / L + .5)
            place(q)
        if v.close:                                                 # its webs in front of the core: a shadow under each flange
            for s in (1, -1):
                q = slab(name, mat, [(-L / 2, -h0 / 2 + t), (L / 2, -h1 / 2 + t), (L / 2, h1 / 2 - t), (-L / 2, h0 / 2 - t)], SIDE, -.006, .006)
                y0, y1 = s * (w0 / 2 - .008), s * (w1 / 2 - .008)
                q.V[:, 1] += y0 + (y1 - y0) * (q.V[:, 0] / L + .5)
                place(q)
        for k in range(ribs):
            s = (k + 1) / (ribs + 1)
            w, h = w0 + (w1 - w0) * s, h0 + (h1 - h0) * s
            for y in (1, -1):
                place(rbox(name + " RIB", mat, (.016, lip - .002, h - 2 * t), ((s - .5) * L, y * (w / 2 + lip / 2 - .002), 0), 0, 0))
    if far:
        n = 1 if max(abs(w1 - w0), abs(h1 - h0)) < .25 else 2
        for k in range(n):                                          # the far shape's boxes stand upright: a slanting one as its bounding box
            p, q = a + (c - a) * k / n, a + (c - a) * (k + 1) / n
            s = (k + .5) / n
            e = np.abs(R[:, 1]) * (w0 + (w1 - w0) * s) / 2 + np.abs(R[:, 2]) * (h0 + (h1 - h0) * s) / 2
            d = np.abs(q - p) + 2 * e
            b.boxes.append((tuple(d.tolist()), tuple(((p + q) / 2).tolist())))


def joint(b, at, d, size, up=(0, 0, 1), mat=BED, out=.07):
    """A bolted joint square to ``d``: two thick plates that stand out round the girder, with bolts on both sides."""
    v = b.v
    if not v.near:
        return
    R, (w, h) = axes(d, up), size
    w, h, t = w + 2 * out, h + 2 * out, .028
    for s in (1, -1):
        q = slab("JOINT PLATE", mat, rect(-w / 2, -h / 2, w / 2, h / 2, .02, 1), np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]]), s * .001, s * t, .004 if v.close else 0)
        b.add(q.moved(R, at))
    if v.close:
        n, m = max(2, round(w / .16)), max(2, round(h / .16))
        P = [(s * (w / 2 - out / 2), -h / 2 + h * (k + .5) / m) for k in range(m) for s in (1, -1)] + [(-w / 2 + w * (k + .5) / n, s * (h / 2 - out / 2)) for k in range(n) for s in (1, -1)]
        for look, x in (("x", t), ("-x", -t)):
            b.add(bolts("JOINT BOLTS", [(x, y, z) for y, z in P], look, .013, .016).moved(R, at))


def gusset(b, corner, along, down, long, t=.03, mat=BED):
    """A three-cornered plate in the angle between a leg and a beam."""
    if not b.v.near:
        return
    u, w = np.asarray(along, float), np.asarray(down, float)
    n = np.cross(u, w)
    q = slab("GUSSET", mat, [(0, 0), (long, 0), (long, .05), (.05, long), (0, long)], TOP, -t / 2, t / 2, .005 if b.v.close else 0, sides=2)
    b.add(q.moved(np.stack([u, w, n], 1), corner))


def railing(b, pts, high=1.1, every=1.5, mat="yellow_hose", toe=True, closed=False):
    """A railing along points on a walkway's edge: posts, a hand rail, a knee rail, a toe board."""
    v = b.v
    P = [np.asarray(p, float) for p in pts]
    if closed:
        P.append(P[0])
    up = np.array([0, 0, 1.0])
    n = v.pick(8, 5, 3)
    for p, q in zip(P, P[1:]):
        L = np.linalg.norm(q - p)
        k = max(1, math.ceil(L / every))
        for h, r in ((high, .021), (high * .52, .014)) if v.near else ((high, .025),):
            b.add(tube("RAILING", mat, [p + up * h, q + up * h], r, n))
        for i in range(k + 1) if v.near else ():
            s = p + (q - p) * i / k
            b.add(tube("RAILING", mat, [s, s + up * high], .019, n))
            if v.close:
                b.add(rbox("RAILING FOOT", mat, (.09, .09, .012), s + up * .006, 0, 0))
        if toe and v.near:
            d = (q - p) / L
            q2 = rbox("TOE BOARD", mat, (L, .008, .10), (0, 0, 0), 0, 0)
            b.add(q2.moved(axes(d), (p + q) / 2 + up * .055))


def walkway(b, x0, x1, y0, y1, z, along="x", mat="galv"):
    """A grating on a frame: bars with gaps you see the ground through from close by, a sheet from far away."""
    v = b.v
    if not v.near:
        b.block("WALKWAY", mat, (x1 - x0, y1 - y0, .05), ((x0 + x1) / 2, (y0 + y1) / 2, z - .025), 0, 0)
        return
    for y in (y0 + .012, y1 - .012):
        b.block("WALKWAY FRAME", mat, (x1 - x0, .024, .09), ((x0 + x1) / 2, y, z - .045), 0, 0)
    for x in (x0 + .012, x1 - .012):
        b.block("WALKWAY FRAME", mat, (.024, y1 - y0, .09), (x, (y0 + y1) / 2, z - .045), 0, 0)
    step = .055 if v.close else .22
    n = int((x1 - x0) / step)
    V0, one = [], rbox("GRATING", mat, (.010 if v.close else .08, y1 - y0 - .04, .032), (0, 0, 0), 0, 0)
    for k in range(1, n):
        V0.append(one.moved(t=(x0 + (x1 - x0) * k / n, (y0 + y1) / 2, z - .018)))
    m = max(2, round((y1 - y0) / .15)) if v.close else 0
    for k in range(1, m):
        V0.append(rbox("GRATING", mat, (x1 - x0 - .04, .006, .012), ((x0 + x1) / 2, y0 + (y1 - y0) * k / m, z - .008), 0, 0))
    if V0:
        b.add(join(V0, "GRATING"))


def ladder(b, foot, top_z, look, wide=.44, cage=True, off=.18, mat="yellow_hose", cage_radius=.36):
    """A ladder from ``foot`` up to ``top_z``; who climbs looks along ``look`` (a horizontal direction towards the steel). Above 2.3 m it has a cage."""
    v = b.v
    foot, look = np.asarray(foot, float), np.asarray(look, float)
    side = np.array([-look[1], look[0], 0])
    up = np.array([0, 0, 1.0])
    H = top_z - foot[2]
    n = v.pick(8, 5, 3)
    for s in (1, -1):
        b.add(tube("LADDER", mat, [foot + side * s * wide / 2, foot + side * s * wide / 2 + up * (H + 1.05)], .024, n))
        for k in range(max(2, math.ceil(H / 2.2))) if v.close else ():
            p = foot + side * s * wide / 2 + up * (.3 + (H - .5) * k / max(1, math.ceil(H / 2.2) - 1))
            b.add(tube("LADDER FOOT", mat, [p, p + look * off], .016, 6))
    if not v.near:
        return
    m = round(H / .28)
    b.add(join([tube("LADDER RUNG", mat, [foot + side * wide / 2 + up * (k * H / m), foot - side * wide / 2 + up * (k * H / m)], .013, v.pick(6, 4, 3)) for k in range(1, m + 1)], "LADDER RUNG"))
    if cage and H > 3:
        a = np.linspace(0, math.pi, v.pick(9, 5, 3))
        hoops = np.linspace(2.3, H + 1.0, max(2, round((H - 1.3) / .9)))
        C = [side * math.cos(t) * cage_radius - look * (math.sin(t) * .62 + .02) for t in a]
        for h in hoops:
            b.add(bar("LADDER CAGE", mat, [foot + c + up * h for c in C], [(-.003, -.025), (.003, -.025), (.003, .025), (-.003, .025)], up=[-c / np.linalg.norm(c) for c in C]))
        for c in C[1::2] if v.close else C[1:-1:2]:
            b.add(tube("LADDER CAGE", mat, [foot + c + up * hoops[0], foot + c + up * hoops[-1]], .010, 4))


def sheave(r, w, n, mat="castiron", near=True):
    """A rope sheave, its axis along y; not ``near``: a disc with its groove."""
    if not near:
        return revolve("SHEAVE", mat, [(0, w * .4), (r, w / 2), (r * .86, 0), (r, -w / 2), (0, -w * .4)], n, angle=35)
    return revolve("SHEAVE", mat, [(r * .22, w / 2), (r * .30, w / 2), (r * .34, w * .22), (r * .80, w * .22), (r, w / 2), (r * 1.0, w * .36), (r * .88, 0), (r * 1.0, -w * .36), (r, -w / 2), (r * .80, -w * .22), (r * .34, -w * .22), (r * .30, -w / 2), (r * .22, -w / 2)], n, angle=35)


def block_of_sheaves(b, at, r, n, wide, node="body", down=False, axis="y", mat=GREY, name="ROPE BLOCK"):
    """Two cheeks with ``n`` sheaves between them on one pin; ``down``: its lugs point down (the lower block), else up. ``axis`` = the pin's direction."""
    v = b.v
    R = np.eye(3) if axis == "y" else np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]])
    if not v.near:
        b.add(rbox(name, mat, (r * 2.0, wide, r * 2.4), (0, 0, 0), 0, 0).moved(R, at, node=node))
        return
    s = -1 if down else 1
    got = []
    o = [(-r * 1.12, -s * r * .55), (-r * .62, -s * r * 1.10), (r * .62, -s * r * 1.10), (r * 1.12, -s * r * .55), (r * 1.12, s * r * .30), (r * .45, s * r * 1.75), (-r * .45, s * r * 1.75), (-r * 1.12, s * r * .30)]
    t = min(.03, wide * .12)
    for y in (1, -1):
        got.append(slab(name, mat, rounded(o, r * .25, 2) if v.close else o, SIDE, y * (wide / 2 - t), y * wide / 2, .004 if v.close else 0, holes=(circle(0, s * r * 1.40, r * .17, 10),) if v.close else ()))
        if v.close:
            got.append(bolts(name + " PIN", [(0, y * wide / 2, 0)], "y" if y > 0 else "-y", r * .20, .03))
            got.append(bolts(name + " BOLTS", [(x * r * .85, y * wide / 2, -s * r * .55) for x in (1, -1)], "y" if y > 0 else "-y", .014, .012))
    w = (wide - 2 * t - .01) / n
    for k in range(n):
        got.append(sheave(r * .92, w * .86, v.pick(24, 9, 6), near=v.close).moved(t=(0, (k - (n - 1) / 2) * w, 0)))
    got.append(tube(name + " PIN", "steel", [(0, -wide / 2 + .002, s * r * 1.40), (0, wide / 2 - .002, s * r * 1.40)], r * .16, v.pick(14, 6, 4)))
    b.add(*(q.moved(R, at, node=node) for q in got))


def winch(b, at, r, long, axis="x", node="body", mat=GREY):
    """A rope drum with its rope wound on, flanges, a gearbox and a motor at one end, on two feet. ``axis`` = the drum's direction."""
    v = b.v
    R = np.array([[0., 1, 0], [-1, 0, 0], [0, 0, 1]]) if axis == "x" else np.eye(3)
    n = v.pick(28, 12, 8)
    if v.close:
        m = max(4, round(long / .030))
        prof = [(r * .74, long / 2)] + [(r * (.78 if k % 2 else .84), long / 2 - long * (k + .5) / m) for k in range(m)] + [(r * .74, -long / 2)]
        q = [revolve("DRUM ROPE", "steel", prof, 24, angle=60)]
    else:
        q = [revolve("DRUM ROPE", "castiron", [(r * .8, long / 2), (r * .8, -long / 2)], n)]
    for y in (1, -1):
        q.append(revolve("DRUM FLANGE", mat, [(0, .016), (r * 1.08, .016), (r * 1.08, -.016), (0, -.016)], n).moved(t=(0, y * (long / 2 + .016), 0)))
        q.append(rbox("DRUM FOOT", mat, (r * 1.7, .05, r * 1.25), (0, y * (long / 2 + .075), -r * .62), .01, 1) if v.near else rbox("DRUM FOOT", mat, (r * 1.4, .05, r), (0, y * (long / 2 + .075), -r * .5), 0, 0))
    if v.near:
        y = long / 2 + .10
        q += [revolve("WINCH GEARBOX", "castiron", [(0, y + .34), (r * .42, y + .34), (r * .42, y + .20), (r * .66, y + .18), (r * .66, y), (0, y)], n),
              revolve("WINCH MOTOR", "black", [(0, y + .62), (r * .30, y + .62), (r * .30, y + .34), (0, y + .34)], v.pick(18, 8, 5))]
        if v.close:
            q.append(bolts("WINCH BOLTS", [(r * .56 * math.cos(a), y + .18, r * .56 * math.sin(a)) for a in np.arange(10) * math.pi / 5], "y", .010, .012))
    b.add(*(p.moved(R, at, node=node) for p in q))


def ropes(b, tops, bottoms, r=.011, node="body", mat="steel"):
    """Straight wire ropes from top to bottom, one tube each."""
    b.add(join([tube("WIRE ROPE", mat, [p, q], r, b.v.pick(8, 4, 3), caps=False) for p, q in zip(tops, bottoms)], "WIRE ROPE", node=node))


def lettering(b, text, at, look, h, mat="white_lamp", node="body", board=False):
    """Stencilled figures on a flat side; ``look`` = where that side looks. ``board``: on a dark board of their own, over the ribs."""
    if not b.v.near:
        return
    N = np.asarray(look, float)
    x = np.cross([0, 0, 1.0], N)
    R = np.stack([x, [0, 0, 1.0], N], 1)
    step = h * .72
    if board:
        w, at = step * len(text) + .30 * h, np.asarray(at, float) + N * .034
        b.add(slab("BOARD", "frame_grey", rect(-w / 2, -h * .70, w / 2, h * .70, .10 * h, 3), TOP, -.034, 0, .004 if b.v.close else 0).moved(R, at, node=node))
    for k, c in enumerate(text):
        dx = (k - (len(text) - 1) / 2) * step
        if c == "1":                                                # one bar as high as the others
            shapes = [np.array([(-h * .085, -h / 2), (h * .085, -h / 2), (h * .085, h / 2), (-h * .085, h / 2)])]
        elif c.isdigit():
            shapes = figure(c, h)
        elif c == "t":                                              # tonnes
            s, u = h * .17, h * .62
            shapes = [np.array([(-s / 2, -h / 2), (s / 2, -h / 2), (s / 2, u / 2 + h * .02), (-s / 2, u / 2 + h * .02)]), np.array([(-s * 1.5, h * .10), (s * 1.5, h * .10), (s * 1.5, h * .10 + s * .9), (-s * 1.5, h * .10 + s * .9)])]
        else:
            continue
        for i, o in enumerate(shapes):
            b.add(slab("LETTERS", mat, o, TOP, .0005 * (i + 1), .002 + .0005 * i, 0).moved(R, np.asarray(at, float) + x * dx, node=node))


def badge(b, at, look, h, node="body"):
    if b.v.near:
        b.add(*(q.moved(node=node) for q in fr_badge(at, look, h, b.v.close)))


# --------------------------------------------------------------------------------------------- what stands on it
def louvres(b, at, w, h, look, name="GRILLE"):
    """Slanting slats in a frame, dark behind; ``at`` = its middle on the surface, ``look`` = outwards (level)."""
    v = b.v
    N = np.asarray(look, float)
    x = np.cross([0, 0, 1.0], N)
    R = np.stack([x, [0, 0, 1.0], N], 1)
    fr = .035
    q = [slab(name + " FRAME", "black", rect(-w / 2, -h / 2, w / 2, h / 2, .015, 1), TOP, 0, .022, .004 if v.close else 0, holes=(rect(-w / 2 + fr, -h / 2 + fr, w / 2 - fr, h / 2 - fr, .01, 1),) if v.near else ())]
    if v.near:
        q.append(rbox(name + " DEEP", "dark", (w - .04, h - .04, .004), (0, 0, .003), 0, 0))
        n = max(4, round(h / (.055 if v.close else .14)))
        for k in range(n):
            s = rbox(name, "black", (w - 2 * fr, (h - 2 * fr) / n * .9, .005), (0, 0, 0), 0, 0)
            s.V[:, 2] += -s.V[:, 1] * .45 + .014
            q.append(s.moved(t=(0, -h / 2 + fr + (h - 2 * fr) * (k + .5) / n, 0)))
    b.add(*(p.moved(R, at) for p in q))


def engine_house(b, x0, x1, y0, y1, z0, z1, mat="panel_grey", doors=3, exhaust=True, name="ENGINE HOUSE"):
    """The house of engine and pumps: a frame, door panels with gaps and hinges on both long sides, louvres at the ends, a roof that stands out."""
    v = b.v
    L, W, H = x1 - x0, y1 - y0, z1 - z0
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    b.block(name, mat if not v.near else "dark", (L - .05, W - .05, H - .06), (xm, ym, (z0 + z1) / 2), 0, 0, far=True)
    b.block(name + " ROOF", mat, (L + .08, W + .08, .07), (xm, ym, z1 - .03), .02 if v.close else 0, 1)
    if not v.near:
        return
    b.block(name + " BASE", GREY, (L + .02, W + .02, .12), (xm, ym, z0 + .06), .01, 1)
    for x in (x0 + .04, x1 - .04):
        for y in (y0 + .04, y1 - .04):
            b.block(name + " POST", mat, (.09, .09, H - .16), (x, y, (z0 + z1) / 2 + .02), .008, 1)
    a, c = x0 + .09, x1 - .09
    for s, y in ((1, y1), (-1, y0)):
        for k in range(doors):
            p, q = a + (c - a) * k / doors + .005, a + (c - a) * (k + 1) / doors - .005
            lou = k == (0 if s > 0 else doors - 1)
            z2, z3 = z0 + .135, z1 - .085
            b.add(slab(name + " DOOR", mat, rect(p, z2, q, z3, .02, 2), SIDE, y - s * .035, y + s * .002, .006 if v.close else 0))
            if lou:
                louvres(b, ((p + q) / 2, y + s * .002, (z2 + z3) / 2), (q - p) * .82, (z3 - z2) * .74, (0, s, 0))
            if v.close:
                for z in (z2 + .15 * (z3 - z2), z3 - .15 * (z3 - z2)):
                    b.add(tube(name + " HINGE", "steel", [(p + .02, y + s * .012, z - .05), (p + .02, y + s * .012, z + .05)], .012, 8))
                b.block(name + " LATCH", "black", (.05, .016, .14), (q - .07, y + s * .010, (z2 + z3) / 2), .004, 1)
    for s, x in ((1, x1), (-1, x0)):
        b.add(slab(name + " END", mat, rect(y0 + .09, z0 + .135, y1 - .09, z1 - .085, .02, 2), FRONT, x - s * .035, x + s * .002, .006 if v.close else 0))
        louvres(b, (x + s * .002, ym, (z0 + z1) / 2 + .02), W * .62, H * .55, (s, 0, 0))
    if exhaust:
        ex, ey = x0 + .22 * L, y0 + .25 * W
        c = [(ex, ey, z1 - .05), (ex, ey, z1 + .34), (ex - .03, ey, z1 + .43), (ex - .13, ey, z1 + .50)]
        b.add(tube("EXHAUST", "steel", c, .055, v.pick(18, 8, 5), spline=v.pick(4, 1, 0), caps=False), tube("EXHAUST", "dark", [c[-2], np.array(c[-1]) + [.004, 0, -.003]], .047, 10),
              revolve("EXHAUST SHIELD", "galv", [(.085, 0), (.085, .26), (.080, .26), (.080, 0)], v.pick(20, 8, 5), "z", closed=True).moved(t=(ex, ey, z1)))


def cab(b, at, size, look, node="body", side=1, floor=True, roof=BED, frame=BED):
    """A driver's cab hanging or standing by itself: ``at`` = the middle of its floor, ``size`` = (long, wide, high), the driver looks along ``look``.
    Posts, panes all round, glass in the floor, a door at the back on the ``side``, seat, two consoles, a wiper, a lamp."""
    v = b.v
    (L, W, H), look = size, np.asarray(look, float)
    R = axes(look)
    q, p = [], .055
    lean = .16 * H                                                  # the front leans out over the work: he looks down

    def add(part_):
        q.append(part_)

    def pane(o, fr, w):
        add(slab("CAB PANE", "clear", o, fr, w - .003, w + .003))
    lo, hi = .10, H - .12
    xf = lambda z: L / 2 + lean * (.35 + .65 * (z / H) - .5) - .02          # noqa: E731
    add(rbox("CAB ROOF", roof, (L + .14, W + .06, .13), (.03, 0, H - .055), .045 if v.close else .02, v.pick(2, 1, 0)))
    add(rbox("CAB FLOOR", frame, (L * (.46 if floor and v.near else 1), W, .11), (-L / 2 + L * (.23 if floor and v.near else .5), 0, .055), .012, 1))
    if not v.near:
        add(rbox("CAB PANE", "clear", (L - .02, W - .02, H - .2), (0, 0, H / 2), 0, 0))
        b.boxes.append((tuple(np.abs(R @ np.array([L, W, H])).tolist()), tuple((np.asarray(at) + [0, 0, H / 2]).tolist())))
        b.add(*(x.moved(R, at, node=node) for x in q))
        return
    b.boxes.append((tuple(np.abs(R @ np.array([L, W, H])).tolist()), tuple((np.asarray(at) + [0, 0, H / 2]).tolist())))
    if floor:                                                       # the glass floor in its frame
        add(slab("CAB FLOOR FRAME", frame, rect(-L * .04, -W / 2, xf(.05), W / 2, .01, 1), TOP, .0, .07, .004 if v.close else 0, holes=(rect(.0, -W / 2 + .07, xf(.05) - .07, W / 2 - .07, .03, 3),)))
        add(slab("CAB PANE", "clear", rect(-.005, -W / 2 + .065, xf(.05) - .065, W / 2 - .065, .03, 3), TOP, .028, .042))
        if v.close:
            add(join([rbox("CAB FLOOR BAR", GREY, (xf(.05) - .10, .014, .02), (xf(.05) / 2 - .03, y, .058), 0, 0) for y in np.linspace(-W / 2 + .2, W / 2 - .2, 4)], "CAB FLOOR BAR"))
    for s in (1, -1):
        y = s * (W / 2 - p / 2)
        add(tube("CAB POST", frame, [(xf(lo), y, lo - .04), (xf(hi), y, hi + .04)], p / 2, v.pick(10, 6, 4)))
        add(rbox("CAB POST", frame, (p, p, hi - lo + .08), (-L / 2 + p / 2, y, (lo + hi) / 2), .010, 1))
        add(rbox("CAB POST", frame, (p, p, hi - lo + .08), (-L * .06, y, (lo + hi) / 2), .010, 1))
        yy = s * (W / 2 - .018)
        pane([(-L * .06 + .03, lo + .02), (xf(lo + .02) - .035, lo + .02), (xf(hi) - .035, hi), (-L * .06 + .03, hi)], SIDE, yy)
        if s == side:                                               # the door: its own frame, a handle, a kick plate
            d = rounded([(-L / 2 + .06, lo + .01), (-L * .06 - .035, lo + .01), (-L * .06 - .035, hi), (-L / 2 + .06, hi)], .04, 3)
            i = rounded([(-L / 2 + .12, lo + .38), (-L * .06 - .095, lo + .38), (-L * .06 - .095, hi - .06), (-L / 2 + .12, hi - .06)], .03, 3)
            add(slab("CAB DOOR", frame, d, SIDE, s * (W / 2 - .03), s * (W / 2 + .006), .004 if v.close else 0, holes=(i,)))
            pane(i, SIDE, s * (W / 2 - .012))
            add(tube("CAB DOOR HANDLE", "steel", [(-L * .06 - .065, s * (W / 2 + .035), lo + .55), (-L * .06 - .065, s * (W / 2 + .035), lo + .85)], .011, 8))
        else:
            add(slab("CAB SIDE", frame, [(-L / 2 + .04, lo - .02), (-L * .06, lo - .02), (-L * .06, lo + .55), (-L / 2 + .04, lo + .55)], SIDE, s * (W / 2 - .03), s * (W / 2 - .002), .004 if v.close else 0))
            pane([(-L / 2 + .05, lo + .55), (-L * .06 - .02, lo + .55), (-L * .06 - .02, hi), (-L / 2 + .05, hi)], SIDE, yy)
    # front pane, leaning
    n0, n1 = np.array([xf(lo + .03), 0, lo + .03]), np.array([xf(hi), 0, hi])
    w = W / 2 - p
    front = np.array([n0 + [0, w, 0], n0 - [0, w, 0], n1 - [0, w, 0], n1 + [0, w, 0]])
    nn = np.cross(front[1] - front[0], front[3] - front[0])
    nn /= np.linalg.norm(nn)
    if nn[0] < 0:
        front, nn = front[[1, 0, 3, 2]], -nn
    add(part("CAB PANE", "clear", np.concatenate([front + nn * .003, front - nn * .003]), np.array([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 1), (1, 4, 5), (1, 5, 2), (2, 5, 6), (2, 6, 3), (3, 6, 7), (3, 7, 0), (0, 7, 4)]), 20))
    add(rbox("CAB SILL", frame, (.07, W - .02, .10), (xf(.06) - .02, 0, .06), .015, 1))
    add(slab("CAB BACK", frame, rect(-W / 2 + .04, lo - .02, W / 2 - .04, hi + .02, .01, 1), FRONT, -L / 2 + .004, -L / 2 + .03, 0, holes=(rect(-W / 2 + .16, lo + .85, W / 2 - .16, hi - .10, .05, 3),)))
    add(slab("CAB PANE", "clear", rect(-W / 2 + .16, lo + .85, W / 2 - .16, hi - .10, .05, 3), FRONT, -L / 2 + .012, -L / 2 + .020))
    # inside
    k = min(1.0, H / 2.0)
    q += [s.moved(np.eye(3) * k, (-.22, 0, .11)) for s in seat(near=v.close)]
    for s in (1, -1):
        add(rbox("CONSOLE", "interior", (.46, .16, .16), (.02, s * .36 * k, .11 + .52 * k), .03, 1))
        add(rbox("CONSOLE", "interior", (.10, .10, .48 * k), (-.08, s * .36 * k, .11 + .24 * k), 0, 0))
        add(tube("JOYSTICK", "black", [(.14, s * .36 * k, .11 + .60 * k), (.17, s * .36 * k, .11 + .78 * k)], .018, 7))
    add(rbox("SCREEN", "black", (.03, .28, .20), (.44, -.30 * k, .11 + .95 * k), .01, 1))
    add(tube("SCREEN ARM", "black", [(.24, -.36 * k, .11 + .60 * k), (.42, -.31 * k, .11 + .90 * k)], .012, 6))
    if v.close:
        f = lambda s, y: (front[0] + (front[3] - front[0]) * s) * [1, 0, 1] + [0, y, 0] + nn * .02          # noqa: E731
        add(tube("WIPER", "black", [f(.02, .18), f(.55, -.10)], .008, 6)), add(tube("WIPER", "black", [f(.30, -.22), f(.80, .02)], .010, 5))
        add(rbox("CAB COOLER", "panel_grey", (.62, W * .6, .20), (-L * .18, 0, H + .10), .03, 1))
        add(rbox("CAB COOLER GRILLE", "dark", (.02, W * .5, .12), (-L * .18 + .305, 0, H + .10), 0, 0))
        add(tube("GRAB RAIL", "yellow_hose", [(-L / 2 - .05, side * (W / 2 - .05), .5), (-L / 2 - .05, side * (W / 2 - .05), 1.5)], .015, 7))
    b.add(*(x.moved(R, at, node=node) for x in q))
    for s in (1, -1):
        c = np.asarray(at) + R @ np.array([L / 2 + .05, s * (W / 2 - .16), H - .02])
        n = len(b.out)
        b.lamp("WORK LAMP", f"work_cab{'a' if s > 0 else 'b'}", "work", tuple(np.abs(R @ np.array([.05, .14, .09])).tolist()), tuple(c.tolist()), tuple((R @ np.array([.8, 0, -.6])).tolist()), .010, "white_lamp")
        for x in b.out[n:]:
            x.node = node


# --------------------------------------------------------------------------------------------- wheels
def tyre_of(r, w, twin=False, solid=False):
    """What ``heavy_parts.pairs.wheel`` wants to know of a tyre."""
    return SimpleNamespace(r=r, tw=w, twin=twin, solid=solid)


def big_wheel(b, t, node, at, out, driven):
    """A wheel with its middle at ``at``; the tyre is the transporter's, larger."""
    k = len(b.out)
    if t.solid and b.v.near:                                        # solid rubber: smooth, with a groove, no blocks
        R, w, rim = t.r, t.tw, t.r * .60
        prof = [(rim, .47 * w), (R - .05, .50 * w), (R - .012, .47 * w), (R, .42 * w), *(((R, .05 * w), (R - .02, .035 * w), (R - .02, -.035 * w), (R, -.05 * w)) if b.v.close else ()), (R, -.42 * w), (R - .012, -.47 * w), (R - .05, -.50 * w), (rim, -.47 * w)]
        b.add(revolve("TYRE", "rubber", prof, b.v.pick(40, 18, 8), angle=38).moved(node=node))
        n = len(b.out)
        wheel(b, SimpleNamespace(r=R * 1.04, tw=w, twin=False), node, 0.0, out, driven)
        b.out[n:] = [p for p in b.out[n:] if not p.name.startswith("TYRE")]
    else:
        wheel(b, t, node, 0.0, out, driven)
    for p in b.out[k:]:
        p.V = p.V + np.asarray(at, float)


def flat_bar(b, name, mat, pts, wide, thick, node="body"):
    """A flat bar bent along points."""
    P = np.asarray(pts, float)
    d = np.gradient(P, axis=0)
    y = np.array([0, 1.0, 0])
    up = [np.cross(q / np.linalg.norm(q), y) for q in d]
    b.add(bar(name, mat, P, [(-thick / 2, -wide / 2), (thick / 2, -wide / 2), (thick / 2, wide / 2), (-thick / 2, wide / 2)], up=up, node=node))
