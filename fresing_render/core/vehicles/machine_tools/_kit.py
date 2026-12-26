"""What the tools are drawn with (task 0891h): the frame that hangs on a carriage or a coupler, the ears on a digger's stick, the ring that turns, and what keeps
hanging straight down. A tool with parts that move has one ``Shape`` with a table of its pieces: ``pieces("clamp", …, {"arm": arm})`` and
``put("clamp", "arm", sizes, node, at)``. Every piece is drawn out of ``sizes`` only, so equal sizes are one mesh on every machine."""
from __future__ import annotations

import math

import numpy as np

from .. import goods
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, solid                                                                    # noqa: F401
from ..machine_parts._kit import Bench, Coupler, Field, Line, Move, Node, Number, Option, Put, Ram, Rig, Shape, Tool, back_of, hooks_at, bar, hose, pinned, plate, rbox, revolve, rounded, tool_scale, tube      # noqa: F401
from ..machine_parts.digger_arms import bits                                                                                         # noqa: F401

BOTH = (1, -1)


# --------------------------------------------------------------------------------------------- pieces
def pieces(i: str, label: str, table: dict) -> Shape:
    """One ``Shape`` for all pieces of a tool: ``table`` = {name: make(v)}, each drawn from ``v.sizes``."""
    return Shape(i, label, lambda v: apart(table[v.part](v)), asks=("part", "sizes"))


def apart(m: Model, step: float = .0003) -> Model:
    """No two parts' outer sides in one plane where they overlap (such a face comes out black in a picture): the later one's side goes in by a hair."""
    from dataclasses import replace
    out, lo, hi = [], np.empty((0, 3)), np.empty((0, 3))
    for p in m.parts:
        if len(p.V):
            a, b = p.V.min(0), p.V.max(0)
            near = (lo <= b + step).all(1) & (hi >= a - step).all(1)
            L, H = lo[near], hi[near]
            c, d = a.copy(), b.copy()
            for k in range(3):
                if b[k] - a[k] < 12 * step or not len(L):
                    continue
                for _n in range(5):
                    if (np.abs(L[:, k] - c[k]) < step * .6).any():
                        c[k] += step
                    if (np.abs(H[:, k] - d[k]) < step * .6).any():
                        d[k] -= step
            if (c != a).any() or (d != b).any():
                size = np.where(b - a > 1e-9, b - a, 1.0)
                p = replace(p, V=np.where(b - a > 1e-9, c + (p.V - a) / size * (d - c), p.V))
            lo, hi = np.vstack([lo, c]), np.vstack([hi, d])
        out.append(p)
    m.parts = out
    return m


def put(shape: str, part: str, sizes, on: str, at, side: int = 1) -> Put:
    """A piece on a node; ``side`` -1 = the same mesh on the right."""
    return Put(shape, {"part": part, "sizes": tuple(q if isinstance(q, str) else round(float(q), 3) for q in sizes)}, on, tuple(at), "tool", (1, side))


def plus(at, x=0.0, y=0.0, z=0.0) -> tuple:
    return at[0] + x, at[1] + y, at[2] + z


OIL = .09                               # metres behind the tool's pin, at scale 1, where what tilts and turns has its oil ports (task 0908a)


def dig_scale(v) -> float:
    """1 = a 22 t digger."""
    return max(dict(v.n).get("boom", 5.7) / 5.7, .30)


def bright(v, wear: str) -> str:
    """What a working edge looks like: painted when new, rubbed bright by use."""
    return "castiron" if wear == "new" else "steel"


WEAR = Field("wear", "Wear", (Option("used", "Used", 4), Option("new", "New", 1), Option("worn", "Worn down", 1)))


# --------------------------------------------------------------------------------------------- what holds a tool
def hang(b: Bench, s: float, wide: float, mat: str = "black", high: float = .46, deep: float = .05) -> None:
    """The frame of a tool on a carriage or a coupler: two beams and two uprights in front of x = 0, the hooks over the upper bar, the claws under the lower."""
    v, w = b.v, wide
    d = deep * s
    for z, h in ((.075 * s, .10 * s), ((high - .05) * s, .10 * s)):
        b.add(rbox("TOOL FRAME", mat, (d, w, h), (d / 2, 0, z), .006, 1))
    for q in BOTH:
        b.add(rbox("TOOL UPRIGHT", mat, (d * .8, .07 * s, high * s - .10 * s), (d * .4, q * w * .38, high * s / 2), .005, 1))
        hook(b, s, q * .28 * s, mat)
    if v.close:
        for q in BOTH:
            for z in (.075 * s, (high - .05) * s):
                for y in (w * .38 - .02 * s, w * .38 + .02 * s):
                    b.add(nut((d, q * y, z), .011 * s))
    b.boxes.append(((d, w, high * s), (d / 2, 0, high * s / 2)))


def hook(b: Bench, s: float, y: float, mat="black", wide: float = .028) -> None:
    """One hook over the upper bar and its claw at the lower one, back to where what holds the tool ends (``back_of``; heights: ``hooks_at``)."""
    d = .03 + .045 * s
    lo, hi = .12 * s, .42 * s
    r = .003 if b.v.near else 0
    b.add(plate("TOOL HOOK", mat, [(.002, hi - .06 * s), (.002, hi + .07 * s), (-d, hi + .07 * s), (-d, hi - .02 * s), (-.55 * d, hi - .02 * s), (-.45 * d, hi - .06 * s)], SIDE, y - wide * s, y + wide * s, r),
          plate("TOOL CLAW", mat, [(.002, lo - .05 * s), (.002, lo + .04 * s), (-d, lo + .04 * s), (-d, lo - .02 * s), (-.5 * d, lo - .05 * s)], SIDE, y - wide * s, y + wide * s, r))


def nut(at, r, axis="x", mat="castiron"):
    """A bolt's head, its foot at ``at``, six sides."""
    a = np.radians(np.arange(0, 360, 60))
    p = plate("BOLT", mat, [(r * math.cos(q), r * math.sin(q)) for q in a], {"x": FRONT, "y": SIDE, "z": TOP}[axis], 0, r * .8, 0)
    return p.moved(t=at)


def ears(b: Bench, s: float, x: float, mat: str = "black") -> float:
    """What sits on a digger's two pins (the stick's end at 0, the link's above it), up to a plate across at ``x`` -> the height of its middle."""
    k, v = bits(s)["ear"], b.v
    y, t = .222 * s, .03 * s
    lo, hi = -.10 * s, k[1] + .09 * s
    o = rounded([(-.075 * s, -.075 * s), (x, lo), (x, hi), (k[0] - .075 * s, k[1] + .075 * s), (k[0] - .08 * s, k[1] - .06 * s), (.05 * s, .20 * s), (-.075 * s, .06 * s)], .045 * s, v.pick(5, 3, 1))
    for q in BOTH:
        b.add(plate("TOOL EAR", mat, o, SIDE, *sorted((q * y, q * (y + t))), .003 if v.close else 0))
    b.add(rbox("TOOL PLATE", mat, (.03 * s, 2 * (y + t) + .02 * s, hi - lo), (x + .012 * s, 0, (lo + hi) / 2), .006, 1), pinned(v, "TOOL PIN", (0, 0, 0), y + t + .02 * s, .045 * s), pinned(v, "TOOL PIN", (k[0], 0, k[1]), y + t + .02 * s, .04 * s))
    if v.close:
        for q in BOTH:
            for px, pz in ((0, 0), k):
                b.add(nut((px, q * (y + t + .02 * s) - (.012 * s if q < 0 else 0), pz), .018 * s, "y"))
    return (lo + hi) / 2


def ring(b: Bench, x: float, z: float, r: float, long: float, mat: str = "castiron") -> None:
    """What lets a tool turn about x: the ring with its bolts, a motor beside it."""
    v = b.v
    b.add(revolve("SLEW RING", mat, [(0, x), (r, x), (r, x + long * .42), (r * .93, x + long * .46), (r * .93, x + long * .54), (r, x + long * .58), (r, x + long), (0, x + long)], v.pick(40, 24, 8), "x").moved(t=(0, 0, z)))
    if v.close:
        for a in np.radians(np.arange(0, 360, 30)):
            b.add(nut((x + long, r * .82 * math.cos(a), z + r * .82 * math.sin(a)), r * .06))


def valve(b: Bench, s: float, x: float, z: float, n: int = 2) -> None:
    """A valve block with the hoses that feed the tool, from over the frame."""
    v = b.v
    b.add(rbox("VALVE BLOCK", "castiron", (.05 * s, .14 * s, .07 * s), (x, 0, z), .004, 1), rbox("VALVE FOOT", "black", (x - .02 * s, .10 * s, .12 * s), ((x + .02 * s) / 2, 0, z - .08 * s), .003, 1))
    if v.near:
        for k in range(n):
            y = (k - (n - 1) / 2) * .055 * s
            P = [(x, y, z + .03 * s), (x - .005, y, z + .10 * s), (x - .05 * s, y, z + .14 * s), (x - .10 * s, y, z + .12 * s), (x - .115 * s, y, z + .06 * s)]
            b.add(tube("HOSE", "black", P, .010, v.pick(10, 6, 3), spline=v.pick(5, 3, 0)))


def lugs(b: Bench, name: str, at, r: float, gap: float, foot, mat: str = "black", axis: str = "y") -> None:
    """Two plates round a pin with a foot point they grow from: what a cylinder is hung on. ``axis`` = along the pin."""
    x, y, z = at
    if axis == "y":
        d = np.array([foot[0] - x, foot[2] - z])
    else:
        d = np.array([foot[0] - x, foot[1] - y])
    L = np.linalg.norm(d)
    u = d / L
    n = np.array([-u[1], u[0]])
    a0 = math.atan2(n[1], n[0])
    a = np.linspace(a0 + math.pi, a0, b.v.pick(12, 7, 3)) if b.v.near else np.linspace(a0 + math.pi, a0, 3)
    o = [tuple(1.7 * r * np.array([math.cos(q), math.sin(q)])) for q in a]
    o = [*[tuple(1.7 * r * (math.cos(q) * n + math.sin(q) * -u)) for q in np.linspace(math.pi, 0, b.v.pick(12, 7, 3))], tuple(u * L + n * 2.0 * r), tuple(u * L - n * 2.0 * r)]
    for q in BOTH:
        w0, w1 = sorted((q * gap, q * (gap + .35 * r)))
        if axis == "y":
            b.add(plate(name, mat, o, SIDE, w0, w1, 0).moved(t=(x, y, z)))
        else:
            b.add(plate(name, mat, o, TOP, w0, w1, 0).moved(t=(x, y, z)))


# --------------------------------------------------------------------------------------------- what hangs
def tilt_of(on: str):
    """The angle a node's x points up from level, whichever way the machine is turned: ``-tilt_of(on)(p, at)`` hangs straight down."""
    def value(p, at):
        o = at(on, (0.0, 0.0, 0.0))
        x, y = at(on, (1.0, 0.0, 0.0)) - o, at(on, (0.0, 1.0, 0.0)) - o
        f = np.array([y[1], -y[0], 0.0])
        return math.degrees(math.atan2(x[2], float(x @ f) / max(np.linalg.norm(f), 1e-9)))
    return value


def level(i: str, name: str, on: str, at, stop: float | None = None) -> Node:
    """A node that hangs straight down, however the machine holds it. ``stop`` = its hinge's end: curled in further than so many degrees (x below level) it lies
    against what holds it and comes along."""
    t = tilt_of(on)

    def down(p, a):
        q = t(p, a)
        return -q if stop is None else -max(q - 360 if q > 50 else q, -stop)
    return Node(i, name, on, tuple(at), "y", down)


def plumb(i: str, name: str, on: str, at) -> list:
    """``level`` for a node that leans to its side too (under a tiltrotator, task 0908a): two hinges in one point, the last one is ``i``."""
    def up(a):
        return a("body", (0.0, 0.0, 1.0), on) - a("body", (0.0, 0.0, 0.0), on)

    def fore(p, a):
        u = up(a)
        return -math.degrees(math.atan2(u[0], u[2]))

    def side(p, a):
        return math.degrees(math.asin(max(-1.0, min(1.0, float(up(a)[1])))))
    return [Node(i + "_a", name + ", its cross", on, tuple(at), "y", fore), Node(i, name, i + "_a", tuple(at), "x", lambda p, a: -side(p, a))]


def load_put(v, on: str, at) -> list:
    """What it carries, its lower rear edge at ``at``."""
    return [] if v.load == "none" else [Put("load", {"part": v.load}, on, tuple(at), "tool")]


def carries(*ids, often: float = 4) -> Field:
    """The loads that suit a tool, "nothing" first."""
    return Field("load", "Carries", (Option("none", "Nothing", often), *(Option(i, goods.GOODS[i].label, goods.GOODS[i].often) for i in ids)))


def load_mass(v) -> float:
    return 0.0 if v.load == "none" else goods.GOODS[v.load].mass


def beside(v, at_x: float = 0.0) -> float:
    """How far a load's middle is further out than on plain forks (0.50 m)."""
    return 0.0 if v.load == "none" else max(0.0, at_x + goods.GOODS[v.load].size[0] / 2 - .50)
