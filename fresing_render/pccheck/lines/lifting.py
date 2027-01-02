"""PC-check lines: lifting plans, the lifting gear window and the cranes' rigging.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import math
import os
import shutil
import time

from ..checks import (CRANE_A, DATA, line, _check, _small_output, _tandem_beam)  # noqa: F401


LOADS = os.path.join(DATA, "test_loads.step")          # task 0231: the invented loads (pump skid, container)


@line("lifting.place", "Lifting plan: place a crane from the library", "0.2.156",
      what="The built-in AT-40 sample crane placed beside the test crane (import, joints, cylinders, poses, the hoist "
           "rope as a cable); every pose of its file puts the hook block where the crane's own kinematics say; a "
           "second AT-40 gets its own names; Remove leaves nothing of it", order=180)
def lifting_place(ctx):
    import bpy

    from ...blender import lifting
    scene = ctx.fresh(CRANE_A)
    n0 = len(bpy.data.objects), len(scene.fresing.joints)
    t0 = time.time()
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (8.0, 0.0, 0.0), math.pi)
    t_place = time.time() - t0
    msg = lifting.check_rig(scene)
    c2 = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (-8.0, 0.0, 0.0), 0.0)
    _check(c2.name == lifting.EXAMPLE_CRANE + " 2", f"the second crane is called '{c2.name}'")
    names = [j.name for j in scene.fresing.joints]
    _check(len(names) == len(set(names)), "two joints share a name")
    lifting.remove(scene, scene.fresing.lifting.cranes[1])
    lifting.remove(scene, scene.fresing.lifting.cranes[0])
    _check((len(bpy.data.objects), len(scene.fresing.joints)) == n0, "Remove left something of the cranes behind")
    ctx.metric("place AT-40", round(t_place, 1), "s")
    return msg


@line("lifting.place_numbers", "Lifting plan: radius, capacity and use beside the mouse", "0.2.689",
      what="The built-in AT-40 beside a box load: the numbers Place… and Set-down point… show at a point are the plan's "
           "own (the same crane use as the panel after Above the load); a point far outside is out of reach", order=185)
def lifting_place_numbers(ctx):
    import bpy
    import numpy as np

    from ...blender import lifting, lifting_path
    from ...core import lift_place
    scene = ctx.fresh(CRANE_A)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (8.0, 0.0, 0.0), math.pi)
    _check(bpy.ops.fresing.lifting_box(size=(3.0, 2.0, 1.5), mass=4.0) == {"FINISHED"}, "no box load")
    load = lifting.active_load(scene)
    _check(lifting.apply_pose(scene, c, "Set up"), "no Set up pose")
    checks = lifting_path.checks(scene, c, load, clearance=False)
    values = lifting.values(scene, c)
    p = lifting.above_load(scene, load, rigging=True, crane=c)
    spot = lift_place.at_point(checks, values, lifting.to_model(c, p))
    _check(spot.use is not None, f"no use beside the load: {spot.why}")
    _check(bpy.ops.fresing.lifting_hook_above() == {"FINISHED"}, "Above the load failed")
    ro = lifting.readout(scene, c, load)
    _check(abs(ro.use - spot.use) < 0.015, f"beside the mouse {spot.use:.3f}, the panel {ro.use:.3f}")
    far = lift_place.at_point(checks, values, lifting.to_model(c, np.asarray(p) + (200.0, 0.0, 0.0)))
    _check(far.why == lift_place.OUT, f"200 m away is not out of reach: {far.why}")
    return " · ".join(t for t, _st in lift_place.words(spot))


@line("lifting.setup", "Lifting plan: set up an own crane from its STEP", "0.2.161",
      what="The built-in KB-20's bare STEP rigged through Set up a crane's buttons by names (joints with roles, "
           "cylinders, hook, stabilisers, masses, chart, poses), Check, Save into a library; the saved file equals the "
           "built-in rig; placed again it hooks where the built-in crane hooks", order=190)
def lifting_setup(ctx):
    import bpy
    import numpy as np

    from ...blender import crane_example, lifting, lifting_rig_out
    from ...core import lifting_reach as LR
    step = os.path.join(DATA, "lifting", "KB-20", "KB-20.step")
    scene = ctx.fresh(step, quality="normal")
    t0 = time.time()
    made = crane_example.rig(scene, "KB-20", check=True, clash=False)
    t_rig = time.time() - t0
    from ...blender import setup_crane
    red = [p.text for p in setup_crane.settings(scene).problems if p.severity == "red"]
    _check(not red, "Check: " + "; ".join(red[:2]))
    lib = os.path.join(ctx.work, "lifting_setup_library")      # the check's own folder, never the user's library
    shutil.rmtree(lib, ignore_errors=True)
    os.makedirs(lib, exist_ok=True)
    path = lifting_rig_out.save(scene, lib)
    import json
    with open(path, encoding="utf-8") as fh:
        saved = json.load(fh)
    diffs = crane_example.compare("KB-20", saved, made)
    _check(not diffs, "the saved crane differs from the built-in: " + "; ".join(diffs[:3]))
    scene = ctx.fresh(CRANE_A)
    c = lifting.place(bpy.context, path, (8.0, 0.0, 0.0), 0.0)
    ref = LR.Rig(crane_example.builtin("KB-20"))
    target = ref.hook({"Main boom": 30.0, "Knuckle": -20.0, "Extension": 500.0, "Hoist": 2000.0})
    t1 = time.time()
    a = lifting.hook_to(scene, c, lifting.to_world(c, target))
    t_hook = time.time() - t1
    _check(a.ok, f"Hook to here on the own crane: {a.reason}")
    err = float(np.linalg.norm(lifting.rig_of(c).hook({**lifting.values(scene, c), **a.values}) - target))
    _check(err < 5.0, f"the hook is {err:.1f} mm off")
    ctx.metric("set up KB-20", round(t_rig, 1), "s")
    ctx.metric("hook to here (own crane)", round(t_hook * 1000.0), "ms")
    return f"{len(saved['rig']['joints'])} joints saved, the same as the built-in; hook {err:.1f} mm from the point"


@line("lifting.hook", "Lifting plan: load, CoG and Hook to here", "0.2.156",
      what="The test crane's boom made the load (1.2 t), its CoG marker worked out from the parts' volumes; the "
           "AT-40 puts its hook above it with Hook to here; the crane use shown is the chart's at that radius", order=200)
def lifting_hook(ctx):
    import bpy

    from ...blender import lifting
    scene = ctx.fresh(CRANE_A)
    t0 = time.time()
    c, ld, a = lifting.set_up_example(bpy.context)
    _check(a.ok, f"Hook to here: {a.reason}")
    t_all = time.time() - t0
    cog = lifting.check_cog(scene)
    t1 = time.time()
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    t_hook = time.time() - t1
    _check(a.ok, f"Hook to here again: {a.reason}")
    msg = lifting.check_example(scene)
    ctx.metric("hook to here", round(t_hook * 1000.0), "ms")
    ctx.metric("crane + load + hook", round(t_all, 1), "s")
    return f"{cog}; {msg}"


@line("lifting.hang", "Lifting plan: rig the pump skid and hang it on the hook", "0.2.192",
      what="The pump skid of test_loads.step (6 t) as the load, its four padeyes found by name, Above the load with "
           "the AT-40, Hang on the hook: its CoG under the hook, the legs' forces within 1 % of the hand formulas "
           "(C3 rule), the load follows the hook; Set down puts it on the floor under it (task 0490)", order=210)
def lifting_hang(ctx):
    import bpy

    from ...blender import build, lifting, lifting_rig, logic
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length = 4.0
    ld.clearance = 3.2
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    t0 = time.time()
    lifting_rig.hang(scene, c, ld)
    t_hang = time.time() - t0
    msg = lifting_rig.check_hang(scene)
    lifting_rig.set_down(scene, ld)
    lifting._update()
    g = lifting_rig.ground_gap(scene, ld)
    _check(g is not None and abs(g["gap"]) <= lifting_rig.GROUND_TOL,
           f"Set down did not put the skid on the floor ({g})")
    ctx.metric("hang on the hook", round(t_hang * 1000.0), "ms")
    return msg


@line("lifting.load_swings", "Lifting plan: the load swings when the crane slews, the plan's numbers do not", "0.2.702",
      what="The pump skid of test_loads.step (6 t) in its slings on a new AT-40, which starts on Load swings: Calm; a film "
           "slews the crane 40° in 4 s and stops. Calm swings up to 3°, Lively up to 8°, None not at all; at the widest "
           "swing the slings and the skid still sit in the hook as they were hung, and the crane use, every check and the "
           "height above the ground are those of the still load; a picture of the widest swing", order=215)
def lifting_load_swings(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, build, cameras, joints, lifting, lifting_path as LP, lifting_rig, logic, render, swing
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    _check(c.load_swing == "CALM", f"a new crane's Load swings is '{c.load_swing}', not Calm")
    name = c.name
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length = 4.0
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True), ld)
    _check(a.ok, f"Above the load: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    slew = joints.find(scene, lifting.prefix(c) + lifting.rig_of(c).role["slew"])
    film = scene.fresing.animations.add()
    film.name, film.fps = "Slew", "25"
    b = film.blocks.add()
    b.kind, b.joint, b.start, b.duration = "JOINT", slew.name, 0.0, 4.0
    b.to_angle = joints.get_value(slew) - math.radians(40.0)
    b = film.blocks.add()
    b.kind, b.joint, b.start, b.duration = "JOINT", slew.name, 8.0, 0.2           # (it hangs on for 4 s)
    b.to_angle = joints.get_value(slew) - math.radians(40.0)

    def look(f):
        scene.frame_set(f)
        lifting._update()
        lifting.forget()
        LP.forget()
        rows = [(r.id, r.status, r.value) for r in LP.live_rows(scene, c, ld, force=True)]
        r = lifting.readout(scene, c, ld)
        said = [round(x, 3) for x in (r.radius, r.height, r.boom, r.boom_angle, r.use)]     # as read, not the last digits
        return said, rows, round(lifting_rig.ground_gap(scene, ld)["gap"], 3)
    widest, seconds, at = {}, {}, {}
    for style, most in (("LIVELY", 8.5), ("CALM", 3.2), ("NONE", 0.0)):
        c = lifting.crane_named(scene, name)
        c.load_swing = style
        t0 = time.perf_counter()
        animation.bake(scene, film)
        seconds[style] = time.perf_counter() - t0
        angle = np.degrees(swing.LAST[0]["angle"]) if swing.LAST else np.zeros(1)
        widest[style] = float(angle.max())
        _check(widest[style] <= most, f"{style.capitalize()}: the load swings out by {widest[style]:.1f}°, more than {most:.1f}°")
        if style == "LIVELY":
            f = int(np.argmax(angle)) + 1
            scene.frame_set(1)
            lifting._update()
            motion = swing.crane_hoist(scene, c).motion
            hung = [ld.hang] + [r.obj for r in ld.rig_objects if r.obj is not None]
            first = [motion.matrix_world.inverted() @ o.matrix_world for o in hung]
            at[style] = look(f)
            now = [motion.matrix_world.inverted() @ o.matrix_world for o in hung]
            off = max((p.translation - q.translation).length for p, q in zip(first, now))
            _check(off < 0.001, f"at the widest swing the slings sit {off * 1000:.1f} mm from where they hang on the hook")
            scene.camera = cameras.add_camera(scene, "FRONT", 35.0, "PC check load swings", points=np.vstack(
                [lifting_rig.load_points(ld), np.array([motion.matrix_world.translation])]))
            _small_output(scene.fresing, 640, 360)
            scene.fresing.use_gpu = False
            path = os.path.join(ctx.work, "lifting_load_swings.png")
            render.render_still(scene, scene.fresing, "draft", filepath=path)
            ctx.picture(path, "lifting_load_swings", "The pump skid on the AT-40's hook, leaning just after the slew stops")
    at["NONE"] = look(f)
    _check(0.5 < widest["CALM"] < widest["LIVELY"], f"the swings do not differ: {widest}")
    _check(at["NONE"] == at["LIVELY"], f"the plan's numbers change with the swing: {at['NONE']} / {at['LIVELY']}")
    ctx.metric("load_swings.build", round(seconds["LIVELY"], 2), "s")
    return f"None 0°, Calm {widest['CALM']:.1f}°, Lively {widest['LIVELY']:.1f}°; every number of the plan the same"


@line("lifting.ground", "Lifting sample: the hung load is above the ground", "0.2.354",
      what="The pump skid of test_loads.step on the AT-40 with 4 m legs (task 0490, 0483 B7 row 1): Above the load "
           "puts the hook high enough for the slings, Hang on the hook leaves the skid the clearance above the floor "
           "(it hung 0.3 m in the ground before); a hook too low is refused in words; lowered into the floor it is a "
           "red row; Set down puts it on the floor", order=220)
def lifting_ground(ctx):
    import bpy
    import numpy as np

    from ...blender import build, lifting, lifting_path as LP, lifting_rig, logic
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length = 4.0
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)        # the old point: no room for the slings
    _check(a.ok, f"Hook to here: {a.reason}")
    try:
        lifting_rig.hang(scene, c, ld)
        _check(False, "Hang on the hook hung the skid into the floor without a word")
    except ValueError as exc:
        _check("into" in str(exc), f"the refusal does not say why: {exc}")
    t0 = time.time()
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True), ld)
    _check(a.ok, f"Above the load: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    t_hang = time.time() - t0
    lifting._update()
    g = lifting_rig.ground_gap(scene, ld)
    _check(g is not None and g["gap"] > 0.5 * ld.clearance,
           f"the hung skid is {g['gap'] if g else '?'} m above the floor, not about the clearance {ld.clearance} m")
    hung = g["gap"]
    hook = lifting.hook_world(scene, c)
    lifting.hook_to(scene, c, hook - np.array([0.0, 0.0, hung + 0.5]), ld)
    lifting._update()
    row = LP.ground_row(scene, ld, force=True)
    _check(row is not None and row.status == "red", "the skid lowered into the floor gives no red row")
    lifting_rig.set_down(scene, ld)
    lifting._update()
    g = lifting_rig.ground_gap(scene, ld)
    _check(abs(g["gap"]) <= lifting_rig.GROUND_TOL, f"Set down left the skid {g['gap']:.3f} m off the floor")
    ctx.metric("above the load + hang", round(t_hang * 1000.0), "ms")
    return f"hung {hung:.2f} m above the floor (clearance {ld.clearance:.2f} m), set down on {g['what']}"


@line("lifting.own_gear", "Make lifting gear: an H-frame read from its STEP file, Use once, saved and opened again",
      "0.2.466",
      what="Task 0606, the window's steps without the window: the invented H-frame (test_gear_hframe.step) read with "
           "door 1 (nothing enters the project), 1 top and 4 bottom points proposed, a click on a hook unticks it and "
           "the window's own Ctrl+Z ticks it again, the WLL typed, Use once keeps ONE row and a mesh (no object), Save "
           "to my library writes the item, its model (.glb), its picture and the STEP into a test folder, Edit… opens "
           "it again with its points and WLL; the window's size for 1920 x 1080 at 100 % and 125 %", order=230)
def lifting_own_gear(ctx):
    from ...blender import own_gear as OG
    from ...blender import own_gear_view as OV
    scene = ctx.fresh(LOADS)
    before = len(scene.objects)
    t0 = time.time()
    name = OG.set_up_example(scene, DATA)
    ctx.metric("read + points + Use once", time.time() - t0, "s")
    ctx.metric("points found", (OG.S["find_s"] or 0.0) * 1000.0, "ms")
    s = OG.example_summary(scene, name)
    _check(s["top"] == 1 and s["bottom"] == 4, f"{s['top']} top and {s['bottom']} bottom points: 1 and 4 expected")
    _check(s["rows"] == 1 and s["triangles"] > 0, f"Use once kept {s['rows']} rows")
    _check(len(scene.objects) == before, "Use once added objects to the project (it keeps a mesh only)")
    hooks = [r for r in OG.hole_rays() if r[2] > 100.0]
    _check(bool(hooks), "no hook of the H-frame can be clicked")
    o, d = hooks[0][0], hooks[0][1]
    words = OG.click_ray(o + d, -d)
    _check("not ticked" in words, f"a click on a hook: '{words}'")
    _check(OG.undo() and len(OG.S["item"].ticked("bottom")) == 4, "the window's Ctrl+Z did not tick the hook again")
    lib = os.path.join(ctx.work, "own gear é")
    os.makedirs(lib, exist_ok=True)
    OG.save_library(lib)
    path = OG.library_target(lib)
    stem = os.path.splitext(path)[0]
    for ext in (".json", ".glb", ".png", ".step"):
        _check(os.path.isfile(stem + ext), f"Save to my library wrote no {ext}")
    err = OG.edit_library(path)
    _check(not err, f"Edit…: {err}")
    it = OG.S["item"]
    _check(len(it.ticked("top")) == 1 and len(it.position_points()) == 4 and it.lowest_wll() == OG.EXAMPLE_WLL,
           "Edit… did not bring back its points and WLL")
    _check(len(OG.S["axes"] or []) > 0, "Edit…: the holes of the model are gone")
    ctx.picture(stem + ".png", "own_gear", "Make lifting gear: the H-frame's picture", model_check=False)
    for scale in (1.0, 1.25):
        w, h = OV.fit_size(OV.SIZE, scale, (1920, 1040))
        _check(w * scale <= 1920 and h * scale + 40 <= 1080, f"at {scale:.0%} the window is {w * scale:.0f} x "
                                                            f"{h * scale:.0f} px: it does not fit 1920 x 1080")
    return f"{name}: 1 top · 4 bottom, WLL {OG.EXAMPLE_WLL:g} t; saved and opened again"


@line("lifting.heave_unit", "Lifting gear: a passive heave unit under the hook, the box hung on the crane", "0.2.675",
      what="The AT-40 on the yard of test_loads.step; a 5 t box on a set with the sample heave unit HU-10 (the card "
           "'4 legs'), hung on the hook: the unit drawn, its mass with the gear, the plan's row 'Heave unit' saying "
           "not checked", order=241)
def lifting_heave_unit(ctx):
    import bpy

    from ...blender import gear_window, lifting, lifting_rig
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0))
    ld = gear_window.set_up_heave(scene, (6.0, -2.0, 0.0))
    p = lifting.above_load(scene, ld)
    p[2] += 9.0 - ld.clearance
    a = lifting.hook_to(scene, c, p, ld)
    _check(a.ok, f"Hook to here above the box: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    r = lifting_rig.result(ld)
    row = next((x for x in r["checks"] if x.get("check") == "Heave unit"), None)
    _check(row is not None and row["status"] == "not_checked", "the plan's row 'Heave unit' does not say not checked")
    drawn = [o.obj for o in ld.rig_objects if o.obj is not None]
    _check(any("Heave" in o.name for o in drawn), "the heave unit is not drawn")
    mass = lifting_rig.rigging_mass(ld)
    _check(mass > 900.0, f"the gear weighs {mass:.0f} kg: the unit alone is 900 kg")
    ctx.metric("gear mass", mass, "kg")


@line("lifting.gear_window", "Lifting gear window: a set made from a card, two eyes picked, Put on the load", "0.2.419",
      what="The IBC of test_loads.step (1.1 t) as a load; the window's steps without the window (task 0546): the card "
           "'Hoist + 2 legs', a swivel snapped in under the hoist, two opposite lifting eyes picked from their holes, "
           "Put on the load – the gear drawn on the IBC, level, nothing red; then a drop on a set of 41 nodes timed "
           "(the snap and the canvas made again)", order=240)
def lifting_gear_window(ctx):
    from ...blender import build, gear_nodes, gear_window, logic
    from ...core import lifting_set as LS
    scene = ctx.fresh(LOADS)
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "IBC ON PALLET.ASM")
    t0 = time.time()
    ld = gear_window.set_up_example(scene, part)
    t_all = time.time() - t0
    put = gear_window._put(ld)
    bad = [w for w, st in gear_window.put_words(ld) if st == "bad"]
    _check(not bad, f"Put on the load: {bad}")
    drawn = [r.obj for r in ld.rig_objects if r.obj is not None]
    _check(len(drawn) >= 5, f"{len(drawn)} pieces of gear drawn on the IBC (2 shackles, 2 legs, the master link)")
    _check(abs(put.get("tilt", 99.0)) < 3.0, f"the IBC tilts {put.get('tilt')}° on the set")
    # task 0833a: another contingency – the window works the set out again and says what the sheet's gear list says
    from ...blender import gear_rating, lifting_plan
    was, before = ld.contingency, gear_nodes.STATE["summary"]
    ld.contingency = was + 0.25
    gear_rating._TIMER["at"] = 0.0
    gear_rating.settle()
    now, sheet = gear_nodes.STATE["summary"], lifting_plan.gear_of(ld).summary
    _check(now != before and f"× {was + 0.25:g})" in now, f"a contingency of {was + 0.25:g} is not in: {now}")
    _check(now == sheet, f"the window says '{now}', the sheet's gear list '{sheet}'")
    ld.contingency = was
    gear_rating.settle()
    # a drop on a set of 41 nodes: a hook, a quad set, three branches of a shackle + quad set + legs, one leg
    G = LS.Graph()
    hook = G.add("crane_hook", wll=50.0)
    q0 = G.add("quad_set", ref="builtin:QS8-10")
    G.link(hook, q0)

    def leg(parent, port):
        c = G.add("chain", grade=8, diameter=10, length=2.5, shorten_links=0)
        G.link(parent, c, port)
        sh = G.add("shackle", wll=4.75, style="bow", pin="safety", mass=1.0)
        G.link(c, sh)
        G.link(sh, G.add("lift_point"))

    for port, legs in ((0, 4), (1, 4), (2, 2)):
        sh = G.add("shackle", wll=8.5, style="bow", pin="safety", mass=3.0)
        G.link(q0, sh, port)
        q = G.add("quad_set", ref="builtin:QS8-10")
        G.link(sh, q)
        for o in range(legs):
            leg(q, o)
    leg(q0, 3)
    gear_nodes.set_graph(ld, G, "test")
    n = len(gear_nodes.graph(ld).nodes)
    under = next(x["id"] for x in gear_nodes.graph(ld).nodes if x["kind"] == "crane_hook")
    ms = []
    for _k in range(3):
        gear_nodes.select_node(under)
        t1 = time.perf_counter()
        got = gear_nodes.add("swivel", under=under)
        ms.append((time.perf_counter() - t1) * 1000.0)
        _check(got.ok, f"the drop on {n} nodes: {got.message}")
        gear_nodes.set_graph(ld, G, "test")
    ctx.metric("put on the load (card to drawn)", round(t_all, 2), "s")
    ctx.metric(f"a drop at {n} nodes", round(min(ms), 1), "ms")
    return f"IBC on 'Hoist + 2 legs' + swivel: {len(drawn)} pieces drawn, tilt {put.get('tilt', 0):.1f}°, rating " \
           f"{(put.get('rating') or 0) / 1000.0:.2f} t; a drop at {n} nodes {min(ms):.0f} ms"


@line("lifting.wrap", "Slings round a part: two chokes clicked on a pipe, Put on the load, hung on the hook", "0.2.500",
      what="Task 0604f: the invented pipe of test_wrap.step (Ø610 × 6 m, 1.15 t) as a load; the Lifting gear window's "
           "steps without the window – the card '2 slings round a part' with 5 m slings, each sling's spot clicked on "
           "the pipe from above (a ray, as the window's click), Put on the load – then hung on the AT-40's hook: two "
           "chokes of about 120°, each 2 t sling rated 1.60 t in its choke, the pipe level, the C4 row not red, Rigging's "
           "row per sling; a small picture of the pipe on its slings (processor, draft)", order=245)
def lifting_wrap(ctx):
    import bpy

    from ...blender import cameras, lifting, lifting_rig
    from ...blender.tour_sets import lifting_wrap as TW
    from ..checks import _cpu_still, _small_output
    scene = ctx.fresh(os.path.join(DATA, "test_wrap.step"))
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", TW.WRAP_CRANE), (*TW.WRAP_CRANE_AT, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    lifting._update()
    t0 = time.time()
    ld, put = TW.set_up_example(scene, c, hang=False)
    t_put = time.time() - t0
    _check(not put.blocked, "Put on the load was stopped by a red check")
    _check(len(put.objects) == 2, f"{len(put.objects)} slings drawn by Put on the load: 2 expected")
    _check(put.rating.rating > 0, "Put on the load gave no rating")
    t1 = time.time()
    p = lifting.above_load(scene, ld, rigging=True, crane=c)
    _check(p is not None, "the AT-40 does not reach above the pipe")
    a = lifting.hook_to(scene, c, p, ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    lifting._update()
    t_hang = time.time() - t1
    msg = TW._check_lifting_wrap(scene)
    _small_output(scene.fresing)
    cam = cameras.add_camera(scene, "ISO_LEFT", 35.0, "PC check wrap", points=TW._wrap_points(scene))
    scene.camera = cam
    _cpu_still(ctx, scene, "lifting_wrap", "A pipe on two slings round it, on the AT-40's hook (processor, draft)")
    ctx.metric("card to Put on (2 clicks)", round(t_put, 2), "s")
    ctx.metric("hook + hang with 2 slings", round(t_hang, 2), "s")
    return msg


@line("lifting.wrap_spreader", "Slings round a part from a spreader: a box beam under the SB-10, Put on the load, hung on the hook", "0.2.590",
      what="Task 0655d: the invented box beam of test_wrap.step (0.85 t) as a load; the Lifting gear window's steps without "
           "the window – the card 'Beam + 2 slings round a part' (the built-in spreader beam SB-10, two web slings 1 t x "
           "2 m choked with pads), each sling's spot clicked on the beam from above, Put on the load (two slings, the "
           "spreader, its two top legs and the link drawn) – then hung on the AT-40's hook: the beam level under the "
           "spreader, no C4 row red, Rigging's row per sling; a small picture of it (processor, draft)", order=247)
def lifting_wrap_spreader(ctx):
    import bpy

    from ...blender import cameras, lifting, lifting_rig
    from ...blender.tour_sets import lifting_wrap as TW
    from ...blender.tour_sets import lifting_wrap_spreader as TS
    from ..checks import _cpu_still, _small_output
    scene = ctx.fresh(os.path.join(DATA, "test_wrap.step"))
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", TW.WRAP_CRANE), (*TW.WRAP_CRANE_AT, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    lifting._update()
    t0 = time.time()
    ld, put = TS.set_up_example(scene, c, hang=False)
    t_put = time.time() - t0
    _check(not put.blocked, "Put on the load was stopped by a red check")
    _check(len(put.objects) == 2, f"{len(put.objects)} slings drawn by Put on the load: 2 expected")
    _check(len(put.spreader) >= 3, f"{len(put.spreader)} spreader pieces drawn by Put on the load: 3 or more expected")
    _check(put.rating.rating > 0, "Put on the load gave no rating")
    t1 = time.time()
    p = lifting.above_load(scene, ld, rigging=True, crane=c)
    _check(p is not None, "the AT-40 does not reach above the beam")
    a = lifting.hook_to(scene, c, p, ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    lifting._update()
    t_hang = time.time() - t1
    msg = TS._check_lifting_wrap_spreader(scene)
    _small_output(scene.fresing)
    cam = cameras.add_camera(scene, "ISO_LEFT", 35.0, "PC check wrap spreader", points=TS._points(scene))
    scene.camera = cam
    _cpu_still(ctx, scene, "lifting_wrap_spreader", "A box beam on two slings under the SB-10, on the AT-40's hook (processor, draft)")
    ctx.metric("card to Put on (2 clicks, spreader)", round(t_put, 2), "s")
    ctx.metric("hook + hang under the spreader", round(t_hang, 2), "s")
    return msg


@line("lifting.wrap_across", "One sling across two padeyes: a basket under a box beam, one end up to each padeye of the SB-10", "0.2.620",
      what="Task 0655e: the invented box beam of test_wrap.step (0.85 t) as a load; the Lifting gear window's steps without "
           "the window – the card 'Beam + 2 slings round a part', sling B taken off, sling A made 6 m long and set to Hitch > "
           "2 padeyes, its spot clicked on the beam's middle, Put on the load – then hung on the AT-40's hook: the beam "
           "level (< 0.5°), the sling's two legs within 2 % of each other, no C4 row red; a small picture of it "
           "(processor, draft)", order=248)
def lifting_wrap_across(ctx):
    import bpy

    from ...blender import cameras, lifting
    from ...blender.tour_sets import lifting_wrap as TW
    from ...blender.tour_sets import lifting_wrap_across as TA
    from ...blender.tour_sets import lifting_wrap_spreader as TS
    from ..checks import _cpu_still, _small_output
    scene = ctx.fresh(os.path.join(DATA, "test_wrap.step"))
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", TW.WRAP_CRANE), (*TW.WRAP_CRANE_AT, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    lifting._update()
    t0 = time.time()
    _ld, put = TA.set_up_example(scene, c)
    t_all = time.time() - t0
    _check(put.rating.rating > 0, "Put on the load gave no rating")
    msg = TA._check_lifting_wrap_across(scene)
    _small_output(scene.fresing)
    cam = cameras.add_camera(scene, "ISO_LEFT", 35.0, "PC check wrap across", points=TS._points(scene))
    scene.camera = cam
    _cpu_still(ctx, scene, "lifting_wrap_across",
               "A box beam in one sling across the SB-10's two padeyes, on the AT-40's hook (processor, draft)")
    ctx.metric("card to hung on the hook (1 click, across)", round(t_all, 2), "s")
    return msg


@line("lifting.mixed", "Lift points and slings round a part in one set: a chain on a padeye, a sling round the pipe, to one hook and under the SB-10", "0.2.700",
      what="Task 0656b: the invented pipe spool of test_mixed.step (1 t) as a load; the Lifting gear window's steps without "
           "the window – the card 'Padeye + sling round a part', the padeye's hole clicked through its middle, the sling's "
           "spot on the pipe clicked from above, Put on the load, hung on the AT-40's hook; then, on a fresh project, the "
           "same under the built-in spreader beam SB-10 (the card 'Beam + 2 slings round a part' with sling B taken off "
           "and a chain added): the spool level (< 1°), the padeye's leg and the sling in the hang, no red check; a small "
           "picture of the first (processor, draft)", order=249)
def lifting_mixed(ctx):
    import bpy

    from ...blender import cameras, lifting
    from ...blender.tour_sets import lifting_mixed as TM
    from ..checks import _cpu_still, _small_output

    def hung(beam: bool):
        scene = ctx.fresh(os.path.join(DATA, "test_mixed.step"))
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", TM.WRAP_CRANE), (*TM.WRAP_CRANE_AT, 0.0), math.pi)
        lifting.apply_pose(scene, c, "Set up")
        lifting._update()
        t0 = time.time()
        _ld, put = TM.set_up_example(scene, c, beam=beam)
        t_all = time.time() - t0
        _check(not put.blocked, "Put on the load was stopped by a red check")
        _check(put.rating.rating > 0, "Put on the load gave no rating")
        _check(put.rating.rating >= TM.MIX_MASS * 1000.0 - 1e-6,
               f"the set is rated for {put.rating.rating:.0f} kg, the spool weighs {TM.MIX_MASS * 1000.0:.0f} kg")
        return scene, TM._check_hung(scene, beam), t_all

    scene, msg, t_hook = hung(False)
    _small_output(scene.fresing)
    scene.camera = cameras.add_camera(scene, "ISO_LEFT", 35.0, "PC check mixed", points=TM._points(scene))
    _cpu_still(ctx, scene, "lifting_mixed", "A spool on a chain at its padeye and a sling round its pipe, on the AT-40's hook (processor, draft)")
    _scene, _msg, t_beam = hung(True)
    ctx.metric("card to hung on one hook (2 clicks)", round(t_hook, 2), "s")
    ctx.metric("card to hung under the beam", round(t_beam, 2), "s")
    return msg


@line("lifting.gear_fold", "Lifting gear canvas: alike legs folded \"× 4\", an edit on all four, unfold", "0.2.450",
      what="The pump skid of test_loads.step as a load on the card '4 legs' (task 0548): the canvas draws one leg with "
           "\"× 4\", a swivel added to the drawn leg's shackle goes to all four legs in one change, the badge unfolds "
           "the four, Fold alike folds them again; the set's text never holds the fold; the 190-node set folded "
           "(columns and the canvas made again, timed)", order=250)
def lifting_gear_fold(ctx):
    import bpy
    from ...blender import build, gear_nodes as GN, gear_window, lifting, logic
    from ...core import gear_layout as GL
    scene = ctx.fresh(LOADS)
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    gear_window.set_load(ld)
    GN.STATE["fold_on"] = True
    GN.STATE["open"].clear()
    _check(bpy.ops.fresing.gear_card(card="4 legs") == {"FINISHED"}, "the card '4 legs' did not start the set")
    ld = gear_window.the_load(scene)
    t = GN.canvas_tree(make=False)
    g = GN.graph(ld)
    qs = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    legs = GL.kids(g, qs)
    text = ld[GN.KEY]
    _check(len(t.nodes) == 5 and GN.folding(g).badge == {legs[0]: 4},
           f"{len(t.nodes)} nodes drawn for the 4-leg set: one leg with \"× 4\" (5 nodes) expected")
    sh = GL.kids(g, legs[0])[0]
    got = GN.add("swivel", under=sh)
    g2 = GN.graph(ld)
    n_sw = sum(1 for n in g2.nodes if n["kind"] == "swivel")
    _check(got.ok and n_sw == 4, f"a swivel on the folded leg: {n_sw} swivels ({got.message}) – 4 expected")
    _check(len(t.nodes) == 6, f"{len(t.nodes)} nodes drawn after the edit: still folded (6) expected")
    GN.set_graph(ld, GL.LS.Graph.from_json(text), "test")
    _check(GN.unfold(legs[0]) and len(t.nodes) == 14, f"{len(t.nodes)} nodes after unfold: 14 expected")
    _check(GN.fold_all() and len(t.nodes) == 5, f"{len(t.nodes)} nodes after Fold alike: 5 expected")
    _check(ld[GN.KEY] == text, "the fold changed the set's text")
    # the 190-node set: folded columns and the time to make the canvas again
    big = GL.LS.Graph()
    hook = big.add("crane_hook", wll=50.0)
    q0 = big.add("quad_set", ref="builtin:QS8-10")
    big.link(hook, q0)

    def branch(parent, port, depth):
        s_ = big.add("shackle", wll=8.5, style="bow", pin="safety", mass=3.0)
        big.link(parent, s_, port)
        q = big.add("quad_set", ref="builtin:QS8-10")
        big.link(s_, q)
        for o in range(4):
            if depth and o < 3:
                branch(q, o, depth - 1)
            else:
                c = big.add("chain", grade=8, diameter=10, length=2.5, shorten_links=0)
                big.link(q, c, o)
                k = big.add("shackle", wll=4.75, style="bow", pin="safety", mass=1.0)
                big.link(c, k)
                big.link(k, big.add("lift_point", name=GL.next_letter(big)))

    for o in range(4):
        branch(q0, o, 1)
    t0 = time.perf_counter()
    GN.set_graph(ld, big, "test")
    ms = (time.perf_counter() - t0) * 1000.0
    gb = GN.graph(ld)
    cols = int(GL.size(gb, GN.folding(gb).hide)[0])
    full = int(GL.size(gb)[0])
    _check(cols < full and len(t.nodes) < len(gb.nodes) / 5,
           f"the {len(gb.nodes)}-node set folded to {cols} columns ({full} unfolded), {len(t.nodes)} nodes drawn")
    ctx.metric(f"the {len(gb.nodes)}-node set folded and drawn", round(ms, 1), "ms")
    return (f"4 legs: 5 nodes drawn with × 4, a swivel on all 4 legs, unfold 14 / fold 5; {len(gb.nodes)} nodes: "
            f"{full} → {cols} columns, {len(t.nodes)} drawn, {ms:.0f} ms")


@line("lifting.multi_slider", "Multi-crane lift: one slider moves two cranes and the load", "0.2.467",
      what="Two AT-100s from the library and a 12 t beam 9 m long on two lift points (task 0610): the lift proposed "
           "(lift 1.5 m, travel 3 m, set down); its ONE slider in the Lead motions menu at 50 % puts both cranes where "
           "the plan has them and the beam where the cranes hang it (by drivers, no Python per frame); each crane's "
           "share bar within 1 % of the hang's; Delete puts the beam back", order=255)
def lifting_multi_slider(ctx):
    import numpy as np

    from ...blender import lead_motions, lifting, lifting_multi, ui_lifting_multi
    scene, ld, it, t_propose = _tandem_beam(ctx)
    master = lead_motions.find(scene, it.master)
    _check(master is not None and master.in_menu, "the lift has no slider in the Lead motions menu")
    lift = lifting_multi.core_lift(scene, it)
    t1 = time.time()
    master.position = 50.0
    t_step = time.time() - t1
    lifting._update()
    want = lift.joint_values(50.0)
    for k, vals in want.items():
        have = lifting.values(scene, next(c for c in lifting.plan(scene).cranes if c.name == k))
        for j, v in vals.items():
            _check(abs(have.get(j, v) - v) < 1e-2, f"{k}'s {j} is {have.get(j)} on the slider, the plan has {v:.3f}")
    m = lift.moment(50.0)
    off = float(np.linalg.norm(lifting_multi.load_matrix(scene, it)[:3, 3] - m.poses[0][:3, 3]))
    _check(off < 0.001, f"the beam is {off * 1000:.1f} mm from where the cranes hang it")
    moved = float(np.linalg.norm(lifting_multi.load_matrix(scene, it)[:3, 3]))
    _check(moved > 0.5, "the beam did not move with the slider")
    total = sum(m.share.values())
    for k, t, share, _use, _deg, _st in ui_lifting_multi.rows(scene, it, 50.0):
        _check(abs(share - m.share[k] / total) < 0.01,
               f"{k}'s share bar shows {share * 100:.1f} %, the hang {m.share[k] / total * 100:.1f} %")
    lifting_multi.remove(scene, it)
    lifting._update()
    back = float(np.linalg.norm(np.array(ld.box.matrix_world)[:3, 3]))
    _check(back < 1e-4 and not [x for x in scene.fresing.lead_motions if x.made_by],
           "Delete left the lift's motions behind or did not put the beam back")
    ctx.metric("propose a 2-crane lift", round(t_propose, 1), "s")
    ctx.metric("slider step", round(t_step * 1000.0, 1), "ms")
    shares = ", ".join(f"{k} {v / 1000:.1f} t" for k, v in m.share.items())
    return f"at 50 %: {shares}; the beam {off * 1000:.2f} mm from its hang, {moved:.2f} m from where it stood"


@line("lifting.multi_sheet", "Multi-crane lift: one plan sheet per crane, the combined sheet, the drawings per event",
      "0.2.502", what="0610's lift (two AT-100s, a 12 t beam) proposed: Plan sheet (PDF) on its load writes one PDF per "
           "crane ('Crane k of n', the tandem limit 'entered by', the worst-moments table) and the combined PDF (every "
           "share on one chart, the events, 'Lift directed by', then one drawing page per event); Drawings (DXF) one "
           "plan and one side view per event that read back with both cranes and the load; nothing in the project "
           "changes", order=256)
def lifting_multi_sheet(ctx):
    import re
    import zlib

    from ...blender import lifting_multi, lifting_plan as PL
    from ...core import lifting_multi as MM
    from ...core import lifting_multi_sheet as S
    scene, ld, it, _t = _tandem_beam(ctx)
    lifting_multi.check(scene, it)
    from ...blender import lifting
    lifting.plan(scene).load_index = list(lifting.plan(scene).loads).index(ld)
    before = (lifting_multi._fingerprint(scene, it), [(e.event, e.name) for e in it.events])
    out = os.path.join(ctx.work, "multi sheets")
    os.makedirs(out, exist_ok=True)
    got = PL.write_pdf(scene, os.path.join(out, "plan.pdf"))
    ctx.metric("multi-crane sheets (PDF)", round(got["seconds"] * 1000.0), "ms")
    _check(set(got["per_file"]) == {"West", "East", "combined"}, f"files written: {sorted(got['per_file'])}")
    _check(got["events"] >= 1, "no event drawn")
    _check(got["per_file"]["combined"] == 1 + got["events"],
           f"the combined sheet has {got['per_file']['combined']} pages for {got['events']} events")

    def words(path):
        data = open(path, "rb").read()
        _check(data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF"), f"{path} is not a PDF")
        return "".join(zlib.decompress(m.group(1)).decode("cp1252", "replace")
                       for m in re.finditer(rb"stream\n(.*?)\nendstream", data, re.S) if m.group(1)[:1] == b"x")
    w = words(got["paths"]["West"])
    _check("Crane 1 of 2" in w and "entered by PC check" in w, "the West sheet lacks 'Crane 1 of 2' or who entered "
           "the tandem limit")
    _check(S.CANNOT_SIGN.split(":")[0] not in w, "the West sheet says it cannot be signed though a limit is entered")
    c = words(got["paths"]["combined"])
    _check(MM.SHEET_DIRECTOR_LINE.replace("_", "") in c, "the combined sheet lacks 'Lift directed by'")
    dx = PL.write_dxf(scene, folder=os.path.join(out, "dxf"))
    _check(len(dx["files"]) == 2 * dx["events"], f"{len(dx['files'])} DXF files for {dx['events']} events")
    for f in dx["files"]:
        t = open(f, encoding="ascii").read()
        _check("LOAD" in t and "CRANE" in t and "West" in t and "East" in t and t.rstrip().endswith("EOF"),
               f"{os.path.basename(f)} does not read back with both cranes and the load")
    after = (lifting_multi._fingerprint(scene, it), [(e.event, e.name) for e in it.events])
    _check(after == before, "writing the sheets changed the project")
    return (f"{sum(got['per_file'].values())} pages in 3 PDFs, {len(dx['files'])} DXF files, "
            f"{got['seconds']:.1f} s")


@line("lifting.multi_window", "Multi-crane lift window: the lift made, a recipe, Propose, Check, the strip", "0.2.591",
      what="Task 0611, the window's steps without the window: two AT-100s and a 12 t beam, a lift made as New does "
           "(each lift point on its nearest crane), the tandem recipe (lift 1.5 m, travel 3 m, set down 0.5 m) into the "
           "lift's draft, Propose and Check; the strip's curves (played and planned) add up to the beam off the ground, "
           "Now on the strip moves the beam, a phase dragged on the strip says 'touched by hand'; a fourth crane is "
           "refused in words; the window's size for 1920 x 1080 at 100 % and 125 %; the strip drawn as a picture",
      order=257)
def lifting_multi_window(ctx):
    import bpy
    import numpy as np

    from ...blender import lifting, lifting_multi as ML, lifting_multi_table as T, workspaces
    from ...blender import multi_strip as MS, multi_window as MW, own_gear_view as OV
    from ...blender.tour_sets import multi_window as TS
    from ...core import lead_strip as S
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    t0 = time.time()
    ld, it, _pr = TS.set_up(scene, "PC check")
    t_set = time.time() - t0
    if not T.ready(it):
        T.schedule(scene, it, now=True)
    xs, per = T.curves(it)
    ev = MW.events_of(it)
    _check(ev and ev[0][2] == "off", f"Check found no lift-off: {ev}")
    off = xs > ev[0][0] + 2.0
    total = sum(v[:, 0] for v in per.values())
    W_kg = float(np.median(total[off]))
    _check(np.all(np.abs(total[off] - W_kg) < 0.02 * W_kg), "the cranes' shares on the strip do not add up")
    MW.set_now(scene, it, 60.0)
    lifting._update()
    moved = float(np.linalg.norm(ML.load_matrix(scene, it)[:3, 3]))
    _check(moved > 1.0, "Now on the strip did not move the beam")
    # the strip's layout and a hit, timed (what every mouse move costs)
    m = MW.master(scene, it)
    cranes = [r.crane for r in it.cranes]
    t1 = time.perf_counter()
    for _k in range(20):
        lay = MS.layout(1600, MS.height_for(2), 1.0, cranes, MS.crane_bars(m, cranes), ev)
        MS.hit(lay, lay.x_of(40.0), sum(lay.curve) / 2, ev)
    t_lay = (time.perf_counter() - t1) / 20
    # a phase's end dragged on the strip (0572c's drag): the lift says touched by hand
    p = next(q for q in lay.placed if q.bar.end < 99.0)
    from ...blender import ops_lead_strip
    d = ops_lead_strip.Drag(scene, m, lay, lay.x_of(p.bar.end), S.END, p.bar.index)
    d.move(lay.x_of(p.bar.end) + 15.0, False)
    _check(ML.touched(scene, it), "a phase dragged on the strip: the lift does not say it was touched by hand")
    d.cancel()
    _check(not ML.touched(scene, it), "Esc while dragging did not put the phase back")
    try:
        ML.add(scene, ld, list(lifting.plan(scene).cranes) * 2)
        _check(False, "a fourth crane was taken")
    except ValueError as e:
        _check("4 hooks" in str(e), f"a fourth crane refused with '{e}'")
    for scale in (1.0, 1.25):
        w, h = OV.fit_size(MW.SIZE, scale, (1920, 1040))
        _check(w * scale <= 1920 and h * scale + 40 <= 1080, f"at {scale:.0%} the window is {w * scale:.0f} x "
                                                            f"{h * scale:.0f} px: it does not fit 1920 x 1080")
    px = MS.picture(scene, it, 900)[::-1, :, :3]            # rows top down, RGB (as read_pixels gives them)
    ctx.picture_pixels(px, "multi_window", "Multi-crane lift window: the strip (shares, lift-off, Now)",
                       model_check=False)
    ctx.metric("lift made + recipe + Propose + Check", round(t_set, 1), "s")
    ctx.metric("strip layout + hit", round(t_lay * 1000.0, 2), "ms")
    shares = ", ".join(f"{c} {per[c][off][0, 0] / 1000:.1f} t" for c in per)
    return f"{len(ev)} events, lift-off at {ev[0][0]:.0f} %; off the ground {shares}; strip {t_lay * 1000:.2f} ms"


@line("lifting.reeve", "Lifting plan: the AT-100's rope reeved in 14 falls", "0.2.192",
      what="The AT-100 placed: its hoist rope runs from the drum over 7 head and 7 block sheaves in 14 falls; the hook "
           "1 m up winds 14 m of rope (the drawn rope's length and the drum's turn); the line pull (C10) is shown", order=260)
def lifting_reeve(ctx):
    import bpy

    from ...blender import lifting, lifting_rope
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-100"), (1.0, 12.0, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Working")
    msg = lifting_rope.check(scene, c, 1.0)
    rig = lifting.rig_of(c)
    hoist = rig.role["hoist"]
    v = lifting.values(scene, c)[hoist]
    t0 = time.time()
    for k in range(10):
        lifting.set_values(scene, c, {hoist: v + 200.0 * (k + 1)})
    t_move = (time.time() - t0) / 10
    lifting.set_values(scene, c, {hoist: v})
    ro = lifting.readout(scene, c)
    lp = lifting.line_pull(scene, c, ro.gross if not isinstance(ro, str) else 0.0)
    ctx.metric("hook move, AT-100 reeved", round(t_move * 1000.0, 1), "ms")
    return msg + f"; {lp.message}"


@line("lifting.two_hooks", "Lifting plan: a loader crane's two hooks, two ropes on the CC-1600", "0.2.663",
      what="The KB-50 with boxes of 2 t and 5 t: the light one is given the rope's hook, the heavy one the hook fixed to the "
           "boom's end, the rope hidden, its load following the boom; a lift path with the boom alone; then the CC-1600, whose "
           "block hangs on two ropes in 52 falls: both drawn, 1 m of hook winds 26 m on each winch", order=265)
def lifting_two_hooks(ctx):
    import bpy

    from ...blender import lifting, lifting_path as LP, lifting_rig, lifting_rope
    from ...blender.tour_sets import lifting_two_hooks as TS
    scene = ctx.fresh(LOADS)
    c = TS.place(scene)
    was = TS.set_up_example(scene, c)
    _check("rope" in was[TS.LIGHT] and "Fixed" in was[TS.HEAVY], f"the hooks given: {was}")
    msg = TS.summary(scene)
    ld = lifting.active_load(scene)
    lifting_rig.check_hang(scene, c, ld)
    h = lifting.hook_world(scene, c)
    pr = LP.propose(scene, point=(h[0] + 3.0, h[1] - 0.5, 0.0))
    _check(pr.ok and len(pr.steps) > 3, f"the lift path with the fixed hook: {pr.reason}")
    big = lifting.place(bpy.context, os.path.join(DATA, "lifting", "CC-1600"), (60.0, 0.0, 0.0), 0.0)
    t0 = time.time()
    two = lifting_rope.check(scene, big, 1.0)
    ctx.metric("hook 1 m up and back, CC-1600 on two ropes", round((time.time() - t0) * 1000.0, 1), "ms")
    _check(len(lifting_rope.rope_objects(big)) == 2, "the CC-1600's block does not hang on two ropes")
    return f"{msg}; {two}"


@line("lifting.deck_cranes", "Lifting plan: two cranes on a ship's deck", "0.2.685",
      what="An A-frame over the stern and a knuckle-boom crane at the side of the app's own vessel: both belong to her, the "
           "A-frame's hook keeps its height while the frame tilts 60° (the winch pays out), Propose from the ship finds the "
           "A-frame as a no-go area and the slew inside it is said, a higher wave height gives a lower capacity; with vessel "
           "motion on both cranes move with her", order=266)
def lifting_deck_cranes(ctx):
    import numpy as np

    from ...blender import deck_example as DE, lifting, lifting_deck as LDK, vessel_motion as VM, workspaces
    import bpy
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    t0 = time.time()
    a, p = DE.on_own_vessel(scene)
    ctx.metric("two cranes placed on the vessel", round(time.time() - t0, 1), "s")
    LDK.propose(scene, p)
    msg = DE.summary(scene)
    was = lifting.readout(scene, p, None).capacity
    p.hs = 1.2
    now = lifting.readout(scene, p, None).capacity
    _check(now is not None and now < was, f"the capacity went from {was:g} to {now} kg for waves of 1.2 m")
    VM.settings(scene).enabled = True
    VM.changed(scene)
    deck, got = bpy.data.objects[DE.FLOOR], []
    for f in (1, 40, 80):
        scene.frame_set(f)
        D = np.array(deck.matrix_world)
        got.append((D, np.linalg.inv(D) @ np.array(p.root.matrix_world), np.linalg.inv(D) @ np.array(a.root.matrix_world)))
    _check(max(np.abs(g[0] - got[0][0]).max() for g in got) > 0.005, "the vessel does not move")
    off = max(float(np.abs(g[k] - got[0][k]).max()) for g in got for k in (1, 2))
    _check(off < 5e-4, f"a crane slid {off * 1000:.1f} mm over the moving deck")
    return f"{msg}; {was / 1000:g} t in still water, {now / 1000:g} t at Hs 1.2 m; both move with her"


@line("lifting.winch_sea", "Lifting plan: a crane's winch at sea", "0.2.694",
      what="Three small cranes on the app's own vessel in a rough sea, the same box of 2 t on each and the same lift: with the "
           "winch Off the hook goes up and down with the ship, Passive and Active hold it; a mode whose number is not known is "
           "refused by that number's name; the crane's own drum turns with the rope paid out", order=268)
def lifting_winch_sea(ctx):
    from ...blender import animation, lifting, lifting_rope, winch_sea as LS, winch_sea_example as X, workspaces
    import bpy
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    names = X.set_up(scene)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Winch at sea", "25", 8.0
    X.add_lift(scene, a, names)
    t0 = time.time()
    out = animation.bake(scene, a)
    ctx.metric("Build of 14 s with two winches", round(time.time() - t0, 2), "s")
    said = [w for w in out["warnings"] if "Winch" in w]
    _check(not said, "; ".join(said))
    msg = X.summary(scene, 160, scene.frame_end)
    c = lifting.crane_named(scene, names["ACTIVE"])
    drum = scene.fresing.joints.get(lifting.prefix(c) + lifting_rope.DRUM_JOINT)
    turned = []
    for f in range(200, 260, 10):
        scene.frame_set(f)
        turned.append(drum.motion.rotation_euler.z)
    _check(max(turned) - min(turned) > 0.5, "the winch drum does not turn while the winch works")
    animation.clear_keys(scene)
    c = lifting.crane_named(scene, names["OFF"])
    c.winch.delay_known = False
    why = LS.refusal(scene, c, "ACTIVE")
    _check("reaction time" in why, f"Active without a reaction time: {why or 'not refused'}")
    return msg


@line("lifting.ship_checks", "Lifting plan: a ship crane's checks at sea", "0.2.728",
      what="The same three small cranes in a rough sea, each lift checked along its path: the ship's six rows are there, the hook "
           "with the winch Off moves too much (red), with Active it does not; Crane use on a chart for still water is not green, "
           "a dynamic factor or a hook motion that is not entered is not checked; the time of one full check", order=271)
def lifting_ship_checks(ctx):
    from ...blender import animation, lifting, lifting_path as LP, winch_sea_example as X, workspaces
    import bpy
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    names = X.set_up(scene)
    X.limits(scene)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Checks at sea", "25", 8.0
    X.add_lift(scene, a, names)
    animation.bake(scene, a)
    try:
        msg, took = X.check_summary(scene, a.name)
    except ValueError as exc:
        _check(False, str(exc))
    ctx.metric("One full check, a film of 14 s", round(took, 2), "s")
    c = lifting.crane_named(scene, names["ACTIVE"])
    c.sea_allowed = c.sea_daf = 0.0
    ld = next(x for x in lifting.plan(scene).loads if x.hung_on == c.name)
    by = {r.id: r for r in LP.live_rows(scene, c, ld, force=True)}
    for cid in ("C14", "C15"):
        _check(by[cid].status == "not_checked", f"{by[cid].title} without its number is {by[cid].status}")
    animation.clear_keys(scene)
    return msg


@line("lifting.multi_sea", "Lifting plan: two cranes on one load at sea", "0.2.704",
      what="A beam of 2.4 t on two small cranes in a rough sea, once both on the app's own vessel and once one on her and one on a "
           "quay: in both films each hook stays within 5 mm over the load while it hangs, Check says how the two sides move "
           "against each other, red with the winch Off, and two winch modes that do not go together are refused", order=269)
def lifting_multi_sea(ctx):
    from ...blender import animation, lifting, lifting_multi as ML, lifting_multi_sea as MS, multi_sea_example as X, workspaces
    import bpy
    out = []
    for ashore in (False, True):
        bpy.ops.wm.read_homefile(use_empty=True)
        scene = bpy.context.scene
        workspaces.use_all(scene)
        it = X.set_up(scene, ashore, by="PC check")
        t0 = time.time()
        got = animation.bake(scene, X.film(scene, it, "Two cranes at sea"))
        ctx.metric("Build, ship and quay" if ashore else "Build, one vessel", round(time.time() - t0, 2), "s")
        said = [w for w in got["warnings"] if "sea" in w]
        _check(not said, "; ".join(said))
        out.append(X.summary(scene, it))
        animation.clear_keys(scene)
        names = [r.crane for r in it.cranes]
        if not ashore:
            lifting.crane_named(scene, names[1]).sea_mode = "OFF"
            why = MS.why(scene, lifting.crane_named(scene, names[0]))
            _check(names[1] in why, f"Active beside Off on one vessel: {why or 'not refused'}")
        else:
            from ...blender import winch_sea
            winch_sea.set_mode(scene, lifting.crane_named(scene, names[0]), "OFF")
            red = [p for p in ML.check(scene, it).problems if "against each other" in p]
            _check(len(red) == 1, "a ship's crane and a quay crane without a winch at work are not red at Check")
    return "; ".join(out)


@line("lifting.ship_own_cranes", "Lifting plan: a vessel's own cranes set up", "0.2.685",
      what="The small test workboat's model with an A-frame and a knuckle-boom crane drawn on it: both set up with Set up a "
           "crane's own buttons (Stands on: A vessel; the winch drum; load per tilt; a chart with wave heights), Check, then "
           "This is a crane of this vessel; both read a capacity, and removing one leaves every part of the ship", order=267)
def lifting_ship_own_cranes(ctx):
    from ...blender import deck_example as DE, lifting, lifting_deck as LDK, setup_crane as SC
    scene = ctx.fresh(DE.WORKBOAT)
    lib = os.path.join(ctx.work, "lifting_deck_library")       # the check's own folder, never the user's library
    shutil.rmtree(lib, ignore_errors=True)
    os.makedirs(lib, exist_ok=True)
    t0 = time.time()
    for fn, at in ((DE.set_up_aframe, "A"), (DE.set_up_pedestal, "P")):
        fn(scene, DE.IN_SHIP[at])
        red = [q.text for q in SC.settings(scene).problems if q.severity == "red"]
        _check(not red, "Check: " + "; ".join(red[:2]))
        DE.adopt(scene, lib)
    ctx.metric("both cranes set up", round(time.time() - t0, 1), "s")
    cranes = lifting.plan(scene).cranes
    _check(len(cranes) == 2 and all(c.in_ship for c in cranes), "the plan does not have the vessel's two cranes")
    words = []
    from ...blender import cable_lift
    for c in cranes:
        hook = cable_lift.crane_reference(scene, c)
        _check(cable_lift.crane_at(scene, hook) == c, f"Check which crane owns the hook on '{c.name}'")
        ro = lifting.readout(scene, c, None)
        _check(not isinstance(ro, str) and bool(ro.capacity), f"{c.name}: no capacity at its pose")
        words.append(f"{c.name} {ro.capacity / 1000:g} t")
    out = LDK.propose(scene, cranes[1])
    _check(out["areas"] >= 2, "Propose from the ship did not find the house and the A-frame")
    n = len(list(build_parts(scene)))
    lifting.remove(scene, cranes[0])
    _check(len(list(build_parts(scene))) == n and len(cranes) == 1, "Remove took a part of the ship")
    return "; ".join(words) + f"; {out['areas']} no-go areas; the ship keeps her {n} parts"


def build_parts(scene):
    from ...blender import build
    return build.iter_parts(scene)


@line("lifting.path", "Lifting plan: lift path and the checks along it", "0.2.269",
      what="The pump skid hung on the AT-40 (as lifting.hang), a set-down point 5 m away clicked: the proposed steps "
           "(hoist clear, slew, luff / telescope, lower) land the skid on it; Check along the path finds every "
           "check's worst moment – the same as frame by frame, with far fewer moments worked out; Go there; the "
           "lift data box's numbers", order=270)
def lifting_path(ctx):
    import bpy
    import numpy as np

    from ...blender import build, callouts, lifting, lifting_path as LP, lifting_rig, logic
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length, ld.clearance = 4.0, 3.2
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    L = lifting.plan(scene)
    L.allowable_kpa, L.mat_size = 250.0, (1.2, 1.2)
    hook = lifting.hook_world(scene, c)
    pt = np.array((hook[0] + 3.0, hook[1] - 4.0, 0.0))
    pr = LP.propose(scene, point=tuple(pt))
    _check(pr.ok, f"Propose: {pr.reason}")
    out = LP.check(scene, reference=True)
    every = {r["id"]: r for r in out["every"]["rows"]}
    for r in out["rows"]:
        e = every[r["id"]]
        if r["use"] is not None and e["use"] is not None:
            _check(r["use"] >= e["use"] - 1e-6,
                   f"{r['title']}: the search found {r['use']:.3f}, frame by frame {e['use']:.3f}")
    scene.frame_set(int(out["frames"][1]))
    _check(abs(LP.load_bottom(ld, shown=True) - pt[2]) < 0.02, "the skid does not end on the set-down point")
    c1 = next(r for r in out["rows"] if r["id"] == "C1")
    _check(LP.go_to(scene, "C1") is not None and scene.frame_current == int(c1["t"]), "Go there did not go there")
    L.data_box = True
    rows = callouts.label_text(scene, LP.data_box_label(scene)).split("\n")
    _check(len(rows) == 5 and rows[1].startswith("Load 6.") and "–" not in rows[3], f"the data box reads {rows}")
    ctx.metric("checks along the path", round(out["seconds"] * 1000.0), "ms")
    ctx.metric("frame by frame", round(out["every"]["seconds"] * 1000.0), "ms")
    from ...core import lifting as core
    worst = core.worst_status(r["status"] for r in out["rows"])
    return (f"{len(pr.steps)} steps, {len(out['rows'])} checks, {out['evaluations']} moments against "
            f"{out['every']['evaluations']} frames; worst {worst}")


@line("lifting.standing", "Lifting plan: the lift starts and ends on the ground, Hang it level, Film length", "0.2.709",
      what="The pump skid hung on the AT-40 with one leg 30 cm short: Hang it level finds leg lengths with which it hangs "
           "level; the proposed lift starts and ends with the skid standing and the chains slack, never in the ground "
           "between; Film length 60 s makes the film that long, 5 s gives the shortest and says so; a picture of the "
           "skid standing with slack chains", order=275)
def lifting_standing(ctx):
    import bpy
    import numpy as np
    from ...blender import build, cameras, lifting, lifting_film, lifting_level, logic, render, lifting_path as LP, lifting_rig
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    lifting_rig.find_named(scene, ld)
    ld.leg_length = 4.0
    ld.points[0].length = 3.7
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True, crane=c), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    off = lifting_level.tilt_of(ld)
    _check(off > 2.0, f"with one leg 30 cm short the skid hangs only {off:.1f} degrees off level")
    lifting_level.level(scene, c, ld)
    tilt = lifting_level.tilt_of(ld)
    _check(tilt <= lifting_level.SAID, f"Hang it level left the skid {tilt:.1f} degrees off level")
    scene.fresing.lift_film_s = 60.0
    hook = lifting.hook_world(scene, c)
    pr = LP.propose(scene, point=(hook[0] + 3.0, hook[1] - 4.0, 0.0))
    _check(pr.ok, f"Propose: {pr.reason}")
    anim = LP.path_anim(scene)
    long = lifting_film.numbers(anim)[2]
    _check(abs(long - 60.0) < 0.5, f"Film length 60 s gave {long:.1f} s")
    LP.check(scene)
    worst = 0.0
    for f in np.linspace(scene.frame_start, scene.frame_end, 25):
        scene.frame_set(int(f))
        g = lifting_rig.ground_gap(scene, ld, pose=lifting_rig.rest_matrix(ld))
        if g is not None:
            worst = min(worst, g["gap"])
            if int(f) in (scene.frame_start, scene.frame_end):
                _check(abs(g["gap"]) < 0.01, f"at frame {int(f)} the skid is {g['gap'] * 1000:.0f} mm off the ground")
    _check(worst > -0.02, f"the skid goes {-worst * 1000:.0f} mm into the ground")
    scene.frame_set(scene.frame_start)
    scene.camera = cameras.add_camera(scene, "FRONT", 35.0, "PC check lift from the ground", points=np.vstack(
        [lifting_rig.load_points(ld), np.array([lifting.hook_world(scene, c)])]))
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    path = os.path.join(ctx.work, "lifting_standing.png")
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_standing", "The pump skid stands on the ground at the first frame, its chains hang slack")
    scene.fresing.lift_film_s = 5.0
    words, short = lifting_film.state(scene)
    _check(short and "shortest" in words, f"5 s is too short, but Film length says: {words}")
    return f"{off:.1f} degrees off level, {tilt:.1f} after Hang it level; 60 s asked, {long:.1f} s; {words}"


@line("lifting.zones", "Lifting plan: clearance, reach rings, exclusion zone, ground footprint, plan sheet", "0.2.275",
      what="The pump skid hung on the AT-40 and lifted 5 m away (as lifting.path), a wall put up beside the hook "
           "block: the clearance row names the wall and agrees with the true gap; along the path the row has its "
           "worst moment; the exclusion zone holds the crane's tail swing, its mats and the whole path; the reach "
           "ring is where the chart stops carrying the skid; the four mats carry the crane and the skid; the plan "
           "sheet is written", order=280)
def lifting_zones(ctx):
    import tempfile

    import bpy
    import numpy as np

    from ...blender import build, lifting, lifting_path as LP, lifting_rig, lifting_zones as LZ, logic
    from ...core import lifting as core
    from ...core import lifting_zones as Z
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length, ld.clearance = 4.0, 3.2
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    L = lifting.plan(scene)
    L.allowable_kpa, L.mat_size = 250.0, (1.2, 1.2)
    # a wall 0.8 m beside the hook block
    hb = next(o for o in c.root.children_recursive if o.type == "MESH" and "HOOK BLOCK" in str(o.get("fr_name", "")))
    pts = np.array([hb.matrix_world @ v.co for v in hb.data.vertices])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    me = bpy.data.meshes.new("PC CHECK WALL")
    x0, x1 = hi[0] + 0.8, hi[0] + 1.1
    me.from_pydata([(x, y, z) for x in (x0, x1) for y in (lo[1] - 2, hi[1] + 2) for z in (lo[2] - 1, hi[2] + 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    wall = bpy.data.objects.new("PC CHECK WALL", me)
    scene.collection.objects.link(wall)
    bpy.context.view_layer.update()
    LZ.forget()
    LP.forget()
    t0 = time.perf_counter()
    rows = {r.id: r for r in LP.live_rows(scene, force=True)}
    ctx.metric("clearance at one moment", round((time.perf_counter() - t0) * 1000.0), "ms")
    clr = rows.get("CLR")
    _check(clr is not None and "PC CHECK WALL" in clr.words and clr.status == core.RED,
           f"the clearance row does not name the wall: {clr.words if clr else 'no row'}")
    _check(0.0 < float(clr.value.split()[0]) <= 0.8 + 1e-3, f"the clearance to the wall reads {clr.value}")
    bpy.data.objects.remove(wall)
    LZ.forget()
    LP.forget()
    hook = lifting.hook_world(scene, c)
    pt = np.array((hook[0] + 3.0, hook[1] - 4.0, 0.0))
    _check(LP.propose(scene, point=tuple(pt)).ok, "Propose did not work")
    t0 = time.perf_counter()
    out = LP.check(scene)
    ctx.metric("checks along the path with the clearance", round((time.perf_counter() - t0) * 1000.0), "ms")
    row = next((r for r in out["rows"] if r["id"] == "CLR"), None)
    _check(row is not None and row["status"] != core.NOT_CHECKED and row["t"] is not None,
           "no clearance row along the path")
    v = out.get("view") or {}
    zone = v.get("zone") or []
    _check(len(zone) >= 3 and all(Z.inside(zone, p[:2]) for p in v["path_world"]) and Z.inside(zone, v["slew"]),
           "the exclusion zone does not hold the path and the crane")
    _check(all(Z.inside(zone, q) for d in v["patches"] for q in d["corners"]), "a mat lies outside the zone")
    c5 = next(r for r in out["rows"] if r["id"] == "C5")
    worst = max(v["patches"], key=lambda d: d["force"])
    _check(abs(core.force_t(worst["force"]) - c5["measure"]) < 1e-3, "the heaviest mat is not C5's outrigger")
    full = v["reach"]["full"]
    _check(full is not None and v["rings"], "no reach ring")
    path = LZ.plan_sheet(scene, os.path.join(tempfile.mkdtemp(prefix="fr_pc_sheet_"), "plan.html"))
    _check(os.path.getsize(path) > 3000, "the plan sheet is empty")
    return (f"clearance {row['value']} ({row['status']}); zone {Z.polygon_area(zone):.0f} m²; reach {full:g} m; "
            f"heaviest mat {worst['name']} {core.force_t(worst['force']):.1f} t")


@line("lifting.plan", "Lifting plan: the printed plan (PDF) and the 2D drawings (DXF)", "0.2.309",
      what="The pump skid hung on the AT-40 and lifted 5 m away along the proposed, checked path: the plan sheet is a "
           "PDF with page 1 and one page per step (the pick and the end of each step), the SAMPLE mark on every page "
           "and a title block; the DXF drawings – a plan and a side view per step – read back with the radius of each "
           "step as the crane's own readout gives it; a set from the Lifting gear window is named on the sheet and its "
           "gear (item, WLL, use, count) is listed, never with the library prefix", order=290)
def lifting_plan(ctx):
    import bpy

    from ...blender import build, lifting, lifting_path as LP, lifting_plan as PL, lifting_rig, logic
    from ...core import dxf
    from ...core import lifting_drawing as LD
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length, ld.clearance = 4.0, 3.2
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    L = lifting.plan(scene)
    L.allowable_kpa, L.mat_size = 250.0, (1.2, 1.2)
    hook = lifting.hook_world(scene, c)
    _check(LP.propose(scene, point=(hook[0] + 3.0, hook[1] - 4.0, 0.0)).ok, "Propose did not work")
    LP.check(scene)
    out = os.path.join(ctx.work, "lift plan")
    os.makedirs(out, exist_ok=True)
    got = PL.write_pdf(scene, os.path.join(out, "plan.pdf"))
    ctx.metric("plan sheet (PDF)", round(got["seconds"] * 1000.0), "ms")
    data = open(got["path"], "rb").read()
    _check(data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF"), "the plan sheet is not a PDF")
    _check(got["steps"] >= 4, f"only {got['steps']} steps drawn (the pick + hoist, slew, luff, lower expected)")
    import re
    import zlib
    text = "".join(zlib.decompress(m.group(1)).decode("cp1252", "replace")
                   for m in re.finditer(rb"stream\n(.*?)\nendstream", data, re.S) if m.group(1)[:1] == b"x")
    more = text.count("\\(continued\\)")                # task 0691: page 1's tables may go on to a next page
    _check(got["pages"] == 1 + more + got["steps"], f"{got['pages']} pages for {got['steps']} steps "
                                                    f"(+ {more} follow-on pages)")
    from ...core import lifting as core
    _check(text.count(core.SAMPLE_PAGE_MARK) == got["pages"], "the SAMPLE mark is not on every page")
    _check(text.count("Prepared with") == got["pages"], "a page without its title block")
    _check("Sling legs as hung" in text and "Angle from vertical" in text,     # task 0691
           "the plan sheet has no table of the sling legs' forces and angles")
    # task 0727 (0667 gear #6): a set from the Lifting gear window is named on the sheet and its gear listed
    from ...blender import gear_nodes as GN
    from ...core import lifting_set as LSET
    gset = LSET.template("4 legs")
    gset.extra["name"] = "builtin:CH8-4L-10"
    GN.set_graph(ld, gset, "card")
    try:
        got2 = PL.write_pdf(scene, os.path.join(out, "plan_gear.pdf"))
        data2 = open(got2["path"], "rb").read()
        text2 = "".join(zlib.decompress(m.group(1)).decode("cp1252", "replace")
                        for m in re.finditer(rb"stream\n(.*?)\nendstream", data2, re.S) if m.group(1)[:1] == b"x")
        text2 = text2.replace("\\(", "(").replace("\\)", ")")
        for word in ("Lifting gear", "Chain leg 10 mm", "Bow shackle", "weakest"):
            _check(word in text2, f"the printed gear list has no '{word}'")
        _check("builtin:" not in text2, "the printed gear list shows the library prefix 'builtin:'")
    finally:
        del ld[GN.KEY]
    dx = PL.write_dxf(scene, os.path.join(out, "drawings"))
    ctx.metric("drawings (DXF)", round(dx["seconds"] * 1000.0), "ms")
    _check(len(dx["files"]) == 2 * dx["steps"], f"{len(dx['files'])} DXF files for {dx['steps']} steps")
    at, _keys, _f = LP.reader(scene, c)
    rig = lifting.rig_of(c)
    st, _w = PL.steps(scene)
    worst = 0.0
    for i, s in enumerate(st):
        r, _z = rig.radius_height(at(s.frame))
        side = [f for f in dx["files"] if os.path.basename(f).startswith(f"{i + 1:02d} ") and "side view" in f][0]
        ents = dxf.read(open(side, encoding="ascii").read())
        words = [e[1] for e in ents if e["type"] == "TEXT" and e.get("layer") == "DIMENSIONS"]
        want = dxf.ascii_text("radius " + LD.length_text(r, PL.units(scene)))
        _check(want in words, f"step {i + 1}: the DXF says {words}, the crane's readout '{want}'")
        worst = max(worst, abs(LD.measures(s)["radius"] - r))
    _check(worst < 1e-3, f"a step's radius is {worst * 1000:.1f} mm off the readout")
    return f"{got['pages']} pages, {got['bytes'] // 1024} KB; {len(dx['files'])} DXF files"


@line("lifting.user_tests", "Lifting plan: boom kept, clearance by kind, sign-off, empty chart, crane form", "0.2.369",
      what="Task 0533 (the owner's user tests): the AT-40 lifts the pump skid with its boom kept at a chart length "
           "(Hook to here keeps it); a wall marked as a power line is judged against the power-line distance and a "
           "machine distance changes nothing for it; the plan sheet prints the boom, the three distances and the "
           "three sign-off boxes with their names; the empty chart (CSV) of the AT-40 reads back with its radii; "
           "Make a crane's tail swing and pad size come from its numbers", order=300)
def lifting_user_tests(ctx):
    import re
    import zlib

    import bpy

    from ...blender import build, lifting, lifting_path as LP, lifting_plan as PL, lifting_zones as LZ, logic
    from ...core import lifting as core
    from ...core import lifting_library as LL
    from ...lifting_model import params as P
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    booms = lifting.boom_choices(c)
    _check(len(booms) >= 2, f"the AT-40 offers {len(booms)} boom lengths")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    ld.leg_length, ld.clearance = 4.0, 3.2
    target = lifting.above_load(scene, ld)
    free = lifting.hook_to(scene, c, target, ld)
    _check(free.ok, f"Hook to here: {free.reason}")
    longer = [b for b in booms if b > free.boom + 0.5]
    _check(bool(longer), f"no chart boom longer than {free.boom:.2f} m")
    c.boom_m = longer[0]
    kept = lifting.hook_to(scene, c, target, ld)
    _check(kept.ok and abs(kept.boom - longer[0]) < 0.02, f"the kept boom: {kept.reason or kept.boom}")
    # clearance by kind: a wall beside the hook block marked as a power line
    import numpy as np
    hb = next(o for o in c.root.children_recursive if o.type == "MESH" and "HOOK BLOCK" in str(o.get("fr_name", "")))
    pts = np.array([hb.matrix_world @ v.co for v in hb.data.vertices])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    me = bpy.data.meshes.new("PC CHECK LINE")
    x0, x1 = hi[0] + 2.0, hi[0] + 2.3
    me.from_pydata([(x, y, z) for x in (x0, x1) for y in (lo[1] - 2, hi[1] + 2) for z in (lo[2] - 1, hi[2] + 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    wall = bpy.data.objects.new("PC CHECK LINE", me)
    scene.collection.objects.link(wall)
    wall[LZ.KIND_TAG] = "power"
    L = lifting.plan(scene)
    L.clearance_m, L.clear_machine_m, L.clear_structure_m = 3.05, 1.0, 1.0
    bpy.context.view_layer.update()
    LZ.forget()
    LP.forget()
    clr = {r.id: r for r in LP.live_rows(scene, force=True)}.get("CLR")
    _check(clr is not None and "PC CHECK LINE" in clr.words and "power line" in clr.words and clr.status == core.RED,
           f"2 m from a power line with 3.05 m needed: {clr.words if clr else 'no row'}")
    L.clearance_m = 1.0
    LZ.forget()
    LP.forget()
    clr2 = {r.id: r for r in LP.live_rows(scene, force=True)}.get("CLR")
    _check(clr2 is not None and clr2.status != core.RED,
           f"2 m from a power line with 1 m needed: {clr2.words if clr2 else 'no row'}")
    L.prepared_by, L.prepared_on = "PC check", "2026-12-04"
    L.checked_by, L.approval_by = "Second person", "Third person"
    got = PL.write_pdf(scene, os.path.join(ctx.work, "user tests plan.pdf"))
    data = open(got["path"], "rb").read()
    text = "".join(zlib.decompress(m.group(1)).decode("cp1252", "replace")
                   for m in re.finditer(rb"stream\n(.*?)\nendstream", data, re.S) if m.group(1)[:1] == b"x")
    for w in ("Sign-off", "Prepared by", "PC check", "Second person", "Third person",
              LZ.needed_line(scene, PL.units(scene)), f"boom kept at {longer[0]:g} m"):
        _check(w in text, f"the plan sheet lacks '{w}'")
    item = LL.read_item(os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE))
    path = LL.write_chart_template(os.path.join(ctx.work, "AT-40 chart.csv"), LL.charts_of(item), "AT-40", ";", ",")
    raw = open(path, encoding="utf-8-sig", newline="").read()
    _check(raw.count("\r\n") > 5 and "radius (m);capacity (t)" in raw, "the empty chart is not a CSV for Excel")
    radii = sum(len(ch.radius) for ch in LL.charts_of(item))
    empty_rows = sum(1 for ln in raw.splitlines() if re.match(r"^\d+(,\d+)?;$", ln))
    _check(empty_rows == radii, f"{empty_rows} empty rows for {radii} radii of the chart")
    v = P.of_class("AT-40")
    tail = P.tail_swing("AT", v)
    _check(tail is not None and 2.0 < tail < 8.0, f"tail swing {tail}")
    v["pad"] = 1000.0
    _check(P.validate("AT", v, charts=False) == [], "a 1 m pad is refused")
    return (f"boom kept {kept.boom:.2f} m (shortest {free.boom:.2f} m); clearance {clr.value} from a power line; "
            f"{got['pages']} pages with the sign-off; {empty_rows} empty chart rows; tail swing {tail:.2f} m")


@line("lifting.make", "Lifting plan: make a crane from numbers", "0.2.159",
      what="Make a crane…: the AT-100's numbers with 5 boom sections and a 50 m boom made in the background into a "
           "library folder (model, equipment file with a SAMPLE chart, picture), placed beside the test crane, every "
           "pose where its own kinematics say, Hook to here above the test crane's boom; a refused set of numbers "
           "names its rule", order=310)
def lifting_make(ctx):
    import bpy

    from ...blender import lifting, ops_lifting_make
    from ...core import lifting_library as LL
    from ...lifting_model import params
    scene = ctx.fresh(CRANE_A)
    bad = dict(ops_lifting_make.tour_spec()["values"], Lmax=60000.0)
    _check([p.rule for p in params.validate("AT", bad)] == ["sections_overlap"],
           "5 sections at 60 m were not refused for their overlap")
    lib = os.path.join(ctx.work, "Lifting equipment")
    t0 = time.time()
    job = ops_lifting_make.make_now(ops_lifting_make.tour_spec(), lib, replace=True)
    t_make = time.time() - t0
    it = LL.read_item(job.item_path)
    _check(it.ok and it.sample and it.model and it.picture, "the made crane is not a complete SAMPLE item")
    c = lifting.place(bpy.context, job.item_path, (9.0, 0.0, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    msg = lifting.check_rig(scene)
    from ...blender import build, logic
    roots = [r for r in build.model_roots(scene) if lifting.crane_of_root(scene, r) is None]
    part = next(o for o in logic.descendants(roots[0]) if o.get(build.PROP_NAME) == lifting.EXAMPLE_LOAD)
    ld = lifting.new_load(scene, [part], "Test crane boom")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", lifting.EXAMPLE_MASS, "DRAWING"
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    ctx.metric("make AT-100 5 sections", round(t_make, 1), "s")
    return f"made in {t_make:.1f} s; {msg}; {lifting.check_example(scene)}"




@line("lifting.hooks", "Lifting plan: the cranes' hooks up close", "0.2.628",
      what="Task 0807a: the AT-40 (single hook), the CC-300 (double hook) and the KB-50 (ball with a hook) placed from the "
           "library: each has the hook for its load, a latch per hook, a sheave per loop of rope, a plate with its own "
           "rated load, its seat on the hook point the plan counts with (within 3 mm) and steel all the way under it; the "
           "test load on the AT-40's hook, a picture of it from close by", order=2620)
def lifting_hooks(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import build, cameras, lifting, logic, render
    from ...blender import lifting_rig as RG
    from ...lifting_model import classes as C
    from ...lifting_model import hooks as H
    scene = ctx.fresh(LOADS)
    counts = {}
    for k, name in enumerate(("CC-300", "KB-50", "AT-40")):
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", name), (0.0, 9.0 + 30.0 * (2 - k), 0.0), math.pi)
        lifting.apply_pose(scene, c, "Set up")
        bpy.context.view_layer.update()
        spec = H.spec_of(C.CLASSES[name])
        by = {}
        for o in logic.descendants(c.root):
            if o.type == "MESH":
                by.setdefault(str(o.get(build.PROP_NAME, "")), []).append(o)
        n_latch, n_sheave = len(by.get("HOOK LATCH", ())), len(by.get("BLOCK SHEAVE", ()))
        _check(n_latch == (2 if spec.kind == "double" else 1), f"{name}: {n_latch} latches on a {spec.kind} hook")
        _check(n_sheave == spec.sheaves, f"{name}: {n_sheave} sheaves in the block, {spec.sheaves} needed")
        hook = by["HOOK BLOCK HOOK"][0]
        at, inv = Vector(lifting.hook_world(scene, c)), hook.matrix_world.inverted()
        near = min(float((hook.matrix_world @ hook.closest_point_on_mesh(inv @ (at + Vector((0.0, 0.0, dz))))[1] - at).length)
                   for dz in (0.0, 0.001))
        _check(near < 0.003, f"{name}: the hook's seat is {near * 1000:.1f} mm from the hook point")
        low = min(float((hook.matrix_world @ v.co).z) for v in hook.data.vertices)
        _check(low < at.z - 0.02, f"{name}: no steel under the hook point")
        counts[name] = sum(len(o.data.polygons) for n, obs in by.items() if H.in_block(n) for o in obs)
    root = next(r for r in build.model_roots(scene) if lifting.crane_of_root(scene, r) is None)
    part = next(o for o in logic.descendants(root) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    RG.find_named(scene, ld)
    ld.leg_length = 4.0
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True, crane=c), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    RG.hang(scene, c, ld)
    bpy.context.view_layer.update()
    at = np.asarray(lifting.hook_world(scene, c), float)
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check hook")
    pos, target = Vector(at + [1.2, -1.95, -0.2]), Vector(at + [0.0, 0.0, 0.35])
    M = (target - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    M.translation = pos
    cam.matrix_world = M
    path = os.path.join(ctx.work, "lifting_hooks.png")
    _small_output(scene.fresing, 640, 480)
    scene.fresing.use_gpu = False
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_hooks", "The AT-40's hook block close by: striped yellow cheek plates with '40 t', a forged "
                "steel hook with its latch, the slings of the pump skid in its bowl")
    return "; ".join(f"{n} {k:,} triangles" for n, k in counts.items())


@line("lifting.in_hook", "Lifting plan: slings and links that hang in the hook", "0.2.650",
      what="Task 0813: a 6 t box on four chains on the AT-40 (a master link with two links in the hook) and on two round "
           "slings (their own eyes round the hook), and on four chains on the CC-300 (both horns of its double hook): "
           "every leg from its link or eye to a shackle at the load, nothing cut by the hook's steel; a picture of the "
           "AT-40's hook from close by", order=2625)
def lifting_in_hook(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import cameras, lifting, render, sheet
    from ...blender import lifting_rig as RG
    from ...core import lifting_gear as GR
    scene = ctx.fresh(LOADS)

    def tree(ob):
        from mathutils.bvhtree import BVHTree
        from ...blender import lifting_wrap, logic
        V, T = lifting_wrap.mesh_local(ob)
        lod = ob.data.attributes.get("fr_lod")
        keep = [p.value == 1 for p in lod.data] if lod is not None else [True] * len(T)
        M = logic.world(ob)
        return BVHTree.FromPolygons([M @ Vector(v) for v in V.tolist()], [t for t, k in zip(T.tolist(), keep) if k])

    said, took = [], 0.0
    for name, y, out, material, how in (("CC-300", 100.0, 9.0, "chain", "horns"), ("AT-40", 70.0, 6.0, "round", "eye"),
                                        ("AT-40", 40.0, 6.0, "chain", "quad")):
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", name), (0.0, y, 0.0), 0.0)
        lifting.apply_pose(scene, c, "Set up")
        ld = lifting.new_box(scene, (3.0, 2.0, 1.2), 6.0, location=(out, y, 0.0), name=f"Box {material} {name}")
        lifting._update()
        for a, b in (((-1.3, 0.0), (1.3, 0.0)) if material == "round" else
                     ((-1.3, -0.8), (1.3, -0.8), (1.3, 0.8), (-1.3, 0.8))):
            RG.add_point(scene, ld, ld.box, (out + a, y + b, 1.2))
        ld.leg_length = 3.0
        ld.sling = GR.sling_for(5000.0, len(ld.points), material).path
        a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True, crane=c), ld)
        _check(a.ok, f"{name}: {a.reason}")
        t0 = time.time()
        RG.hang(scene, c, ld)
        took = max(took, time.time() - t0)
        bpy.context.view_layer.update()
        r = RG.result(ld)
        _check(r["how"] == how, f"{name} with {material}: the load hangs by '{r['how']}', not '{how}'")
        said.append(f"{name}: {RG.check_hang(scene, c, ld)}; {RG.hook_words(r)}")
        d = lifting.item_at(lifting.path_of(c)).data
        m = sheet.Model(scene, lifting.sheet_of(d), root=c.root, prefix=lifting.prefix(c))
        block = [(o.name, tree(o)) for o in m.by_name[d["rig"]["hook"]["assembly"]][0].children_recursive
                 if o.type == "MESH"]
        for g in (x.obj for x in ld.rig_objects if x.obj is not None):
            t = tree(g)
            hit = next((n for n, b in block if t.overlap(b)), None)
            _check(hit is None, f"{name}: {g.name} runs through {hit}")
    ctx.metric("hang on the hook", round(took * 1000.0), "ms")
    at = Vector(lifting.hook_world(scene, c))
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check in the hook")
    pos, target = at + Vector((1.3, 1.1, 0.0)), at + Vector((0.0, 0.0, -0.18))
    M = (target - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    M.translation = pos
    cam.matrix_world = M
    path = os.path.join(ctx.work, "lifting_in_hook.png")
    _small_output(scene.fresing, 480, 560)
    scene.fresing.use_gpu = False
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_in_hook", "A steel link hangs in the AT-40's hook, round its steel; two smaller links hang in "
                "it and carry two chains each")
    return "; ".join(said)


@line("lifting.gear_real", "Lifting plan: shackles, hooks, links and eye bolts as they are built", "0.2.665",
      what="Task 0825a: the smallest and the largest shackle, hook, master link, swivel, eye bolt, lift point and padeye made "
           "close and far (closed shapes, few triangles far away); a box load on two chains: a lug welded on the box under "
           "each shackle, the shackle's pin in its hole; a picture of one shackle from close by", order=2626)
def lifting_gear_real(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import cameras, gear_lug, lifting, render
    from ...blender import lifting_rig as RG
    from ...core import gear_hardware as HW
    from ...core import lifting_gear as GR

    def shackle(wll, lv):
        n = GR.shackle_numbers(wll)
        return HW.shackle(*(n[k] / 1000.0 for k in ("pin", "inside_width", "inside_length", "bow")), lv=lv)
    kinds = {"shackle": (shackle, 2.0, 150.0), "hook": (lambda s, lv: HW.hook(s, lv=lv), 0.022, 0.12),
             "master link": (lambda d, lv: HW.master_link(d, 10 * d, 5.6 * d, lv), 0.010, 0.080),
             "swivel": (HW.swivel, 1.0, 50.0), "eye bolt": (HW.eye_bolt, 0.008, 0.064),
             "lift point": (HW.swivel_point, 0.008, 0.064), "padeye": (lambda w, lv: HW.padeye(w, True, lv), 1.0, 100.0)}
    most = 0
    for name, (make, *sizes) in kinds.items():
        for s in sizes:
            near, far = make(s, HW.NEAR), make(s, HW.FAR)
            for m in (near, far):
                t = m.tris
                e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
                key = e[:, 0] * len(m.verts) + e[:, 1]
                _check(np.isfinite(m.verts).all() and len(np.unique(key)) == len(key)
                       and np.isin(e[:, 1] * len(m.verts) + e[:, 0], key).all(), f"{name} {s:g}: not a closed shape")
            _check(far.triangles < 0.4 * near.triangles, f"{name} {s:g}: {far.triangles} triangles far, {near.triangles} near")
            most = max(most, near.triangles)

    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-40"), (0.0, 40.0, 0.0), 0.0)
    lifting.apply_pose(scene, c, "Set up")
    ld = lifting.new_box(scene, (3.0, 2.0, 1.2), 6.0, location=(6.0, 40.0, 0.0), name="Box with lugs")
    lifting._update()
    for a in (-1.3, 1.3):
        RG.add_point(scene, ld, ld.box, (6.0 + a, 40.0, 1.2))
    ld.leg_length = 3.0
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True, crane=c), ld)
    _check(a.ok, a.reason)
    RG.hang(scene, c, ld)
    bpy.context.view_layer.update()
    said = RG.check_hang(scene, c, ld)
    up = [float(np.linalg.norm(gear_lug.rise(ld, p))) for p in ld.points]
    _check(min(up) > 0.01, "a lift point on the box has no lug under its shackle")
    for r in ld.rig_objects:
        if r.obj is not None and r.obj.name.startswith(RG.SHACKLE):
            _check(RG._mat("spreader") in list(r.obj.data.materials),
                   f"{r.obj.name}: drawn without its lug")
    at = Vector(RG.pin_world(ld, ld.points[1]))
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check shackle")
    pos, target = at + Vector((0.42, -0.62, 0.34)), at + Vector((0.0, 0.0, 0.05))
    M = (target - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    M.translation = pos
    cam.matrix_world = M
    path = os.path.join(ctx.work, "lifting_gear_real.png")
    _small_output(scene.fresing, 560, 480)
    scene.fresing.use_gpu = False
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_gear_real", "An orange forged shackle with a bright bolt, nut and split pin, its bolt through "
                "a lug welded on the box, the chain's last link in its bow")
    return f"{len(kinds)} kinds, at most {most:,} triangles close by; lugs {up[0] * 1000:.0f} mm high; {said}"


@line("lifting.beams_real", "Lifting plan: spreader beams, frames, clamps and hoists as they are built", "0.2.755",
      what="Task 0825c: every built-in spreader beam and frame, chain and lever hoist, a beam clamp and a hook block made close "
           "and far (closed shapes, few triangles far away); a box load hung from the spreader beam SB-10 on the AT-40, a "
           "shackle in each of its padeyes; a picture of the beam's end", order=2628)
def lifting_beams_real(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import cameras, lifting, render
    from ...blender import lifting_rig as RG
    from ...core import gear_beams as GB
    from ...core import lifting_gear as GR
    from ...core import lifting_hoist as LH

    made = {d["class"]: (lambda lv, d=d: GB.spreader(d["rigging"]["bottom"], d["wll"], d["rigging"]["top"], lv=lv))
            for d in GR.builtin_data() if "bottom" in d.get("rigging", {})}
    made.update({c: (lambda lv, h=h: GB.hoist(h[3], h[1], h[0], lv)) for c, h in LH.HOISTS.items()})
    made.update({f"{c}, {b} mm": (lambda lv, w=w, b=b: GB.beam_clamp(b / 1000.0, 0.012, w, lv)) for c, w, lo, hi, _kg in GR.BEAM_CLAMPS
                 for b in (lo, hi)})
    made["hook block 20 t"] = lambda lv: GB.crane_hook_block(20.0, 2, lv)
    most = 0
    for name, make in made.items():
        near, far = make(1), make(2)
        for m in (near, far):
            t = m.tris
            e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
            key = e[:, 0] * len(m.verts) + e[:, 1]
            _check(np.isfinite(m.verts).all() and len(np.unique(key)) == len(key)
                   and np.isin(e[:, 1] * len(m.verts) + e[:, 0], key).all(), f"{name}: not a closed shape")
        _check(far.triangles < 0.25 * near.triangles, f"{name}: {far.triangles} triangles far, {near.triangles} near")
        most = max(most, near.triangles)

    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-40"), (0.0, 40.0, 0.0), 0.0)
    lifting.apply_pose(scene, c, "Set up")
    ld = lifting.new_box(scene, (4.4, 1.7, 1.5), 6.0, location=(0.0, 34.0, 0.0), name="Box under a beam")
    lifting._update()
    for a in (-2.0, 2.0):
        RG.add_point(scene, ld, ld.box, (a, 34.0, 1.5))
    ld.spreader, ld.leg_length = "builtin:SB-10", 1.5
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True, crane=c), ld)
    _check(a.ok, a.reason)
    RG.hang(scene, c, ld)
    bpy.context.view_layer.update()
    said = RG.check_hang(scene, c, ld)
    beam = [r.obj for r in ld.rig_objects if r.obj is not None and r.obj.name.startswith(RG.SPREADER)]
    lugs = [r.obj for r in ld.rig_objects if r.obj is not None and r.obj.name.startswith(RG.LUG_SHACKLE)]
    _check(len(beam) == 1 and len(lugs) == 4, f"{len(beam)} beams and {len(lugs)} shackles in its padeyes, not 1 and 4")
    P = np.array([beam[0].matrix_world @ v.co for v in beam[0].data.vertices])
    at = Vector((float(P[:, 0].max()), float(P[:, 1].min()), float((P[:, 2].min() + P[:, 2].max()) / 2)))
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = scene.camera = cameras.add_camera(scene, "ISO", 35.0, "PC check spreader")
    pos, target = at + Vector((0.6, -1.5, 0.45)), at + Vector((-0.5, 0.0, -0.05))
    M = (target - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    M.translation = pos
    cam.matrix_world = M
    path = os.path.join(ctx.work, "lifting_beams_real.png")
    _small_output(scene.fresing, 640, 480)
    scene.fresing.use_gpu = False
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_beams_real", "The end of a yellow steel beam: an H section with an end plate in black and yellow "
                "stripes, a stiffener, a padeye welded under it with an orange shackle in its hole")
    return f"{len(made)} kinds, at most {most:,} triangles close by; {said}"


@line("lifting.mobile_look", "Lifting plan: the mobile cranes up close", "0.2.656",
      what="Task 0807b: the AT-40 and the AT-500 placed side by side: each complete (cabs with glass, bumper, outriggers with "
           "their pads on the ground, a sheave in the boom head for every loop of rope, the rope's fixed end beside them), "
           "different as real ones are (the AT-500 with eight axles, stacked counterweight plates and guy masts on its "
           "boom), the hook under the boom head; a picture of the AT-500's boom head and cabs", order=2627)
def lifting_mobile_look(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import build, cameras, lifting, logic, render
    from ...lifting_model import classes as C
    from ...lifting_model import hooks as H
    scene = ctx.fresh(LOADS)
    counts, seen = {}, {}
    for k, name in enumerate(("AT-40", "AT-500")):
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", name), (0.0, 40.0 + 14.0 * k, 0.0), 0.0)
        lifting.apply_pose(scene, c, "Set up")
        bpy.context.view_layer.update()
        by = {}
        for o in logic.descendants(c.root):
            if o.type == "MESH":
                by.setdefault(str(o.get(build.PROP_NAME, "")), []).append(o)
        for n in ("CARRIER CAB", "CARRIER CAB WINDOW", "FRONT BUMPER", "CRANE CAB", "BOOM HEAD", "ROPE ANCHOR PLATE", "MIRROR"):
            _check(n in by, f"{name}: no '{n}'")
        heads = H.spec_of(C.CLASSES[name]).heads
        _check(len(by["HEAD SHEAVE"]) >= heads, f"{name}: {len(by['HEAD SHEAVE'])} sheaves in the head, {heads} needed")
        low = [min(float((o.matrix_world @ v.co).z) for v in o.data.vertices)
               for n, obs in by.items() if n.startswith("JACK PAD") for o in obs]
        _check(len(low) == 4 and max(abs(z) for z in low) < 0.01, f"{name}: the pads stand at {[round(z, 3) for z in low]} m")
        seen[name] = {n: len(obs) for n, obs in by.items()}
        counts[name] = sum(len(o.data.polygons) for obs in by.values() for o in obs)
    small, big = seen["AT-40"], seen["AT-500"]
    _check(big["TYRE"] == 16 and small["TYRE"] == 6, f"{small['TYRE']} and {big['TYRE']} tyres")
    _check(big["COUNTERWEIGHT"] > 5 * small["COUNTERWEIGHT"] and "BOOM GUY MAST" in big and "BOOM GUY MAST" not in small,
           "the AT-500 looks like the AT-40")
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = scene.camera = cameras.add_camera(scene, "ISO", 40.0, "PC check mobile crane")
    pos, target = Vector((24.0, 44.0, 3.2)), Vector((9.0, 54.0, 3.0))
    M = (target - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    M.translation = pos
    cam.matrix_world = M
    path = os.path.join(ctx.work, "lifting_mobile_look.png")
    _small_output(scene.fresing, 640, 480)
    scene.fresing.use_gpu = False
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_mobile_look", "The front of the AT-500: a white cab with two rows of seats, bumper with "
                "lamps, wheels with tread, the boom above it with its sheaves in the head and striped outrigger legs")
    return "; ".join(f"{n} {k:,} triangles" for n, k in counts.items())


@line("lifting.truck_cranes", "Lifting plan: the knuckle-boom cranes on a truck up close", "0.2.656",
      what="Task 0807d: the KB-20 and the KB-200 placed from the library, set up: a truck with cab, glass, mirrors, tanks, "
           "mudguards, a bed with sides and tyres, a crane with hoses, extension cylinders and control levers; every pad on "
           "the ground, both cylinders' rods still in their barrels with the boom up, a picture from the side", order=2632)
def lifting_truck_cranes(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import build, cameras, lifting, logic, render
    scene = ctx.fresh(LOADS)
    root = build.model_roots(scene)[0]
    logic.set_visible_flags_many([o for o in logic.descendants(root)], False)
    wanted = ("TRUCK CAB", "TRUCK CAB WINDOW", "MIRROR", "FUEL TANK", "CRANE OIL TANK", "MUDGUARD", "BED SIDE", "TYRE",
              "HYDRAULIC HOSE", "EXTENSION ROD", "CONTROL LEVER")
    counts = {}
    for k, name in enumerate(("KB-200", "KB-20")):
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", name), (0.0, 30.0 * (1 - k), 0.0), 0.0)
        lifting.apply_pose(scene, c, "Set up")
        bpy.context.view_layer.update()
        by = {}
        for o in logic.descendants(c.root):
            if o.type == "MESH":
                by.setdefault(str(o.get(build.PROP_NAME, "")), []).append(o)
        gone = [w for w in wanted if not any(w in n for n in by)]
        _check(not gone, f"{name}: no {', '.join(gone)}")
        box = lambda obs: np.array([o.matrix_world @ Vector(q) for o in obs for q in o.bound_box])           # noqa: E731
        pads = [o for n, obs in by.items() if " PAD " in n for o in obs]
        low = [float(box([o])[:, 2].min()) for o in pads]
        _check(len(pads) == 4 and max(abs(z) for z in low) < 0.003, f"{name}: the pads stand at {low} m")
        for w in ("MAIN", "KNUCKLE"):
            a, b = (box(by[f"{w} CYLINDER {x}"]) for x in ("BARREL", "ROD"))
            _check((np.minimum(a.max(0), b.max(0)) >= np.maximum(a.min(0), b.min(0)) - 0.01).all(),
                   f"{name}: the {w.lower()} cylinder's rod is out of its barrel")
        counts[name] = sum(len(o.data.polygons) for obs in by.values() for o in obs)
    P = box([o for obs in by.values() for o in obs if not o.hide_render])
    lo, hi = P.min(0), P.max(0)
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = scene.camera = cameras.add_camera(scene, "ISO", 40.0, "PC check truck crane")
    target = Vector((lo + hi) / 2.0)
    pos = target + Vector((-0.85, -1.25, 0.12)) * float(np.linalg.norm(hi - lo))
    M = (target - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    M.translation = pos
    cam.matrix_world = M
    path = os.path.join(ctx.work, "lifting_truck_cranes.png")
    _small_output(scene.fresing, 640, 480)
    scene.fresing.use_gpu = False
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_truck_cranes", "The KB-20: a blue truck cab with windows and mirrors, an aluminium bed, the "
                "yellow crane behind the cab with its hoses, standing on four pads")
    return "; ".join(f"{n} {k:,} triangles" for n, k in counts.items())


@line("lifting.own_gear_use", "Own lifting gear in a plan: the yoke kept with Use once, hung on the hook with its own "
      "model and checked with its own WLL", "0.2.471",
      what="Task 0607: the invented yoke (test_gear_yoke.step) read with Make lifting gear, its WLL typed (6 t), kept "
           "with Use once, picked as the Spreader of a 3 t box (8 Lifting plan > Rigging, 'In this project' first), "
           "Hang on the hook – the yoke drawn with its own model (not boxes), its lugs under the legs within 1 cm, its "
           "row 'Own gear' with the WLL and each lug's share; then the box's CoG moved 0.6 m and the lugs given 2 t "
           "each: Hang on the hook refused with the lug's own WLL", order=2580)
def lifting_own_gear_use(ctx):
    import json

    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import lifting
    from ...blender import lifting_rig as RG
    from ...core import lifting_own as LO
    scene = ctx.fresh(LOADS)
    t0 = time.time()
    ld, c, h = RG.own_gear_example(scene, DATA)
    ctx.metric("Use once + hang", time.time() - t0, "s")
    ctx.metric("own model drawn", RG.DRAW_TIME.get("seconds", 0.0) * 1000.0, "ms")
    choices = RG.gear_choices("spreader", scene)
    _check(bool(choices) and LO.is_project_ref(choices[0][0]), "the Spreader row does not list the yoke first")
    ob, ref = RG.own_drawn(ld, scene)
    _check(ob is not None, "the yoke is not drawn with its own model")
    bpy.context.view_layer.update()
    P, _T = RG.model_of(ref, scene)
    W = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", W)
    Mw = np.asarray(ob.matrix_world)
    W = W.reshape(-1, 3).astype(float) @ Mw[:3, :3].T + Mw[:3, 3]
    k = np.linspace(0, len(P) - 1, min(len(P), 200)).astype(int)
    A, B = P[k].astype(float), W[k]
    ca, cb = A.mean(axis=0), B.mean(axis=0)
    U, _s, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    R = Vt.T @ np.diag([1.0, 1.0, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
    d = RG.project_data(ref, scene)
    legs = [lg for lg in h.legs if not lg.at_hook]
    worst = max(min(float(np.linalg.norm(np.asarray(lg.top, float) - (R @ (np.asarray(b, float) - ca) + cb)))
                    for lg in legs) for b in d["rigging"]["bottom"])
    _check(worst < 0.01, f"a lug of the drawn yoke is {worst * 1000:.0f} mm from its leg")
    own = [x for x in RG.result(ld)["checks"] if x["check"] == "Own gear"]
    _check(bool(own) and own[0]["status"] != "red", "no 'Own gear' row after the hang")
    _check(f"WLL {RG.EXAMPLE_WLL:g} t" in own[0]["title"], f"the row does not say the WLL: {own[0]['title']}")
    shares = own[0]["shares"]
    # each lug its own 2 t, the box's CoG 0.6 m towards one lug: one lug carries more than 2 t – refused
    row = scene.fresing.lifting.own_gear[0]
    data = LO.read_copy(row.data)
    data["rigging"]["bottom_wll"] = [2.0] * len(data["rigging"]["bottom"])
    row.data = json.dumps(LO.project_copy(data), separators=(",", ":"))
    RG.remove(scene, ld)
    lifting._update()
    mk = lifting.ensure_marker(scene, ld)
    mk.location = Vector((0.6, 0.0, 0.5))
    lifting._update()
    try:
        RG.hang(scene, c, ld)
        refused = ""
    except ValueError as exc:
        refused = str(exc)
    _check("own WLL" in refused, f"Hang on the hook was not refused for the overloaded lug ({refused or 'it hung'})")
    return (f"yoke hung with its own model, lugs {worst * 1000:.1f} mm from the legs, shares "
            + " / ".join(f"{x:.2f} t" for x in shares) + f"; off-centre refused: {refused[:60]}")


@line("lifting.sling_table", "A company's own sling colours: a table saved to a folder, a sling given its size, the "
      "look kept without the folder", "0.2.627",
      what="Task 0657d: the invented table 'Example Lifting Ltd slings' saved as the table window saves it into a "
           "temporary Lifting equipment folder; the pipe of test_wrap.step on two slings round it, sling A given the "
           "table's 3.2 t blue row, Put on the load – drawn blue and 62 mm wide, sling B the EN 1492 green 2 t; the "
           "project saved, the folder gone, the project opened again: the same colours and drawn slings", order=2600)
def lifting_sling_table(ctx):
    import bpy

    from ...blender import lifting, lifting_wrap, sling_tables
    from ...blender.tour_sets import lifting_wrap as TW
    from ...core import sling_draft as SD
    lib = os.path.join(ctx.work, "Company slings", "Lifting equipment")
    os.makedirs(lib, exist_ok=True)
    SD.from_standard(TW.example_table()).save(lib)
    old = lifting.user_folders, sling_tables.chosen
    try:
        lifting.user_folders = lambda: [lib]
        sling_tables.chosen = lambda: ""
        lifting.library(force=True)
        table = sling_tables.in_use()
        _check(table.name == TW.EXAMPLE_TABLE["name"], f"the table in use is '{table.name}'")
        scene = ctx.fresh(os.path.join(DATA, "test_wrap.step"))
        ld, put = TW.set_up_example(scene, hang=False, table=table)
        _check(not put.blocked and len(put.objects) == 2, "Put on the load did not draw two slings")
        look = TW.company_slings(scene)
        TW._check_sling_table(scene)
        path = os.path.join(ctx.work, "company slings.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        lifting.user_folders = lambda: []
        lifting.library(force=True)
        _check(sling_tables.in_use().builtin, "the table is still listed without its folder")
        bpy.ops.wm.open_mainfile(filepath=path)
        scene = bpy.context.scene
        _check(TW.company_slings(scene) == look, "the slings lost their colour without the company's folder")
        drawn = lifting_wrap.drawn(TW.summary(scene)["load"])
        names = [m.name for o in drawn for m in o.data.materials if m is not None]
        _check(any(TW.COMPANY_COLOUR in n for n in names), f"no drawn sling has the company's blue ({names[:4]})")
        return TW._check_sling_table(scene)
    finally:
        lifting.user_folders, sling_tables.chosen = old
        lifting.library(force=True)


@line("lifting.steel_table", "A company's own chains and wire ropes: a table saved to a folder, the legs given its sizes, "
      "hung on the hook", "0.2.736",
      what="Task 0657e: the invented table 'Example Lifting Ltd chains' saved as the table window saves it into a temporary "
           "Lifting equipment folder and read from there; the pump skid of test_loads.step on four of its 13 mm grade 10 "
           "chains, hung on the AT-40 with the blue tag drawn, the IBC on two of its 10 mm wire ropes; a set of two legs is "
           "rated at the tag's number, never above it; a small picture (processor, draft)", order=2601)
def lifting_steel_table(ctx):
    import bpy

    from ...blender import cameras, lifting, sling_tables
    from ...blender.tour_sets import lifting_steel as TS
    from ...core import lifting_set as LS
    from ...core import sling_draft as SD
    from ..checks import _cpu_still, _small_output
    lib = os.path.join(ctx.work, "Company chains", "Lifting equipment")
    os.makedirs(lib, exist_ok=True)
    SD.from_standard(TS.steel_table()).save(lib)
    old = lifting.user_folders, sling_tables.chosen
    try:
        lifting.user_folders = lambda: [lib]
        sling_tables.chosen = lambda: ""
        lifting.library(force=True)
        table = sling_tables.table_for("chain")
        _check(table.name == TS.STEEL_TABLE["name"], f"the table in use is '{table.name}'")
        _check(sling_tables.table_for("round_sling").builtin, "a table without round slings offers no EN 1492 sizes")
        scene = ctx.fresh(LOADS)
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", TS.STEEL_CRANE), (*TS.STEEL_CRANE_AT, 0.0), math.pi)
        lifting.apply_pose(scene, c, "Set up")
        lifting._update()
        TS.set_up_example(scene, c, table)
        msg = TS._check_steel(scene)
        two = LS.template("2 legs", diameter=13, grade=10)
        two.nodes = [sling_tables.stamped(n, "chain", std=table, grade=10, diameter=13) if n["kind"] == "chain" else n
                     for n in two.nodes]
        two.touch()
        got = LS.rate(two, 30).rating
        _check(got <= TS.CHAIN["wll2"] * 1000.0 + 1e-6, f"two chains are rated {got:.0f} kg, above the tag's 9.4 t")
        _small_output(scene.fresing)
        scene.camera = cameras.add_camera(scene, "ISO_LEFT", 35.0, "PC check chains", points=TS._points(scene))
        _cpu_still(ctx, scene, "lifting_steel", "A pump skid on a company's 13 mm chains, an IBC on its wire ropes (processor, draft)")
        return msg
    finally:
        lifting.user_folders, sling_tables.chosen = old
        lifting.library(force=True)


@line("lifting.crawlers", "Lifting plan: a crawler crane up close", "0.2.656",
      what="Task 0807c: the CC-750 with its luffing jib placed from the library: boom and jib in pinned sections, the tracks' "
           "shoes, rollers and sprockets, the cab with its glass, both winches; steepest and flattest boom: every pendant "
           "bar still between its ropes; it drives 1 m with its shoes standing still on the ground; a picture of its upper "
           "works from close by", order=2630)
def lifting_crawlers(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import build, cameras, lifting, logic, render
    from ...lifting_model import classes as C
    scene = ctx.fresh(LOADS)
    t0 = time.time()
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "CC-750"), (0.0, 30.0, 0.0), 0.0)
    ctx.metric("CC-750 placed", time.time() - t0, "s")
    lifting.apply_pose(scene, c, "Set up")
    bpy.context.view_layer.update()
    by = {}
    for o in logic.descendants(c.root):
        if o.type == "MESH":
            by.setdefault(str(o.get(build.PROP_NAME, "")), []).append(o)
    for name, least in (("BOOM SECTION", 3), ("JIB SECTION", 3), ("BOOM SECTION LUG", 16), ("TRACK SHOE L", 40), ("TRACK ROLLER", 8),
                        ("DRIVE SPROCKET L", 1), ("CAB GLASS", 4), ("AUXILIARY WINCH DRUM", 1), ("JIB HEAD SHEAVE", 10)):
        _check(len(by.get(name, ())) >= least, f"{len(by.get(name, ()))} x {name}, at least {least} expected")

    def ends(name):
        ob = by[name][0]
        return [ob.matrix_world @ Vector(q) for q in ob.bound_box]

    def gap(what):
        """How far a pendant's bars reach in between its ropes (m; negative: they came out)."""
        a, b = np.array(ends(f"{what} PENDANT BAR L")), np.array(ends(f"{what} PENDANT ROD L"))
        d = b.mean(0) - a.mean(0)
        d /= np.linalg.norm(d)
        return float((a @ d).max() - (b @ d).min())
    for luff in C.layout(C.CLASSES["CC-750"]).joint("Luff")["limits"]:
        lifting.set_values(scene, c, {"Luff": luff})
        bpy.context.view_layer.update()
        bpy.context.view_layer.update()
        for what in ("BOOM", "JIB"):
            _check(gap(what) > 0.0, f"boom at {luff:g} from its CAD angle: the {what.lower()} pendant's bars left their ropes")
    lifting.apply_pose(scene, c, "Working")
    shoes = {}
    for travel in (900.0, 1000.0):
        lifting.set_values(scene, c, {"Travel": travel})
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        rows = []
        for o in by["TRACK SHOE L"]:                     # (the app's track moves each shoe's own geometry)
            e = o.evaluated_get(dg)
            co = np.empty(len(e.data.vertices) * 3, np.float32)
            e.data.vertices.foreach_get("co", co)
            W = np.array(e.matrix_world)
            co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
            rows.append([*co.mean(0), co[:, 2].min()])
        shoes[travel] = np.array(rows)
    a, b = shoes[900.0], shoes[1000.0]
    _check(abs(float(b[:, 3].min())) < 0.03, f"driving, the lowest shoe stands {b[:, 3].min() * 1000:.0f} mm from the ground")
    down = (np.abs(a[:, 3]) < 0.005) & (np.abs(b[:, 3]) < 0.005)
    _check(int(down.sum()) >= 8, f"only {int(down.sum())} shoes stand on the ground")
    slip = float(np.linalg.norm(a[down, :2] - b[down, :2], axis=1).max())
    _check(slip < 0.005, f"a shoe on the ground slides {slip * 1000:.0f} mm while the crane drives 100 mm")
    P = np.array([o.matrix_world @ Vector(q) for n in ("CRANE CAB", "MACHINERY HOUSE", "TRACK FRAME") for o in by[n] for q in o.bound_box])
    mid = (P.min(0) + P.max(0)) / 2.0
    cabs = np.array(ends("CRANE CAB")).mean(0) - mid
    cabs[2] = 0.0
    way = cabs / np.linalg.norm(cabs)
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = scene.camera = cameras.add_camera(scene, "ISO", 35.0, "PC check crawler")
    pos, target = Vector(mid + way * 19.0 + [0.0, 0.0, 0.5]), Vector(mid)
    M = (target - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    M.translation = pos
    cam.matrix_world = M
    path = os.path.join(ctx.work, "lifting_crawlers.png")
    _small_output(scene.fresing, 640, 480)
    scene.fresing.use_gpu = False
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_crawlers", "The CC-750's tracks and upper works: cab with glass, white machinery house, yellow A-frame "
                "and lattice boom, track frames with rollers between dark shoes")
    n = sum(len(o.data.polygons) for obs in by.values() for o in obs)
    return f"{sum(len(v) for v in by.values())} parts, {n:,} triangles"


@line("lifting.slings_real", "Lifting plan: wire ropes, chains, round and web slings as they are made", "0.2.728",
      what="Task 0825b: the smallest and the largest leg of the app's list in each material between two round bars: every eye "
           "lies on its bar (at most 1 mm in it), few triangles far away; a box on four wire ropes: strands, thimbles, "
           "ferrules and the set's tag on its link; a picture of the legs in the link", order=2627)
def lifting_slings_real(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import cable_looks, cameras, lifting, render
    from ...blender import lifting_inhook as HK
    from ...blender import lifting_rig as RG
    from ...core import lifting_gear as GR
    from ...core import lifting_hook as LH

    legs = [i.data for i in GR.builtins() if i.kind == "sling" and i.data["rigging"]["legs"] == 1]
    sizes = {m: [HK.size_of(m, 1000.0 * i["wll"], i["rigging"]["diameter"] / 1000.0) for i in legs
                 if i["rigging"]["material"] == m] for m in ("chain", "wire")}
    sizes["round"] = [HK.size_of("round", 1000.0 * w, 0.0) for w, *_ in GR.ROUND_LAY]
    sizes["web"] = [HK.size_of("web", 1000.0 * w, 0.0) for w, *_ in GR.WEB_SLINGS]
    up, y, most, deep = np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 0.0]), 0, 0.0
    for name, kind in sizes.items():
        _check(len(kind) > 1, f"{name}: no sizes in the app's list")
        for size in (kind[0], kind[-1]):
            r = min(0.4 * size["d"], 0.075) if "kind" in size else 0.7 * size["d"]
            a, b = LH.Bar(0 * up, up, y, r), LH.Bar(-2.5 * up, -up, y, r)
            near, far = (sum(m.triangles for _s, m in LH.leg(name, a, b, size, lv)) for lv in (LH.NEAR, LH.FAR))
            _check(far < 0.4 * near, f"{name} {size['d'] * 1000:g} mm: {far} triangles far, {near} near")
            most = max(most, near)
            for _slot, m in LH.leg(name, a, b, size, LH.NEAR):
                for bar in (a, b):                      # the way of every point to the bar's own middle line
                    v = m.verts - (bar.top - bar.out * r)
                    deep = max(deep, r - float(np.hypot(v[:, 0], v[:, 2]).min()))
    _check(deep < 0.001, f"an eye stands {1000 * deep:.1f} mm in the steel it hangs on")

    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-40"), (0.0, 40.0, 0.0), 0.0)
    lifting.apply_pose(scene, c, "Set up")
    ld = lifting.new_box(scene, (3.0, 2.0, 1.2), 8.0, location=(6.0, 40.0, 0.0), name="Box on ropes")
    lifting._update()
    for i, j in ((-1.3, -0.8), (1.3, -0.8), (1.3, 0.8), (-1.3, 0.8)):
        RG.add_point(scene, ld, ld.box, (6.0 + i, 40.0 + j, 1.2))
    ld.leg_length = 3.0
    ld.sling = next(i.path for i in GR.builtins() if i.kind == "sling" and i.data["rigging"]["material"] == "wire"
                    and i.data["rigging"]["legs"] == 4 and i.data["wll"] >= 8.0)
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True, crane=c), ld)
    _check(a.ok, a.reason)
    h = RG.hang(scene, c, ld)
    bpy.context.view_layer.update()
    ropes = [r.obj for r in ld.rig_objects if r.obj is not None and cable_looks.LOOK in r.obj]
    _check(len(ropes) == 4, f"{len(ropes)} of the 4 wire ropes have their strands")
    at = Vector([float(x) for x in np.mean([leg.top for leg in h.legs], axis=0)])
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check slings")
    pos, target = at + Vector((0.45, -1.05, 0.12)), at + Vector((0.0, 0.0, -0.08))
    M = (target - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    M.translation = pos
    cam.matrix_world = M
    path = os.path.join(ctx.work, "lifting_slings_real.png")
    _small_output(scene.fresing, 560, 480)
    scene.fresing.use_gpu = False
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "lifting_slings_real", "Four wire ropes with strands, each round a grooved steel thimble in a link, a bright "
                "pressed ferrule under it; the set's tag beside the big link")
    return f"8 sizes in 4 materials, at most {most:,} triangles a leg, eyes at most {1000 * max(deep, 0):.1f} mm in their steel"


@line("lifting.hook_room", "Lifting plan: the hook meets its own crane", "0.2.756",
      what="Lower the AT-40 hook through the deck and lift clear again. Check along the path names the steel "
           "in the way and Show it goes to the first overlap.", order=2633)
def lifting_hook_room(ctx):
    import bpy
    from ...blender import lifting, lifting_path

    scene = ctx.fresh(CRANE_A)
    crane = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-40"), (8., 0., 0.), math.pi)
    lifting.set_values(scene, crane, {"Luff": 61.5, "Hoist": 6000., "Slew": 0., "Telescope": 0.})
    bpy.context.view_layer.update()
    anim = scene.fresing.animations.add()
    anim.name = "Lower over the carrier"
    for i, (start, end) in enumerate(((6., 11.), (11., 6.))):
        b = anim.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", lifting.prefix(crane) + "Hoist", 2 * i, 2.
        b.use_from, b.from_dist, b.to_dist = False, start, end
    lifting_path.use_animation(scene, anim.name)
    _check(bpy.ops.fresing.lifting_path_check() == {"FINISHED"}, "Check along the path failed")
    row = next((r for r in lifting_path.rows(scene) if r.id == "ROOM"), None)
    _check(row and row.status == "red" and row.measure > 0 and "block" in row.words, "No hook block warning")
    _check(scene.frame_start < row.t < (scene.frame_start + scene.frame_end) / 2, row.words)
    _check(bpy.ops.fresing.lifting_path_go(check=row.id) == {"FINISHED"}, "Show it failed")
    _check(abs(scene.frame_current_final - row.t) < .001, "Show it stopped at another frame")
    _check(any(r.id == row.id and r.status == "red" for r in lifting_path.live_rows(scene, force=True)),
           "No overlap at the frame shown")
    return row.words


@line("lifting.foundation", "Lifting plan: upend a pile on deck", "0.2.759",
      what="A six metre pile turns on its heel until the hook takes the whole weight. The gates close and the heel "
           "lands five metres below deck. The sample sheet leaves structural and water checks open.", order=264)
def lifting_foundation(ctx):
    import bpy
    from ...blender import animation, deck_example as deck, lifting, lifting_foundation as B, swing, workspaces
    from ...blender.tour import _update
    from ...blender.tour_sets.foundation import check_foundation
    from ...core import lifting_foundation as F

    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    scene.fresing.background = "DECK"
    _update()
    crane = lifting.place(bpy.context, deck.item("pedestal"), (-15.75, -.55, 0), math.pi/2,
                          on=bpy.data.objects[deck.FLOOR])
    _update()
    swing.crane_hoist(scene, crane).swing = "NONE"
    move = F.Move(F.Pile(1.4, .011, 6., .1, .055), F.tool("flange", "S"), 5., 4.)
    _, parts = B.create(scene, move, [crane], (-15, 6.45, 0))
    animation.bake(scene, scene.fresing.animations[-1])
    scene.frame_set(scene.frame_start)
    first = check_foundation(scene, length=6.)
    _check("hinge 0.000 N" not in first, first)
    gate = parts["Gate 1"]
    start = gate.rotation_euler.z
    scene.frame_set(scene.frame_end)
    last = check_foundation(scene, length=6.)
    _check("hinge 0.000 N" in last, last)
    _check(abs(parts["Load"].location.z + 5.) < .001, "Heel missed the seabed")
    _check(abs(gate.rotation_euler.z-start) > .1, "The gripper did not close")
    return first + " to " + last


@line("lifting.fold", "Rig a folding crane on its own machine", "0.2.758",
      what="Pick the house, both booms, hook block and rope. Only the crane answers to its hook.", order=2634)
def folding_crane(ctx):
    import bpy
    from ...blender import build, cable_lift
    scene = ctx.fresh(os.path.join(DATA, "test_print_crane.step"))
    parts = {o.get(build.PROP_NAME): o for o in scene.objects}
    groups = ["HOUSE.ASM", "LOWER BOOM.ASM", "UPPER BOOM.ASM", "HOOK.ASM"]
    result = bpy.ops.fresing.crane_fold(groups="|".join(parts[n].name for n in groups),
                                        rope=parts["HOOK ROPE"].name, library=os.path.join(ctx.work, "fold"))
    _check("FINISHED" in result, "The five picks did not make a crane")
    c = cable_lift.crane_at(scene, parts["HOOK"])
    _check(c.in_ship and len(c.rope_objects), "The hook lost its crane or its rope")
    _check(not cable_lift.lifting_root(scene, parts["CRAWLER FRAME"]), "The frame answers as the crane")
    return f"{c.name}, rope drawn, frame stays separate"


@line("lifting.carry", "Carry a part with the machine's own hook", "0.2.758",
      what="Use the hook of the test crawler to carry a skid frame. Check for pickup and release poses and both landings.",
      order=2635)
def carry_part(ctx):
    import bpy
    from ...blender import build, lifting, lifting_path, print_model
    scene = ctx.fresh(os.path.join(DATA, "test_print_crane.step"))
    print_model.set_up_test_model(scene)
    hook = next(o.name for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "HOOK")
    res = bpy.ops.fresing.crane_from_hook(hook=hook, library=os.path.join(ctx.work, "pickup"))
    _check("FINISHED" in res, "The crane did not take its hook")
    root = lifting.import_model(bpy.context, LOADS, "draft")
    root.location.x = 11.
    lifting._update()
    part = next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "SKID FRAME")
    lo, hi = build.world_bounds([part])
    point = (lo + hi) / 2
    point[2] = hi[2]
    n = len(scene.fresing.poses)
    res = bpy.ops.fresing.crane_carry(hook=hook, part=part.name, point=point, place=(9., 6., 0.))
    _check("FINISHED" in res and len(scene.fresing.poses) == n + 2, "Pickup or release missing")
    ends = lifting_path.path_anim(scene).blocks[0].lift_ground
    _check('"take"' in ends and '"put"' in ends, "The load must stand at both ends of the lift")
    return "Three picks, two poses, both landings in the animation"
