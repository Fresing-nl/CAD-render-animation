"""Test tour set "productvideo": Product video – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MOTION, SEQUENCE_UNIT, _animation, _check, _ob, _studio, _xv_make, _xv_view, stop, tour_set

PRODUCT_ANIM = "Product video"


def check_product_video(scene) -> str:
    """The one-click product video (task 0101): its steps are in order (turn round, a joint there and back, the
    take-apart and put-together) and Build gives no warning."""
    from .. import animation, product_video
    a = product_video.find_animation(scene)
    _check(a is not None, "no 'Product video' animation")
    if scene.fresing.anim_baked != a.name:
        res = animation.bake(scene, a)
        _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    kinds = [b.kind for b in a.blocks]
    _check(kinds[0] == "CAMERA" and a.blocks[0].camera_mode == "ORBIT", "it does not start with the turn round")
    _check(kinds.count("JOINT") == 2 and kinds.count("SEQUENCE") == 2, f"steps are {kinds}")
    _check(kinds.index("JOINT") < kinds.index("SEQUENCE"), "the take-apart comes before the motion")
    close = [b for b in a.blocks if b.kind == "CAMERA" and b.name.startswith("Close-up")]   # task 0129: picked
    _check(close and all(b.camera is not None for b in close), "no close-up the app picked")
    return f"{len(a.blocks)} steps, {len(close)} close-up, {animation.length_seconds(a):.0f} s without the cards"


@tour_set("productvideo", "Product video", "test_sequence.step", added="0.2.81", changed="0.2.444", order=310)
def build_productvideo(b: Build):
    from mathutils import Vector

    from .. import build as bld, joints, product_video
    sc = b.scene
    _studio(b)
    u = _ob(sc, SEQUENCE_UNIT)
    j = joints.create(sc, "ROTATE", [u], Vector((0.3, 0.0, 0.0)), Vector((0, 0, 1)), name="Turn unit")
    j.use_limits, j.rot_min, j.rot_max = True, -0.6, 0.6
    del bld
    sc.fresing.pv_seconds = "30"
    info = product_video.make(sc)
    a = info["animation"]
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    play_view_animation(b, u)          # task 0480f: an exploded view played by a step, then Back to CAD
    ready_made_animation(b, u)         # task 0480e: the + menu's ready-made groups


XV_PLAY = "Spindle opened up"           # task 0480f: the product set's exploded view (along the shaft, guessed)

XV_PLAY_ANIM = "Play an exploded view"


def play_view_animation(b: Build, unit):
    """Task 0480f: the spindle unit's exploded view played 0 → 100 % over 2 s, held 1 s, then Back to CAD."""
    from .. import xviews
    sc = b.scene
    v = _xv_make(sc, XV_PLAY, unit)
    # the guessed stack sends the lower bearing and the spacer down through the housing and the base plate: kept in
    # place (as a user would tick Keep in place), so the tour's animation has no clash (task 0067's rule)
    # and the cover's four screws, guessed below the cover, go out above it (an offset typed in the view's row)
    by = xviews.model(sc).by_uid
    plan = xviews.plan_of(sc, v)
    cover = next((off for uid, (off, _w) in plan.items() if uid in by and by[uid].get("fr_name") == "COVER"), None)
    for uid, (off, _why) in plan.items():
        if off.z < -1e-6:
            row = v.parts.add()
            row.uid, row.keep = uid, True
        elif cover is not None and uid in by and str(by[uid].get("fr_name", "")).startswith("ISO 4762"):
            row = v.parts.add()
            row.uid, row.offset = uid, (cover.x, cover.y, cover.z + 0.06)
    a = _animation(b, XV_PLAY_ANIM)
    a.tail = 0.5
    blk = a.blocks.add()
    blk.kind, blk.xview, blk.start, blk.duration, blk.easing = "XVIEW", v.name, 0.0, 2.0, "SMOOTH"
    back = a.blocks.add()
    back.kind, back.start, back.duration = "CAD", 3.0, 1.5
    return a


def check_play_view(scene) -> str:
    """At the end of Explode to view every piece stands where the view puts it at 100 %; only the view's pieces have
    keys; Back to CAD brings them home; Build gives no warning."""
    import numpy as np

    from .. import animation, xviews
    a = next((x for x in scene.fresing.animations if x.name == XV_PLAY_ANIM), None)
    _check(a is not None, f"no animation '{XV_PLAY_ANIM}'")
    _i, v = _xv_view(scene, XV_PLAY)
    if scene.fresing.anim_baked != a.name:
        res = animation.bake(scene, a)
        _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    p = xviews.plan_of(scene, v)
    by_uid = xviews.model(scene).by_uid
    moved = [by_uid[u] for u, (off, _w) in p.items() if u in by_uid and off.length > 1e-9]
    _check(len(moved) >= 3, f"only {len(moved)} pieces in the view")
    keep = scene.frame_current
    try:
        scene.frame_set(animation.frame_of(a, 2.0))
        far = 0.0
        for ob in moved:
            want = xviews.world_at(ob, p[xviews.uid_of(ob)][0], 1.0)
            far = max(far, float(np.abs(np.array(ob.matrix_world) - np.array(want)).max()))
        scene.frame_set(scene.frame_end)
        home = max(float(np.abs(np.array(ob.matrix_world) - np.array(xviews.world_at(ob, (0, 0, 0), 0.0))).max())
                   for ob in moved)
    finally:
        scene.frame_set(keep)
    _check(far < 1e-4, f"at the step's end a piece is {far * 1000:.2f} mm from the view's place")
    _check(home < 1e-5, f"Back to CAD left a piece {home * 1000:.3f} mm from home")
    return f"{len(moved)} pieces out to the view and home again (within {far * 1000:.3f} mm)"


READY_ANIM = "Ready-made steps"        # task 0480e


def ready_made_animation(b: Build, unit):
    """Task 0480e: three ready-made groups added by the + menu's buttons, one after another – the spindle unit taken
    apart, held and put together; the view 'Spindle opened up' exploded, held and back; once round with the camera."""
    import bpy

    from ...core import anim_presets as P
    sc = b.scene
    a = _animation(b, READY_ANIM)
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    for o in sc.objects:
        o.select_set(False)
    unit.select_set(True)
    bpy.context.view_layer.objects.active = unit
    for preset, view in ((P.APART, ""), (P.EXPLODE, XV_PLAY), (P.TURN, "")):
        if bpy.ops.fresing.anim_ready("EXEC_DEFAULT", preset=preset, view=view) != {"FINISHED"}:
            raise RuntimeError(f"{P.TITLES[preset]} did not run")
    unit.select_set(False)
    a.tail = 0.5
    return a


def check_ready_made(scene) -> str:
    """The three groups made 6 ordinary steps in order (2 Assembly sequence with a 2 s hold, 3 Explode to view, an
    Orbit 360°), each after the one before; at the hold the unit is apart, at the end every part is home; Build gives no
    warning."""
    import numpy as np

    from ...core import anim_presets as P
    from .. import animation
    a = next((x for x in scene.fresing.animations if x.name == READY_ANIM), None)
    _check(a is not None, f"no animation '{READY_ANIM}'")
    kinds = [b.kind for b in a.blocks]
    _check(kinds == ["SEQUENCE"] * 2 + ["XVIEW"] * 3 + ["CAMERA"], f"the steps are {kinds}")
    apart, back = a.blocks[0], a.blocks[1]
    _check(abs(back.start - animation.block_end(apart) - P.HOLD) < 1e-3, "no hold between apart and together")
    for x, y in zip(list(a.blocks)[1:], list(a.blocks)[2:]):
        _check(abs(y.start - animation.block_end(x)) < 1e-3, f"'{animation.block_label(y)}' does not follow the step above")
    if scene.fresing.anim_baked != a.name:
        res = animation.bake(scene, a)
        _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    parts = [o for o in scene.objects if o.get("fr_kind") == "part"]
    keep = scene.frame_current
    try:
        def at(t):
            scene.frame_set(animation.frame_of(a, t))
            return np.array([np.array(o.matrix_world) for o in parts])
        home = at(0.0)
        held = at(animation.block_end(apart) + P.HOLD / 2)
        scene.frame_set(scene.frame_end)
        end = np.array([np.array(o.matrix_world) for o in parts])
    finally:
        scene.frame_set(keep)
    out = float(np.abs(held - home).max())
    back_home = float(np.abs(end - home).max())
    _check(out > 0.01, "the unit is not apart during the hold")
    _check(back_home < 1e-5, f"at the end a part is {back_home * 1000:.3f} mm from home")
    return f"6 steps, {animation.length_seconds(a):.1f} s; apart in the hold, home again within {back_home * 1000:.4f} mm"


stop("productvideo", MOTION, "productvideo", "One-click product video",
     "6 Animation > Make a product video made a whole film from the project: one turn round the machine, the "
     "spindle unit's joint swinging out and back with the camera watching it, then the unit taken apart part by part "
     "and put together again, and at the end a close-up of the unit the app picked (no saved close-up camera). Title "
     "and end card come at render time.", where="6 Animation > Make a product video",
     since="0.2.81", animation=PRODUCT_ANIM, at=0.5, play=True, check=lambda scene: check_product_video(scene),
     auto="clip", changed="0.2.102", order=920)

stop("play_view", MOTION, "productvideo", "Play an exploded view",
     "The step 'Explode to Spindle opened up' plays the spindle unit's exploded view: the shaft, the pulley, the "
     "cover with its four screws above it, the nut and the upper bearing slide up out of the housing together and smoothly, over "
     "two seconds, to where the view puts them – the housing, the lower bearing and the spacer stay (Keep in place); a "
     "second later Back to CAD slides them home.",
     where="6 Animation (Add step > Explode to view)", since="0.2.392", animation=XV_PLAY_ANIM, at=0.4, play=True,
     check=lambda scene: check_play_view(scene), auto="clip", order=930)

stop("ready_made", MOTION, "productvideo", "Ready-made steps",
     "Three clicks in the + of 6 Animation (Ready-made) made this film: the spindle unit comes apart part by part, "
     "stays apart two seconds and goes together again; then the view 'Spindle opened up' slides out, holds and slides "
     "back; then the camera goes once round the unit at an even speed. Every step is an ordinary one in the list.",
     where="6 Animation (+ > Ready-made)", since="0.2.444", animation=READY_ANIM, at=0.3, play=True,
     check=lambda scene: check_ready_made(scene), auto="clip", order=940)
