"""What moves on a machine, worked out (task 0891a; no Blender): masts, booms, digger arms. How to write one: ``tasks/0891/MACHINE-API.md``.

A ``Rig`` is a chain of ``Node``s – each hinged or sliding on another one – with rigid shapes on them (``Put``), cylinders between two of them
(``Ram``) and chains, hoses and ropes (``Line``). Its pose is a few numbers (``Move``: "forks at 2.40 m", "boom at 35°"). Nothing is drawn per pose:
a rail, a section, a rod is one shape that stands somewhere else. Only a chain or a hose is laid anew, with the length it always has.

**All places are given with every joint at zero**, in the machine's own coordinates: front axle x = 0, road z = 0, a boom lying level, a mast upright,
nothing slid out. ``Rig.solve(pose)`` -> ``State``: ``M[node]`` takes such a place to where it is now. Metres and degrees; about ``y`` a positive
angle lifts the front, about ``z`` it turns left, about ``x`` it lifts the left side.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np

SIGN = {"x": (1.0, 0.0, 0.0), "y": (0.0, -1.0, 0.0), "z": (0.0, 0.0, 1.0)}         # what a positive angle turns about


@dataclass(frozen=True)
class Move:
    """One number of the pose. ``rest`` = as the machine drives."""
    id: str
    label: str
    lo: float
    hi: float
    unit: str = "°"
    step: float = 1.0
    rest: float = 0.0

    def share(self, t: float) -> float:
        """A value ``t`` = 0 … 1 of the way from rest to its top, on a step."""
        return self.on_step(self.rest + (self.hi - self.rest) * t)

    def on_step(self, v: float) -> float:
        n = math.floor((min(self.hi, max(self.lo, v)) - self.lo) / self.step + .5 - 1e-9)
        return round(min(self.hi, self.lo + n * self.step), 4)


@dataclass
class Node:
    """A part that moves: ``name`` as the user reads it, hinged (``how`` "x", "y", "z") or sliding along ``way`` ("slide") at ``at`` on the node ``on``.
    ``value(p, at)`` -> degrees or metres; ``p`` = the pose {move: number}, ``at(node, point, base)`` = where a point of an earlier node is now, seen from
    ``base`` (for a link that follows others: ``linked``)."""
    id: str
    name: str
    on: str
    at: tuple
    how: str = "y"
    value: Callable = lambda p, at: 0.0
    way: tuple = (0.0, 0.0, 1.0)


@dataclass
class Put:
    """A rigid shape on a node: the ``Shape`` module ``shape`` drawn with ``v``, at ``at`` (joints at zero), turned by ``rot``. ``turn`` as ``modular.Piece``."""
    shape: str
    v: dict
    on: str
    at: tuple = (0.0, 0.0, 0.0)
    kind: str = "arm"
    turn: tuple = (1, 1)
    rot: tuple = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    full_only: bool = False


@dataclass
class Ram:
    """A cylinder from the pin ``a`` on one node to the pin ``b`` on another. How long barrel and rod are – and how many go into each other – comes
    from its longest and shortest over the whole travel. ``axis`` = along its pins."""
    id: str
    name: str
    a: tuple                            # (node, point)
    b: tuple
    r: float = .04
    axis: tuple = (0.0, 1.0, 0.0)
    span: Optional[tuple] = None        # (shortest, longest), when it is known

    full_only: bool = False

    def part(self, k: int) -> str:
        """The part's name of its tube ``k``, -1 = the rod (never a joint's: a digger's stick has a cylinder "stick")."""
        return f"ram_{self.id}" + ("_rod" if k < 0 else f"_{k + 1}" if k else "")


@dataclass
class Line:
    """A chain, hose or rope: ``path(at, p)`` -> its points, seen from the node ``on``. ``keeps`` = it is always as long (False: a rope from a drum)."""
    id: str
    name: str
    on: str
    path: Callable
    shape: str = "hose"
    v: dict = field(default_factory=dict)
    keeps: bool = True
    full_shape: str = ""                # optional linked assembly at Full, within the part budget
    full_only: bool = False


# --------------------------------------------------------------------------------------------- small geometry
def turn(axis, deg: float) -> np.ndarray:
    a, (x, y, z) = math.radians(deg), np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def moved(node: Node, value: float) -> np.ndarray:
    """What the node's joint does to a place given with it at zero."""
    M = np.eye(4)
    if node.how == "slide":
        M[:3, 3] = np.asarray(node.way, float) * value
    else:
        R, at = turn(SIGN[node.how], value), np.asarray(node.at, float)
        M[:3, :3], M[:3, 3] = R, at - R @ at
    return M


def along(d, axis=(0.0, 1.0, 0.0)) -> np.ndarray:
    """The turn that lays a shape drawn along x on the direction ``d``, its pins (y) as near to ``axis`` as they come."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    z = np.cross(d, np.asarray(axis, float))
    z /= np.linalg.norm(z)
    return np.stack([d, np.cross(z, d), z], 1)


def angle_xz(v) -> float:
    """How far a direction points up from +x, in degrees."""
    return math.degrees(math.atan2(v[2], v[0]))


def linked(pin, arm, target, link: float, side: int = 1):
    """A rocker on ``pin`` (its end drawn at ``arm``) tied to a point by a bar of length ``link``: the angle it turns about y from how it is drawn. All seen
    from the node it sits on. ``side`` = on which side of the line pin – target it stands (1 = the left one, looking along it with z up, x right)."""
    p, e, t = (np.array([q[0], q[2]], float) for q in (pin, arm, target))
    r, d = np.linalg.norm(e - p), np.linalg.norm(t - p)
    c = min(1.0, max(-1.0, (r * r + d * d - link * link) / (2 * r * max(d, 1e-9))))
    a = math.atan2(*(t - p)[::-1]) + side * math.acos(c)
    out = math.degrees(a - math.atan2(*(e - p)[::-1]))
    return (out + 180.0) % 360.0 - 180.0


def over(a, wheels, b, n: int = 9) -> list:
    """A chain hanging in a plane x – z: up from ``a``, round each wheel ((x, z), radius, +1 over it / -1 under it), down to ``b``; it runs forward."""
    y, out = a[1], [tuple(a)]
    for (x, z), r, up in wheels:
        t = np.linspace(math.pi, 0, n)
        out += [(x + r * math.cos(q), y, z + up * r * math.sin(q)) for q in t]
    return out + [tuple(b)]


def length(P) -> float:
    return float(np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum())


def hung(a, da, b, db, long: float, r: float, down, n: int = 17) -> list:
    """A hose as it really hangs between its ends: ``core/flex.py``, the app's own hoses, its belly held in the plane of a plain ``bow``."""
    from ..flex import solve_hose
    got = solve_hose(a, da, b, -np.asarray(db, float), long, 9 * r + .06, .12, 5 * r, tuple(down), n, guide=bow(a, da, b, db, long, 9))
    return got.points[0].tolist() if np.isfinite(got.points).all() else bow(a, da, b, db, long, n)


def _bow(a, da, b, db, h, t):
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * (a + da * h) + 3 * t * t * (1 - t) * (b + db * h) + t ** 3 * b


def bow(a, da, b, db, long: float, n: int = 17) -> list:
    """A hose of a given length from ``a`` (it leaves along ``da``) to ``b`` (it arrives from ``db``)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    da, db = (np.asarray(q, float) / np.linalg.norm(q) for q in (da, db))
    lo, hi, t = 1e-3, 4 * long, np.linspace(0, 1, 48)[:, None]
    for _k in range(30):
        h = (lo + hi) / 2
        lo, hi = (h, hi) if length(_bow(a, da, b, db, h, t)) < long else (lo, h)
    return _bow(a, da, b, db, (lo + hi) / 2, np.linspace(0, 1, n)[:, None]).tolist()


def hose(id_, name, on, a, da, b, db, r=.012, slack=1.06, kind="hose") -> Line:
    """A hose between two nodes that keeps its length over the whole travel. ``a`` = (node, point); ``da`` / ``db`` = which way it leaves its ends."""
    kept = {}

    def ends(at):
        A, B = at(*a, on), at(*b, on)
        return A, at(a[0], tuple(np.add(a[1], da)), on) - A, B, at(b[0], tuple(np.add(b[1], db)), on) - B

    def path(at, p):
        A, dA, B, dB = ends(at)
        down = at("body", (0, 0, -1), on) - at("body", (0, 0, 0), on)
        return hung(A, dA, B, dB, kept["long"], r, down)

    def measure(at):                                                  # ``at`` answers for all poses tried at once
        A, dA, B, dB = ends(at)
        far = np.linalg.norm(B - A, axis=-1, keepdims=True)
        dA, dB = (q / np.linalg.norm(q, axis=-1, keepdims=True) for q in (dA, dB))
        P = np.stack([_bow(A, dA, B, dB, .33 * far + 2 * r, t) for t in np.linspace(0, 1, 40)])
        kept["long"] = slack * float(np.linalg.norm(np.diff(P, axis=0), axis=-1).sum(0).max())
    path.measure, path.kept = measure, kept
    return Line(id_, name, on, path, kind, {"r": r})


# --------------------------------------------------------------------------------------------- the whole
MEASURED: dict = {}                     # what ``Rig.measured`` found, by ``Rig.key``


@dataclass
class State:
    """One pose worked out: ``M`` = {node: 4 x 4}, ``value`` = {node: degrees or metres}, ``p`` = the pose."""
    M: dict
    value: dict
    p: dict

    def at(self, node: str, point, base: str = "") -> np.ndarray:
        """Where a point of a node is now; ``base`` = seen from another node (as its own shapes are drawn)."""
        q = self.M[node] @ np.array([*point, 1.0])
        return (np.linalg.inv(self.M[base]) @ q if base else q)[:3]


class Rig:
    """The moving parts of a machine. ``moves`` = its ``Move``s; ``head`` = (node, point): where the thing in front is hung on; ``base`` = the node it all
    stands on. Rigs are put together with ``add``."""
    def __init__(self, moves=(), nodes=(), puts=(), rams=(), lines=(), head=None, marks=(), feels=(), groups=(), look=""):
        self.moves, self.nodes, self.puts, self.rams, self.lines, self.head = list(moves), {n.id: n for n in nodes}, list(puts), list(rams), list(lines), head
        self.marks = list(marks)                                      # (node, point): its outermost points, for the size over all
        self.feels = list(feels)                                      # (node, point): what must not get into the ``Plan.solids`` under a part that turns
        self.groups = [tuple(g) for g in groups]                      # numbers that move cylinders and hoses of their own only (one leg, a tiltrotator): tried with one another, all groups at once
        self.look = look                                              # the finished look of what holds the tool ("forklift_35"): its tool can be drawn to match
        self.key, self._got = None, None                              # ``key`` = what its measures depend on: kept for the next rig that is the same

    def add(self, other: "Rig") -> "Rig":
        """This rig with another one's parts too; ``other`` may stand on this one's nodes."""
        twice = set(self.nodes) & set(other.nodes)
        if twice:
            raise ValueError(f"two moving parts are called '{sorted(twice)[0]}'")
        return Rig([*self.moves, *other.moves], [*self.nodes.values(), *other.nodes.values()], [*self.puts, *other.puts], [*self.rams, *other.rams], [*self.lines, *other.lines],
                   other.head or self.head, [*self.marks, *other.marks], [*self.feels, *other.feels], [*self.groups, *other.groups], other.look or self.look)

    def pose(self, given: dict) -> dict:
        """A whole pose: what is not said is as it drives."""
        return {m.id: float(given[m.id]) if given.get(m.id) is not None else m.rest for m in self.moves}

    def solve(self, pose: dict) -> State:
        p = self.pose(pose)
        s = State({"body": np.eye(4)}, {}, p)
        for n in self.nodes.values():
            v = s.value[n.id] = float(n.value(p, s.at))
            s.M[n.id] = s.M[n.on] @ moved(n, v)
        return s

    def zero(self) -> State:
        """Every joint at zero: how the shapes are drawn."""
        return State({"body": np.eye(4), **{n: np.eye(4) for n in self.nodes}}, {n: 0.0 for n in self.nodes}, self.pose({}))

    # ---- how long the cylinders and hoses are
    def tried(self) -> list:
        """The poses its cylinders and hoses are measured in: every number from end to end, two together, and the corners of all."""
        alone = {i for g in self.groups for i in g}
        own = {m.id: np.linspace(m.lo, m.hi, 13) for m in self.moves if m.hi > m.lo and m.id not in alone}
        names, out = list(own), [self.pose({})]
        for i, a in enumerate(names):
            for b in names[i + 1:] or ([a] if len(names) == 1 else []):
                out += [{**out[0], a: float(x), b: float(y)} for x in own[a][::1 if len(names) < 3 else 2] for y in (own[b][::2] if b != a else own[a][:1])] if b != a else [{**out[0], a: float(x)} for x in np.linspace(own[a][0], own[a][-1], 49)]
        if len(names) > 2:                                                # each by itself in finer steps: a cylinder can be at its shortest between two of them
            out += [{**out[0], i: float(x)} for i in names for x in own[i][1::2]]
        rng = np.random.default_rng(1)
        out += [{n: float(own[n][-1 if u else 0]) if n in own else out[0][n] for n, u in zip(out[0], row)} for row in rng.integers(0, 2, (24, len(out[0])))]
        return out + self.tried_apart(out[0])

    def tried_apart(self, rest: dict) -> list:
        """The poses of the ``groups``: all of one group's numbers from end to end, two together, while the other groups do the same."""
        by, runs = {m.id: m for m in self.moves}, []
        for g in self.groups:
            g = [i for i in g if i in by and by[i].hi > by[i].lo]
            if len(g) == 1:
                runs.append([{g[0]: float(x)} for x in np.linspace(by[g[0]].lo, by[g[0]].hi, 25)])
            elif g:
                ends = {i: np.linspace(by[i].lo, by[i].hi, 7) for i in g}
                runs.append([{a: float(x), b: float(y)} for k, a in enumerate(g) for b in g[k + 1:] for x in ends[a] for y in ends[b]] + [{i: float(ends[i][-1 if n >> k & 1 else 0]) for k, i in enumerate(g)} for n in range(2 ** min(len(g), 6))])
        return [{**rest, **{i: x for r in runs for i, x in r[min(k, len(r) - 1)].items()}} for k in range(max(map(len, runs), default=0))]

    def measured(self) -> tuple:
        """({cylinder: (shortest, longest)}, {node: (least, most)}) over every pose tried; the hoses get their lengths with it."""
        if self._got is None:
            got = MEASURED.get(self.key) if self.key is not None else None
            soft = [q for q in self.lines if hasattr(q.path, "measure")]
            if got is None:
                S = [self.solve(p) for p in self.tried()]
                M = {n: np.stack([s.M[n] for s in S]) for n in S[0].M}
                inv = {}

                def at(node, point, base=""):
                    q = M[node] @ np.array([*point, 1.0])
                    if base:
                        inv.setdefault(base, np.linalg.inv(M[base]))
                        q = (inv[base] @ q[..., None])[..., 0]
                    return q[..., :3]
                spans = {}
                for r in self.rams:
                    L = np.linalg.norm(at(*r.b) - at(*r.a), axis=-1)
                    spans[r.id] = r.span or (float(L.min()) - .004, float(L.max()) + .004)
                for q in soft:
                    q.path.measure(at)
                got = spans, {n: (min(s.value[n] for s in S), max(s.value[n] for s in S)) for n in self.nodes}, {q.id: q.path.kept["long"] for q in soft}
                if self.key is not None:
                    while len(MEASURED) > 200:
                        MEASURED.pop(next(iter(MEASURED)))
                    MEASURED[self.key] = got
            else:
                for q in soft:
                    q.path.kept["long"] = got[2][q.id]
            self._got = got[:2]
        return self._got

    def sizes(self) -> dict:
        """{cylinder: (shortest, longest)} over the whole travel."""
        return self.measured()[0]

    def limits(self) -> dict:
        """{node: (least, most)} of its joint over every pose tried."""
        return self.measured()[1]

    def impossible(self) -> list:
        """[(cylinder, shortest, longest)] of those no cylinder can do; a quick look at the ends of every number."""
        S = [self.solve({})] + [self.solve({m.id: x}) for m in self.moves for x in (m.lo, (m.lo + m.hi) / 2, m.hi) if m.hi > m.lo]
        out = []
        for r in self.rams:
            L = [float(np.linalg.norm(s.at(*r.b) - s.at(*r.a))) for s in S]
            if not self.rods(r, min(L) - .004, max(L) + .004):
                out.append((r, min(L), max(L)))
        return out

    @staticmethod
    def rods(r: Ram, lo: float, hi: float) -> int:
        """How many tubes come out of a cylinder that goes from ``lo`` to ``hi``; 0 = there is none."""
        for n in range(1, 7):
            barrel, way = lo - r.r * 1.7 - (n - 1) * .02, (hi - lo) / n
            if way + max(.10 * barrel, 1.2 * r.r) + .02 <= barrel - r.r * .6 and (n > 1 or way + 1.2 * r.r <= barrel - 1.32 * r.r):      # (its piston stops before the cap and before the gland)
                return n
        return 0

    def tubes(self, r: Ram) -> list:
        """The tubes of a cylinder, barrel first: [(length, radius, how far its front end stands from pin ``a`` when it is in, … when it is out)]; the last is
        the rod, its front end is pin ``b``."""
        lo, hi = self.sizes()[r.id]
        eye, lip = r.r * 1.7, .02
        n = self.rods(r, lo, hi) or 6                                 # tubes that come out (0: ``impossible``, the machine says so; drawn as well as it goes)
        barrel = max(lo - eye - (n - 1) * lip, 3 * r.r)
        way = (hi - lo) / n
        hold = max(.10 * barrel, 1.2 * r.r)                           # what stays inside
        out = [(barrel, r.r, barrel, barrel)]
        for k in range(1, n + 1):
            rad = r.r * (1 - .44 * k / n) if n > 1 else r.r * .56
            front = barrel + k * lip if k < n else lo
            long = way + hold + (lip if k < n else eye)
            out.append((min(long, front - r.r * 1.32) if k == n == 1 else min(long, front - r.r * .5), rad, front, front + k * way))
        return out

    # ---- shapes in their places
    def pieces(self, state: State, make: Callable, zero: bool = False, full=False) -> list:
        """Every shape where it stands now. ``make(shape, v, kind, node, pivot, at, rot, rest_at, turn)`` -> a piece. ``zero``: as they hang on their nodes,
        for a machine in parts (cylinders and hoses as they are now)."""
        out = []

        def put(shape, v, kind, node, at, rot, piv=None, hang=None, sides=(1, 1)):
            """``at``, ``rot`` with the joints at zero."""
            M = state.M[hang or node]
            at, rot = np.asarray(at, float), np.asarray(rot, float).reshape(3, 3)
            now, R = (at, rot) if zero else ((M @ [*at, 1.0])[:3], M[:3, :3] @ rot)
            piv = piv if piv is not None else self.nodes[node].at if node in self.nodes else (0.0, 0.0, 0.0)
            out.append(make(shape, v, kind, node, tuple(piv), tuple(now.tolist()), tuple(R.ravel().tolist()), tuple(at.tolist()), sides))
        for q in self.puts:
            if q.full_only and not full:
                continue
            put(q.shape, q.v, q.kind, q.on, q.at, q.rot, sides=q.turn)
        for r in self.rams:
            if r.full_only and not full:
                continue
            tubes, (lo, hi) = self.tubes(r), self.sizes()[r.id]
            A = np.asarray(r.a[1], float)
            B = state.at(*r.b, base=r.a[0])
            d, L = B - A, float(np.linalg.norm(B - A))
            R = along(d, r.axis)
            out_ = min(1.0, max(0.0, (L - lo) / max(hi - lo, 1e-9)))
            for k, (long, rad, x0, x1) in enumerate(tubes[:-1]):
                inner = tubes[k + 1][1]
                front = x0 + (x1 - x0) * out_
                put("ram_tube", {"long": round(long, 3), "r": round(rad, 4), "bore": round(inner + .0015, 4), "foot": k == 0}, "ram", r.part(k), A + d / L * (front - (long if k else 0) if k else 0.0), R, tuple(A), r.a[0])
            long, rad = tubes[-1][:2]
            # the rod hangs on the other node: seen from there
            Ab, Bb = state.at(*r.a, base=r.b[0]), np.asarray(r.b[1], float)
            put("ram_rod", {"long": round(long, 3), "r": round(rad, 4), "eye": round(r.r, 4), "bore": round(max(rad + .001, tubes[-2][1] * .86 - .0005), 4)}, "ram", r.part(-1), Bb, along(Bb - Ab, tuple(np.linalg.inv(state.M[r.b[0]][:3, :3]) @ state.M[r.a[0]][:3, :3] @ np.asarray(r.axis, float))), tuple(Bb), r.b[0])
        self.sizes()
        for q in self.lines:
            if q.full_only and not full:
                continue
            P = np.asarray(q.path(state.at, state.p), float)
            fine = full and q.full_shape
            put(fine or q.shape, {**q.v, "points": tuple(tuple(round(float(c), 4) for c in a) for a in P - P[0])}, "part" if fine else "line", q.id, P[0], np.eye(3), tuple(P[0]), q.on)
        return out

    def carried(self) -> dict:
        """{part of a cylinder or hose: the node it hangs on}."""
        out = {}
        for r in self.rams:
            out.update({r.part(k): r.a[0] for k in range(len(self.tubes(r)) - 1)})
            out[r.part(-1)] = r.b[0]
        return {**out, **{q.id: q.on for q in self.lines}}

    def reach(self, state: State) -> tuple:
        """(forward, sideways, up) of the head now."""
        return tuple(state.at(*self.head).tolist()) if self.head else (0.0, 0.0, 0.0)

    def towards(self, target, pose=None, free=None, tol: float = .002) -> tuple:
        """The pose that brings the head to a place (forward, sideways, up; None = any), nearest to ``pose``. ``free`` = the numbers it may change. -> (pose, how
        many metres it is still off)."""
        p, names = self.pose(pose or {}), [m for m in self.moves if (free is None or m.id in free) and m.hi > m.lo]
        want = [(i, float(t)) for i, t in enumerate(target) if t is not None]

        def off(q):
            r = self.reach(self.solve(q))
            return np.array([r[i] - t for i, t in want])

        def run(q):
            lam = 1e-3
            e = off(q)
            for _k in range(80):
                if np.linalg.norm(e) < tol * .1:
                    break
                scale = np.array([m.hi - m.lo for m in names])
                J = np.stack([(off({**q, m.id: q[m.id] + 1e-4 * w * (1 if q[m.id] < m.hi - 1e-3 * w else -1)}) - e) / (1e-4 * (1 if q[m.id] < m.hi - 1e-3 * w else -1)) for m, w in zip(names, scale)], 1)
                d = np.linalg.solve(J.T @ J + lam * np.eye(len(names)), -J.T @ e)
                t = {**q, **{m.id: float(min(m.hi, max(m.lo, q[m.id] + x * w))) for m, x, w in zip(names, d, scale)}}
                f = off(t)
                if np.linalg.norm(f) < np.linalg.norm(e):
                    q, e, lam = t, f, max(lam * .3, 1e-9)
                else:
                    lam *= 6
                    if lam > 1e6:
                        break
            return q, float(np.linalg.norm(e))
        best = run(p)
        for t in (.25, .5, .75):                                      # (from other places too: a boom that lies low sees no way up)
            if best[1] < tol:
                break
            got = run({**p, **{m.id: m.lo + (m.hi - m.lo) * t for m in names}})
            best = got if got[1] < best[1] else best
        return best
