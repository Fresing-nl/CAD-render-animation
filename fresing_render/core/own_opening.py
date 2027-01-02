"""1046c. A snapshot of one upright mesh. Local +Y goes into the wall, +Z is up.
Only triangle indices, positions in metres and face colours travel with the building.
"""
from __future__ import annotations

import re

import numpy as np

from .building import BuildingError
from .building_pieces import Mesh, WHAT

KINDS = ("window", "door", "balcony", "gate", "lamp")
FRONTS = {"-Y": (1, 0), "+X": (0, 1), "+Y": (-1, 0), "-X": (0, -1)}
LIMIT = 20000


def capture(kind, vertices, triangles, colours, front="auto", frame=.075, stretch="fixed"):
    v = np.asarray(vertices, float)
    if front == "auto":
        front = "-Y" if np.ptp(v[:, 0]) >= np.ptp(v[:, 1]) else "+X"
    x, y = FRONTS[front]
    v = v @ np.array([[x, -y, 0], [y, x, 0], [0, 0, 1]])
    v -= v.min(0)
    p = dict(kind=kind, front=front, size=v.max(0).tolist(), v=v.tolist(), t=triangles,
             colours=colours, frame=frame, stretch=stretch)
    return checked(p)


def checked(p):
    """Also check a file from the personal shelf before using its indices."""
    try:
        v, t = np.asarray(p["v"], float), np.asarray(p["t"])
        size = np.asarray(p["size"], float)
        if (p["kind"] in KINDS and p["front"] in FRONTS and p["stretch"] in ("fixed", "width", "height", "both")
                and 0 < len(t) <= LIMIT and t.shape == (len(t), 3) and t.dtype.kind in "iu"
                and v.shape == (len(v), 3) and len(v) <= 3*LIMIT and t.min() >= 0 and t.max() < len(v)
                and size.shape == (3,) and size.min() > .0001 and size.max() <= 30
                and np.allclose(v.min(0), 0) and np.allclose(v.max(0), size)
                and 0 <= p["frame"] <= 1 and isinstance(p["colours"], list) and len(p["colours"]) == len(t)
                and isinstance(p.get("name", ""), str)
                and all(re.fullmatch("#[0-9a-fA-F]{6}g?", c) for c in set(p["colours"]))):
            return dict(p, size=size.tolist())
    except (ValueError, KeyError, TypeError, IndexError, OverflowError):
        pass
    raise BuildingError("Use a solid upright mesh, up to 30 m and 20,000 triangles, with its face colours.")


def dimensions(p, w, h):
    a, _, b = p["size"]
    return (w if p["stretch"] in ("width", "both") else a,
            h if p["stretch"] in ("height", "both") else b)


def stretched(p, width, height):
    """Move the rigid end zones bodily. Only the interval between them scales."""
    v = np.array(p["v"], float)
    edge = p["frame"]
    for axis, target in zip((0, 2), dimensions(p, width, height)):
        old = p["size"][axis]
        if abs(old-target) < 1e-6:
            continue
        if min(old, target) <= 2*edge:
            raise BuildingError("This frame leaves no room to stretch the middle.")
        # Stretch wide clear spans first, keeping narrow beads, bars and mullions rigid.
        # A dense curved mesh may have no clear span. Its marked edges still stay put.
        pos = v[:, axis]
        ticks = np.unique(np.clip(np.r_[edge, pos, old-edge], edge, old-edge))
        spans = np.diff(ticks)
        free = np.where(spans > edge, spans, 0.)
        if free.sum() > max(0., old-target)+1e-6:
            factor = np.interp(pos, ticks, np.r_[0., np.cumsum(free)]/free.sum())
        else:
            factor = np.clip((pos-edge)/(old-2*edge), 0, 1)
        pos += (target-old)*factor
    return v


def twin(v, t):
    """Keep the outward skin and broad returns, including long, thin guard rails.

    Use a subset of the original triangles so both the live modifier and Light
    use the exact same points. A tiny snap grid would erase narrow mullions.
    """
    a, b, c = v[t].transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    area = np.linalg.norm(normals, axis=1)
    keep = (normals[:, 1] < -.25*area) | ((np.abs(normals[:, 1]) < .25*area) & (area > .06))
    if not keep.any():
        keep = normals[:, 1] > .25*area
    if not keep.any():
        keep[area.argmax()] = True
    return np.flatnonzero(keep)


def piece(p, w, h, light=False, surround=True, depth=.10):
    """Origin at bottom centre on outer wall. Projecting pieces meet it at their back."""
    kind = p["kind"]
    w, h = dimensions(p, w, h)
    v = stretched(p, w, h)
    t = np.asarray(p["t"])
    proud = kind in ("balcony", "lamp")
    v[:, 0] -= w/2
    v[:, 1] += -p["size"][1] if proud else depth
    m = Mesh()
    m.tag = WHAT[{"window": "frame", "lamp": "bell"}.get(kind, kind)]
    keep = twin(v, t)
    detail = np.ones(len(t), bool)
    detail[keep] = False
    for i in keep if light else range(len(t)):
        pts = v[t[i]].tolist()
        col = p["colours"][i]
        if col.endswith("g") and not detail[i]:
            # Use the building renderer's own glass and interior at the scale of this opening.
            m.face(pts, ("glass", "glass_home"), pane=[(x+w/2, z) for x, y, z in pts], window=(w, h, .41))
        else:
            m.face(pts, ("own_detail" if detail[i] else "own", col[:7]))
    if proud:
        return m
    # A Workshop already has solid jambs. A thin block skin needs four returns.
    a = w/2
    stone = ("own", "#c5bca9")
    if surround:
        m.tag = WHAT["reveal"]
        for x in (-a, a):
            m.box(x-.006, x+.006, 0, depth+.015, 0, h, ("own", "#8c8072"))
        m.box(-a, a, 0, depth+.015, h-.004, h+.003, stone)
        m.box(-a, a, 0, depth+.015, 0, .005, stone)
    m.tag = WHAT["lintel"]
    m.box(-a-.085, a+.085, -.028, .009, h, h+.095, stone)
    m.tag = WHAT["ledge"]
    if kind == "window":
        m.box(-a-.055, a+.055, -.085, depth+.025, -.065, 0, stone)
    else:
        m.box(-a, a, -.025, depth+.025, 0, .016, ("own", "#716e66"))
    return m


def snapshot(m, kind, **settings):
    """Make an example into the same triangles that picking a mesh would give."""
    triangles, colours = [], []
    start = 0
    for i, n in enumerate(m.N):
        for j in range(1, n-1):
            triangles.append([start, start+j, start+j+1])
            colours.append(m.looks[m.look[i]][1])
        start += n
    return capture(kind, m.V, triangles, colours, **settings)


def sample():
    """A two-light casement with a transom, used in the tour."""
    m = Mesh()
    paint, glass = ("own", "#ede0c5"), ("own", "#304957g")
    for x in (0, 1.285):
        m.box(x, x+.075, 0, .12, 0, 1.6, paint)
    for z in (0, 1.525, 1.14):
        m.box(.075, 1.285, 0, .12, z, z+.075, paint)
    m.box(.65, .71, .006, .11, .075, 1.14, paint)
    for x, end, z, top in ((.075, .65, .075, 1.14), (.71, 1.285, .075, 1.14), (.075, 1.285, 1.215, 1.525)):
        m.box(x, end, .057, .069, z, top, glass)
        for a in (x, end-.022):
            m.box(a, a+.022, .027, .063, z, top, ("own", "#36625a"))
        for a in (z, top-.022):
            m.box(x+.022, end-.022, .027, .063, a, a+.022, ("own", "#36625a"))
    return snapshot(m, "window")
