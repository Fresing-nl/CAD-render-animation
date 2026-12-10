"""Task 0592 prototype: the roller conveyor B with Blender's own rigid-body physics (Bullet), for comparison with the
conveyor logic. Branch / study only.

    ~/venv/bin/python rigid_bpy.py [--n 200] [--substeps 10] [--iterations 10] [--friction 0.5] [--frames N]
                                   [--out DIR] [--tag NAME]

The same schedule as the logic (``flow.run``): carton i is put on B's start when the logic lowers it there (it waits
two frames as an "animated" body exactly there, then turns into a normal one), the stopper pin goes down and up at the
logic's times, and – as physics has no gripper – an END GATE at B's end drops at the logic's pick times, so the
front carton rolls off the end onto the floor (that is "picked"). Rollers: 35 kinematic cylinders turned by keys at
v = 0.4 m/s surface speed. Rails, end gate, pin: boxes. Cartons: boxes 300 x 200 x 150 mm, 2 kg.
Measured: time per frame (Blender steps the simulation frame by frame), where each carton is against the logic, tipped /
turned / off the conveyor, pushed into each other, and the same run twice (same numbers?).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

import flow  # noqa: E402
from make_conveyor import LINE  # noqa: E402

TOP = LINE["top"]
BX = LINE["b_x"]
W, D, H = LINE["carton"]


def box(bpy, name, size, loc, coll):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = (v / 2 for v in size)
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    coll.objects.link(ob)
    return ob


def cylinder(bpy, name, r, length, loc, coll, seg=24):
    me = bpy.data.meshes.new(name)
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    v = [(r * math.cos(t), r * math.sin(t), -length / 2) for t in a] + \
        [(r * math.cos(t), r * math.sin(t), length / 2) for t in a]
    f = [(k, (k + 1) % seg, seg + (k + 1) % seg, seg + k) for k in range(seg)]
    f += [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))]
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    coll.objects.link(ob)
    return ob


def keys(ob, path, idx, frames, values, interp="LINEAR"):
    for f, v in zip(frames, values):
        if path == "rigid_body.kinematic":
            ob.rigid_body.kinematic = bool(v)
            ob.keyframe_insert("rigid_body.kinematic", frame=f)
        else:
            getattr(ob, path)[idx] = v
            ob.keyframe_insert(path, index=idx, frame=f)
    act = ob.animation_data.action
    for fc in act.layers[0].strips[0].channelbag(ob.animation_data.action_slot).fcurves:
        if fc.data_path.endswith(path.split(".")[-1]) and (path == "rigid_body.kinematic" or fc.array_index == idx):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT" if path == "rigid_body.kinematic" else interp
            if interp == "LINEAR" and path == "rotation_euler":
                fc.extrapolation = "LINEAR"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--substeps", type=int, default=10)
    ap.add_argument("--iterations", type=int, default=10)
    ap.add_argument("--friction", type=float, default=0.5)
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--tag", default="rigid")
    ap.add_argument("--save-track", action="store_true")
    ap.add_argument("--no-stops", action="store_true", help="no stopper, no end gate: the cartons just run off the end")
    a = ap.parse_args()
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = flow.run(LINE, n=a.n)
    fps = r.fps
    F = a.frames or len(r.pin)
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = 1, F
    coll = sc.collection
    bpy.ops.rigidbody.world_add()
    rw = sc.rigidbody_world
    rw.substeps_per_frame = a.substeps
    rw.solver_iterations = a.iterations
    rw.point_cache.frame_start, rw.point_cache.frame_end = 1, F
    rbc = bpy.data.collections.new("RigidBodyWorld")
    rw.collection = rbc

    def body(ob, kind, shape, kinematic=False, mass=1.0, friction=a.friction):
        rbc.objects.link(ob)
        sc.view_layers[0].objects.active = ob
        ob.select_set(True)
        if ob.rigid_body is None:
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
                bpy.ops.rigidbody.object_add(type=kind)
        rb = ob.rigid_body
        rb.type = kind
        rb.collision_shape = shape
        rb.kinematic = kinematic
        rb.mass = mass
        rb.friction = friction
        rb.restitution = 0.0
        rb.use_margin = True
        rb.collision_margin = 0.001
        rb.use_deactivation = True
        return rb

    # rollers along X, turning so their tops move +Y: ω = v / r
    y_rollers = [0.300 + 0.1 * k for k in range(35)]
    omega = 0.4 / 0.025
    last = F + 10
    for k, y in enumerate(y_rollers):
        ro = cylinder(bpy, f"roller {k:02d}", 0.025, 0.48, (BX, y, TOP - 0.025), coll)
        ro.rotation_mode = "ZYX"
        ro.rotation_euler = (0.0, math.pi / 2, 0.0)
        body(ro, "ACTIVE", "CYLINDER", kinematic=True, friction=0.8)
        keys(ro, "rotation_euler", 2, [1, last], [0.0, -omega * (last - 1) / fps])
    for x in (BX - 0.26, BX + 0.26):
        rail = box(bpy, "rail", (0.02, 3.6, 0.10), (x, 0.25 + 1.8, TOP + 0.03), coll)
        body(rail, "PASSIVE", "BOX", friction=0.2)
    gate = box(bpy, "end gate", (0.48, 0.02, 0.10), (BX, LINE["pick_y"] + D / 2 + 0.012, TOP + 0.05), coll)
    body(gate, "ACTIVE", "BOX", kinematic=True)
    pin = box(bpy, "stopper pin", (0.07, 0.03, 0.08), (BX, LINE["stop_y"], TOP + 0.0), coll)
    body(pin, "ACTIVE", "BOX", kinematic=True)
    floor = box(bpy, "floor", (6.0, 6.0, 0.1), (BX, LINE["pick_y"] + 3.2, 0.0), coll)
    body(floor, "PASSIVE", "BOX")

    # schedule from the logic
    ev = r.events
    fr = lambda t: int(round(t * fps)) + 1  # noqa: E731
    pin_f, pin_z = [1], [TOP + 0.0]
    for t, what, i in ev:
        if what == "pin_down":
            pin_f += [fr(t), fr(t) + 3]
            pin_z += [TOP + 0.0, TOP - 0.05]
        elif what == "pin_up":
            pin_f += [fr(t), fr(t) + 3]
            pin_z += [TOP - 0.05, TOP + 0.0]
    if a.no_stops:
        pin_f, pin_z = [1], [TOP - 0.05]
    keys(pin, "location", 2, pin_f, pin_z)
    gate_f, gate_z = [1], [TOP + 0.05]
    for t, what, i in ev:
        if what == "picked":
            gate_f += [fr(t), fr(t) + 2, fr(t) + 14, fr(t) + 16]
            gate_z += [TOP + 0.05, TOP - 0.08, TOP - 0.08, TOP + 0.05]
    if a.no_stops:
        gate_f, gate_z = [1], [TOP - 0.08]
    keys(gate, "location", 2, gate_f, gate_z)
    enter = {i: fr(t) for t, what, i in ev if what == "B"}
    picked = {i: fr(t) for t, what, i in ev if what == "picked"}
    cartons = []
    y0 = LINE["b_start_y"]
    for i in range(a.n):
        c = box(bpy, f"carton {i:03d}", (W, D, H), (BX, y0, 20.0 + 0.3 * i), coll)
        body(c, "ACTIVE", "BOX", kinematic=True, mass=2.0)
        fe = enter.get(i, F + 5)
        keys(c, "location", 2, [1, fe - 2], [20.0 + 0.3 * i, TOP + H / 2 + 0.0005], interp="CONSTANT")
        keys(c, "rigid_body.kinematic", 0, [1, fe], [1, 0])
        cartons.append(c)
    # step through the frames, as playing / baking does, and read every carton
    T = np.zeros((F, a.n, 3), np.float32)
    E = np.zeros((F, a.n, 3), np.float32)        # tilt (deg from upright), turn about Z (deg, 0 … 90 off the logic)
    times = []
    t_all = time.perf_counter()
    for f in range(1, F + 1):
        t = time.perf_counter()
        sc.frame_set(f)
        times.append((time.perf_counter() - t) * 1000)
        for i, c in enumerate(cartons):
            M = c.matrix_world
            T[f - 1, i] = M.translation
            z, x = M.col[2], M.col[0]
            E[f - 1, i] = (math.degrees(math.acos(max(-1.0, min(1.0, z[2])))),
                           abs(math.degrees(math.atan2(x[1], x[0])) % 180.0), 0.0)
    total = time.perf_counter() - t_all
    # how it went, from the physics' own tracks
    x, y, z = T[:, :, 0], T[:, :, 1], T[:, :, 2]
    tilt = E[:, :, 0]
    turn = np.minimum(E[:, :, 1], 180.0 - E[:, :, 1])
    on_b = (np.abs(x - BX) < 0.30) & (y > LINE["b_start_y"] - 0.05) & (y < LINE["pick_y"] + D / 2 + 0.01) & \
        (z > TOP) & (z < 2.0)
    upright = on_b & (tilt < 5.0)
    end_y = LINE["pick_y"] + D / 2 + 0.03
    passed = {}
    for i in range(a.n):                       # off the end (the "pick"): first frame past the end, below the top
        k = np.flatnonzero((y[:, i] > end_y) & (z[:, i] < TOP))
        if len(k):
            passed[i] = int(k[0]) + 1
    late = [(passed[i] - picked[i]) / fps for i in passed if i in picked]
    side = 0                                   # left B before its end (over the side, or thrown off)
    for i in range(a.n):
        k = np.flatnonzero(on_b[:, i])
        if len(k) and k[-1] < F - 1 and y[k[-1], i] < LINE["pick_y"] - 0.05:
            side += 1
    pen = 0.0
    for f in range(0, F, 5):
        ys = np.sort(y[f, upright[f]])
        if len(ys) > 1:
            pen = max(pen, float((D - np.diff(ys)).max()))
    order = [i for i, _ in sorted(passed.items(), key=lambda kv: kv[1])]
    res = dict(tag=a.tag, n=a.n, frames=F, substeps=a.substeps, iterations=a.iterations, friction=a.friction,
               total_s=total, frame_ms_median=float(np.median(times)), frame_ms_p95=float(np.percentile(times, 95)),
               frame_ms_max=float(np.max(times)),
               tipped_on_b=int((on_b & (tilt > 10.0)).any(0).sum()),
               turned_on_b_deg_p95=float(np.percentile(turn[upright], 95)) if upright.any() else None,
               turned_on_b_deg_max=float(turn[upright].max()) if upright.any() else None,
               sideways_on_b_mm_max=float(np.abs(x - BX)[upright].max() * 1000) if upright.any() else None,
               fell_off_the_side=side,
               passed_the_end=len(passed), passed_out_of_order=int(sum(1 for k, i in enumerate(order) if i != k)),
               end_vs_logic_pick_s_median=float(np.median(late)) if late else None,
               end_vs_logic_pick_s_min=float(np.min(late)) if late else None,
               end_vs_logic_pick_s_max=float(np.max(late)) if late else None,
               upright_pushed_into_each_other_mm_max=pen * 1000,
               final_positions_hash=float(np.abs(T[-1]).sum()))
    with open(os.path.join(a.out, f"{a.tag}.json"), "w") as f:
        json.dump(res, f, indent=1)
    if a.save_track:
        np.savez_compressed(os.path.join(a.out, f"{a.tag}_track.npz"), T=T, E=E)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
