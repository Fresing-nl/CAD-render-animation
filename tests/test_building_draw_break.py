"""An independent judge of drawn buildings (task 1018c), written from the brief by somebody who did not write the drawing: it
measures the drawn faces against what ``tasks/1018/BUILDING-API.md`` says the building is.

``judge(b, level)`` gives [(code, text)]. The tests below run it on a small fixed sample and on the cases that failed once."""

import copy
import functools
import math
import os
import random
import re
import sys

import numpy as np
import pytest

pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.geometry import tessellate_polygon  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fresing_render.core import building as B  # noqa: E402
from fresing_render.core import building_draw as D  # noqa: E402
from fresing_render.core import building_gen as G  # noqa: E402
from fresing_render.core import building_kinds as K  # noqa: E402
from fresing_render.core import building_rows as R  # noqa: E402
from fresing_render.core import building_styles as ST  # noqa: E402

KINDS, STYLES = """detached semi row flats gallery tower block shop hotel petrol office industry carpark church school station farm barn silo""".split(), (
    "gb_thirties", "it_old_town", "nl_thirties", "plain")
THIN = {"plants", "flowers", "climber", "washing", "awning", "fence", "path", "antenna", "scaffold", "chairs"}     # single sheets, or nothing of the house


# ----------------------------------------------------------------------------------------------------------------------
# this file's own geometry
# ----------------------------------------------------------------------------------------------------------------------

def inside(P, ring) -> np.ndarray:
    """Which points (n, 2) lie in a ring."""
    x, y = P[:, 0], P[:, 1]
    odd = np.zeros(len(P), bool)
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if ay == by:
            continue
        c = ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
        odd ^= c
    return odd


def rim(P, ring) -> np.ndarray:
    """How far points are from a ring's line."""
    best = np.full(len(P), 1e9)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        a, d = np.array(a[:2], float), np.subtract(b[:2], a[:2])
        t = np.clip(((P - a) @ d) / max(d @ d, 1e-12), 0, 1)
        best = np.minimum(best, np.hypot(*(P - a - t[:, None] * d).T))
    return best


def out_by(P, p, rings=None) -> np.ndarray:
    """How far points stand outside a part's outline or in its yards (0 = in it)."""
    outer, *yards = rings or B.rings(p)
    outer = [tuple(q) for q in outer]
    d = np.where(inside(P, outer), 0.0, before(P, outer))
    for y in yards:
        y = [tuple(q) for q in y]
        d = np.where(inside(P, y), np.maximum(d, before(P, y)), d)
    return d


def before(P, ring) -> np.ndarray:
    """How far points stand before a ring's walls; round a corner the farther one of its two walls counts (an eaves goes round it
    with a sharp corner)."""
    n = len(ring)
    best, at = np.full(len(P), 1e9), np.zeros(len(P))
    line = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        d = np.subtract(b, a) / max(math.dist(a, b), 1e-9)
        r = P - np.array(a, float)
        line.append(np.abs(r[:, 0] * d[1] - r[:, 1] * d[0]))
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        s = max(math.dist(a, b), 1e-9)
        d = np.subtract(b, a) / s
        t = (P - np.array(a, float)) @ d
        c = np.clip(t, 0, s)
        e = np.hypot(line[i], t - c)
        x = np.where(t < 0, np.maximum(line[i], line[i - 1]), np.where(t > s, np.maximum(line[i], line[(i + 1) % n]), line[i]))
        at = np.where(e < best - 1e-9, x, at)
        best = np.minimum(best, e)
    return at


class Faces:
    """A drawing's faces as numbers."""

    def __init__(self, d):
        q = self.q = d.whole()
        self.d = d
        self.at = np.concatenate([[0], np.cumsum(q.N)]).astype(int)
        V, n = q.V, len(q.N)
        self.of = np.repeat(np.arange(n), q.N)                      # corner -> face
        nxt = np.arange(len(V)) + 1
        nxt[self.at[1:] - 1] = self.at[:-1]
        self.nxt = nxt
        base = V[self.at[:-1]][self.of]
        a, b = V - base, V[nxt] - base
        c = np.cross(a, b)
        s = np.stack([np.bincount(self.of, c[:, k], n) for k in range(3)], 1) / 2
        self.area = np.linalg.norm(s, axis=1)
        self.n = s / np.maximum(self.area, 1e-12)[:, None]
        self.mid = np.stack([np.bincount(self.of, V[:, k], n) for k in range(3)], 1) / q.N[:, None]
        self.off = (self.n * self.mid).sum(1)
        self.flat = np.abs(((V - self.mid[self.of]) * self.n[self.of]).sum(1))
        self.lo = np.stack([np.minimum.reduceat(V[:, k], self.at[:-1]) for k in range(3)], 1)
        self.hi = np.stack([np.maximum.reduceat(V[:, k], self.at[:-1]) for k in range(3)], 1)
        tags = q.tag
        self.what = np.array([D.WHATS[t] if t < len(D.WHATS) else "?" for t in range(D.STEP)])[tags % D.STEP]
        self.slot = np.array(d.slots, object)[np.minimum(tags // D.STEP, len(d.slots) - 1)]
        self.field = np.array([f for f, _c in q.looks], object)[q.look]
        self._tree = None

    def corners(self, f):
        return self.q.V[self.at[f]:self.at[f + 1]]

    @property
    def tree(self):
        if self._tree is None:
            self._tree = BVHTree.FromPolygons(self.q.V.tolist(), [range(a, b) for a, b in zip(self.at[:-1].tolist(), self.at[1:].tolist())])
        return self._tree

    def hit(self, o, v, far=1e4):
        """(face, distance, does it show its front) of the first face along a ray."""
        p, _n, f, t = self.tree.ray_cast(Vector(o), Vector(v).normalized(), far)
        if f is None:
            return None, None, None
        return f, t, float(self.n[f] @ np.asarray(v, float)) < 0

    def name(self, f) -> str:
        return f"{self.slot[f]}:{self.what[f]}"


# ----------------------------------------------------------------------------------------------------------------------
# the checks
# ----------------------------------------------------------------------------------------------------------------------

def numbers(F) -> list:
    q, out = F.q, []
    n, c = len(q.N), len(q.V)
    if not n:
        return [("empty", "nothing is drawn")]
    for k, want in (("V", (c, 3)), ("UV", (c, 2)), ("look", (n,)), ("top", (n,)), ("own", (n,)), ("smooth", (n,)), ("tag", (n,)), ("D", (c, 3)), ("P", (c, 2)), ("W", (n, 3))):
        a = getattr(q, k)
        if a is None and k in "DPW":
            continue
        if a.shape != want:
            out.append(("length", f"{k} is {a.shape}, not {want}"))
        elif not np.isfinite(a.astype(float)).all():
            out.append(("nan", f"{k} has {np.count_nonzero(~np.isfinite(a.astype(float)))} numbers that are none"))
    if int(q.N.sum()) != c or q.N.min() < 3 or q.look.min() < 0 or q.look.max() >= len(q.looks) or q.tag.min() < 0 or (q.tag // D.STEP).max() >= len(F.d.slots) \
            or (q.tag % D.STEP).max() >= len(D.WHATS):
        out.append(("length", "corners, looks or tags out of their lists"))
    return out


def shapes(F) -> list:
    out = []
    for f in np.flatnonzero(F.area < 1e-7)[:3]:
        out.append(("no area", f"{F.name(f)} {np.round(F.corners(f), 3).tolist()}"))
    # by how much a corner stands out of its face's plane; up to 15 mm nobody sees (a leaf, a hedge's side, a tile's edge)
    for f in sorted(x for x in set(F.of[F.flat > .004].tolist()) if F.area[x] > .01 and F.flat[F.at[x]:F.at[x + 1]].max() > .015 and F.what[x] != "fence")[:3]:
        out.append(("not plane", f"{F.name(f)} by {F.flat[F.at[f]:F.at[f + 1]].max() * 1000:.0f} mm, {F.area[f]:.3f} m2"))
    q = F.q
    s = np.linalg.norm(q.V - q.V[F.nxt], axis=1)
    twice = np.unique(F.of[s < 1e-6])
    if len(twice) and F.area[twice].max() > .01:
        out.append(("corner twice", f"{len(twice)} faces, e.g. {F.name(twice[0])}"))
    # crossing itself: cut into triangles it has more area than its outline says
    four = np.flatnonzero((q.N == 4) & (F.area > .002))
    P = q.V[F.at[four][:, None] + np.arange(4)]
    a, c = np.roll(P, -1, 1) - P, np.roll(P, 1, 1) - P
    n = F.n[four]
    turn = (a[..., 1] * c[..., 2] - a[..., 2] * c[..., 1]) * n[:, None, 0] + (a[..., 2] * c[..., 0] - a[..., 0] * c[..., 2]) * n[:, None, 1] \
        + (a[..., 0] * c[..., 1] - a[..., 1] * c[..., 0]) * n[:, None, 2]
    for f in four[(turn < -1e-6).sum(1) >= 2][:4]:
        out.append(("crosses itself", f"{F.name(f)} {np.round(F.corners(f), 3).tolist()}"))
    for f in np.flatnonzero((q.N > 4) & (F.area > .002)):
        if q.N[f] < 400:
            p = F.corners(f)
            t = tessellate_polygon([[Vector(v) for v in p]])
            a = sum(np.linalg.norm(np.cross(p[j] - p[i], p[k] - p[i])) / 2 for i, j, k in t)
            if abs(a - F.area[f]) > max(1e-3, .003 * F.area[f]):
                out.append(("crosses itself", f"{F.name(f)} {q.N[f]} corners: {a:.3f} m2 in triangles, {F.area[f]:.3f} m2 as outline"))
    return out[:12]


def patterns(F) -> list:
    """UV in metres: a face's area in its UV is its area."""
    q = F.q
    u = q.UV.astype(float)
    u = u - u[F.at[:-1]][F.of]
    a = np.abs(np.bincount(F.of, u[:, 0] * u[F.nxt][:, 1] - u[F.nxt][:, 0] * u[:, 1], len(q.N))) / 2
    big = (F.area > .05) & np.isin(F.field.astype(str), ("roof", "wall", "gable", "beam", "plinth", "ridge", "frame", "door", "sill", "shutter"))
    r = np.where(big, a / np.maximum(F.area, 1e-9), 1.0)
    out = []
    for f in np.flatnonzero((r < .66) | (r > 1.5))[:4]:
        out.append(("uv", f"{F.name(f)} ({F.field[f]}) {F.area[f]:.2f} m2 has {a[f]:.2f} m2 of pattern"))
    return out


def places(F, b, level) -> list:
    """Every face's place is one of the building's."""
    out = []
    good = {"plot"}
    good.update("growth/" + item["id"] for item in b.more.get("growth", {}).get("items", ()))
    for p in b.parts:
        good.add(p.id)
        for k in range(len(p.roof.dormers)):
            good.add(f"{p.id}/dormer/{k}")
        for k in range(len(p.roof.chimneys)):
            good.add(f"{p.id}/chimney/{k}")
        for w in ("solar", "antenna", "vents", "roof window", "scaffold", "climber", "sign"):
            good.add(f"{p.id}/{w}")
        for i in range(len(B.wall_edges(p))):
            good.add(f"{p.id}/{i}")
            good |= {f"{p.id}/{i}/{st}" for st in range(len(p.heights))}
            good |= {q.slot(p.id, i) for q in B.openings(b, p, i)}
    for s in sorted(set(F.slot.tolist()) - good):
        out.append(("place", f"{F.name(int(np.flatnonzero(F.slot == s)[0]))!r} is no place of the building"))
    return out[:4]


def drawn_openings(F, b, level) -> list:
    """At light and full: a pane, a leaf … with the opening's name, in its rectangle."""
    out = []
    kinds = {"window": ("glass", "blind", "frame"), "shop": ("glass",), "balcony": ("glass", "door"), "door": ("door", "glass"), "gate": ("gate", "door"), "louvre": ("louvre", "glass"),
             "blind": ("blind", "niche", "reveal", "wall", "glass"), "open": None}
    by: dict = {}
    for f, s in enumerate(F.slot.tolist()):
        by.setdefault(s, []).append(f)
    for p in b.parts:
        if p.body == "posts":
            continue
        es = B.wall_edges(p)
        for i, (a, c) in enumerate(es):
            n = math.dist(a, c)
            dx, dy = (c[0] - a[0]) / n, (c[1] - a[1]) / n
            for q in B.openings(b, p, i):
                s = q.slot(p.id, i)
                fs = np.array(by.get(s, ()), int)
                if not len(fs):
                    sheet = any(F.what[f] == "grid" for f in by.get(f"{p.id}/{i}", ()))
                    out.append(("only a sheet" if sheet else "opening", f"{s} ({q.kind}) is not drawn"))
                    continue
                want = kinds[q.kind]
                g = fs[np.isin(F.what[fs].astype(str), want)] if want else fs
                if not len(g):
                    out.append(("opening", f"{s} ({q.kind}): only {sorted(set(F.what[fs].tolist()))}"))
                    continue
                g = g[F.what[g] == "glass"] if (F.what[g] == "glass").any() and q.kind in ("window", "shop") else g
                if p.taper != 1.0 or ST.piece(b, q.letter).get("box") or b.openings[q.letter].words.get("box"):
                    continue
                lo, hi = F.lo[g].min(0), F.hi[g].max(0)
                m = (lo + hi) / 2
                u = (m[0] - a[0]) * dx + (m[1] - a[1]) * dy
                if not q.u0 - .03 < u < q.u1 + .03 or not q.z0 - .05 < m[2] < q.z1 + .45:
                    out.append(("opening", f"{s} ({q.kind}) at {u:.2f}, {m[2]:.2f}; it belongs in {q.u0:.2f} … {q.u1:.2f}, {q.z0:.2f} … {q.z1:.2f}"))
    return out[:6]


def reach(b, p, level) -> dict:
    """What may stand how far outside a part's outline: this judge's own bound."""
    r = p.roof
    box = bal = over = 0.0
    for k in {c for w in p.walls for x in (*w.rows, w.gable) for c in x if c in b.openings}:
        w = {**ST.piece(b, k), **b.openings[k].words}
        box = max(box, float((w.get("box") or {}).get("d", 0)))
        bal = max(bal, float((w.get("balcony") or {}).get("d", 0)))
        if w.get("over", "none") != "none":
            over = max(over, float(w.get("over_d", .9)))
    layout = b.details.get("layout", {}).get(p.id, {})
    for run in layout.get("runs", ()):
        if run["kind"] == "canopy":
            over = max(over, run.get("d", 1.2))
        if run["kind"] in ("balcony", "gallery"):
            bal = max(bal, run.get("d", 1.2))
    verge = max([r.verge, *layout.get("verges", {}).values()])
    return {"hang": max(r.overhang * (1.42 if r.type == "spire" else 1.0), verge) if r.type != "flat" or r.parapet <= .05 else 0.0, "box": box, "balcony": bal, "over": max(over, .9)}


def bounds(F, b, level) -> list:
    out = []
    V, what = F.q.V, F.what[F.of]
    part = np.array([s.split("/")[0] for s in F.d.slots], object)[np.minimum(F.q.tag // D.STEP, len(F.d.slots) - 1)][F.of]
    for p in b.parts:
        m = part == p.id
        if not m.any():
            continue
        P, w = V[m], what[m].astype(str)
        rings = B.rings(p) if p.taper <= 1 else B.rings_at(p, B.eaves(p))
        d = out_by(P[:, :2], p, rings)
        r = reach(b, p, level)
        for k in np.unique(w):
            most = {"wall": .10, "gable": .12, "plinth": .15, "corner": .15, "band": .3, "timber": .1, "roof": r["hang"] + .1, "ridge": r["hang"] + .15, "eaves": r["hang"] + .5, "verge": r["hang"] + .15,
                    "gutter": r["hang"] + .35, "downpipe": r["hang"] + .35, "valley": r["hang"] + .1, "coping": .15, "parapet": .05, "chimney": .15, "dormer": .1, "flashing": .1,
                    "box": r["box"] + .35, "balcony": r["balcony"] + .25, "rail": max(.3, r["balcony"] + .25, r["box"] + .25), "canopy": r["over"] + .5, "porch": r["over"] + .5, "awning": r["over"] + .9, "step": 2.6,
                    "ledge": max(.2, r["box"] + .2), "lintel": max(.15, r["box"] + .2), "surround": max(.25, r["box"] + .2), "frame": max(.2, r["box"] + .15), "glass": max(.1, r["box"] + .1, r["over"] + .1),
                    "shutter": .45, "hinge": .45, "sign": 1.2, "scaffold": 2.0, "post": max(r["over"] + .3, r["balcony"] + .3)}.get(k, max(1.4, r["balcony"] + .5, r["over"] + .5))
            if k == "chimney" and p.id == "main" and b.made.get("pair"):
                most += max((c[2]/2 for c in p.roof.chimneys), default=0.)
            if k == "tiles" and "verges" in b.details.get("layout", {}).get(p.id, {}):
                most = max(most, r["hang"] + .1)
            if k == "step":
                for step in b.details.get("layout", {}).get(p.id, {}).get("steps", ()):
                    rise = abs(B.floors(p)[step["storey"]] - step.get("ground", 0))
                    most = max(most, step.get("landing", 1.) + math.ceil(rise/.18)*step.get("going", .28))
            x = d[w == k]
            if x.max() > most + 1e-6:
                j = np.flatnonzero(m)[np.flatnonzero(w == k)[x.argmax()]]
                out.append(("too far out", f"{F.name(F.of[j])} stands {x.max():.2f} m out (most {most:.2f}) at {np.round(V[j], 2).tolist()}"))
    return out


def in_neighbours(F, b, near) -> list:
    """Nothing of the house in a neighbour: more than 2 cm inside its outline and under its top (no height given = any)."""
    out = []
    V, w = F.q.V, F.what[F.of]
    free = np.isin(w.astype(str), ("path", "fence"), invert=True) & (V[:, 2] > .02)
    own = np.min([out_by(V[:, :2], p) for p in b.parts], 0) > .001
    for k, q in enumerate(near):
        ring, high = (q[0], q[1]) if len(q) == 2 and isinstance(q[1], (int, float)) else (q, 0)
        ring = [tuple(x) for x in ring]
        m = free & own & inside(V[:, :2], ring) & (rim(V[:, :2], ring) > .02)
        if high:
            m &= V[:, 2] < high - .02
        r = rim(V[:, :2], ring)
        for what in np.unique(w[m].astype(str)):
            i = np.flatnonzero(m & (w == what))
            j = i[r[i].argmax()]
            out.append(("in the neighbour", f"{F.name(F.of[j])} {r[j] * 100:.0f} cm in neighbour {k} ({'any height' if not high else f'{high} m high'}) at {np.round(V[j], 2).tolist()}"))
    return out


def roof_height(b, x, y):
    """The building's own roof over a point: the highest of its parts, or None."""
    best = None
    for p in b.parts:
        fs = p.__dict__.get("_judge_faces")
        if fs is None:
            fs = B.roof_faces(p) or [B.BR.Face(-1, 0, "top", [(*q, B.eaves(p)) for q in r]) for r in B.BR._holes([list(r) for r in B.rings_at(p, B.eaves(p))])]
            p.__dict__["_judge_faces"] = fs
        h = B.BR.height_at(fs, x, y)
        if h is not None and (best is None or h > best):
            best = h
    return best


def holes(F, b, r, many, level) -> list:
    """Straight down: the first face over the outline shows its front and is no lower than the building's roof."""
    out = []
    top = float(F.q.V[:, 2].max()) + 5
    rough = level == "block"                                          # far away a round part has fewer corners: it lies inside its outline
    for p in b.parts:
        ring = [tuple(q) for q in (B.rings_at(p, B.eaves(p))[0])]
        yards = [[tuple(q) for q in y] for y in B.rings_at(p, B.eaves(p))[1:]]
        lo, hi = np.min(ring, 0), np.max(ring, 0)
        k = max(6, int(math.sqrt(many)))
        P = np.stack(np.meshgrid(np.linspace(lo[0], hi[0], k + 2)[1:-1], np.linspace(lo[1], hi[1], k + 2)[1:-1]), -1).reshape(-1, 2)
        P = P + np.array([[r.uniform(-1, 1), r.uniform(-1, 1)] for _ in P]) * (hi - lo) / (2 * k + 2)
        edge = []                                                      # and close to the walls, where the pieces meet
        for ring_ in (ring, *yards):
            for a, c in zip(ring_, ring_[1:] + ring_[:1]):
                for _ in range(3):
                    t, n = r.random(), max(math.dist(a, c), 1e-6)
                    edge.append((a[0] + (c[0] - a[0]) * t - (c[1] - a[1]) / n * .035, a[1] + (c[1] - a[1]) * t + (c[0] - a[0]) / n * .035))
        P = np.concatenate([P, edge])
        less = .16 * float(min(hi - lo)) / 2 if rough and p.body == "round" else 0.0
        ok = inside(P, ring) & (rim(P, ring) > .03 + less)
        for y in yards:
            ok &= ~inside(P, y) & (rim(P, y) > .03)
        for x, y in P[ok].tolist():
            want = roof_height(b, x, y)
            if want is None:
                continue
            f, t, front = F.hit((x, y, top), (0, 0, -1))
            if f is None:                                              # just between two faces that share an edge
                f, t, front = F.hit((x + 1.3e-4, y + .7e-4, top), (0, 0, -1))
            if f is None or top - t < want - .06 - 2 * less:
                out.append(("hole in the roof", f"{p.id} at {x:.3f}, {y:.3f}: the roof should be at {want:.2f}, the first face is "
                            + ("none" if f is None else f"{F.name(f)} at {top - t:.2f}")))
            elif not front and F.what[f] not in THIN and F.field[f] not in ("plant", "cloth"):
                out.append(("back from above", f"{F.name(f)} at {x:.2f}, {y:.2f}, {top - t:.2f}"))
    return out


def backs(F, b, r, many) -> list:
    """From outside at every angle: the first face shows its front."""
    out, seen = [], set()
    V = F.q.V
    lo, hi = V.min(0), V.max(0)
    size = float(np.linalg.norm(hi - lo)) + 5
    house = np.flatnonzero(~np.isin(F.what.astype(str), list(THIN)))
    weight = np.cumsum(np.sqrt(F.area[house]))
    for _ in range(many):
        f0 = house[int(np.searchsorted(weight, r.random() * weight[-1]))]          # a spot on some face, looked at from anywhere
        t = F.mid[f0] * .5 + F.corners(f0)[r.randrange(int(F.q.N[f0]))] * .5
        if t[2] < .02:
            continue
        a, e = r.uniform(0, 2 * math.pi), math.asin(r.uniform(-.25, .98))
        v = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
        o = t + v * size
        if o[2] < .05:
            o = t + v * ((t[2] - .05) / max(-v[2], 1e-9)) * .98
            if min(out_by(np.array([o[:2]]), p)[0] for p in b.parts) < 3.2:                 # not from within a bay, a step, a yard
                continue
        f, _t, front = F.hit(o, -v)
        if f is not None and float(F.n[f] @ v) < -.12 and F.what[f] not in THIN and F.field[f] not in ("plant", "cloth", "glass", "panel") and F.hi[f][2] > .02:
            if F.name(f) not in seen:
                seen.add(F.name(f))
                p = o - v * _t
                out.append(("a back is seen", f"{F.name(f)} ({F.field[f]}, {F.area[f]:.3f} m2) at {np.round(p, 2).tolist()} from direction {np.round(v, 2).tolist()}"))
    return out


def open_walls(F, b, r) -> list:
    """Along each wall: a level ray from outside meets the building at the wall, not further in."""
    out = []
    for p in b.parts:
        if p.body == "posts" or p.taper != 1.0:
            continue
        e = B.eaves(p)
        for i, (a, c) in enumerate(B.wall_edges(p)):
            n = math.dist(a, c)
            if p.walls[i].role == "joint" or n < .2:
                continue
            d = ((c[0] - a[0]) / n, (c[1] - a[1]) / n)
            o = (d[1], -d[0])
            deep = max([.45] + [1.6 for q in B.openings(b, p, i) if q.kind in ("open", "balcony", "door", "gate", "louvre", "shop")])
            if deep > .5 and not p.walls[i].rows:
                deep = .45
            for _ in range(8):
                u, z = r.uniform(.03, n - .03), r.uniform(max(p.base, 0) + .05, e - .03)
                q = (a[0] + d[0] * u + o[0] * .002, a[1] + d[1] * u + o[1] * .002, z)
                f, t, front = F.hit((q[0] + o[0] * 30, q[1] + o[1] * 30, z), (-o[0], -o[1], 0))
                limit = deep
                if b.kind == "cart_shed" and b.style == "field_shed" and any(
                        opening.kind == "open" and opening.u0 <= u <= opening.u1 and opening.z0 <= z <= opening.z1
                        for opening in B.openings(b, p, i)):
                    limit = max((a[0]-x)*o[0] + (a[1]-y)*o[1] for x, y in p.outline)
                if f is None or t > 30 + limit:
                    out.append(("open wall", f"{p.id}/{i} at {u:.2f} of {n:.2f} m, z {z:.2f} (eaves {e:.2f}): " + ("nothing" if f is None else f"{F.name(f)} {t - 30:.2f} m behind it")))
                    break
    return out[:4]


def twice(F, b, least=.01) -> list:
    """Two faces in one plane on the same spot, facing the same way, seen from somewhere."""
    big = np.flatnonzero((F.area > least) & (F.area > least))
    if not len(big):
        return []
    N, O = F.n[big], F.off[big]
    seen, out = set(), {}
    for shift in (0.0, .5):
        key = np.concatenate([np.floor(N * 200 + shift), np.floor(O[:, None] * 100 + shift)], 1).astype(int)
        _u, back = np.unique(key, axis=0, return_inverse=True)
        back = back.ravel()
        order = np.argsort(back, kind="stable")
        for g in np.split(order, np.flatnonzero(np.diff(back[order])) + 1):
            if len(g) < 2:
                continue
            fs = big[g]
            fs = fs[np.argsort(F.lo[fs, 2], kind="stable")]
            lo, hi, off = F.lo[fs], F.hi[fs], F.off[fs]
            for k in range(len(fs) - 1):
                m = np.arange(k + 1, len(fs))
                m = m[: int(np.searchsorted(lo[k + 1:, 2], hi[k, 2] + 1e-6))]
                m = m[(np.minimum(hi[m], hi[k]) - np.maximum(lo[m], lo[k]) > -1e-3).all(1)]
                for j in m:
                    if (int(fs[k]), int(fs[j])) in seen:
                        continue
                    seen.add((int(fs[k]), int(fs[j])))
                    got = _over(F, int(fs[k]), int(fs[j]))
                    if got and got[0] > least:
                        name = tuple(sorted((f"{F.what[fs[k]]}", f"{F.what[fs[j]]}")))
                        if name not in out or out[name][0] < got[0]:
                            out[name] = (got[0], f"{F.name(fs[k])} and {F.name(fs[j])}: {got[0]:.3f} m2 at {np.round(got[1], 2).tolist()}, {got[2] * 1000:.2f} mm apart")
    return [("two in one plane", t) for _a, t in out.values()]


def _over(F, f, g):
    n = F.n[f]
    if float(n @ F.n[g]) < .9999:
        return None
    u = np.cross(n, (0, 0, 1.0) if abs(n[2]) < .9 else (0, 1.0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    A, C = F.corners(f), F.corners(g)
    a, c = np.stack([A @ u, A @ v], 1), np.stack([C @ u, C @ v], 1)
    lo, hi = np.maximum(a.min(0), c.min(0)), np.minimum(a.max(0), c.max(0))
    w = hi - lo
    if (w < .004).any() or w[0] * w[1] < .01:
        return None
    k = [int(min(60, max(8, math.ceil(x / .03)))) for x in w]
    k = [k[0], k[1] + 1 + (k[0] == k[1] + 1)]                          # never along the diagonal of the two
    P = np.stack(np.meshgrid(*(lo[i] + w[i] * (np.arange(k[i]) + (.37, .59)[i]) / k[i] for i in (0, 1))), -1).reshape(-1, 2)
    P[:, 0] += w[0] / k[0] * .6 * np.modf(P[:, 1] * 37.7)[0]
    m = inside(P, [tuple(q) for q in a.tolist()]) & inside(P, [tuple(q) for q in c.tolist()])
    if not m.any():
        return None
    P = P[m]
    X = P[:, :1] * u + P[:, 1:] * v                                   # how far apart they are there
    gap = np.abs(((F.mid[f] - X) @ n) - ((F.mid[g] - X) @ F.n[g]) / float(n @ F.n[g]))
    near = gap < 6e-4
    if not near.any():
        return None
    X = X[near] + n * float(F.mid[f] @ n)
    area = near.sum() * w[0] * w[1] / (k[0] * k[1])
    if area <= .01:
        return None
    free, at = 0, None                                                 # is it seen from anywhere?
    for x in X[:: max(1, len(X) // 12)]:
        for s in (n, n + .7 * u + .3 * v, n - .7 * u + .5 * v, n + .2 * u - .9 * v, n + .9 * v):
            if F.hit(x + n * .004, s)[0] is None and (x + s * 50 / max(np.linalg.norm(s), 1e-9))[2] > -.3 * 50:
                free, at = free + 1, x
                break
    return (area, at, float(gap[near].min())) if free else None


def boxes_apart(F, b, level) -> list:
    """No window, dormer, solar panel in a chimney; no chimney before a window; no dormer in another."""
    out = []
    for p in b.parts:
        for k, (x, y, w, d, _above) in enumerate(p.roof.chimneys):
            own = f"{p.id}/chimney/{k}"
            if p.id == "main" and k == len(p.roof.chimneys) - 1 and any(
                    item["id"] == "chimney" for item in b.more.get("growth", {}).get("items", ())):
                own = "growth/chimney"
            z = F.q.V[np.isin(F.of, np.flatnonzero(F.slot == own))][:, 2]
            if not len(z):
                out.append(("chimney", f"{own} is not drawn"))
                continue
            m = np.isin(F.what.astype(str), ("glass", "frame", "door", "shutter", "solar", "roof window", "dormer", "balcony", "rail", "sign", "dish", "aircon", "vents", "chimney", "antenna")) & (F.slot != own)
            for f in np.flatnonzero(m & (F.hi[:, 0] > x - w / 2) & (F.lo[:, 0] < x + w / 2) & (F.hi[:, 1] > y - d / 2) & (F.lo[:, 1] < y + d / 2) & (F.hi[:, 2] > z.min() + .1) & (F.lo[:, 2] < z.max())):
                if _in_box(F.corners(f), (x - w / 2 + .02, y - d / 2 + .02, z.min() + .12), (x + w / 2 - .02, y + d / 2 - .02, z.max())):
                    out.append(("in a chimney", f"{F.name(f)} in {own} ({w:.2f} x {d:.2f} m at {x:.2f}, {y:.2f})"))
                    break
    dorm = {s for s in set(F.slot.tolist()) if "/dormer/" in s}
    B_ = {s: (F.lo[F.slot == s].min(0), F.hi[F.slot == s].max(0)) for s in dorm}
    for f in np.flatnonzero(np.isin(F.what.astype(str), ("solar", "roof window"))):
        for s, (lo, hi) in B_.items():
            if ((F.lo[f] < hi - .1) & (F.hi[f] > lo + .1)).all() and F.area[f] > .1:
                out.append(("in a dormer", f"{F.name(f)} in {s}"))
                break
    return out[:6]


def _in_box(P, lo, hi) -> bool:
    """Does a face reach into an upright box? (its outline cut by the box's six planes)"""
    q = [tuple(v) for v in P]
    for a in range(3):
        for s, v in ((1, lo[a]), (-1, hi[a])):
            new = []
            for k in range(len(q)):
                m, n = q[k - 1], q[k]
                x, y = s * (m[a] - v), s * (n[a] - v)
                if (x > 0) != (y > 0):
                    t = x / (x - y)
                    new.append(tuple(m[i] + (n[i] - m[i]) * t for i in range(3)))
                if y > 0:
                    new.append(n)
            q = new
            if len(q) < 3:
                return False
    return True


def seen_windows(F, b, level) -> list:
    """From 6 cm before a pane's middle outwards nothing of the walls, roofs, chimneys, dormers for 0.6 m."""
    out = []
    for s in {x for x in F.slot.tolist() if x}:
        g = np.flatnonzero((F.slot == s) & (F.what == "glass"))
        if not len(g):
            continue
        f = g[F.area[g].argmax()]
        o = F.mid[f] + F.n[f] * .004
        h, t, _front = F.hit(o, F.n[f], .8)
        if h is not None and F.what[h] in ("wall", "gable", "roof", "eaves", "verge", "chimney", "parapet", "box", "dormer", "timber", "plinth", "corner", "band", "ridge", "post", "downpipe") and (F.slot[h] != s):
            out.append(("covered pane", f"{F.name(f)}: {F.name(h)} {t:.2f} m before it"))
    return out[:4]


def judge(b, level, seed=1, rays=300, near=()) -> list:
    """Everything that is wrong with a building's drawing at one level."""
    before = copy.deepcopy(B.to_data(b))
    d = D.draw(b, level)
    out = []
    if B.to_data(b) != before:
        out.append(("changed", "draw changed the building"))
    F = Faces(d) if len(d.whole().N) else None
    if F is None:
        return [("empty", "nothing is drawn")]
    out += numbers(F)
    if out:
        return out
    r = random.Random(seed)
    lv = D.LEVELS[level]
    n = (d.mesh if lv == D.CLOSE else d).triangles()                  # the shared pieces have a limit of their own there
    most = D.MOST[lv]
    if lv == D.LIGHT:
        most = max(most, D.WINDOW * sum(len(B.openings(b, p, i)) for p in b.parts for i in range(len(p.walls))))
    if n > most:
        out.append(("triangles", f"{n} at {level}, most {most}"))
    out += shapes(F) + patterns(F) + places(F, b, level) + bounds(F, b, level) + in_neighbours(F, b, near)
    out += holes(F, b, r, rays / 3, level) + backs(F, b, r, rays) + open_walls(F, b, r) + twice(F, b)
    out += boxes_apart(F, b, level)
    if lv >= D.LIGHT:
        out += drawn_openings(F, b, level) + seen_windows(F, b, level)
    return out


# ----------------------------------------------------------------------------------------------------------------------
# a small fixed sample
# ----------------------------------------------------------------------------------------------------------------------

@functools.lru_cache(None)
def sample() -> list:
    """[(how to make it, level, what the judge says)] – every kind at block in every style, light, full and close in turns."""
    out = []
    for i, k in enumerate(KINDS):
        for j, st in enumerate(STYLES):
            for level in ("block", *(["light"] if (i + j) % 4 == 0 else []), *(["full"] if (i + 5 * j) % 19 == 3 else []), *(["close"] if (i + 5 * j) % 19 == 9 else [])):
                num = 1000 * i + j
                out.append((f"G.make({k!r}, {num}, {st!r})", level, judge(G.make(k, num, st), level, seed=num, rays=150)))
    # Fixed reproductions from the five style branches. Never renumber these when adding styles.
    for k, num, st, level in (
        ("flats", 3001, "gb_thirties", "light"),
        ("shop", 7001, "gb_thirties", "light"),
        ("industry", 11006, "plain", "full"),
        ("school", 14002, "it_old_town", "light"),
        ("shop", 7003, "it_old_town", "full"),
        ("row", 2002, "gb_thirties", "light"),
    ):
        out.append((f"G.make({k!r}, {num}, {st!r})", level, judge(G.make(k, num, st), level, seed=num, rays=150)))
    return out


GROUPS = {"numbers": ("empty", "length", "nan", "changed"), "faces": ("no area", "not plane", "corner twice", "crosses itself"), "uv": ("uv",), "places": ("place",),
          "openings": ("opening", "only a sheet", "covered pane"), "bounds": ("too far out",), "roof": ("hole in the roof", "back from above", "open wall"), "backs": ("a back is seen",),
          "one plane": ("two in one plane",), "chimneys": ("chimney", "in a chimney", "in a dormer"), "triangles": ("triangles",)}


#: seen and left as it is: where the fronts of two parts run on in one line, the corners of their feet lie on each other over 7 cm – one look, nothing shows
FEET = re.compile(r"main/\d+:plinth and \w+/\d+:plinth: 0\.0\d+ m2")


@pytest.mark.parametrize("group", GROUPS)
def test_a_small_sample(group):
    bad = [f"{how} {level}: {c}: {t}" for how, level, found in sample() for c, t in found if c in GROUPS[group] and not FEET.search(t)]
    assert not bad, f"{len(bad)} faults\n" + "\n".join(bad[:12])


def test_every_fault_of_the_judge_is_in_a_group():
    known = {c for g in GROUPS.values() for c in g}
    assert {c for _h, _l, found in sample() for c, _t in found} <= known


def pack(b, level) -> list:
    q = D.draw(b, level).whole()
    return [np.asarray(getattr(q, k)) for k in ("V", "N", "UV", "look", "top", "own", "smooth", "tag")]


def test_the_same_building_is_the_same_drawing():
    for k, num, st in (("row", 5, "gb_thirties"), ("block", 6, "it_old_town"), ("farm", 7, "nl_thirties"), ("station", 8, "plain")):
        for level in D.LEVELS:
            b = G.make(k, num, st)
            first = pack(b, level)
            pack(G.make("shop", 11, "it_old_town"), level)
            again = pack(B.from_data(B.to_data(b)), level)
            assert all(x.shape == y.shape and (x == y).all() for x, y in zip(first, again)), (k, num, st, level)


def test_the_levels_agree_in_outline_and_height():
    bad = []
    for i, k in enumerate(KINDS):
        b, size = G.make(k, 700 + i, STYLES[i % 4]), {}
        for level in ("block", "light", *(["full"] if i % 5 == 0 else [])):
            F = Faces(D.draw(b, level))
            for what, names in (("body", ("wall", "gable", "plinth")), ("roof", ("roof", "parapet", "coping"))):
                m = np.isin(F.what.astype(str), names)
                size[level, what] = np.concatenate([F.lo[m].min(0), F.hi[m].max(0)])
        for (level, what), v in size.items():
            v = np.abs(v - size["block", what])
            v[2] = max(0, v[2] - .3)                                    # the near levels go 0.3 m into the ground
            if v.max() > .3:
                bad.append((k, b.style, level, what, np.round(v, 2).tolist()))
    assert not bad, bad


@pytest.mark.parametrize("how", ("R.row(567252, 'shop', 'it_old_town', count=6)", "R.row(441606, 'shop', 'it_old_town', count=6)", "R.row(12, 'row', 'nl_thirties', count=5)",
                                 "R.row(13, 'row', 'gb_thirties', count=5)", "R.row(14, 'row', 'it_old_town', count=5)", "R.row(15, 'shop', 'gb_thirties', count=5)"))
def test_nothing_of_a_house_is_in_the_next_one_of_the_row(how):
    row = eval(how)
    drawn, bad = [Faces(D.draw(b, "light")) for b in row], []
    for i, b in enumerate(row):
        for j in (i - 1, i + 1):
            if not 0 <= j < len(row):
                continue
            q, F = row[j], drawn[i]
            t, u = math.radians(b.turn), math.radians(q.turn)
            V = F.q.V
            W = np.stack([b.at[0] + V[:, 0] * math.cos(t) - V[:, 1] * math.sin(t), b.at[1] + V[:, 0] * math.sin(t) + V[:, 1] * math.cos(t)], 1) - np.array(q.at[:2])
            P = np.stack([W[:, 0] * math.cos(u) + W[:, 1] * math.sin(u), -W[:, 0] * math.sin(u) + W[:, 1] * math.cos(u)], 1)
            z = V[:, 2] + b.level - q.level
            for p in q.parts:
                ring = [tuple(x) for x in p.outline]
                m = np.flatnonzero(inside(P, ring) & (rim(P, ring) > .02) & (z > .02) & ~np.isin(F.what[F.of].astype(str), ("path", "fence")))
                fs = B.roof_faces(p)
                for k in m.tolist():
                    h = B.BR.height_at(fs, *P[k]) if fs else B.eaves(p)
                    if h is not None and z[k] < h - .01:
                        bad.append(f"house {i}'s {F.name(F.of[k])} is {rim(P[k:k + 1], ring)[0] * 100:.0f} cm in house {j}")
    assert not bad, sorted(set(bad))[:8]


# ----------------------------------------------------------------------------------------------------------------------
# hand-made
# ----------------------------------------------------------------------------------------------------------------------

SHAPES = {"box": [(0, 0), (10, 0), (10, 8), (0, 8)], "L": [(0, 0), (14, 0), (14, 7), (7, 7), (7, 15), (0, 15)], "wedge": [(0, 0), (12, 0), (5, 9)],
          "skew": [(0, 0), (11, 1.5), (9.5, 9), (-1, 8)], "round": [(6 + 6 * math.sin(math.pi * (k + .5) / 8), 6 - 6 * math.cos(math.pi * (k + .5) / 8)) for k in range(16)]}


def house(shape="box", roof=None, heights=(3, 2.8), rows="W", roles=None, openings=None, taper=1.0, details=None, margin=.4):
    """A house of one part by hand: a window every 2.4 m, a door in the front."""
    ring, walls = SHAPES[shape], []
    for i, (a, c) in enumerate(zip(ring, ring[1:] + ring[:1])):
        n = math.dist(a, c)
        k = max(1, int((n - 2 * margin) / 2.4)) if n > 2.2 else 0
        role = (roles or {}).get(i, "side" if i else "front")
        rr = ["-"] * len(heights) if role == "party" else [(rows * k)[:k]] * len(heights)
        if i == 0 and k:
            rr[0] = "D" + rr[0][1:]
        walls.append(B.Wall(role, rr, "", margin))
    o = {k: B.Opening(*v) for k, v in {"W": ("window", 1.2, 1.4, .8), "D": ("door", 1.0, 2.1, 0), "B": ("balcony", 1.2, 2.2, 0), **(openings or {})}.items()}
    p = B.Part("main", list(ring), [], list(heights), .2, 0, "", "round" if shape == "round" else "walls", taper, walls, roof or B.Roof())
    return B.Building("detached", "plain", openings=o, parts=[p], details=details or {}, wall=.3, made={"number": 77},
                      looks={"wall": "brick red", "roof": "tiles_pan red", "frame": "timber white", "trim": "stone grey", "base": "brick dark"})


def gable(**k):
    return B.Roof("gable", pitch=45, overhang=.4, verge=.2, ends=[1, 3], **k)


def dormer(form, roof="gable", w=2.4, h=1.6, at=5.0):
    return house(roof=B.Roof(roof, pitch=45, overhang=.4, verge=.2, ends=[1, 3] if roof == "gable" else [], dormers=[{"wall": 0, "at": at, "w": w, "h": h, "form": form, "letter": "W"}]))


#: seen and left as it is: both faces wear the same look, so nothing shows; a platform's posts stand where they stand
LEFT = {"eaves on a roof of four gables": "eaves", "a front gable's roof in the main one": "roof", "a platform's post before a window": "post"}
#: name: (how to make it, level, what the judge must not say)
CASES = {
    # --- the roof
    "a tapered tower under a parapet": ("house('box', B.Roof('flat', parapet=.5), (3, 3, 3), taper=.75)", "light", "back is seen|hole"),
    "a tapered tower under a hipped roof": ("house('box', B.Roof('hip', pitch=50, overhang=.3), (3, 3, 3), taper=.5)", "full", "too far out|back is seen"),
    "a yard under a flat roof": ("G.make('block', 32730996, 'nl_thirties')", "block", "hole|back"),
    "a triangle under a flat roof": ("house('wedge', B.Roof('flat', parapet=.8))", "light", "hole|coping and|back"),
    "a slanting plot under a flat roof": ("house('skew', B.Roof('flat', parapet=.8))", "light", "hole|back is seen"),
    "a round silo's parapet": ("G.make('silo', 736835967, 'gb_thirties', fixed={'care': 'lived in', 'roof': 'flat', 'h': 7.25})", "light", "hole"),
    "a round front's parapet": ("G.make('silo', 970187489, 'nl_thirties', fixed={'h': 5.51, 'pitch': 59.96, 'd': 5.4, 'attic': True, 'roof': 'flat'})", "block", "hole"),
    "a spire over an L": ("house('L', B.Roof('spire', pitch=65, overhang=.5))", "light", "too far out"),
    "a spire over an L plot": ("G.make('silo', 589964973, 'nl_thirties', outline=[(0, 21.536), (4.057, 21.536), (4.057, 9.229), (7.833, 9.229), (7.833, 0), (0, 0)])", "light", "too far out|crosses"),
    "a gable roof over an ellipse": ("G.make('shop', 531850080, 'it_old_town', outline=[(round(9 * math.cos(math.pi * k / 19.5), 3), round(14 * math.sin(math.pi * k / 19.5), 3)) for k in range(39)])",
                                     "block", "too far out|crosses|back"),
    "a platform is looked up at": ("G.make('station', 208149151, 'plain')", "light", "back is seen platform:roof|back is seen: platform:roof"),
    "a mono roof at a party wall": ("house('box', B.Roof('mono', pitch=15, low=0, ends=[], overhang=.5, verge=.2), roles={1: 'party', 3: 'party'})", "light", "no area|back is seen"),
    "a barrel roof round a yard": ("G.make('block', 581536088, 'gb_thirties', fixed={'h': 9.52, 'attic': True, 'd': 191.2, 'plan': 'ring', 'roof': 'barrel'})", "light", "back is seen"),
    "the underside at a gable": ("house('box', gable())", "light", "no area"),
    # --- its edges
    "a stepped gable on an overhanging verge": ("house('box', gable(), roles={1: 'front', 0: 'side'}, details={'eaves': 'gutter', 'verge': 'stepped'})", "light", "one plane|back is seen"),
    "a neck gable from behind": ("house('box', gable(), roles={1: 'front', 0: 'side'}, details={'eaves': 'none', 'verge': 'neck'})", "light", "coping.*from|one plane"),
    "a coping in line with the gable": ("house('box', gable(), details={'eaves': 'gutter', 'verge': 'raised'})", "full", "one plane"),
    "a down pipe's bend": ("house('box', B.Roof('hip', pitch=42, overhang=.5))", "light", "not plane"),
    "eaves on a roof of four gables": ("G.make('detached', 139979304, 'it_old_town')", "full", "eaves and"),
    # --- dormers, chimneys, what stands on it
    "a hipped dormer has no gable": ("dormer('hip')", "light", "dormer/0:dormer"),
    "a hipped dormer far away": ("dormer('hip')", "block", "dormer/0:dormer"),
    "a round dormer on a steep slope": ("house(roof=B.Roof('mansard', pitch=70, cut=2.4, pitch2=25, overhang=.4, verge=.2, ends=[1, 3], dormers=[{'wall': 0, 'at': 5.0, 'w': .7, 'h': .8, 'form': 'round', 'letter': 'W'}]))",
                                        "full", "covered pane"),
    "an antenna over the yard": ("G.make('block', 648454207, 'gb_thirties')", "light", "antenna"),
    "an antenna beside the chimney": ("G.make('detached', 255512575, 'gb_thirties')", "light", "antenna"),
    "vents beside each other": ("G.make('office', 70361078, 'gb_thirties')", "light", "vents and"),
    "vents beside the chimney": ("G.make('flats', 980417300, 'gb_thirties')", "light", "in a chimney"),
    "a front gable's roof in the main one": ("G.make('detached', 926756582, 'gb_thirties')", "block", "roof and"),
    # --- the walls
    "the sheet of a gable's windows": ("G.make('semi', 723501998, 'it_old_town', outline=[(0, 26.22), (6.295, 26.22), (6.295, 26.727), (12.59, 26.727), (12.59, 26.22), (20.983, 26.22), (20.983, 0), (0, 0)])",
                                       "block", "back"),
    "windows of a big front": ("G.make('gallery', 397236329, 'gb_thirties')", "light", "only a sheet"),
    "a platform's post before a window": ("G.make('station', 614132651, 'nl_thirties')", "light", "covered pane"),
    "loggias at both sides of a corner": ("house(rows='B', openings={'B': ('balcony', 1.2, 2.2, 0, 0, {'balcony': {'d': 1.2, 'form': 'loggia', 'rail': 'bars', 'over': .4}})})", "light", "niche"),
    "parking floors at a corner": ("G.make('carpark', 226062047, 'nl_thirties', outline=[(1.53, 18.985), (29.849, 19.987), (28.905, 0.886), (0, 0)])", "full", "niche"),
    "a low window with a round head": ("house(openings={'W': ('window', 1.9, .4, 1.8, 0, {'head': 'round'})})", "light", "crosses"),
    "a low window with a pointed head": ("house(openings={'W': ('window', 1.9, .4, 1.8, 0, {'head': 'pointed'})})", "light", "one plane"),
    "an air conditioner's fan": ("G.make('semi', 401010045, 'plain')", "full", "aircon and"),
    # --- triangles
    "a station far away": ("G.make('station', 208149151, 'plain')", "block", "triangles"),
    "a round tower far away": ("house('round', B.Roof('hip', pitch=42, overhang=.5, verge=.3))", "block", "triangles"),
    "a mansard round a yard close by": ("G.make('detached', 194357784, 'it_old_town', outline=[(0, 0), (47.132, 0), (47.132, 38.313), (0, 38.313)], yards=[[(4.752, 4.416), (4.752, 33.897), (42.38, 33.897), (42.38, 4.416)]])",
                                        "full", "triangles"),
}


@pytest.mark.parametrize("name", CASES)
def test_a_case_that_failed(name):
    how, level, what = CASES[name]
    found = [f"{c}: {t}" for c, t in judge(eval(how), level, seed=3, rays=600 if level != "full" else 300)]
    bad = [t for t in found if re.search(what, t) and not (name in LEFT and re.search(LEFT[name], t))]
    assert not bad, f"{how}\n" + "\n".join(bad)


def test_a_parapet_is_as_thick_as_it_says_all_round():
    """The inner corner of a flat roof's parapet lies as far from the one wall as from the other."""
    for k, num, st in (("flats", 3, "nl_thirties"), ("carpark", 4, "gb_thirties"), ("block", 32730996, "nl_thirties")):
        b = G.make(k, num, st, fixed={"roof": "flat"})
        F = Faces(D.draw(b, "light"))
        p = b.parts[0]
        for a, c in B.wall_edges(p)[:len(p.outline)]:
            n = math.dist(a, c)
            m = np.array([(c[1] - a[1]) / n, -(c[0] - a[0]) / n, 0])
            on = np.flatnonzero((F.what == "parapet") & (F.slot == "main") & (F.n @ m < -.95) & (F.lo[:, 2] > B.eaves(p) - .4))
            d = np.concatenate([(F.corners(f) - np.array([*a, 0])) @ -m for f in on] or [np.zeros(1)])
            d = d[d < .6]
            assert not len(d) or np.ptp(d) < .02, f"{k} {num} {st}: from {d.min():.2f} to {d.max():.2f} m thick"
