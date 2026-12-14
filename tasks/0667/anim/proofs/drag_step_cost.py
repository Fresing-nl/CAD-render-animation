"""0667 anim – what one drag step of a step's bar on the time line costs on a big file (0480d).

``ops_anim_bars.Drag.to`` writes ``FRAnimBlock.start`` (or ``duration``) at every mouse move that changes the frame –
fields with ``update=_anim_block_timing``, so Blender re-evaluates the whole scene at each set (CLAUDE.md "Blender
5.2.3 floors on a big model"). A file of N mesh objects (one shared mesh), an animation of 6 Camera steps "after the
one above". Times one drag step (``Drag.to`` + ``view_layer.update()``, what the next redraw does) against the raw
write of the same number.

Run: PYTHONPATH=. ~/venv/bin/python tasks/0667/anim/proofs/drag_step_cost.py [N]
"""
import statistics
import sys
import time

import bpy  # noqa: I001
import addon_utils

import fresing_render
from fresing_render.blender import ops_anim_bars
from fresing_render.core import anim_bars as core

N = int(sys.argv[1]) if len(sys.argv) > 1 else 11000

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
me = bpy.data.meshes.new("tri")
me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
coll = bpy.data.collections.new("parts")
sc.collection.children.link(coll)
for i in range(N):
    coll.objects.link(bpy.data.objects.new(f"P{i}", me))
a = sc.fresing.animations.add()
a.name = "A"
for k in range(6):
    b = a.blocks.add()
    b["kind"] = [x[0] for x in __import__("fresing_render.blender.props", fromlist=["x"]).BLOCK_KINDS].index("CAMERA")
    b.start_rule = "AFTER" if k else "AT"
    b.duration = 2.0
bpy.context.view_layer.update()
print("kinds:", [b.kind for b in a.blocks])


def timed(fn, n=15):
    out = []
    for i in range(n):
        t0 = time.perf_counter()
        fn(i)
        bpy.context.view_layer.update()
        out.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(out)


d = ops_anim_bars.Drag(sc, a, 0, core.BODY, 100.0)
d2 = ops_anim_bars.Drag(sc, a, 2, core.END, 100.0)
print(f"objects {N}: drag step (move) {timed(lambda i: d.to(20.0 + 10.0 * i)):.1f} ms, "
      f"drag step (stretch) {timed(lambda i: d2.to(20.0 + 10.0 * i)):.1f} ms, "
      f"raw write {timed(lambda i: a.blocks[0].__setitem__('start', 0.5 + 0.1 * i)):.1f} ms (median of 15)")

# the same floor for 0480h's trail-line Width / colour (FRExplodedView, update=_xv_trail_changed) and 0480f's step
# fields From / To % (update=_anim_block_timing) – sliders and a colour picker, dragged
v = sc.fresing.exploded_views.add()
v.name = "V"
xb = a.blocks.add()
xb["kind"] = [x[0] for x in __import__("fresing_render.blender.props", fromlist=["x"]).BLOCK_KINDS].index("XVIEW")
xb.xview = "V"
bpy.context.view_layer.update()


def width(i):
    v.trail_width = 1.0 + 0.05 * (i % 20)


def colour(i):
    v.trail_colour = (0.2 + 0.02 * (i % 20), 0.6, 0.16)


def to_pct(i):
    xb.xview_to = 50.0 + i


print(f"objects {N}: trail Width step {timed(width):.1f} ms, trail colour step {timed(colour):.1f} ms, "
      f"step's To % {timed(to_pct):.1f} ms (median of 15)")
