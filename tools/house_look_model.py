"""Two plain test houses and a sample wall to show the looks for buildings on (task 1018b) – not the app's buildings: those
are drawn by task 1018c. They carry the attributes of ``tasks/1018/LOOKS-API.md`` and serve as its example.

Made up by numbers; no real building. Used by ``tools/house_look_sheet.py`` and ``tests/test_building_looks_blender.py``.
"""

from __future__ import annotations

import math

import bpy
import numpy as np


class Mesh:
    """Faces with their look, UVs in metres and what the looks read."""

    def __init__(self, number: float):
        self.number = number
        self.V, self.F, self.UV, self.M, self.H, self.D, self.P, self.W = [], [], [], [], [], [], [], []

    def face(self, pts, uvs, look, top=0.0, own=0.0, drip=None, pane=None, window=(0, 0, 0)):
        n = len(self.V)
        self.V += [tuple(p) for p in pts]
        self.F.append(tuple(range(n, n + len(pts))))
        self.UV += list(uvs)
        self.M.append(look)
        self.H.append((self.number, top, own))
        self.D += drip or [(0, 0, 0)] * len(pts)
        self.P += pane or [(0, 0, 0)] * len(pts)
        self.W.append(window)

    def box(self, frame, x0, x1, y0, y1, z0, z1, look, own=0.0, pane=False, along="x"):
        """A box in a wall's own axes (x along, y up, z out of the wall); u runs along the longer side."""
        O, X, Y, Z = frame
        at = lambda x, y, z: O + X * x + Y * y + Z * z
        w, h = x1 - x0, y1 - y0
        win = (w, h, own)
        sides = (((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)),
                 ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)), ((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)),
                 ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)))
        for q in sides:
            uv = [((p[1], p[0] + p[2]) if h > w and look[0] != "wall" else (p[0], p[1] + p[2])) for p in q]
            self.face([at(*p) for p in q], uv, look, top=99.0, own=own, window=win,
                      pane=[(p[0] - x0, p[1] - y0, 0) for p in q])

    def make(self, name, age, at=(0, 0, 0)):
        from fresing_render.blender import building_looks as L
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.V, [], self.F)
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", np.asarray(self.UV, np.float32).ravel())
        looks = list(dict.fromkeys(self.M))
        for f, c in looks:
            me.materials.append(L.material(f, c, age))
        me.polygons.foreach_set("material_index", np.asarray([looks.index(m) for m in self.M], np.int32))
        L.put(me, self.H, self.D, self.P, self.W)
        me.update()
        ob = bpy.data.objects.new(name, me)
        ob.location = at
        bpy.context.scene.collection.objects.link(ob)
        return ob


V = lambda *a: np.array(a, float)


def wall(m: Mesh, O, X, length, height, holes, looks, u0, out, own0):
    """One wall with its windows and doors. ``holes`` = (x, y, w, h, kind)."""
    Z = V(0, 0, 1)
    frame = (O, X, Z, out)
    at = lambda x, y, z=0.0: O + X * x + Z * y + out * z
    us = sorted({0.0, length} | {round(q, 4) for h in holes for q in (h[0] - .08, h[0], h[0] + h[2], h[0] + h[2] + .08)})
    vs = sorted({0.0, height} | {round(q, 4) for h in holes for q in (h[1], h[1] + h[3], max(h[1] - 1.2, 0))})
    for a, b in zip(us, us[1:]):
        for c, d in zip(vs, vs[1:]):
            mu, mv = (a + b) / 2, (c + d) / 2
            if any(h[0] < mu < h[0] + h[2] and h[1] < mv < h[1] + h[3] for h in holes):
                continue
            q = ((a, c), (b, c), (b, d), (a, d))
            drip = None
            for h in holes:
                if h[4] != "door" and h[0] - .08 <= mu <= h[0] + h[2] + .08 and h[1] - 1.2 < mv < h[1]:
                    drip = [((x - h[0] + .08) / (h[2] + .16), h[1] - y, 1) for x, y in q]
            m.face([at(*p) for p in q], [(u0 + x, y) for x, y in q], ("wall", looks["wall"]), top=height, drip=drip)
    dep = 0.13
    for i, (x, y, w, h, kind) in enumerate(holes):
        own = (own0 + i * 0.137) % 1.0
        for p, r in (((x, y), (x, y + h)), ((x + w, y + h), (x + w, y)), ((x, y + h), (x + w, y + h))):   # the reveal
            upright = p[0] == r[0]
            q = (at(*p), at(*r), at(*r, -dep), at(*p, -dep))
            uv = [(u0 + p[0], p[1]), (u0 + r[0], r[1]), (u0 + r[0] + (dep if upright else 0), r[1] + (0 if upright else dep)),
                  (u0 + p[0] + (dep if upright else 0), p[1] + (0 if upright else dep))]
            m.face(q, uv, ("wall", looks["wall"]), top=height)
        fr, f = ("frame", looks["frame"]), 0.065
        for b in ((x, x + f, y, y + h), (x + w - f, x + w, y, y + h), (x + f, x + w - f, y + h - f, y + h), (x + f, x + w - f, y, y + f)):
            m.box(frame, *b, -dep - .04, -dep + .045, fr, own)
        if kind == "door":
            m.box(frame, x + f, x + w - f, y + .02, y + h * .84, -dep - .03, -dep + .015, ("door", looks["door"]), own)
            glass = (x + f, x + w - f, y + h * .84 + .05, y + h - f)
            m.box(frame, x + f, x + w - f, y + h * .84, y + h * .84 + .05, -dep - .04, -dep + .04, fr, own)
            m.box(frame, x - .12, x + w + .12, y - .18, y, -.02, .38, ("sill", looks["sill"]), own)
        else:
            glass = (x + f, x + w - f, y + f, y + h - f)
            m.box(frame, x - .07, x + w + .07, y - .07, y, -dep, .055, ("sill", looks["sill"]), own)
            if kind != "shop":
                for b in ((x + w / 2 - .035, x + w / 2 + .035, y + f, y + h - f), (x + f, x + w / 2 - .035, y + h * .70, y + h * .70 + .045),
                          (x + w / 2 + .035, x + w - f, y + h * .70, y + h * .70 + .045)):
                    m.box(frame, *b, -dep - .035, -dep + .03, fr, own)
            if looks.get("shutter"):
                for a in (x - w / 2 - .02, x + w + .02):
                    m.box(frame, a, a + w / 2, y, y + h, .015, .055, ("shutter", looks["shutter"]), (own + a) % 1.0)
        q = ((glass[0], glass[2]), (glass[1], glass[2]), (glass[1], glass[3]), (glass[0], glass[3]))
        gl = looks.get("glass", "glass_home") if kind != "shop" else "glass_shop"
        m.face([at(*p, -dep - .01) for p in q], [(u0 + a, b) for a, b in q], ("glass", gl), top=height,
               pane=[(a - x, b - y, 0) for a, b in q], window=(w, h, own))


def house(name="house", at=(0, 0, 0), number=0.3, age="lived", w=8.0, d=9.0, eaves=5.5, pitch=42.0, storeys=2, bays=3,
          looks=None, shop=False, side=True):
    """A plain house, its front at -Y, the ridge along X."""
    looks = {"wall": "brick", "roof": "tiles_pan", "frame": "frame_timber white", "sill": "sill_stone", "door": "door_panel green",
             "gutter": "gutter zinc", "chimney": "brick", **(looks or {})}
    from fresing_render.core import building_looks as BL
    m = Mesh(number)
    X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
    sh = eaves / storeys
    step = w / bays
    front = []
    for s in range(storeys):
        for b in range(bays):
            cx = (b + .5) * step
            if s == 0 and b == (0 if bays < 4 else bays // 2):
                front.append((cx - .55, .18, 1.1, 2.55, "door"))
            elif shop and s == 0:
                front.append((cx - step * .42, .55, step * .84, 2.2, "shop"))
            else:
                front.append((cx - .6, s * sh + .95, 1.2, min(1.55, sh - 1.25), "window"))
    flank = [(c - .5, s * sh + 1.0, 1.0, min(1.45, sh - 1.3), "window") for s in range(storeys) for c in (d * .3, d * .7)] if side else []
    lookw = {k: v for k, v in looks.items()}
    wall(m, V(0, 0, 0), X, w, eaves, front, lookw, 0.0, -Y, number)
    wall(m, V(w, 0, 0), Y, d, eaves, flank, dict(lookw, shutter=None), w, X, number + .41)
    wall(m, V(w, d, 0), -X, w, eaves, [], lookw, w + d, Y, 0)
    wall(m, V(0, d, 0), -Y, d, eaves, flank, dict(lookw, shutter=None), 2 * w + d, -X, number + .77)
    rise = math.tan(math.radians(pitch)) * d / 2
    for x, u, s in ((w, w, 1), (0.0, 2 * w + d, -1)):                              # the gables
        p = (V(x, 0, eaves), V(x, d, eaves), V(x, d / 2, eaves + rise))
        uv = ((u, eaves), (u + d, eaves), (u + d / 2, eaves + rise))
        if s < 0:
            p, uv = (p[1], p[0], p[2]), ((u, eaves), (u + d, eaves), (u + d / 2, eaves + rise))
        m.face(p, uv, ("wall", looks["wall"]), top=eaves + rise)
    # the roof: two slabs with an overhang, the ridge, gutters, pipes, a chimney
    ov, vg, th = .38, .16, .11
    slope = math.radians(pitch)
    run = (d / 2 + ov) / math.cos(slope)
    ridge_z = eaves + rise + th / math.cos(slope)
    ridge = BL.ridge_of(looks["roof"])
    for s in (-1, 1):
        up = V(0, -s * math.cos(slope), math.sin(slope))
        n = V(0, s * math.sin(slope), math.cos(slope))
        foot = V(0, d / 2 + s * (d / 2 + ov), ridge_z - run * math.sin(slope))
        a, b = V(-vg, 0, 0), V(w + vg, 0, 0)
        q = [foot + a, foot + b, foot + b + up * run, foot + a + up * run]
        uv = [(-vg, 0), (w + vg, 0), (w + vg, run), (-vg, run)]
        if s > 0:
            q, uv = [q[1], q[0], q[3], q[2]], [(0, 0), (w + 2 * vg, 0), (w + 2 * vg, run), (0, run)]
        m.face(q, uv, ("roof", looks["roof"]), top=run)
        lo = [p - n * th for p in q]
        m.face(lo[::-1], uv[::-1], ("beam", looks.get("eaves", "beam natural")), top=99)
        for i, j in ((0, 1), (1, 2), (3, 0)):
            ln = float(np.linalg.norm(q[j] - q[i]))
            m.face([lo[i], lo[j], q[j], q[i]], [(0, 0), (ln, 0), (ln, th), (0, th)],
                   ("ridge", ridge) if looks["roof"].split()[0] != "reed" else ("roof", looks["roof"]), top=99)
        # gutter: half a round, 0.13 m
        c = foot + V(0, s * .055, -.035)
        ring = [c + V(0, .065 * math.cos(t), -.065 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]
        for i in range(6):
            p0, p1 = (ring[i], ring[i + 1])
            m.face([p0 + a, p1 + a, p1 + b, p0 + b], [(0, i * .03), (0, i * .03 + .03), (w, i * .03 + .03), (w, i * .03)], ("gutter", looks["gutter"]), top=99)
    ring = [V(0, d / 2 + .13 * math.cos(t), ridge_z - .075 + .13 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]
    for i in range(6):
        p0, p1 = ring[i], ring[i + 1]
        m.face([p0 + V(-vg, 0, 0), p1 + V(-vg, 0, 0), p1 + V(w + vg, 0, 0), p0 + V(w + vg, 0, 0)][::-1],
               [(0, i * .07), (0, i * .07 + .07), (w, i * .07 + .07), (w, i * .07)][::-1], ("ridge", ridge), top=99)
    pipe = V(w - .16, -.075, 0)
    ring = [pipe + V(.04 * math.cos(t), .04 * math.sin(t), 0) for t in np.linspace(0, 2 * math.pi, 9)]
    for i in range(8):
        m.face([ring[i], ring[i + 1], ring[i + 1] + V(0, 0, eaves), ring[i] + V(0, 0, eaves)],
               [(0, i * .03), (0, i * .03 + .03), (eaves, i * .03 + .03), (eaves, i * .03)], ("gutter", looks["gutter"]), top=99)
    fr = (V(w * .78, d / 2 - .1, 0), X, Z, -Y)
    m.box(fr, 0, .75, eaves + rise * .6, ridge_z + 1.0, -.25, .30, ("wall", looks["chimney"]), .3)
    m.box(fr, -.05, .80, ridge_z + 1.0, ridge_z + 1.09, -.30, .35, ("sill", "concrete"), .3)
    return m.make(name, age, at)


def sample(name, field, choice, at=(0, 0, 0), size=(3.0, 2.0), number=0.37, age="lived", slope=0.0, drip=False):
    """One look on a flat piece: a wall, or a roof at a slope in degrees."""
    w, h = size
    m = Mesh(number)
    s = math.radians(slope or 90.0)
    up = V(0, math.cos(s), math.sin(s))
    q = ((0, 0), (w, 0), (w, h), (0, h))
    if field in ("door", "shutter"):
        n = 3 if field == "door" else 4
        lw, lh = (1.0, h * .98) if field == "door" else (.55, h * .8)
        for i in range(n):
            m.box((V((i + .5) * w / n - lw / 2, 0, 0), V(1, 0, 0), up, V(0, -1, 0)), 0, lw, .02, lh, 0, .05, (field, choice), i * .31)
    elif field in ("frame", "beam", "gutter", "ridge", "sill"):
        for i in range(5):
            m.box((V(0, 0, 0), V(1, 0, 0), up, V(0, -1, 0)), 0, w, .1 + i * h / 5, .1 + i * h / 5 + h / 7, 0, .1, (field, choice), i * .23)
    else:
        m.face([V(x, 0, 0) + up * y for x, y in q], q, (field, choice), top=h if field == "wall" else h,
               drip=[(x / w, h - y, 1) for x, y in q] if drip else None, pane=[(x, y, 0) for x, y in q], window=(w, h, number))
    return m.make(name, age, at)
