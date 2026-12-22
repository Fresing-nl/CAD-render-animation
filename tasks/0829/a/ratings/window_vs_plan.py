"""0829a: one load, one set – the gear window's use %, the sheet's gear list and the plan's own check rows, side by side.

    ~/venv/bin/python tasks/0829/a/ratings/window_vs_plan.py lift|side|wrap

lift = a box on two slings with contingency 1.0 / 1.3; wrap = a pipe in ONE basket whose legs stand steep;
side = the same box, its padeyes turned a quarter so the legs pull the shackles sideways."""
import os, sys, tempfile, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
os.environ["FRESING_CACHE_DIR"] = tempfile.mkdtemp()
import bpy, numpy as np
import fresing_render
fresing_render.register()
from mathutils import Vector
from fresing_render.core import lifting_set as LS, lifting_gear_list as GL, gear_points as GP
from fresing_render.blender import gear_nodes as GN, gear_window as GW, lifting as BL, lifting_plan as PL, lifting_rig as RG


def show(tag, ld):
    g = GN.graph(ld)
    GN.solve(g, ld)
    print("==", tag)
    print("  window :", GN.STATE["summary"], "| state", GN.STATE["summary_state"], "|",
          [f"{g.kind(k)} {u:.0%} {s}" for k, (s, u) in GN.STATE["res"].items() if u is not None])
    gr = PL.gear_of(ld)
    print("  list   :", gr.summary, "|", [r[:3] for r in GL.rows(gr)])
    r = RG.result(ld)
    for c in r["checks"]:
        print("  plan   :", c["check"], c["title"], c["status"], f"{c['use']:.0%}" if c["use"] else c["use"], [
            (p["title"], p["status"], f"{p['use']:.0%}") for p in c["parts"] if p["use"]])
    for w in r.get("wraps", []):
        print("  sling  :", w["words"], f"factor {w['factor']}, carries {w['carried']:.0f} kg, use {w['use']:.0%}, legs",
              [f"{l['angle']:.0f} deg {l['force'] / 9.80665:.0f} kg" for l in r["legs"]])


def lift(cont, mass, axis=(0.0, 1.0, 0.0), sh=8.5):
    import test_lifting_rigging as T
    sc = T._new()
    c = T._crane(sc, "AT-100", (1.0, 12.0, 0.0))
    BL.new_box(sc, (2.4, 1.6, 1.0), mass, location=(6.0, 0.0, 0.0), name="Box")
    bpy.context.view_layer.update()
    ld = sc.fresing.lifting.loads[len(sc.fresing.lifting.loads) - 1]
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    ld.contingency = cont
    GW.set_load(ld)
    g = LS.Graph(); hook = g.add("crane_hook")
    for i in range(2):
        x, b, e = g.add("round_sling", wll=5.0, length=1.42), g.add("shackle", wll=sh, pin_d=0.03), g.add("lift_point")
        g.link(hook, x, i); g.link(x, b); g.link(b, e)
    GN.set_graph(ld, g)
    for nid, x in zip(GP.numbered(GN.graph(ld)), (-1.0, 1.0)):
        RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
        p = ld.points[len(ld.points) - 1]
        p.node, p.hole, p.plate, p.axis = nid, 0.040, 0.020, axis
    GW.put_on(bpy.context, ld)
    print("  put on :", GW._put(ld)["words"], "rating", round(GW._put(ld)["rating"]))
    T._above(sc, c, ld, 6.0)
    RG.hang(sc, c, ld)
    show(f"box {mass} t, two 5 t slings, contingency {cont}", ld)


def wrap(length, wll):
    import test_lifting_wrap_rigging as W
    step = os.path.join(tempfile.mkdtemp(), "test_wrap.step")
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_test_wrap.py"), step], check=True, capture_output=True)
    g = LS.round_part_set(1, "web_sling", hitch="basket", wll=wll, length=length, wraps=1)
    sc, c, ld, pipe = W._pipe_on_at40(step, g, xs=(0.0,), contingency=1.0, hang=False)
    GW.set_load(ld)
    r = GW.put_on(bpy.context, ld)
    print("  put on :", GW._put(ld)["words"], "rating", GW._put(ld)["rating"])
    RG.hang(sc, c, ld)
    show(f"pipe 1.15 t in one basket, web sling {wll} t x {length} m", ld)


if sys.argv[1] == "lift":
    lift(1.0, 6.0); lift(1.3, 6.0)
elif sys.argv[1] == "side":            # the padeyes' pins lie along the legs' lean: the shackles are pulled sideways
    lift(1.0, 3.6, (1.0, 0.0, 0.0), 4.75)
elif sys.argv[1] == "wrap":
    for L in (float(x) for x in sys.argv[2:] or ("1.8",)):
        wrap(L, 0.75)
