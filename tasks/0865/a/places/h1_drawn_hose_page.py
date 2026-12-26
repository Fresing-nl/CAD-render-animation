"""As p2 with a hose drawn in the app (Draw a hose…) between two parts of a machine on a ship with vessel motion on: hose ends against their fittings, app and page."""
from common import *
import test_flex_drawn as FD, test_web3d_sea_vessel_blender as W, test_web3d_lifting as P
from fresing_render.blender import flex, web3d, web3d_env, drawn, world
sc = FD.load(tempfile.mkdtemp(), FD.HOSES_A); s = sc.fresing
a, b = FD.hose_ab(sc); item, notes = flex.draw_hose(sc, [a, b], replace=FD.named(sc, "HYDRAULIC HOSE ARM")); s.background = "DECK"; s.sea_state = "ROUGH"; s.vessel.enabled = True; world.apply(sc, s); up(); f = 77; sc.frame_set(f); up(); up()
def ends(ob): 
    dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); r = W.T.find_rings(co.reshape(-1, 3).astype(float)); M = np.array(ob.matrix_world); return r[0] @ M[:3, :3].T + M[:3, 3]
def gap(line, A, B): return max(min(np.linalg.norm(line[0] - q) for q in (A, B)), min(np.linalg.norm(line[-1] - q) for q in (A, B)))
spots = lambda: [np.array(drawn.world_spot(p, x, d)[0], float) for p, x, d in ((item.a_part, item.a_point, item.a_dir), (item.b_part, item.b_point, item.b_dir))]
A, B = spots(); L = ends(item.part); print("the ship moves the machine", round(VM.moved(item.a_part).translation.length, 3), "m; app: hose ends off their fittings", round(gap(L, A, B) * 1000, 1), "mm")
for ves in (True, False):
    s.web3d.env_mode = "PROJECT"; ch = dict(web3d_env.choice(sc), vessel=ves); job = web3d.Job(sc, tempfile.mkdtemp() + "/h.glb", size=256, hide_names=False, surroundings=ch, animation=False, light="LIVE"); out = job.run(); doc, binary = W.core.read_glb(open(out["path"], "rb").read())
    n = next(k for o, k in job._nodes if o == item.part); nd = doc["nodes"][n]; m = np.array(nd.get("matrix", list(np.eye(4).ravel())), float).reshape(4, 4).T; w = P.mesh_of({"doc": doc, "binary": binary}, n)[1]; w = w @ m[:3, :3].T + m[:3, 3]
    with VM.at_rest(sc): up(); Ar, Br = spots()
    up(); print("page, vessel motion", "on " if ves else "off", ": hose ends off their fittings", [round((float(np.linalg.norm(w - q, axis=1).min()) - item.diameter / 2) * 1000, 1) for q in (Ar, Br)], "mm (at every moment: the page moves both alike)")
an = s.animations.add(); an.name, an.tail, an.fps = "Move", 0.0, "25"
flexed = FD.math.radians(15); from fresing_render.blender import animation
lj = joints.create(sc, "ROTATE", [item.b_part], Vector(item.b_part.matrix_world.translation) + Vector((0, 0, -.5)), Vector((0, 1, 0)), name="Tip"); bk = an.blocks.add(); bk.kind, bk.joint, bk.start, bk.duration = "JOINT", "Tip", 0.0, 2.0; bk.use_from, bk.to_angle = True, math.radians(6)
animation.bake(sc, an); fps = sc.render.fps / sc.render.fps_base
for ves in (True, False):
    ch = dict(web3d_env.choice(sc), vessel=ves); sc.frame_set(1); up(); job = web3d.Job(sc, tempfile.mkdtemp() + "/k.glb", size=256, hide_names=False, surroundings=ch, animation=True, light="LIVE"); out = job.run(); doc, binary = W.core.read_glb(open(out["path"], "rb").read())
    nd = doc["nodes"][next(k for o, k in job._nodes if o == item.part)]; sp = nd["extras"].get("fr_tube"); m = np.array(nd.get("matrix", list(np.eye(4).ravel())), float).reshape(4, 4).T
    for f in (1, 20, 40):
        sc.frame_set(f); up(); A, B = spots(); g0 = gap(ends(item.part), A, B)
        with VM.at_rest(sc): up(); Ar, Br = spots()
        up(); pts = W.T.at(sp, W._arrays(doc, binary, sp), (f - sc.frame_start) / fps)["points"] @ m[:3, :3].T + m[:3, 3]
        print("BUILT, vessel motion on the page", "on " if ves else "off", "frame", f, ": app", round(g0 * 1000, 1), "mm; page: hose ends off their fittings", round(gap(pts, Ar, Br) * 1000, 1), "mm; ship moved", round(VM.moved(item.a_part).translation.length, 2), "m")
