"""A planned bridge as shapes (task 1035e). ``build(plan, detail)`` -> ``Built``: named meshes in the world's metres (what stands still and every piece that moves), how the
moving ones go with one slider 0 … 100 %, lamps, what stands on the ground, the free way under it. No Blender. The note: ``tasks/1035/e-API.md``."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import bridge_kinds
from . import bridge_members as B
from . import bridge_plan as BP
from . import follow_curve as FC

DETAILS = {"far": 0, "normal": 1, "near": 2}


@dataclass
class Motion:
    """How a piece goes: ``steps`` [(percent the bridge is open, degrees or m)], straight on between them. "ROTATE" about ``axis`` through ``at``, "SLIDE" along it, "STRETCH":
    a rope that hangs from ``at`` and grows ``per`` times what the piece ``by`` moves. ``on``: the piece it rides on ("" = the ground)."""
    part: str
    kind: str
    at: tuple
    axis: tuple
    steps: tuple
    on: str = ""
    words: str = ""
    by: str = ""
    per: float = 0.0

    def value(self, percent: float) -> float:
        """Its angle or way when the bridge is ``percent`` open: the same soft curve the app's joints follow."""
        return float(FC.smooth([tuple(q) for q in self.steps], False, 100.0)(percent)) if self.steps else 0.0


@dataclass
class Built:
    name: str
    plan: BP.Plan
    detail: str
    parts: dict = field(default_factory=dict)      # name -> co, loops, counts, mat, smooth, at, low, on
    motions: list = field(default_factory=list)
    lamps: list = field(default_factory=list)      # (x, y, z)
    stands: list = field(default_factory=list)     # {at, turn, half, thick, top, foot}: what touches the ground
    reason: str = ""

    @property
    def triangles(self) -> int:
        return int(sum((d["counts"] - 2).sum() for d in self.parts.values()))

    @property
    def materials(self) -> tuple:
        return B.MATS


class Work:
    """What a kind draws on: ``w.m(part)`` a mesh, ``w.z(x)`` the road's height, ``w.g(x)`` the lowest ground, ``w.move(…)``."""

    def __init__(self, p: BP.Plan, fine: int):
        self.p, self.fine = p, fine
        self.parts, self.motions, self.lamps, self.stands = {}, [], [], []

    def m(self, part: str = "fixed") -> B.Mesh:
        if part not in self.parts:
            self.parts[part] = B.Mesh(self.p.seed + 1 + len(self.parts), self.fine)
        return self.parts[part]

    def z(self, x):
        return self.p.road(x)

    def g(self, x, half=None) -> float:
        return float(self.p.low(x, half)[0])

    def bed(self, x) -> float:
        """The water's bed or the ground at ``x``, never over the water's top."""
        w = self.p.water(x)
        g = self.g(x)
        return min(g, w - 1.0) if w is not None else g

    def move(self, part, kind, at, axis, steps=(), on="", words="", by="", per=0.0):
        self.motions.append(Motion(part, kind, tuple(map(float, at)), tuple(map(float, axis)), tuple(tuple(map(float, s)) for s in steps), on, words, by, per))


def build(p: BP.Plan, detail: str = "near") -> Built:
    out = Built(p.name, p, detail, reason=p.reason)
    if p.reason:
        return out
    if detail not in DETAILS:
        raise ValueError(f"detail is one of {', '.join(DETAILS)}")
    w = Work(p, DETAILS[detail])
    bridge_kinds.module(p.kind).build(w)
    for k, m in w.parts.items():
        if m.V:
            d = m.data()
            d["co"] = p.world(d["co"])
            out.parts[k] = d
    for q in w.motions:
        if q.part not in out.parts and not any(o.on == q.part for o in w.motions):
            continue
        a = p.world(np.array([q.at]))[0]
        t, n = p.at(q.at[0])
        n = np.array([*n[0], 0.0])
        x = np.array([n[1], -n[0], 0.0])
        axis = x * q.axis[0] + n * q.axis[1] + np.array([0, 0, 1.0]) * q.axis[2]
        out.motions.append(Motion(q.part, q.kind, tuple(a), tuple(axis), q.steps, q.on, q.words, q.by, q.per))
    if w.lamps:
        out.lamps = [tuple(v) for v in p.world(np.array(w.lamps))]
    for s in w.stands:
        n = p.at(s["x"])[1]
        c = p.world(np.array([(s["x"], s.get("y", 0.0), 0.0)]))
        out.stands.append(dict(at=(float(c[0, 0]), float(c[0, 1])), turn=float(np.arctan2(-n[0, 0], n[0, 1])), half=s["half"], thick=s["thick"], top=s["top"], foot=s["foot"],
                               end=bool(s.get("end"))))
    return out


def posed(b: Built, percent: float) -> dict:
    """{part: its points when the bridge is ``percent`` open} (for tests, and for whoever has no joints)."""
    by = {q.part: q for q in b.motions}

    def place(part):
        q = by.get(part)
        if q is None:
            return np.eye(3), np.zeros(3)
        R0, t0 = place(q.on) if q.on else (np.eye(3), np.zeros(3))
        a, u, v = np.array(q.at), np.array(q.axis), q.value(percent)
        if q.by:
            v = 1.0 + q.per * by[q.by].value(percent)
        if q.kind == "SLIDE":
            R, t = np.eye(3), u * v
        elif q.kind == "STRETCH":
            R = np.diag([1.0, 1.0, v])
            t = a - R @ a
        else:
            c, s = np.cos(np.radians(v)), np.sin(np.radians(v))
            K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
            R = np.eye(3) + s * K + (1 - c) * K @ K
            t = a - R @ a
        return R0 @ R, R0 @ t + t0

    out = {}
    for k, d in b.parts.items():
        R, t = place(k)
        out[k] = d["co"] @ R.T + t
    return out


def free_way(b: Built, percent: float | None = None) -> tuple:
    """(free height over the water, free width) of the ships' way as it is drawn, open or closed; (0, 0) without ships."""
    p = b.plan
    o = p.ships
    if o is None:
        return 0.0, 0.0
    moves = p.spec.moves
    f, t = p.way(moves)
    c = 0.5 * (f + t)
    P = posed(b, (100.0 if moves else 0.0) if percent is None else percent)
    q0, n = p.at(c)
    u = np.array([n[0, 1], -n[0, 0]])
    lowest, left, right = np.inf, -np.inf, np.inf
    half = 0.5 * (t - f)
    for k, co in P.items():
        s = (co[:, :2] - q0[0]) @ u
        cn = b.parts[k]["counts"]
        starts = np.concatenate([[0], np.cumsum(cn)[:-1]])
        lo = b.parts[k]["loops"]
        s0, s1 = np.minimum.reduceat(s[lo], starts), np.maximum.reduceat(s[lo], starts)
        z0, z1 = np.minimum.reduceat(co[lo, 2], starts), np.maximum.reduceat(co[lo, 2], starts)
        over = (s1 > -half + 0.05) & (s0 < half - 0.05) & (z1 > o.level + 0.01)
        if over.any():
            lowest = min(lowest, float(z0[over].min()))
        wet = (z0 < o.level + 2.0) & (z1 > o.level - 1.0)
        a = wet & (s1 <= 0)
        c_ = wet & (s0 >= 0)
        left = max(left, float(s1[a].max())) if a.any() else left
        right = min(right, float(s0[c_].min())) if c_.any() else right
    return lowest - o.level, right - left
