"""The far shape (task 0836b): at most 300 triangles and one small picture, painted by looking at the near shape from four sides.

The picture holds the colours of everything but the paint; a second one is a mask – red: paint, green: how glossy, blue: which part of
the paint (cab, body, rear, crane) – so every far vehicle shows its own colours.
"""
from __future__ import annotations

import numpy as np
from mathutils.bvhtree import BVHTree

from . import looks
from .kit import Model, part, rbox, revolve                       # noqa: F401

LIMIT = 300
PX, MOST = 40.0, 900.0          # pixels a metre; a side of the picture has no more pixels than this (a crane of 30 m: fewer a metre)
EDGE = 2                        # pixels round each view that repeat its rim


def _tone(key):
    if key == "body":
        return (.03, .03, .03), 1.0, .8            # (its own colour shows only in the soft edge of the mask)
    if key == "tarp":
        return (.03, .03, .03), 1.0, .15
    if key in looks.GLASS or key in ("frit", "mirror"):
        return (.02, .024, .028), 0.0, 1.0
    if key == "plate":
        return (.7, .7, .68), 0.0, .3
    if key == "marking":
        return (.6, .6, .6), 0.0, .3
    if key == "rubber":
        return (.02, .02, .02), 0.0, 0.0
    return looks.PLAIN[key][0], 0.0, .3 if key in ("gloss", "chrome") else 0.0


def scale(lo, hi) -> float:
    return min(PX, MOST / float((np.asarray(hi) - lo).max()))


def picture(parts):
    """-> (colour, mask) as h x w x 3 bytes (colour in screen values), the views' places, the corner everything counts from, pixels a metre."""
    V = np.concatenate([p.V for p in parts])
    keys = sorted({(p.mat, p.zone) for p in parts})
    at = {k: i for i, k in enumerate(keys)}
    T, M, n = [], [], 0
    for p in parts:
        T.append(p.T + n)
        M.append(np.full(len(p.T), at[(p.mat, p.zone)]))
        n += len(p.V)
    T, M = np.concatenate(T), np.concatenate(M)
    tab = np.array([(*_tone(m)[0], *_tone(m)[1:], z / 8) for m, z in keys], float)
    cast = BVHTree.FromPolygons(V.tolist(), T.tolist()).ray_cast
    lo, hi = V.min(0) - .02, V.max(0) + .02
    px = scale(lo, hi)
    L, B, Z = (int(np.ceil((hi - lo)[c] * px)) for c in range(3))
    g = 2 * EDGE
    W, H = L + 2 * B + 3 * g, Z + B + 2 * g
    views = {"side": (EDGE, EDGE, L, Z, 0, 2, (0., -1., 0.)), "front": (L + g + EDGE, EDGE, B, Z, 1, 2, (-1., 0., 0.)),
             "back": (L + B + 2 * g + EDGE, EDGE, B, Z, 1, 2, (1., 0., 0.)), "top": (EDGE, Z + g + EDGE, L, B, 0, 1, (0., 0., -1.))}
    out = np.zeros((H, W, 6))
    for u0, v0, w, h, a, b, d in views.values():
        o = np.where(np.array(d) < 0, hi + 1, lo - 1).astype(float).tolist()
        ids = np.full((h, w), -1)
        for j in range(h):
            o[b] = lo[b] + (j + .5) / px
            for i in range(w):
                o[a] = lo[a] + (i + .5) / px
                f = cast(o, d)[2]
                if f is not None:
                    ids[j, i] = f
        c = np.where((ids >= 0)[..., None], tab[M[ids]], [.015, .015, .015, 0, 0, 0])
        out[v0 - EDGE:v0 + h + EDGE, u0 - EDGE:u0 + w + EDGE] = np.pad(c, ((EDGE, EDGE), (EDGE, EDGE), (0, 0)), "edge")
    col = np.where(out[..., :3] <= .0031308, out[..., :3] * 12.92, 1.055 * np.maximum(out[..., :3], 1e-9) ** (1 / 2.4) - .055)
    return (np.round(255 * np.clip(col, 0, 1)).astype(np.uint8), np.round(255 * out[..., 3:]).astype(np.uint8)), views, lo, px


def octagon(r: float) -> np.ndarray:
    """A wheel from far away: eight corners (x, z) about its middle, the flat side it stands on drawn down to the road (task 0888d: it hung 1 – 4 cm over it)."""
    a = np.radians(np.arange(8) * 45 + 22.5)
    C = r * np.stack([np.cos(a), np.sin(a)], 1)
    C[5:7, 1] = -r
    return C


def shell(m: Model, limit: int, wheel: float = 0.0):
    """The skin with very few triangles + boxes + eight-sided wheels -> corners (n, 3, 3) and their normals."""
    out, wheels = [], [(a, s) for a in m.axles for s in (1, -1)]
    room = limit - 12 * len(m.boxes) - sum(len(p.T) for p in m.far) - 28 * len(wheels)
    if room < 0 and wheels:                                  # many axles: a row of wheels as one block, its picture shows them apart
        rows, wheels = m.axles, []
        lo, hi = min(a.x - a.r for a in rows), max(a.x + a.r for a in rows)
        out += [(p.V[p.T], p.N[p.T]) for a in rows[:1] for s in (1, -1) for p in [rbox("w", "rubber", (hi - lo, a.w, 2 * a.r), ((lo + hi) / 2, s * a.y, a.r), 0, 0)]]
    if m.skin is not None:
        tol = .02
        while True:
            M = m.skin.solid.simplify(tol)
            if M.num_tri() <= room or tol > .4:
                break
            tol *= 1.12
        me = M.to_mesh64()
        V, T = np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)
        N = m.skin.normals(V)
        if m.warp is not None:
            V = m.warp(V)
        out.append((V[T], N[T]))
    out += [(p.V[p.T], p.N[p.T]) for p in m.far]
    for size, at in m.boxes:
        p = rbox("b", "body", size, at, 0, 0)
        out.append((p.V[p.T], p.N[p.T]))
    if wheel:                                                # one wheel about its own middle, the left one: no face on its inner side
        V = np.concatenate([p.V for p in m.parts])
        y0, y1 = V[:, 1].min(), V[:, 1].max()
        c = np.insert(octagon(wheel), 1, 0.0, axis=1)
        i, j = np.arange(8), (np.arange(8) + 1) % 8
        T = np.concatenate([np.stack([0 * i[1:-1], i[1:-1], i[2:]], 1), np.stack([i, 8 + i, 8 + j], 1), np.stack([i, 8 + j, j], 1)])
        q = part("w", "rubber", np.concatenate([c + [0, y1, 0], c + [0, y0, 0]]), T[:, ::-1], 50)
        out.append((q.V[q.T], q.N[q.T]))
    i = np.arange(8)
    j = (i + 1) % 8
    for a, s in wheels:
        c = np.insert(octagon(a.r), 1, 0.0, axis=1) + [a.x, 0.0, .98 * a.r]
        V = np.concatenate([c + [0, s * (a.y + a.w / 2), 0], c + [0, s * (a.y - a.w / 2), 0]])
        T = np.concatenate([np.stack([0 * i[1:-1], i[1:-1], i[2:]], 1), np.stack([i, 8 + i, 8 + j], 1), np.stack([i, 8 + j, j], 1), np.stack([0 * i[1:-1] + 8, i[2:] + 8, i[1:-1] + 8], 1)])
        q = part("w", "rubber", V, T if s < 0 else T[:, ::-1], 50)
        out.append((q.V[q.T], q.N[q.T]))
    return np.concatenate([a for a, _ in out]), np.concatenate([b for _, b in out])


def far(m: Model, parts, lamp_room: int, wheel: float = 0.0):
    """``wheel`` = the radius when it is one wheel. -> dict of arrays: points and normals of the corners, their places in the picture, the two pictures."""
    (col, msk), views, lo, px = picture(m.look or parts)
    P, N = shell(m, LIMIT - lamp_room, wheel)
    H, W = col.shape[:2]
    f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    k = (np.abs(f) * [1.0, 1.0, .8]).argmax(1)
    UV = np.empty((len(P), 3, 2))
    for name, mine in (("top", k == 2), ("side", k == 1), ("front", (k == 0) & (f[:, 0] > 0)), ("back", (k == 0) & (f[:, 0] <= 0))):
        u0, v0, w, h, a, b, _d = views[name]
        UV[mine] = np.stack([(u0 + np.clip((P[mine][..., a] - lo[a]) * px, 0, w)) / W, (v0 + np.clip((P[mine][..., b] - lo[b]) * px, 0, h)) / H], -1)
    return {"V": P.reshape(-1, 3), "N": N.reshape(-1, 3), "uv": UV.reshape(-1, 2), "colour": col, "mask": msk}
