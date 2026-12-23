"""0865a: a wire DRAWN in the app (lay line, hoist) on the 3D page of a project with vessel motion: where the page draws it
against where the app has it, seen from the ship. The page moves everything that is not Still / Level with the ship
(fr_page.js vesselGroup), so page place = V(t) @ (node @ point) with vessel motion on, node @ point with it off.
Run: ~/venv/bin/python page_wire.py <base.blend | hoist> <tmp folder> <on|off>"""
import os, sys
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
import numpy as np, bpy, addon_utils, pathlib
import fresing_render
what, W, mode = sys.argv[1], sys.argv[2], sys.argv[3]
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
from fresing_render.blender import animation, joints, paths, surroundings, vessel_motion, web3d, web3d_env
from fresing_render.core import web3d as core, web3d_env as env, web3d_tubes as T
import test_web3d_sea_vessel_blender as V0
class TF:                                                           # the hoist of test_paths_at_sea_0845.py
    def mktemp(self, n): p = pathlib.Path(W) / f"{n}_{os.getpid()}"; p.mkdir(exist_ok=True); return p
if what == "hoist":
    import test_paths_at_sea_0845 as H
    step = getattr(H.hoist_step, "__wrapped__", None) or H.hoist_step.__pytest_wrapped__.obj
    fresing_render.register(); sc = H.hoist(TF().mktemp("h"), step(TF())); name = "Hoist"; wheel = "SHEAVE"
else:
    fresing_render.register(); bpy.ops.wm.open_mainfile(filepath=what); sc = bpy.context.scene; name = "Lay cable"; wheel = "STERN CHUTE"
s = sc.fresing; s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "ROUGH"
s.vessel.enabled = True; s.vessel.strength = float(os.environ.get("STRENGTH", 100)); vessel_motion.sync(sc); bpy.context.view_layer.update()
animation.clear_keys(sc); animation.bake(sc, s.animations[0])
sc.frame_set(1); it = paths.find(sc, name); fps = sc.render.fps / sc.render.fps_base
print("drawn in the app:", it.drawn, "| ends in", it.b_kind, "| vessel motion on:", vessel_motion.effective(sc))
s.web3d.env_mode = "PROJECT"
if what != "hoist": sc.frame_end = 200                              # (shorter to export; the cable still runs off the carousel)
ch = dict(web3d_env.choice(sc), vessel=mode == "on")
job = web3d.Job(sc, os.path.join(W, f"p_{os.path.basename(what)}_{mode}.glb"), size=256, hide_names=False, surroundings=ch, animation=True, light="LIVE")
out = job.run()
doc, binary = core.read_glb(open(out["path"], "rb").read()); st = env.page_settings(open(out["html"], encoding="utf-8").read())
print("page: vessel motion", bool(st.get("vessel")), "| switch kept away:", (st.get("vessel") or {}).get("keep"))
node = next(k for ob, k in job._nodes if ob.name == it.part.name); nd = doc["nodes"][node]; spec = nd["extras"]["fr_tube"]
m = np.array(nd.get("matrix", list(np.eye(4).ravel())), float).reshape(4, 4).T; arr = V0._arrays(doc, binary, spec)
def far(a, b):
    A, d = a[:-1], a[1:] - a[:-1]; w = np.clip(((b[:, None] - A) * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
    return np.linalg.norm(b[:, None] - A - w[..., None] * d, axis=2).min(1)
worst = (0, 0)
for f in range(1, min(sc.frame_end, 200) + 1, 25):
    sc.frame_set(f); sc.frame_set(f); bpy.context.view_layer.update()
    app = np.array(paths.shape_now(sc, it), float); V = np.array(vessel_motion.rig("pivot").matrix_world, float)
    pg = T.at(spec, arr, (f - sc.frame_start) / fps)["points"] @ m[:3, :3].T + m[:3, 3]        # (page with the ship at rest)
    Vi = np.linalg.inv(V); ship = app @ Vi[:3, :3].T + Vi[:3, 3]                                    # the app's wire seen from the ship
    up = pg[:, 2] > (surroundings.waterline(sc) or -1e9) + 0.3                                          # above the water: rides with the ship
    d = far(ship, pg[up]); print(f"frame {f}: ship moved {np.linalg.norm(V[:3,3]-np.eye(4)[:3,3]):.3f} m; wire on the page beside its place on the ship: {d.max()*1000:.0f} mm")
    worst = max(worst, (d.max(), f))
print(f"WORST {worst[0]*1000:.0f} mm at frame {worst[1]}  (wire Ø {it.diameter*1000:.0f} mm)")
sys.stdout.flush(); os._exit(0)
