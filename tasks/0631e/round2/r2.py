"""Route 2, step 3: the small file played in a loop. A handler puts the frame's points into two meshes; Geometry Nodes only
turn them into drops (radius, material). Rocks, skin at the lip, mist and materials are the same as route 1's."""
import os

import bpy
import numpy as np

import lib2 as L
import r1
from lib2 import FOOT, X0

HERE = os.path.dirname(os.path.abspath(__file__))


def show_tree():
    ng = bpy.data.node_groups.new("FR2 show drops", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = L.N(ng)
    gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
    r = n.node("GeometryNodeInputNamedAttribute", data_type="FLOAT")
    r.inputs["Name"].default_value = "rad"
    n.put(go.inputs[0], n.node("GeometryNodeMeshToPoints", gi.outputs[0], None, None, r.outputs[0]).outputs[0])
    return ng


class Player:
    def __init__(self, path, mats, move=(0, 0, 0), stretch=(1, 1, 1)):
        z = np.load(path)
        self.lo, self.hi, self.vs = z["lo"].astype(float), z["hi"].astype(float), float(z["vscale"])
        self.move, self.st = np.array(move, float), np.array(stretch, float)
        self.d, self.ob = {}, {}
        ng = show_tree()
        for key in ("drop", "foam"):
            n = z[key + "_n"]
            c, dim = np.cumsum(z[key + "_c"].astype(np.int64)), z["dim"]
            q = np.stack([c // (dim[1] * dim[2]), c // dim[2] % dim[1], c % dim[2]], 1)
            p = self.lo + (q + (z[key + "_p"].T + 0.5) / 256) * 0.16
            self.d[key] = (np.concatenate([[0], np.cumsum(n)]), p.astype(np.float32), z[key + "_v"].T)
            ob = bpy.data.objects.new("FR2 sim " + key, bpy.data.meshes.new("FR2 sim " + key))
            bpy.context.scene.collection.objects.link(ob)
            ob.data.materials.append(mats[key])
            md = ob.modifiers.new("show", "NODES")
            md.node_group = ng
            self.ob[key] = ob
        self.surf, self.lay, self.level = z["surf"], z["lay"], float(z["level"])
        self.pool = None

    def place(self, p):
        return (p - (X0, 0, FOOT)) * self.st + (X0, 0, FOOT) + self.move

    def frame(self, f):
        k = (f - 1) % len(self.surf)
        rng = np.random.default_rng(1)
        for key, (at, P, V) in self.d.items():
            a, b = at[k], at[k + 1]
            p = self.place(P[a:b].astype(float))
            v = (V[a:b] * self.vs * self.st).astype(np.float32)
            med, lo, hi = ((0.0034, 0.0013, 0.011) if key == "drop" else (0.0016, 0.0008, 0.005))
            r = np.clip(rng.lognormal(np.log(med), 0.5, b - a), lo, hi).astype(np.float32)
            me = self.ob[key].data
            me.clear_geometry()
            me.vertices.add(b - a)
            me.vertices.foreach_set("co", p.astype(np.float32).ravel())
            me.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.ravel())
            me.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", r)
            me.update()
        if self.pool:
            self.pool(k)


def blur(u, k):
    g = np.exp(-0.5 * (np.arange(-3 * k, 3 * k + 1) / k) ** 2)
    g /= g.sum()
    for ax in (0, 1):
        u = np.apply_along_axis(lambda c: np.convolve(np.pad(c, 3 * k, mode="edge"), g, "valid"), ax, u)
    return u


def water(pl, mat, x0, x1, half, level, name, low=-0.10, white=1.25):
    """The water below: route 1's grid, its heights and foam cover from the simulation, going over into the river."""
    st = 0.035
    xs, ys = np.arange(x0, x1, st), np.arange(-half, half, st)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    cell = 0.04
    end = pl.hi[0] - 0.55
    fi = np.clip(((np.minimum(X, end) - pl.lo[0]) / cell), 0, pl.surf.shape[1] - 1.001)
    fj = np.clip((Y - pl.lo[1]) / cell, 0, pl.surf.shape[2] - 1.001)
    inside = L.sstep(end, end - 1.0, X)
    V0 = np.stack([X.ravel(), Y.ravel(), np.full(X.size, level + 0.012)], 1)
    edge = L.sstep(x1, x1 - 1.6, X)
    ob = L.obj(name, V0, L.P1.grid_faces(*X.shape)[:, ::-1], {"boil": np.zeros(X.size), "edge": edge.ravel()}, mat)
    if ob.data.polygons[0].normal.z < 0:
        ob.data.flip_normals()
    i, j = fi.astype(int), fj.astype(int)
    u, w = fi - i, fj - j

    def pick(g):
        return (g[i, j] * (1 - u) * (1 - w) + g[i + 1, j] * u * (1 - w) + g[i, j + 1] * (1 - u) * w + g[i + 1, j + 1] * u * w)
    trail = np.exp(-np.maximum(X - end, 0) / 2.2)

    def put(k):
        h = blur(pl.surf[k].astype(float) / 255 * 0.30 - 0.12, 2)
        base = np.median(h[-40:-16])
        c = blur(pl.lay[k].astype(float) / 255, 1)
        V = V0.copy()
        V[:, 2] += np.clip((pick(h) - base) * inside, low, 0.16).ravel()
        ob.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        b = np.clip(pick(c) * white * trail, 0, 1.1)
        ob.data.attributes["boil"].data.foreach_set("value", b.astype(np.float32).ravel())
        ob.data.update()
    pl.pool = put
    L.timed(ob)
    return ob


def build(sc, bvh, wn, view):
    mats = {"drop": L.mat_drops("FR2 drops"), "foam": L.mat_drops("FR2 bubbles", 0.86)}
    what = "weir" if view == "weir" else "fall"
    st = tuple(float(v) for v in os.environ.get("FR2_STRETCH", "1,1,1").split(","))
    pl = Player(os.path.join(os.environ.get("FR2_SIM") or os.path.join(HERE, "sim"), f"r2_{what}.npz"), mats, stretch=st)
    pool, skin, mist = L.mat_pool(), L.mat_sheet(0.45 if view == "weir" else 1.0), L.mat_mist()
    at, P, V = pl.d["drop"]
    low = pl.level + 0.10
    p = P[::7].astype(float)
    e = p[(p[:, 2] < low) & (p[:, 2] > pl.level)]
    if what == "fall":
        e = e[(e[:, 0] > X0 + 0.5) & (e[:, 0] < X0 + 2.8)]
        r1.sheet(skin, 0.16)
        water(pl, pool, X0 - 0.3, X0 + 9.0, 4.2, FOOT, "FR2 pool")
        L.points("FR2 mist", r1.mist(e, np.ones(len(e), bool)), mist, card=True)
    else:
        r1.weir_skin(wn, skin, pool)
        end = L.WX + (wn["crest"] - wn["down"]) / ((wn["crest"] - wn["toe"]) / wn["run"])        # where the slope meets the water
        e = e[(e[:, 0] > end - 0.4) & (e[:, 0] < end + 0.8)]
        water(pl, pool, end - 0.5, L.WX + 8.5, 3.3, wn["down"], "FR2 weir pool", -0.02, 1.4)
        L.points("FR2 mist", r1.mist(e, np.ones(len(e), bool), 260, 25, 0.8, 0.8), mist, card=True)

    def on(scene, *_a):
        pl.frame(scene.frame_current)
    bpy.app.handlers.frame_change_pre.append(on)
    pl.frame(sc.frame_current)
    return dict(points=int(np.diff(pl.d["drop"][0]).mean() + np.diff(pl.d["foam"][0]).mean()))
