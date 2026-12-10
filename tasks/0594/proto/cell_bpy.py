"""Task 0594 prototype (branch only): the invented cell in the app (Blender 5.2.3 as the venv's bpy).

1. imports ``test_cell.step`` with the app's importer; makes the joints with the app's ``joints.create`` (mill X/Y/Z,
   vise jaw, two doors; robot A1…A6 stacked, two fingers);
2. sets the mill up as the app's CNC machine (tool, work zero on the vise – not on a block) and its milling (the bit);
3. reads the G-code step's length from the app, solves the cell clock (``cell_plan.py``);
4. the mill's part of the timetable becomes ordinary animation steps (Run G-code twice, Move joint for vise and
   doors) and the app's Build bakes them; the robot (0591's planner + closed-form angles) and the two blocks (one
   object each, its holder changing: infeed → tool → vise on the table → tool → outfeed) are keyed per frame with the
   app's key writer;
5. real material removal: the app's own milling, ONE cut timeline per block (``machining.sample`` + ``_timeline`` run
   once per block as the workpiece) – the last block through the app's frame handler, the first through a small
   handler here that writes its timeline's mesh the same way;
6. measures and saves the project.

usage: ~/venv/bin/python cell_bpy.py --step <test_cell.step> --out <dir>
"""
from __future__ import annotations

import argparse
import json
import math
import os
import resource
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)
import cell_plan as CP  # noqa: E402
import cell_robot as CR  # noqa: E402
import make_cell as C  # noqa: E402
import robot_kin as K  # noqa: E402

FPS = 25
MM = 0.001
GRIP_TRAVEL = (CR.krl and 20.0)            # each finger closes 20 mm (opening 120, block 80)
BLOCKS = [f"RAW BLOCK {k + 1}" for k in range(CP.N)]


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def set_up(bpy, step, quality):
    import addon_utils
    from mathutils import Vector

    import fresing_render
    from fresing_render.blender import build, joints
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    res = {}
    t0 = time.perf_counter()
    assert bpy.ops.fresing.import_step(filepath=step, quality=quality) == {"FINISHED"}
    res["import_s"] = time.perf_counter() - t0
    by = {o.get(build.PROP_NAME): o for o in sc.objects if o.get(build.PROP_NAME)}
    t0 = time.perf_counter()

    def slide(name, asm, d):
        o = by[asm]
        joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    slide("Y", "Y.ASM", (0, 1, 0))
    slide("X", "X.ASM", (-1, 0, 0))
    slide("Z", "Z.ASM", (0, 0, 1))
    slide("Vise", "VISE JAW.ASM", (0, 1, 0))
    slide("Door L", "DOOR L.ASM", (1, 0, 0))
    slide("Door R", "DOOR R.ASM", (-1, 0, 0))
    rr = C.robroot()
    for i, (o, d) in enumerate(K.frames(np.zeros(6))):
        ow = (rr @ np.r_[o, 1.0])[:3] * MM
        dw = rr[:3, :3] @ np.asarray(d, float)
        joints.create(sc, "ROTATE", [by[f"A{i + 1}.ASM"]], Vector(ow), Vector(dw), name=f"A{i + 1}")
    yl = rr[:3, :3] @ np.array([0.0, -1.0, 0.0])
    joints.create(sc, "SLIDE", [by["FINGER L.ASM"]], Vector(by["FINGER L.ASM"].matrix_world.translation),
                  Vector(yl), name="Finger L")
    joints.create(sc, "SLIDE", [by["FINGER R.ASM"]], Vector(by["FINGER R.ASM"].matrix_world.translation),
                  Vector(-yl), name="Finger R")
    res["joints_s"] = time.perf_counter() - t0
    res["joints"] = len(sc.fresing.joints)
    for j in sc.fresing.joints:
        j.use_limits = True
        if j.kind == "SLIDE":
            j.slide_min, j.slide_max = (-1.0, 1.0)
        else:
            j.rot_min, j.rot_max = -math.radians(400), math.radians(400)
        joints.apply_limits(j)
    try:
        from fresing_render.blender import waycover
        waycover.set_up_test_mill(sc)                # the Y way covers follow the saddle (as on the test mill)
        res["way_covers"] = True
    except Exception as exc:                          # (prototype: the cell still works without them)
        res["way_covers"] = f"not set up: {exc}"
    return sc, by, res


def set_up_mill(bpy, sc, by, ngc):
    from mathutils import Vector

    from fresing_render.blender import gcode, machining
    gcode.find_axes(sc)
    gcode.use_tool(sc, by["END MILL D10"])
    z = C.vise_top_world() * MM
    gcode.set_zero_point(sc, by["VISE BASE"], Vector(z))          # the work zero belongs to the vise, not a block
    sc.fresing.cnc.spindle_runup = 1.0
    machining.add_bit(sc, by["END MILL D10"])
    s = sc.fresing
    a = s.animations.add()
    a.name, a.tail = "Cell", 0.0
    b = a.blocks.add()
    b.kind, b.start = "GCODE", 0.0
    b.gcode_file = ngc
    gcode.step_changed(sc, b)
    secs = float(b.duration)
    a.blocks.remove(0)
    return a, secs, gcode.problem(sc)


def mill_steps(sc, a, tt, ngc):
    """The mill's rows of the timetable as ordinary animation steps."""
    for r in tt.of("MILL"):
        if r.kind == "gcode":
            b = a.blocks.add()
            b.kind, b.start = "GCODE", r.t0
            b.gcode_file = ngc
            from fresing_render.blender import gcode
            gcode.step_changed(sc, b)
            b.start = r.t0
        elif r.kind == "joint":
            names = ["Door L", "Door R"] if r.data["joint"] == "Doors" else ["Vise"]
            dist = C.DOOR_OPEN if r.data["joint"] == "Doors" else C.JAW_OPEN
            for n in names:
                b = a.blocks.add()
                b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", n, r.t0, r.t1 - r.t0, "SMOOTH"
                b.use_from, b.to_dist = True, r.data["to"] * dist * MM


def robot_columns(plans, tt, times):
    """Joints (n, 6), finger (n,) and the tool point's world matrix (n, 4, 4) (mm) at the frames' times."""
    rows = tt.of("ROBOT")
    q = np.zeros((len(times), 6))
    g = np.zeros(len(times))
    tcp = np.zeros((len(times), 4, 4))
    first = plans[rows[0].data["routine"]]
    q0, _e, g0, T0, _w = first.sample(np.array([0.0]))
    q[:], g[:], tcp[:] = q0[0], 0.0, T0[0]
    grip = 0.0
    for r in rows:
        p = plans[r.data["routine"]]
        sel = times >= r.t0 - 1e-9
        if not sel.any():
            continue
        local = np.clip(times[sel] - r.t0, 0.0, p.duration)
        qq, _e, gg, TT, _w = p.sample(local)
        # (the planner keeps its own gripper state from 0 in every routine: carry the cell's state into it)
        moved = [s for s in p.segs if s.kind == "GRIP"]
        if not moved:
            gg = np.full(len(local), grip)
        else:
            first_t = moved[0].t0
            gg = np.where(local < first_t, grip, gg)
            grip = moved[-1].grip[1]
        q[sel], g[sel], tcp[sel] = qq, gg, TT
    return q, g, tcp


def write_keys(bpy, sc, name_vals):
    from fresing_render.blender import animation, joints
    for name, vals in name_vals.items():
        j = joints.find(sc, name)
        cb = animation._channelbag(j.motion, "OBJECT")
        animation._write(cb, f'["{joints.VALUE}"]', 0,
                         [(f + 1, float(v), "LINEAR", "AUTO") for f, v in enumerate(vals)])


def block_worlds(bpy, sc, by, tt, times, tcp_mm, table_w):
    """{block: (n, 4, 4) world matrices (m)} from its holder chain."""
    hold = CP.holders(tt)
    lanes = CP.lanes(tt, times)
    out = {}
    for k, name in enumerate(BLOCKS):
        ob = by[name]
        W0 = np.array(ob.matrix_world)
        c0 = np.array([C.STARTS[k], C.BELT_Y, C.BELT_TOP + C.BLOCK[2] / 2]) * MM   # its centre in the CAD pose

        def at_centre(c):
            M = W0.copy()
            M[:3, 3] += c - c0
            return M
        x_in, x_out = lanes[k]
        W = np.zeros((len(times), 4, 4))
        chain = hold[k] + [(1e9, None)]
        frame_of = lambda t: int(np.clip(np.searchsorted(times, t - 1e-9), 0, len(times) - 1))  # noqa: E731
        off = None
        for (ta, h), (tb, _n) in zip(chain, chain[1:]):
            sel = (times >= ta - 1e-9) & (times < tb - 1e-9)
            i0 = frame_of(ta)
            if h == "INFEED":
                for i in np.nonzero(sel)[0]:
                    W[i] = at_centre(np.array([x_in[i], C.BELT_Y, C.BELT_TOP + C.BLOCK[2] / 2]) * MM)
            elif h == "OUTFEED":
                for i in np.nonzero(sel)[0]:
                    W[i] = at_centre(np.array([x_out[i], C.BELT_Y, C.BELT_TOP + C.BLOCK[2] / 2]) * MM)
            elif h == "TOOL":
                prev = W[i0 - 1] if i0 > 0 else W0
                Tm = tcp_mm[i0].copy()
                Tm[:3, 3] *= MM
                off = np.linalg.inv(Tm) @ prev
                for i in np.nonzero(sel)[0]:
                    Tm = tcp_mm[i].copy()
                    Tm[:3, 3] *= MM
                    W[i] = Tm @ off
            elif h == "VISE":
                prev = W[i0 - 1]
                off = np.linalg.inv(table_w[i0]) @ prev
                for i in np.nonzero(sel)[0]:
                    W[i] = table_w[i] @ off
        out[name] = W
    return out


def key_objects(bpy, sc, by, worlds):
    from mathutils import Matrix

    from fresing_render.blender import animation
    for name, W in worlds.items():
        ob = by[name]
        ob.rotation_mode = "QUATERNION"
        pw = np.array(ob.parent.matrix_world @ ob.matrix_parent_inverse) if ob.parent else np.eye(4)
        pin = np.linalg.inv(pw)
        locs, quats = [], []
        for M in W:
            B = Matrix((pin @ M).tolist())
            loc, rot, _sc = B.decompose()
            locs.append(loc)
            quats.append(rot)
        ob.animation_data_create()
        if ob.animation_data.action is None:
            ob.animation_data.action = bpy.data.actions.new(f"{name} holders")
        cb = animation._channelbag(ob, "OBJECT")
        for i in range(3):
            animation._write(cb, "location", i, [(f + 1, float(v[i]), "LINEAR", "AUTO") for f, v in enumerate(locs)])
        prev = None
        qs = []
        for q in quats:                         # keep neighbouring quaternions on one side (no flips between keys)
            if prev is not None and prev.dot(q) < 0:
                q = -q
            qs.append(q)
            prev = q
        for i in range(4):
            animation._write(cb, "rotation_quaternion", i,
                             [(f + 1, float(v[i]), "LINEAR", "AUTO") for f, v in enumerate(qs)])


class SecondCut:
    """The cut of a block that is not the app's current workpiece: its own timeline, written into its own mesh on
    every frame change – what ``blender/machining`` would do per workpiece (the glue task)."""

    def __init__(self, bpy, sc, ob, tl, mats, cut_mat):
        self.ob, self.tl, self.mats = ob, tl, mats
        stock = ob.data
        self.mesh = stock.copy()
        self.mesh.name = f"{stock.name} (milled, prototype)"
        n = len(stock.materials)
        self.slot = n
        self.mesh.materials.append(cut_mat)
        ob.data = self.mesh
        self.shown = None

    def show(self, T):
        from fresing_render.blender import machining
        if self.shown == T:
            return
        v, t, src = self.tl.mesh_at(T, marks=False, normals=True)[:3]
        normals = self.tl.mesh_at(T, marks=False, normals=True)[-1]
        mi = np.zeros(len(t), dtype=np.int32)
        mi[src < 0] = self.slot
        ok = (src >= 0) & (src < len(self.mats))
        mi[ok] = self.mats[src[ok]]
        machining._write_mesh(self.mesh, v, t, mi, normals=normals)
        self.shown = T


def cut_blocks(bpy, sc, by):
    """One milling timeline per block: the app's own sample + timeline with each block as the workpiece in turn."""
    from fresing_render.blender import machining
    res, tls = {}, {}
    for name in BLOCKS:
        t0 = time.perf_counter()
        machining.set_workpiece(sc, by[name])
        n = machining.sample(sc)
        t1 = time.perf_counter()
        tl = machining._timeline(sc)
        rt = machining.runtime(sc)
        tls[name] = (tl, np.array(rt["mats"]))
        res[name] = dict(samples=n, sample_s=round(t1 - t0, 2), timeline_s=round(time.perf_counter() - t1, 2),
                         cutting_moves=int(tl.stats.cutting_segments) if tl is not None else 0)
    return res, tls


def build(step, quality="normal", out=None):
    """Everything up to a baked cell: returns (bpy, sc, by, tt, n, res, second)."""
    import bpy

    from fresing_render.blender import animation, machining
    res = {"machine": "Claude Code on the web, 4 cores (Intel Xeon 2.1 GHz), 15 GB, Blender 5.2.3 as the venv's "
                      "bpy, no graphics card"}
    T_all = time.perf_counter()
    sc, by, r = set_up(bpy, step, quality)
    res.update(r)
    res["mesh_objects"] = sum(1 for o in sc.objects if o.type == "MESH")
    ngc = os.path.join(HERE, "program", "part.ngc")
    t0 = time.perf_counter()
    anim, g_secs, problem = set_up_mill(bpy, sc, by, ngc)
    res["cnc_problem"] = problem
    res["gcode_s"] = g_secs
    plans, _ = CR.plans(os.path.join(HERE, "program"))
    tt = CP.plan(plans, g_secs)
    res["solve_s"] = time.perf_counter() - t0
    res["cell_end_s"] = tt.end
    for m in ("INFEED", "ROBOT", "MILL", "OUTFEED"):
        res[f"{m.lower()}_busy_s"] = round(tt.busy(m), 2)
        res[f"{m.lower()}_waited_s"] = round(tt.waited(m), 2)
    if out:
        json.dump(CP.table_json(tt), open(os.path.join(out, "timetable.json"), "w"), indent=1)

    # the mill: ordinary steps, the app's Build
    t0 = time.perf_counter()
    mill_steps(sc, anim, tt, ngc)
    sc.render.fps = FPS
    info = animation.bake(sc, anim)
    res["build_s"] = time.perf_counter() - t0
    n = int(math.ceil(tt.end * FPS)) + 1
    sc.frame_start, sc.frame_end = 1, n
    res["frames"] = n
    times = np.arange(n) / FPS

    # the robot: keys per frame (0591's planner)
    t0 = time.perf_counter()
    q, g, tcp = robot_columns(plans, tt, times)
    cols = {f"A{i + 1}": q[:, i] for i in range(6)}
    cols["Finger L"] = g * 20.0 * MM
    cols["Finger R"] = g * 20.0 * MM
    write_keys(bpy, sc, cols)
    res["robot_keys_s"] = time.perf_counter() - t0

    # the table's place at every frame (the vise rides on it): read once through the frames
    t0 = time.perf_counter()
    table = by["X.ASM"]
    tw = np.zeros((n, 4, 4))
    for f in range(n):
        sc.frame_set(f + 1)
        tw[f] = np.array(table.matrix_world)
    res["read_table_s"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    worlds = block_worlds(bpy, sc, by, tt, times, tcp, tw)
    key_objects(bpy, sc, by, worlds)
    res["block_keys_s"] = time.perf_counter() - t0

    # checks: tool point Blender shows vs the plan; each block's place at its hand-overs
    from mathutils import Matrix  # noqa: F401
    rr = C.robroot()
    a6 = by["A6.ASM"]
    sc.frame_set(1)
    for j in sc.fresing.joints:
        pass
    # (the A6 frame at the CAD pose: every robot joint 0 → the plan's flange at q = 0)
    tool = CR.krl.pose(CR.TOOL1, np.eye(3))
    errs = []
    sample = list(range(1, n + 1, 5))
    M_cad = None
    for f in sample:
        sc.frame_set(f)
        W = np.array(a6.matrix_world)
        if M_cad is None:
            # relation A6 object ↔ flange frame, from frame 1's plan pose
            Tp = tcp[f - 1].copy()
            Tp[:3, 3] *= MM
            M_cad = np.linalg.inv(W) @ Tp
        got = (W @ M_cad)[:3, 3] / MM
        errs.append(float(np.linalg.norm(got - tcp[f - 1][:3, 3])))
    res["tcp_vs_plan_mm_max"] = max(errs)
    del rr

    # material removal: one timeline per block
    t0 = time.perf_counter()
    cuts, tls = cut_blocks(bpy, sc, by)
    res["cut"] = cuts
    res["cut_all_s"] = time.perf_counter() - t0
    first = BLOCKS[0]
    tl1, mats1 = tls[first]
    cut_mat = machining.cut_material(sc, by[BLOCKS[-1]]) or by[first].material_slots[0].material
    second = SecondCut(bpy, sc, by[first], tl1, mats1, cut_mat)

    def handler(scene, _dg=None):
        second.show(float(scene.frame_current + scene.frame_subframe))
    bpy.app.handlers.frame_change_post.append(handler)
    res["rss_after_bake_mb"] = rss_mb()
    res["bake_total_s"] = time.perf_counter() - T_all
    return bpy, sc, by, tt, n, res, second


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--step", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--quality", default="normal")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bpy, sc, by, tt, n, res, second = build(a.step, a.quality, a.out)

    # playing: every frame once, in order (Blender's share: the scene, both cuts)
    ts = []
    for f in range(1, n + 1):
        t1 = time.perf_counter()
        sc.frame_set(f)
        ts.append(time.perf_counter() - t1)
    ts = np.array(ts) * 1000
    res["play_ms_median"] = float(np.median(ts))
    res["play_ms_p95"] = float(np.percentile(ts, 95))
    res["play_ms_max"] = float(ts.max())
    res["play_fps_cpu"] = float(1000.0 / np.mean(ts))
    cut_frames = np.zeros(n, bool)
    for r in tt.of("MILL"):
        if r.kind == "gcode":
            cut_frames[int(r.t0 * FPS):int(r.t1 * FPS) + 1] = True
    res["play_ms_median_while_cutting"] = float(np.median(ts[cut_frames]))
    res["play_ms_median_not_cutting"] = float(np.median(ts[~cut_frames]))
    # random jumps (scrubbing)
    rng = np.random.default_rng(5)
    js = []
    for f in rng.integers(1, n + 1, 60):
        t1 = time.perf_counter()
        sc.frame_set(int(f))
        js.append(time.perf_counter() - t1)
    res["jump_ms_median"] = float(np.median(js) * 1000)
    res["jump_ms_p95"] = float(np.percentile(js, 95) * 1000)
    res["rss_peak_mb"] = rss_mb()

    # the cut blocks at the end: volume removed (a pocket 40 x 40 x 6 with R5 corners + 4 holes Ø10 x 12)
    sc.frame_set(n)
    import manifold3d  # noqa: F401
    from fresing_render.core import machining as core
    vols = {}
    for name in BLOCKS:
        me = by[name].data
        me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        t = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", t)
        s = core.solid_from_mesh(v.reshape(-1, 3), t.reshape(-1, 3))
        vols[name] = dict(volume_mm3=round(s.volume() / MM ** 3, 1), triangles=len(me.loop_triangles))
    res["blocks_at_end"] = vols
    res["expected_removed_mm3"] = round(40 * 40 * 6 - (4 - math.pi) * 25 * 6 + 4 * math.pi * 25 * 12, 1)
    res["block_mm3"] = 80 * 80 * 60
    # the blocks' places at the end
    for k, name in enumerate(BLOCKS):
        res[f"{name} at end (mm)"] = [round(v / MM, 1) for v in by[name].matrix_world.translation]
    t0 = time.perf_counter()
    path = os.path.join(a.out, "cell.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    res["save_s"] = time.perf_counter() - t0
    res["blend_mb"] = os.path.getsize(path) / 1e6
    res["joint_count"] = len(sc.fresing.joints)
    json.dump(res, open(os.path.join(a.out, "numbers.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
