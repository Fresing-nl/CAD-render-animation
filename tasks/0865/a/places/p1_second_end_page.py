"""The second end's film (0532g) with vessel motion on an ocean type and the detailed floor (0805) on the 3D page (0407): the page's cable against the app's."""
from common import *
import second_end_job as J, test_web3d_sea_vessel_blender as W
from fresing_render.blender import paths, paths_sea, web3d_env, vessel_motion
sc = J.start(tempfile.mkdtemp()); made = J.line(sc, depth=20.0); J.fasten(sc, made); bpy.ops.fresing.anim_add(); J.animate(sc, made)
s = sc.fresing; s.background = "SEA"; s.sea.type = sys.argv[1] if len(sys.argv) > 1 else "NORTH_SEA"; s.sea_depth = 20.0; s.sea_cutaway = True; s.sea_floor = True; s.vessel.enabled = True; up(); J.build(sc, made)
paths_sea.TEST_CABLE = made["cable"]; fps = sc.render.fps / sc.render.fps_base; fr = [1, 150, 300, 420, made["let_go"] - 3, made["let_go"] + 3, made["let_go"] + 40, sc.frame_end]
app = {f: W._app_cable(sc, f) for f in fr}; bed = SU.seabed_z(sc); water = SU.waterline(sc)
for ves in (False, True):
    sc.frame_set(1); at = W._page_cable(sc, tempfile.mkdtemp() + "/a.glb", vessel=ves, animated=True, t=None)
    if ves: ch = dict(web3d_env.choice(sc), vessel=True); mn, mx = (np.array(v) for v in __import__("fresing_render.blender.web3d", fromlist=["x"]).build.world_bounds(__import__("fresing_render.blender.web3d", fromlist=["x"]).objects(sc)[0])); vb = web3d_env.vessel_block(sc, ch, web3d_env.sea_block(sc, ch, mn, mx))
    for f in fr:
        a, V = app[f]; p = at((f - sc.frame_start) / fps)
        if ves: M = W.env.vessel_matrix(vb, f / fps); p = p @ M[:3, :3].T + M[:3, 3]; e = np.linalg.norm(p - a, axis=1); w = "all"
        else: on = a[:, 2] < bed + .3; e = np.linalg.norm(p[on] - a[on], axis=1) if len(p) == len(a) else [9]; w = f"on the bed ({on.sum()})"
        print("vessel on page" if ves else "vessel off", "frame", f, "points", len(p), len(a), w, "worst", round(float(np.max(e)) if len(e) else 0, 3), "m")
class cKDTree:
    def __init__(self, L): self.L = L
    def query(self, q): return (np.array([np.sqrt(((self.L - x) ** 2).sum(1)).min() for x in q]),)
print("bed", bed, "water", water)
for f in (1, 300, sc.frame_end):
    a, V = app[f]; sc.frame_set(f); up(); L = tube = np.array(paths.shape_now(sc, J.cable(sc, made)), float)
    print("frame", f, "app ring z", a[:, 2].min().round(2), a[:, 2].max().round(2), "| shape_now z", L[:, 2].min().round(2), L[:, 2].max().round(2), "| ring centres to shape_now worst", cKDTree(L).query(a)[0].max().round(3), "| V z", V[2, 3].round(3))
    p = at((f - sc.frame_start) / fps); M = W.env.vessel_matrix(vb, f / fps); q = p @ M[:3, :3].T + M[:3, 3]; print("   page z", q[:, 2].min().round(2), q[:, 2].max().round(2), "page to shape_now, nearest", cKDTree(L).query(q)[0].max().round(3), "without vessel matrix", cKDTree(L).query(p)[0].max().round(3))
