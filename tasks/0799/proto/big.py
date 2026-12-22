"""Study 0799 prototype: big landscapes in the 3D view. Not app code. Two ideas on top of 0628's plants:

A  whole squares ("cells") of plants hidden behind hills are skipped (the ground's own heights are asked, no graphics
   card needed);
B  three steps by SIZE ON SCREEN: near = the app's plants as now; middle = every plant an 8-triangle shape, all plants of
   a cell ONE mesh; far = one canopy surface per cell (small plants are left out there).

Which cell shows what hangs on where the eye IS, not where it looks: turning the view costs nothing."""
import time

import bpy
import numpy as np

NEAR_PX, MID_PX, GONE_PX = 40.0, 12.0, 3.0
NEAR, MID, FAR, SKIP = 1, 2, 3, 0


def flat_mesh(name, V, F, mats, smooth=False):
    """A mesh of triangles from arrays (fast)."""
    me = bpy.data.meshes.new(name)
    if len(F):
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(len(F) * 3)
        me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype=np.int32))
        me.update(calc_edges=True)
        if not smooth:
            me.shade_flat()
    for m in mats:
        me.materials.append(m)
    return me


def merged(p, height, radius):
    """Every plant of ``p`` a round-looking crown: 6 corners, 8 triangles, widest at 0.6 of its height: (V, F)."""
    n = len(p["x"])
    a = p["yaw"][:, None] + np.arange(4)[None] * (np.pi / 2)
    s = p["scale"][:, None]
    ring = np.stack([p["x"][:, None] + np.cos(a) * radius * s, p["y"][:, None] + np.sin(a) * radius * s,
                     p["z"][:, None] + 0.6 * height * s + 0 * a], 2)
    top = np.stack([p["x"], p["y"], p["z"] + 0.93 * height * p["scale"]], 1)[:, None]
    low = np.stack([p["x"], p["y"], p["z"] + 0.25 * height * p["scale"]], 1)[:, None]
    V = np.concatenate([ring, top, low], 1).reshape(-1, 3)
    f = np.array([(k, (k + 1) % 4, 4) for k in range(4)] + [((k + 1) % 4, k, 5) for k in range(4)])
    return V, (f[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3)


class Big:
    def __init__(self, scene, t, layers, cell, MS):
        """``layers``: [(app layer id, points dict, height m, radius m, tree?)]"""
        self.scene, self.t, self.MS, self.cell = scene, t, MS, float(cell)
        x0, y0, x1, y1 = t.rect
        self.x0, self.y0 = x0, y0
        self.nx, self.ny = int(np.ceil((x1 - x0) / cell)), int(np.ceil((y1 - y0) / cell))
        self.n = self.nx * self.ny
        i, j = np.meshgrid(np.arange(self.nx), np.arange(self.ny))
        self.cx = x0 + (i.ravel() + 0.5) * cell
        self.cy = y0 + (j.ravel() + 0.5) * cell
        g = np.linspace(0.0, 1.0, 9)
        gx, gy = np.meshgrid(g, g)
        X = np.clip(x0 + (i.ravel()[:, None] + gx.ravel()) * cell, x0, x1)
        Y = np.clip(y0 + (j.ravel()[:, None] + gy.ravel()) * cell, y0, y1)
        some = [0, 4, 8, 20, 24, 36, 40, 44, 56, 60, 72, 76, 80]      # points of each cell asked for "hidden?"
        Z = t.height(X, Y)
        top = Z.max(1, keepdims=True)                                 # a hill top inside the cell counts too
        self.PX, self.PY = X[:, some].astype(np.float32), Y[:, some].astype(np.float32)
        self.PZ = np.maximum(Z[:, some], top - 0.25 * cell).astype(np.float32)
        s = max(cell / 8.0, 4.0)
        k = 4
        m = int(np.ceil((x1 - x0) / s))
        fx = np.clip(x0 + (np.arange(m * k + 1)) * s / k, x0, x1)
        fy = np.clip(y0 + (np.arange(m * k + 1)) * s / k, y0, y1)
        Z = t.height(*np.meshgrid(fx, fy))
        low = np.min([Z[b:b + m * k:1, a:a + m * k] for a in (0, 1) for b in (0, 1)], 0)
        self.low = (low.reshape(m, k, m, k).min((1, 3)).astype(np.float32), s)
        self.root = bpy.data.collections.new("Big sources")
        scene.collection.children.link(self.root)
        self.layers, self.times = [], {}
        t0 = time.perf_counter()
        for lid, p, h, r, tree in layers:
            self.layers.append(self._layer(lid, p, h, r, tree))
        self.times["make_s"] = time.perf_counter() - t0
        for lc in scene.view_layers[0].layer_collection.children:
            if lc.collection == self.root:
                lc.exclude = True

    def _layer(self, lid, p, h, r, tree):
        c = (np.minimum((p["y"] - self.y0) // self.cell, self.ny - 1) * self.nx
             + np.minimum((p["x"] - self.x0) // self.cell, self.nx - 1)).astype(np.int64)
        o = np.argsort(c, kind="stable")
        p = {k: v[o] for k, v in p.items()}
        at = np.searchsorted(c[o], np.arange(self.n + 1))
        mat = [self.MS._material("leaf_crown" if tree else "leaf_bush")]
        cm, cc = bpy.data.collections.new(f"mid {lid}"), bpy.data.collections.new(f"canopy {lid}")
        self.root.children.link(cm)
        self.root.children.link(cc)
        if tree:
            Z, C = self._tops(p, h, r)
        for k in range(self.n):
            q = {n: v[at[k]:at[k + 1]] for n, v in p.items()}
            V, F = merged(q, h, r)
            cm.objects.link(bpy.data.objects.new(f"m{lid}{k:05d}", flat_mesh("m", V, F, mat, True)))
            if tree:
                V, F = self._canopy(Z, C, k)
                cc.objects.link(bpy.data.objects.new(f"c{lid}{k:05d}", flat_mesh("c", V, F, mat, True)))
        me = bpy.data.meshes.new(f"cells {lid}")
        me.vertices.add(self.n)                                     # all at the origin: the cells hold world places
        me.attributes.new("lod", "INT", "POINT")
        me.attributes.new("idx", "INT", "POINT").data.foreach_set("value", np.arange(self.n, dtype=np.int32))
        ob = bpy.data.objects.new(f"Big cells {lid}", me)
        self.scene.collection.objects.link(ob)
        ob.modifiers.new("cells", "NODES").node_group = cells_group(cm, cc if tree else None)
        return {"id": lid, "p": p, "at": at, "h": h * 1.1, "tree": tree, "cells": ob, "lod": None,
                "ob": self.MS.layer_object(self.scene, lid)}

    def _tops(self, p, h, r):
        """The whole site's canopy, a point every 4 m: the highest crown over each point, and where there is any."""
        s = self.cs = 4.0
        m = int(round(self.cell / s))
        W, H = self.nx * m + 1, self.ny * m + 1
        gx, gy = np.meshgrid(self.x0 + np.arange(W) * s, self.y0 + np.arange(H) * s)
        x0, y0, x1, y1 = self.t.rect
        ground = self.t.height(np.clip(gx, x0, x1), np.clip(gy, y0, y1)).astype(np.float64)
        up = np.zeros((H, W))
        i, j = np.floor((p["x"] - self.x0) / s).astype(int), np.floor((p["y"] - self.y0) / s).astype(int)
        for di in (-1, 0, 1, 2):
            for dj in (-1, 0, 1, 2):
                a, b = np.clip(i + di, 0, W - 1), np.clip(j + dj, 0, H - 1)
                d2 = (gx[b, a] - p["x"]) ** 2 + (gy[b, a] - p["y"]) ** 2
                np.maximum.at(up, (b, a), h * p["scale"] * (0.93 - 0.33 * d2 / (r * 1.6) ** 2))
        cover = (up[:-1, :-1] > 0) & (up[1:, 1:] > 0) & (up[:-1, 1:] > 0) & (up[1:, :-1] > 0)
        return np.stack([gx, gy, ground + np.maximum(up, 0.0)], 2), cover

    def _canopy(self, Z, C, k):
        """The cell's piece of the canopy (its edge points are its neighbour's too: no gap)."""
        m = int(round(self.cell / self.cs))
        a, b = (k % self.nx) * m, (k // self.nx) * m
        V = Z[b:b + m + 1, a:a + m + 1].reshape(-1, 3)
        jj, ii = np.nonzero(C[b:b + m, a:a + m])
        q = jj * (m + 1) + ii
        return V, np.concatenate([np.stack([q, q + 1, q + m + 2], 1), np.stack([q, q + m + 2, q + m + 1], 1)])

    # -------------------------------------------------------------------------------- which cell shows what

    def hidden(self, eye, h, steps=64):
        """True per cell when the ground stands between the eye and every asked point ``h`` m above the cell. The ground
        is asked on a coarse grid that holds the LOWEST height of each square: a gap over a hill is never missed."""
        x0, y0, _x1, _y1 = self.t.rect
        G, s = self.low
        u = (np.arange(1, steps + 1, dtype=np.float32) / (steps + 1.0))[None, None]
        px, py, pz = self.PX[..., None], self.PY[..., None], self.PZ[..., None] + h
        i = np.clip((eye[0] - x0 + (px - eye[0]) * u) / s, 0, G.shape[1] - 1).astype(np.int32)
        j = np.clip((eye[1] - y0 + (py - eye[1]) * u) / s, 0, G.shape[0] - 1).astype(np.int32)
        return (G[j, i] > eye[2] + (pz - eye[2]) * u).any(2).all(1)

    def levels(self, ly, eye, f_px, hills, steps):
        d = np.hypot(np.maximum(np.abs(self.cx - eye[0]) - self.cell / 2, 0),
                     np.maximum(np.abs(self.cy - eye[1]) - self.cell / 2, 0))
        px = ly["h"] * f_px / np.maximum(np.hypot(d, eye[2] - self.PZ.mean(1)), 1.0)
        lod = np.full(self.n, NEAR, np.int32)
        if steps:
            lod[px < NEAR_PX] = MID
            lod[px < (MID_PX if ly["tree"] else GONE_PX)] = FAR if ly["tree"] else SKIP
        if hills:
            lod[self.hidden(eye, ly["h"] * 1.25) & (d > self.cell)] = SKIP
        return lod

    def update(self, eye, f_px, hills=True, steps=True):
        """Every layer's cells for this eye. Returns (ms, plants near / middle / under a canopy / skipped)."""
        t0 = time.perf_counter()
        tot = np.zeros(4, np.int64)
        for ly in self.layers:
            lod = self.levels(ly, eye, f_px, hills, steps)
            cnt = np.diff(ly["at"])
            for k, v in enumerate((NEAR, MID, FAR, SKIP)):
                tot[k] += cnt[lod == v].sum()
            if ly["lod"] is not None and np.array_equal(lod, ly["lod"]):
                continue
            if ly["lod"] is None or not np.array_equal(lod == NEAR, ly["lod"] == NEAR):
                keep = np.repeat(lod == NEAR, cnt)
                self.MS._write_mesh(ly["ob"].data, {k: v[keep] for k, v in ly["p"].items()})
            me = ly["cells"].data
            me.attributes["lod"].data.foreach_set("value", lod)
            me.update()
            ly["lod"] = lod
        bpy.context.view_layer.update()
        return (time.perf_counter() - t0) * 1000.0, [int(v) for v in tot]

    def off(self):
        """The app as it is today: every plant its own shape."""
        for ly in self.layers:
            self.MS._write_mesh(ly["ob"].data, ly["p"])
            me = ly["cells"].data
            me.attributes["lod"].data.foreach_set("value", np.zeros(self.n, np.int32))
            me.update()
            ly["lod"] = None
        bpy.context.view_layer.update()


def cells_group(mid, canopy):
    ng = bpy.data.node_groups.new("Big cells", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go, join = N.new("NodeGroupInput"), N.new("NodeGroupOutput"), N.new("GeometryNodeJoinGeometry")

    def attr(name):
        a = N.new("GeometryNodeInputNamedAttribute")
        a.data_type = "INT"
        a.inputs["Name"].default_value = name
        return next(s for s in a.outputs if s.name == "Attribute" and s.enabled)
    for coll, level in ((mid, MID), (canopy, FAR)):
        if coll is None:
            continue
        ci = N.new("GeometryNodeCollectionInfo")
        ci.inputs["Collection"].default_value = coll
        ci.inputs["Separate Children"].default_value = True
        cmp = N.new("FunctionNodeCompare")
        cmp.data_type, cmp.operation = "INT", "EQUAL"
        ins = [s for s in cmp.inputs if s.enabled]
        L.new(attr("lod"), ins[0])
        ins[1].default_value = level
        iop = N.new("GeometryNodeInstanceOnPoints")
        L.new(gi.outputs[0], iop.inputs["Points"])
        L.new(cmp.outputs[0], iop.inputs["Selection"])
        L.new(ci.outputs[0], iop.inputs["Instance"])
        iop.inputs["Pick Instance"].default_value = True
        L.new(attr("idx"), iop.inputs["Instance Index"])
        L.new(iop.outputs[0], join.inputs[0])
    L.new(join.outputs[0], go.inputs[0])
    return ng
