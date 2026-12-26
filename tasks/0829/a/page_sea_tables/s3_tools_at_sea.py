"""0829a: every lifting tool pressed at frame 37 of a rough sea against the same press on a still sea (deck frame).
Run: ~/venv/bin/python s3_tools_at_sea.py"""
import os, sys, tempfile, traceback
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import numpy as np, bpy, fresing_render
from mathutils import Vector, Matrix
fresing_render.register()
import test_lifting_rigging as T, test_lifting_at_sea as A, lifting_page_scenes as L, test_lifting_wrap_rigging as W
T.OUT = tempfile.mkdtemp()
from fresing_render.blender import lifting as BL, lifting_rig as RG, lifting_wrap as LW, build, logic, joints, vessel_motion as VM
from fresing_render.core import lifting_set as LS
F = bpy.ops.fresing
step = L.make_step(tempfile.mkdtemp())
def sea(sc, on):
    if on: A.sea_on(sc, "SEA"); sc.fresing.sea_state = "ROUGH"; A.update(); sc.frame_set(37); A.update()
def V(sc): return A.ship(sc) if VM.rig("pivot") is not None else np.eye(4)
def rest(sc, p): return (np.linalg.inv(V(sc)) @ np.r_[np.asarray(p, float), 1])[:3]
def shown(sc, p): return tuple((V(sc) @ np.r_[np.asarray(p, float), 1])[:3])
def state(sc):
    A.update(); bpy.context.scene.frame_set(1); bpy.context.scene.frame_set(37); A.update(); out = {}
    for ob in A.things(sc) + [l.marker for l in BL.plan(sc).loads if l.marker]:
        out[ob.name] = np.linalg.inv(V(sc)) @ np.array(ob.matrix_world, float)
    for ld in BL.plan(sc).loads:
        for p in ld.points: out["pt " + p.name] = np.r_[np.c_[np.eye(3), rest(sc, RG.point_world(p) if hasattr(RG, "point_world") else np.array(p.obj.matrix_world @ Vector(tuple(p.co))))], [[0, 0, 0, 1]]]
    return out
def skid(on):
    sc = T._new(step=T.LOADS); c = T._crane(sc); return sc, c
def run(name, fn):
    got = []
    for on in (False, True):
        try: got.append(fn(on))
        except Exception as e: got.append(None); print(name, "at sea" if on else "still", "RAISES", type(e).__name__, str(e)[:200])
    if None in got: return
    a, b = got; worst = (0, "")
    for k in a:
        if k not in b: worst = (9, k + " missing"); break
        d = np.linalg.norm(((a[k] - b[k]) @ np.array([[0, 0, 0, 1], [1, 1, 1, 1.]]).T)[:3], axis=0).max(); worst = max(worst, (d, k))
    print(f"{name}: {len(a)} things, worst {worst[0]*1000:.2f} mm ({worst[1]}); extra at sea: {[k for k in b if k not in a][:3]}")
def part(sc): return next(o for o in logic.descendants(build.model_roots(sc)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
def load_find_hang(on):
    sc, c = skid(on); sea(sc, on); ld = BL.new_load(sc, [part(sc)], "Pump skid"); ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6., "ESTIMATE"
    F.lifting_points_find("EXEC_DEFAULT"); ld.leg_length = 4.; F.lifting_hook_above("EXEC_DEFAULT"); F.lifting_hang("EXEC_DEFAULT"); return state(sc)
def cog_from_parts(on):
    sc, c = skid(on); sea(sc, on); ld = BL.new_load(sc, [part(sc)], "Pump skid"); F.lifting_load_refresh("EXEC_DEFAULT"); return state(sc)
def cog_hand(on):
    sc, c = skid(on); sea(sc, on); ld = BL.new_load(sc, [part(sc)], "Pump skid"); F.lifting_cog_move("EXEC_DEFAULT", offset=(.5, 0, 0)); F.lifting_cog_back("EXEC_DEFAULT"); return state(sc)
def box(on):
    sc, c = skid(on); sea(sc, on); A.update(); sc.cursor.location = shown(sc, (6, 0, 0)); F.lifting_box("EXEC_DEFAULT"); return state(sc)
def new_box(on):
    sc, c = skid(on); sea(sc, on); BL.new_box(sc, (4, .6, 1.), 10., location=(6, 0, 0), name="Beam"); return state(sc)
def hook_here(on):
    sc, c = skid(on); sea(sc, on); F.lifting_hook_here("EXEC_DEFAULT", point=shown(sc, (5, 1, 3))); return state(sc)
def place(on):
    sc = T._new(step=T.LOADS); sea(sc, on); c = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-40"), tuple(BL.rest_point(sc, shown(sc, (1, 7.6, 0)))), 3.14159); BL.apply_pose(sc, c, "Set up"); return state(sc)
def lift_and_rehang(on):
    sc, ld, _ = L.points(); sea(sc, on); F.lifting_hook_here("EXEC_DEFAULT", point=shown(sc, (4, 1, 8))); F.lifting_hang("EXEC_DEFAULT"); return state(sc)
def cog_hung(on):
    sc, ld, _ = L.points(); sea(sc, on); F.lifting_load_refresh("EXEC_DEFAULT"); F.lifting_hang("EXEC_DEFAULT"); return state(sc)
def hang(sc, c, ld):
    with BL.on_still_sea(sc): assert BL.hook_to(sc, c, BL.above_load(sc, ld, rigging=True, crane=c), ld).ok
    BL.hang(sc, c, ld)
def wrap_pick(on):
    sc, c, ld, beam = W._beam_on_at40(step, W._beam_set(), hang=False); sea(sc, on)
    g = LS.as_graph(W._beam_set())
    d = tuple((V(sc)[:3, :3] @ np.array([0, 0, -1.])))
    P = {n: LW.point_of(ld, n) for n in LW.end_ids(g)}
    at = [rest(sc, np.array(p.obj.matrix_world @ Vector(tuple(p.co)))) for p in P.values()]
    for n, a in zip(P, at): LW.pick_ray(sc, ld, n, shown(sc, a + np.array([.3, 0, 2.])), d)
    hang(sc, c, ld); return state(sc)
def put_on(on):
    sc, c, ld, beam = W._beam_on_at40(step, W._beam_set(), hang=False); sea(sc, on)
    res = LW.solve(sc, ld); LW.draw(sc, ld, res); return state(sc)
def balance(on):
    sc, c, ld, beam = W._beam_on_at40(step, W._beam_set(), hang=False); sea(sc, on); LW.balance(sc, ld); hang(sc, c, ld); return state(sc)
for n in (load_find_hang, cog_from_parts, cog_hand, box, new_box, hook_here, place, lift_and_rehang, cog_hung, wrap_pick, put_on, balance): run(n.__name__, n)
