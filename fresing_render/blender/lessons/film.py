"""The film lesson (task 0766): a short film of the test crane with three cameras – a camera and a saved scene to open
on, two more cameras, an animation that flies a path through the cameras while the boom goes up beside it, then cuts
to the front camera while the boom comes down, built and put in the render queue as a Draft video. 12 steps.

Each step's ``do`` is the button's own call (``bpy.ops.fresing.…``), or for a click on the model the function the click
ends in (the boom's pin → ``tour._boom_joint``, as the crane lesson). The test tour's set "film"
(``tour_sets/film.py``) runs these steps: View, Show me and Build it yourself make the same project.
"""

from __future__ import annotations

import math

import bpy

from ..lesson import Lesson, Step, import_model, lesson
from . import crane as C

SET = "film"
OPENING = "Opening"                 # the saved scene the film starts from
ANIM = "Film"
HERO, FRONT, SIDE = "HIGH", "FRONT", "SIDE"     # cameras.VIEWS keys of the three buttons
BOOM_UP = math.radians(35)
PATH_SECONDS = 6.0
DOWN_SECONDS = 3.0


def _ok(res, what: str) -> None:
    if res != {"FINISHED"}:
        raise RuntimeError(f"{what} returned {res}")


def _view_name(view: str) -> str:
    from .. import cameras
    return cameras.VIEWS[view][0]


def camera(scene, view: str):
    """The camera the button of that view made (it is named after the view), or None."""
    name = _view_name(view)
    return next((o for o in scene.objects if o.type == "CAMERA" and o.get("fr_camera")
                 and (o.name == name or o.name.startswith(name + "."))), None)


def _boom_joint(scene):
    return C.joint_on(scene, "BOOM.ASM", "ROTATE")


def _boom(scene):
    """Add rotate joint with the boom and the trolley selected, then a click on the boom's pin: both turn about it (the
    trolley sits on the boom – left out, the boom would turn through it). A joint the user made that turns the boom
    down is flipped, as in the crane lesson."""
    from mathutils import Vector

    from .. import joints, tour
    if _boom_joint(scene) is not None:
        return C._boom(scene)
    pin = tour._ob(scene, "BOOM.PIN")
    origin, direction, _desc = joints.axis_from_hit(pin, 0, Vector(tour.CRANE_PIVOT) + Vector((0, 0, tour.CRANE_PIN_R)),
                                                    Vector((0, 0, 1)))
    if direction.y > 0:
        direction = -direction
    joints.create(scene, "ROTATE", [tour._ob(scene, "BOOM.ASM"), tour._ob(scene, "TROLLEY.ASM")], origin, direction,
                  ref=pin, name="Boom")
    tour.luff_cylinder(scene)


def _boom_ok(scene) -> bool:
    j = _boom_joint(scene)
    return C.boom_up(scene) and any(m.obj is not None and m.obj.get("fr_name") == "TROLLEY.ASM" for m in j.members)


def _boom_why(scene) -> str:
    j = _boom_joint(scene)
    if j is not None and not any(m.obj is not None and m.obj.get("fr_name") == "TROLLEY.ASM" for m in j.members):
        return (f"the trolley does not turn with the boom: select the trolley, then '{j.name}' in 4 Motion > Joints > "
                "Set-up: what moves > Add – or Do it for me")
    return C._boom_why(scene)


def arrange(scene):
    """Only on a fresh lesson import. The three cameras will be made by the learner."""
    from .. import cameras
    for cam in cameras.fr_cameras(scene):
        cameras.remove_camera(cam)


def _hero(scene):
    if camera(scene, HERO) is None:
        _ok(bpy.ops.fresing.camera_add(view=HERO), "Add camera")


def _opening(scene):
    cam = camera(scene, HERO)
    if cam is not None:
        scene.camera = cam
    _ok(bpy.ops.fresing.shot_save(name=OPENING), "Save scene")


def _opening_why(scene) -> str:
    if len(scene.fresing.shots) and scene.fresing.shots.get(OPENING) is None:
        return f"name the saved scene \"{OPENING}\" (double-click its name in the list)"
    return ""


def _two_more(scene):
    for view in (FRONT, SIDE):
        if camera(scene, view) is None:
            _ok(bpy.ops.fresing.camera_add(view=view), "Add camera")


def anim(scene):
    s = scene.fresing
    return s.animations.get(ANIM) or (s.animations[0] if len(s.animations) else None)


def _new_anim(scene):
    if anim(scene) is None:
        _ok(bpy.ops.fresing.anim_add(), "New animation")
    a = anim(scene)
    a.name = ANIM
    a.start_shot = OPENING
    a.tail, a.fps = 0.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _pick_opening(scene):
    """ready: "Opening" is the scene in use, so the + starts the new animation from it (the + takes the scene in use;
    saving a scene does not put it in use)."""
    s = scene.fresing
    if s.shots.get(OPENING) is not None and s.active_shot != OPENING:
        s.active_shot = OPENING


def _side_why(scene) -> str:
    """After Front the glow moves to Side (task 0766, the independent tester: it stayed on Front)."""
    return "Now click Side as well" if camera(scene, FRONT) is not None and camera(scene, SIDE) is None else ""


def _anim_done(scene) -> bool:
    a = anim(scene)
    return a is not None and a.name == ANIM and a.start_shot == OPENING


def _anim_why(scene) -> str:
    a = anim(scene)
    if a is not None and a.name != ANIM:
        return f"double-click the animation name and call it {ANIM}"
    if a is not None and a.start_shot != OPENING:
        return f"pick \"{OPENING}\" under Start scene (the animation's settings)"
    return ""


def _blocks(scene):
    a = anim(scene)
    return list(a.blocks) if a is not None else []


def path_step(scene):
    return next((b for b in _blocks(scene) if b.kind == "CAMERA" and b.camera_mode == "PATH"), None)


def _add(scene, kind: str):
    s = scene.fresing
    a = anim(scene)
    s.animations_index = list(s.animations).index(a)
    a.blocks_index = len(a.blocks) - 1
    _ok(bpy.ops.fresing.block_add(kind=kind), "Add step")
    a.blocks_index = len(a.blocks) - 1
    return a.blocks[len(a.blocks) - 1]


def _path(scene):
    """Add step > Camera, Fly a path, Look At the model, 6 s; then Make path from saved cameras."""
    s = scene.fresing
    b = path_step(scene)
    if b is None:
        b = _add(scene, "CAMERA")
        b.camera_mode, b.easing = "PATH", "SMOOTH"
        b.name = "Fly past the crane"
    b.enabled, b.path_look = True, "MODEL"
    b.start_rule, b.start, b.duration = "AT", 0.0, PATH_SECONDS
    a = anim(scene)
    s.animations_index = list(s.animations).index(a)
    a.blocks_index = list(a.blocks).index(b)
    _ok(bpy.ops.fresing.path_from_cameras(), "Make path from saved cameras")


def _path_done(scene) -> bool:
    b = path_step(scene)
    cams = [camera(scene, view) for view in (HERO, FRONT, SIDE)]
    return (b is not None and b.enabled and _blocks(scene)[0] == b and b.path_look == "MODEL"
            and abs(b.start) < 0.001 and abs(b.duration - PATH_SECONDS) < 0.001
            and len(b.path_points) == 3 and all(cam is not None and math.dist(point.co, cam.matrix_world.translation) < 0.001
                                                for point, cam in zip(b.path_points, cams)))


def _path_why(scene) -> str:
    b = path_step(scene)
    if b is not None and (not b.enabled or abs(b.duration - PATH_SECONDS) >= 0.001):
        return "enable the flight and set its duration to 6 s"
    if b is not None and not _path_done(scene):
        return "click Make path from saved cameras in the step: the path goes through your cameras"
    return ""


def _joint_steps(scene):
    j = _boom_joint(scene)
    return [b for b in _blocks(scene) if j is not None and b.kind == "JOINT" and b.joint == j.name]


def up_step(scene):
    """The boom-up step beside the flight: a Move joint step on the boom that lifts it, starting With above."""
    j = _boom_joint(scene)
    if j is None:
        return None
    up = C.lift(scene, j)
    return next((b for b in _joint_steps(scene) if b.to_angle * up > 1e-4), None)


def _up(scene):
    """Add step > Move joint, the boom's joint, 35°, Starts With above, Lasts As above."""
    s = scene.fresing
    j = _boom_joint(scene)
    if up_step(scene) is None:
        s.joints_index = list(s.joints).index(j)
        b = _add(scene, "JOINT")
        b.joint = j.name
        up = 1.0 if C.lift(scene, j) > 0 else -1.0
        b.easing, b.use_from, b.to_angle = "SMOOTH", True, up * BOOM_UP
        b.name = "Boom goes up"
    b = up_step(scene)
    b.enabled = True
    b.to_angle = math.copysign(BOOM_UP, C.lift(scene, j))
    b.start_rule, b.length_rule = "WITH", "SAME"


def _up_done(scene) -> bool:
    b = up_step(scene)
    return (b is not None and b.enabled and _blocks(scene).index(b) == 1
            and b.start_rule == "WITH" and b.length_rule == "SAME"
            and abs(abs(b.to_angle) - BOOM_UP) < math.radians(2.0))


def _up_why(scene) -> str:
    b = up_step(scene)
    if b is not None and b.start_rule != "WITH":
        return "set Starts to With above: the boom goes up while the camera flies"
    if b is not None and b.length_rule != "SAME":
        return "set Lasts to As above: the boom goes up for as long as the flight"
    if b is not None and abs(abs(b.to_angle) - BOOM_UP) >= math.radians(2.0):
        return f"type {math.degrees(BOOM_UP):g}° in the step: the boom goes up that far"
    if _joint_steps(scene) and b is None:
        return "the step turns the boom down: give it a plus 35° (the boom's arrow decides which way is plus)"
    return ""


def cut_step(scene):
    return next((b for b in _blocks(scene) if b.kind == "CAMERA" and b.camera_mode == "CUT"), None)


def _cut(scene):
    """Add step > Camera, Cut, To camera Front, Starts After above."""
    b = cut_step(scene)
    if b is None:
        b = _add(scene, "CAMERA")
        b.camera_mode = "CUT"
        b.name = "Cut to the front"
    b.enabled = True
    b.camera = camera(scene, FRONT)
    b.start_rule = "AFTER"


def _cut_done(scene) -> bool:
    b = cut_step(scene)
    return (b is not None and b.enabled and _blocks(scene).index(b) == 2 and b.camera is not None
            and b.camera == camera(scene, FRONT) and b.start_rule == "AFTER")


def _cut_why(scene) -> str:
    b = cut_step(scene)
    if b is None:
        return ""
    if b.camera is None or b.camera != camera(scene, FRONT):
        return f"pick the camera \"{_view_name(FRONT)}\" under To camera"
    if b.start_rule != "AFTER":
        return "set Starts to After above: the cut comes when the flight ends"
    return ""


def down_step(scene):
    """The boom-down step after the cut: a Move joint step on the boom back to 0°, below the cut."""
    cut = cut_step(scene)
    if cut is None:
        return None
    blocks = _blocks(scene)
    k = blocks.index(cut)
    return next((b for b in blocks[k + 1:] if b in _joint_steps(scene) and abs(b.to_angle) < math.radians(1.0)), None)


def _down(scene):
    """Add step > Move joint, the boom's joint, 0°, Starts With above (with the cut), 3 s."""
    s = scene.fresing
    j = _boom_joint(scene)
    if down_step(scene) is None:
        s.joints_index = list(s.joints).index(j)
        b = _add(scene, "JOINT")
        b.joint = j.name
        b.easing, b.use_from, b.to_angle, b.duration = "SMOOTH", True, 0.0, DOWN_SECONDS
        b.name = "Boom comes down"
    b = down_step(scene)
    b.enabled, b.start_rule, b.duration = True, "WITH", DOWN_SECONDS


def _down_done(scene) -> bool:
    b = down_step(scene)
    return (b is not None and b.enabled and _blocks(scene).index(b) == 3 and b.start_rule == "WITH"
            and abs(b.duration - DOWN_SECONDS) < 0.001)


def _build(scene):
    s = scene.fresing
    s.animations_index = list(s.animations).index(anim(scene))
    _ok(bpy.ops.fresing.anim_build(), "Build & play")


def _built(scene) -> bool:
    a = anim(scene)
    return (_anim_done(scene) and scene.fresing.anim_baked == a.name and len(a.blocks) == 4
            and _path_done(scene) and _up_done(scene) and _cut_done(scene) and _down_done(scene)
            and abs(cut_step(scene).start - PATH_SECONDS) < 0.001
            and abs(down_step(scene).start - PATH_SECONDS) < 0.001)


def _queue(scene):
    s = scene.fresing
    a = anim(scene)
    a.quality = "draft"
    s.animations_index = list(s.animations).index(a)
    _ok(bpy.ops.fresing.queue_add(kind="ANIMATION", name=a.name, again=True), "Render animation")


def _queued(scene) -> bool:
    a = anim(scene)
    from ..lesson import own_jobs
    return _built(scene) and any(j.kind == "ANIMATION" and j.animation == a.name and j.quality == "draft"
                                 for j in own_jobs(scene))


FILM = lesson(Lesson(
    "film", "A short film with three cameras",
    "Three cameras and a saved scene, a camera flight with the boom going up beside it, a cut to the front while the "
    "boom comes down, built and queued as a Draft video",
    [
        Step("import.step", "The crane is in",
             "The test crane is imported: every part in its CAD place, sorted into groups with a look each.",
             more="Your own model comes in the same way: 1 Import > Import STEP…", do=import_model(SET),
             done=lambda sc: sc.fresing.model_count > 0),
        Step("joints.rotate", "The boom turns: a rotate joint",
             "The boom and the trolley on it are selected. Add rotate joint, then click the boom's pin: both turn "
             "about it.",
             more="The boom must go up with a plus angle: Flip turns the arrow round if it goes down. Leave the trolley "
                  "out and the boom turns through it.",
             parts=("BOOM.ASM", "TROLLEY.ASM", "BOOM.PIN"), select=("BOOM.ASM", "TROLLEY.ASM"), do=_boom,
             done=_boom_ok, why=_boom_why),
        Step("scene.camera", "Camera 1: where the film opens",
             f"5 Scene & Render > Camera: click {_view_name(HERO)}. The camera frames the whole crane; it is named "
             "after the button.",
             more="Where I look now puts a camera exactly where your view is. Numpad 0 looks through the active "
                  "camera.",
             do=_hero, done=lambda sc: camera(sc, HERO) is not None),
        Step("scene.save", "Save it as a scene",
             f"Save scene (5 Scene & Render > Saved scenes), call it \"{OPENING}\": this camera, the pose and the look, "
             "kept together. The film will start from it.",
             do=_opening, done=lambda sc: sc.fresing.shots.get(OPENING) is not None, why=_opening_why),
        Step("scene.camera", "Cameras 2 and 3",
             f"Camera: click {_view_name(FRONT)}, then {_view_name(SIDE)}. Three cameras now, each named after its "
             "button.",
             more="The camera list's order is the order a path goes through them.",
             do=_two_more, done=lambda sc: camera(sc, FRONT) is not None and camera(sc, SIDE) is not None,
             why=_side_why, point={"panel": "FRESING_PT_camera", "button": "fresing.camera_add",
                                   "text": _view_name(FRONT)}),
        Step("animation.add", "An animation that starts from Opening",
             f"6 Animation: click + beside the animations – it starts from \"{OPENING}\" (its Start scene shows it). "
             f"Double-click its name in the list and call it {ANIM}.",
             more="Start scene puts the saved scene back before the film plays: camera, pose and look.",
             do=_new_anim, done=_anim_done, why=_anim_why, ready=_pick_opening),
        Step("animation.camera_path", "Step 1: fly past the crane",
             f"Add step > Camera, Fly a path, Look At the model, {PATH_SECONDS:g} s; then Make path from saved cameras: "
             "the path goes through your cameras.",
             more="Edit in the view lets you drag the path's points; Add this view adds where you look now.",
             do=_path, done=_path_done, why=_path_why,
             point={"panel": "FRESING_PT_animation", "button": "fresing.path_from_cameras"}),
        Step("animation.starts_with", "Step 2: the boom goes up – at the same time",
             f"Add step > Move joint, the boom's joint, {math.degrees(BOOM_UP):g}°. Starts: With above, Lasts: As "
             "above – it plays beside the flight, as long as it.",
             more="With above starts a step together with the one above it; After above waits until that one ends. "
                  "Change the flight's seconds and this step follows.",
             parts=("BOOM.ASM",), do=_up, done=_up_done, why=_up_why),
        Step("animation.camera_path", "Step 3: cut to the front – after",
             f"Add step > Camera, Cut to, To camera {_view_name(FRONT)}. Starts: After above – the cut comes when the "
             "flight ends.",
             more="Cut to jumps to a camera in one frame; Move to glides there. Propose three shots, then Use these in "
                  "the film (5 Scene & Render > Camera) makes such cuts for you.",
             do=_cut, done=_cut_done, why=_cut_why,
             point={"panel": "FRESING_PT_animation", "button": "fresing.block_add"}),
        Step("animation.starts_with", "Step 4: the boom comes down – with the cut",
             f"Add step > Move joint, the boom's joint, 0°, {DOWN_SECONDS:g} s. Starts: With above: the boom comes "
             "down while the front camera looks.",
             parts=("BOOM.ASM",), do=_down, done=_down_done),
        Step("animation.build", "Build & play",
             "Build & play (left panel): the camera flies past the crane while the boom goes up, cuts to the front "
             "and the boom comes down.",
             more="Change a step and Build again. The steps' times show in the time line under the list.",
             do=_build, done=_built, play=True),
        Step("queue.video", "A Draft video in the queue",
             "Picture quality Draft, then Make > Video > Add to queue (or 7 Render queue > Add > Animation): the film "
             "waits in the queue. Start queue renders it.",
             more="Draft is quick to check the film; Final takes much longer – Start later renders it tonight.",
             do=_queue, done=_queued,
             point={"panel": "FRESING_PT_queue", "button": "fresing.queue_add"}),
    ], arrange=arrange))
