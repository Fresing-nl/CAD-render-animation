"""0865a: the second end's film (make_base.py) with ONE thing changed, built again and measured.
Run: ~/venv/bin/python se.py <base.blend> <variant> [<variant> …]   (a few seconds each)"""
import os, sys, math, time
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R]
import numpy as np, bpy, addon_utils
import fresing_render
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True); fresing_render.register()
from fresing_render.blender import animation, joints, paths, paths_sea, second_end, vessel_motion, build, swing
from fresing_render.blender.lessons import second_end as L
np.set_printoptions(precision=3, suppress=True)
GOT = {}
was = paths._draw
def draw(scene, item, rel, first, ref=None):
    out = was(scene, item, rel, first, ref)
    if first is not None: GOT["r"] = paths._STATE["drawn"][item.name][2]
    return out
paths._draw = draw

def far(a, b):
    A, d = a[:-1], a[1:] - a[:-1]
    w = np.clip(((b[:, None] - A) * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
    return float(np.linalg.norm(b[:, None] - A - w[..., None] * d, axis=2).min(1).max())

def drawn_line(sc):
    """the cable as the 3D view has it, world m"""
    return np.array(paths.shape_now(sc, L.cable(sc)), float)

def frames_of(sc, step=1):
    bed, out = paths_sea.bed(sc), {}
    q = L.part(sc, "QUADRANT")
    for f in range(1, sc.frame_end + 1, step):
        sc.frame_set(f); bpy.context.view_layer.update()
        ship = np.array(vessel_motion.moved(L.cable(sc).part)) if vessel_motion.effective(sc) else np.eye(4)
        out[f] = dict(line=drawn_line(sc), q=np.array(q.matrix_world), bed=np.array(bed.matrix_world.translation),
                      ship=ship, val={j.name: joints.get_value(j) for j in sc.fresing.joints})
    return out

def report(sc, name, base=None, step=25):
    t = time.time(); animation.clear_keys(sc)
    n = animation.bake(sc, sc.fresing.animations[0]); dt = time.time() - t
    it = L.cable(sc); D = frames_of(sc, step)
    fs = sorted(D); g = it.a_let_go_frame
    ln = {f: np.linalg.norm(np.diff(D[f]["line"], axis=0), axis=1).sum() for f in fs}
    held = [f for f in fs if D[f]["val"][it.joint] >= 27.899 and f < g]
    c = [x for x in it.contacts if x.holds_at >= 0][0]
    car = np.array(c.holds_point)
    r = GOT["r"]; P = np.array(r["points"]) * r["scale"]                 # Build's own line, every frame (cable coordinates)
    jump = max((far(P[k], P[k + 1]), k + 2) for k in range(4, len(P) - 1))
    ends = np.array([D[f]["line"][0] for f in held]) if held else np.zeros((0, 3))
    qi = [np.linalg.inv(D[f]["q"]) for f in held]
    spot = np.array([(M @ np.append(e, 1))[:3] for M, e in zip(qi, ends)])
    scale = np.linalg.norm(D[fs[0]]["q"][:3, 0])
    print(f"\n== {name}: Build {dt:.1f} s, {sc.frame_end} frames, let go {g}")
    print("  notes:", [str(x) for x in (n or [])][:8] if isinstance(n, (list, tuple)) else n)
    print("  problem:", repr(it.problem), "| baked", sc.fresing.anim_baked)
    after = [ln[f] for f in fs if D[f]["val"][it.joint] > 5.1]
    print(f"  length after the off: {min(after):.4f} – {max(after):.4f} m; biggest move in a frame {jump[0]:.3f} m at frame {jump[1]}")
    if len(spot): print(f"  end on one spot of the quadrant within {np.ptp(spot, axis=0).max() * scale * 1000:.2f} mm")
    if len(fs) and D[fs[-1]]["line"] is not None:
        rel = D[fs[-1]]["line"] - D[fs[-1]]["bed"]; print("  last frame, end – bed empty:", rel[0], " lowest z", D[fs[-1]]["line"][:, 2].min(), "bed", D[fs[-1]]["bed"])
    w = {k: round(math.degrees(v), 2) for k, v in D[fs[-1]]["val"].items() if "rotate" in k or "turn" in k or "slew" in k}
    print("  wheels at the end, deg:", w)
    if base is not None:
        worst = {}
        for f in fs:
            for k, v in D[f]["val"].items():
                if k in base[f]["val"] and ("rotate" in k or "turn" in k or "slew" in k):
                    d = abs(math.degrees(v - base[f]["val"][k])); worst[k] = max(worst.get(k, (0, 0)), (round(d, 3), f))
        print("  wheels against the base, worst deg (frame):", {k: v for k, v in worst.items() if v[0] > 0.01})
        print(f"  cable's line against the base: {max(far(base[f]['line'], D[f]['line']) for f in fs):.4f} m")
    return D

def opened():
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); return bpy.context.scene

def v_sea(sc, s=100.0): sc.fresing.vessel.enabled = True; sc.fresing.vessel.strength = s
def v_turned(sc):
    r = L._root(sc); r.matrix_world = Matrix.Translation((5, -3, 0)) @ Matrix.Rotation(math.radians(37), 4, "Z") @ r.matrix_world; bpy.context.view_layer.update()
def v_fps50(sc): a = sc.fresing.animations[0]; a.fps = "50"; L.cable(sc).a_let_go_frame = (L.cable(sc).a_let_go_frame - 1) * 2 + 1
def v_fps50plain(sc): sc.fresing.animations[0].fps = "50"
def v_swing(sc):
    j = joints.find(sc, "Quadrant up"); j.swing = "LIVELY"; j.swing_top = 4.0
def v_swingsea(sc): v_swing(sc); v_sea(sc)
def v_depth30(sc): sc.fresing.sea_depth = 30.0
def v_type(sc): sc.fresing.sea.kind = "NORTH_SEA"
def v_ahead(sc, kn=2.0):
    """the ship sails ahead by the clock (Vessel at work > Ahead, 2 kn; the cable's Vessel speed = Weather & time's)"""
    f = sc.fresing; f.vessel_work.mode = "AHEAD"; f.weather.vessel_speed = kn; L.cable(sc).sea_speed = "WEATHER"
def v_aheadlay(sc):
    """the same, but the seabed goes with the pay-out (the cable's own choice left alone)"""
    f = sc.fresing; f.vessel_work.mode = "AHEAD"; f.weather.vessel_speed = 2.0
def v_same(sc): pass
def v_late(sc):
    for b in sc.fresing.animations[0].blocks: b.start += 3.0
def v_lateplus(sc): v_late(sc); L.cable(sc).a_let_go_frame += 75
if __name__ == "__main__":
    sc = opened(); base = report(sc, "base again")
    for v in sys.argv[2:]:
        sc = opened()
        try: globals()["v_" + v](sc); bpy.context.view_layer.update(); report(sc, v, base if v in ("same", "sea", "swing", "swingsea") else None)
        except Exception:
            import traceback; traceback.print_exc()
    sys.stdout.flush(); os._exit(0)
