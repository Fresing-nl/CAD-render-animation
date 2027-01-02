"""Distance meshes (0885a, 1048a). Work on the actual baked Near triangles, after
sharing, posing, thinning and splitting. Keep a map back to their corners so a
crease, paint zone, lamp or suspension weight never has to be guessed.

The 0885a connected pieces are contracted only along their own edges. Every
corner stays in its original cell (diagonal 27 mm). A hard triangle budget
would lose the tips of mirrors, aerials and masts on the newer designs.
"""
from __future__ import annotations

import numpy as np

OFF = .027


def _islands(n, edges):
    """Smallest index reachable along the given edges, including isolated points."""
    own = np.arange(n)
    while True:
        low = own[edges].min(1)
        new = own.copy()
        for c in range(edges.shape[1]):
            np.minimum.at(new, edges[:, c], low)
        new = new[new]
        if (new == own).all():
            return own
        own = new


def _normal(V, T):
    return np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])


def fewer(a, *, measure=None):
    """A smaller copy of the arrays of a single baked part. No new points.
    The optional measurement is the largest actual corner displacement, in metres.
    """
    V, T, N = a["V"], a["T"], a["N"]
    n = len(V)
    # Keep every lamp face, plate and sprung link in place.
    fixed = np.zeros(n, bool)
    fixed[T[a["lamp"] != 0]] = True
    if "uv" in a:
        fixed |= (a["uv"] != 0).any(1)
    if "tie" in a:
        fixed[:] = True
    cell = np.floor(V / (OFF / np.sqrt(3))).astype(np.int64)
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    # A millimetre on a rolled edge can pull a dark normal right across a
    # large flat panel. Keep all three corners of long faces unchanged.
    long = np.square(V[E[:, 0]] - V[E[:, 1]]).sum(1) > .3 ** 2
    fixed[T[long.reshape(3, -1).any(0)]] = True
    E = E[(cell[E[:, 0]] == cell[E[:, 1]]).all(1) & ~fixed[E].any(1)]
    E = E[(N[E[:, 0]] * N[E[:, 1]]).sum(1) > .85]
    # Number points from the ground up. A tyre always retains its contact.
    order = np.argsort(V[:, 2], kind="stable")
    rank = np.empty(n, int)
    rank[order] = np.arange(n)
    to = order[_islands(n, rank[E])[rank]]
    before = _normal(V, T)
    # Reject a contraction that turns a face over or erases an entire island.
    # The image of each removed triangle must be a point or edge that
    # still exists. This also protects long, narrow projections such as
    # mirror arms, even when both ends touch something else.
    while True:
        mapped = to[T]
        keep = (mapped != np.roll(mapped, 1, axis=1)).all(1)
        live = np.zeros(n, bool)
        live[mapped[keep]] = True
        bad = ~live[mapped].all(1)
        if not keep.all():
            left = mapped[keep]
            prev = np.roll(left, 1, axis=1)
            edges = np.minimum(left, prev) * n + np.maximum(left, prev)
            lo, hi = mapped[~keep].min(1), mapped[~keep].max(1)
            bad[~keep] |= (lo != hi) & ~np.isin(lo * n + hi, edges)
        after = _normal(V, mapped[keep])
        dot = (before[keep] * after).sum(1)
        bad[keep] = (dot <= 0) | (dot < .75 * np.linalg.norm(before[keep], axis=1) * np.linalg.norm(after, axis=1))
        undo = np.zeros(n, bool)
        undo[mapped[bad]] = True
        reset = undo[to] & (to != np.arange(n))
        if not reset.any():
            break
        to[reset] = np.flatnonzero(reset)
    if measure is not None:
        measure.append(float(np.linalg.norm(V - V[to], axis=1).max(initial=0)))
    used, inv = np.unique(mapped[keep], return_inverse=True)
    out = {k: v[keep] if k in ("mat", "zone", "lamp") else v[used] for k, v in a.items() if k != "T"}
    out["T"] = inv.reshape(-1, 3).astype(T.dtype)
    return out


def add(data):
    """Keep the other level with Near, including in a single-level cab cache."""
    names = data["meta"]["names"]
    for key in list(data):
        if key.partition(":")[0] == "near":
            tag = "distant" + key[4:]
            data[tag] = fewer(data[key])
            names[tag] = names[key]
    return data
