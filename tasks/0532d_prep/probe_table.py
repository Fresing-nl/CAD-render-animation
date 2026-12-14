"""Prep 0532d probe 4: the station table of the lay line (prototype blender/lay_stations.py on prep/0532d-stations):
bends and pulls at every station over the 10 s lay; MBR typed 3 m (study lesson step 5); its cost.
    ~/venv/bin/python tasks/0532d_prep/probe_table.py"""
import os, sys, json, time, tempfile, math
import numpy as np
import bpy, addon_utils
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fresing_render
from fresing_render.blender import paths, paths_sea, animation, lay_stations
from fresing_render.core import lay_line as L
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_lay.step", quality="draft") == {"FINISHED"}
bpy.context.view_layer.update()
made = paths.set_up_lay_line(sc, sea=True)
animation.bake(sc, sc.fresing.animations[made["animation"]])
it = paths.find(sc, made["cable"])
slots = paths._inputs_of(it)[1]
rel, first = paths._stored_places(sc, it, slots)
res = paths._solve_item(sc, it, rel, first=first)
sea = paths_sea._STATE["sea"][paths._k(sc, it)]
when = lambda k: f", frame {first + k}"
def show(tab, title):
    st, pulls = tab["stations"], tab.get("pulls")
    print(f"--- {title}: MBR {tab['mbr']:.2f} m")
    for i, x in enumerate(st):
        r = np.asarray(x.radius, float); r = r if r.ndim else np.full(len(res['ok']), float(r))
        rr = "straight" if not np.isfinite(r).any() else f"R {np.nanmin(r):.3f}"
        p = pulls[i] if pulls else None
        pp = f"{np.nanmin(p):6.2f}–{np.nanmax(p):6.2f} kN" if p is not None else ""
        z = np.asarray(x.z, float)
        print(f"  {x.kind:7s} {x.name[:22]:22s} s {float(x.s):7.2f}  z {np.nanmean(z):6.2f}  {rr:>10s}  {pp}"
              f"{'' if x.checked else '  (not checked)'}")
    print("  " + L.tightest_line(st, tab["tightest"], when=when))
    for b in tab["low"]:
        print("  note: " + L.bend_words(st, b, tab["mbr"], when=when))
t = time.perf_counter(); tab = lay_stations.table(sc, it, res, sea, pay=sea["pay"]); dt = time.perf_counter() - t
show(tab, f"Ø 120, default MBR, 251 frames ({dt * 1000:.1f} ms)")
it.mbr = 3.0
t = time.perf_counter(); res = paths._solve_item(sc, it, rel, first=first); sea = paths_sea._STATE["sea"][paths._k(sc, it)]
tab = lay_stations.table(sc, it, res, sea, pay=sea["pay"]); dt = time.perf_counter() - t
show(tab, f"MBR typed 3 m (solve + table {dt:.2f} s)")
print("today's warning with MBR 3 m:", it.problem)
