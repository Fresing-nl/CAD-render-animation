"""Task 0904f2: how long it takes beside a machine of 25,000 parts. ``~/venv/bin/python measure.py <km>`` (1 or 25)."""

import statistics
import sys
import time

from shots import *  # noqa: F401,F403,I001 - it finds the app
from fresing_render.blender import rail_side as SB
from fresing_render.core import rail_side as SD


def machine(sc, n=25000):
    me = []
    for i in range(500):
        m = bpy.data.meshes.new("part")
        m.from_pydata([(0, 0, 0), (0.2, 0, 0), (0.2, 0.1 + i * 1e-4, 0), (0, 0.1, 0), (0, 0, 0.1), (0.2, 0, 0.1), (0.2, 0.1, 0.1), (0, 0.1, 0.1)], [],
                      [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)])
        me.append(m)
    c = bpy.data.collections.new("machine")
    sc.collection.children.link(c)
    for i in range(n):
        ob = bpy.data.objects.new("part", me[i % 500])
        ob.location = (i % 100 * 0.4, 30 + i // 100 % 25 * 0.4, i // 2500 * 0.4)
        c.objects.link(ob)


def memory():
    return int(next(l for l in open("/proc/self/status") if l.startswith("VmRSS")).split()[1]) / 1024


def steps(sc):
    """One part of the machine moved: what the view needs."""
    ob = sc.collection.children["machine"].objects[7]
    out = []
    for i in range(12):
        ob.location.z = 0.01 * i
        t = time.perf_counter()
        bpy.context.view_layer.update()
        out.append(time.perf_counter() - t)
    return 1000 * statistics.median(out[2:])


km = float(sys.argv[1])
sc = fresh()
machine(sc)
L = 1000 * km
pts = ((-0.4 * L, 0), (0.6 * L, 0)) if km < 5 else ((-0.4 * L, 0), (0.0, 0), (0.3 * L, 0.05 * L), (0.6 * L, 0.05 * L))
rails.put(sc, N.Net("NL", (N.Track("t1", pts, use="main"), N.Track("t2", (), beside=("t1", 4.0), use="main"))))
bpy.context.view_layer.update()
a, m0 = steps(sc), memory()
t = time.perf_counter()
RB.put(sc, W.Wire())
bpy.context.view_layer.update()
print(f"{km} km: the overhead line {time.perf_counter() - t:.2f} s", flush=True)
b, m1 = steps(sc), memory()
t = time.perf_counter()
mid = 0.4 * L
SB.put(sc, SD.Side(longs=(SD.Long("p", "platform", "t1", mid - 100, mid + 100, -1), SD.Long("q", "platform", "t2", mid - 100, mid + 100, 1), SD.Long("f", "fence_mesh", "t1", 0, L, -1))))
bpy.context.view_layer.update()
print(f"everything beside it {time.perf_counter() - t:.2f} s, {len(RB.beside(sc).things)} things", {k: round(v, 2) for k, v in RB.TIMES.items()})
c, m2 = steps(sc), memory()
i = next(i for i, q in enumerate(RB.beside(sc).things) if q.kind == "signal")
t = time.perf_counter()
SB.move_thing(sc, i, RB.beside(sc).things[i].m + 5)
bpy.context.view_layer.update()
print(f"a signal moved {time.perf_counter() - t:.2f} s")
i = next(i for i, q in enumerate(RB.beside(sc).things) if q.kind == "signal")
SB.set_signal(sc, i, ((1, "go"), (40, "stop")))
out = []
for f in range(1, 14):
    t = time.perf_counter()
    sc.frame_set(f)
    out.append(time.perf_counter() - t)
print(f"one change in the view: tracks alone {a:.0f} ms, with the line {b:.0f} ms, with everything {c:.0f} ms; a frame with a signal that changes {1000 * statistics.median(out[2:]):.0f} ms")
print(f"memory on top: line {m1 - m0:.0f} MB, the rest {m2 - m1:.0f} MB")
