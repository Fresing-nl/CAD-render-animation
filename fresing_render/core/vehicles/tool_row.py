"""Attachments without their machine (task 0908e; no Blender): one by itself (``alone``), lying on the ground as it lies there (``lying``), and a row of
them on timbers beside a machine as on a real site (``row``). A picture: nothing here is a load chart.

    a = alone("hammer", 22.0)                    the hammer of a 22 t machine, as if on a stick that hangs
    a = lying("hammer", 22.0)                    on the ground, its foot at x = y = 0
    r = row(("cable", "grading", "hammer"), 22)  [Lying, …] beside each other along +y, the pins towards +x where the machine stands
    a.pieces()                                   as ``machine_space.Layout.pieces()``: draw them with ``modular``
    a.pins()                                     (the two pins it is hung on by, where they are now): what a move that picks it up goes to (0908f)
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from . import machine_frame as F
from .machine_arm import Node, Rig
from .modular import Posed, first, model_of, placed, values

BOOM = ((1.0, 1.55), (1.5, 1.80), (3.0, 2.40), (5.0, 2.90), (8.0, 3.70), (14.0, 4.60), (22.0, 5.70), (33.0, 6.30), (50.0, 7.00), (90.0, 7.80))     # t, a boom's length in m: the size of the pins comes from it
STILL = tuple(np.eye(3).ravel().tolist())
GAP = .45                               # metres free between two tools in a row: a man walks through


def boom_of(tonnes: float) -> float:
    t = np.array(BOOM)
    return round(float(np.interp(math.log(tonnes), np.log(t[:, 0]), t[:, 1])), 3)


class Alone:
    """One tool worked out without a machine. ``M`` = where it stands: its own frame (0 = the pin at the stick's end) -> the scene."""
    def __init__(self, tool: str, tonnes: float = 22.0, own: dict | None = None, pose: dict | None = None, under: str = "", M=None):
        self.tool, self.tonnes, self.own, self.given = F.module("tool", tool), float(tonnes), dict(own or {}), dict(pose or {})
        if self.tool is None:
            raise ValueError(f"there is no tool '{tool}'")
        self.under, self.M = under, np.eye(4) if M is None else np.asarray(M, float)
        n = (("boom", boom_of(tonnes)),)
        self.facts = {"n": n, "lifts": self.tonnes, "tilt": under or "none", "width": 2.0, "klass": f"{tonnes:g}", "arm_wide": .5}
        self.v = values(self.tool, self.own, self.facts)
        rig, base, at = Rig([], [Node("stick", "Stick", "body", (0.0, 0.0, 0.0)), Node("bucket", "Tool", "stick", (0.0, 0.0, 0.0))]), "bucket", (0.0, 0.0, 0.0)
        if under:                                                     # hung under what tilts and turns, for a picture of both
            for role, i in (("tilt", under), ("under", "low")):
                g = F.module(role, i)
                gv = values(g, {}, self.facts)
                if g.rig is not None:
                    rig = rig.add(g.rig(gv, base, at))
                    base, at = rig.head
                else:
                    from .machine_arm import Put
                    rig.puts.append(Put(f"{role}/{i}", {k: self.facts[k] for k in ("n", "lifts")}, base, at, "arm"))
                    at = tuple(np.add(at, (g.ahead(gv), 0, 0)).tolist())
        self.base = base
        rig = rig.add(self.tool.rig(self.v, base, at))
        rig.lines = [q for q in rig.lines if q.on != "stick"]         # the hoses to a machine are not there
        rig.puts = [q for q in rig.puts if q.on != "stick"]
        self.rig = rig
        self.state = rig.solve(self.given)
        self.pose = self.state.p

    def faults(self) -> list:
        """Why this tool is not made for a machine of this weight, in sentences."""
        lo, hi = self.tool.takes
        out = [] if lo - 1e-6 <= self.tonnes <= hi + 1e-6 else [f"{self.tool.label}: made for machines from {lo:g} to {hi:g} t"]
        return out + [t for t, _a in self.tool.fits(self.v)]

    def pieces(self, zero: bool = False) -> list:
        def make(shape, v, kind, node, pivot, at, rot, rest_at, turn):
            role, _, i = shape.rpartition("/")
            m = F.module(role or "shape", i)
            if m is None:
                raise ValueError(f"there is no {role or 'shape'} '{i}'")
            vals = values(m, {q.id: v.get(q.id, first(q)) for q in m.fields}, v)
            R = self.M[:3, :3] @ np.asarray(rot, float).reshape(3, 3)
            return Posed(m, vals, tuple((self.M @ [*at, 1.0])[:3].tolist()), turn, node, kind, rot=tuple(R.ravel().tolist()), rest_at=rest_at, pivot=pivot)
        return self.rig.pieces(self.state, make, zero)

    def points(self, level: str = "light") -> np.ndarray:
        """Its corners where they are now."""
        return np.concatenate([p.V for q in self.pieces() for p in placed(model_of(q, level, False, F.BUDGET), q).parts if len(p.V)])

    def pins(self) -> tuple:
        """Its two pins now: (the one at the stick's end, the link's)."""
        from .machine_parts.digger_arms import bits
        k = bits(self.facts["n"][0][1] / 5.7)["ear"]
        return tuple(tuple((self.M @ [x, 0.0, z, 1.0])[:3].tolist()) for x, z in ((0.0, 0.0), k))

    def box(self) -> tuple:
        P = self.points()
        return P.min(0), P.max(0)


# --------------------------------------------------------------------------------------------- how a thing lies
def rests(P: np.ndarray, up=(-1.0, 0.0, 0.0), least: float = .06) -> list:
    """The ways a thing of these corners lies still on flat ground, best first: [(3 x 3 turn, how well)], from the flat sides of its hull. ``up`` = which
    way of it one wants on top (a tool: its pins, so that a stick can take it)."""
    import manifold3d as m3
    H = m3.Manifold.hull_points(np.asarray(P, np.float64)[:, :3])
    me = H.to_mesh()
    V, T = np.asarray(me.vert_properties, float)[:, :3], np.asarray(me.tri_verts)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    N = np.cross(b - a, c - a)
    A = np.linalg.norm(N, axis=1)
    N /= np.maximum(A, 1e-12)[:, None]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c))
    mid = ((a + b + c) / 4 * vol[:, None]).sum(0) / vol.sum()
    out, done = [], np.zeros(len(T), bool)
    size = np.linalg.norm(V.max(0) - V.min(0))
    for k in np.argsort(-A):
        if done[k] or A[k] < 1e-9:
            continue
        n = N[k]
        same = N @ n > .9995
        done |= same
        flat = V[np.abs(V @ n - a[k] @ n) < 1e-3 * size + .004]       # what of it stands on the ground
        u = np.cross(n, (0, 0, 1.0) if abs(n[2]) < .9 else (0, 1.0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        Q = np.stack([(flat - mid) @ u, (flat - mid) @ w], 1)
        g = np.sort(np.arctan2(Q[:, 1], Q[:, 0]))
        if len(Q) < 3 or np.diff(np.append(g, g[0] + 2 * math.pi)).max() > math.pi - .05:
            continue                                                  # its weight is not over them: it falls over
        ways = np.linspace(0, 2 * math.pi, 24, endpoint=False)
        room = min(float((Q @ (math.cos(t), math.sin(t))).max()) for t in ways)       # how far it may be pushed before it falls
        high = float((mid - flat[0]) @ -n)
        if room < least * size * .5:
            continue
        z = -n
        want = np.asarray(up, float)
        out.append((n, high / size - .55 * float(z @ want) - .35 * min(room / size, .3)))
    out.sort(key=lambda q: q[1])
    turns = []
    for n, how in out:
        z = -n                                                        # up in the tool's frame
        x = np.asarray(up, float) if abs(z @ up) < .7 else np.array([0, 0, 1.0]) if abs(z[2]) < .7 else np.array([0, 1.0, 0])
        x = x - (x @ z) * z
        x /= np.linalg.norm(x)
        turns.append((np.stack([x, np.cross(z, x), z]), how))
    return turns


@lru_cache(maxsize=256)
def _laid(tool, tonnes, own, pose, way):
    a = Alone(tool, tonnes, dict(own), dict(pose))
    P = a.points()
    ways = rests(P)
    R = ways[min(way, len(ways) - 1)][0] if ways else np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]])
    Q = P @ R.T
    lo, hi = Q.min(0), Q.max(0)
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
    return M, tuple((hi - lo).tolist())


def closed(tool: str, own: dict | None = None) -> dict:
    """The pose a tool is laid down in: as it rests; what opens is closed."""
    m = F.module("tool", tool)
    return {q.id: min(max(0.0, q.lo), q.hi) for q in m.moves if q.id in ("open", "tilt_side", "turn", "flap")}


def lying(tool: str, tonnes: float = 22.0, own: dict | None = None, pose: dict | None = None, at=(0.0, 0.0, 0.0), heading: float = 0.0, way: int = 0) -> Alone:
    """A tool on the ground, on the flat side it lies on best; ``way`` = the next best. ``at`` = the middle of its foot, ``heading`` in degrees."""
    pose = {**closed(tool, own), **(pose or {})}
    M, _size = _laid(tool, float(tonnes), tuple(sorted((own or {}).items())), tuple(sorted(pose.items())), way)
    c, s = math.cos(math.radians(heading)), math.sin(math.radians(heading))
    Z = np.array([[c, -s, 0, at[0]], [s, c, 0, at[1]], [0, 0, 1.0, at[2]], [0, 0, 0, 1.0]])
    return Alone(tool, tonnes, own, pose, M=Z @ M)


def row(tools, tonnes: float = 22.0, at=(0.0, 0.0, 0.0), heading: float = 0.0, gap: float = GAP, timbers: float = .0) -> list:
    """Tools beside each other along +y, ``at`` = where the row begins, turned as one by ``heading`` degrees. ``tools`` = ids or (id, its choices).
    ``timbers`` = how high the beams under them are (``beams`` gives them)."""
    out, y = [], 0.0
    c, s = math.cos(math.radians(heading)), math.sin(math.radians(heading))
    for q in tools:
        i, own = (q, {}) if isinstance(q, str) else q
        pose = closed(i, own)
        _M, size = _laid(i, float(tonnes), tuple(sorted(own.items())), tuple(sorted(pose.items())), 0)
        y += size[1] / 2
        out.append(lying(i, tonnes, own, None, (at[0] + c * 0 - s * y, at[1] + s * 0 + c * y, at[2] + timbers), heading))
        y += size[1] / 2 + gap
    return out


def beams(row_: list, high: float = .10, wide: float = .10) -> list:
    """Two timbers under every tool of a row: [(middle, (long x, wide y, high z)), …], as boxes of wood."""
    out = []
    for a in row_:
        lo, hi = a.box()
        L, W = hi[0] - lo[0], hi[1] - lo[1]
        out += [(((lo[0] + hi[0]) / 2 + q * L * .27, (lo[1] + hi[1]) / 2, high / 2), (wide, W + .24, high)) for q in (1, -1)]
    return out
