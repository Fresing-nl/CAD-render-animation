"""0668 B+C: the app's search (0537c) – no result, typos, per-keystroke speed, Client view.

    cd /home/user/CAD-render-animation && ~/venv/bin/python tasks/0668/BC_guide_colours/probe_search.py
"""
import os
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
d = tempfile.mkdtemp()
os.environ["FRESING_WORKSPACES_DIR"] = os.path.join(d, "Workspaces")
os.environ["FRESING_USAGE_FILE"] = os.path.join(d, "usage.json")
os.environ["FRESING_NO_USAGE"] = "1"
import bpy  # noqa: E402
import fresing_render  # noqa: E402
fresing_render.register()
bpy.ops.wm.read_homefile(use_empty=True)
import build_guide  # noqa: E402
from fresing_render.core import app_search as A  # noqa: E402
from fresing_render.core import functions as F  # noqa: E402
from fresing_render.core import guide_search as GS  # noqa: E402
from fresing_render.blender import search_window as S, workspaces  # noqa: E402

out = build_guide.build(os.path.join(d, "g", build_guide.GUIDE_FILE))
sections = GS.read_page_index(open(out, encoding="utf-8").read())
t0 = time.perf_counter()
idx = A.Index(sections, F.FUNCTIONS.values(), S.lesson_steps())
print(f"index {1000 * (time.perf_counter() - t0):.0f} ms, {len(sections)} sections, {len(F.FUNCTIONS)} functions")


def show(q, n=4):
    t = time.perf_counter()
    rows = idx.find(q)
    ms = 1000 * (time.perf_counter() - t)
    tops = [(r.kind[0], r.title[:40], r.typo, r.partial) for r in rows[:n]]
    print(f"{q!r:28} {ms:6.1f} ms {len(rows):3} rows {tops}")
    return rows, ms


print("--- queries")
for q in ["", "   ", "xyzzyq", "qwertyuiop asdf", "turntabel", "trntbl", "rendr image", "hoses", "hose",
          "kabel", "Kabel", "dark mode", "light", "ral 7035", "how do i render", "a", "é", "ß", "!!!", "?",
          "zoom", "undo", "workspace", "client view", "logo", "decal", "-", "*", "rendering a vidoe",
          "x" * 300]:
    show(q)

print("--- per keystroke")
for word in ["turntable video", "drag chain", "lifting gear window", "assembly sequence"]:
    worst = 0.0
    tot = 0.0
    for i in range(1, len(word) + 1):
        _r, ms = show(word[:i], n=0) if False else (None, 0)
        t = time.perf_counter()
        idx.find(word[:i])
        ms = 1000 * (time.perf_counter() - t)
        worst = max(worst, ms)
        tot += ms
    print(f"typing {word!r}: {len(word)} keys, worst {worst:.1f} ms, total {tot:.0f} ms")

print("--- Client view: which functions does Go there allow, and does any open a menu operator")
scene = bpy.context.scene
workspaces.switch(scene, "Client view")
print("workspace now:", workspaces.name_of(scene), "locked flag:", workspaces.locked(scene))
from fresing_render.blender import lock  # noqa: E402
print("lock.ON:", lock.ON[0])
shown = [f for f in F.FUNCTIONS.values() if S.shown(bpy.context, f.id)]
menus = [f for f in shown if f.panel in F.MENUS]
print(f"shown in Client view: {len(shown)} of {len(F.FUNCTIONS)}; of them menu lines (Go there RUNS the operator): "
      f"{len(menus)}")
for f in menus:
    op = f.button
    print("  menu", f.id, op, "allowed in Client view:", lock.allowed("fresing." + op.split(".", 1)[-1])
          if op.startswith("fresing.") else op)
notshown = [f for f in F.FUNCTIONS.values() if not S.shown(bpy.context, f.id)]
print("Go there for a hidden one:", S.go_there(bpy.context, notshown[0].id)[:120])
# Return on the picked row: GO falls back to GUIDE when hidden – fine; Show me greyed only when locked()
print("locked(context) in Client view (bpy module):", S.locked(bpy.context))
workspaces.switch(scene, "All functions")
