"""Shared by the open and bulk bodies and their loads (task 0884f, no Blender): materials, loose heaps, round piles, lying vessels, boards that fold down,
boxes with doors that open. Places as in ``trailer_chassis/_kit.Bench``: d behind the module's zero, y to the left, z up."""
from __future__ import annotations

import math

import numpy as np

from .. import looks
from ..kit import Part, vertex_normals
from ..trailer_chassis._kit import Door, loft, opened, revolve  # noqa: F401  (loft: the bodies take it from here)


def mat(name: str, plain: str) -> str:
    """A material of what lies on open bodies (0883h); without it the nearest plain one."""
    return name if name in looks.PLAIN else plain


BARK, LOG_END, RUST, CONCRETE, STRAP = mat("bark", "plywood"), mat("log_end", "carton"), mat("rust", "castiron"), mat("concrete", "trim"), mat("strap", "yellow_hose")
HEAPS = {"sand": mat("sand", "carton"), "gravel": mat("gravel", "trim"), "asphalt": mat("asphalt", "dark"), "soil": mat("soil", "plywood")}
FILLED = (("none", "Empty", 3), ("gravel", "Gravel", 2), ("sand", "Sand", 2), ("soil", "Soil", 1), ("asphalt", "Hot asphalt", .5))


def draw(*key) -> np.random.Generator:
    return np.random.default_rng([int(abs(k)) for k in key])


def heap(s, d0, d1, half, edge, top, stuff, node="body", peaks=2, lumps=.045):
    """Loose material in a body: ``edge`` high along the walls, ``top`` in the middle; ``half`` = half its width."""
    close = s.v.close
    nd, ny = (max(12, round((d1 - d0) / .11)), 25) if close else (max(8, round((d1 - d0) / .22)), 13) if s.near else (2 * peaks + 1, 5)
    g = draw(7, 100 * (d1 - d0), peaks)
    U, W = np.meshgrid(np.linspace(0, 1, nd), np.linspace(-1, 1, ny), indexing="ij")
    hill = .35 + .65 * np.abs(np.sin(np.pi * U * peaks)) ** .8
    Z = edge + (top - edge) * hill * (1 - np.abs(W) ** 1.8) * np.clip(np.minimum(U, 1 - U) * 9, 0, 1) ** .5
    for size, much in ((.9, .7), (.35, .5), (.15, .3)) if s.near else ():
        a, b = max(3, int((d1 - d0) / size)), max(3, int(2 * half / size))
        R = g.random((a + 1, b + 1)) - .5
        ia, ib = U * a * .999, (W + 1) / 2 * b * .999
        i, j = ia.astype(int), ib.astype(int)
        fa, fb = ia - i, ib - j
        fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
        Z += lumps * much * ((R[i, j] * (1 - fa) + R[i + 1, j] * fa) * (1 - fb) + (R[i, j + 1] * (1 - fa) + R[i + 1, j + 1] * fa) * fb) * (1 - np.abs(W) ** 8)
    P = np.stack([s.x(d0 + (d1 - d0) * U), half * W, Z], 2).reshape(-1, 3)
    s.add(sheet("HEAP", HEAPS[stuff], P, nd, ny, node, up=True))


def sheet(name, material, P, n, m, node="body", up=None):
    """A grid of points (n rows of m) as one surface; ``up``: its face looks up."""
    a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    T = np.concatenate([np.stack([a, a + m, a + m + 1], 1), np.stack([a, a + m + 1, a + 1], 1)])
    if up and np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])[2] < 0:
        T = T[:, ::-1]
    return Part(name, material, P, T, vertex_normals(P, T), node)


def packed(half, high, r, seed=0) -> list:
    """Round things lying in a box ``2 half`` wide, up to ``high``: rows that rest in the gaps of the row below. -> [(y, z, r)]"""
    g, out = draw(11, seed, 1000 * r), []
    n = max(1, int(2 * half / (2 * r)))
    step, z, k = 2 * half / n, r, 0
    rise = math.sqrt(max(.2 * r * r, 4 * r * r - step * step / 4))
    while z + r <= high + 1e-6:
        for j in range(n - k % 2):
            q = r * (.88 + .12 * g.random())
            out.append((-half + step * (j + .5 + (k % 2) * .5), z, q))
        z, k = z + rise, k + 1
    return out


# --------------------------------------------------------------------------------------------- lying vessels
def shell(s, name, material, d0, d1, zc, r, n, dish=.22, node="body"):
    """A lying cylinder with dished ends (``dish`` = how far they stand out, as a share of r)."""
    k = (0, .25, .5, .72, .88, .97, 1.0) if s.near else (0, .7, 1.0)
    ends = [(r * q, r * dish * math.sqrt(max(0, 1 - q * q))) for q in k]
    prof = [(rr, e - d0) for rr, e in ends] + [(rr, -d1 - e) for rr, e in reversed(ends)]
    s.add(revolve(name, material, prof, n, "x", 45, node).moved(t=(s.x(0), 0, zc)))


def hoop(s, d, zc, r, wide=.07, thick=.012, material="body", node="body", n=None, name="TANK HOOP"):
    n = n or s.v.pick(56, 40, 14)
    s.add(revolve(name, material, [(r - .01, -wide / 2), (r + thick, -wide / 2), (r + thick, wide / 2), (r - .01, wide / 2)], n, "x", closed=True, node=node).moved(t=(s.x(d), 0, zc)))


def saddle(s, d, zc, r, y=.56, low=-.03, half=.09, material="chassis", name="SADDLE"):
    """A cradle from both beams up to a round shell."""
    top = zc - math.sqrt(max(.01, r * r - (y + .10) ** 2))
    s.side_plate(name, material, [(d - half, low), (d + half, low), (d + half * .6, top + .03), (d - half * .6, top + .03)], (y + .04, y + .07))
    s.box(name + " FOOT", material, (d - half, d + half), (y - .10, y + .12), (low - .035, low + .005), .006, both=True)


def catwalk(s, d0, d1, z, y0, y1, rail=True, node="body", feet=None):
    """A grating along the top with a rail that folds down beside it. ``feet`` = the height they stand on."""
    s.box("CATWALK", "alu", (d0, d1), (y0, y1), (z, z + .025), .003, node=node)
    if s.v.close:
        for d in np.arange(d0 + .10, d1 - .05, .10):
            s.box("CATWALK GRIP", "galv", (d - .012, d + .012), (y0 + .02, y1 - .02), (z + .025, z + .031), 0, 0, node=node)
    for d in np.linspace(d0 + .1, d1 - .1, max(2, round((d1 - d0) / 1.8))):
        if feet is not None:
            s.box("CATWALK FOOT", "alu", (d - .02, d + .02), (y0 + .04, y1 - .04), (feet, z), .002, node=node)
        if rail:
            s.tube("TOP RAIL POST", "alu", [(d, y0 - .02, z + .02), (d + .10, y0 - .06, z + .17)], .015, 6, node=node)
    if rail:
        s.tube("TOP RAIL", "alu", [(d0 + .2, y0 - .06, z + .17), (d1, y0 - .06, z + .17)], .018, 8, node=node)


# --------------------------------------------------------------------------------------------- boards that fold down
def board(s, node, a, b, y, z, high, material, planks=3, on="", hinge=True, far=172.0, thick=.028):
    """One drop board on the left (y > 0) or the right side, from a to b, hinged along its foot at z; it falls outwards."""
    q = 1 if y > 0 else -1
    w = abs(y)
    f = lambda u, v: (min(q * u, q * v), max(q * u, q * v))                                          # noqa: E731
    n = planks if s.near else 1
    for k in range(n):
        s.box("DROP BOARD", material, (a + .006, b - .006), f(w - thick, w - .003), (z + high * k / n + .003, z + high * (k + 1) / n - .003), .005, node=node)
    if s.near:
        s.box("BOARD RIM", "alu" if material == "alu" else "body", (a + .004, b - .004), f(w - thick - .006, w), (z + high - .035, z + high), .008, node=node)
        for d in np.linspace(a + .25, b - .25, max(2, round((b - a) / 1.0))):
            s.box("BOARD HINGE", "galv", (d - .03, d + .03), f(w - .004, w + .010), (z - .05, z + .16), .003, node=node)
        for d in (a + .07, b - .07):
            s.box("BOARD LATCH", "galv", (d - .035, d + .035), f(w - .004, w + .014), (z + high * .55, z + high * .55 + .10), .005, node=node)
            if s.v.close:
                s.tube("LATCH HANDLE", "galv", [(d - .02, q * (w + .018), z + high * .55 + .08), (d + .02, q * (w + .022), z + high * .55 - .06)], .008, 6, node=node)
    s.m.doors[node] = Door((s.x((a + b) / 2), q * (w + .004), z), "x", -q * far, on)


def end_board(s, node, d, w, z, high, material, planks=3, on="", far=-172.0, top=False):
    """The one across the rear at d; ``top`` = it hangs from above."""
    n = planks if s.near else 1
    for k in range(n):
        s.box("DROP BOARD", material, (d - .028, d - .003), (-w / 2, w / 2), (z + high * k / n + .003, z + high * (k + 1) / n - .003), .005, node=node)
    if s.near:
        s.box("BOARD RIM", "alu" if material == "alu" else "body", (d - .034, d), (-w / 2, w / 2), (z + high - .035, z + high), .008, node=node)
        for y in (-w / 2 + .12, 0, w / 2 - .12):
            s.box("BOARD HINGE", "galv", (d - .004, d + .010), (y - .03, y + .03), (z - .04, z + high * .8), .003, node=node)
    s.m.doors[node] = Door((s.x(d + .004), 0.0, z + high + .03 if top else z), "y", far, on)


# --------------------------------------------------------------------------------------------- a leaf of a rear door
def door_leaves(s, d, w, z0, z1, material="body", node=("door_rl", "door_rr"), far=267.0, zone=2, bars=2, thick=.045, lining="grey"):
    """Two leaves with their lock bars, open all the way round to the sides. Their hinge: the rear corner."""
    y1 = w / 2
    f = lambda q, u, v: (min(q * u, q * v), max(q * u, q * v))                                       # noqa: E731
    H = z1 - z0
    for q, n in ((1, node[0]), (-1, node[1])):
        s.box("REAR DOOR", material, (d - thick, d), f(q, .004, y1 - .006), (z0, z1), .008, zone=zone, node=n)
        if s.near:
            s.box("DOOR LINING", lining, (d - thick - .004, d - thick + .002), f(q, .03, y1 - .03), (z0 + .03, z1 - .03), 0, 0, node=n)
            for z in np.linspace(z0 + .16 * H, z1 - .16 * H, 5):                          # the pressed fields
                s.box("DOOR PANEL", material, (d - .008, d + .010), f(q, .09, y1 - .10), (z - .055 * H, z + .055 * H), .009, zone=zone, node=n)
            for z in np.linspace(z0 + .10 * H, z1 - .10 * H, 4):
                s.box("BOX HINGE", "body", (d - .01, d + .016), f(q, y1 - .09, y1 + .004), (z - .035, z + .035), .006, node=n)
        for y in ((.13, .13 + .56 * y1) if bars == 2 else (.30,)):
            s.tube("LOCK BAR", "galv", [(d + .030, q * y, z0 - .05), (d + .030, q * y, z1 + .04)], .0165, s.v.pick(12, 8, 4), node=n)
            s.box("LOCK HANDLE", "galv", (d + .036, d + .050), f(q, y - .02, y + .34), (z0 + .34 * H, z0 + .34 * H + .035), .006, node=n)
            for z in np.linspace(z0 + .02 * H, z1 - .02 * H, 4) if s.near else ():
                s.box("LOCK GUIDE", "galv", (d + .002, d + .036), f(q, y - .04, y + .04), (z - .022, z + .022), .005, node=n)
            if s.v.close:
                for z in (z0 - .03, z1 + .02):
                    s.box("LOCK CAM", "steel", (d + .010, d + .050), f(q, y - .028, y + .028), (z - .022, z + .022), .006, node=n)
        s.m.doors[n] = Door((s.x(d + .012), q * (y1 + .012), 0.0), "z", -q * far)


def bolts(s, material, places, r=.016, look="x", h=.012, node="body"):
    """Bolt heads: [(d, y, z)], seen close by; ``look`` = the axis they look along."""
    if s.v.close:
        for d, y, z in places:
            s.add(revolve("BOLT", material, [(0, h), (r, h), (r, 0)], 6, {"x": "x", "z": "z"}.get(look, "y"), node=node).moved(t=(s.x(d), y, z)))


def opens(away):
    """For a body or load whose parts open by a choice (``away`` as ``Body.away``): drawn in one piece they stand where the choice puts them."""
    def wrap(make):
        def made(v):
            m = make(v)
            for (n, there), parts in away.items():
                if getattr(v, n) == there:
                    m.parts, m.far = opened(m.parts, m.doors, parts), opened(m.far, m.doors, parts)
            return m
        return made
    return wrap


def ring(r, z, n=12):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([r * np.cos(t), z + r * np.sin(t)], 1)
