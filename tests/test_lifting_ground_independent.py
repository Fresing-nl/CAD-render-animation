"""Task 0852m, the independent tester's lifts: a proposed lift from and onto uneven ground, decks and narrow beds, measured on
the real meshes – the load is neither in the air nor in what it stands on, does not jump, its slings stay on their
shackles, go through nothing and keep their length, the film has the length asked for. Written from the brief by someone who
did not write the code (the last few by the author, from that report). Invented shapes only. Blender as a Python module."""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402

from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

registered = T.registered
TOL = 0.02                     # m: in the air / in the ground
OFF = 0.03                     # m: a sling's end off its shackle
LONG = 0.03                    # share: a slack sling's drawn length against its real one
END = 0.15                     # m: a sling's ends do not count


def _m():
    from fresing_render.blender import animation, lifting as BL, lifting_film as LF, lifting_landing as LG
    from fresing_render.blender import lifting_path as LP, lifting_rig as RG
    return animation, BL, LF, LG, LP, RG


# ---------------------------------------------------------------------------------------------------------------------
# invented shapes

def box(x, y, z, at=(0.0, 0.0, 0.0)):
    """8 corners, as a CAD plate arrives from a STEP file."""
    V = [(sx * x / 2 + at[0], sy * y / 2 + at[1], h + at[2]) for h in (0.0, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def grid_box(x, y, z, step=0.2, at=(0.0, 0.0, 0.0)):
    """The same box with a fine underside and top."""
    nx, ny = max(1, round(x / step)), max(1, round(y / step))
    V, F = [], []
    for k, h in enumerate((0.0, z)):
        for i in range(nx + 1):
            for j in range(ny + 1):
                V.append((-x / 2 + x * i / nx + at[0], -y / 2 + y * j / ny + at[1], h + at[2]))
        o = k * (nx + 1) * (ny + 1)
        for i in range(nx):
            for j in range(ny):
                q = (o + i * (ny + 1) + j, o + (i + 1) * (ny + 1) + j, o + (i + 1) * (ny + 1) + j + 1, o + i * (ny + 1) + j + 1)
                F.append(q if k else q[::-1])
    n = (nx + 1) * (ny + 1)
    rim = [i * (ny + 1) for i in range(nx + 1)] + [nx * (ny + 1) + j for j in range(1, ny + 1)] + \
        [i * (ny + 1) + ny for i in range(nx - 1, -1, -1)] + [j for j in range(ny - 1, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        F.append((a, b, b + n, a + n))
    return V, F


def join(*shapes):
    V, F = [], []
    for v, f in shapes:
        F += [tuple(i + len(V) for i in q) for q in f]
        V += list(v)
    return V, F


def land(height, x=(-16.0, 16.0), y=(-14.0, 14.0), step=0.5):
    xs, ys = np.arange(x[0], x[1] + 1e-6, step), np.arange(y[0], y[1] + 1e-6, step)
    V = [(a, b, float(height(a, b))) for a in xs for b in ys]
    n = len(ys)
    return V, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(xs) - 1) for j in range(n - 1)]


def mesh_ob(sc, name, shape, at=(0.0, 0.0, 0.0), turn=(0.0, 0.0, 0.0), part=False):
    from fresing_render.blender import build
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in shape[0]], [], shape[1])
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = Matrix.LocRotScale(Vector(at), __import__("mathutils").Euler([math.radians(a) for a in turn]), None)
    sc.collection.objects.link(ob)
    if part:
        ob[build.PROP_KIND], ob[build.PROP_NAME], ob[build.PROP_UID] = "part", name, f"uid-{name}"
    return ob


# ---------------------------------------------------------------------------------------------------------------------
# a lift

class Lift:
    """A load of ``parts`` [(name, shape)] at ``at`` with lift points ``pins`` (its own coordinates), on ``env`` [objects made
    by the caller], hung on a crane."""

    def __init__(self, parts, at, pins, legs, env=(), mass=5.0, cog=None, turn=(0, 0, 0), sling="", crane="AT-40",
                 crane_at=(1.0, 7.6, 0.0), spreader="", clearance=None):
        _a, BL, _LF, _LG, _LP, RG = _m()
        self.sc = sc = T._new(None)
        self.env = [mesh_ob(sc, *e) for e in env]
        self.parts = [mesh_ob(sc, n, s, at, turn, part=True) for n, s in parts]
        T._update()
        self.ld = ld = BL.new_load(sc, self.parts, "Thing")
        ld.mass_mode, ld.mass_t, ld.source = "ENTERED", mass, "ESTIMATE"
        if clearance is not None:
            ld.clearance = clearance
        mk = BL.ensure_marker(sc, ld)
        if cog is not None:
            mk.location = Vector(cog)
        T._update()
        self.c = c = T._crane(sc, crane, crane_at)
        W = self.parts[0].matrix_world
        for p in pins:
            w = W @ Vector(p[1:]) if isinstance(p[0], str) else W @ Vector(p)
            ob = bpy.data.objects[p[0]] if isinstance(p[0], str) else self.parts[0]
            RG.add_point(sc, ld, ob, np.array(w))
        legs = [legs] * len(pins) if isinstance(legs, (int, float)) else legs
        for p, x in zip(ld.points, legs):
            p.length = x
        if sling:
            ld.sling = sling
        if spreader:
            ld.spreader = spreader
            ld.leg_length = max(legs)
        self.hang()
        self.look()

    def hang(self):
        _a, BL, _LF, _LG, _LP, RG = _m()
        p = BL.above_load(self.sc, self.ld, rigging=True, crane=self.c)
        a = BL.hook_to(self.sc, self.c, p, self.ld)
        assert a.ok, a.reason
        RG.hang(self.sc, self.c, self.ld)
        T._update()
        L = BL.plan(self.sc)
        L.allowable_kpa, L.mat_size = 250.0, (1.2, 1.2)

    @property
    def tilt(self):
        return float(_m()[5].result(self.ld)["tilt"])

    # -- the measuring: from the meshes, nothing of the code that is tested

    def look(self):
        """The load's faces and the ground's, once."""
        _a, BL, _LF, _LG, _LP, RG = _m()
        V, F, n = [], [], 0
        for ob in self.env:
            W = np.array(ob.matrix_world)
            co = np.array([v.co[:] for v in ob.data.vertices])
            V.append(co @ W[:3, :3].T + W[:3, 3])
            F += [tuple(i + n for i in p.vertices) for p in ob.data.polygons]
            n += len(co)
        self.ground = BVHTree.FromPolygons(np.concatenate(V).tolist(), F) if n else None
        self.peaks = np.concatenate(V) if n else np.zeros((0, 3))
        self.solids, P = [], []
        for ob in self.parts:
            me = ob.data
            me.calc_loop_triangles()
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3).astype(float)
            tri = np.array([t.vertices[:] for t in me.loop_triangles])
            self.solids.append((ob.name, BVHTree.FromPolygons(co.tolist(), tri.tolist()), co.min(axis=0), co.max(axis=0)))
            A = co[tri]
            nrm = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
            pts = [co]
            for t, m in zip(A, nrm):                    # the undersides, a point every 10 cm
                if m[2] < 0.0:
                    k = int(min(80, math.ceil(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]),
                                                  np.linalg.norm(t[2] - t[1])) / 0.1)))
                    if k > 1:
                        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
                        ok = (i + j) <= k
                        i, j = i[ok] / k, j[ok] / k
                        pts.append(t[0] + i[:, None] * (t[1] - t[0]) + j[:, None] * (t[2] - t[0]))
            Q = np.concatenate(pts)
            _u, first = np.unique(np.round(Q / 0.04), axis=0, return_index=True)
            P.append((ob, Q[first]))
        self.points = P
        self.legs = [(lg["name"], np.array(lg["rest"][0]), np.array(lg["rest"][1]), lg["at_hook"])
                     for lg in RG.result(self.ld)["legs"]]
        low = [x for x in self.legs if not x[3]]
        self.legs = low or self.legs
        self.E0 = RG.rest_matrix(self.ld).copy()                 # as hung
        self.H0 = self.hook().copy()
        self.straight = {o.name: self.sling_verts(o) for o in self.slings()}
        self.on_load = {}
        inv = [np.linalg.inv(np.array(bpy.data.objects[n].matrix_world)) for n, *_r in self.solids]
        for name, V in self.straight.items():                    # a sling round a part: its vertices within 5 cm of the part
            if not name.startswith("FR sling "):
                near = np.zeros(len(V), bool)
                off = np.min([np.linalg.norm(V - b - np.clip((V - b) @ (t - b) / ((t - b) @ (t - b)), 0, 1)[:, None] * (t - b), axis=1)
                              for t, b in ((self.E0[:3, :3] @ t + self.E0[:3, 3], self.E0[:3, :3] @ b + self.E0[:3, 3])
                                           for _n, t, b, _h in self.legs)], axis=0)
                for (_n, tree, *_r), M in list(zip(self.solids, inv))[:1]:
                    L = V @ M[:3, :3].T + M[:3, 3]
                    for i in np.flatnonzero(off > 0.06)[::7]:
                        near[i] |= tree.find_nearest(Vector(L[i]), 0.05)[0] is not None
                self.on_load[name] = np.flatnonzero(near)
        self.as_hung = self.ropes()                              # what a taut sling does already

    def hook(self):
        return np.array(_m()[5]._hook_motion(self.sc, self.c).matrix_world)

    def slings(self):
        from fresing_render.blender import lifting_wrap as LW
        return [r.obj for r in self.ld.rig_objects if r.obj is not None and r.obj.type == "MESH"
                and (r.obj.name.startswith("FR sling ") or LW.KEY in r.obj) and " top " not in r.obj.name]

    def sling_verts(self, ob):
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.data
        V = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", V)
        W = np.array(ev.matrix_world)
        return V.reshape(-1, 3).astype(float) @ W[:3, :3].T + W[:3, 3]

    def height(self, x, y):
        if self.ground is None:
            return 0.0
        hit = self.ground.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))[0]
        return hit.z if hit is not None else 0.0

    def gap(self):
        """The load's underside against what is under it: (the least height, where)."""
        dg = bpy.context.evaluated_depsgraph_get()
        best = (1e9, None)
        for ob, Q in self.points:
            W = np.array(ob.evaluated_get(dg).matrix_world)
            P = Q @ W[:3, :3].T + W[:3, 3]
            P = P[P[:, 2] < P[:, 2].min() + 1.5]
            for p in P:
                g = p[2] - self.height(p[0], p[1])
                if g < best[0]:
                    best = (g, np.round(p, 2).tolist())
        for (ob, _Q), (_n, tree, *_r) in zip(self.points, self.solids):     # … and the ground's own corners against the load's underside
            W = np.array(ob.evaluated_get(dg).matrix_world)
            Wi = np.linalg.inv(W)
            c = np.array([W[:3, :3] @ v + W[:3, 3] for v in np.array(ob.bound_box)])
            K = self.peaks[((self.peaks[:, :2] > c[:, :2].min(axis=0)) & (self.peaks[:, :2] < c[:, :2].max(axis=0))).all(axis=1)]
            for q in K:
                if self.height(q[0], q[1]) > q[2] + 1e-3:
                    continue
                o = np.r_[q[:2], c[:, 2].min() - 1.0]
                hit = tree.ray_cast(Vector(Wi[:3, :3] @ o + Wi[:3, 3]), Vector(Wi[:3, 2]))[0]
                if hit is not None:
                    z = float((W[:3, :3] @ np.array(hit) + W[:3, 3])[2])
                    if z - q[2] < best[0]:
                        best = (z - q[2], np.round(q, 2).tolist())
        return best

    def pose(self):
        return _m()[5].rest_matrix(self.ld)

    def lies(self):
        """Degrees off level."""
        return math.degrees(math.acos(min(1.0, float(self.pose()[2, 2]))))

    def ropes(self):
        """Per sling now: {"off": its ends off their shackles, m; "through": the deepest vertex in the load, m; "under": in the
        ground, m; "long": drawn length / real length; "band": how far the part of a sling that lies round the load moved on it or into
        it, m}; the worst of all."""
        dg = bpy.context.evaluated_depsgraph_get()
        E, H = self.pose(), self.hook()
        go = E @ np.linalg.inv(self.E0)                            # hung -> now, the load
        up = H @ np.linalg.inv(self.H0)                            # … and the hook
        on = lambda M, P: np.asarray(P) @ M[:3, :3].T + M[:3, 3]                                       # noqa: E731
        legs = [(n, on(self.E0, t), on(self.E0, b)) for n, t, b, _h in self.legs]
        inv = [np.linalg.inv(np.array(bpy.data.objects[n].evaluated_get(dg).matrix_world)) for n, *_r in self.solids]
        out = {"off": 0.0, "through": 0.0, "under": 0.0, "long": 1.0, "band": 0.0, "where": None}
        for ob in self.slings():
            V0, V = self.straight[ob.name], self.sling_verts(ob)
            assert len(V0) == len(V)
            share, off, which = np.zeros(len(V)), np.full(len(V), 1e9), np.zeros(len(V), int)
            for i, (_n, t, b) in enumerate(legs):
                d = t - b
                x = (V0 - b) @ d / (d @ d)
                r = np.linalg.norm(V0 - b - np.clip(x, 0, 1)[:, None] * d, axis=1)
                k = r < off
                share[k], off[k], which[k] = x[k], r[k], i
            if len(self.on_load):                                    # what lies on the load: away from its legs, on its skin
                skin = self.on_load.get(ob.name, np.zeros(0, int))
                if len(skin):
                    out["band"] = max(out["band"], float(np.linalg.norm(V[skin] - on(go, V0[skin]), axis=1).max()))
            for i in np.unique(which):
                mine = (which == i) & (off < 0.25)
                _n, t, b = legs[i]
                long = float(np.linalg.norm(t - b))
                if mine.sum() < 0.3 * len(V) / max(1, len(np.unique(which))) or not (mine & (share > 0.4) & (share < 0.6)).any():
                    continue
                lo = mine & (share * long < 0.03) & (share * long > -0.03)
                hi = mine & ((1 - share) * long < 0.03) & ((1 - share) * long > -0.03)
                if lo.any():
                    out["off"] = max(out["off"], float(np.linalg.norm(V[lo] - on(go, V0[lo]), axis=1).mean()))
                if hi.any():
                    out["off"] = max(out["off"], float(np.linalg.norm(V[hi] - on(up, V0[hi]), axis=1).mean()))
                # its length: the middle of each piece of it, drawn and straight
                n = max(8, int(long / 0.12))
                cell = np.clip((share * n).astype(int), 0, n - 1)
                ok = mine & (share > 0.0) & (share < 1.0)
                rows = [(V[ok & (cell == k)], V0[ok & (cell == k)]) for k in range(n)]
                A = np.array([a.mean(axis=0) for a, _b in rows if len(a) > 3])
                B = np.array([b_.mean(axis=0) for _a, b_ in rows if len(b_) > 3])
                la, lb = (float(np.linalg.norm(np.diff(x, axis=0), axis=1).sum()) for x in (A, B))
                if abs(la / lb - 1) > abs(out["long"] - 1):
                    out["long"] = la / lb
                inner = mine & (share * long > END) & ((1 - share) * long > END)
                Q = V[inner]
                _u, first = np.unique(np.round(Q / 0.015), axis=0, return_index=True)
                Q = Q[first]
                for (name, tree, a, z), M in zip(self.solids, inv):
                    L = on(M, Q)
                    L = L[((L > a) & (L < z)).all(axis=1)]
                    for p in L:
                        deep = tree.find_nearest(Vector(p))[3]
                        if deep > out["through"] and self._inside(tree, p):
                            out["through"], out["where"] = deep, (ob.name, name, np.round(p, 2).tolist())
                for p in Q[Q[:, 2] < Q[:, 2].min() + 0.5]:
                    out["under"] = max(out["under"], self.height(p[0], p[1]) - p[2])
        return out

    @staticmethod
    def _inside(tree, p):
        votes = 0
        for d in ((0.13, 0.07, 1.0), (1.0, 0.11, 0.05), (-0.09, -1.0, 0.03)):
            o, d, n = Vector(p), Vector(d).normalized(), 0
            while n < 64:
                hit = tree.ray_cast(o, d)[0]
                if hit is None:
                    break
                n, o = n + 1, hit + d * 1e-5
            votes += n % 2
        return votes >= 2

    # -- the film

    def propose(self, point, film=0.0):
        animation, _BL, _LF, LG, LP, _RG = _m()
        self.sc.fresing.lift_film_s = film
        pr = LP.propose(self.sc, point=point)
        assert pr.ok, pr.reason
        self.pr = pr
        self.build()
        return pr

    def build(self):
        animation, _BL, _LF, LG, LP, _RG = _m()
        self.notes = animation.bake(self.sc, LP.path_anim(self.sc))
        self.end = int(self.sc.frame_end)
        s = LG.LAST.get("spans") or {}
        self.off_at = s["take"][1] + 1 if "take" in s else 1          # frames from 1: the last on the ground, about
        self.on_at = s["put"][0] + 1 if "put" in s else self.end

    def frames(self, every=10, near=10):
        out = set(range(1, self.end + 1, every)) | {1, self.end}
        for f in (self.off_at, self.on_at):
            out |= set(range(max(1, f - near), min(self.end, f + near) + 1))
        return sorted(out)

    def film(self, every=10, near=10, slings=True):
        """[(frame, gap, degrees, ropes, hook, pose)]."""
        rows = []
        for f in self.frames(every, near):
            self.sc.frame_set(f)
            on = f <= self.off_at + near or f >= self.on_at - near
            g = self.gap() if on or f % 5 == 1 else (9.9, None)
            rows.append((f, g[0], self.lies(), self.ropes() if slings and on else None, self.hook()[:3, 3].copy(), self.pose().copy(), g[1]))
        return rows


# ---------------------------------------------------------------------------------------------------------------------
# the lifts

def _four(x, y, z):
    return [(x, y, z), (-x, y, z), (-x, -y, z), (x, -y, z)]


def _bumpy(a, b):
    return 0.12 * math.sin(1.3 * a) * math.cos(1.1 * b) + 0.05 * math.sin(3.1 * a + b)


def _slope(a, _b):
    return 0.08 * (a + 10.0)


def one_leg():
    """One chain, 9° off level, ground -> a deck 1.4 m up."""
    return Lift([("Block", box(1.6, 1.0, 0.9))], (6, 0, 0), [(0.05, 0, 0.9)], 3.0, mass=3, cog=(0.13, 0.02, 0.4),
                sling="builtin:CH8-1L-13", env=[("DECK", box(5, 4, 1.4), (-6, 2, 0))]), (-6, 2, 1.4)


def three_legs_bumpy():
    """Three legs, bumpy land -> a deck 2 m up."""
    z = max(_bumpy(6 + x, y) for x in np.linspace(-1.5, 1.5, 31) for y in np.linspace(-1, 1, 21))
    return Lift([("Plate", grid_box(3, 2, 0.5))], (6, 0, z), [(1.2, 0, 0.5), (-1.2, 0.8, 0.5), (-1.2, -0.8, 0.5)], 3.0, mass=5,
                cog=(-0.2, 0.1, 0.25), env=[("LAND", land(_bumpy)), ("DECK", box(5, 5, 2.0), (-6, 0, 0))]), (-6, 0, 2.0)


def spreader_down_a_slope():
    """Under a spreader beam, a deck 2 m up -> a slope of 4.6°."""
    return Lift([("Long", grid_box(5, 0.8, 0.7))], (6, 0, 2.0), [(-2, 0, 0.7), (2, 0, 0.7)], 2.0, mass=5, spreader="builtin:SB-10",
                env=[("DECK", box(7, 4, 2.0), (6, 0, 0)), ("SLOPE", land(_slope, x=(-13, -1), y=(-4, 6)))]), (-6, 1, _slope(-6, 1))


def tower_under_a_leg():
    """Four chains, a tower close under one, deck -> deck."""
    return Lift([("Skid", box(4, 2.4, 0.3)), ("Tower", box(0.5, 0.4, 0.95, (1.0, 0.62, 0.3))), ("Tank", box(1.0, 1.2, 1.0, (-0.6, 0, 0.3)))],
                (6, 0, 1.0), _four(1.8, 1.1, 0.3), 4.2, mass=6, cog=(0.1, 0.05, 0.6), sling="builtin:CH8-4L-13",
                env=[("DECK", box(6, 6, 1.0), (6, 0, 0)), ("DECK2", box(5, 5, 0.4), (-6, 0, 0))]), (-6, 0, 0.4)


def fine_beam_bed_to_bed():
    """Two wire ropes, 6° off level, a 6 m beam with a fine mesh from one narrow bed onto another."""
    return Lift([("Beam", grid_box(6, 0.5, 0.6))], (6, 0, 1.1), [(-2, 0, 0.6), (2, 0, 0.6)], 3.2, mass=4, cog=(0.3, 0, 0.3),
                sling="builtin:WR-2L-20", env=[("BED", box(2.4, 8, 1.1), (6, 0, 0)), ("BED2", box(1.8, 8, 0.7), (-6, 0, 0))]), (-6, 1, 0.7)


def cad_beam_off_a_bed():
    """The same beam as a CAD box – 8 corners, none of them over the bed – from the narrow bed to the ground."""
    return Lift([("Beam", box(6, 0.5, 0.6))], (6, 0, 1.1), [(-2, 0, 0.6), (2, 0, 0.6)], 3.2, mass=4, cog=(0.3, 0, 0.3),
                sling="builtin:WR-2L-20", env=[("BED", box(2.4, 8, 1.1), (6, 0, 0))]), (-6, 1, 0.0)


def cad_beam_onto_a_bed():
    """… and from the ground onto the narrow bed."""
    return Lift([("Beam", box(6, 0.5, 0.6))], (6, 0, 0), [(-2, 0, 0.6), (2, 0, 0.6)], 3.2, mass=4, cog=(0.3, 0, 0.3),
                sling="builtin:WR-2L-20", env=[("BED", box(2.4, 8, 1.1), (-6, 0, 0))]), (-6, 1, 1.1)


def cad_crate_on_timbers():
    """A crate (8 corners) on two timbers set in from its ends -> the ground."""
    return Lift([("Crate", box(3, 2, 1.0))], (6, 0, 0.15), _four(1.2, 0.8, 1.0), [2.6, 2.6, 2.7, 2.7], mass=5, sling="builtin:CH8-4L-10",
                env=[("T1", box(0.15, 2.4, 0.15), (5, 0, 0)), ("T2", box(0.15, 2.4, 0.15), (7, 0, 0))]), (-5, 3, 0.0)


def cad_frame_onto_a_low_bed():
    """A 4 x 2 m frame (8 corners) onto a low bed 1.6 m wide."""
    return Lift([("Frame", box(4, 2, 0.8))], (6, 0, 0), _four(1.6, 0.8, 0.8), [3.0, 3.0, 3.1, 3.1], mass=6, sling="builtin:RS-4L-4",
                env=[("BED", box(1.6, 6, 0.45), (-6, 1, 0))]), (-6, 1, 0.45)


def cad_crate_onto_a_bump():
    """Two round slings, 5° off level, a crate (8 corners) onto the top of a bump under its middle."""
    return Lift([("Crate", box(2.4, 2.0, 1.0))], (6, 0, 0), [(-1, 0, 1.0), (1, 0, 1.0)], [2.6, 2.8], mass=4, sling="builtin:RS-2L-3",
                env=[("LAND", land(lambda a, b: 0.35 * math.exp(-((a + 6) ** 2 + (b - 1) ** 2) / 0.5), step=0.25, x=(-12, 12),
                                   y=(-6, 6)))]), (-6, 1, 0.35)


class Round(Lift):
    """A pipe (24 sides) in slings round it."""
    SLINGS = (2, "chain", "choke", 3.5, (-1.5, 1.35), {})

    def hang(self):
        from fresing_render.blender import lifting_rig as RG, lifting_wrap as LW
        from fresing_render.core import lifting_set as LS
        n, kind, hitch, long, xs, more = self.SLINGS
        g = LS.round_part_set(n, kind, hitch=hitch, length=long, **{"wll": 2.0, **more})
        self.ld[RG.SET_KEY] = LS.as_graph(g).to_json()
        T._update()
        for nid, x in zip(LW.end_ids(g), xs):
            LW.pick_ray(self.sc, self.ld, nid, (6 + x, 0.0, 4.0), (0.0, 0.0, -1.0))
        super().hang()


class Basket(Round):
    SLINGS = (1, "web_sling", "basket", 5.0, (0.0,), {"wll": 3.0, "wraps": 2})


def _pipe(cls):
    k, r, V, F = 24, 0.25, [], []
    for x in np.linspace(-2.5, 2.5, 26):
        V += [(x, r * math.cos(2 * math.pi * i / k), r + r * math.sin(2 * math.pi * i / k)) for i in range(k)]
    for s in range(25):
        F += [(s * k + i, s * k + (i + 1) % k, (s + 1) * k + (i + 1) % k, (s + 1) * k + i) for i in range(k)]
    F += [tuple(range(k))[::-1], tuple(25 * k + i for i in range(k))]
    beds = [(f"B{i}", box(0.45, 4.0, 0.12), (x, 0, 0)) for i, x in enumerate((4.25, 7.75))]
    return cls([("Pipe", (V, F))], (6, 0, 0.12), [], [], mass=1.15, env=[*beds, ("DECK", box(7, 6, 1.0), (-6, 0, 0))]), (-6, 0, 1.0)


def pipe_in_two_chokes():
    """A pipe on two beds in two choked chains, 3° off level -> a deck."""
    return _pipe(Round)


def pipe_in_a_basket():
    """The pipe in one web sling twice round it."""
    return _pipe(Basket)


LIFTS = [one_leg, three_legs_bumpy, spreader_down_a_slope, tower_under_a_leg, fine_beam_bed_to_bed, cad_beam_off_a_bed,
         cad_beam_onto_a_bed, cad_crate_on_timbers, cad_frame_onto_a_low_bed, cad_crate_onto_a_bump, pipe_in_two_chokes,
         pipe_in_a_basket]


@pytest.mark.parametrize("make", LIFTS, ids=lambda f: f.__name__)
def test_the_lift_starts_and_ends_standing_and_its_slings_go_through_nothing(make):
    lift, point = make()
    lift.propose(point)
    rows = lift.film(every=20)
    bad = []
    tol = TOL + (0.03 if isinstance(lift, Round) else 0.0)              # a pipe may lie on the sling under it

    def worst(what, seen, limit):
        seen = [(abs(v), f) for v, f in seen]
        if seen and max(seen)[0] > limit:
            bad.append(f"{what}: {max(seen)[0]:.3f} at frame {max(seen)[1]} of {lift.end}")
    worst("in the ground, m", [(min(r[1], 0.0), r[0]) for r in rows], tol)
    worst("in the air while it stands or turns on its corner, m",
          [(max(r[1], 0.0), r[0]) for r in rows if r[0] < lift.off_at - 1 or r[0] > lift.on_at + 1], tol)
    ropes = [(r[3], r[0]) for r in rows if r[3] is not None]
    worst("a sling's end off its shackle, m", [(q["off"], f) for q, f in ropes], OFF)
    worst("a sling in the load, m", [(q["through"], f) for q, f in ropes], 0.02)
    worst("a sling in the ground, m", [(q["under"], f) for q, f in ropes], 0.02)
    worst("a sling's length, share", [(q["long"] - 1.0, f) for q, f in ropes], LONG)
    worst("the sling round the part slides into it, m", [(q["band"], f) for q, f in ropes], 0.02)
    # no jump: near the ends every frame was looked at
    for a, b in zip(rows, rows[1:]):
        if b[0] == a[0] + 1:
            step = np.linalg.norm((b[5] - a[5])[:3, :3] @ np.array([6.0, 0.0, 0.0]) + (b[5] - a[5])[:3, 3])
            if step > 0.05:
                bad.append(f"a jump of {step:.3f} m at frame {b[0]}")
    assert not bad, "; ".join(bad)


# ---------------------------------------------------------------------------------------------------------------------
# film length

def _small():
    return Lift([("Frame", box(4, 2, 0.8))], (6, 0, 0), _four(1.6, 0.8, 0.8), [3.0, 3.0, 3.2, 3.2], mass=6, sling="builtin:CH8-4L-13",
                env=[("DECK", box(6, 6, 1.0), (-6, 1, 0))])


def test_film_length_long_and_too_short():
    _a, _BL, LF, _LG, LP, _RG = _m()
    lift = _small()
    lift.propose((-6, 1, 1.0))
    own = lift.end
    anim = LP.path_anim(lift.sc)
    for want in (120.0, 5.0):
        lift.sc.fresing.lift_film_s = want
        lift.build()
        secs = (lift.end - 1) * lift.sc.render.fps_base / lift.sc.render.fps
        said, warn = LF.state(lift.sc)
        assert all(b.duration >= b.lift_least - 1e-3 for b in anim.blocks)
        if want == 120.0:
            assert secs == pytest.approx(120.0, abs=0.5) and not warn
        else:
            assert 5.0 < secs < own / 24.0 and warn and f"{math.ceil(LF.numbers(anim)[1] - 0.05):.0f} s is the shortest" in said
        for f in (1, lift.end):
            lift.sc.frame_set(f)
            assert abs(lift.gap()[0]) < TOL


def test_film_length_given_before_the_first_proposal_counts():
    lift = _small()
    lift.propose((-6, 1, 1.0), film=120.0)
    assert (lift.end - 1) * lift.sc.render.fps_base / lift.sc.render.fps == pytest.approx(120.0, abs=0.5)


def test_a_proposed_lift_builds_without_a_warning():
    """'Two steps move … at the same time' for steps the app itself wrote one after the other."""
    lift, point = one_leg()
    lift.propose(point)
    assert lift.notes["warnings"] == []


# ---------------------------------------------------------------------------------------------------------------------
# around it

def test_clear_propose_again_save_and_open(tmp_path):
    animation, _BL, _LF, LG, LP, RG = _m()
    lift = _small()
    lift.propose((-6, 1, 1.0))
    film = LG.LAST["H"] @ LG.LAST["D"]
    lift.sc.frame_set(1)
    animation.clear_keys(lift.sc)
    T._update()
    assert np.abs(lift.pose() - lift.E0).max() < 1e-6
    assert all(np.abs(lift.sling_verts(o) - lift.straight[o.name]).max() < 1e-5 and o.data.shape_keys is None for o in lift.slings())
    lift.build()
    lift.sc.frame_set(lift.end)
    lift.propose((-6, 1, 1.0))
    assert len(lift.sc.fresing.animations) == 1 and np.abs(LG.LAST["H"] @ LG.LAST["D"] - film).max() < 1e-4
    path = str(tmp_path / "lift.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    ld = sc.fresing.lifting.loads[0]
    sc.frame_set(1)
    assert np.abs(RG.rest_matrix(ld) - film[0]).max() < 1e-4
    animation.bake(sc, LP.path_anim(sc))
    assert np.abs(LG.LAST["H"] @ LG.LAST["D"] - film).max() < 1e-4


def test_other_legs_and_the_old_proposal_is_said_where_the_user_looks():
    """Hung again with longer legs, the old proposal: Check the path must say it (its film is wrong)."""
    animation, BL, _LF, _LG, LP, RG = _m()
    lift = _small()
    lift.propose((-6, 1, 1.0))
    animation.clear_keys(lift.sc)
    for p in lift.ld.points:
        p.length = 4.0
    RG.hang(lift.sc, lift.c, lift.ld)
    T._update()
    lift.look()
    out = LP.check(lift.sc)
    lift.sc.frame_set(1)
    assert lift.gap()[0] > -TOL or "Propose again" in BL.plan(lift.sc).message, \
        f"{-lift.gap()[0]:.2f} m in the ground, message: {BL.plan(lift.sc).message} ({len(out['rows'])} rows)"


def test_a_level_end_is_not_said_to_be_off_level():
    """A load that stands on a slope in the project and is put flat on a deck."""
    lift = Lift([("Rack", grid_box(3.2, 1.4, 1.6))], (6, 0, 1.0), [(-1.1, 0, 1.6), (1.1, 0, 1.6)], [3.4, 3.4], mass=6,
                turn=(math.degrees(math.atan(0.14)), 0, 0), sling="builtin:WR-2L-26",
                env=[("SLOPE", land(lambda _a, b: 0.14 * b + 1.0, x=(2, 10), y=(-4, 4), step=1.0)), ("DECK", box(6, 6, 2.2), (-6, 1, 0))])
    lift.propose((-6, 1, 2.2))
    lift.sc.frame_set(lift.end)
    assert abs(lift.gap()[0]) < TOL and np.array(lift.parts[0].matrix_world)[2, 2] > math.cos(math.radians(0.2))
    assert not [n for n in lift.pr.notes if "off level" in n]


def test_hang_it_level():
    """Four chains, the load comes level within 1° and no leg gets longer; one leg: refused in words, nothing changed."""
    lift = Lift([("Frame", box(4, 2, 0.8))], (6, 0, 0), _four(1.6, 0.8, 0.8), 3.0, mass=6, cog=(0.3, 0.1, 0.4), sling="builtin:CH8-4L-13")
    assert lift.tilt > 3.0
    assert bpy.ops.fresing.lifting_level() == {"FINISHED"}
    T._update()
    assert lift.lies() < 1.0 and all(p.length <= 3.0 + 1e-6 for p in lift.ld.points)
    lift = Lift([("Block", box(1.6, 1.0, 0.9))], (6, 0, 0), [(0.1, 0, 0.9)], 3.0, mass=3, cog=(0.3, 0, 0.4), sling="builtin:CH8-1L-13")
    was = lift.lies()
    assert bpy.ops.fresing.lifting_level() == {"CANCELLED"} and lift.lies() == pytest.approx(was)


# ---------------------------------------------------------------------------------------------------------------------
# after the tester's report (the author's)

def test_set_down_where_the_film_shows_it_standing():
    """Set down at the film's last frame tipped the load up again: it stays as shown."""
    _a, _BL, _LF, _LG, _LP, RG = _m()
    lift = _small()
    assert lift.tilt > 2.0
    lift.propose((-6, 1, 1.0))
    lift.sc.frame_set(lift.end)
    T._update()
    was, hook = lift.pose().copy(), lift.hook().copy()
    words = RG.set_down(lift.sc, lift.ld)
    T._update()
    assert np.abs(lift.pose() - was).max() < 1e-4 and np.abs(lift.hook() - hook).max() < 1e-6, words
    assert abs(lift.gap()[0]) < 0.005 and lift.lies() < 0.1 and "hook went" not in words


def test_a_load_drawn_into_what_it_stands_on_is_said():
    lift = Lift([("Plate", grid_box(3, 2, 0.5))], (6, 0, 0), _four(1.2, 0.8, 0.5), 3.0, mass=5, env=[("BUMP", box(0.5, 0.5, 0.06), (6, 0, 0))])
    pr = lift.propose((-6, 1, 0.0))
    assert any("0.06 m inside" in n and "BUMP" in n for n in pr.notes), pr.notes


def test_a_collection_instance_carries_the_load_too():
    """What a collection draws a second time is no part of its own: the rays through the scene find it."""
    lift = Lift([("Beam", box(6, 0.5, 0.6))], (6, 0, 0), [(-2, 0, 0.6), (2, 0, 0.6)], 3.2, mass=4, cog=(0.3, 0, 0.3),
                sling="builtin:WR-2L-20")
    coll = bpy.data.collections.new("Bed")
    ob = mesh_ob(lift.sc, "BED", box(2.4, 8, 1.1))
    lift.sc.collection.objects.unlink(ob)
    coll.objects.link(ob)
    emp = bpy.data.objects.new("Bed here", None)
    emp.instance_type, emp.instance_collection, emp.location = "COLLECTION", coll, (-6, 0, 0)
    lift.sc.collection.objects.link(emp)
    T._update()
    lift.env = [mesh_ob(lift.sc, "MEASURE", box(2.4, 8, 1.1), (-6, 0, 0))]
    lift.look()
    lift.sc.collection.objects.unlink(lift.env[0])
    T._update()
    lift.propose((-6, 1, 1.1))
    lift.sc.frame_set(lift.end)
    assert abs(lift.gap()[0]) < TOL and lift.lies() < 0.5


def test_the_web_page_gets_straight_slings():
    """A sling goes into the 3D page as one stiff thing: straight, not as slack as at the frame shown."""
    _a, _BL, _LF, LG, _LP, _RG = _m()
    lift = _small()
    ob = lift.slings()[0]

    def drawn():
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        return np.array([v.co[:] for v in me.vertices])
    base = drawn()
    lift.propose((-6, 1, 1.0))
    lift.sc.frame_set(1)
    slack = np.abs(drawn() - base).max()
    st = LG.web_begin(lift.sc)
    assert slack > 0.05 and st and np.abs(drawn() - base).max() < 1e-5
    LG.web_end(st)
    T._update()
    assert np.abs(drawn() - base).max() == pytest.approx(slack, abs=1e-5)


def test_at_sea_the_load_stands_on_the_deck_that_moves(tmp_path):
    """A rough sea: the load stands still on the deck as the ship sees it, though the hook over it moves."""
    import test_lifting_at_sea as A
    animation, BL, _LF, LG, LP, RG = _m()
    from fresing_render.blender import vessel_motion as VM
    T.OUT = str(tmp_path)
    sc = T._new()
    c, ld = T._crane(sc), T._skid(sc)
    T._above(sc, c, ld)
    RG.hang(sc, c, ld)
    P = RG.load_points(ld, rest=True)
    deck = mesh_ob(sc, "DECK", box(24, 24, 0.4), (P[:, 0].mean(), P[:, 1].mean(), P[:, 2].min() - 0.4), part=True)
    up = next(o for o in sc.objects if o.name.startswith("CONTAINER")).parent
    deck.parent, deck.matrix_parent_inverse = up, up.matrix_world.inverted()
    T._update()
    A.sea_on(sc, "SEA")
    sc.fresing.sea_state = "ROUGH"
    sc.frame_set(1)
    T._update()
    with VM.at_rest(sc):
        hook = BL.hook_world(sc, c)
        top, still = P[:, 2].min(), np.linalg.inv(np.array(deck.matrix_world))
    assert LP.propose(sc, point=(hook[0], hook[1] + 3.0, top)).ok
    assert animation.bake(sc, LP.path_anim(sc))["warnings"] == []
    s, tilts = LG.LAST["spans"], []
    for f in (1, 20, s["take"][1] - 20, s["put"][1] - 20, sc.frame_end):
        sc.frame_set(f)
        M = np.array(deck.matrix_world) @ still
        tilts.append(math.degrees(math.acos(min(1.0, M[2, 2]))))
        M = np.linalg.inv(M)
        Q = RG.load_points(ld) @ M[:3, :3].T + M[:3, 3]
        assert abs(Q[:, 2].min() - top) < 0.003, f
    assert max(tilts) > 1.0
