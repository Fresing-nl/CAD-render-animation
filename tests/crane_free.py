"""How far what hangs on a crane lies from everything else of it, measured on the drawn shapes (task 0883j): points all over the hanging pieces, at most
``STEP`` apart, against the triangles of the rest. A surface that passes through another gives about 0."""
from __future__ import annotations

import numpy as np

from fresing_render.core.vehicles import kit
from fresing_render.core.vehicles.cranes import _shape

STEP = .012
PIN = ("BOOM TIP", "PIN", "PIN KEEPER", "PIN BOLT", "GREASE NIPPLE")
HOLDS = {"SHACKLE": PIN, "SHACKLE EYE": PIN, "WINCH ROPE": ("WINCH ROPE", "ROPE SHEAVE", *PIN)}          # a piece on its own pin touches it
HOLDER = {"HOOK PEG", "PEG CLIP", "TOOL HOLDER", "HOLDER STRAP", "TOOL HOSE", "PARKED ROPE"}                            # and so does what holds it, and its own hoses
JOINT = {"KNUCKLE FORK", "KNUCKLE LINK", "KNUCKLE LEVER", "KNUCKLE HUB", "JIB ARM", "JIB HOLDER", "PIN", "PIN KEEPER", "PIN BOLT", "GREASE NIPPLE", "CYLINDER LUG", *HOLDER}


def points(p) -> np.ndarray:
    T = p.V[p.T]
    long = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1)
    out = []
    for n in np.unique(np.ceil(long / STEP).astype(int)):
        n = max(int(n), 1)
        g = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)]) / n
        out.append(np.einsum("gc,tcx->tgx", g, T[np.maximum(np.ceil(long / STEP).astype(int), 1) == n]).reshape(-1, 3))
    return np.unique(np.concatenate(out).round(4), axis=0)


def to_triangles(P, T) -> np.ndarray:
    """Each triangle's distance to the nearest of the points."""
    best = np.full(len(T), np.inf)
    for i in range(0, len(P), 256):
        p = P[i:i + 256, None]
        a, ab, ac = T[None, :, 0], (T[:, 1] - T[:, 0])[None], (T[:, 2] - T[:, 0])[None]
        d00, d01, d11 = (ab * ab).sum(2), (ab * ac).sum(2), (ac * ac).sum(2)
        ap = p - a
        d20, d21 = (ap * ab).sum(2), (ap * ac).sum(2)
        den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
        v, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
        inside = (v >= 0) & (w >= 0) & (v + w <= 1)
        flat = np.where(inside[..., None], ap - v[..., None] * ab - w[..., None] * ac, np.inf)
        d = (flat ** 2).sum(2)
        for q, e in ((T[:, 0], T[:, 1] - T[:, 0]), (T[:, 1], T[:, 2] - T[:, 1]), (T[:, 2], T[:, 0] - T[:, 2])):
            s = np.clip(((p - q[None]) * e[None]).sum(2) / np.maximum((e * e).sum(1), 1e-18)[None], 0, 1)
            d = np.minimum(d, ((p - q[None] - s[..., None] * e[None]) ** 2).sum(2))
        best = np.minimum(best, d.min(0))
    return np.sqrt(best)


def drawn(v, level="near", what="hung"):
    """(what hangs, the rest) or, ``what`` = "jib", (the jib's booms, the rest without its own joint) of one crane as pieces, in the crane's own axes."""
    with kit.at_level(level):
        w = _shape.Work(v.at(level, False))
        w.make()
    c, s = np.cos(w.p.turn), np.sin(w.p.turn)
    R, t, back = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]), np.array((0, w.p.side, 0)), np.array([-w.ahead, 0, 0])
    n = len(w.b.out) - len(w.lit) - len(w.arm)                         # first what stands on the frame, then the arm, then the lamps
    mark = {i for a, b in w.hung for i in range(a, b)} if what == "hung" else set(range(*w.jib_at))
    skip = {i for a, b in w.hung for i in range(a, b)} | {i for i, p in enumerate(w.arm) if p.name in JOINT} if what == "jib" else set()
    return [p.moved(R, t + back) for i, p in enumerate(w.arm) if i in mark], [p for i, p in enumerate(w.b.out) if i - n not in mark | skip]


def clearance(v, level="near", hung=None, rest=None, far=.08) -> list:
    """[(metres, hanging piece, the other one)], the nearest first; nothing nearer than ``far``: empty."""
    if hung is None:
        hung, rest = drawn(v, level)
    out = []
    for h in hung:
        P = None
        lo, hi = h.V.min(0) - far, h.V.max(0) + far
        for q in rest:
            if q.name in HOLDER or q.name in HOLDS.get(h.name, ()) or (q.V.max(0) < lo).any() or (q.V.min(0) > hi).any():
                continue
            T = q.V[q.T]
            T = T[(T.max(1) >= lo).all(1) & (T.min(1) <= hi).all(1)]
            if not len(T):
                continue
            P = points(h) if P is None else P
            near = P[(P >= T.min((0, 1)) - far).all(1) & (P <= T.max((0, 1)) + far).all(1)]
            if len(near):
                d = float(to_triangles(near, T).min())
                if d < far:
                    out.append((round(d, 4), h.name, q.name))
    return sorted(out)
