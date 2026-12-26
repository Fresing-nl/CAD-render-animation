"""Task 0504: time per wrap and triangles per sling at 1 / 8 / 40 slings (the web machine, 4 cores, one thread).

    ~/venv/bin/python tasks/0504/measure.py

For N slings round N invented parts (pipes Ø610, box beams, spool legs – a part each, so each wrap slices its own
part's mesh only): the section, the curve, the wrap (choke at the natural place), the hang of each part on its own hook,
and the mesh of each kind (round / web / chain) – then the same meshes written into Blender (bpy module) with
foreach_set. Prints a table and writes measure.json.
"""

from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import models as M          # noqa: E402
import rig as R             # noqa: E402
import slingmesh as SM      # noqa: E402

KINDS = {"round": lambda: R.round_sling(3.0, 3.0), "web": lambda: R.web_sling(3.0, 3.0),
         "chain": lambda: R.chain_sling(13, 5.3, 3.0)}


def parts(n):
    out = []
    for i in range(n):
        k = i % 3
        if k == 0:
            V, T, info = M.pipe(length=3.0)
            spot = np.array([0.0, 0.0, 0.61])
        elif k == 1:
            V, T, info = M.box_beam(length=3.0)
            spot = np.array([0.0, 0.0, 0.30])
        else:
            V, T, info = M.spool()
            spot = np.array([2.5, 1.4, 0.503])
        out.append((V, T, info, spot))
    return out


def run(n, kind, write=False):
    ps = parts(n)
    t_sec = t_wrap = t_hang = t_mesh = 0.0
    tris = 0
    meshes = []
    for V, T, info, spot in ps:
        e = R.End("A", V, T, spot, "choke", KINDS[kind]())
        t = time.perf_counter()
        R.prepare(e)
        t_sec += time.perf_counter() - t
        top = spot + np.array([0.0, 0.0, 2.2])
        t = time.perf_counter()
        R.place_end(e, top)
        t_wrap += time.perf_counter() - t
        t = time.perf_counter()
        res = R.solve([e], info["mass"], info["cog"], top + np.array([0, 0, 0.5]))
        t_hang += time.perf_counter() - t
        t = time.perf_counter()
        path = R.world_path(e, np.asarray(res.hang.poses[0]), res.hang.hook)
        if kind == "round":
            m = SM.round_sling(SM.smooth(path, 0.04, 2), e.sling["d"] * 0.8)
        elif kind == "web":
            m = SM.band(SM.smooth(path, 0.04, 2), e.sling["width"], e.sling["thickness"], e.sec.n)
        else:
            m = SM.chain(SM.smooth(path, 0.04, 1), e.sling["d"])
        t_mesh += time.perf_counter() - t
        tris += m.triangles
        meshes.append(m)
    t_write = None
    if write:
        import bpy
        t = time.perf_counter()
        for i, m in enumerate(meshes):
            V = m.verts.astype(np.float32)
            Tr = m.tris.astype(np.int32)
            me = bpy.data.meshes.new(f"s{i}")
            me.vertices.add(len(V))
            me.vertices.foreach_set("co", V.ravel())
            me.loops.add(Tr.size)
            me.loops.foreach_set("vertex_index", Tr.ravel())
            me.polygons.add(len(Tr))
            me.polygons.foreach_set("loop_start", np.arange(0, Tr.size, 3, dtype=np.int32))
            me.update(calc_edges=True)
            ob = bpy.data.objects.new(f"s{i}", me)
            bpy.context.scene.collection.objects.link(ob)
        t_write = time.perf_counter() - t
    return {"n": n, "kind": kind, "section_ms": 1000 * t_sec / n, "wrap_ms": 1000 * t_wrap / n,
            "hang_ms": 1000 * t_hang / n, "mesh_ms": 1000 * t_mesh / n, "tris_per_sling": tris // n,
            "tris_total": tris, "write_ms_total": None if t_write is None else 1000 * t_write,
            "all_ms_total": 1000 * (t_sec + t_wrap + t_hang + t_mesh + (t_write or 0.0))}


if __name__ == "__main__":
    rows = []
    for n in (1, 8, 40):
        for kind in KINDS:
            rows.append(run(n, kind, write=True))
            r = rows[-1]
            print(f"{n:3d} {kind:6s} section {r['section_ms']:6.1f} ms  wrap {r['wrap_ms']:6.1f}  hang {r['hang_ms']:6.1f}  "
                  f"mesh {r['mesh_ms']:6.1f}  tris/sling {r['tris_per_sling']:6d}  write all {r['write_ms_total']:7.1f} ms  "
                  f"total {r['all_ms_total']:8.1f} ms")
    with open(os.path.join(HERE, "measure.json"), "w") as f:
        json.dump(rows, f, indent=1)
