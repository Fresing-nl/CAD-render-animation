"""Shortest repeat of p1: a cable drawn in the app into the sea, vessel motion on, no animation, Export… – the page's cable against the app's at the same moment."""
from common import *
import second_end_job as J, test_web3d_sea_vessel_blender as W
from fresing_render.blender import paths, paths_sea, web3d_env, web3d, drawn as paths_drawn
sc = J.start(tempfile.mkdtemp()); s = sc.fresing; made = paths.set_up_lay_line(sc, depth=20.0); s.background = "SEA"; s.sea.type = "NORTH_SEA"; s.sea_depth = 20.0; s.sea_cutaway = True; s.vessel.enabled = True; up()
if made.get("joint"): joints.set_value(joints.find(sc, made["joint"]), 5.0)
up(); f = 41; sc.frame_set(f); up(); it = J.cable(sc, made); part_ = it.part
print("cable part", part_.name, "drawn in the app", paths_drawn.is_drawn(part_), "rides on the ship:", [c.name for c in part_.constraints], VM.ride(part_)[1], "| a CAD part rides:", [c.name for r in build.model_roots(sc) for c in r.constraints])
paths_sea.TEST_CABLE = made["cable"]; app, V = W._app_cable(sc, f); bed, water = SU.seabed_z(sc), SU.waterline(sc); on = app[:, 2] < bed + .3
for ves in (True, False):
    p, st = W._page_cable(sc, tempfile.mkdtemp() + "/a.glb", vessel=ves, animated=False)
    ch = None
    if ves:
        for t in (f / sc.render.fps, 0.0, 5.0, 9.0):
            M = W.env.vessel_matrix(st["vessel"], t); q = p @ M[:3, :3].T + M[:3, 3]
            print(f"page with vessel motion, t {t:.2f} s: on the seabed ({on.sum()} points) off by up to {np.linalg.norm(q[on] - app[on], axis=1).max():.2f} m, height {q[on][:, 2].min() - bed:+.2f} … {q[on][:, 2].max() - bed:+.2f} m from the seabed (the app: {app[on][:, 2].min() - bed:+.2f} … {app[on][:, 2].max() - bed:+.2f})")
    else:
        print(f"page without vessel motion: on the seabed off by up to {np.linalg.norm(p[on] - app[on], axis=1).max():.2f} m, height {p[on][:, 2].min() - bed:+.2f} … {p[on][:, 2].max() - bed:+.2f} m from the seabed")
Vi = np.linalg.inv(V); deck = app[:, 2] > water + .5; rest = app @ Vi[:3, :3].T + Vi[:3, 3]
print(f"seen from the ship: the cable on board ({deck.sum()} points) lies up to {np.linalg.norm(p[deck] - rest[deck], axis=1).max():.2f} m off its wheels on the page (no vessel motion)")
s.vessel.enabled = False; up(); sc.frame_set(f); up(); a0 = np.array(paths.shape_now(sc, J.cable(sc, made)), float); p0, _ = W._page_cable(sc, tempfile.mkdtemp() + "/c.glb", vessel=False, animated=False)
print(f"control, vessel motion off in the project: worst {max(np.sqrt(((a0 - x) ** 2).sum(1)).min() for x in p0):.3f} m"); s.vessel.enabled = True; up(); sc.frame_set(f); up()
job = web3d.Job(sc, tempfile.mkdtemp() + "/b.glb", size=256, hide_names=False, surroundings=dict(web3d_env.choice(sc), vessel=True), animation=False, light="LIVE"); out = job.run(); doc, _b = W.core.read_glb(open(out["path"], "rb").read()); nd = doc["nodes"][next(k for o, k in job._nodes if o == part_)]
print("the cable's node: fr_vm", nd.get("extras", {}).get("fr_vm"), "| a page script line:", [l.strip()[:150] for l in open(R + "/fresing_render/web/fr_page.js") if "fr_vm" in l][:6])
