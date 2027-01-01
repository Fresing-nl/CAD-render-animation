"""What vehicles and machines carry (task 0891h; no Blender): pallets, bags, coils, pipes, bales, containers … ``make(id, v)`` draws one.

Shared by the machines' tools (``machine_tools/``) and by whatever else puts a load on something (0884k's trailers). A load stands with its lower rear
edge at x = 0, its middle at y = 0, on z = 0; metres and tonnes. ``Good.pocket`` = how high over its own floor the ceiling of its fork pockets is
(0 = it has none and lies on the blades), ``Good.spread`` = between the middles of the forks that fit it.

``fit(lo, hi, V, T)`` answers the same for the user's own part: which way round it goes on, how far apart the forks, how long, and where it stands.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np

from .chassis._kit import Bench
from .kit import FRONT, SIDE, bar, plate, rbox, revolve, tube


@dataclass(frozen=True)
class Good:
    id: str
    label: str
    size: tuple                         # long (away from the machine), wide, high
    mass: float                         # tonnes
    draw: Callable = None               # draw(b): into a ``Bench``
    spread: float = .56
    pocket: float = 0.0
    often: float = 1.0


# --------------------------------------------------------------------------------------------- drawn
def pallet(b: Bench, L: float, W: float, z: float = 0.0) -> float:
    """A wooden pallet, entered along x -> the height of its deck. 144 mm: boards of 22, blocks of 78."""
    v, m = b.v, "wood"
    if not v.near:
        b.add(*(rbox("PALLET", m, (L, .12, .10), (L / 2, y, z + .05), 0, 0) for y in (-W / 2 + .06, 0, W / 2 - .06)), rbox("PALLET", m, (L, W, .044), (L / 2, 0, z + .122), 0, 0))
        return z + .144
    r, seg = (.003, 1) if v.close else (0, 0)
    ys = (-W / 2 + .06, 0.0, W / 2 - .06)
    for y in ys:
        b.add(rbox("PALLET", m, (L, .10, .022), (L / 2, y, z + .011), r, seg), *(rbox("PALLET BLOCK", m, (.145, .10 if y else .145, .078), (x, y, z + .061), r, seg) for x in (.0725, L / 2, L - .0725)))
    b.add(*(rbox("PALLET", m, (.145, W, .022), (x, 0, z + .111), r, seg) for x in (.0725, L / 2, L - .0725)))
    n = 5 if W < .9 else 7
    w = (W - (n - 1) * .035) / n
    b.add(*(rbox("PALLET", m, (L, w, .022), (L / 2, -W / 2 + w / 2 + k * (w + .035), z + .133), r, seg) for k in range(n)))
    return z + .144


def grid(b: Bench, name, mat, x0, L, W, z0, H, n, gap=.004, r=.006, chamfer=False):
    """A stack of equal boxes n = (along, across, up); plain far off."""
    if not b.v.near:
        b.add(rbox(name, mat, (L, W, H), (x0 + L / 2, 0, z0 + H / 2), 0, 0))
        return
    a, c, h = L / n[0], W / n[1], H / n[2]
    size = (a - gap, c - gap, h - gap * .5)
    if chamfer and b.v.close:
        # Straight arrises on fired bricks. One 24-vertex solid for the
        # whole stack, with the same gaps and edge setback as the round box.
        from itertools import product
        from manifold3d import Manifold
        from .kit import solid
        corners = np.array(list(product((-1, 1), repeat=3)))
        points = np.vstack([corners * (np.asarray(size)/2 - r + axis*r) for axis in np.eye(3)])
        piece = solid(name, mat, Manifold.hull_points(points))
    else:
        piece = rbox(name, mat, size, r=r if b.v.close else 0, seg=1 if b.v.close else 0)
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                if 0 < i < n[0] - 1 and 0 < j < n[1] - 1 and k < n[2] - 1:       # nobody sees those
                    continue
                b.add(piece.moved(t=(x0 + (i + .5) * a, -W / 2 + (j + .5) * c, z0 + (k + .5) * h)))


def strap(b: Bench, x, W, z0, z1, mat="black", wide=.016):
    """A strap round a stack, across."""
    if b.v.near:
        t = .002
        b.add(bar("STRAP", mat, [(x, -W / 2 - t, z0), (x, -W / 2 - t, z1 + t), (x, W / 2 + t, z1 + t), (x, W / 2 + t, z0)], [(-t, -wide / 2), (t, -wide / 2), (t, wide / 2), (-t, wide / 2)], [(0, -1, .01), (0, -1, 1), (0, 1, 1), (0, 1, .01)]))


def cartons(b):
    z = pallet(b, 1.2, .8)
    grid(b, "CARTON", "carton", .0, 1.2, .8, z, 1.05, (3, 2, 4))
    if b.v.near:
        for y in (-.2, .2):
            b.add(*(rbox("CARTON TAPE", "tape", (.39, .05, .002), (.2 + .4 * k, y, z + 1.05), 0, 0) for k in range(3)))
    b.boxes = [((1.2, .8, 1.19), (.6, 0, .597))]


def bags(b, compact=False):
    z = pallet(b, 1.2, .8)
    n = 7
    if not b.v.near:
        b.add(rbox("BAG", "bag", (1.16, .78, n * .105), (.6, 0, z + n * .0525), .05, 1))
    else:
        for k in range(n):
            zc = z + .055 + k * .105
            if k % 2:
                at = [(.2 + .4 * i, q * .20, (.40, .40)) for i in range(3) for q in (1, -1)]
            else:
                at = [(.30 + .60 * i, q * .265, (.60, .27)) for i in range(2) for q in (1, 0, -1)]
            b.add(*(rbox("BAG", "bag" if (k + i) % 5 else "paper", (w[0] - .01, w[1] - .01, .115), (x, y, zc), .05, 1 if compact else b.v.pick(2, 2, 1)) for i, (x, y, w) in enumerate(at)))
    b.boxes = [((1.2, .8, .88), (.6, 0, .44))]


def bricks(b, compact=False):
    z = pallet(b, 1.0, 1.2)
    grid(b, "BRICK", "brick", .0, 1.0, 1.18, z, .96, (4, 6, 8), .006, .003, chamfer=compact)
    for x in (.25, .75):
        strap(b, x, 1.18, z, z + .96)
    b.boxes = [((1.0, 1.2, 1.1), (.5, 0, .55))]


def blocks(b):
    z = pallet(b, 1.0, 1.2)
    grid(b, "CONCRETE BLOCK", "concrete", .0, 1.0, 1.2, z, 1.0, (2, 3, 5), .006, .004)
    for x in (.25, .75):
        strap(b, x, 1.2, z, z + 1.0)
    b.boxes = [((1.0, 1.2, 1.14), (.5, 0, .57))]


def one_drum(b, x, y, z, mat="mark_green", lying=False, r=.29, h=.88):
    """A 200 l steel drum with its two rings and lid."""
    p = [(0, 0), (r * .96, 0), (r * 1.02, .008), (r * 1.02, .02), (r * .975, .03), (r * .975, h * .32), (r * 1.02, h * .34), (r * .975, h * .36), (r * .975, h * .64), (r * 1.02, h * .66), (r * .975, h * .68), (r * .975, h - .03), (r * 1.02, h - .02), (r * 1.02, h - .008), (r * .96, h), (r * .94, h - .015), (0, h - .015)]
    p = p if b.v.near else [(0, 0), (r, 0), (r, h), (0, h)]
    b.add(revolve("DRUM", mat, p, b.v.pick(40, 20, 8), "z", 40).moved(t=(x, y, z)))
    if b.v.near:
        b.add(revolve("DRUM PLUG", "steel", [(0, 0), (.035, 0), (.035, .014), (0, .014)], 12, "z").moved(t=(x + r * .62, y, z + h - .016)))


def drums(b):
    z = pallet(b, 1.2, 1.2)
    for i, x in enumerate((.30, .90)):
        for j, y in enumerate((-.30, .30)):
            one_drum(b, x, y, z, ("mark_green", "mark_green", "red_hose", "mark_green")[2 * i + j])
    b.boxes = [((1.2, 1.2, 1.0), (.6, 0, .5))]


def crate(b, L=1.4, W=1.2, H=1.1):
    v, t = b.v, .022
    b.add(*(rbox("CRATE SKID", "wood", (L, .10, .10), (L / 2, y, .05), .003, 1) for y in (-W / 2 + .08, 0, W / 2 - .08)))
    b.add(rbox("CRATE", "carton", (L - 2 * t, W - 2 * t, H - .10 - t), (L / 2, 0, (H + .10 - t) / 2), .002, 1))
    if v.near:
        for q in (1, -1):
            for x in (.045, L / 2, L - .045):
                b.add(rbox("CRATE BATTEN", "wood", (.09, t, H - .10), (x, q * (W / 2 - t / 2), (H + .10) / 2), .002, 1))
            for z in (.145, H - .045):
                b.add(rbox("CRATE BATTEN", "wood", (L, t, .09), (L / 2, q * (W / 2 - t / 2 + .001), z), .002, 1), rbox("CRATE BATTEN", "wood", (t, W, .09), (L / 2 + q * (L / 2 - t / 2 + .001), 0, z), .002, 1))
            for y in (-W / 2 + .045, W / 2 - .045):
                b.add(rbox("CRATE BATTEN", "wood", (t, .086, H - .102), (L / 2 + q * (L / 2 - t / 2 - .001), y * .996, (H + .10) / 2), .002, 1))
        b.add(*(rbox("CRATE LID", "wood", (L, .09, t), (L / 2, y, H - t / 2), .002, 1) for y in (-W / 2 + .045, 0, W / 2 - .045)))
    b.boxes = [((L, W, H), (L / 2, 0, H / 2))]


def big_bag(b, L=.95, W=.95, H=1.05, loops=True):
    def belly(V):
        z = V[:, 2] / H + .5
        k = 1 + .10 * np.sin(np.clip(z, 0, 1) * math.pi) - .05
        V = V.copy()
        V[:, 0] *= k
        V[:, 1] *= k
        V[:, 2] += .05 * H * (np.clip(z, 0, 1) > .9) * np.cos(V[:, 0] / L * 3) * np.cos(V[:, 1] / W * 3)
        return V
    v = b.v
    if v.near:
        n = v.pick(9, 5, 1)
        from .kit import box_cage, part, tris
        g = np.linspace(-1, 1, 2 * n)
        V, F, _ = box_cage(2 * n, 2 * n, 2 * n, lambda i, j, k: (g[i] * L / 2, g[j] * W / 2, g[k] * H / 2))
        c = np.clip(V, -np.array([L, W, H]) / 2 + .09, np.array([L, W, H]) / 2 - .09)
        d = V - c
        m = np.linalg.norm(d, axis=1, keepdims=True)
        V = np.where(m > 1e-9, c + d / np.maximum(m, 1e-9) * np.minimum(m, .09), V)
        b.add(part("BIG BAG", "bag", belly(V) + [L / 2, 0, H / 2], tris(F), 60))
    else:
        b.add(rbox("BIG BAG", "bag", (L, W, H), (L / 2, 0, H / 2), .06, 1))
    if v.near and loops:
        for x in (.10, L - .10):
            for y in (-W / 2 + .06, W / 2 - .06):
                q, s = 1 if y > 0 else -1, 1 if x > L / 2 else -1
                P = [(x, y, H - .30), (x, y, H - .02), (x - s * .06, y - q * .06, H + .17), (x - s * .10, y - q * .10, H + .19), (x - s * .10, y - q * .03, H + .05), (x - s * .10, y - q * .02, H - .05)]
                b.add(tube("BAG LOOP", "bag", P, .022, v.pick(8, 5, 3), flat=.25, spline=v.pick(4, 2, 0)))
    b.boxes = [((L, W, H), (L / 2, 0, H / 2))]


def ibc(b):
    v = b.v
    z = pallet(b, 1.2, 1.0)
    b.add(rbox("LIQUID TANK", "plate_white", (1.13, .93, .96), (.6, 0, z + .49), .07, v.pick(4, 2, 1)), revolve("TANK LID", "red_hose", [(0, 0), (.09, 0), (.09, .035), (0, .035)], v.pick(24, 12, 6), "z").moved(t=(.6, 0, z + .965)))
    if v.near:
        n, m = v.pick((6, 5), (4, 4), (0, 0))
        r = .009
        for q in (1, -1):
            for k in range(m + 1):
                zc = z + .03 + k * .94 / m
                b.add(tube("CAGE", "galv", [(.01, q * .49, zc), (1.19, q * .49, zc)], r, v.pick(8, 5, 3)), tube("CAGE", "galv", [(.6 + q * .59, -.49, zc), (.6 + q * .59, .49, zc)], r, v.pick(8, 5, 3)))
            for x in np.linspace(.02, 1.18, n + 1):
                b.add(tube("CAGE", "galv", [(x, q * .49, z), (x, q * .49, z + .98)], r, v.pick(8, 5, 3)))
            for y in np.linspace(-.47, .47, n):
                b.add(tube("CAGE", "galv", [(.6 + q * .59, y, z), (.6 + q * .59, y, z + .98)], r, v.pick(8, 5, 3)))
    b.boxes = [((1.2, 1.0, 1.14), (.6, 0, .57))]


def reel(b, R=.75, W=.95, core=.35):
    """A wooden cable drum, its axle across, full of cable."""
    v = b.v
    n = v.pick(48, 28, 10)
    for q in (1, -1):
        b.add(revolve("REEL SIDE", "wood", [(.05, 0), (R, 0), (R, .05), (.05, .05)], n, "y", closed=True).moved(t=(R, q * (W / 2 - .025) - .025, R)))
    full, w = R * .86, W - .11
    if v.near:
        k = v.pick(16, 9, 0)
        p, d = [(core, -w / 2)], w / k
        for i in range(k):
            p += [(full - d * .28, -w / 2 + i * d + .001), (full, -w / 2 + (i + .3) * d), (full, -w / 2 + (i + .7) * d), (full - d * .28, -w / 2 + (i + 1) * d - .001)]
        p.append((core, w / 2))
        b.add(revolve("CABLE", "black", p, n, "y", 35, closed=True).moved(t=(R, 0, R)))
        for q in (1, -1):
            for a in np.radians(np.arange(0, 360, 60)):
                b.add(revolve("REEL BOLT", "steel", [(0, 0), (.018, 0), (.018, .012), (0, .012)], 6, "y").moved(t=(R + core * .8 * math.cos(a), q * W / 2 - (.012 if q < 0 else 0), R + core * .8 * math.sin(a))))
    else:
        b.add(revolve("CABLE", "black", [(0, -w / 2), (full, -w / 2), (full, w / 2), (0, w / 2)], n, "y").moved(t=(R, 0, R)))
    b.boxes = [((2 * R, W, 2 * R), (R, 0, R))]


def coil(b, R=.62, hole=.255, L=1.1):
    """A steel coil, its hole along x."""
    v = b.v
    n = v.pick(64, 36, 12)
    if v.near:
        k = v.pick(12, 5, 1)
        r = np.linspace(hole, R, k + 1)
        front = [(q, .004 * (i % 2)) for i, q in enumerate(r)]
        back = [(q, L - .004 * (i % 2)) for i, q in enumerate(r)][::-1]
        b.add(revolve("STEEL COIL", "steel", [*front, *back], n, "x", 25, closed=True).moved(t=(0, 0, R)))
        for a in np.radians((30, 150, 270)):
            y, z = math.cos(a), math.sin(a)
            P = [(-.003, hole * y, R + hole * z), (-.003, R * y, R + R * z), (L + .003, R * y, R + R * z), (L + .003, hole * y, R + hole * z)]
            b.add(bar("COIL BAND", "black", [(p[0], p[1] * 1.004, R + (p[2] - R) * 1.004) for p in P], [(-.002, -.016), (.002, -.016), (.002, .016), (-.002, .016)], [(-1, 0, 0), (-1, y, z), (1, y, z), (1, 0, 0)]))
    else:
        b.add(revolve("STEEL COIL", "steel", [(hole, 0), (R, 0), (R, L), (hole, L)], n, "x", closed=True).moved(t=(0, 0, R)))
    b.boxes = [((L, 2 * R, 2 * R), (L / 2, 0, R))]


def paper_roll(b, R=.60, H=1.40):
    v = b.v
    n = v.pick(64, 36, 12)
    b.add(revolve("PAPER ROLL", "paper", [(.05, 0), (R - .008, 0), (R, .008), (R, H - .008), (R - .008, H), (.05, H)], n, "z", 30, closed=True).moved(t=(R, 0, 0)))
    if v.near:
        b.add(revolve("PAPER CORE", "carton", [(.038, .01), (.049, .01), (.049, H - .01), (.038, H - .01)], 24, "z", closed=True).moved(t=(R, 0, 0)))
    b.boxes = [((2 * R, 2 * R, H), (R, 0, H / 2))]


def bale_round(b, R=.65, W=1.2):
    v = b.v
    n = v.pick(48, 26, 10)
    p = [(0, -W / 2), (R - .05, -W / 2), (R, -W / 2 + .05), (R, W / 2 - .05), (R - .05, W / 2), (0, W / 2)]
    if v.near:
        k = v.pick(18, 9, 1)
        side = [(R - (.012 if i % 2 else 0), -W / 2 + .05 + i * (W - .10) / k) for i in range(k + 1)]
        p = [(0, -W / 2 + .01), (R * .5, -W / 2), (R - .05, -W / 2), *side, (R - .05, W / 2), (R * .5, W / 2), (0, W / 2 - .01)]
    b.add(revolve("BALE", "straw", p, n, "y", 50).moved(t=(R, 0, R)))
    b.boxes = [((1.8 * R, W, 1.8 * R), (R, 0, R))]


def bale_square(b, L=1.2, W=1.2, H=.9):
    v = b.v
    b.add(rbox("BALE", "straw", (L, W, H), (L / 2, 0, H / 2), .05, v.pick(3, 2, 1)))
    if v.near:
        for y in np.linspace(-W / 2 + .15, W / 2 - .15, 5):
            t = .004
            P = [(-t, y, -t), (L + t, y, -t), (L + t, y, H + t), (-t, y, H + t)]
            b.add(*(tube("BALE STRING", "red_hose", [P[i], P[(i + 1) % 4]], .004, v.pick(6, 4, 3)) for i in range(4)))
    b.boxes = [((L, W, H), (L / 2, 0, H / 2))]


def bundle(b, name, mat, r, wall, long, rows, ends="dark", bark=False):
    """Round bars lying across, stacked like honeycomb: ``rows`` = how many in each layer from below."""
    v = b.v
    n = v.pick(28, 14, 6) if r > .04 else v.pick(12, 7, 4)
    W = max(rows) * 2 * r
    for k, m in enumerate(rows):
        for i in range(m):
            x, z = W / 2 + (i - (m - 1) / 2) * 2 * r, r + k * r * math.sqrt(3)
            sh = (.02 * ((i * 7 + k * 3) % 5 - 2)) if v.near else 0
            if wall and v.near:
                p = revolve(name, mat, [(r - wall, -long / 2), (r, -long / 2), (r, long / 2), (r - wall, long / 2)], n, "y", closed=True)
            else:
                e = r * (1 if not bark else .93 + .02 * ((i + k) % 4))
                p = revolve(name, mat, [(0, -long / 2), (e, -long / 2), (r * (1 if not bark else .99), 0), (e, long / 2), (0, long / 2)], n, "y", 40)
                if bark and v.near:
                    b.add(*(revolve("LOG END", "headliner", [(0, 0), (e * .93, 0), (e * .93, .003), (0, .003)], n, "y").moved(t=(x, sh + (long / 2 if q > 0 else -long / 2 - .003), z)) for q in (1, -1)))
            b.add(p.moved(t=(x, sh, z)))
    H = 2 * r + (len(rows) - 1) * r * math.sqrt(3)
    b.boxes = [((W, long, H), (W / 2, 0, H / 2))]
    return W, H


def pipes(b):
    bundle(b, "PIPE", "steel", .11, .008, 5.8, (4, 3, 2))


def logs(b):
    bundle(b, "LOG", "bark", .15, 0, 4.0, (4, 3, 2), bark=True)


def bars_(b):
    W, H = bundle(b, "STEEL BAR", "castiron", .025, 0, 6.0, (9, 8, 7, 6))
    if b.v.near:
        for y in (-2.2, -.8, .8, 2.2):
            b.add(tube("WIRE TIE", "steel", [(.0, y, -.003), (W, y, -.003), (W * .86, y, H + .004), (W * .14, y, H + .004), (0, y, -.003)], .004, 4))


def timber(b, L=1.1, long=4.0):
    v = b.v
    b.add(*(rbox("BEARER", "wood", (L, .08, .08), (L / 2, y, .04), .003, 1) for y in (-1.2, 1.2)))
    n, m = v.pick((8, 9), (8, 9), (1, 1))
    a, h = L / n, .72 / m
    if not v.near:
        b.add(rbox("TIMBER", "wood", (L, long, .72), (L / 2, 0, .44), 0, 0))
    else:
        for i in range(n):
            for k in range(m):
                if 0 < i < n - 1 and 0 < k < m - 1:                   # (the inner ones: only their ends)
                    for q in (1, -1):
                        b.add(rbox("TIMBER", "wood", (a - .006, .30, h - .004), ((i + .5) * a, q * (long / 2 - .15 - .01 * ((i * 3 + k) % 4)), .08 + (k + .5) * h), 0, 0))
                else:
                    b.add(rbox("TIMBER", "wood", (a - .006, long - .02 * ((i * 3 + k) % 4), h - .004), ((i + .5) * a, 0, .08 + (k + .5) * h), .002 if v.close else 0, 1 if v.close else 0))
        t = .002
        for y in (-1.2, 0, 1.2):
            z0, z1 = .08, .80
            b.add(bar("STRAP", "black", [(-t, y, z0), (-t, y, z1 + t), (L + t, y, z1 + t), (L + t, y, z0)], [(-t, -.012), (t, -.012), (t, .012), (-t, .012)], [(-1, 0, .01), (-1, 0, 1), (1, 0, 1), (1, 0, .01)]))
    b.boxes = [((L, long, .8), (L / 2, 0, .4))]


def drum(b):
    one_drum(b, .29, 0, 0, "mark_green")
    b.boxes = [((.5, .5, .88), (.29, 0, .44))]


def container(long, high=2.591, deep=2.438):
    """A box container across the machine: corrugated walls, corner castings, doors at the right end."""
    def draw(b):
        v = b.v
        W, L, H = long, deep, high
        t = .045
        n = v.pick(1, 1, 0)
        if n:
            def wave(x0, x1, step=.278):
                k = max(2, round((x1 - x0) / step))
                s, out = (x1 - x0) / k, []
                for i in range(k):
                    a = x0 + i * s
                    out += [(a, 0), (a + s * .26, 0), (a + s * .50, 1), (a + s * .76, 1)]
                return [*out, (x1, 0)]
            d = .036
            for q in (1, -1):
                P = wave(-W / 2 + .06, W / 2 - .06)
                face = 0.0 if q < 0 else L
                out_ = -1 if q < 0 else 1
                o = [(y, face - out_ * (.012 + d * a)) for y, a in P]
                o2 = [(y, x - out_ * .003) for y, x in o][::-1]
                from .kit import TOP
                b.add(plate("CONTAINER WALL", "container", [(x, y) for y, x in (*o, *o2)], TOP, .14, H - .08, 0))
            P = wave(.06, L - .06)
            o = [(x, W / 2 - .012 - d * a) for x, a in P]
            b.add(plate("CONTAINER WALL", "container", [*o, *[(x, y - .003) for x, y in o][::-1]], TOP, .14, H - .08, 0))
            b.add(rbox("CONTAINER ROOF", "container", (L - .06, W - .06, .03), (L / 2, 0, H - .045), 0, 0), rbox("CONTAINER FLOOR", "chassis", (L - .06, W - .06, .06), (L / 2, 0, .14), 0, 0))
            y = -W / 2 + .03
            for q in (1, -1):                                         # the doors with their bars
                b.add(rbox("CONTAINER GATE", "container", (L / 2 - .09, .04, H - .30), (L / 2 + q * (L / 4 - .015), y, H / 2 + .02), .006, 1))
                for e in (.12, .38):
                    b.add(tube("LOCK BAR", "galv", [(L / 2 + q * L / 2 * e * 1.9, y - .045, .16), (L / 2 + q * L / 2 * e * 1.9, y - .045, H - .14)], .016, v.pick(10, 6, 3)), rbox("LOCK HANDLE", "galv", (.24, .02, .03), (L / 2 + q * L / 2 * e * 1.9 + .08, y - .07, 1.05), .004, 1))
        else:
            b.add(rbox("CONTAINER WALL", "container", (L - .02, W - .02, H - .2), (L / 2, 0, H / 2 + .02), 0, 0))
        for x in (t, L - t):
            b.add(*(rbox("CONTAINER POST", "container", (.09, .09, H - .24), (x, q * (W / 2 - .05), H / 2), .004, 1) for q in (1, -1)), rbox("CONTAINER BEAM", "container", (.06, W - .2, .15), (x + (.015 if x < 1 else -.015), 0, .085), .004, 1), rbox("CONTAINER BEAM", "container", (.06, W - .2, .07), (x + (.015 if x < 1 else -.015), 0, H - .045), .004, 1))
            for q in (1, -1):
                for z in (.059, H - .059):
                    b.add(rbox("CORNER CASTING", "container", (.162, .178, .118), (.081 if x < 1 else L - .081, q * (W / 2 - .089), z), .008, 1))
                    if v.near:
                        b.add(rbox("CASTING HOLE", "dark", (.006, .08, .06), (-.001 if x < 1 else L + .001, q * (W / 2 - .089), z), .002, 1))
        if W > 13:                                                    # it is lifted where a 40 ft one is
            for x in (t, L - t):
                b.add(*(rbox("CONTAINER POST", "container", (.10, .10, H - .12), (x, q * 11.985 / 2, H / 2), .004, 1) for q in (1, -1)), *(rbox("CORNER CASTING", "container", (.162, .178, .118), (.081 if x < 1 else L - .081, q * 11.985 / 2, H - .059), .008, 1) for q in (1, -1)))
        for q in (1, -1):
            b.add(rbox("CONTAINER BEAM", "container", (L - .3, .06, .12), (L / 2, q * (W / 2 - .035), .08), .004, 1), rbox("CONTAINER BEAM", "container", (L - .3, .06, .07), (L / 2, q * (W / 2 - .035), H - .045), .004, 1))
        b.boxes = [((L, W, H), (L / 2, 0, H / 2))]
    return draw


GOODS = {g.id: g for g in (
    Good("pallet", "An empty pallet", (1.2, .8, .144), .025, lambda b: pallet(b, 1.2, .8), .372, .100, 1),
    Good("cartons", "Boxes on a pallet", (1.2, .8, 1.194), .35, cartons, .372, .100, 4),
    Good("bags", "Bags of cement on a pallet", (1.2, .8, .90), 1.0, bags, .372, .100, 2),
    Good("bricks", "Bricks on a pallet", (1.0, 1.2, 1.104), 1.4, bricks, .55, .100, 2),
    Good("blocks", "Concrete blocks on a pallet", (1.0, 1.2, 1.144), 1.6, blocks, .55, .100, 1),
    Good("drums", "Four drums on a pallet", (1.2, 1.2, 1.024), .9, drums, .55, .100, 1),
    Good("ibc", "A liquid tank of 1,000 l", (1.2, 1.0, 1.145), 1.1, ibc, .47, .100, 2),
    Good("crate", "A wooden crate", (1.4, 1.2, 1.1), .8, crate, .56, .100, 2),
    Good("reel", "A cable drum", (1.5, .95, 1.5), 1.3, reel, .56, 0.0, 1),
    Good("timber", "A pack of timber", (1.1, 4.0, .8), 1.5, timber, 1.10, .080, 1),
    Good("pipes", "Steel pipes", (.88, 5.92, .60), 1.6, pipes, 1.10, 0.0, 1),
    Good("beams", "Reinforcing steel", (.45, 6.0, .18), 1.0, bars_, 1.10, 0.0, 1),
    Good("logs", "Logs", (1.2, 4.1, .82), 1.5, logs, 1.10, 0.0, 1),
    Good("big_bag", "A big bag", (.95, .95, 1.05), 1.0, big_bag, .56, 0.0, 2),
    Good("coil", "A steel coil", (1.1, 1.24, 1.24), 2.2, coil, .56, 0.0, 2),
    Good("paper_roll", "A paper roll", (1.2, 1.2, 1.4), 1.2, paper_roll, .56, 0.0, 3),
    Good("drum", "A drum", (.58, .58, .88), .2, drum, .3, 0.0, 3),
    Good("bale_round", "A round bale", (1.3, 1.2, 1.3), .35, bale_round, .56, 0.0, 2),
    Good("bale_square", "A square bale", (1.2, 1.2, .9), .4, bale_square, .56, 0.0, 2),
    Good("c20", "An empty 20 ft container", (2.438, 6.058, 2.591), 2.3, container(6.058), .9, 0.0, 3),
    Good("c45", "An empty 45 ft container", (2.438, 13.716, 2.896), 4.7, container(13.716, 2.896), .9, 0.0, 1),
    Good("c40", "An empty 40 ft container", (2.438, 12.192, 2.591), 3.8, container(12.192), .9, 0.0, 2),
)}


def make(i: str, v, *, compact=False):
    """The load ``i`` as a model at ``v``'s level."""
    b = Bench(v)
    draw = GOODS[i].draw
    if compact and draw in (bricks, bags):
        draw(b, compact=True)
    else:
        draw(b)
    return b.done()


# --------------------------------------------------------------------------------------------- the user's own part
@dataclass(frozen=True)
class Fit:
    """How a part goes on two forks. ``quarter`` = it is turned a quarter first (its long side comes to lie across); ``spread`` / ``long`` = the forks;
    ``z`` = its lowest point over the blades' upper side (negative: the blades go into its pockets)."""
    quarter: bool
    spread: float
    long: float
    z: float
    pockets: bool
    size: tuple


def free_way(V: np.ndarray, T: np.ndarray, ys: np.ndarray, zs: np.ndarray) -> np.ndarray:
    """(len(ys), len(zs)): does a line along x at (y, z) pass by all these triangles?"""
    A, B, C = (V[T[:, k]][:, 1:] for k in range(3))
    keep = (np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1]) <= zs.max()) & (np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1]) >= zs.min())
    A, B, C = A[keep], B[keep], C[keep]
    free = np.ones((len(ys), len(zs)), bool)
    for j, z in enumerate(zs):
        k = (np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1]) <= z) & (np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1]) >= z)
        a, b, c = A[k], B[k], C[k]
        for part in range(0, len(a), 20000):
            p, q, r = a[part:part + 20000], b[part:part + 20000], c[part:part + 20000]
            Y = ys[:, None]

            def side(m, n):
                return (n[:, 0] - m[:, 0]) * (z - m[:, 1]) - (n[:, 1] - m[:, 1]) * (Y - m[:, 0])
            s1, s2, s3 = side(p, q), side(q, r), side(r, p)
            flat = np.abs((q[:, 0] - p[:, 0]) * (r[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (r[:, 0] - p[:, 0])) < 1e-12
            hit = (((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))) & ~flat
            free[:, j] &= ~hit.any(1)
    return free


def pockets(V, T, lo, hi, wide: float, thick: float, spread: tuple):
    """Two openings under a part that forks go into along x: (between their middles, the ceiling over its floor), None = it has none."""
    ys, zs = np.arange(.02, (hi[1] - lo[1]) / 2, .02), np.arange(.012, .30, .012)
    if len(ys) < 3 or hi[2] - lo[2] < .08:
        return None
    mid = (lo[1] + hi[1]) / 2
    ok = free_way(V, T, np.concatenate([mid + ys, mid - ys]), lo[2] + zs)
    ok = ok[:len(ys)] & ok[len(ys):]                                  # the same on both sides
    need, best = max(1, math.ceil(wide / .02)), None
    for i in range(len(ys) - need + 1):
        band = ok[i:i + need].all(0)
        for j in range(len(zs)):
            if not band[j] or j and band[j - 1]:
                continue
            k = j
            while k + 1 < len(zs) and band[k + 1]:
                k += 1
            if k + 1 < len(zs) and (k - j + 1) * .012 >= thick:       # a ceiling over it
                s = 2 * (ys[i] + ys[i + need - 1]) / 2
                if spread[0] - 1e-6 <= s <= spread[1] + 1e-6:
                    far = abs(s - .5 * (hi[1] - lo[1]))
                    if best is None or far < best[0] - 1e-9:
                        best = (far, s, float(zs[k + 1]) - .012)
    if best is None:
        return None
    far, s, z = best                                                  # the ceiling to the millimetre
    y = np.array([mid + s / 2, mid - s / 2])
    fine = np.arange(z, z + .014, .001)
    row = free_way(V, T, y, lo[2] + fine).all(0)
    top = fine[np.argmin(row)] if not row.all() else z
    return round(float(s), 3), round(float(top), 3)


def fit(lo, hi, V=None, T=None, wide: float = .12, thick: float = .045, spread: tuple = (.24, 2.0), longest: float = 2.4) -> Fit:
    """How a part (its box ``lo`` … ``hi`` in metres, z up; its mesh, to find pockets) goes on the forks: its long side lies across them unless it
    has pockets only the other way; half its width between them; the blades reach at least two thirds under it."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    size = hi - lo
    if (size[:2] <= 1e-4).any():
        raise ValueError("This part is too thin to stand on forks")
    first = bool(size[0] > size[1] + 1e-6)                            # its long side runs along the forks now: turn it
    ways = []
    for quarter in (first, not first):
        P, a, b = V, lo, hi
        if quarter:                                                   # x -> y, y -> -x
            a, b = np.array([-hi[1], lo[0], lo[2]]), np.array([-lo[1], hi[0], hi[2]])
            P = None if V is None else np.stack([-V[:, 1], V[:, 0], V[:, 2]], 1)
        s = b - a
        got = pockets(P, T, a, b, wide, thick, spread) if P is not None and len(P) else None
        ways.append((quarter, s, got))
    quarter, s, got = next((w for w in ways if w[2]), ways[0])
    between = got[0] if got else min(spread[1], max(spread[0], .5 * s[1]))
    if not got and s[1] < between:
        between = max(min(s[1] - .04, spread[1]), spread[0])
    long = min(longest, max(.8, math.ceil(max(s[0] * .67, min(s[0], 1.2)) / .05 - 1e-6) * .05))
    return Fit(quarter, round(float(between), 3), round(float(long), 2), -got[1] if got else 0.0, got is not None, tuple(round(float(q), 4) for q in s))
