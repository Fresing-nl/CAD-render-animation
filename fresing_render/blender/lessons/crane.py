"""The crane lesson (task 0230; written out in study 0123): the test crane from the plain import to a video;
task 0309 added a lead motion, task 0754 Find joints….

Each step's ``do`` is the button's own call (``bpy.ops.fresing.…``), or for a click on the model the function the
click ends in (the boom's pin → ``tour._boom_joint``). The test tour's crane set (the hub) runs these steps first
(``tour.build_crane``), then its own extra shots: View, Show me and Build it yourself make the same project.
"""

from __future__ import annotations

import math

import bpy

from .. import lead_motions
from ..lesson import Lesson, Step, import_model, lesson, own_jobs, read_step, seen

BOOM_UP = math.radians(35)
SCENE = "Hero view"               # the saved scene the lesson makes (the tour adds its own "Tour view")
ANIM = "Boom up"
EXPLODED_VIEW = "Crane taken apart"   # the exploded view the lesson makes (= tour.XV_CRANE, task 0480c)


def _tour():
    from .. import tour
    return tour


def _find(scene) -> None:
    """Find joints… as its button does it, without the window: look, then show the arrows. Nothing is made."""
    from .. import auto_joints
    auto_joints.look(scene)
    if bpy.app.background:
        auto_joints.forget()
    else:
        auto_joints.show()


def _found(scene) -> bool:
    """It has looked at this project; also done once there are joints (a project opened again)."""
    from .. import auto_joints
    return auto_joints.looked(scene) or len(scene.fresing.joints) > 0


def _show_found(scene, t: float) -> None:
    from .. import auto_joints
    if t >= 1.0:
        auto_joints.forget()


def joint_on(scene, part: str, kind: str):
    """The joint of this kind that moves the part (by its name), or None."""
    for j in scene.fresing.joints:
        if j.kind == kind and any(m.obj is not None and m.obj.get("fr_name") == part for m in j.members):
            return j
    return None


def _wiggle(part: str, kind: str, amount: float):
    """Show me, after making a joint: it moves there and back once, so you see what it does."""
    def show(scene, t):
        from .. import joints
        j = joint_on(scene, part, kind)
        if j is not None:
            joints.set_value(j, amount * math.sin(math.pi * min(1.0, max(0.0, t))))
    return show


def _look_is(scene, look: str) -> bool:
    """The look was picked – a new project has the Product studio's light already (task 0855a); the button also sets the
    colour behind the machine, which nothing else does before this step."""
    from ...core import studio
    s = scene.fresing
    return studio.look_matches(look, s) and s.is_property_set("background_color")


def _cameras(scene) -> int:
    return sum(1 for o in scene.objects if o.get("fr_camera"))


def _anim(scene):
    s = scene.fresing
    return s.animations.get(ANIM) or (s.animations[0] if len(s.animations) else None)


def _mesh_centre(scene, part: str):
    """The world centre of a part's meshes (a subassembly: every mesh under it)."""
    from .. import lesson
    b = lesson.bounds(lesson._part_objects(lesson.part_names(scene, [part])))
    return None if b is None else b[0]


def lift(scene, j) -> float:
    """How fast the boom's middle goes up per radian of the joint's plus angle (m): > 0 = a plus angle lifts the boom
    (task 0446, B3 row 2 / pilot 1: a joint whose arrow pointed the other way swung the boom down through the base).
    The right-hand rule about the joint's arrow (checked against ``joints.set_value`` in tests/test_lessons.py)."""
    from mathutils import Matrix

    from .. import joints
    c = _mesh_centre(scene, "BOOM")
    if c is None or j is None:
        return 0.0
    o, d = joints.axis_world(j)
    if j.kind == "ROTATE":                              # judged in the CAD pose: the boom turned up past upright
        c = o + Matrix.Rotation(-joints.get_value(j), 3, d) @ (c - o)     # would turn the answer round
    return d.cross(c - o).z


def boom_up(scene) -> bool:
    """The boom's rotate joint is there and a plus angle lifts the boom."""
    return lift(scene, joint_on(scene, "BOOM.ASM", "ROTATE")) > 1e-3


def _boom_why(scene) -> str:
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    if j is not None and lift(scene, j) <= 1e-3:
        return (f"'{j.name}' turns the boom down with a plus angle: click Flip (beside Axis, 4 Motion > Joints > "
                "Set-up) to turn its arrow round – or Do it for me")
    return ""


def _boom(scene):
    """Do it for me: the joint through the boom's pin (as a click on it), or a joint the user made that turns the boom
    down flipped."""
    from .. import joints
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    if j is None:
        return _tour()._boom_joint(scene)
    if lift(scene, j) <= 1e-3:
        joints.flip(scene, j)
    return j


def boom_direction(scene):
    """The boom's long direction in the world, from its pin out to its tip (the BOOM mesh's longest side)."""
    from mathutils import Vector
    boom = _tour()._ob(scene, "BOOM")
    dims = boom.dimensions
    k = max(range(3), key=lambda i: dims[i])
    d = (boom.matrix_world.to_3x3() @ Vector([1.0 if i == k else 0.0 for i in range(3)])).normalized()
    pin = _mesh_centre(scene, "BOOM.PIN")
    c = _mesh_centre(scene, "BOOM")
    if pin is not None and c is not None and d.dot(c - pin) < 0:
        d = -d
    return d


def along_boom(scene, j) -> float:
    """cos of the angle between the trolley's slide and the boom (pin to tip): 1 = straight out along it."""
    from .. import joints
    if j is None:
        return 0.0
    return joints.axis_world(j)[1].dot(boom_direction(scene))


def trolley_out(scene) -> bool:
    """The trolley's slide joint is there and runs along the boom, out to its tip (pilot row 1: a joint made on the
    boom's top face pointed up and lifted the trolley off the boom)."""
    return along_boom(scene, joint_on(scene, "TROLLEY.ASM", "SLIDE")) > 0.98


def _trolley_why(scene) -> str:
    j = joint_on(scene, "TROLLEY.ASM", "SLIDE")
    if j is None:
        return ""
    a = along_boom(scene, j)
    if a < -0.98:
        return (f"'{j.name}' runs in towards the pin: click Flip (beside Axis, 4 Motion > Joints > Set-up) – or Do "
                "it for me")
    if a <= 0.98:
        return (f"'{j.name}' does not run along the boom: click the boom's flat end, at its tip (the eyedropper "
                "beside Axis, 4 Motion > Joints > Set-up) – or Do it for me")
    return ""


def _trolley(scene):
    """Do it for me: the trolley's slide along the boom; a slide the user made in another direction gets this one."""
    from .. import joints
    t = _tour()
    trolley = t._ob(scene, "TROLLEY.ASM")
    j = joint_on(scene, "TROLLEY.ASM", "SLIDE")
    if j is not None:
        if along_boom(scene, j) <= 0.98:
            joints.set_axis(scene, j, joints.axis_world(j)[0], boom_direction(scene))
        return j
    return joints.create(scene, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), boom_direction(scene),
                         base=t._ob(scene, "BOOM.ASM"), name="Trolley")


def _camera(scene):
    res = bpy.ops.fresing.camera_add(view="HIGH")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add camera returned {res}")


def _save(scene):
    res = bpy.ops.fresing.shot_save(name=SCENE)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Save scene returned {res}")


def _anim_starts(scene) -> bool:
    """An animation that starts from a saved scene (task 0766, helper B: the + left Start scene "As the model is
    now" while the card said it starts from the saved scene)."""
    return any(a.start_shot for a in scene.fresing.animations)


def _pick_scene(scene):
    """ready: the saved scene is the one in use, so the + starts the new animation from it (the + takes the scene in
    use; saving a scene does not put it in use – the real-app lesson test found the + left Start scene empty)."""
    s = scene.fresing
    if s.shots.get(SCENE) is not None and s.active_shot not in s.shots:
        s.active_shot = SCENE


def _anim_why(scene) -> str:
    if len(scene.fresing.animations) and not _anim_starts(scene):
        return f"Not yet: its Start scene reads As the model is now – pick '{SCENE}' there"
    return ""


def _animation(scene):
    s = scene.fresing
    if s.shots.get(SCENE) is not None:
        s.active_shot = SCENE                          # (the + starts the animation from the scene picked)
    res = bpy.ops.fresing.anim_add()
    if res != {"FINISHED"}:
        raise RuntimeError(f"New animation returned {res}")
    a = s.animations[s.animations_index]
    a.name = ANIM
    a.tail, a.fps = 0.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _step(scene):
    s = scene.fresing
    a = _anim(scene)
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    s.animations_index = list(s.animations).index(a)
    s.joints_index = list(s.joints).index(j)
    res = bpy.ops.fresing.block_add(kind="JOINT")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add step returned {res}")
    b = a.blocks[len(a.blocks) - 1]
    up = 1.0 if lift(scene, j) > 0 else -1.0           # the angle follows the joint's arrow: the boom goes UP
    b.start, b.duration, b.easing, b.use_from, b.to_angle = 0.0, 2.0, "SMOOTH", True, up * BOOM_UP
    b.name = "Boom goes up"


def _real_speed(scene) -> None:
    """Task 0856e: what typing 30 in the boom's Real speed does."""
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    if j is not None:
        scene.fresing.joints_index = list(scene.fresing.joints).index(j)
        j.real_turn = 30.0


def _has_speed(scene) -> bool:
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    return j is not None and j.real_turn > 0.0


def _has_joint_step(scene) -> bool:
    """A Move joint step on the boom's joint that lifts it (pilot row 1: a step on the trolley's joint counted)."""
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    if j is None:
        return False
    up = lift(scene, j)
    return any(b.kind == "JOINT" and b.joint == j.name and b.to_angle * up > 1e-4
               for a in scene.fresing.animations for b in a.blocks)


def _step_why(scene) -> str:
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    if j is None:
        return ""
    blocks = [b for a in scene.fresing.animations for b in a.blocks if b.kind == "JOINT"]
    if blocks and not any(b.joint == j.name for b in blocks):
        return f"the step moves another joint: pick '{j.name}' (the boom's) in the step"
    if any(b.joint == j.name for b in blocks):
        return "the step turns the boom down: give it a plus 35° (the boom's arrow decides which way is plus)"
    return ""


def _build(scene):
    s = scene.fresing
    a = _anim(scene)
    s.animations_index = list(s.animations).index(a)
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _other_camera(scene):
    """A camera the film does not start with: the import's own (the saved scene looks through the new one)."""
    from ..steps import camera
    a = _anim(scene)
    shot = scene.fresing.shots.get(a.start_shot) if a is not None else None
    first = shot.camera.name if shot is not None and shot.camera else (scene.camera.name if scene.camera else "")
    return next(c for c in camera._cameras(scene) if c.name != first)


def _fly(scene):
    """The playhead at the end of the boom's step, then a camera's row in Add to the animation (task 0856b)."""
    s = scene.fresing
    a = _anim(scene)
    s.animations_index = list(s.animations).index(a)
    scene.frame_set(1 + round(2.0 * int(a.fps)))
    res = bpy.ops.fresing.key_add(kind="CAMERA", name=_other_camera(scene).name)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add to the animation returned {res}")


def _flies(scene) -> bool:
    """A film with a move of the machine and a camera on its time line."""
    return any({"JOINT", "CAMERA"} <= {b.kind for b in a.blocks} for a in scene.fresing.animations)


def _root(scene):
    from .. import build
    return build.model_roots(scene)[:1]


def _explode(scene):
    """Task 0480c (O1): Explode in the Exploded views window – a view of the whole crane, then together again (the view
    stays in the project; the window shows it again)."""
    from .. import xviews
    res = bpy.ops.fresing.xv_explode()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Explode returned {res}")
    v = xviews.active_view(scene)
    v.name = EXPLODED_VIEW                            # (a double-click on its name in the window's list)
    xviews.reset(scene)                               # (Shown 0 %: together again for the next steps)
    from .. import states
    states.reset_pose(scene)                          # (Reset pose, as the step before 0480c: the joints at CAD, so
    #                                                    the lead motion's slider at 0 % does not take the Build off)


def _show_explode(scene, t):
    """Show me (pilot row 5: the explode must be seen): the view comes apart while the short move runs, then goes
    together again."""
    from .. import xviews
    if not scene.fresing.exploded_views:
        return
    if t >= 1.0:
        if _SHOWN.pop("explode", False):
            xviews.reset(scene)
    else:
        xviews.show(scene, min(1.0, 2.0 * t))
        _SHOWN["explode"] = True


_SHOWN: dict = {}


def _exploded_view(scene) -> bool:
    return len(scene.fresing.exploded_views) > 0


def _queue(scene):
    s = scene.fresing
    if s.shots.get(SCENE) is not None:
        s.shots_index = s.shots.find(SCENE)            # (the scene picked in the list)
    res = bpy.ops.fresing.queue_add(kind="SHOT")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add to queue returned {res}")


LEAD = "Boom up and out"           # the lead motion the lesson makes (task 0309)


def _lead(scene):
    """Edit lead motions…: a new lead motion, the boom and the trolley picked as its joints, their values typed, the
    stages ordered (the boom first, the trolley after it)."""
    s = scene.fresing
    for res in (bpy.ops.fresing.lead_new(),):
        if res != {"FINISHED"}:
            raise RuntimeError(f"New lead motion returned {res}")
    lm = s.lead_motions[s.lead_index]
    lm.name = LEAD
    lm.description = "The boom goes up, then the trolley runs out"
    for part, kind in (("BOOM.ASM", "ROTATE"), ("TROLLEY.ASM", "SLIDE")):
        s.lead_pick = joint_on(scene, part, kind).name
        res = bpy.ops.fresing.lead_row_add()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add joint returned {res}")
    boom, trolley = lm.rows[0], lm.rows[1]
    boom.v0_angle, boom.v1_angle, boom.stage = 0.0, BOOM_UP, 1
    trolley.v0_dist, trolley.v1_dist, trolley.stage = 0.0, 1.75, 2
    s.lead_overlap = 20.0
    res = bpy.ops.fresing.lead_stages()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Order by stages returned {res}")


def _lead_of(scene):
    """The lesson's lead motion: by its name, else the first one (Build it yourself: the user may name it otherwise)."""
    lms = scene.fresing.lead_motions
    return lms.get(LEAD) or (lms[0] if len(lms) else None)


def _has_lead(scene) -> bool:
    """Two rows in two stages (task 0766: both rows on stage 1 counted, the card says two stages)."""
    lm = _lead_of(scene)
    return lm is not None and len(lm.rows) >= 2 and len({r.stage for r in lm.rows}) >= 2


def _lead_why(scene) -> str:
    lm = _lead_of(scene)
    if lm is None or not len(lm.rows):
        return ""
    if len(lm.rows) < 2:
        return f"Not yet: the lead motion has {len(lm.rows)} of its 2 joints – add the boom's and the trolley's."
    if len({r.stage for r in lm.rows}) < 2:
        return "Not yet: both joints are in stage 1 – give the trolley's row stage 2 (its Stage field)."
    return ""


def _slide_lead(scene, t):
    """Show me: the new slider goes to 100 % and back once. Moving the model takes a built animation off (the app's
    rule): the step builds it again afterwards, so Show me leaves the same project as View (task 0766)."""
    lm = _lead_of(scene)
    if lm is None:
        return
    if t < 1.0 and "lead_built" not in _SHOWN:
        _SHOWN["lead_built"] = bool(scene.fresing.anim_baked)
    lm.position = 0.0 if t >= 1.0 else 100.0 * math.sin(math.pi * max(0.0, t))
    if t >= 1.0 and _SHOWN.pop("lead_built", False) and not scene.fresing.anim_baked:
        _build(scene)
        scene.fresing.last_message = ""


STOP = "Out"                     # the stop the lesson puts on its lead motion (task 0572d)
STOP_AT = 60.0


def _stop(scene):
    """The stop chip: a stop "Out" on the lesson's lead motion and the slider on it."""
    lm = _lead_of(scene)
    if lm is None:
        raise RuntimeError("Make the lead motion first (the step before)")
    if lm.stops.get(STOP) is None:
        st = lm.stops.add()
        st.name, st.at = STOP, STOP_AT
    # the chip's own operator also moves the model, which takes a built animation off (step 8's check): the lesson's
    # recipe puts the slider on the stop only, as View and Build it yourself must make one project
    lead_motions.set_position(lm, STOP_AT, move=False)


def _stop_of(lm):
    """The stop named Out (any case: the user types the name)."""
    return next((st for st in lm.stops if st.name.strip().lower() == STOP.lower()), None) if lm is not None else None


def _at_stop(scene) -> bool:
    lm = _lead_of(scene)
    st = _stop_of(lm)
    return st is not None and abs(lm.position - st.at) < 0.05


def _stop_why(scene) -> str:
    lm = _lead_of(scene)
    if lm is None or not len(lm.stops):
        return ""
    if _stop_of(lm) is None:
        return f"Not yet: no stop is named {STOP} – type {STOP} as the name of the stop you added."
    return f"Not yet: the slider is not at the stop – click the chip {STOP} under the slider in the Lead motions menu."


def _film_tab(scene):
    from .. import ui_review_film
    ui_review_film._open(bpy.context)


def _review(scene):
    """Review in the left panel: the Boom's card opened, Test move pressed, the card closed again."""
    from .. import review_marks as M
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    if j is None:
        raise RuntimeError("Make the boom's joint first (step 3)")
    M.refresh(scene)
    row = next(r for r in M.S["rows"] if r["kind"] == "joint" and r["name"] == j.name)
    for name, res in (("The card", bpy.ops.fresing.review_go("EXEC_DEFAULT", key=row["key"])),
                      ("Test move", bpy.ops.fresing.review_move("EXEC_DEFAULT"))):
        if res != {"FINISHED"}:
            raise RuntimeError(f"{name} returned {res}: {M.S['said']}")
    M.close()


def _reviewed(scene) -> bool:
    """A motion's Test move ran in this session. It leaves nothing in the project, that is the point of it: ``seen``
    keeps the step in the lesson's own marks, so a lesson saved half way goes on where it was."""
    from .. import review_marks as M
    return bool(M.MOVED)


def _show_review(scene, t):
    """Show me: the card opens over the model and its slider goes to the end and back once."""
    from .. import review_marks as M
    j = joint_on(scene, "BOOM.ASM", "ROTATE")
    if j is None:
        return
    if t >= 1.0:
        M.stop_move()
        M.close()
        return
    if not M.S["on"]:
        M.refresh(scene)
        row = next((r for r in M.S["rows"] if r["kind"] == "joint" and r["name"] == j.name), None)
        if row is None or not M.go(bpy.context, row["key"]) or M.start_move(scene):
            return
    mv = M.S["move"]
    if mv is not None:
        mv.to(mv.start + (mv.m["hi"] - mv.start) * math.sin(math.pi * max(0.0, t)))


CRANE = lesson(Lesson(
    "crane", "Crane: from the plain import to a video",
    "Light look, rotate and stacked joints, a camera, a saved scene, an animation, an exploded view, the render queue",
    [
        Step("import.step", "Import the model",
             "Import STEP… read the test crane. It stands still, every part in its CAD place.",
             more="After you pick the file its import settings show – each colour as paint or material; Continue "
                  "reads it. Draft is quick for trying things; Normal for pictures. A model update later keeps all "
                  "your work.",
             do=import_model("crane"), done=lambda sc: sc.fresing.model_count > 0),
        Step("looks.light_look", "Pick a light look",
             "Product studio sets the background, the light and the floor in one click.",
             more="The looks are starting points: every setting below them can still be changed. The look you picked "
                  "stays pressed while the settings match it.",
             do=lambda sc: _tour()._look("PRODUCT"), done=lambda sc: _look_is(sc, "PRODUCT")),
        Step("joints.find", "Let the app look for joints",
             "Find joints… reads the shapes of the parts and shows as arrows what can move: the boom's pin and the "
             "cylinder under it. Look at the list, then press Cancel.",
             more="Green arrow = ticked, yellow = ticked with a doubt, red = not ticked. Make the ticked would make them "
                  "in one go. In the next steps you make the joints by hand, so you know what a joint is.",
             parts=("BOOM.ASM", "BOOM.LUFF.PIN"), do=_find, done=_found, show=_show_found),
        Step("joints.rotate", "The boom turns: a rotate joint",
             "The boom is selected. Add rotate joint, then click the boom's pin: the boom turns about it.",
             more="A click on a hole or a shaft gives the axis through its centre. The boom must go up with a plus "
                  "angle: Flip turns the arrow round if it goes down – the lesson goes on only when it goes up. The "
                  "luffing cylinder under the boom follows it.",
             parts=("BOOM.ASM", "BOOM.PIN"), select=("BOOM.ASM",), do=_boom, done=boom_up, why=_boom_why,
             show=_wiggle("BOOM.ASM", "ROTATE", math.radians(25))),
        Step("joints.stack", "The trolley runs along the boom",
             "The trolley is selected. Add slide joint, then click the boom's flat end at its tip: a flat face "
             "gives the direction straight out of it – along the boom. The trolley rides on the boom's joint.",
             more="A click on the boom's top or side gives an axis across the boom: the trolley would leave it. A "
                  "joint added to a part that already moves with another joint sits on top of it (a stack); the "
                  "panel says so above the buttons before you click.",
             parts=("TROLLEY.ASM", "BOOM"), select=("TROLLEY.ASM",), do=_trolley, done=trolley_out, why=_trolley_why,
             show=_wiggle("TROLLEY.ASM", "SLIDE", 1.75)),
        Step("motion.review", "Check the motions: Review",
             "Open Review in the left panel and click Boom: its parts light up and its card opens over the model. "
             "Press Test move: the boom goes through its whole motion and back.",
             more="The list goes from the base outwards. Checked – next marks a motion and opens the next one; the "
                  "mark falls off by itself when the motion changes, and says why. Marks need a saved project.",
             parts=("BOOM.ASM",), do=_review, done=seen("crane.review", _reviewed), show=_show_review,
             point={"panel": "FRESING_PT_review", "button": "fresing.review_next_open"}),
        Step("scene.camera", "A camera view of your own",
             "The import made a first camera. Add one more: 3/4 hero, high.",
             more="Views: front, side, top, isometric and two 3/4 hero views; More has the rest. The camera frames "
                  "the whole model and becomes the active camera.",
             do=_camera, done=lambda sc: _cameras(sc) >= 2),
        Step("scene.save", "Save the scene",
             f"Save scene keeps the camera, the look, the pose and what is hidden, under a name ('{SCENE}').",
             more="A saved scene is a starting point for pictures and animations: Use scene puts it all back.",
             do=_save, done=lambda sc: len(sc.fresing.shots) > 0),
        Step("animation.add", "An animation",
             f"The + in 6 Animation makes an empty animation that starts from '{SCENE}', the scene you saved: "
             "its Start scene shows it.",
             more="An animation is a list of steps on a time line. Its start scene sets the camera and the look.",
             do=_animation, done=_anim_starts, why=_anim_why, ready=_pick_scene),
        Step("animation.joint_step", "A step: the boom goes up",
             "Add a step to the animation: Move joint, the boom from 0° to 35° in 2 seconds.",
             more="Steps that overlap in time play together: add a Trolley step at 0 s and both move at once.",
             parts=("BOOM.ASM",), do=_step, done=_has_joint_step, why=_step_why),
        Step("animation.build", "Build and play",
             "Build & play (top left) turns the steps into the time line and plays them: the boom goes up.",
             more="Build again after a change to the steps. Space plays and stops the animation in the view.",
             do=_build, done=lambda sc: bool(sc.fresing.anim_baked), play=True),
        Step("animation.add_list", "The camera flies along: one click",
             "Click in the frame numbers of the time line at the end of the film: the playhead stands there. Open Add "
             "to the animation in the left panel and click the camera Iso front-right: the film now flies to it.",
             more="You say what is reached and when; the way there is worked out. Saved poses and exploded views stand "
                  "in the same list. A row can also be dragged onto the time line; a right click there, Add here, does the "
                  "same at the mouse.",
             do=_fly, done=_flies, play=True,
             point={"panel": "FRESING_PT_add_list", "button": "fresing.key_add", "text": "Iso front-right"}),
        Step("poses.exploded_views", "An exploded view",
             "Fresing > Exploded views…: Explode takes the crane apart by assembly level in one click. Click a part "
             "in the 3D view to move it by hand; Close keeps the view in the project.",
             more="Shown slides between together (0 %) and apart (100 %). Each view keeps its name and opens again in "
                  "the window, ready to change.",
             select=_root, do=_explode, done=_exploded_view, show=_show_explode,
             point={"panel": "FRESING_PT_poses", "button": "fresing.xv_window", "text": "Exploded views…"}),
        Step("queue.still", "Render it",
             f"Add a picture of the saved scene '{SCENE}' to the render queue; Start queue renders it.",
             more="The queue renders in the background: you can go on working. Start later renders tonight.",
             do=_queue, done=lambda sc: any(j.kind == "STILL" and j.shot == SCENE for j in own_jobs(sc)),
             point={"panel": "FRESING_PT_shots", "button": "fresing.queue_add", "text": "Queue this"}),
        Step("motion.lead_motions", "Lead motions: one slider per function",
             "Lead motions on the top bar > Make one… (or Edit lead motions… once there is one): a new one, the boom "
             "and the trolley as its joints, the trolley's row in stage 2. Its slider moves the boom up, then runs "
             "the trolley out.",
             more="Anyone can then open Lead motions on the top bar and drag the slider – also in the Client view. "
                  "The + next to it adds the motion to the animation.",
             parts=("BOOM.ASM", "TROLLEY.ASM"), do=_lead, done=_has_lead, why=_lead_why, show=_slide_lead),
        Step("motion.lead_motions", "A stop \u201cOut\u201d and its chip",
             "Move the slider to about 60 %. In Edit lead motions…, Stops: Add stop at Now and type its name Out. "
             "In the Lead motions menu it is a small button under the slider: click the chip Out – the slider "
             "plays there.",
             more="Stops are also chips in the Client view and on the 3D page: one click plays the whole machine to "
                  "that place.",
             parts=("BOOM.ASM", "TROLLEY.ASM"), do=_stop, done=_at_stop, why=_stop_why),
        Step("animation.real_speed", "How fast the real crane is",
             "In 4 Motion > Joints, pick the boom's joint and type 30 in Real speed (°/s): how fast this crane's boom turns "
             "at most.",
             more="An animation step can then last as long as the machine needs (Lasts: At real speed), and a step says when "
                  "it is faster than that. The small arrow beside the field has usual values for a boom, a slew, a hoist.",
             parts=("BOOM.ASM",), do=_real_speed, done=_has_speed,
             point={"panel": "FRESING_PT_joints", "text": "Real speed"}),
        Step("motion.film_notes", "Leave a note halfway up",
             "Save the practice project. Play Boom up and press N halfway through. Type ‘Check the speed’ "
             "and click Keep note. Click the step under the note to see its duration.",
             more="In Review > Film, choose I fix it. After changing the duration, build again and compare the lift.",
             ready=_film_tab, **read_step("crane.film_notes")),
        Step("motion.film_remarks", "Check the film before sending",
             "In Review > Film, click Look through my film. Open a note by the app and check where it takes you.",
             more="Under Film checks, set the shortest pause worth reporting. Ignore a pause you meant to keep.",
             ready=_film_tab, **read_step("crane.film_remarks")),
        Step("motion.colleague_notes", "Ask a colleague about the lift",
             "Save the practice project. In Review > Film click For a colleague or client… and read what goes out. "
             "Keep part names off. Choose the full MP4 of Boom up.",
             more="Send the HTML page. Drop the returned .frnotes on the 3D view and click the note to see the lift.",
             ready=_film_tab, **read_step("crane.colleague_notes")),
        Step("motion.film_ai", "Prepare a film question",
             "Save the practice crane. In Review > Film, open Ask my AI to look and click Prepare question.",
             more="Check what the AI would see. Click End request to practise without sharing anything.",
             ready=_film_tab, **read_step("crane.film_ai")),
    ]))
