"""0667 lead – what one step of the editor's "From" / "To" / "Starts at" fields (update=) costs on a big file.

A file of N mesh objects (one shared mesh, like the stress model's parts), lead motions with child rows. Times one set
of a row field through its update (``r.child_from = …``: the update runs ``lead_motions.row_changed`` →
``owner_of`` → ``path_from_id``) against the raw write (``r["child_from"] = …``, what 0572c's strip drag does), and
``owner_of`` alone. Each set is followed by ``view_layer.update()`` (what the app's redraw does).

Run: ~/venv/bin/python tasks/0667/lead/proofs/row_field_cost.py [N]
"""

import statistics
import sys
import time

import bpy  # noqa: I001
import addon_utils

import fresing_render
from fresing_render.blender import lead_motions
from fresing_render.core import lead_motions as core

N = int(sys.argv[1]) if len(sys.argv) > 1 else 11000

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
me = bpy.data.meshes.new("cube")
me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
coll = bpy.data.collections.new("parts")
sc.collection.children.link(coll)
for i in range(N):
    coll.objects.link(bpy.data.objects.new(f"P{i}", me))
bpy.context.view_layer.update()
for k in range(20):
    lead_motions.add(sc, f"Child {k}", [core.Row("", 0.0, 1.0)])
comp = lead_motions.add(sc, "Set up")
for k in range(10):
    r = comp.rows.add()
    r["kind"] = 1
    r["child"] = f"Child {k}"
bpy.context.view_layer.update()
r = comp.rows[5]


def timed(fn, n=15):
    out = []
    for i in range(n):
        t0 = time.perf_counter()
        fn(i)
        bpy.context.view_layer.update()
        out.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(out)


def by_update(i):
    r.child_from = float(i % 50)


def raw(i):
    r["child_from"] = float(i % 50)


def owner(i):
    lead_motions.owner_of(r)


print(f"objects {N}: set through update= {timed(by_update):.1f} ms, raw write {timed(raw):.1f} ms, "
      f"owner_of alone {timed(owner):.1f} ms (median of 15)")


# the 0572c window's buttons (All at once, One after another, Add pause, Put it after) write every row back with
# lead_motions.set_rows – through the rows' update= fields (inside quiet(): the callback returns, Blender's update stays)
rows = lead_motions.to_core(comp).rows
t = []
for i in range(5):
    t0 = time.perf_counter()
    lead_motions.set_rows(comp, rows)
    bpy.context.view_layer.update()
    t.append((time.perf_counter() - t0) * 1000.0)
t2 = []
for i in range(5):
    t0 = time.perf_counter()
    r.child_from = float(i)
    t2.append((time.perf_counter() - t0) * 1000.0)
print(f"objects {N}: set_rows of {len(rows)} child rows + one update {statistics.median(t):.0f} ms; "
      f"one update= set without view_layer.update {statistics.median(t2):.1f} ms")
