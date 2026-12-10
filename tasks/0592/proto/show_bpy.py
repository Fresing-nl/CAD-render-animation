"""Task 0592 prototype: the test line in Blender (the venv's bpy + this repository's app), products shown four ways,
measured. Branch / study only – nothing here runs in the app.

    ~/venv/bin/python show_bpy.py --method gn|keys|dense|handler|none [--n 200] [--copies 1] [--out DIR]
                                  [--save] [--render still|clip|none]

* the line: ``make_conveyor.py``'s STEP imported with the app's own import (draft), the gripper (carriage X, ram Z),
  the stopper pin and the transfer lift keyed per frame from the flow, the rollers turning by simple-expression
  drivers on ``frame`` (no scripts needed);
* the products: the flow of ``flow.py`` (200 cartons), shown as
    gn       one point per product + a hidden table "FR flow table" (each product's frames from spawn to gone, one
             point each: place + turn); Geometry Nodes pick the frame's row by Scene Time and instance the carton
             (like the tracks' run and the hoses' shapes: no Python per frame, works in renders and with scripts off)
    keys     one object per product (a linked copy of the carton), location / turn / scale keyed only where the
             motion changes (linear keys, 0.5 mm / 0.1° tolerance), scale 0 while not there
    dense    the same, a key at every frame the product is there
    handler  one point per product, a frame_change_post handler writes the points from the table in memory (like
             chips and coolant); Geometry Nodes only instance
* ``--copies K``: K copies of the line's flow side by side (6 m apart), for "thousands of products": the carton count
  is K x n and K copies of the machine are NOT made (only the products).
Writes ``<out>/<method>_<n*K>.json`` with the numbers.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)

import numpy as np  # noqa: E402

import flow  # noqa: E402
from make_conveyor import LINE  # noqa: E402

STEP = os.path.join(HERE, "out", "test_conveyor.step")


def rss_mb():
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS"):
                return int(line.split()[1]) / 1024.0
    return 0.0


def set_up_line(bpy):
    import addon_utils

    import fresing_render
    from fresing_render.blender import build
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    if not os.path.exists(STEP):
        import subprocess
        subprocess.run([sys.executable, os.path.join(HERE, "make_conveyor.py"), STEP], check=True)
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    named = {}
    for o in sc.objects:
        named.setdefault(o.get(build.PROP_NAME), []).append(o)
    return sc, named


def product_source(bpy, sc, named):
    """The carton as the product: a copy with its origin at the bottom's centre, kept out of the scene's view."""
    c = named["CARTON"][0]
    me = c.data.copy()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ np.array(c.matrix_world)[:3, :3].T + np.array(c.matrix_world)[:3, 3]
    lo, hi = co.min(0), co.max(0)
    co -= np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]], np.float32)
    me.vertices.foreach_set("co", co.reshape(-1))
    me.update()
    src = bpy.data.objects.new("FR product", me)
    for k, s in enumerate(c.material_slots):
        src.material_slots[k].link = s.link
        src.material_slots[k].material = s.material
    coll = bpy.data.collections.new("FR products")
    sc.collection.children.link(coll)
    coll.objects.link(src)
    src.hide_viewport = src.hide_render = True       # instanced, never drawn itself
    c.hide_viewport = c.hide_render = True           # the CAD carton stands for "the product"
    return src, coll


def machine_keys(bpy, sc, named, r):
    """Gripper, stopper and lift keyed per frame (as a Build would key their joints), rollers turning."""
    F = len(r.pin)
    frames = np.arange(1, F + 1, dtype=np.float32)

    def key(ob, path, idx, values):
        if ob.animation_data is None:
            ob.animation_data_create()
        if ob.animation_data.action is None:
            ob.animation_data.action = bpy.data.actions.new(ob.name + " flow")
        fc = ob.animation_data.action.fcurves.new(path, index=idx) if hasattr(ob.animation_data.action, "fcurves") \
            else None
        if fc is None:
            ob.keyframe_insert(path, index=idx, frame=1)
            fc = next(c for c in ob.animation_data.action.layers[0].strips[0].channelbag(
                ob.animation_data.action_slot).fcurves if c.data_path == path and c.array_index == idx)
            fc.keyframe_points.clear()
        fc.keyframe_points.add(F)
        fc.keyframe_points.foreach_set("co", np.column_stack([frames, values]).astype(np.float32).ravel())
        fc.keyframe_points.foreach_set("interpolation", np.full(F, 1, np.int32))   # LINEAR
        fc.update()

    car = named["CARRIAGE.ASM"][0]
    ram = named["Z RAM.ASM"][0]
    pin = named["STOPPER.ASM"][0]
    lift = named["TRANSFER LIFT.ASM"][0]
    x0 = car.location.x
    key(car, "location", 0, x0 + (r.grip[:, 0] - LINE["transfer"][0]))
    z0 = ram.location.z
    key(ram, "location", 2, z0 + (r.grip[:, 1] - LINE["gantry_z_up"]))
    key(pin, "location", 2, pin.location.z + r.pin)
    key(lift, "location", 2, lift.location.z + r.lift)
    sc.frame_start, sc.frame_end = 1, F
    sc.render.fps = r.fps
    # rollers turn: ω = v / r, a simple expression on frame
    for name, axis, v in (("ROLLER", 0, 0.4), ("TRANSFER ROLLER", 1, 0.5), ("OUTFEED ROLLER", 0, 0.5),
                          ("CURVE ROLLER", 0, 0.5), ("DRUM", 1, 0.5)):
        for o in named.get(name, []):
            d = o.driver_add("rotation_euler", axis).driver
            d.type = "SCRIPTED"
            sign = -1.0 if axis == 0 else 1.0
            d.expression = f"{o.rotation_euler[axis]:.6f} + frame * {sign * v / 0.025 / r.fps:.6f}"
            assert d.is_simple_expression, d.expression


def windows(r):
    """Each product's frames from spawn to gone: (first, count) and the rows packed one after the other."""
    F, n = r.alive.shape
    first = np.argmax(r.alive, axis=0)
    count = r.alive.sum(0)
    off = np.concatenate([[0], np.cumsum(count)[:-1]])
    rows = np.concatenate([np.arange(first[i], first[i] + count[i]) for i in range(n)])
    who = np.repeat(np.arange(n), count)
    return first.astype(np.int32), count.astype(np.int32), off.astype(np.int32), rows, who


def copies_of(r, K):
    """K copies of the flow side by side (y + 6 m each)."""
    if K == 1:
        return r
    P = np.concatenate([r.P + np.array([0.0, 6.0 * k, 0.0], np.float32) for k in range(K)], axis=1)
    return flow.Result(r.fps, P, np.tile(r.yaw, (1, K)), np.tile(r.alive, (1, K)), r.grip, r.pin, r.lift,
                       np.tile(r.spawn_t, K), np.tile(r.gone_t, K), r.min_gap, r.seconds)


def points_mesh(bpy, name, n):
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    return me


def instancer_tree(bpy, name, timed: bool):
    """timed: the frame's row picked from the table by Scene Time; else the points are written from outside."""
    from fresing_render.blender import flex
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Table", in_out="INPUT", socket_type="NodeSocketObject")
    ng.interface.new_socket("Product", in_out="INPUT", socket_type="NodeSocketObject")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    lk = ng.links.new
    gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")

    def attr(nm, kind):
        a = N.new("GeometryNodeInputNamedAttribute")
        a.data_type = kind
        a.inputs["Name"].default_value = nm
        return flex._sock(a.outputs, "Attribute")

    def math_(op, a, b):
        m = N.new("ShaderNodeMath")
        m.operation = op
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                m.inputs[k].default_value = v
            else:
                lk(v, m.inputs[k])
        return m.outputs[0]

    geo = gin.outputs["Geometry"]
    if timed:
        st = N.new("GeometryNodeInputSceneTime")
        k = math_("SUBTRACT", math_("SUBTRACT", st.outputs["Frame"], 1.0), attr("fr_first", "INT"))
        n_ = attr("fr_count", "INT")
        alive = math_("MULTIPLY", math_("GREATER_THAN", k, -0.5), math_("LESS_THAN", k, math_("SUBTRACT", n_, 0.5)))
        idx_f = math_("ADD", attr("fr_off", "INT"), math_("MINIMUM", math_("MAXIMUM", k, 0.0),
                                                           math_("SUBTRACT", n_, 1.0)))
        to_int = N.new("FunctionNodeFloatToInt")
        to_int.rounding_mode = "ROUND"
        lk(idx_f, to_int.inputs[0])
        table = N.new("GeometryNodeObjectInfo")
        table.transform_space = "ORIGINAL"
        lk(gin.outputs["Table"], table.inputs["Object"])

        def sample(value, kind):
            s = N.new("GeometryNodeSampleIndex")
            s.data_type, s.domain = kind, "POINT"
            lk(table.outputs["Geometry"], s.inputs["Geometry"])
            lk(to_int.outputs[0], s.inputs["Index"])
            lk(value, flex._sock(s.inputs, "Value"))
            return flex._sock(s.outputs, "Value")
        pos = sample(N.new("GeometryNodeInputPosition").outputs[0], "FLOAT_VECTOR")
        yaw = sample(attr("fr_yaw", "FLOAT"), "FLOAT")
        sp = N.new("GeometryNodeSetPosition")
        lk(geo, sp.inputs["Geometry"])
        lk(pos, sp.inputs["Position"])
        geo = sp.outputs[0]
    else:
        alive = attr("fr_alive", "FLOAT")
        yaw = attr("fr_yaw", "FLOAT")
    dele = N.new("GeometryNodeDeleteGeometry")
    lk(geo, dele.inputs["Geometry"])
    lk(math_("LESS_THAN", alive, 0.5), dele.inputs["Selection"])
    rot = N.new("ShaderNodeCombineXYZ")
    lk(yaw, rot.inputs["Z"])
    inst = N.new("GeometryNodeInstanceOnPoints")
    lk(dele.outputs[0], inst.inputs["Points"])
    prod = N.new("GeometryNodeObjectInfo")
    prod.transform_space = "ORIGINAL"
    prod.inputs["As Instance"].default_value = True
    lk(gin.outputs["Product"], prod.inputs["Object"])
    lk(prod.outputs["Geometry"], inst.inputs["Instance"])
    lk(rot.outputs[0], inst.inputs["Rotation"])
    lk(inst.outputs[0], gout.inputs[0])
    return ng


def put(mod, ng, name, value):
    ident = next(s.identifier for s in ng.interface.items_tree if getattr(s, "name", "") == name
                 and getattr(s, "in_out", "") == "INPUT")
    from fresing_render.blender import flex
    flex._put(mod, ident, value)


def show_gn(bpy, sc, src, coll, r, timed=True):
    F, n = r.alive.shape
    first, count, off, rows, who = windows(r)
    tme = points_mesh(bpy, "FR flow table", len(rows))
    tme.vertices.foreach_set("co", r.P[rows, who].astype(np.float32).ravel())
    a = tme.attributes.new("fr_yaw", "FLOAT", "POINT")
    a.data.foreach_set("value", r.yaw[rows, who].astype(np.float32))
    table = bpy.data.objects.new("FR flow table", tme)
    coll.objects.link(table)
    table.hide_viewport = table.hide_render = True
    me = points_mesh(bpy, "FR flow", n)
    for nm, vals in (("fr_first", first), ("fr_count", count), ("fr_off", off)):
        at = me.attributes.new(nm, "INT", "POINT")
        at.data.foreach_set("value", vals)
    ob = bpy.data.objects.new("FR flow", me)
    coll.objects.link(ob)
    ng = instancer_tree(bpy, "FR flow", timed=True)
    mod = ob.modifiers.new("FR flow", "NODES")
    mod.node_group = ng
    put(mod, ng, "Table", table)
    put(mod, ng, "Product", src)
    return {"table_points": int(len(rows))}


def show_handler(bpy, sc, src, coll, r):
    F, n = r.alive.shape
    me = points_mesh(bpy, "FR flow", n)
    me.attributes.new("fr_alive", "FLOAT", "POINT")
    me.attributes.new("fr_yaw", "FLOAT", "POINT")
    ob = bpy.data.objects.new("FR flow", me)
    coll.objects.link(ob)
    ng = instancer_tree(bpy, "FR flow", timed=False)
    mod = ob.modifiers.new("FR flow", "NODES")
    mod.node_group = ng
    put(mod, ng, "Product", src)
    P, Y, Al = r.P, r.yaw, r.alive.astype(np.float32)

    def write(scene, _dg=None):
        f = min(max(scene.frame_current - 1, 0), F - 1)
        m = bpy.data.meshes["FR flow"]
        m.vertices.foreach_set("co", P[f].ravel())
        m.attributes["fr_alive"].data.foreach_set("value", Al[f])
        m.attributes["fr_yaw"].data.foreach_set("value", Y[f])
        m.update()
    bpy.app.handlers.frame_change_pre.append(write)
    write(sc)
    return {}


def simplify(t, Q, tol):
    """Greedy: keep the frames where straight lines between kept frames stray more than tol (per column)."""
    keep = [0]
    i = 0
    m = len(t)
    while i < m - 1:
        j = i + 2
        while j < m:
            seg = Q[i:j + 1]
            u = (t[i:j + 1] - t[i]) / (t[j] - t[i])
            lin = Q[i] + np.outer(u, Q[j] - Q[i])
            if np.any(np.abs(seg - lin) > tol):
                break
            j += 1
        keep.append(j - 1)
        i = j - 1
    return np.array(keep)


def show_keys(bpy, sc, src, coll, r, dense=False):
    from fresing_render.blender import animation as _A  # noqa: F401  (the app's own key writing is per channel)
    F, n = r.alive.shape
    tol = np.array([0.0005, 0.0005, 0.0005, math.radians(0.1)])
    nkeys = 0
    for i in range(n):
        al = np.flatnonzero(r.alive[:, i])
        f0, f1 = int(al[0]), int(al[-1])
        t = np.arange(f0, f1 + 1, dtype=np.float64)
        Q = np.column_stack([r.P[f0:f1 + 1, i], r.yaw[f0:f1 + 1, i]]).astype(np.float64)
        keep = np.arange(len(t)) if dense else simplify(t, Q, tol)
        ob = bpy.data.objects.new(f"FR product {i:04d}", src.data)
        for k, s in enumerate(src.material_slots):
            ob.material_slots[k].link = s.link
            ob.material_slots[k].material = s.material
        coll.objects.link(ob)
        ob.animation_data_create()
        act = bpy.data.actions.new(ob.name)
        ob.animation_data.action = act
        chans = [("location", 0, Q[keep, 0]), ("location", 1, Q[keep, 1]), ("location", 2, Q[keep, 2]),
                 ("rotation_euler", 2, Q[keep, 3])]
        tk = t[keep] + 1
        # scale 0 before spawn and after gone: two constant keys each side
        sval = np.array([0.0, 1.0, 1.0, 0.0])
        st = np.array([f0, f0 + 1, f1 + 1, f1 + 2], dtype=np.float64)
        for path, idx, vals in chans + [("scale", j, sval) for j in range(3)]:
            ob.keyframe_insert(path, index=idx, frame=1)
            fcs = act.layers[0].strips[0].channelbag(ob.animation_data.action_slot).fcurves
            fc = next(c for c in fcs if c.data_path == path and c.array_index == idx)
            fc.keyframe_points.clear()
            tt = st if path == "scale" else tk
            fc.keyframe_points.add(len(tt))
            fc.keyframe_points.foreach_set("co", np.column_stack([tt, vals]).astype(np.float32).ravel())
            interp = 0 if path == "scale" else 1                  # CONSTANT / LINEAR
            fc.keyframe_points.foreach_set("interpolation", np.full(len(tt), interp, np.int32))
            fc.update()
            nkeys += len(tt)
    return {"keys": int(nkeys), "objects": int(n)}


def check(bpy, sc, r, method, frames):
    """Products drawn where the flow says: the evaluated instances / objects against the table."""
    worst = 0.0
    counts = []
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        want = r.P[f - 1][r.alive[f - 1]]
        if method in ("gn", "handler"):
            got = np.array([tuple(inst.matrix_world.translation) for inst in dg.object_instances
                            if inst.is_instance and inst.parent and inst.parent.name == "FR flow"])
        else:
            got = np.array([tuple(o.evaluated_get(dg).matrix_world.translation) for o in sc.objects
                            if o.name.startswith("FR product ") and o.evaluated_get(dg).scale[0] > 0.5])
        counts.append((len(got), int(len(want))))
        if len(got) and len(want):
            d = np.linalg.norm(got[:, None, :] - want[None, :, :], axis=2).min(1)
            worst = max(worst, float(d.max()))
    return worst, counts


def timed_frames(sc, frames):
    out = []
    for f in frames:
        t = time.perf_counter()
        sc.frame_set(int(f))
        out.append((time.perf_counter() - t) * 1000)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="gn")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--copies", type=int, default=1)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--render", default="none")
    ap.add_argument("--max-s", type=float, default=0.0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import bpy
    res = {"method": a.method, "machine": "Claude Code on the web, 4 cores Intel Xeon 2.1 GHz, no graphics card, "
                                          "Blender 5.2.3 as the venv's bpy"}
    m0 = rss_mb()
    t = time.perf_counter()
    sc, named = set_up_line(bpy)
    res["import_s"] = time.perf_counter() - t
    r = flow.run(LINE, n=a.n, max_s=a.max_s or None)
    res["logic_s"] = r.seconds
    r = copies_of(r, a.copies)
    F, n = r.alive.shape
    res.update(products=int(n), frames=int(F), fps=r.fps, on_line_max=int(r.alive.sum(1).max()),
               min_gap_mm=r.min_gap * 1000)
    src, coll = product_source(bpy, sc, named)
    machine_keys(bpy, sc, named, r)
    sc.frame_set(1)
    m1 = rss_mb()
    t = time.perf_counter()
    if a.method == "gn":
        res.update(show_gn(bpy, sc, src, coll, r))
    elif a.method == "handler":
        res.update(show_handler(bpy, sc, src, coll, r))
    elif a.method in ("keys", "dense"):
        res.update(show_keys(bpy, sc, src, coll, r, dense=a.method == "dense"))
    sc.frame_set(2)
    res["make_s"] = time.perf_counter() - t
    res["rss_line_mb"] = m1 - m0
    res["rss_products_mb"] = rss_mb() - m1
    busy = int(np.argmax(r.alive.sum(1)))                    # the busiest frame
    f0 = max(2, min(busy - 125, F - 260))
    seq = timed_frames(sc, range(f0, f0 + 250))
    rng = np.random.default_rng(1)
    jumps = timed_frames(sc, rng.integers(1, F, 100))
    res["play_ms_median"] = float(np.median(seq))
    res["play_ms_p95"] = float(np.percentile(seq, 95))
    res["jump_ms_median"] = float(np.median(jumps))
    res["play_frames_from"] = f0
    # the same without products: the machine alone (subtract for the products' own cost)
    if a.method != "none":
        hide = [o for o in coll.objects]
        for o in hide:
            o.hide_viewport = True
        if a.method == "handler":
            bpy.app.handlers.frame_change_pre.clear()
        seq0 = timed_frames(sc, range(f0, f0 + 250))
        res["machine_only_ms_median"] = float(np.median(seq0))
        for o in hide:
            if o.name not in ("FR product", "FR flow table"):
                o.hide_viewport = False
        if a.method == "handler":
            show_handler.__wrapped__ = None
    if a.method != "none" and a.copies == 1:
        if a.method == "handler":                       # the handler was taken off above: put it back
            bpy.app.handlers.frame_change_pre.clear()
            coll.objects["FR flow"].modifiers.clear()
            bpy.data.objects.remove(coll.objects["FR flow"])
            bpy.data.meshes.remove(bpy.data.meshes["FR flow"])
            show_handler(bpy, sc, src, coll, r)
        worst, counts = check(bpy, sc, r, a.method, [f0 + 10, busy, F // 3, 2 * F // 3])
        res["worst_place_mm"] = worst * 1000
        res["counts_drawn_vs_flow"] = counts
    if a.save:
        p = os.path.join(a.out, f"{a.method}_{n}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=p, compress=False)
        res["blend_mb"] = os.path.getsize(p) / 1e6
        t = time.perf_counter()
        bpy.ops.wm.open_mainfile(filepath=p)
        res["open_s"] = time.perf_counter() - t
        os.remove(p)
    path = os.path.join(a.out, f"{a.method}_{n}.json")
    with open(path, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
