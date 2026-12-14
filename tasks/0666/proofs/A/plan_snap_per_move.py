"""Set the scale's click tool asks maker_plan.snap at every mouse move; for a DXF plan that reads the whole packed
DXF text again (drawing() -> _signature -> text.as_string()), filters the layers and builds a NumPy array – per move.
Timed with a made-up DXF of N lines (a big hall plan with furniture: 50,000–200,000 lines is not unusual)."""
import os
import sys
import tempfile
import time

from _common import bpy, scene, say
from fresing_render.blender import maker_plan

N = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
body = ["0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n"]
for i in range(N):
    x, y = (i % 400) * 100.0, (i // 400) * 100.0
    body.append(f"0\nLINE\n8\nA-FURN\n10\n{x}\n20\n{y}\n11\n{x + 80.0}\n21\n{y + 30.0}\n")
body.append("0\nENDSEC\n0\nEOF\n")
d = tempfile.mkdtemp()
path = os.path.join(d, "big hall.dxf")
with open(path, "w") as f:
    f.write("".join(body))
sc = scene()
t0 = time.perf_counter()
said = maker_plan.load(sc, path)
say("time", f"load {os.path.getsize(path) / 1e6:.1f} MB DXF ({N} lines): {time.perf_counter() - t0:.2f} s – {said}")
ts = []
for k in range(5):
    t0 = time.perf_counter()
    maker_plan.snap(sc, (1.0 + k, 2.0), 0.3)
    ts.append(time.perf_counter() - t0)
say("FOUND" if min(ts) > 0.03 else "fine", f"one mouse move of Set the scale (maker_plan.snap): {min(ts) * 1000:.0f} ms "
    f"(of {[round(t * 1000) for t in ts]} ms)")
t0 = time.perf_counter()
fl = maker_plan.floor_lines(sc)
say("time", f"floor_lines (Draw walls' start, each finished chain, each corner press): {(time.perf_counter() - t0) * 1000:.0f} ms, {len(fl)} lines")

# Draw walls: one mouse move = Chain.hover over the plan's lines (+ the preview)
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_draw as D  # noqa: E402
t0 = time.perf_counter()
ch = D.Chain(W.Workshop(name="Workshop"), fl, thickness=0.3, side="centre")
say("time", f"Draw walls' start (a Chain over the plan's lines): {(time.perf_counter() - t0) * 1000:.0f} ms")
ch.click((1.0, 1.0), 0.3)
ts = []
for k in range(5):
    t0 = time.perf_counter()
    ch.hover((5.0 + k * 0.37, 3.0), 0.3)
    ch.preview((5.0 + k * 0.37, 3.0), 0.3)
    ts.append(time.perf_counter() - t0)
say("FOUND" if min(ts) > 0.03 else "fine", f"one mouse move of Draw walls (hover + preview): {min(ts) * 1000:.1f} ms")
