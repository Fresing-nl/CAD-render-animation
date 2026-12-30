"""1018n · run with 1018c on PYTHONPATH. Pass 1023a's core/build_check.py and optionally a repeat count."""
import importlib.util
import statistics
import sys
import time
from collections import Counter
from types import SimpleNamespace

import bpy
import numpy as np

from fresing_render.blender import buildings as B, building_looks as L
from fresing_render.core import building_draw as D, building_gen as G

spec = importlib.util.spec_from_file_location("build_check", sys.argv[1])
repeats = int(sys.argv[2]) if len(sys.argv) > 2 else 1
check = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def geometry(me):
    xyz = np.empty((len(me.vertices), 3), np.float32)
    ids = np.empty(len(me.loops), np.int32)
    me.vertices.foreach_get("co", xyz.ravel())
    me.loops.foreach_get("vertex_index", ids)
    return xyz[ids]


def inspect(d, me):
    # Keep body and each placed piece separate. Map back through the joined mesh's loop order.
    parts, at = [], 0
    xyz = geometry(me)
    for i, p in enumerate([d.mesh] + [put.placed() for put in d.puts]):
        name = f"{d.puts[i - 1].key[0]} {i}" if i else "body"
        v = xyz[at:at + len(p.V)].astype(float)
        assert np.allclose(v, p.V, atol=1e-5)
        parts.append(SimpleNamespace(name=name, node=0, V=v, T=p.fan()))
        at += len(v)
    assert at == len(xyz)
    return check.inspect(parts)


def run(style, kind):
    faults, total, own, shared = Counter(), [], [], []
    draw, base, extra = [], [], []
    for n in range(10, 20):
        b = G.make(kind, n, style=style)
        age = B.AGE[b.care]
        d = D.draw(b, "close")
        total.append(d.triangles())
        own.append(d.mesh.triangles())
        shared.extend(put.pack.triangles() for put in d.puts)
        me = B.mesh("close", d.whole(), d.number, age)
        orig = geometry(me)
        before = inspect(d, me)
        L.close_mesh(me, age)
        assert np.array_equal(orig, geometry(me))
        assert before == inspect(d, me)
        faults.update((f.kind, f.names[0].split()[0]) for f in before)
        if before:
            print(style, n, before[0], flush=True)
        bpy.data.meshes.remove(me)
        # Warm materials. Measure only the drawing plus the same joined mesh in both cases.
        trials = []
        for _ in range(repeats):
            start = time.perf_counter()
            d = D.draw(b, "close")
            drawn = time.perf_counter()
            me = B.mesh("close", d.whole(), d.number, age)
            middle = time.perf_counter()
            L.close_mesh(me, age)
            stop = time.perf_counter()
            trials.append((drawn - start, middle - start, stop - start))
            bpy.data.meshes.remove(me)
        pure, bare, dressed = np.median(trials, axis=0)
        draw.append(pure)
        base.append(bare)
        extra.append(dressed - bare)
    print("TOTAL", style, min(total), max(total), max(own), max(shared), statistics.median(draw), statistics.median(base),
          statistics.median(np.add(base, extra)), faults, flush=True)
    return list(zip(base, np.add(base, extra)))


all_houses = []
for pair in (("nl_thirties", "row"), ("it_old_town", "shop"), ("gb_thirties", "semi"), ("plain", "row")):
    all_houses.extend(run(*pair))
print("Median time per house", np.median(all_houses, axis=0), "total for 40", np.sum(all_houses, axis=0))
