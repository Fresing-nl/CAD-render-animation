"""PC-check lines: animation, the video, the render queue and renders.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import math
import os
import sys
import time

from ..checks import (CRANE_A, DATA, F, line, Q, SEQUENCE, _boom_joint, _check, _ob, _per_frame, _queue_job,
                      _small_output, _tandem_beam, _update, _wait_queue)  # noqa: F401


CLASH = os.path.join(DATA, "test_clash.step")
SEQUENCE_FRAME = os.path.join(DATA, "test_sequence_frame.step")


def _short_animation(scene, name, joint, angle_deg=30.0, seconds=0.4, quality="draft"):
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.quality = name, 0.0, quality
    a.out_resolution, a.out_format = "preview", "square"
    b = a.blocks.add()
    b.kind, b.joint, b.duration, b.use_from, b.to_angle = "JOINT", joint, seconds, False, math.radians(angle_deg)
    return a


@line("animation.clash", "Clash check: parts that run into each other", "0.2.53",
      what="An arm comes down onto another one (6.0 mm deep at the end): the check finds that pair, its frames and "
           "depth; an "
           "arm swung past a thin post within one frame is caught between the frames; pins turning in their bores "
           "give no clash", order=820)
def animation_clash(ctx):
    from ...blender import animation, clash, tour
    scene = ctx.fresh(CLASH)
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
    tour.clash_arms(scene, a)
    animation.bake(scene, a)
    t0 = time.time()
    run = clash.check(scene)
    ctx.metric("clash check", time.time() - t0, "s")
    rows = [r for r in run.rows if r.kind == "CLASH"]
    _check(len(rows) == 1, f"{len(rows)} clashes found, not 1: " + "; ".join(clash.core.row_text(r) for r in rows[:3]))
    r = rows[0]
    _check({r.a, r.b} == {"ARM.A", "ARM.B"}, f"the clash found is {r.a} × {r.b}, not the two arms")
    _check(abs(r.depth * 1000 - tour.CLASH_DEPTH) < 0.2, f"the arms are {r.depth * 1000:.2f} mm deep, not 6.0 mm")
    _check(any(m.name.startswith(clash.MARK) for m in scene.timeline_markers), "no marker on the time line")
    # an arm swung through a thin post in one frame (0.04 s): found between the frames
    fast = s.animations.add()
    fast.name, fast.tail, fast.fps = "Fast swing", 0.2, "25"
    b = fast.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from, b.to_angle = "JOINT", "Arm A", 0.0, 0.04, True, math.radians(90)
    animation.bake(scene, fast)
    run2 = clash.check(scene)
    post = [x for x in run2.rows if x.kind == "CLASH" and "POST" in (x.a, x.b)]
    _check(bool(post), "an arm swung through a post within one frame and was not found")
    _check(post[0].t_deep != round(post[0].t_deep), "the post was found on a frame, not between frames")
    return f"{clash.core.row_text(r)}; post found at frame {post[0].t_deep:.2f}; {run.stats['seconds']:.1f} s"


@line("animation.film_check", "Clashes are seen before the render", "0.2.680",
      what="Before a film renders it is checked: the two arms' film asks (1 clash, 6.0 mm), accepted it does not ask "
           "again, a changed step is checked anew; a film without clashes goes on by itself. Nothing renders here",
      order=825)
def animation_film_check(ctx):
    import json

    from ...blender import film_check, tour
    scene = ctx.fresh(CLASH)
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
    tour.clash_arms(scene, a)

    def look():
        job = film_check.Job(scene, [(a.name, (0, 0))], "", {})
        t0 = time.time()
        for _p in film_check.work(scene, job):
            pass
        return job, time.time() - t0
    job, took = look()
    ctx.metric("check before the render", took, "s")
    job.asked = job.result
    text = film_check.question(job)
    _check(job.result["n"] == 1 and text.startswith("1 clash, 6.0 mm: ARM."), f"it says '{text}', not 1 clash of 6.0 mm")
    a[film_check.RECORD] = json.dumps(dict(job.result, ok=True))                # Render anyway
    rec = film_check.record_of(scene, a.name)
    _check(rec is not None and rec["ok"], "accepted clashes would be asked about again")
    a.blocks[1].to_angle *= 0.5
    _check(film_check.record_of(scene, a.name) is None, "a changed step was not noticed")
    clean, _t = look()
    _check(clean.result["n"] == 0, f"the arm that stops halfway: {clean.result['n']} clashes, not 0")
    return f"{text}; halfway: no clash"


@line("animation.clash_model", "Clash check: overlaps in the model itself", "0.2.285",
      what="The clash test model with its low block drawn 4 mm down into the base plate (both stand still): with "
           "'Overlaps in the model itself' off the check lists only the arms' clash; ticked, it also lists BLOCK × BASE "
           "about 4 mm deep in its own list, not as a clash; the pins standing on the plate (touching) are not listed", order=830)
def animation_clash_model(ctx):
    from ...blender import animation, build, clash, tour
    scene = ctx.fresh(CLASH)
    s = scene.fresing
    block = _ob(scene, "BLOCK")
    block.location.z -= 0.004
    _update()
    flat = [v for row in block.matrix_basis for v in row]
    block[build.PROP_CAD_BASIS] = flat                  # its own place in the model (Build puts parts there)
    block[build.PROP_REST_BASIS] = flat
    a = s.animations.add()
    a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
    tour.clash_arms(scene, a)
    animation.bake(scene, a)
    s.clash.model_overlaps = False
    run = clash.check(scene)
    _check(len(run.rows) == 1 and not run.model_rows,
           f"with the tick off: {len(run.rows)} clashes and {len(run.model_rows)} overlaps in the model, not 1 and 0")
    s.clash.model_overlaps = True
    t0 = time.time()
    run = clash.check(scene)
    ctx.metric("clash check", time.time() - t0, "s")
    got = [clash.core.row_text(r) for r in run.model_rows]
    _check(len(run.model_rows) == 1 and {run.model_rows[0].a, run.model_rows[0].b} == {"BLOCK", "BASE"},
           "overlaps in the model itself: " + ("; ".join(got) or "none") + " – not only BLOCK × BASE")
    d = run.model_rows[0].depth * 1000
    _check(abs(d - 4.0) < 0.3, f"BLOCK × BASE is {d:.2f} mm deep, not 4.0 mm")
    _check(len(run.rows) == 1 and s.clash.clashes == 1 and s.clash.in_model == 1,
           f"kept with the project: {s.clash.clashes} clashes, {s.clash.in_model} overlaps in the model, not 1 and 1")
    return f"{got[0]}; the arms' clash still 1 row"


@line("animation.clash_helpers", "Clash check: pair tests in helper programs", "0.2.331",
      what="The clash test model's two animations checked twice: by this program alone, then with the pair tests in "
           "two helper programs (Blender started empty in the background, as on a big model). Both give the same rows; "
           "the helpers came up and did some of the work; the parts no moving part can reach were left out", order=840)
def animation_clash_helpers(ctx):
    from ...blender import animation, clash, tour
    scene = ctx.fresh(CLASH)
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
    tour.clash_arms(scene, a)
    animation.bake(scene, a)

    class Alone(clash.Check):
        helpers = 0

    class Helped(clash.Check):
        helpers, pool_min, pool_near, pool_work, wait_helpers = 2, 0, 0, 0, True

    def rows(run):
        return sorted((r.kind, r.a, r.b, r.frame_from, r.frame_to, round(r.depth, 9)) for r in run.rows)
    alone = Alone(scene)
    for _p in alone.steps():
        pass
    t0 = time.time()
    helped = Helped(scene)
    for _p in helped.steps():
        pass
    ctx.metric("clash check, 2 helpers", time.time() - t0, "s")
    st = helped.stats
    pool = st.get("pool") or {}
    if pool.get("start_s") is not None:
        ctx.metric("helpers up after", pool["start_s"], "s")
    _check(st["helpers"] >= 1, "no helper program came up: " + "; ".join(pool.get("errors", [])[:2]))
    _check(pool.get("by_helpers", 0) >= 1, "the helpers did none of the work")
    _check(rows(helped) == rows(alone), f"with helpers {len(helped.rows)} rows, alone {len(alone.rows)}: not the same")
    _check(len(alone.rows) >= 1, "the arms' clash was not found")
    return f"{st['helpers']} helpers, {st['jobs']} jobs, {len(helped.rows)} rows as alone; {st['left_out']} parts left out"


@line("animation.sequence", "Assembly sequence: take apart, put together", "0.2.79",
      what="A spindle unit of 12 parts is taken apart along its own axis (bolts and nut first, staggered, trail "
           "lines) and put together again: every part ends within 0.01 mm of its place, and nothing runs into "
           "anything on the way (clash check)", order=850)
def animation_sequence(ctx):
    from ...blender import animation, clash, tour
    scene = ctx.fresh(SEQUENCE)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = tour.SEQUENCE_ANIM, 0.0, "25"
    tour.sequence_steps(scene, a)
    t0 = time.time()
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    note = tour.check_sequence(scene, a)
    run = clash.check(scene)
    _check(not run.rows, f"{len(run.rows)} clashes on the way: " + "; ".join(clash.core.row_text(r)
                                                                           for r in run.rows[:3]))
    return note + "; no clash"


@line("animation.product_video", "One-click product video", "0.2.81",
      what="6 Animation > Make a product video builds the animation 'Product video' from a project with one joint "
           "and a subassembly: the turn round, the joint there and back, the take-apart and put-together; Build "
           "animation gives no warning", order=860)
def animation_product_video(ctx):
    from mathutils import Vector

    from ...blender import animation, joints, product_video, tour
    scene = ctx.fresh(SEQUENCE)
    u = _ob(scene, tour.SEQUENCE_UNIT)
    j = joints.create(scene, "ROTATE", [u], Vector((0.3, 0.0, 0.0)), Vector((0, 0, 1)), name="Turn unit")
    j.use_limits, j.rot_min, j.rot_max = True, -0.6, 0.6
    import bpy
    _check(bpy.ops.fresing.product_video() == {"FINISHED"}, "Make a product video did not finish")
    t0 = time.time()
    a = product_video.find_animation(scene)
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    scene.fresing.pv_seconds = "20"                         # task 0480a: the 20 s plan fits its two cards (no render)
    plan = product_video.plan(scene)
    ends = max(st["start"] + st["duration"] for st in plan["steps"])
    _check(abs(plan["seconds"] - 20.0) < 1e-6 and ends <= 14.0 + 1e-6, f"The 20 s plan is {ends:.1f} s of steps")
    scene.fresing.pv_seconds = "60"
    return tour.check_product_video(scene)


@line("animation.sequence_frame", "Assembly sequence round a frame, a part riding on another", "0.2.102",
      what="A slide unit under a portal frame comes apart 'Up': the parts under the frame's beam go sideways instead "
           "of through it, the gripper block (it rides on the carriage) leaves first from where the carriage put it; "
           "put together, every part ends within 0.01 mm of its place, and the clash check finds nothing", order=870)
def animation_sequence_frame(ctx):
    from ...blender import animation, clash, tour
    scene = ctx.fresh(SEQUENCE_FRAME)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = tour.FRAME_ANIM, 0.0, "25"
    tour.frame_steps(scene, a)
    t0 = time.time()
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    note = tour.check_frame(scene)
    run = clash.check(scene)
    _check(not run.rows, f"{len(run.rows)} clashes on the way: " + "; ".join(clash.core.row_text(r)
                                                                           for r in run.rows[:3]))
    return note + "; no clash"


@line("animation.back_to_cad", "Back to CAD step", "0.2.102",
      what="A Go to pose step slides the carriage and the gripper out, then a Back to CAD step brings both joints "
           "back to 0 over one second (eased)", order=880)
def animation_back_to_cad(ctx):
    from ...blender import animation, states, tour
    scene = ctx.fresh(SEQUENCE_FRAME)
    slide, lift = tour.frame_rig(scene)
    from ...blender import joints
    joints.set_value(slide, 0.06)
    joints.set_value(lift, 0.02)
    import bpy
    bpy.context.view_layer.update()
    pose = states.save_pose(scene, "Slid out")
    joints.set_value(slide, 0.0)
    joints.set_value(lift, 0.0)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = tour.BACK_ANIM, 0.0, "25"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    p = a.blocks.add()
    p.kind, p.pose, p.start, p.duration = "POSE", pose.name, 0.0, 1.0
    _check(bpy.ops.fresing.block_add(kind="CAD") == {"FINISHED"}, "Add step > Back to CAD did not finish")
    c = a.blocks[-1]
    c.start, c.duration = 1.5, 1.0
    return tour.check_back_to_cad(scene)


@line("animation.user_keys", "Build keeps your own keys and steps", "0.2.247",
      what="A key of a built joint changed by hand stays at the next Build, also after a lead slider took the Build "
           "off; Build leaves Quality / Size alone; Turntable again keeps a step you added", order=930)
def user_keys(ctx):
    from ...blender import animation, joints, lead_motions, tour, turntable
    from ...core import lead_motions as core
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    a = s.animations.add()
    a.name, a.fps, a.tail = "Boom up", "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 2.0, math.radians(30))
    animation.bake(scene, a)
    j = joints.find(scene, "Boom")
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    key = fc.keyframe_points[-1]
    key.co[1] = key.handle_left[1] = key.handle_right[1] = 0.444      # what a change in the Graph Editor does
    w = animation.bake(scene, a)["warnings"]
    j = joints.find(scene, "Boom")                      # (Build may change the joint list)
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    _check(abs(fc.keyframe_points[-1].co[1] - 0.444) < 1e-5, "Build put the changed key back to the step's value")
    _check(any("Kept your own change" in x for x in w), f"Build did not say it kept the change: {w}")
    lm = lead_motions.add(scene, "Boom up", [core.Row("Boom", 0.0, math.radians(25))])
    lead_motions.set_position(lm, 100.0)
    _check(not animation.has_keys(scene), "the lead slider left the Build on (the next frame puts the boom back)")
    # task 0387 (0380 rows 2, 7, 17): the change comes back at the next Build, Quality / Size stay, the Graph
    # Editor gets the joint's helper
    s.quality, s.out_resolution = "draft", "preview"
    w = animation.bake(scene, a)["warnings"]
    j = joints.find(scene, "Boom")
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    _check(abs(fc.keyframe_points[-1].co[1] - 0.444) < 1e-5,
           f"the changed key was lost when the lead slider took the Build off: {w}")
    _check((s.quality, s.out_resolution) == ("draft", "preview"),
           f"Build set Quality / Size to {s.quality} / {s.out_resolution}")
    _check(animation.graph_targets(scene, []) == [j.motion], "Edit keys in the Graph Editor finds no joint")
    t = turntable.make(scene)["animation"]
    tour._joint_step(t, "Boom", 1.0, 1.0, math.radians(20), label="My step")
    s.turntable_seconds = s.turntable_seconds + 2.0
    turntable.make(scene)
    _check(len(t.blocks) == 2 and any(b.name == "My step" for b in t.blocks),
           f"Turntable again left {len(t.blocks)} step(s): the step added by hand is gone")
    return ("changed key kept (also after a lead slider), Quality / Size kept, turntable kept the added step")


@line("animation.hand_keys", "Your own key with I, kept by Build; Show its keys", "0.2.385",
      what="Task 0527 (user tests M1, M4): while 'Boom up' is built the boom's value is dragged at frame 30 and keyed "
           "(I / Key): the key plays at once, Build & play keeps it on top of the steps' keys, Stop keeps it, a step "
           "made to start later takes it along (said first), and Show its keys selects the boom's helper for the "
           "Graph Editor. Task 0558: the boom's Max 20° under a step to 30° – Build says 'Clamped by the joint's "
           "limit at 20°' for the step and the boom's row", order=940)
def hand_keys(ctx):
    import bpy

    from ...blender import animation, joints, tour
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    a = s.animations.add()
    a.name, a.fps, a.tail = "Boom up", "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 2.0, math.radians(30))
    animation.bake(scene, a)
    j = joints.find(scene, "Boom")
    scene.frame_set(30)
    j.motion[joints.VALUE] = math.radians(10)                  # dragged in 4 Motion > Joints, then I
    ok, msg = animation.set_hand_key(scene, j)
    _check(ok, f"the key was refused: {msg}")
    scene.frame_set(31)
    scene.frame_set(30)
    _check(abs(joints.get_value(j) - math.radians(10)) < 1e-4, "the key does not play at once")
    w = animation.bake(scene, a)["warnings"]
    j = joints.find(scene, "Boom")                      # (Build may change the joint list)
    scene.frame_set(30)
    _check(abs(joints.get_value(j) - math.radians(10)) < 1e-4, f"Build lost your key: {w}")
    _check(not w, f"Build said something about a key it should simply keep: {w}")
    animation.clear_keys(scene, forget=True)
    _check(animation.kept_edits(scene, a.name) == ["joint 'Boom'"], "Stop animation let your key go")
    a.blocks[0].start = 1.0                                     # the step a second later: the key goes along
    said = animation.hand_moves(scene, a)
    _check(said and "30 → 55" in said[0], f"Build does not say first that the key moves: {said}")
    animation.bake(scene, a)
    j = joints.find(scene, "Boom")
    scene.frame_set(55)
    _check(abs(joints.get_value(j) - math.radians(10)) < 1e-4, "the key did not move with its step")
    res = bpy.ops.fresing.joint_keys(joint="Boom")
    _check(res == {"FINISHED"} and j.motion.select_get(), f"Show its keys: {res}, the helper is not selected")
    from ...blender import clamps                               # task 0558: a step beyond the joint's limit says so
    j.use_limits = True
    j.rot_min, j.rot_max = math.radians(-5), math.radians(20)
    animation.bake(scene, a)
    said = clamps.for_step(scene, a.blocks[0])
    _check(len(said) == 1 and "limit at 20" in said[0], f"the clamped step says: {said}")
    _check(clamps.for_joint(scene, "Boom").startswith("Clamped at 20"), "the boom's row does not say Clamped")
    return ("key at frame 30 played, kept by Build and Stop, moved to 55 with its step (said first); Show its keys; "
            "a step beyond the limit says Clamped")


@line("animation.together", "Steps that start together and last to the end", "0.2.375",
      what="Task 0480b: + Move joint takes the first joint no step moves and starts after the one above; a camera "
           "riding on the boom starts with the lift and lasts to the end; the lift made longer – the camera follows "
           "and rides to the new end at Build, and a key you changed on the camera stays", order=950)
def steps_together(ctx):
    import bpy

    from ...blender import animation, build, tour
    scene = ctx.fresh(CRANE_A)
    _boom_joint(scene)
    _check(bpy.ops.fresing.anim_add() == {"FINISHED"}, "+ added no animation")
    a = animation.active(scene)
    a.fps, a.tail = "25", 0.0
    _check(bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}, "+ Move joint added no step")
    _check(bpy.ops.fresing.block_add(kind="CAMERA") == {"FINISHED"}, "+ Camera added no step")
    lift, cam = a.blocks
    _check(lift.joint == "Boom" and lift.start_rule == "AFTER", f"the new step moves '{lift.joint}', starts "
           f"'{lift.start_rule}'")
    cam.camera_mode, cam.cam_blend = "RIDE", 0.0
    cam.target_uid, cam.target_name = tour._ob(scene, "BOOM")[build.PROP_UID], "BOOM"
    cam.start_rule, cam.length_rule = "WITH", "WHOLE"
    _check((cam.start, cam.duration) == (0.0, 2.0), f"the camera step runs {cam.start}–{cam.start + cam.duration} s, "
           "not with the 2 s lift")
    animation.bake(scene, a)
    ob = bpy.data.objects[animation.ANIM_CAMERA]
    fc = animation._bag(ob).fcurves.find("location", index=2)
    k = fc.keyframe_points[0]
    mine = k.co[1] + 0.5
    k.co[1] = k.handle_left[1] = k.handle_right[1] = mine         # what a change in the Graph Editor does
    lift.duration = 3.0
    _check(cam.duration == 3.0, f"the camera did not follow the longer lift ({cam.duration} s)")
    r = animation.bake(scene, a)
    fc = animation._bag(ob).fcurves.find("location", index=2)
    end = fc.keyframe_points[-1].co[0]
    _check(end == 76.0, f"the camera rides to frame {end:.0f}, not to the lift's end (76)")
    _check(abs(fc.keyframe_points[0].co[1] - mine) < 1e-5, f"Build lost the camera key you changed: {r['warnings']}")
    return f"camera {cam.start:.0f}–{cam.start + cam.duration:.0f} s with the lift, keyed to frame {end:.0f}, own key kept"


@line("animation.real_speed", "Steps as fast as the real machine", "0.2.684",
      what="Task 0856e: the boom 0.5 rad at 20 °/s takes 1.43 s at a steady speed and 1.69 s with ramps (Motion: Machine), "
           "and is never faster in the built film; another real speed changes the length at once and the step after it "
           "follows; a shorter time you type is kept and the step says 'Faster than real'; a step that starts from the "
           "state before begins where that one ends", order=955)
def real_speed_line(ctx):
    from ...blender import animation, joints, real_speed
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    scene.fresing.joints_index = list(scene.fresing.joints).index(j)
    j.real_turn = 20.0
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Real speed", "25", 0.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    from ...blender import tour
    up = tour._joint_step(a, "Boom", 0.0, 9.0, 0.5)
    back = tour._joint_step(a, "Boom", 0.0, 1.0, 0.0)
    up.easing, up.length_rule, back.start_rule = "LINEAR", "REAL", "STATE"
    animation.resolve_times(a)
    _check(abs(up.duration - 1.4324) < 1e-3 and abs(back.start - up.duration) < 1e-3,
           f"0.5 rad at 20 °/s lasts {up.duration:.3f} s, the step after it starts at {back.start:.3f} s")
    up.easing = "MACHINE"
    r = animation.bake(scene, a)
    _check(abs(up.duration - 1.6852) < 1e-3, f"with ramps it lasts {up.duration:.3f} s, not 1.685 s: {r['warnings']}")
    j = joints.find(scene, "Boom")
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    v = [math.degrees(fc.evaluate(1 + i / 8)) for i in range(int(up.duration * 25) * 8)]
    top = max(q - p for p, q in zip(v, v[1:])) * 200
    _check(19.0 < top < 20.6, f"the boom's fastest moment in the film is {top:.2f} °/s, not 20")
    text, fast = real_speed.note(scene, a, back)
    _check(fast and text.startswith("Faster than real: Boom needs"), f"the 1 s step back says '{text}'")
    j.real_turn = 40.0
    _check(abs(up.duration - 1.6852 / 2) < 1e-3 and abs(back.start - up.duration) < 1e-3,
           f"at 40 °/s it lasts {up.duration:.3f} s, the step after it starts at {back.start:.3f} s")
    return f"1.43 s steady, 1.69 s with ramps, at most {top:.1f} °/s; '{text}'"


@line("animation.edits_kept", "Your own keys survive a rename, a lead slider and a new duration", "0.2.315",
      what="Task 0422: a key changed by hand stays after the joint is renamed; a key added by hand and a changed one "
           "stay after a lead slider moved the joint's start; a step's new duration carries the changed key along; a "
           "key moved past the end makes the animation longer", order=960)
def edits_kept(ctx):
    from ...blender import animation, joints, lead_motions, tour
    from ...core import lead_motions as core
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    a = s.animations.add()
    a.name, a.fps, a.tail = "Boom up", "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 3.0, math.radians(30))

    def curve():
        j = next(x for x in s.joints if x.motion is not None and x.name in ("Boom", "Boom arm"))
        return animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)

    def edit(i, v, frame=None):
        k = curve().keyframe_points[i]
        k.co[1] = k.handle_left[1] = k.handle_right[1] = v
        if frame is not None:
            d = frame - k.co[0]
            k.co[0], k.handle_left[0], k.handle_right[0] = frame, k.handle_left[0] + d, k.handle_right[0] + d

    animation.bake(scene, a)
    edit(-1, 0.444)
    joints.find(scene, "Boom").name = "Boom arm"                     # hunt 10 row 4
    w = animation.bake(scene, a)["warnings"]
    _check(abs(curve().keyframe_points[-1].co[1] - 0.444) < 1e-5, f"the renamed joint lost the changed key: {w}")
    curve().keyframe_points.insert(30, 0.2)                          # hunt 10 row 15: a key of your own …
    lm = lead_motions.add(scene, "Boom out", [core.Row("Boom arm", 0.0, math.radians(25))])
    lead_motions.set_position(lm, 100.0)                             # … then the joint's start moves
    w = animation.bake(scene, a)["warnings"]
    got = [(round(k.co[0], 3), round(k.co[1], 4)) for k in curve().keyframe_points]
    _check((30.0, 0.2) in got and abs(got[-1][1] - 0.444) < 1e-4,
           f"a lead slider took your own keys: {got} {w}")
    _check(abs(got[0][1] - math.radians(25)) < 1e-4, f"the new start is not the steps' one: {got}")
    a.blocks[0].duration = 2.5                                       # 0455 row 7: the changed key moves along
    _check(animation.is_stale(scene), "a new Duration did not mark the built animation 'changed'")
    end = animation.frame_of(a, 2.5)
    w = animation.bake(scene, a)["warnings"]
    last = curve().keyframe_points[-1]
    _check(abs(last.co[0] - end) < 1e-3 and abs(last.co[1] - 0.444) < 1e-4,
           f"the changed key did not move with its step to frame {end}: {tuple(last.co)} {w}")
    edit(-1, 0.444, frame=end + 20)                                  # hunt 10 row 16: past the end
    lead_motions.set_position(lm, 0.0)
    info = animation.bake(scene, a)
    _check(scene.frame_end == end + 20 and info["frames"] == end + 20,
           f"a key past the end did not make the animation longer: end {scene.frame_end}, key at {end + 20}")
    return (f"rename, added key + lead slider, new duration (key at {end}) and a key past the end "
            f"(runs to {scene.frame_end}) all kept")


@line("anim.xview", "Play an exploded view: a step, a saved scene, the turntable", "0.2.392",
      what="6 Animation's step Explode to view on the test crane: Explode makes a view of the whole crane, a step plays "
           "it 0 → 100 % and Back to CAD brings it home; at the step's end every piece stands where the view puts it "
           "and no part the view does not move has keys; a saved scene stores the view at 50 % (not the places) and "
           "Use shows it again; the turntable with the view; rendered small (processor, draft) at the step's end: "
           "judge the crane taken apart", order=990)
def anim_xview(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, cameras, render, states, turntable, xviews
    scene = ctx.fresh(CRANE_A)

    def places():
        _update()
        return {o.get("fr_uid"): np.array(o.matrix_world) for o in bpy.context.scene.objects
                if o.get("fr_kind") in ("part", "assembly") and o.get("fr_uid")}

    def off(a, b):
        return max(float(np.abs(a[k] - b[k]).max()) for k in a)

    cad = places()
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode did not run")
    view = xviews.active_view(scene)
    exploded = places()
    xviews.show_view(scene, view, 0.5)
    half = places()
    xviews.reset(scene)
    _check(off(places(), cad) < 1e-6, "the view's places stayed after Reset")
    a = scene.fresing.animations.add()
    a.name, a.tail = "Play the view", 0.5
    b = a.blocks.add()
    b.kind, b.xview, b.start, b.duration = "XVIEW", view.name, 0.0, 2.0
    c = a.blocks.add()
    c.kind, c.start, c.duration = "CAD", 2.5, 1.0
    t = time.perf_counter()
    res = animation.bake(scene, a)
    ms = (time.perf_counter() - t) * 1000.0
    ctx.metric("build_ms", ms, "ms")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    n = animation.XVIEW_STATS.get("pieces", 0)
    moved = {u for u in cad if np.abs(exploded[u] - cad[u]).max() > 1e-6}
    by_uid = {o.get("fr_uid"): o for o in scene.objects if o.get("fr_uid")}
    keyed = {u for u, o in by_uid.items() if o.animation_data is not None and o.animation_data.action is not None
             and o.get("fr_kind") in ("part", "assembly")}
    _check(n >= 5 and not (keyed - moved), f"{n} pieces keyed; {len(keyed - moved)} parts the view does not move "
                                           "got keys")
    end = animation.frame_of(a, 2.0)
    scene.frame_set(end)
    _check(off(places(), exploded) < 1e-4, "at the step's end the pieces are not where the view puts them")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check play view")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    pic = os.path.join(ctx.work, "anim_xview.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=pic)
    ctx.picture(pic, "anim_xview", "The crane at the end of Explode to view (processor, draft)", model_check=False)
    scene.frame_set(scene.frame_end)
    _check(off(places(), cad) < 1e-5, "Back to CAD did not bring the pieces home")
    animation.clear_keys(scene)
    xviews.show_view(scene, view, 0.5)
    shot = states.save_shot(scene, "Half apart")
    _check(shot.xview == view.name and abs(shot.xview_shown - 50.0) < 0.01 and not len(shot.own_pose.places),
           "the saved scene did not store the view at 50 % (or stored the places)")
    states.reset_pose(scene)
    states.apply_shot(scene, "Half apart")
    _check(off(places(), half) < 1e-5, "Use on the saved scene did not show the view at 50 %")
    scene.fresing.turntable_xview = view.name
    info2 = turntable.make(scene)
    _check(info2["shot"].xview == view.name, "the turntable's scene does not show the view")
    return (f"{n} pieces keyed, Build {ms:.0f} ms, the scene at 50 % shown again, the turntable with the view; "
            f"render {info['seconds']} s")


@line("anim.presets", "Ready-made steps: take apart, explode, turn around, fly through the cameras", "0.2.444",
      what="6 Animation's + > Ready-made on the test crane: each of the four groups added by its button (the trolley "
           "picked for the take-apart, an exploded view made now for the explode, two saved cameras for the fly-through) "
           "adds its ordinary steps after the last one – 2 Assembly sequence steps with a 2 s hold between them, 3 "
           "Explode to view steps, an Orbit 360°, a Fly a path through the cameras –, each click well under a second; "
           "Build gives no warning and the film is as long as the groups together", order=1000)
def anim_presets(ctx):
    import bpy

    from ...blender import animation, cameras, ops_anim_presets
    from ...core import anim_presets as P
    scene = ctx.fresh(CRANE_A)
    cameras.add_camera(scene, "FRONT", name="Front")
    cameras.add_camera(scene, "ISO", name="Iso")
    _check(bpy.ops.fresing.anim_add() == {"FINISHED"}, "Add animation did not run")
    a = animation.active(scene)
    a.tail = 0.0
    trolley = next((o for o in scene.objects if o.get("fr_name") == "TROLLEY.ASM"), None)
    _check(trolley is not None, "the test crane has no TROLLEY.ASM")
    for o in scene.objects:
        o.select_set(False)
    trolley.select_set(True)
    bpy.context.view_layer.objects.active = trolley
    worst = 0.0
    kinds = []
    for preset, view in ((P.APART, ""), (P.EXPLODE, ops_anim_presets.MAKE_NEW), (P.TURN, ""), (P.FLY, "")):
        n0 = len(a.blocks)
        _check(bpy.ops.fresing.anim_ready("EXEC_DEFAULT", preset=preset, view=view) == {"FINISHED"},
               f"{P.TITLES[preset]} did not run")
        worst = max(worst, ops_anim_presets.STATS["seconds"])
        kinds.append([b.kind for b in list(a.blocks)[n0:]])
    _check(kinds == [["SEQUENCE"] * 2, ["XVIEW"] * 3, ["CAMERA"], ["CAMERA"]], f"the groups added {kinds}")
    apart, back = a.blocks[0], a.blocks[1]
    _check(abs(back.start - (apart.start + apart.duration + P.HOLD)) < 1e-3, "no 2 s hold between apart and together")
    ctx.metric("click_ms", worst * 1000.0, "ms")
    _check(worst < 1.0, f"a click took {worst:.2f} s")
    res = animation.bake(scene, a)
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    want = max(animation.block_end(b) for b in a.blocks)
    got = animation.length_seconds(a)
    _check(abs(got - want) < 0.1, f"the film lasts {got:.1f} s, the steps {want:.1f} s")
    return f"{len(a.blocks)} steps from 4 clicks (slowest {worst * 1000:.0f} ms), film {got:.1f} s, Build without warnings"


@line("video.finishing", "Logo and watermark on a picture (brand kit)", "0.2.23",
      what="A queue picture gets the brand-kit logo in a corner and a watermark across it", order=1580)
def video_finishing(ctx):
    import numpy as np

    from ...blender import queue
    from .. import runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s)
    logo = os.path.join(ctx.work, "PC check logo.png")
    px = np.zeros((40, 80, 3), np.float32)
    px[...] = (0.9, 0.08, 0.08)
    runner.write_png(logo, px)
    s.still_logo, s.brand_logo, s.still_logo_size = "BL", logo, 0.25
    s.wm_kind, s.wm_size, s.wm_opacity, s.wm_text = "CUSTOM", 0.3, 1.0, "PC CHECK"
    s.out_file_type, s.background = "PNG", "COLOR"
    out = {}
    for mark in (False, True):
        job = {"id": f"pc{int(mark)}", "kind": "STILL", "shot": "", "camera": "", "quality": "draft",
               "out_dir": os.path.join(ctx.work, "finishing"), "label": "PC check", "watermark": mark}
        out[mark] = queue.run_job(scene, job, lambda *a: None, lambda: False)
    a, b = runner.read_pixels(out[False]), runner.read_pixels(out[True])
    h, w = a.shape[:2]
    corner = a[int(h * 0.75):, :int(w * 0.3)]
    _check(float((corner[..., 0] - corner[..., 2]).max()) > 0.5, "the logo is not in the bottom-left corner")
    centre = (slice(h // 4, 3 * h // 4), slice(w // 6, 5 * w // 6))
    _check(float(np.abs(b - a)[centre].max()) > 0.06, "the watermark is not on the picture")
    ctx.picture(out[True], "finishing", "Logo and watermark (processor, draft)")
    # task 0176: the Fresing logo as the watermark, tiled across the picture and in the centre
    s.wm_kind, s.wm_opacity, s.wm_tint, s.wm_size = "FRESING_LOGO", 1.0, "WHITE", 0.1
    logos = {}
    for place in ("TILED", "CENTRE"):
        s.wm_place = place
        job = {"id": f"pcl{place}", "kind": "STILL", "shot": "", "camera": "", "quality": "draft",
               "out_dir": os.path.join(ctx.work, "finishing"), "label": "PC check", "watermark": True}
        logos[place] = runner.read_pixels(queue.run_job(scene, job, lambda *a: None, lambda: False))
    for place, pic in logos.items():
        _check(float(np.abs(pic - a)[centre].max()) > 0.06, f"the Fresing logo ({place.lower()}) is not on the picture")
    edge = (slice(0, h // 5), slice(0, w // 5))
    _check(float(np.abs(logos["TILED"] - a)[edge].max()) > 0.06, "the tiled logo does not reach the corner")
    _check(float(np.abs(logos["CENTRE"] - a)[edge].max()) < 0.02, "the centre logo is in the corner")
    ctx.picture_pixels(logos["TILED"], "finishing_logo", "Fresing logo watermark, tiled (processor, draft)")
    return "logo, watermark words and the Fresing logo watermark on the picture"


@line("video.cards", "Title and end card read on their ground", "0.2.671",
      what="A logo with dark letters gets a light end card by itself; a colour you chose stays", order=1585)
def video_cards(ctx):
    import numpy as np

    from ...blender import video
    from ...core import brand, finish_layout
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    logo = os.path.join(ctx.work, "PC check dark logo.png")
    px = np.zeros((60, 200, 4), np.uint8)                       # see-through, dark letters
    px[10:50, 10:160] = (21, 42, 80, 255)
    brand.write_png(logo, px)
    s.property_unset("brand_color1")
    s.property_unset("brand_color2")
    s.brand_logo, s.brand_contact = logo, "www.example.com"
    _check(video.card_colours(s).ground == brand.CARD_LIGHT, "a dark logo did not get a light card")
    s.brand_color1 = brand.rgb_linear(brand.CARD_DARK)
    card = video.card_colours(s)
    _check(card.ground == brand.CARD_DARK and card.logo_bad, "the chosen card colour did not stay, or no warning")
    s.property_unset("brand_color1")
    card = video.card_colours(s)
    fin = brand.Finishing(end_on=True, end_text=s.brand_contact, logo_file=logo, end_seconds=1.0,
                          card1=card.ground, card2=card.text)
    end = finish_layout.picture(fin, (640, 360), "END", logo_wh=(200, 60))
    _check(end.of("rect")[0].rgb == (1.0, 1.0, 1.0), "the end card is not white")
    _check(os.path.isfile(video.app_font()), "the app's font is not where the film looks for it")
    return "dark logo on a light card; a chosen colour stays and is warned about"


def _crane_still_scene(ctx):
    """The crane with the Product studio look and a fresh camera."""
    import bpy
    scene = ctx.scene_of("import.crane") if ctx.ok("import.crane") else ctx.fresh(CRANE_A)
    bpy.ops.fresing.light_look(look="PRODUCT")
    s = scene.fresing
    s.background = "COLOR"
    s.out_format = "presentation"
    return scene


@line("render.gpu", "Still on the graphics card (Cycles, HD)", "0.1.0", (Q, F), requires=("import.crane",),
      what="A 1920 × 1080 picture of the crane on the graphics card, noise removal on the card", order=1710)
def render_gpu(ctx):
    from ...blender import render
    ctx.need_gpu()
    scene = _crane_still_scene(ctx)
    s = scene.fresing
    s.use_gpu = True
    s.out_resolution = "hd"
    path = os.path.join(ctx.work, "gpu_hd.png")
    info = render.render_still(scene, s, "preview", filepath=path)
    _check(info["device"].startswith("GPU"), f"rendered on {info['device']}, not on the graphics card")
    denoise = "card" if getattr(scene.cycles, "denoising_use_gpu", False) else "processor"
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "gpu_hd", "Cycles on the graphics card, HD, Preview quality")
    return f"{info['size'][0]}×{info['size'][1]} in {info['seconds']} s, noise removal on the {denoise}"


@line("render.coast", "Where render time goes on the coast", "next",
      what="A 4K picture and ten 960 × 540 film frames on the graphics card, with a full truck and 108 light copies "
           "of the test car. Eight samples each. Times per picture in milliseconds.", order=1715)
def render_coast(ctx):
    from .. import render_speed

    ctx.need_gpu()
    scene = ctx.fresh(os.path.join(DATA, "test_car.step"), quality="normal")
    render_speed.place(scene)
    folder = os.path.join(ctx.work, "coast_speed")
    rows = render_speed.measure(scene, folder)
    for name, group in (("4K", rows[:1]), ("film", rows[1:])):
        for key in group[0].times:
            # Ten pictures have nine waits. The total below includes each wait just once.
            timed = group[1:] if key == "gap" else group
            ms = 1000 * sum(row.times[key] for row in timed) / len(timed)
            ctx.metric(f"{name} {key}", ms, "ms")
        ctx.metric(f"{name} total", 1000 * sum(sum(row.times.values()) for row in group) / len(group), "ms")
        ctx.metric(f"{name} mesh copies", sum(row.copies for row in group))
        ctx.metric(f"{name} object syncs", sum(row.synced for row in group))
    ctx.picture(os.path.join(folder, "still.png"), "coast_speed", "The truck on the coast at 4K", model_check=False)
    return "4K and ten film frames. When Blender gives no separate noise removal time it is included in sampling."


@line("render.cpu", "Still on the processor (Cycles)", "0.1.0", requires=("import.crane",),
      what="A small Draft picture (480 × 270) on the processor, for comparison", order=1720)
def render_cpu(ctx):
    from ...blender import render
    scene = _crane_still_scene(ctx)
    s = scene.fresing
    s.use_gpu = False
    s.out_resolution = "preview"
    path = os.path.join(ctx.work, "cpu_preview.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "cpu_preview", "Cycles on the processor, 540p, Draft")
    return f"{info['size'][0]}×{info['size'][1]} in {info['seconds']} s"


@line("render.stop", "A picture can be stopped; time left; where it was saved", "0.2.306",
      what="The app's picture waits for Blender's render with a timer – no modal operator in front of Esc and the ✕. "
           "Esc (render_cancel) and the ✕ (render_complete with a 'Cancelled' line) both save nothing; a finished "
           "picture is saved, the time left is read from Blender's line, the Draft size line names the size saved, "
           "an unsaved project says 'Saved to Pictures…'", order=1730)
def render_stop(ctx):
    import bpy

    from ...blender import ops_main, ops_render_view, render
    _check(not hasattr(ops_main.FRESING_OT_render, "modal") and not hasattr(ops_render_view.FRESING_OT_render_view,
                                                                              "modal"),
           "the app's render still has a modal operator (it sat in front of Blender's Esc and ✕)")
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    s.out_folder = os.path.join(ctx.work, "render_stop")
    _small_output(s, 64, 36)
    bpy.ops.fresing.camera_add()
    keep = render._speed_path
    render._speed_path = lambda: os.path.join(ctx.work, render.SPEED_FILE)      # the PC's own speed file untouched
    try:
        def hand_over():
            final, target, device = render.prepare_still(scene, s, "draft")
            ops_main._RENDER_STATE.clear()
            ops_main._JOB.clear()
            ops_main._JOB.update(scene=scene.name, final=final, target=target, device=device, t0=time.time(),
                                 size=(32, 18))
            return final
        for how in ("Esc", "✕"):
            final = hand_over()
            if how == "Esc":
                ops_main._on_render_cancel(scene)
            else:
                ops_main._on_render_stats("Remaining: 01:56:44.03 | Mem: 366M | Cancelled", None)
                ops_main._on_render_complete(scene)
            ops_main._poll_step()
            _check(scene.get("fr_render_note") == "Stopped – nothing saved" and not os.path.exists(final),
                   f"after {how} the line says '{scene.get('fr_render_note')}'")
        render.render_still(scene, s, "draft", filepath=os.path.join(ctx.work, "render_stop_result.png"))
        final = hand_over()
        ops_main._on_render_stats("Remaining: 00:00:01.00 | Mem: 10M | Sample 1/48", None)
        _check(ops_main._RENDER_STATE.get("first"), "Blender's render line was not read")
        ops_main._RENDER_STATE["first"] = (time.time() - 2.0, 1)
        ops_main._on_render_stats("Mem: 10M | Sample 48/48", None)
        ops_main._on_render_stats("Mem: 10M | Finished", None)
        ops_main._on_render_complete(scene)
        ops_main._poll_step()
        _check(os.path.isfile(final) and s.last_render == final, f"a finished picture was not saved: {final}")
        plan = render.plan_line(s, "final")
        _check("(from your last picture)" in plan, f"Make > Picture says: {plan}")
    finally:
        render._speed_path = keep
        ops_main._JOB.clear()
    s.out_format, s.out_resolution, s.quality = "presentation", "hd", "draft"
    size = render.size_line(s)
    _check(size == "1920 × 1080 px – Draft saves half: 960 × 540", f"the Draft size line says: {size}")
    pics = render.pictures_dir()
    saved = render.saved_note(os.path.join(pics, "Fresing Render", "x.png")) if not bpy.data.filepath else ""
    _check(not saved or saved.startswith("Saved to Pictures" + os.sep + "Fresing Render (the project is not saved"),
           f"an unsaved project's picture says: {saved}")
    return f"Esc and ✕ save nothing; saved; '{plan}'"


@line("render.saved", "A finished picture is saved, or says why not", "0.2.635",
      what="A folder that takes no files: the picture goes to the Fresing Render folder and the line says so. Both "
           "refused: 'Not saved: …' in the picture's window, and Save picture… writes the same picture. Show in folder "
           "finds it and makes no empty folder", order=1735)
def render_saved(ctx):
    import bpy

    from ...blender import last_picture, ops_main, quiet, render
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s, 64, 36)
    s.background, s.background_color = "COLOR", (0.8, 0.2, 0.1)
    bpy.ops.fresing.camera_add()
    top = os.path.join(ctx.work, "render_saved")
    os.makedirs(top, exist_ok=True)
    blocked = os.path.join(top, "a file, no folder")
    with open(blocked, "w", encoding="utf-8") as f:
        f.write("x")
    keep = render.rescue_dir
    try:
        def finish(folder):
            s.out_folder = folder
            final, target, device = render.prepare_still(scene, s, "draft")
            rcp = render.recipe(scene, s)
            bpy.ops.render.render(scene=scene.name)
            ops_main._RENDER_STATE.clear()
            ops_main._JOB.clear()
            ops_main._JOB.update(scene=scene.name, final=final, target=target, device=device, t0=time.time(),
                                 recipe=rcp, size=(32, 18))
            ops_main._on_render_complete(scene)
            ops_main._poll_step()
            return quiet.render_words(scene)
        rescue = os.path.join(top, "rescue")
        render.rescue_dir = lambda: rescue
        words = finish(os.path.join(blocked, "sub"))
        first = last_picture.path(scene)
        _check(words[0].startswith("Saved: ") and os.path.dirname(first) == rescue and "did not take it" in
               last_picture.note(scene), f"a folder that refuses: '{words[0]}', '{last_picture.note(scene)}'")
        render.rescue_dir = lambda: os.path.join(blocked, "too")
        words = finish(os.path.join(blocked, "sub"))
        _check(words[0].startswith("Not saved: ") and last_picture.can_save(scene), f"both refused: '{words[0]}'")
        by_hand = os.path.join(top, "by hand.png")
        bpy.ops.fresing.save_picture("EXEC_DEFAULT", filepath=by_hand)
        _check(quiet.render_words(scene)[2] == by_hand, f"after Save picture…: {quiet.render_words(scene)}")

        def pixels(path):
            img = bpy.data.images.load(path, check_existing=False)
            px = tuple(img.pixels)
            bpy.data.images.remove(img)
            return px
        a, b = pixels(first), pixels(by_hand)
        _check(len(a) == len(b) and max(abs(x - y) for x, y in zip(a, b)) < 0.03,
               "Save picture… gives another picture than the normal save")
        _check(last_picture.folder_to_show(scene)[0] == by_hand, "Show in folder does not find the last picture")
        # task 0835b: that name is there – never over it unasked; open in another program (Windows): both are kept
        finish(os.path.join(blocked, "sub"))
        with open(by_hand, "rb") as fh:
            before = fh.read()
        bpy.ops.fresing.save_picture("EXEC_DEFAULT", filepath=os.path.join(top, "by hand"))
        with open(by_hand, "rb") as fh:
            _check(fh.read() == before and last_picture.can_save(scene), "Save picture… wrote over a picture without asking")
        with open(by_hand, "rb") as held:
            bpy.ops.fresing.save_picture("EXEC_DEFAULT", filepath=by_hand, over="REPLACE")
            _check(held.read() == before, "a picture open in another program was changed")
        second = last_picture.path(scene)
        want = os.path.join(top, "by hand_002.png") if os.name == "nt" else by_hand
        _check(second == want and len(pixels(second)) == len(b), f"replacing an open picture: '{second}', "
               f"'{last_picture.note(scene)}'")
        finish(os.path.join(blocked, "sub"))
        deep = os.path.join(top, *["a folder with a rather long name of fifty letters"] * 6, "deep.png")
        try:
            bpy.ops.fresing.save_picture("EXEC_DEFAULT", filepath=deep)
            _check(os.path.isfile(last_picture.path(scene)), "a very long path: said to be saved, but it is not there")
        except RuntimeError as exc:                      # (Windows without long paths: refused in words)
            _check("too long" in str(exc) and last_picture.can_save(scene), f"a very long path: '{exc}'")
    finally:
        render.rescue_dir = keep
        ops_main._JOB.clear()
    return f"{words[0]} -> Save picture…"


@line("render.eevee", "EEVEE: time per frame at HD", "0.2.4", requires=("import.crane",),
      what="Time test of a short motion at HD with Fast preview (EEVEE), in the background queue: two stills", order=1740)
def render_eevee(ctx):
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check EEVEE HD", j.name, seconds=2.0, quality="eevee")
    a.out_resolution, a.out_format = "hd", "presentation"
    try:
        job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=10)
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise
    ctx.metric("per frame", _per_frame(job.message), "s/frame")
    ctx.picture(job.output, "eevee_hd", "EEVEE, HD, a middle frame", gpu_optional=True)
    return job.message


@line("queue.video", "Short MP4 video through the queue", "0.2.0", requires=("import.crane",),
      what="The boom turns a little (3 frames, Draft); the background queue renders them and makes an MP4", order=1750)
def queue_video(ctx):
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check video", j.name, seconds=0.08, quality="draft")    # 3 frames
    a.video = "MP4"
    t0 = time.time()
    job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=10)
    ctx.metric("video", time.time() - t0, "s")
    _check(job.output.endswith(".mp4") and os.path.getsize(job.output) > 1000, "no MP4 video was made")
    frames = sorted(f for f in os.listdir(job.output[:-4]) if f.endswith(".png"))
    ctx.picture(os.path.join(job.output[:-4], frames[-1]), "video_last", "MP4 video, last frame (Draft)")
    return f"{len(frames)} frames, {os.path.getsize(job.output) // 1024} KB"


@line("queue.video_whole", "A video is only called made when it can be played", "0.2.652",
      what="Six small pictures become an MP4 that is read back whole. Made again while the first one is held open, as a "
           "player does: both are whole. A picture cut off in the middle and a video cut off in the middle are found",
      order=1755)
def queue_video_whole(ctx):
    import bpy

    from ...blender import queue
    from ...core import picture_file, video_file
    top = os.path.join(ctx.work, "video whole é")
    frames = os.path.join(top, "frames")
    os.makedirs(frames, exist_ok=True)
    for k in range(1, 7):
        img = bpy.data.images.new("FR video whole", 128, 72)
        img.generated_color = (k / 6.0, 0.3, 0.1, 1.0)
        img.filepath_raw, img.file_format = os.path.join(frames, f"frame_{k:04d}.png"), "PNG"
        img.save()
        bpy.data.images.remove(img)
    film = os.path.join(top, "film.mp4")
    first = queue.encode_mp4(frames, film, 128, 72, 24, last=6)
    _check(first == film and video_file.check(film, 6, 24, (128, 72))["frames"] == 6, "the first video is not whole")
    with open(film, "rb") as held:                       # (open in a player: Windows does not let it be replaced)
        old = held.read()
        second = queue.encode_mp4(frames, film, 128, 72, 24, last=6)
        held.seek(0)
        _check(held.read() == old, "a video that is open in a player was changed")
    video_file.check(second, 6, 24, (128, 72))
    if os.name == "nt":
        video_file.check(film, 6, 24, (128, 72))
        _check(second != film, "Windows: an open video was said to be replaced")
    _check(not os.path.exists(os.path.join(frames, "_video")), "the video's working file was left behind")
    with open(second, "rb") as f:
        data = f.read()
    cut = os.path.join(top, "cut.mp4")
    with open(cut, "wb") as f:
        f.write(data[:len(data) // 2])
    try:
        video_file.check(cut, 6, 24, (128, 72))
    except picture_file.Broken:
        pass
    else:
        raise RuntimeError("a video cut off in the middle was called whole")
    paths = [os.path.join(frames, f"frame_{k:04d}.png") for k in range(1, 7)]
    with open(paths[3], "rb") as f:
        data = f.read()
    with open(paths[3], "wb") as f:
        f.write(data[:len(data) // 2])
    _check(queue.broken_frames(paths, (128, 72)) == [paths[3]], "a picture cut off in the middle was not found")
    return f"whole; made again while open: {os.path.basename(second)}"


@line("video.labels", "Labels with lines on a picture and an MP4 with music", "0.2.27", requires=("import.crane",),
      what="A label points at a part of the crane in a picture; a short MP4 gets a picture card and music "
           "(a sound track as long as the video)", order=1760)
def video_labels(ctx):
    import wave

    import numpy as np

    from ...blender import callouts, queue
    from .. import runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s)
    s.out_file_type, s.background = "PNG", "COLOR"
    boom = _ob(scene, "BOOM")
    callouts.add(scene, boom, boom.matrix_world.translation, "Boom")
    out = {}
    for on in (False, True):
        s.callouts_on = on
        job = {"id": f"pl{int(on)}", "kind": "STILL", "shot": "", "camera": "", "quality": "draft",
               "out_dir": os.path.join(ctx.work, "labels"), "label": "PC check", "watermark": False}
        out[on] = queue.run_job(scene, job, lambda *a: None, lambda: False)
    a, b = runner.read_pixels(out[False]), runner.read_pixels(out[True])
    _check(float(np.abs(b - a).max()) > 0.2, "the label is not on the picture")
    ctx.picture(out[True], "labels", "A label with a line to the boom (processor, draft)")
    # a short video with a picture in a corner and music under it
    s.callouts_on = True
    j = _boom_joint(scene)
    an = _short_animation(scene, "PC check music", j.name, seconds=0.2, quality="draft")
    an.video, an.fps = "MP4", "24"
    card_file = os.path.join(ctx.work, "PC check card.png")
    runner.write_png(card_file, np.full((40, 80, 3), (0.9, 0.1, 0.1), np.float32))
    c = an.cards.add()
    c.path, c.duration, c.mode = card_file, 0.2, "CORNER"
    wav = os.path.join(ctx.work, "PC check music.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes((np.sin(np.arange(22050 * 3) * 0.12) * 12000).astype("<i2").tobytes())
    an.music_on, an.music_file, an.music_fade_in, an.music_fade_out = True, wav, 0.1, 0.1
    job = _queue_job(ctx, scene, "ANIMATION", animation=an.name, minutes=10)
    _check(job.output.endswith(".mp4") and os.path.getsize(job.output) > 1000, "no MP4 video was made")
    import aud
    sound = aud.Sound(job.output)
    seconds = sound.length / sound.specs[0]
    frames = len([f for f in os.listdir(job.output[:-4]) if f.endswith(".png")])
    _check(abs(seconds - frames / 24.0) < 0.15, f"the music is {seconds:.2f} s long, the video {frames / 24.0:.2f} s")
    return f"label drawn; video with music: {frames} frames, sound {seconds:.2f} s"


@line("video.multi_lift", "Each crane's share over a video of a multi-crane lift", "0.2.616",
      what="Two cranes lift a 12 t beam in a 10 s animation; two frames half way go through the background queue as an "
           "MP4: a panel at the bottom left says 6.0 t · 50 % for each crane", order=1765)
def video_multi_lift(ctx):
    import numpy as np

    from ...blender import animation, queue
    from ...blender.tour_sets import multi_lift
    from .. import runner
    from ..tour import _movie_frames
    scene, _ld, it, _t = _tandem_beam(ctx)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    a = multi_lift.film(scene, it, "PC check beam film")
    animation.bake(scene, a)
    mid = animation.frame_of(a, 4.5)
    got = multi_lift.film_shares(scene, a, mid)
    _check(len(got) == 2 and all(abs(t - 6.0) <= 0.1 and abs(p - 50) <= 1 for t, p in got),
           f"half way the panel says {got}, not 6.0 t · 50 % for each crane")
    a.piece_on = True
    a.piece_from, a.piece_to = 4.5, 4.54
    job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=10)
    _check(job.output.endswith(".mp4") and os.path.getsize(job.output) > 1000, "no MP4 video was made")
    # the same frames made into a video without anything on it
    # (a piece's video is named like the film's folder of frames + "_<from>-<to>s")
    folder, plain = job.output[:-4].rsplit("_", 1)[0], os.path.join(ctx.work, "beam film plain.mp4")
    h, w = runner.read_pixels(os.path.join(folder, f"frame_{job.piece_first:04d}.png")).shape[:2]
    queue.encode_mp4(folder, plain, w, h, 25, first=job.piece_first, last=job.piece_last)
    pics = [_movie_frames(p, [1], ctx.work) for p in (job.output, plain)]
    if not all(pics):
        raise RuntimeError("the finished MP4 could not be read back")
    on, off = (p[0][..., :3] for p in pics)
    d = np.abs(on - off).max(axis=2) > 0.12
    h, w = d.shape
    _check(d[h // 2:, :w // 2].mean() > 0.08, "the panel is not at the bottom left of the video")
    _check(d[:h // 2].mean() < 0.01, "the video changed away from the panel too")
    ctx.picture_pixels(on, "multi_lift_film", "Each crane's share over the video, half way", model_check=False)
    return "half way: " + ", ".join(f"{t:.1f} t · {p} %" for t, p in got)


@line("queue.frame_shown", "Queued picture of an animation frame = the view", "0.2.46", requires=("import.crane",),
      what="A built animation stopped at a frame (boom up, cover hidden, camera orbiting): Add image to the queue "
           "renders that frame, the same as Render image", order=1770)
def queue_frame_shown(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, build, queue, render
    from .. import runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s)
    from mathutils import Vector

    from ...blender import joints
    j = _boom_joint(scene)
    boom = _ob(scene, "BOOM")
    joints.set_value(j, math.radians(30))
    bpy.context.view_layer.update()
    up = (boom.matrix_world @ Vector((1.5, 0, 0))).z > 0.4      # the boom goes up, not into the floor
    joints.set_value(j, 0.0)
    a = _short_animation(scene, "PC check frame", j.name, angle_deg=30.0 if up else -30.0, seconds=2.0,
                         quality="draft")
    cover = _ob(scene, "COVER")
    h = a.blocks.add()
    h.kind, h.start, h.target_uid, h.target_name = "HIDE", 1.0, cover[build.PROP_UID], "COVER"
    c = a.blocks.add()
    c.kind, c.camera_mode, c.orbit_angle, c.start, c.duration = "CAMERA", "ORBIT", math.radians(90), 0.0, 2.0
    animation.bake(scene, a)
    scene.frame_set(40)
    view = os.path.join(ctx.work, "frame_view.png")
    render.render_still(scene, s, "draft", filepath=view)
    _check(bpy.ops.fresing.queue_add(kind="STILL") == {"FINISHED"}, "Add image did not work")
    q = s.queue[-1]
    job = {"id": q.job_id, "kind": "STILL", "shot": q.shot, "camera": "", "quality": "draft",
           "out_dir": os.path.join(ctx.work, "frame_queue"), "label": q.label, "watermark": False}
    out = queue.run_job(scene, job, lambda *a: None, lambda: False)       # what the background queue does
    _check(cover.hide_render, "the queue showed the cover that is hidden at this frame")
    diff = float(np.abs(runner.read_pixels(out) - runner.read_pixels(view)).mean())
    ctx.metric("difference", round(diff, 4), "")
    _check(diff < 0.02, f"the queued picture differs from the view (mean difference {diff:.3f})")
    ctx.picture(out, "queue_frame", "Queued picture of frame 40: boom up, cover hidden (processor, draft)")
    return f"same picture as the view (difference {diff:.4f})"


@line("queue.schemes", "Queued pictures in every paint scheme", "0.2.60", requires=("import.crane",),
      what="Every paint scheme (7 Render queue): the same view in two schemes, each file named after its scheme, "
           "the crane's yellow parts blue in the second; the open project keeps its colours", order=1780)
def queue_schemes(ctx):
    import bpy
    import numpy as np

    from ...blender import cameras, logic, queue
    from .. import runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s)
    if scene.camera is None:
        cameras.add_camera(scene, "ISO")
    yellow = next((g for g in s.groups if g.color.upper() == "#F9A800"), None)
    _check(yellow is not None, "the crane has no yellow group")
    logic.save_scheme(s, "Factory")
    yellow.color = "RAL 5010"
    yellow_name = yellow.name
    logic.save_scheme(s, "Blue")
    logic.apply_scheme(scene, "Factory")
    for i in reversed(range(len(s.queue))):
        s.queue.remove(i)
    _check(bpy.ops.fresing.queue_schemes(kind="STILL") == {"FINISHED"}, "Every paint scheme > Current view did "
                                                                         "not work")
    _check([j.scheme for j in s.queue] == ["Factory", "Blue"], f"jobs: {[j.label for j in s.queue]}")
    t0 = time.time()
    outs = {}
    for q in list(s.queue):                       # what the background queue does, one job after the other
        job = {"id": q.job_id, "kind": "STILL", "shot": q.shot, "camera": "", "quality": "draft", "scheme": q.scheme,
               "out_dir": os.path.join(ctx.work, "schemes"), "label": q.label, "watermark": False}
        outs[q.scheme] = queue.run_job(scene, job, lambda *a: None, lambda: False)
        logic.apply_scheme(scene, "Factory")      # the background queue opens the project afresh for every job
    ctx.metric("two pictures", time.time() - t0, "s")
    _check(all(os.path.basename(p).endswith(f"_{n}.png") for n, p in outs.items()),
           f"the files are not named after their scheme: {[os.path.basename(p) for p in outs.values()]}")
    a, b = runner.read_pixels(outs["Factory"])[..., :3], runner.read_pixels(outs["Blue"])[..., :3]
    changed = np.abs(a - b).max(axis=-1) > 0.1
    _check(changed.sum() > 50, "the two schemes gave the same picture")
    fa, fb = a[changed].mean(axis=0), b[changed].mean(axis=0)
    _check(fb[2] > fb[0] and fa[0] > fa[2], f"wrong colours: factory {fa.round(2)}, blue {fb.round(2)}")
    _check(s.groups[yellow_name].color.upper() == "#F9A800", "queueing changed the project's colours")
    ctx.picture(outs["Blue"], "queue_schemes", "The same view queued in the scheme 'Blue' (processor, draft)")
    return f"2 pictures, {int(changed.sum())} pixels changed colour"


@line("queue.eevee", "Short EEVEE video through the queue", "0.2.4", (Q, F), requires=("import.crane",),
      what="The same short motion with Fast preview (EEVEE) in the background queue", order=1790)
def queue_eevee(ctx):
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check EEVEE", j.name, seconds=0.2, quality="eevee")     # 6 frames
    a.video = "MP4"
    t0 = time.time()
    try:
        job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=10)
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise
    secs = time.time() - t0
    frames = sorted(f for f in os.listdir(job.output[:-4]) if f.endswith(".png"))
    ctx.metric("video", secs, "s")
    ctx.metric("per frame", secs / max(1, len(frames)), "s/frame")
    ctx.picture(os.path.join(job.output[:-4], frames[-1]), "eevee_video_last", "EEVEE video, last frame",
                gpu_optional=True)
    return f"{len(frames)} frames in {secs:.0f} s (with starting the queue)"


@line("queue.time_test", "Time test", "0.2.4", requires=("import.crane",),
      what="Two frames of an animation with the real settings: time per frame", order=1800)
def queue_time_test(ctx):
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check time", j.name, seconds=2.0, quality="preview")
    job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=10)
    _check("s per frame" in job.message, f"no time per frame: {job.message}")
    ctx.metric("per frame", _per_frame(job.message), "s/frame")
    from ...blender import queue                          # task 0852g: a rough time first, from tiny pictures
    with open(os.path.join(queue.current(scene)[1], "log.txt"), encoding="utf-8", errors="replace") as fh:
        rough = [ln.strip() for ln in fh if ln.startswith("Rough: about ") and "measured in" in ln]
    _check(rough, "the Time test said no rough time first")
    ctx.metric("rough time after", float(rough[0].split("measured in ")[1].split(" s")[0]), "s")
    return f"{job.message}; first {rough[0]}"


@line("video.quick_look", "Quick look, a piece of the film, the time first, 4:5", "0.2.371", requires=("import.crane",),
      what="Task 0513: Only a piece renders 0.4 – 0.5 s of a 1 s film (3 frames, its own MP4); the time on this PC is "
           "measured before it starts; Quick look records the 3D view as an MP4, with its seconds a picture in Solid and "
           "in Material preview (task 0852c); 4:5 upright "
           "is 1080 × 1350; a camera picked after the Build is the film's (task 0852b)", order=1810)
def video_quick_look(ctx):
    import bpy

    from ...blender import animation, cameras, estimate, queue, quick_look
    from ...core import estimate as E
    from ...core import presets
    size = presets.compute("upright", "hd")
    _check((size.width, size.height) == (1080, 1350), f"4:5 upright is {size.width} × {size.height}")
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check piece", j.name, seconds=1.0, quality="draft")
    a.video, a.fps = "MP4", "25"
    animation.bake(scene, a)                          # task 0852b: the camera picked after the Build is the film's
    mine = cameras.add_camera(scene, "FRONT", name="PC check picked")
    animation.bake(scene, a)
    _check(scene.camera == mine, f"Build went back to '{scene.camera.name}' from the camera picked after it")
    a.piece_on = True
    a.piece_from, a.piece_to = 0.4, 0.5
    _check(queue.piece_of(a) == (11, 13), f"0.4 – 0.5 s is not frames 11 – 13: {queue.piece_of(a)}")
    t0 = time.time()
    secs = estimate.video_seconds(scene, a)
    ctx.metric("measure", time.time() - t0, "s")
    _check(secs is not None and secs > 0, "the time could not be measured")
    t0 = time.time()
    job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=10)
    took = time.time() - t0
    ctx.metric("piece", took, "s")
    _check(job.output.endswith("_0.4-0.5s.mp4"), f"the piece's file does not say which piece: {job.output}")
    folder = job.output[:-len("_0.4-0.5s.mp4")]
    frames = sorted(f for f in os.listdir(folder) if f.startswith("frame_") and f.endswith(".png"))
    _check(len(frames) == 3, f"{len(frames)} frames rendered for a piece of 3")
    words = f"piece {len(frames)} frames in {took:.0f} s (said: {E.words(secs)})"
    # a run without a window draws too, once the graphics card is started; where there is none (a Windows test machine)
    # that is not tried
    if bpy.app.background and not ctx.has_gpu and not (sys.platform == "linux" and os.environ.get("DISPLAY")):
        return words + "; Quick look skipped: no graphics card and no window in this run"
    if bpy.app.background:
        import gpu
        try:
            gpu.init()
        except Exception as exc:  # noqa: BLE001 - said in the report
            return words + f"; Quick look skipped: the 3D view cannot be drawn in this run ({exc})"
    info = quick_look.make(bpy.context, a, "SOLID", background=True)
    ctx.metric("quick look", info["seconds"], "s")
    ctx.metric("quick look Solid", info["each"], "s/frame")
    _check(os.path.getsize(info["path"]) > 1000, "Quick look wrote no video")
    _check(info["frames"] == 3, f"Quick look recorded {info['frames']} frames, not the piece's 3")
    words += f"; Quick look {info['frames']} frames in {info['seconds']:.1f} s ({info['each']:.3f} s a picture in Solid"
    if ctx.has_gpu:                                              # by the processor: 2 s a picture, 6 s to start
        mat = quick_look.make(bpy.context, a, "MATERIAL", background=True)
        ctx.metric("quick look Material", mat["each"], "s/frame")
        words += f", {mat['each']:.3f} s in Material preview"
    return words + ")"


@line("video.email_clip", "Short clip for e-mail, labels and logo before the video", "0.2.384", requires=("import.crane",),
      what="Task 0514: the camera view shows the logo and the labels where the video has them (and the title card when "
           "picked); Short clip for e-mail fits the camera so the whole crane stays in the picture all the way round, "
           "says its size in MB, and its Time test picture has the logo in its corner", order=1820)
def video_email_clip(ctx):
    import os as _os

    import bpy
    import numpy as np

    from ...blender import email_clip, finish_view, video
    from ...core import email_clip as EC
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    s.brand_logo = _os.path.join(video.brand_dir(), "fresing-logo_full_colour_2400px.png")
    s.brand_contact = "PC check"
    t0 = time.time()
    info = email_clip.make(scene, EC.TURN)
    ctx.metric("make", time.time() - t0, "s")
    a = info["animation"]
    _check(info["fitted"] is not None and info["fitted"] <= 1.0001,
           f"the crane reaches {info['fitted']} of the picture: it leaves it")
    _check(a.fin_title_on and a.fin_end_on and a.fin_logo != "NONE", "no title card, end card or logo on the clip")
    _check(info["megabytes"] <= EC.LIMIT_MB, f"{info['megabytes']:.1f} MB is too big for an e-mail")
    from ...blender import lock
    _check(lock.allowed("fresing.email_clip"), "the e-mail clip is refused in the Client view")      # task 0551e
    s.finish_in_view, s.finish_card_view = True, "NONE"
    pic = finish_view.picture(scene)
    _check(pic is not None and pic.of("image"), "the camera view shows no logo")
    s.finish_card_view = "TITLE"
    _check(finish_view.picture(scene).of("rect"), "the camera view shows no title card")
    s.finish_card_view = "NONE"
    a.quality = "draft"
    job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=10)
    img = bpy.data.images.load(job.output)
    try:
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    finally:
        bpy.data.images.remove(img)
    corner, rest = px[: h // 8, -w // 5:], px[: h // 8, : w // 5]
    _check(float(np.abs(corner.mean(axis=(0, 1)) - rest.mean(axis=(0, 1))).max()) > 0.02 or corner.std() > rest.std() + 0.02,
           "the Time test's picture has no logo in its bottom right corner")
    ctx.picture(job.output, "email_clip", "E-mail clip: Time test picture with the logo")
    return f"fits at {info['fitted']:.2f}, {EC.size_words(info['seconds'])}; Time test: {job.message}"


@line("queue.words", "The render queue says what it is doing", "0.2.322", requires=("import.crane",),
      what="Task 0445: adding a job says where it is, a second click adds no copy, every row names its quality and "
           "size, All scenes twice adds each scene once, a video can join a later start, − removes a job for good", order=1840)
def queue_words(ctx):
    import bpy

    from ...blender import queue, states
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check words", j.name, seconds=1.0, quality="draft")
    s.queue.clear()
    _check(bpy.ops.fresing.queue_add(kind="TEST", name=a.name, start=False) == {"FINISHED"}, "Time test was not added")
    _check("Added to 7 Render queue" in s.last_message, f"no word where the job went: {s.last_message}")
    bpy.ops.fresing.queue_add(kind="TEST", name=a.name, start=False)
    _check(len(s.queue) == 1, f"a second click added a copy ({len(s.queue)} jobs)")
    _check(s.last_message.startswith("Already in the queue (place 1)"), f"the second click said: {s.last_message}")
    row = queue.row_words(scene, s.queue[0])
    _check(row.endswith("p · next"), f"the row does not name its size and place: {row}")
    _check(" × " in queue.job_facts(scene, s.queue[0]), "the box does not name the size")
    for name in ("PC check A", "PC check B"):
        states.save_shot(scene, name)
    bpy.ops.fresing.queue_add(kind="ALL_SHOTS")
    n = len(s.queue)
    bpy.ops.fresing.queue_add(kind="ALL_SHOTS")
    _check(len(s.queue) == n, "All scenes pressed twice added the scenes twice")
    try:
        _check(bpy.ops.fresing.queue_start_later(seconds=3600) == {"FINISHED"}, "Start later did not take")
        bpy.ops.fresing.queue_add(kind="ANIMATION", name=a.name, start=True, when="LATER")
        _check(not queue.is_running(scene) and queue.delay_pending(), "the video did not wait for the later start")
        _check("starts with the others at" in s.last_message, f"no word about the later start: {s.last_message}")
    finally:
        queue.cancel_delay()
    s.queue_index = len(s.queue) - 1
    bpy.ops.fresing.queue_remove()
    queue.sync(scene)
    _check(len(s.queue) == n, "− did not take the job out")
    return f"{len(s.queue)} jobs, row: {row}"


@line("queue.stop_one", "Stop now stops only the running job; its first picture says how far it is", "0.2.670",
      requires=("import.crane",),
      what="Task 0852g: a film and a picture wait; Start queue, and while the film's first picture renders its row says "
           "'picture 1'; Stop now stops the film, the picture stays waiting; Start queue renders the picture and leaves "
           "the film out; Render again makes the film wait once more", order=1845)
def queue_stop_one(ctx):
    import time

    import bpy

    from ...blender import queue
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    _small_output(s)
    a = _short_animation(scene, "PC check stop", _boom_joint(scene).name, seconds=2.0, quality="draft")
    s.queue.clear()
    queue.add_job(scene, "ANIMATION", animation=a.name, quality="draft")
    queue.add_job(scene, "STILL", quality="draft")
    film, still = (j.job_id for j in s.queue)

    def job(jid):
        return next(j for j in s.queue if j.job_id == jid)

    time.sleep(1.05)                                      # (a run's folder is named by the second)
    queue.start(bpy.context)
    t0, row = time.monotonic(), ""
    while time.monotonic() - t0 < 300 and queue.is_running(scene):
        queue.sync(scene)
        row = queue.state_words(scene, job(film))
        if job(film).status == "RUNNING" and row != "starting":
            break
        time.sleep(0.1)
    ctx.metric("to the first picture", time.monotonic() - t0, "s")
    _check(row.startswith("picture 1") or job(film).progress > 0, f"the film's row says '{row}': {job(film).message}")
    queue.kill(scene)
    got = (job(film).status, job(still).status)
    _check(got == ("STOPPED", "WAITING"), f"after Stop now the film and the picture are {got}")
    _check("1 stopped job is left out" in queue.left_out_words(scene), f"no word: '{queue.left_out_words(scene)}'")
    time.sleep(1.05)
    queue.start(bpy.context)
    _wait_queue(scene, 10)
    got = (job(film).status, job(still).status)
    _check(got == ("STOPPED", "DONE"), f"after Start queue the film and the picture are {got}: {job(still).message}")
    _check(queue.again(scene, film) and job(film).status == "WAITING", "Render again did not take the film back")
    s.queue.clear()
    return f"row while it rendered: {row}"


@line("render.pace", "Graphics card while rendering: rests, quiet hours, temperature", "0.2.435",
      what="Task 0567: a fake nvidia-smi and a fake clock – a 3-frame queue job at 50 % load rests about as long as "
           "it renders, quiet hours switch the limits by themselves, the temperature wait ends 3 °C under the "
           "maximum, no card is one note and never an error, the end of the queue only writes a log line off Windows", order=1850)
def render_pace(ctx):
    import sys
    import tempfile
    import time

    from ...blender import queue
    from ...core import render_pace as RP

    # the fake card: a small program printing what nvidia-smi prints
    folder = tempfile.mkdtemp(prefix="pccheck_pace_")
    fake = os.path.join(folder, "nvidia_smi.py")
    with open(fake, "w", encoding="utf-8") as fh:
        fh.write("print('71, 98, 310.5')\n")
    old = os.environ.get("FRESING_FAKE_NVIDIA_SMI")
    os.environ["FRESING_FAKE_NVIDIA_SMI"] = fake
    try:
        card = RP.read_gpu()
    finally:
        if old is None:
            os.environ.pop("FRESING_FAKE_NVIDIA_SMI", None)
        else:
            os.environ["FRESING_FAKE_NVIDIA_SMI"] = old
    _check(card is not None and card["temp"] == 71.0, f"the fake nvidia-smi was not read: {card} ({sys.executable})")

    t = {"now": time.mktime((2026, 12, 15, 12, 0, 0, 0, 0, -1)), "slept": 0.0}

    def clock():
        return t["now"]

    def sleep(s):
        t["now"] += s
        t["slept"] += s

    said = []
    io = dict(queue.PACE_IO)
    queue.PACE_IO.update(clock=clock, sleep=sleep, gpu=lambda: None)
    try:
        # a 3-frame job at 50 %: each frame 20 s, a rest after the first two (none after the last)
        p = queue.pacer_for({"pace": RP.job_value({"load": 50})}, lambda pct, msg: said.append(msg), lambda: False)
        _check(p is not None, "a job at 50 % got no pacer")
        busy = 0.0
        for i in range(3):
            p.guard()
            t["now"] += 20.0
            busy += 20.0
            if i < 2:
                p.after_frame(20.0)
        _check(abs(t["slept"] - 40.0) < 0.5, f"50 % rested {t['slept']:.1f} s after two frames of 20 s (expected 40)")
        _check(any("resting – 50 % load" in m for m in said), f"the status line did not say why it rests: {said}")
        _check(queue.pacer_for({"pace": RP.job_value({})}, None, None) is None, "a full-speed job got rests")
        _check(queue.pacer_for({}, None, None) is None, "a job of an older app (no limits) got rests")
        # quiet hours 22:00–07:00 at 60 % / 75 °C, by day 100 %
        night = RP.job_value({"load": 100, "quiet_on": True, "quiet_load": 60, "quiet_max_temp": 75})
        day = RP.limits_at(night, time.mktime((2026, 12, 15, 21, 59, 0, 0, 0, -1)))
        late = RP.limits_at(night, time.mktime((2026, 12, 15, 23, 30, 0, 0, 0, -1)))
        morning = RP.limits_at(night, time.mktime((2026, 12, 16, 7, 0, 0, 0, 0, -1)))
        _check(day == (100, 0) and late == (60, 75) and morning == (100, 0),
               f"quiet hours did not switch: 21:59 {day}, 23:30 {late}, 07:00 {morning}")
        # the temperature wait: 84 °C with a maximum of 80 → goes on at 77 °C or cooler
        temps = iter([84.0, 82.0, 79.0, 77.0, 70.0])
        t["slept"] = 0.0
        p = RP.Pacer({"max_temp": 80}, clock=clock, sleep=sleep, log=lambda s: None,
                     gpu=lambda: {"temp": next(temps, 60.0)})
        p.guard()
        _check(p.cools == 1 and abs(t["slept"] - 30.0) < 0.5,
               f"the temperature wait did not end at 77 °C ({p.cools} waits, {t['slept']:.0f} s)")
        notes = []
        p = RP.Pacer({"max_temp": 75}, clock=clock, sleep=sleep, gpu=lambda: None, log=notes.append)
        p.guard()
        p.guard()
        _check(len(notes) == 1 and RP.NO_GPU_WORDS in notes[0], f"no card did not give one note: {notes}")
    finally:
        queue.PACE_IO.clear()
        queue.PACE_IO.update(io)
    # the end of the queue: off Windows only a log line
    log = []
    if sys.platform != "win32":
        got = RP.end_queue("shutdown", lambda: False, log=log.append)
        _check(got == "would shutdown", f"the end of the queue did {got!r} off Windows")
    cmd = RP.shutdown_command()
    _check("/f" not in cmd and cmd[cmd.index("/t") + 1] == "0",
           f"the shut-down would force programs to close (Windows takes /t above 0 as /f): {cmd}")
    ctx.metric("rest at 50 %", 40.0, "s")
    return f"card {card['temp']:.0f} °C read; 3 frames of 20 s at 50 %: 40 s rest; 84 °C waited 30 s"


@line("queue.safe_end", "When the queue is done: unsaved work in a Fresing Render window keeps the PC on", "0.2.547",
      what="Task 0703 (0668 H 1): each open Fresing Render window keeps a small note beside the PC queue; a window "
           "with unsaved work keeps the PC on (the shut-down is never asked for, the reason is said), one that only "
           "renders keeps it on before sleep too, and a window that is gone no longer counts. Nothing is shut down "
           "here: the command is caught", order=1855)
def queue_safe_end(ctx):
    import tempfile

    from ...blender import queue
    from ...core import render_pace as RP
    folder = tempfile.mkdtemp(prefix="fresing_open_apps_")
    pid = os.getpid()
    alive = lambda p: p == pid                                              # noqa: E731
    _check(RP.write_app_note(folder, pid, dirty=True, project="C:/Work/crane.blend"),
           "the window's note could not be written beside the queue")
    why = RP.open_apps_keep_on(folder, "shutdown", alive)
    _check("unsaved work" in why and "crane.blend" in why, f"unsaved work did not keep the PC on: {why!r}")
    _check(RP.open_apps_keep_on(folder, "sleep", alive) == "", "unsaved work kept the PC from sleeping")
    ran, log, t = [], [], {"now": 0.0}

    def wait(secs):                                                     # a fake clock: the warning takes no time
        t["now"] += secs
    got = RP.end_queue("shutdown", lambda: False, log=log.append, clock=lambda: t["now"], sleep=wait,
                       windows=True, run=lambda cmd: ran.append(cmd) or True,
                       keep_on=lambda: RP.open_apps_keep_on(folder, "shutdown", alive))
    _check(got == "kept on" and not ran, f"the PC would have shut down with unsaved work open ({got}, {ran})")
    _check(any("stays on" in x for x in log), f"the log does not say why the PC stayed on: {log}")
    RP.write_app_note(folder, pid, dirty=False, busy="a bake")
    _check("busy" in RP.open_apps_keep_on(folder, "sleep", alive), "a busy window did not keep the PC awake")
    RP.write_app_note(folder, pid, dirty=False)
    got = RP.end_queue("shutdown", lambda: False, log=log.append, clock=lambda: t["now"], sleep=wait,
                       windows=True, run=lambda cmd: ran.append(cmd) or True,
                       keep_on=lambda: RP.open_apps_keep_on(folder, "shutdown", alive))
    _check(got == "shutdown" and len(ran) == 1, f"with everything saved the shut-down was not asked for ({got})")
    RP.write_app_note(folder, pid + 1, dirty=True)                         # a window that is gone
    _check(RP.open_apps_keep_on(folder, "shutdown", alive) == "", "a closed window still kept the PC on")
    _check(not os.path.exists(RP.app_note_path(folder, pid + 1)), "a closed window's note was not cleared")
    if queue.pc_mode():
        own = RP.app_note_path(queue.apps_dir(), pid)
        _check(os.path.exists(own) or queue.note_app(force=True), "this window has no note beside the PC queue")
    return "unsaved work kept the PC on, a busy window kept it awake, a closed window did not count"


@line("queue.one_queue", "One render queue for the PC: two projects, the start kept, a deleted project fails alone",
      "0.2.378", requires=("import.crane",),
      what="Task 0515 (user tests V9): a picture added in project Alpha and one in Beta wait in one list, each row "
           "named after its project; a later start set in Beta is kept when Alpha is opened; Beta's file is deleted "
           "before its turn: Start queue renders Alpha's picture and Beta's job fails with one plain line. Task "
           "0551a: the queue's file cut off in the middle (a write that never ended) still reads both jobs from its "
           "backup copy, and the next job added keeps them", order=1860)
def queue_one_queue(ctx):
    import bpy

    from ...blender import queue
    from ...core import queue_store as qs
    folder = os.path.join(ctx.work, "one_queue")
    os.makedirs(folder, exist_ok=True)
    queue.use_store(os.path.join(folder, "pc_queue", "queue.json"))
    try:
        scene = ctx.fresh(CRANE_A)
        _small_output(scene.fresing)
        alpha, beta = os.path.join(folder, "Alpha.blend"), os.path.join(folder, "Beta.blend")
        bpy.ops.wm.save_as_mainfile(filepath=alpha)
        queue.on_load(bpy.context.scene)
        scene = bpy.context.scene
        queue.add_job(scene, "STILL", quality="draft")
        _check(queue.snapshot(scene), "no copy of Alpha was made when its job was added")
        bpy.ops.wm.save_mainfile()
        scene = ctx.fresh(CRANE_A)                            # another project (task 0551a: Save As would take
        _small_output(scene.fresing)                          # Alpha's jobs along to its new name)
        bpy.ops.wm.save_as_mainfile(filepath=beta)
        queue.on_load(bpy.context.scene)
        scene = bpy.context.scene
        queue.add_job(scene, "STILL", quality="draft")
        names = [queue.project_label(j) for j in scene.fresing.queue]
        _check(names == ["Alpha", "Beta"], f"the list names the projects {names}, not Alpha and Beta")
        _check(queue.several_projects(scene), "the list does not see two projects")
        queue.schedule(scene, 3600)
        bpy.ops.wm.save_mainfile()
        bpy.ops.wm.open_mainfile(filepath=alpha)
        scene = bpy.context.scene
        _check(queue.delay_pending(), "opening Alpha cancelled the later start set in Beta")
        _check(len(scene.fresing.queue) == 2, f"Alpha's list shows {len(scene.fresing.queue)} jobs, not both")
        queue.cancel_delay()
        os.remove(beta)
        t0 = time.time()
        queue.start(bpy.context)
        _wait_queue(scene, 10)
        queue.refresh(scene)
        got = [(queue.project_label(j), j.status) for j in scene.fresing.queue]
        _check(got == [("Alpha", "DONE"), ("Beta", "FAILED")], f"after the queue: {got}")
        _check("moved or deleted before its turn" in scene.fresing.queue[1].message,
               f"Beta's job says: {scene.fresing.queue[1].message}")
        ctx.metric("two-project queue", time.time() - t0, "s")
        stored = sorted(j["status"] for j in qs.read(queue.store_path())["jobs"])
        _check(stored == ["DONE", "FAILED"], f"the PC queue's file holds {stored}")
        path = queue.store_path()                          # task 0551a: a broken file never reads as empty
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text[:len(text) // 2])
        got = sorted(j["status"] for j in qs.read(path)["jobs"])
        _check(got == ["DONE", "FAILED"], f"a cut-off queue file reads {got}, not the two jobs from its backup")
        queue.add_job(scene, "STILL", quality="draft")
        got = len(qs.read(path)["jobs"])
        _check(got == 3, f"after a job was added to a cut-off queue file it holds {got} jobs, not 3")
        return "Alpha rendered, Beta failed alone; the later start was kept; a cut-off queue file lost no job"
    finally:
        queue.cancel_delay()
        queue.use_store("", pc=None)


@line("queue.server", "Render on a server of your own: set up, words when it is not there, a picture there and back", "0.2.689",
      requires=("import.crane",),
      what="Task 0878b: a small render server is started on this PC, reachable from this PC only, in the check's own folder "
           "(your own server and key are not touched). A wrong key is said in words; the right one says how many graphics "
           "cards it has and that it has this version of the app; with Render on: The server a picture of the crane goes "
           "there, is rendered by a second copy of the app and comes back, and nothing of it stays there; switched off it "
           "is said in words; Remove deletes the key", order=1865)
def queue_server(ctx):
    import json
    import subprocess

    import bpy

    from ...blender import ops_server, queue, server_link
    from ...core import server_words as SW
    if not server_link._online():
        return "Blender may not go online on this PC, so nothing can be sent: not tried"
    folder = os.path.join(ctx.work, "render_server")
    root, apps = os.path.join(folder, "server"), os.path.join(folder, "apps.json")
    os.makedirs(root, exist_ok=True)
    python, tool = server_link._program()
    here = os.path.dirname(tool)
    receiver = [python, "-u", os.path.join(here, "receiver.py"), "--root", root]
    with open(apps, "w", encoding="utf-8") as fh:
        json.dump({ops_server.app_version(): {
            "package": __package__.split(".pccheck")[0], "blender": bpy.app.version_string,
            "command": [bpy.app.binary_path, "--background", "--disable-autoexec", "--python", os.path.join(here, "card.py"),
                        "--"]}}, fh)
    quiet = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0), "text": True, "encoding": "utf-8"}
    key = subprocess.run([*receiver, "--new-key", "check"], capture_output=True, check=True, timeout=60, **quiet).stdout.strip()
    before = os.environ.get("FRESING_SERVER_FILE")
    os.environ["FRESING_SERVER_FILE"] = os.path.join(folder, "fresing_server.json")
    queue.use_store(os.path.join(folder, "pc_queue", "queue.json"))
    log = open(os.path.join(folder, "server.log"), "ab")
    server = subprocess.Popen([*receiver, "--cards", "1", "--apps", apps, "--port", "0", "--keep-free", "0"],
                              stdout=subprocess.PIPE, stderr=log, **quiet)

    def says():
        return SW.hello_lines(server_link.hello(), ops_server.app_version(), bpy.app.version_string)
    try:
        said = server.stdout.readline()
        _check("port " in said, f"the server did not start: {said.strip() or 'no word'}")
        address = f"127.0.0.1:{int(said.split('port ')[1].split(',')[0])}"
        server_link.save(address, "a-wrong-key")
        ok, words = says()
        _check(not ok and "does not know this PC's key" in words[0], f"a wrong key: {words}")
        server_link.save(address, key)
        ok, words = says()
        _check(ok and "1 graphics card" in words[0] and "your version" in words[1], f"the right key: {words}")
        did = "; no picture (this Blender has no program of its own)"
        if bpy.app.binary_path and os.path.isfile(bpy.app.binary_path):
            scene = ctx.fresh(CRANE_A)
            _small_output(scene.fresing)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "Crane.blend"))
            scene = bpy.context.scene
            queue.on_load(scene)
            server_link.set_on(True)
            job = queue.add_job(scene, "STILL", quality="draft")
            t0 = time.time()
            queue.start(bpy.context)
            _check(ops_server.server_runs(scene), "Start queue did not send it to the server")
            _wait_queue(scene, 5)
            queue.refresh(scene)
            job = scene.fresing.queue[0]
            _check(job.status == "DONE" and os.path.isfile(job.output), f"the picture: {job.status} – {job.message}")
            ctx.metric("a picture there and back", time.time() - t0, "s")
            runs = os.path.join(root, "users", "check", "runs")
            _check(not os.path.isdir(runs) or not os.listdir(runs), "the finished render is still on the server")
            did = "; a picture went there and came back"
        server.kill()
        server.wait(30)
        ok, off = says()
        _check(not ok and "does not answer" in off[0], f"a server that is off: {off}")
        server_link.forget()
        _check(not server_link.is_set_up() and not os.path.exists(server_link.state_path()), "Remove left the key there")
        return words[0] + did
    finally:
        if server.poll() is None:
            server.kill()
            server.wait(30)
        server.stdout.close()
        log.close()
        queue.use_store("", pc=None)
        if before is None:
            os.environ.pop("FRESING_SERVER_FILE", None)
        else:
            os.environ["FRESING_SERVER_FILE"] = before


@line("anim.bars", "Steps as bars on the time line: drag, stretch, scrub one step", "0.2.401",
      what="Task 0480d: the animation's steps as bars on the time line, packed into rows; the second step dragged "
           "later, the first made longer, both built again at once with your own key carried along; a G-code step's "
           "length refused in words; the scrub of the first step holds the camera step beside it still; 30 bars "
           "laid out in well under 2 ms", order=2510)
def anim_bars(ctx):
    import time

    import bpy

    from ...blender import anim_bars as bars, animation, build, joints, ops_anim_bars, tour
    from ...core import anim_bars as core
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Bars", "25", 0.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    tour._joint_step(a, "Boom", 0.0, 2.0, math.radians(30))         # 0: the lift, 0–2 s
    ride = a.blocks.add()                                            # 1: a camera riding on the boom beside it
    ride.kind, ride.camera_mode, ride.cam_blend = "CAMERA", "RIDE", 0.0
    ride.target_uid, ride.target_name = tour._ob(scene, "BOOM")[build.PROP_UID], "BOOM"
    ride.start_rule, ride.length_rule = "WITH", "SAME"
    back = tour._joint_step(a, "Boom", 0.0, 2.0, 0.0)               # 2: the boom down again, after the lift
    back.start_rule = "AFTER"
    animation.resolve_times(a)
    lay = core.lay_out(bars.bars_of(scene, a), lambda t: 40 + 50 * t, 71.0)
    _check(lay.rows == 2 and not lay.hidden and len(lay.placed) == 3, f"{lay.rows} rows, {lay.hidden} left out")
    animation.bake(scene, a)
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    k = fc.keyframe_points[1]                         # the top of the lift (frame 51), changed by hand
    mine = k.co[1] - 0.05
    k.co[1] = k.handle_left[1] = k.handle_right[1] = mine
    d = ops_anim_bars.Drag(scene, a, 0, core.END, 50.0)
    d.to(24.0)                                        # the lift 12 frames longer
    text, _changed = d.finish()
    _check(abs(a.blocks[0].duration - 2.48) < 1e-6 and abs(a.blocks[1].duration - 2.48) < 1e-6,
           f"the lift lasts {a.blocks[0].duration} s, the camera beside it {a.blocks[1].duration} s")
    _check("built again" in text, f"not built again: {text}")
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    top = [kp.co[:] for kp in fc.keyframe_points if abs(kp.co[1] - mine) < 1e-4]
    _check(top and abs(top[0][0] - 63.0) < 1e-6, f"your own key at the top did not go along to frame 63: "
           f"{[tuple(kp.co) for kp in fc.keyframe_points]}")
    d = ops_anim_bars.Drag(scene, a, 2, core.BODY, 50.0)
    d.to(24.0)                                        # the way down 12 frames later
    text, _changed = d.finish()
    _check(abs(a.blocks[2].start - 2.96) < 1e-6 and a.blocks[2].start_rule == "AT", f"the dragged step: "
           f"{a.blocks[2].start} s, '{a.blocks[2].start_rule}' ({text})")
    g = a.blocks.add()
    g.kind = "GCODE"
    d = ops_anim_bars.Drag(scene, a, len(a.blocks) - 1, core.END, 50.0)
    _check(d.problem.startswith("A G-code step lasts as its program"), f"the G-code step's end: '{d.problem}'")
    d.cancel()
    a.blocks.remove(len(a.blocks) - 1)
    animation.bake(scene, a)
    cam = bpy.data.objects[animation.ANIM_CAMERA]
    sc = bars.Scrub(scene, a, 0)                      # the lift alone: the camera riding beside it stays put
    _check(sc.mode == "motion", f"the scrub shows the plain frame ({sc.mode})")
    sc.show(sc.first)
    at = cam.matrix_world.copy()
    sc.show(sc.last)
    up = math.degrees(joints.get_value(j))
    moved_mm = (cam.matrix_world.translation - at.translation).length * 1000
    _check(moved_mm < 0.01, f"the camera moved {moved_mm:.2f} mm while only the lift was scrubbed")
    _check(up > 20.0, f"the boom is at {up:.1f}° at the lift's end")
    sc.end(keep=False)
    many = [core.Bar(i, i * 0.5, 1.0, f"Step {i}") for i in range(30)]
    t0 = time.perf_counter()
    for _ in range(100):
        core.lay_out(many, lambda t: 40 + 50 * t, 71.0)
    ms = (time.perf_counter() - t0) * 10
    ctx.metric("anim.bars layout of 30 steps", ms, "ms")
    _check(ms < 2.0, f"30 bars took {ms:.2f} ms to lay out")
    return f"3 bars in 2 rows; moved, stretched and built again with your key kept; G-code length refused; " \
           f"scrub held the camera; 30 bars {ms:.3f} ms"


@line("anim.key_bars", "Keys on the time line: poses dragged, copied, taken off", "0.2.660",
      what="Task 0856c: the time line drawn as States; a pose's key dragged (nothing written before the release), stopped by "
           "its neighbour, put down once more with Ctrl, taken off again; built, the crane stands in each pose at its "
           "key; 60 keys laid out in well under 2 ms", order=2515)
def anim_key_bars(ctx):
    import time

    from ...blender import anim_bars as bars, animation, joints, key_states, ops_anim_bars, states
    from ...core import anim_bars as core
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    poses = {"Down": 0.0, "Half": 0.25, "Up": 0.5}
    for name, v in poses.items():
        joints.set_value(j, v)
        states.save_pose(scene, name)
    joints.set_value(j, 0.0)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Keys", "25", 0.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    scene.fresing.bars_view = "STATES"
    for name, t in (("Up", 2.0), ("Half", 4.0), ("Down", 6.0)):
        got = key_states.drop(scene, a, key_states.pose(name), t)
        _check(got.ok, f"'{name}' did not go on the time line: {got.refused}")
    animation.bake(scene, a)

    def drag(index, to, copy=False):
        at = a.blocks[index].start + a.blocks[index].duration
        d = ops_anim_bars.KeyDrag(scene, a, index, core.KEY, at, 50.0)
        d.to(to, copy=copy)
        _check(abs(a.blocks[index].start + a.blocks[index].duration - at) < 1e-6, "a drag wrote before its release")
        return d.finish()[0]

    def ends():
        return sorted((b.pose, round(b.start + b.duration, 2)) for b in a.blocks)
    text = drag(1, 5.0)
    _check(ends() == [("Down", 6.0), ("Half", 5.0), ("Up", 2.0)] and "built again" in text, f"{ends()}: {text}")
    drag(1, 9.0)
    _check(("Half", 5.96) in ends(), f"dragged past its neighbour: {ends()}")
    drag(1, 5.0)
    drag(0, 3.0, copy=True)
    _check(ends() == [("Down", 6.0), ("Half", 5.0), ("Up", 2.0), ("Up", 3.0)], f"Ctrl + drag: {ends()}")
    for b in a.blocks:
        scene.frame_set(animation.frame_of(a, b.start + b.duration))
        v = joints.get_value(joints.find(scene, "Boom"))
        _check(abs(v - poses[b.pose]) < 1e-4, f"at the key '{b.pose}' the boom stands at {v:.4f} rad, not {poses[b.pose]}")
    said, gone = ops_anim_bars.remove_step(scene, a, a.blocks_index)
    _check(gone and len(a.blocks) == 3, f"X: {said}")
    names = list(poses)
    for i in range(57):
        key_states.drop(scene, a, key_states.pose(names[i % 3]), 7.0 + i)
    keys = bars.state_bars(scene, a)
    rows, hold = core.state_rows(keys, 20.0, 20.0), core.holds(keys, 70.0)
    best = 1.0
    for _ in range(10):
        t0 = time.perf_counter()
        lay = core.lay_out_states(keys, lambda t: 40.0 + 20.0 * t, 71.0, rows=rows, hold=hold)
        best = min(best, time.perf_counter() - t0)
    _check(len(lay.placed) == 60 and best < 0.004, f"{len(lay.placed)} keys laid out in {best * 1000:.2f} ms")
    ctx.metric("60 keys laid out", best * 1000, "ms")
    return f"three poses dragged, copied and taken off, each reached at its key; 60 keys laid out in {best * 1000:.2f} ms"


@line("anim.add_list", "Add to the animation: a film from plain clicks", "0.2.671",
      what="Task 0856b: four poses and two cameras put on the time line by the rows of the list in the left panel, no "
           "animation made before; built by itself, the crane stands in each pose at its moment; a refusal in words; the "
           "time line shows free room after the film", order=2517)
def anim_add_list(ctx):
    from ...blender import animation, cameras, joints, ops_key_states as K, states
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    poses = {"Down": 0.0, "Half": 0.25, "Up": 0.5, "Low": 0.1}
    for name, v in poses.items():
        joints.set_value(j, v)
        states.save_pose(scene, name)
    joints.set_value(j, 0.0)
    for name, way in (("Front", "ISO"), ("Side", "ISO_BACK")):
        cameras.add_camera(scene, way, name=name)
    rows = {(r.kind, r.name): r for g in K.groups(scene) for r in g.rows}
    clicks = (("POSE", "Up", 2.0), ("POSE", "Half", 4.0), ("POSE", "Low", 6.0), ("POSE", "Down", 8.0),
              ("CAMERA", "Front", 0.0), ("CAMERA", "Side", 4.0))
    for kind, name, t in clicks:
        _check((kind, name) in rows, f"'{name}' is not in the list")
        scene.frame_set(1 + round(t * 25))
        ok, text = K.add(scene, kind, name)
        _check(ok, f"'{name}' at {t:g} s: {text}")
    a = animation.active(scene)
    _check(len(scene.fresing.animations) == 1 and scene.fresing.anim_baked == a.name and not animation.is_stale(scene),
           "the film was not built by the clicks")
    for kind, name, t in clicks[:4]:
        scene.frame_set(animation.frame_of(a, t))
        v = joints.get_value(joints.find(scene, "Boom"))
        _check(abs(v - poses[name]) < 1e-4, f"at {t:g} s the boom stands at {v:.4f} rad, not {poses[name]}")
    ok, text = K.add(scene, "POSE", "Gone")
    a = animation.active(scene)
    _check(not ok and "not in the project" in text and len(a.blocks) == 6, f"a pose that is gone: {text!r}")
    first, last = animation.view_wanted((0, 0), scene.frame_start, scene.frame_end, False, 25)
    _check(last >= scene.frame_end * 1.2, f"the time line shows up to frame {last:.0f} of {scene.frame_end}: no free room")
    K.forget()
    return f"six clicks, no number typed: a film of {a.blocks[-1].start + a.blocks[-1].duration:g} s, each pose exact"


@line("anim.add_drag", "Rows of Add to the animation dragged onto the time line", "0.2.688",
      what="Task 0856d: four poses and two cameras dragged from the list to their moments make the same film as six clicks; "
           "nothing is written before the release; on a key the words say what goes; let go beside the time line nothing "
           "happens; a mouse move beside 60 keys", order=2519)
def anim_add_drag(ctx):
    from ...blender import anim_bars, animation, cameras, joints, key_states, ops_add_drag as D, ops_key_states as K, states
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    for name, v in (("Down", 0.0), ("Half", 0.25), ("Up", 0.5)):
        joints.set_value(j, v)
        states.save_pose(scene, name)
    joints.set_value(j, 0.0)
    for name, way in (("Front", "ISO"), ("Side", "ISO_BACK")):
        cameras.add_camera(scene, way, name=name)
    plan = (("POSE", "Up", 2.0), ("POSE", "Half", 4.0), ("CAMERA", "Front", 0.0), ("CAMERA", "Side", 4.0),
            ("HOME", "", 6.0), ("POSE", "Down", 5.0))

    def film():
        a = animation.active(scene)
        return [(b.kind, b.pose, b.camera and b.camera.name, round(b.start, 3), round(b.duration, 3)) for b in a.blocks]
    for kind, name, t in plan:
        ok, text = K.add(scene, kind, name, at=t)
        _check(ok, f"'{name or kind}' at {t:g} s: {text}")
    want = film()
    scene.fresing.animations.clear()
    for kind, name, t in plan:
        d = D.held(scene, (kind, name, ""), t)
        _check(d.ghost.ok and abs(d.at - t) < 1e-6, f"'{name or kind}' held at {t:g} s: {d.ghost.words}")
        ok, text = d.drop()
        _check(ok, f"'{name or kind}' let go at {t:g} s: {text}")
    _check(film() == want, f"the drags made {film()}, the clicks {want}")
    d = D.held(scene, ("POSE", "Down", ""), 2.0)
    _check("instead of Up" in d.ghost.words, f"held on the key of 'Up' it says {d.ghost.words!r}")
    d.leave()
    _check(d.drop() == (False, "") and anim_bars.STATE["ghost"] is None and film() == want, "let go beside the time line")
    a = animation.active(scene)
    with animation.growing():
        for i in range(60 - len(a.blocks)):
            key_states.drop(scene, a, key_states.pose(("Up", "Half", "Down")[i % 3]), 7.0 + i)
    line = D.Line(px_per_frame=1.0)
    d = D.held(scene, ("POSE", "Up", ""), 20.0, line)
    t0 = time.perf_counter()
    for i in range(50):
        d.over(line, line, line.x_of(20.0) + 13 * i, 100)
    ms = (time.perf_counter() - t0) / 50 * 1000
    d.leave()
    K.forget()
    ctx.metric("a mouse move beside 60 keys", ms, "ms")
    return f"six drags = six clicks; nothing written before the release; a mouse move beside 60 keys {ms:.1f} ms"


@line("anim.more_rows", "More rows on the time line: a row for everything in the film", "0.2.692",
      what="Task 0856f: a film with a pose, two cameras, two joints at the same time and a title card – on the app's low time "
           "line not all of it shows and a drag names the button; at the height More rows gives, every row stands there with "
           "its name, at 100, 125, 150 and 200 % text size and never over half the window", order=2516)
def anim_more_rows(ctx):
    from ...blender import anim_bars, animation, cameras, joints, ops_add_drag as D, ops_key_states as K, states
    from ...core import add_drag, anim_bars as core
    scene = ctx.fresh(CRANE_A)
    scene.fresing.bars_view = "STATES"
    j = _boom_joint(scene)
    joints.set_value(j, 0.5)
    states.save_pose(scene, "Up")
    joints.set_value(j, 0.0)
    for name, way in (("Front", "ISO"), ("Side", "ISO_BACK")):
        cameras.add_camera(scene, way, name=name)
    for kind, name, t in (("CAMERA", "Front", 0.0), ("POSE", "Up", 3.0), ("CAMERA", "Side", 3.0), ("TITLE", "", 0.0)):
        ok, text = K.add(scene, kind, name, at=t)
        _check(ok, f"'{name or kind}' at {t:g} s: {text}")
    a = animation.active(scene)
    for kind in ("SHOW", "JOINT", "MOTOR"):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = kind, j.name, 3.0, 2.0
    animation.resolve_times(a)
    bars = anim_bars.state_bars(scene, a)
    extras = anim_bars._extras(scene, a, bars)

    def x_of(t):
        return 40 + 175 * t
    low = core.lay_out_states(bars, x_of, core.LOW - 27, extras=extras)
    _check(low.hidden or low.unseen, "the low time line shows everything already")
    said = []
    for scale in (1.0, 1.25, 1.5, 2.0):
        rows = core.rows_wanted(bars, extras, True, 175.0, scale)
        high = core.more_height(rows, 27 * scale, 1440, scale)
        lay = core.lay_out_states(bars, x_of, high - 27 * scale, scale, extras=extras)
        _check(high <= 720 and not lay.hidden and not lay.unseen and lay.text,
               f"at {scale * 100:.0f} %: {high} px, {lay.hidden} steps and {lay.unseen} other things left out")
        said.append(f"{high} px at {scale * 100:.0f} %")
    for height, want in ((30, True), (253, False)):
        d = D.held(scene, ("POSE", "Up", ""), 8.0, D.Line(height=height))
        _check((add_drag.NO_ROOM in d.ghost.words) == want, f"held over a time line of {height} px it says {d.ghost.words!r}")
        d.leave()
    K.forget()
    return f"{rows} rows: " + ", ".join(said)


@line("anim.film_things", "Saved scenes, visibility sets, labels, cards and music on the time line", "0.2.681",
      what="Task 0856g: a saved scene put on the time line with one click – at its moment the crane stands in its pose, the "
           "camera at its place, the trolley hidden –, everything shown again, a label during one step, a picture card moved "
           "by a drag, the title card and music; a scene that cannot go there changes nothing", order=2518)
def anim_film_things(ctx):
    from ...blender import (anim_bars, animation, callouts, cameras, film_extras as X, joints, key_states, logic,
                            ops_key_states as K, states)
    from ...blender.tour_sets import crane as made
    from ...core import anim_bars as core
    scene = ctx.fresh(CRANE_A)
    s, j = scene.fresing, _boom_joint(scene)
    for name, way in (("Front", "ISO"), ("Side", "ISO_BACK")):
        cameras.add_camera(scene, way, name=name)
    trolley = next(o for o in scene.objects if o.name.startswith("TROLLEY.ASM"))
    joints.set_value(j, 0.4)
    logic.set_hidden_many([trolley], True)
    states.save_shot(scene, "Open")
    states.show_all(scene)
    joints.set_value(j, 0.0)
    scene.camera = scene.objects["Front"]
    for kind, name, t in (("SCENE", "Open", 3.0), ("SHOWN", "", 5.0), ("HOME", "", 7.0)):
        ok, text = K.add(scene, kind, name, at=t)
        _check(ok, f"{name or kind} at {t:g} s: {text}")
    a = animation.active(scene)
    parts = [o for o in trolley.children_recursive if o.type == "MESH"]
    side = scene.objects["Side"].matrix_world.translation.copy()
    for t, gone in ((2.9, False), (3.0, True), (5.0, False)):
        scene.frame_set(animation.frame_of(a, t))
        _check(all(o.hide_render == gone for o in parts), f"at {t:g} s the trolley is {'there' if gone else 'gone'}")
        if t == 3.0:
            v = joints.get_value(joints.find(scene, "Boom"))
            _check(abs(v - 0.4) < 1e-4, f"the boom stands at {v:.4f} rad, not 0.4")
            off = (scene.camera.matrix_world.translation - side).length
            _check(off < 1e-3, f"the camera is {off * 1000:.1f} mm beside the scene's")
    before = [(b.kind, b.start, b.duration) for b in a.blocks]
    _check(key_states.drop(scene, a, key_states.orbit(1.0, 2.0), 8.0).ok, "no orbit at 8 s")
    n = len(a.blocks)
    ok, text = K.add(scene, "SCENE", "Open", at=9.0)
    a = animation.active(scene)
    _check(not ok and "plays from" in text and len(a.blocks) == n, f"a scene inside an orbit: {text!r}")
    key_states.remove(scene, a, a.blocks_index)
    _check(sorted(before) == sorted((b.kind, b.start, b.duration) for b in a.blocks), "the film changed")

    callouts.add(scene, parts[0], parts[0].matrix_world.translation.copy(), "Trolley")
    ok, text = K.add(scene, "LABEL", "Trolley", "0", at=6.0)
    a = animation.active(scene)
    _check(ok and callouts.window_for(a, s.callouts[0]) is not None, f"a label during one step: {text}")
    c = a.cards.add()
    c.path, c.name = made._logo(os.path.join(ctx.work, "film_things.png")), "card"
    a.music_file = made._music(os.path.join(ctx.work, "film_things.wav"))
    for kind, more, t in (("CARD", "0", 1.0), ("TITLE", "", 0.0), ("MUSIC", "", 2.0)):
        ok, text = K.add(scene, kind, "", more, at=t)
        _check(ok, f"{kind}: {text}")
    a = animation.active(scene)
    c = a.cards[0]
    steps = anim_bars.state_bars(scene, a)
    seen = {b.kind: b for b in X.bars(scene, a, steps)}
    _check(set(seen) == {X.CARD, X.TITLE, X.MUSIC, X.LABEL}, f"beside the steps the time line has {sorted(seen)}")
    long = seen[X.MUSIC].duration
    _check(abs(long - 4.0) < 0.05, f"the 4 s of sound read as {long:.2f} s")
    drag = X.ExtraDrag(scene, a, core.Placed(seen[X.CARD], 0, 0, 1, 0, 1), core.BODY, 0.0, 50.0, 1.0, steps, {})
    drag.to(1.5)
    _check(c.start == 1.0, "the drag wrote before it was let go")
    drag.finish()
    _check(abs(c.start - 2.52) < 0.03, f"the card starts at {c.start:.2f} s, not 2.5")
    K.forget()
    return f"a scene, a set, a label, a card and music on a film of {animation.length_seconds(a):g} s; the scene whole or not at all"
