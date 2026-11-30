"""Study 0468: the everyday actions after the joint, one line each (loaded by ``joint_click.py`` with ``everyday``).

Each action is called as its button calls it (the operator, or the property its row sets), timed with the wall clock,
then the window is drawn once (``wm.redraw_timer`` DRAW_WIN_SWAP: every region, the 3D view with the app's overlays –
the joint's "what it moves" highlight while the joint is selected in its list) and that draw is timed too.
"""
import math
import os
import time
import traceback

import bpy


def run(R, S, jc):
    out = {}
    R["steps"]["everyday"] = out
    sc = bpy.context.scene
    s = sc.fresing
    joints = jc.mod("blender.joints")

    def draw():
        t0 = time.perf_counter()
        with jc.override():
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        return round(time.perf_counter() - t0, 3)

    def line(name, fn):
        try:
            t0 = time.perf_counter()
            note = fn()
            t = round(time.perf_counter() - t0, 3)
            d = draw()
            out[name] = {"s": t, "draw after s": d, "note": note}
            jc.log("everyday", name, t, "draw", d, note or "")
        except Exception:  # noqa: BLE001
            out[name] = {"failed": traceback.format_exc()[-500:]}
            jc.log("everyday FAILED", name, traceback.format_exc()[-500:])

    j = s.joints[-1]
    jname = j.name
    out["window draw, joint shown s"] = draw()

    def drag():
        ts = []
        for k in range(5):
            t0 = time.perf_counter()
            jj = joints.find(sc, jname)
            joints.set_value(jj, math.radians(2 * (k + 1)))
            bpy.context.view_layer.update()
            ts.append(time.perf_counter() - t0)
        return f"{1000 * sum(ts) / len(ts):.0f} ms a step (value + scene update, no draw)"
    line("drag a joint, 5 steps", drag)

    def drag_drawn():
        ts = []
        for k in range(3):
            t0 = time.perf_counter()
            jj = joints.find(sc, jname)
            joints.set_value(jj, math.radians(2 * (k + 6)))
            bpy.context.view_layer.update()
            with jc.override():
                bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
            ts.append(time.perf_counter() - t0)
        jj = joints.find(sc, jname)
        joints.set_value(jj, 0.0)
        return f"{1000 * sum(ts) / len(ts):.0f} ms a step drawn (the slider redraws the view each step)"
    line("drag a joint, drawn", drag_drawn)

    def structure():
        rows = s.tree
        i = next((k for k, r in enumerate(rows) if r.obj is not None and r.obj.get("fr_name", "") == "CABLE LAY SPREAD"),
                 min(3, len(rows) - 1))
        s.tree_index = i
        return f"row {i} of {len(rows)}"
    line("select in 2 Structure (a list row)", structure)

    def second_joint():
        crane = next((o for o in sc.objects if o.get("fr_kind") == "assembly" and "CRANE" in o.get("fr_name", "")
                      and not o.get("fr_root")), None)
        if crane is None:
            return "no crane assembly"
        mn = crane.matrix_world.translation
        with jc.override():
            for o in bpy.context.selected_objects:
                o.select_set(False)
        jj = joints.create(sc, "ROTATE", [crane], mn.copy(), __import__("mathutils").Vector((0, 0, 1)))
        return f"{jj.name}"
    line("second joint (joints.create, the crane)", second_joint)

    def lead():
        lm_mod = jc.mod("blender.lead_motions")
        lm = lm_mod.add(sc)
        lm_mod.add_row(sc, lm, jname)
        t0 = time.perf_counter()
        lm.position = 50.0
        bpy.context.view_layer.update()
        return f"slider to 50 %: {time.perf_counter() - t0:.3f} s"
    line("lead motion: new, the joint as a row, slider", lead)

    def key():
        animation = jc.mod("blender.animation")
        a = s.animations.get("Study") or s.animations.add()
        a.name = "Study"
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from = "JOINT", jname, 0.0, 2.0, False
        b.to_angle = math.radians(30)
        t0 = time.perf_counter()
        frames = animation.bake(sc, a)["frames"]
        return f"Build {time.perf_counter() - t0:.2f} s, {frames} frames"
    line("a joint step + Build animation", key)

    def undo_redo():
        with jc.override():
            t0 = time.perf_counter()
            bpy.ops.ed.undo_push(message="study")
            push = time.perf_counter() - t0
            t0 = time.perf_counter()
            bpy.ops.ed.undo()
            u = time.perf_counter() - t0
            t0 = time.perf_counter()
            bpy.ops.ed.redo()
            r = time.perf_counter() - t0
        return f"undo push {push:.2f} s, undo {u:.2f} s, redo {r:.2f} s"
    line("undo push / undo / redo", undo_redo)

    def save():
        path = os.path.join(jc.OUT, "saved_study.blend")
        t0 = time.perf_counter()
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
        return f"{time.perf_counter() - t0:.2f} s, {os.path.getsize(path) / 1e6:.0f} MB"
    line("save (a copy)", save)

    def backup():
        b = jc.mod("blender.backups")
        if not bpy.data.filepath:
            return "project not saved: skipped"
        got = b.make(bpy.context.scene, force=True, note=False)
        return str(got)[-120:]
    line("backup", backup)

    def look():
        sc2 = bpy.context.scene
        g = next((g for g in sc2.fresing.groups if g.name), None)
        if g is None:
            return "no group"
        g.wear = 0.3 if g.wear < 0.25 else 0.1
        return f"group '{g.name}' wear"
    line("Looks: a group's wear", look)

    def hover_move():
        hover = jc.mod("blender.hover")
        x, y = S["xy"]
        o, d = jc.ray_at(x, y)
        h = hover.look(bpy.context.scene, bpy.context.evaluated_depsgraph_get(), o, d)
        return f"{h.ms:.1f} ms ({h.text[:40]})"
    line("hover: one look (ray + face)", hover_move)
