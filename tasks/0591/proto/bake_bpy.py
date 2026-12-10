"""Task 0591 prototype (branch only): the invented robot cell in the app (bpy module), its program baked to keys.

* imports ``test_robot.step`` with the app's own importer and makes the joints with the app's ``joints.create``:
  E1 (track, slide), A1 … A6 (turn, stacked on each other), the two fingers (slide);
* reads the KRL-like program (``krl.py``), plans it, works out the joints at every frame (closed-form IK) and writes
  them as keys with the app's own key writer (``animation._write``), one key per frame, straight between keys;
* the gripper's fingers follow $OUT[1]; the block rides with the gripper from closing to opening;
* measures: plan + IK time, key writing, Blender's time per frame, and how far the tool point Blender shows lies from
  the program's path (each frame) – and in NumPy between frames, with keys every frame and with keys thinned to a
  tolerance;
* optional pictures (Cycles on the processor).

usage: ~/venv/bin/python bake_bpy.py --step <test_robot.step> --out <dir> [--pictures] [--gif]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)
import krl  # noqa: E402
import make_robot as M  # noqa: E402
import robot_kin as K  # noqa: E402

FPS = 25
MM = 0.001


def set_up(bpy, step, quality):
    import addon_utils
    from mathutils import Vector

    import fresing_render
    from fresing_render.blender import build, joints
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    t0 = time.perf_counter()
    assert bpy.ops.fresing.import_step(filepath=step, quality=quality) == {"FINISHED"}
    t_import = time.perf_counter() - t0
    by = {o.get(build.PROP_NAME): o for o in sc.objects if o.get(build.PROP_NAME)}
    t0 = time.perf_counter()
    foot = np.array([0.0, 0.0, M.FOOT])
    joints.create(sc, "SLIDE", [by["E1.ASM"]], Vector(by["E1.ASM"].matrix_world.translation), Vector((1, 0, 0)),
                  name="E1")
    for i, (o, d) in enumerate(K.frames(np.zeros(6))):
        joints.create(sc, "ROTATE", [by[f"A{i + 1}.ASM"]], Vector((o + foot) * MM), Vector(d), name=f"A{i + 1}")
    joints.create(sc, "SLIDE", [by["FINGER L.ASM"]], Vector(by["FINGER L.ASM"].matrix_world.translation),
                  Vector((0, -1, 0)), name="Finger L")
    joints.create(sc, "SLIDE", [by["FINGER R.ASM"]], Vector(by["FINGER R.ASM"].matrix_world.translation),
                  Vector((0, 1, 0)), name="Finger R")
    t_joints = time.perf_counter() - t0
    for j in sc.fresing.joints:
        j.use_limits = True
        if j.kind == "SLIDE":
            j.slide_min, j.slide_max = (-1.0, 4.0)
        else:
            j.rot_min, j.rot_max = -math.radians(400), math.radians(400)
        joints.apply_limits(j)
    return sc, by, t_import, t_joints


def tcp_reader(bpy, by, tool):
    """Tool point in the world (mm) from the A6 assembly's place, as Blender shows it."""
    from mathutils import Matrix
    bpy.context.view_layer.update()
    a6 = by["A6.ASM"]
    M0 = np.array(a6.matrix_world)                       # the CAD pose: every joint 0
    foot = np.eye(4)
    foot[2, 3] = M.FOOT
    T0 = foot @ K.fk(np.zeros(6)) @ tool                 # mm
    T0m = T0.copy()
    T0m[:3, 3] *= MM
    rel = np.linalg.inv(M0) @ T0m

    def read():
        W = np.array(a6.matrix_world) @ rel
        W[:3, 3] /= MM
        return W
    del Matrix
    return read


def check_signs(bpy, sc, read, tool):
    """The app's joint values mean the same as the kinematics' (a few random poses compared)."""
    from fresing_render.blender import joints
    rng = np.random.default_rng(3)
    worst = 0.0
    for _ in range(5):
        q = rng.uniform(-0.8, 0.8, 6)
        e1 = rng.uniform(0, 1500)
        for i in range(6):
            joints.set_value(joints.find(sc, f"A{i + 1}"), float(q[i]))
        joints.set_value(joints.find(sc, "E1"), e1 * MM)
        bpy.context.view_layer.update()
        foot = np.eye(4)
        foot[2, 3] = M.FOOT
        foot[0, 3] = e1
        want = foot @ K.fk(q) @ tool
        worst = max(worst, float(np.linalg.norm(read()[:3, 3] - want[:3, 3])))
    for j in sc.fresing.joints:
        joints.set_value(j, 0.0)
    bpy.context.view_layer.update()
    return worst


def dist_to_polyline(P, x):
    """Shortest distance from point x to the polyline P (n, 3) – to its pieces, not only its points."""
    a, b = P[:-1], P[1:]
    ab = b - a
    u = np.clip(np.einsum("ij,ij->i", x - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-18), 0, 1)
    return float(np.min(np.linalg.norm(a + u[:, None] * ab - x, axis=1)))


def thin(t, q, tcp_of, tol):
    """Keys only where straight lines between kept keys leave the tool point more than ``tol`` mm off (checked at
    4 points between each pair of frames). Greedy, like the G-code keys' KEY_TOL. Returns the kept indices."""
    keep = [0]
    i = 0
    n = len(t)
    while i < n - 1:
        j = i + 1
        while j + 1 < n:
            k = j + 1
            sub = np.linspace(t[i], t[k], (k - i) * 4 + 1)
            qi = np.array([np.interp(sub, [t[i], t[k]], [q[i, a], q[k, a]]) for a in range(q.shape[1])]).T
            want = tcp_of(sub)
            got = tcp_of(sub, qi)
            if np.max(np.linalg.norm(got - want, axis=1)) > tol:
                break
            j = k
        keep.append(j)
        i = j
    return np.array(keep)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--step", required=True)
    p.add_argument("--program", default=os.path.join(HERE, "program"))
    p.add_argument("--out", required=True)
    p.add_argument("--quality", default="normal")
    p.add_argument("--pictures", action="store_true")
    p.add_argument("--gif", action="store_true")
    p.add_argument("--samples", type=int, default=48)
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import bpy

    from fresing_render.blender import animation, joints
    res = {"machine": "Claude Code on the web, 4 cores, Blender 5.2.3 as the venv's bpy, no graphics card"}
    sc, by, res["import_s"], res["joints_s"] = set_up(bpy, a.step, a.quality)
    res["mesh_objects"] = sum(1 for o in sc.objects if o.type == "MESH")
    src = open(os.path.join(a.program, "pick_place.src")).read()
    dat = open(os.path.join(a.program, "pick_place.dat")).read()
    rr = np.eye(4)
    rr[2, 3] = M.FOOT
    t0 = time.perf_counter()
    plan = krl.Plan(src, dat, robroot=rr)
    res["plan_s"] = time.perf_counter() - t0
    res["program_lines"] = len([ln for ln in src.splitlines() if ln.strip()])
    res["cycle_s"] = plan.duration
    res["warnings"] = plan.warnings
    tool = plan.one_tool()
    read = tcp_reader(bpy, by, tool)
    res["sign_check_mm"] = check_signs(bpy, sc, read, tool)

    n = int(math.ceil(plan.duration * FPS)) + 1
    times = np.arange(n) / FPS
    t0 = time.perf_counter()
    q, e1, grip, tcp, which = plan.sample(times)
    res["ik_all_frames_s"] = time.perf_counter() - t0
    res["frames"] = n
    sc.frame_start, sc.frame_end = 1, n
    sc.render.fps = FPS

    # keys: the app's own writer, one key per frame, straight between keys
    t0 = time.perf_counter()
    cols = {f"A{i + 1}": q[:, i] for i in range(6)}
    cols["E1"] = e1 * MM
    finger = grip * (M.OPEN_GAP - M.BLOCK[0]) / 2 * MM
    cols["Finger L"] = finger
    cols["Finger R"] = finger
    for name, vals in cols.items():
        j = joints.find(sc, name)
        cb = animation._channelbag(j.motion, "OBJECT")
        animation._write(cb, f'["{joints.VALUE}"]', 0, [(f + 1, float(v), "LINEAR", "AUTO") for f, v in enumerate(vals)])
    # the block: still on table A, carried from the end of closing to the start of opening, then still on table B
    blk = by["BLOCK 80x80x100"]
    blk.rotation_mode = "QUATERNION"
    grips = [s for s in plan.segs if s.kind == "GRIP"]
    t_pick, t_drop = grips[0].t1, grips[1].t0
    _, _, _, tcp_pick, _ = plan.sample(np.array([t_pick]))
    W0 = np.array(blk.matrix_world)
    W0mm = W0.copy()
    W0mm[:3, 3] /= MM
    off = np.linalg.inv(tcp_pick[0]) @ W0mm
    from mathutils import Matrix
    carried = 0
    for f, t in enumerate(times):
        if t < t_pick:
            W = W0mm
        elif t <= t_drop:
            W = tcp[f] @ off
            carried += 1
        else:
            W = Wlast
        Wlast = W
        Wm = W.copy()
        Wm[:3, 3] *= MM
        blk.matrix_world = Matrix(Wm.tolist())
        blk.keyframe_insert("location", frame=f + 1)
        blk.keyframe_insert("rotation_quaternion", frame=f + 1)
    res["keys_s"] = time.perf_counter() - t0
    res["block_carried_frames"] = carried

    # Blender's own pose at every frame against the program
    err_plan, err_path, t_frames = [], [], []
    exact = np.concatenate(plan.exact)
    for f in range(n):
        t0 = time.perf_counter()
        sc.frame_set(f + 1)
        t_frames.append(time.perf_counter() - t0)
        got = read()[:3, 3]
        err_plan.append(float(np.linalg.norm(got - tcp[f, :3, 3])))
        if plan.segs[which[f]].kind == "CP":
            seg = plan.segs[which[f]]
            err_path.append(dist_to_polyline(seg.path_p, got))
    res["frame_set_ms_median"] = 1000 * float(np.median(t_frames))
    res["frame_set_ms_p95"] = 1000 * float(np.percentile(t_frames, 95))
    res["tcp_vs_plan_mm_max"] = max(err_plan)
    res["tcp_vs_path_mm_max (straight-move frames)"] = max(err_path)
    # corner cut of C_DIS against the program's sharp corners
    seg = next(s for s in plan.segs if s.kind == "CP" and len(s.lines) > 1)
    cuts = []
    for c in plan.cmds:
        if c.line in seg.lines[:-1]:
            Tw, _ = plan.tcp_world(c, c.target)
            cuts.append(round(dist_to_polyline(seg.path_p, Tw[:3, 3]), 1))
    res["cdis_mm"] = 40.0
    res["corner_cut_mm (how far the rounded path passes the taught corner)"] = cuts

    # between frames (NumPy): keys every frame, and keys thinned to a tolerance
    foot = lambda e: np.array([plan.foot(x) for x in e])      # noqa: E731

    def tcp_of(ts, qi=None, ei=None):
        qq, ee, _g, T, _w = plan.sample(ts)
        if qi is None:
            return T[:, :3, 3]
        ee = np.interp(ts, times, e1)
        return (foot(ee) @ K.fk(qi) @ tool)[:, :3, 3]
    sub = np.linspace(0, times[-1], (n - 1) * 10 + 1)
    want = tcp_of(sub)
    qi = np.array([np.interp(sub, times, q[:, i]) for i in range(6)]).T
    got = tcp_of(sub, qi)
    res["between_frames_every_frame_mm_max"] = float(np.max(np.linalg.norm(got - want, axis=1)))
    for tol in (0.05, 0.5):
        t0 = time.perf_counter()
        kept = thin(times, q, tcp_of, tol)
        res[f"thinned_{tol}mm_keys"] = int(len(kept))
        res[f"thinned_{tol}mm_s"] = time.perf_counter() - t0
    res["keys_every_frame"] = n
    # the numeric way for comparison: damped least squares from the frame before
    t0 = time.perf_counter()
    qn = q[0].copy()
    iters, fails = [], 0
    for f in range(1, n):
        foot_inv = np.linalg.inv(plan.foot(e1[f]))
        goal = foot_inv @ tcp[f] @ np.linalg.inv(tool)
        for it in range(50):
            qn, err = K.dls_step(qn, goal)
            if err < 1e-3:
                break
        iters.append(it + 1)
        if err >= 1e-3:
            fails += 1
    res["dls_ms_per_frame"] = 1000 * (time.perf_counter() - t0) / (n - 1)
    res["dls_iterations_median"] = float(np.median(iters))
    res["dls_iterations_max"] = int(max(iters))
    res["dls_not_within_0.001mm"] = fails
    res["closed_form_ms_per_frame"] = 1000 * res["ik_all_frames_s"] / n
    json.dump(res, open(os.path.join(a.out, "numbers.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))
    np.savez(os.path.join(a.out, "plan.npz"), times=times, q=q, e1=e1, grip=grip, tcp=tcp, exact=exact)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, "robot_cell.blend"))
    if a.pictures or a.gif:
        import pictures
        pictures.make(bpy, sc, by, plan, tcp, times, a)


if __name__ == "__main__":
    main()
