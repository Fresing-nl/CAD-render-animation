"""How far a coarse cab's outline is off the one at Normal (task 0883b, part 2): both are drawn as black shapes from all round, and every spot that is
inside one and outside the other is measured to the nearest edge.

    ~/venv/bin/python tools/cab_outline.py long_round:extra_high site:day      # both Traffic levels, from 10 sides
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SIDES = ((0, 3), (25, 3), (45, 3), (70, 3), (90, 3), (120, 3), (155, 3), (180, 3), (40, 25), (90, 40))     # (degrees round from the front, degrees up)
PX = .003
PIXEL = {"light": .010, "distant": .027}                                             # at 25 m and at 70 m (1920 pixels across, a 40 degree lens: task 0885)


def shape(parts, look, px=PX):
    """-> black where a part is, seen from ``look`` (far away); the places of its first pixel."""
    al, e = (math.radians(v) for v in look)
    right = np.array([-math.sin(al), math.cos(al), 0])
    up = np.array([-math.sin(e) * math.cos(al), -math.sin(e) * math.sin(al), math.cos(e)])
    im = Image.new("1", (1700, 1500))
    pen = ImageDraw.Draw(im)
    for p in parts:
        Q = np.stack([(p.V @ right + 2.55) / px, (p.V @ up + (.3 if e < .1 else 2.2)) / px], 1)[p.T].reshape(-1, 6)
        for q in np.unique(np.round(Q, 1), axis=0).tolist():
            pen.polygon(q, fill=1)
    return np.array(im)


def grown(M):
    G = M.copy()
    G[1:] |= M[:-1]
    G[:-1] |= M[1:]
    G[:, 1:] |= M[:, :-1]
    G[:, :-1] |= M[:, 1:]
    return G


def closed(M):
    """Without the pinholes between neighbours."""
    return ~grown(~grown(M))


def without_thin(M, k):
    """Without what is thinner than about 2 k pixels."""
    for f in (lambda q: ~grown(~q), grown):
        for _ in range(k):
            M = f(M)
    return M


def off(A, B, thin=0):
    """The farthest a spot that is only in one of them lies from the other -> (metres, row, column, True when the coarse one ``B`` reaches out)."""
    from mathutils.kdtree import KDTree
    worst = (0.0, 0, 0, False)
    for X, Y, out in ((A, B, False), (B, A, True)):
        X = without_thin(X, thin) if thin else X
        only = np.argwhere(X & ~Y)
        if not len(only):
            continue
        edge = np.argwhere(Y & grown(~Y))
        t = KDTree(len(edge))
        for i, (r, c) in enumerate(edge.tolist()):
            t.insert((r, c, 0), i)
        t.balance()
        rim = np.argwhere(X & ~Y & grown(~X | Y)) if len(only) > 20000 else only
        far = max(((t.find((r, c, 0))[2], r, c) for r, c in rim[::max(1, len(rim) // 20000)].tolist()))
        if far[0] * PX > worst[0]:
            worst = (far[0] * PX, far[1], far[2], out)
    return worst


UNDER = ("DAMPER", "INNER SHELL", "WHEEL HOUSE", "BOLT", "JOINT BACK", "CAB REAR", "CAB FRONT", "CAB SPRING", "CAB LOOM", "CAB LOCK", "CAB ROLL", "CAB HINGE", "CAB TILT", "ENGINE", "COOLER", "LOOM", "CAB MOUNT", "CAB SILL", "BUMPER IRON")        # stands behind the wheels, the chassis and the engine


def worst(near, coarse, sides=SIDES, pixel=.010):
    """``pixel`` = what one pixel of a film shows at the nearest distance of this level: a strip thinner than that is no outline. -> [(side, millimetres, (across, up) in metres, sticks out?, the parts at that spot)]"""
    near, coarse = ([p for p in q if not p.name.startswith(UNDER)] for q in (near, coarse))
    out = []
    for s in sides:
        m, r, c, o = off(closed(shape(near, s)), closed(shape(coarse, s)), int(pixel / PX / 2))
        who = sorted({p.name for p in (coarse if o else near) if shape([p], s)[max(0, r - 1):r + 2, max(0, c - 1):c + 2].any()}) if m > .004 else []
        out.append((s, round(m * 1000), (round(c * PX - 2.55, 2), round(r * PX - (.3 if s[1] < 6 else 2.2), 2)), o, who))
    return out


INSIDE = ("SEAT", "STEERING", "INNER SHELL", "BUNK", "DASHBOARD", "FLOOR", "INSTRUMENTS", "CURTAIN", "PILLOW", "ROOF SHELF", "DOOR LINING")


def slits(m, step=.010, deep=.10):
    """Where one looks past the glass and the sheet straight into the cab -> [(from where, the part, its place)]: a corner of a pane that got lost, a joint that opened."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V, T, names, n = [], [], [], 0
    for p in m.parts:
        V.append(p.V), T.append(p.T + n)
        n += len(p.V)
        names += [p.name] * len(p.T)
    tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())
    out, k = [], .7071
    views = {"front": ((1, 0), lambda a: (4, a), 1.2), "left": ((0, 1), lambda a: (a + .3, 4), 1.0), "right": ((0, -1), lambda a: (a + .3, -4), 1.0),
             "left corner": ((k, k), lambda a: (3 - a * k, 3 + a * k), 1.5), "right corner": ((k, -k), lambda a: (3 - a * k, -3 - a * k), 1.5)}
    for view, (d, at, w) in views.items():
        look = Vector((-d[0], -d[1], 0))
        for z in np.arange(1.1, m.roof, step):
            for a in np.arange(-w, w, step):
                hit = tree.ray_cast(Vector((*at(a), z)), look)
                if hit[0] and names[hit[2]].startswith(INSIDE) and (m.skin is None or m.skin.bvh.find_nearest(hit[0])[3] > deep):
                    out.append((view, names[hit[2]], tuple(round(v, 2) for v in hit[0])))
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import bpy  # noqa: F401
    from fresing_render.core.vehicles import cab_kit
    only = next((v for v in ("light", "distant") if v in sys.argv), "")
    for w in [v for v in sys.argv[1:] if ":" in v]:
        kind, size = w.split(":")
        near = cab_kit.cab(kind, size, "near").parts
        for level in [v for v in ("light", "distant") if not only or v == only]:
            m = cab_kit.cab(kind, size, level)
            print(kind, size, level, sum(len(p.T) for p in m.parts), "triangles")
            for s, mm, at, o, who in worst(near, m.parts, pixel=PIXEL[level]):
                print(f"   {s[0]:4d}° {s[1]:3d}° up: {mm:4d} mm at {at} {'sticks out' if o else 'missing'}: {', '.join(who)}")
