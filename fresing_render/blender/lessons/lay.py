"""The lay lesson (task 0535; user tests C7, study 0532 pick 7 + notes n6, n8): on the invented workboat line
(test_lay_lesson.step: a small carousel with a loading arm, two tensioners, two deck rollers, the stern chute) ONE power
cable is drawn from the carousel over every station into the sea, both tensioners grip it, a 10 s lay is built and a
camera in the cut-away looks at the touch-down. 9 steps – the lay only (no pull-in, no quadrant: 0532g / 0532h).

Each step's ``do`` is the button's own call (``bpy.ops.fresing.…``), or for clicks on the model the function the clicks
end in (Draw cable route's Enter → ``paths.draw_cable`` from the plain clicks ``paths.lay_clicks``; Add track's Enter
→ ``tracks.add`` from ``paths.lay_tracks``; a click on the arm's slew post → ``joints.create``). The test tour's set
"lay" (``tour_sets/lay.py``) runs these steps first: View, Show me and Build it yourself make the same project.
"""

from __future__ import annotations

import math

import bpy

from ..lesson import Lesson, Step, import_model, lesson

ARM = "ARM.ASM"                   # the loading arm (its joint: "Arm slew", +Z through LAY_PIVOT)
DEPTH = 20.0                      # m of water under the line (5 Scene & Render > Background: Open sea)
DRAFT = 2.0                       # m: the workboat's draft – the water level over the keel (as the sea cable set)
LAYBACK = 30.0                    # m behind the chute to the touch-down
SPEED = 12.0                      # m/min, for SECONDS s: 2 m paid out
SECONDS = 10.0
ANIM = "Lay"
CAMERA = "Touch-down"
LENS = 14.0                       # mm: wide, so the hanging cable and the touch-down both show
MARGIN = 0.06                     # the touch-down must lie this far inside the picture's edges
AIM = math.radians(40.0)          # ... and within this angle of where the camera looks (the import's camera is not it)


# ---------------------------------------------------------------------------------------------------------------------
# what is there
# ---------------------------------------------------------------------------------------------------------------------

def _root(scene):
    from .. import build
    return next((o for o in scene.objects if o.get(build.PROP_NAME) == "TEST.LAY"), None)


def arm_joint(scene):
    """The rotate joint that turns the loading arm about a standing axis (however it was made), or None."""
    from .. import joints
    for j in scene.fresing.joints:
        if j.kind != "ROTATE" or not any(m.obj is not None and m.obj.get("fr_name") == ARM for m in j.members):
            continue
        try:
            if abs(joints.axis_world(j)[1].normalized().z) > 0.95:
                return j
        except Exception:  # noqa: BLE001
            continue
    return None


def cable(scene):
    """The cable wound on the carousel that runs over the chute (the lesson's ONE cable), or None."""
    from .. import paths
    for it in paths.items(scene):
        if it.a_kind == "SPOOL" and any(c.name == "STERN CHUTE" for c in it.contacts):
            return it
    return None


def _drawn(scene) -> bool:
    return cable(scene) is not None


def _in_sea(scene) -> bool:
    it = cable(scene)
    return it is not None and it.b_kind == "SEA"


def grips(scene) -> list:
    """The grips on the lesson's cable (one per tensioner whose two tracks hold it)."""
    it = cable(scene)
    return [c.name for c in it.contacts if c.kind == "GRIP"] if it is not None else []


def _gripped(scene) -> bool:
    return len(grips(scene)) >= 2


def lay_step(scene):
    """A Run motor step on the lesson cable's speed that pays it out (speed > 0), or None."""
    it = cable(scene)
    if it is None or not it.joint:
        return None
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "MOTOR" and b.joint == it.joint and b.speed_mmin > 0.0 and b.duration > 0.0:
                return a, b
    return None


def touchdown(scene):
    """The touch-down (world point, numpy) of the lesson's cable at the frame shown, or None."""
    from .. import paths_sea
    it = cable(scene)
    if it is None or it.b_kind != "SEA":
        return None
    got = paths_sea.tdp_world(scene, it)
    return None if got is None else got[1]


def sees(scene, cam, point) -> bool:
    """The projection test: ``point`` lies in front of ``cam``, inside its picture (``MARGIN`` in from each edge) and
    within ``AIM`` of the way it looks."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    if cam is None or point is None:
        return False
    p = Vector(tuple(float(v) for v in point))
    u, v, depth = world_to_camera_view(scene, cam, p)
    if depth <= 0.0 or not (MARGIN <= u <= 1.0 - MARGIN and MARGIN <= v <= 1.0 - MARGIN):
        return False
    m = cam.matrix_world
    look = (m.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
    return look.angle((p - m.translation).normalized()) <= AIM


def _sees_touchdown(scene) -> bool:
    return bool(scene.fresing.sea_cutaway) and sees(scene, scene.camera, touchdown(scene))


def touchdown_view(scene):
    """Where a camera in the cut-away looks at the touch-down (4 x 4 world matrix), or None: just under the water, 16 m
    aft of the touch-down and 8 m to starboard (inside the box the cut-away takes away), looking forward and down at
    the seabed 6 m in front of it – the stern at the top of the picture, the cable hanging down to the seabed, the laid
    cable coming towards you."""
    import numpy as np
    from mathutils import Matrix, Vector
    it = cable(scene)
    tdp = touchdown(scene)
    if it is None or tdp is None:
        return None
    u = np.array(it.sea_dir, dtype=float)
    u[2] = 0.0
    u /= max(float(np.linalg.norm(u)), 1e-12)                      # aft, flat
    side = np.cross(np.array([0.0, 0.0, 1.0]), u)                  # to starboard of a vessel sailing forward
    water = float(tdp[2]) + float(it.sea_depth or scene.fresing.sea_depth)
    loc = tdp + 16.0 * u + 8.0 * side
    loc[2] = water - 1.0
    target = tdp - 6.0 * u
    target[2] = float(tdp[2]) + 3.0
    look = Vector(tuple(target - loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    return Matrix.Translation(Vector(tuple(loc))) @ look


# ---------------------------------------------------------------------------------------------------------------------
# the steps' buttons
# ---------------------------------------------------------------------------------------------------------------------

def _arm(scene):
    """Add joint (Rotate) clicked on the loading arm's round slew post: the joint through its standing axis."""
    from mathutils import Matrix, Vector

    from .. import build, joints, paths
    if arm_joint(scene) is not None:
        return
    root = _root(scene)
    arm = next((o for o in scene.objects if o.get(build.PROP_NAME) == ARM
                and (root is None or build.model_root_of(o) is root)), None)
    if arm is None:
        raise RuntimeError("the model has no loading arm (ARM.ASM): import the lay line first")
    m = root.matrix_world if root is not None else Matrix()
    with joints._batch(scene, objs=[arm]):
        joints.create(scene, "ROTATE", [arm], m @ (Vector(paths.LAY_PIVOT) * 0.001),
                      (m.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized(), name=paths.LAY_ARM)


def _arm_why(scene) -> str:
    from .. import joints
    for j in scene.fresing.joints:
        if j.kind == "ROTATE" and any(m.obj is not None and m.obj.get("fr_name") == ARM for m in j.members):
            if abs(joints.axis_world(j)[1].normalized().z) <= 0.95:
                return (f"'{j.name}' does not turn about a standing axis: click the arm's round slew post (Set axis in "
                        "4 Motion > Joints) – or Do it for me")
    return ""


def _draw(scene):
    """Draw cable route: the coil (a carousel clicked first always gets its layers), the guide sheave, the four
    tensioner rollers, the two deck rollers, the chute, Enter – the clicks end in ``paths.draw_cable``; then the look
    and size under the list (power cable, Ø 120 mm)."""
    from .. import paths
    start, wheels = paths.lay_clicks(scene, _root(scene))
    item, _notes = paths.draw_cable(scene, start, wheels, None, name=paths.LAY_CABLE, look="POWER", diameter=0.12,
                                    wind=True)
    _active(scene, paths.find(scene, paths.LAY_CABLE))


def _draw_why(scene) -> str:
    from .. import paths
    its = list(paths.items(scene))
    if not its:
        return ""
    if not any(it.a_kind == "SPOOL" for it in its):
        return ("the cable does not start on the carousel: click the top of the carousel's coil first – or Do it for "
                "me")
    return "the cable does not reach the stern chute: click the chute last, then Enter – or Do it for me"


def _active(scene, it) -> None:
    """The lesson's cable chosen in 4 Motion > Cables and paths (what its buttons act on)."""
    s = scene.fresing
    names = [c.name for c in s.cables]
    if it is not None and it.name in names:
        s.cables_index = names.index(it.name)


def _sea(scene):
    """5 Scene & Render > Background: Open sea, water level 2 m (the draft), water depth 20 m; then 4 Motion > Cables
    and paths > Into the sea: layback 30 m, Into the sea."""
    s = scene.fresing
    if s.background != "SEA":
        s.background = "SEA"
    s.water_level = DRAFT
    s.sea_depth = DEPTH
    it = cable(scene)
    _active(scene, it)
    it.sea_layback = LAYBACK
    res = bpy.ops.fresing.cable_sea_add()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Into the sea returned {res}")


def _grip(scene):
    """4 Motion > Tracks and belts > Add track, four times (each tensioner's bottom and top track: its four wheels,
    Enter, a chain link, a pad, Enter) – the clicks end in ``tracks.add``; each pair grips the cable."""
    from .. import paths
    have = {t.name for t in scene.fresing.tracks}
    if any(n.startswith("Tensioner") for n in have):
        raise RuntimeError("some tensioner tracks are there already: remove them (4 Motion > Tracks and belts) and "
                           "Do it for me again")
    paths.lay_tracks(scene, _root(scene))


def _grip_why(scene) -> str:
    n = len(grips(scene))
    if n == 1:
        return "one tensioner grips: add the other tensioner's bottom and top track too"
    return ""


def _motor(scene):
    """4 Motion > Cables and paths > Add a Run motor step (a new animation when there is none), then in 6 Animation:
    the animation named Lay, the step 12 m/min for 10 s."""
    s = scene.fresing
    _active(scene, cable(scene))
    res = bpy.ops.fresing.cable_motor_step()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add a Run motor step returned {res}")
    a = s.animations[s.animations_index]
    if s.animations.get(ANIM) is None:
        a.name = ANIM
    a.tail, a.fps = 0.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    b = a.blocks[len(a.blocks) - 1]
    b.start, b.duration, b.easing, b.speed_mmin = 0.0, SECONDS, "LINEAR", SPEED


def _build(scene):
    s = scene.fresing
    got = lay_step(scene)
    if got is not None:
        s.animations_index = list(s.animations).index(got[0])
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _built(scene) -> bool:
    return bool(scene.fresing.anim_baked) and lay_step(scene) is not None


def _camera(scene):
    """5 Scene & Render: tick Cut-away behind the stern, turn the view into the cut-away until it looks at the
    touch-down, then Add camera > Where I look now. Without a 3D view (the test tour's build): Add camera, then the
    camera put at that place."""
    s = scene.fresing
    if not s.sea_cutaway:
        s.sea_cutaway = True
    m = touchdown_view(scene)
    if m is None:
        raise RuntimeError("the cable does not touch the seabed: Into the sea first")
    area = None
    try:
        area = next((a for a in bpy.context.screen.areas if a.type == "VIEW_3D"), None) if bpy.context.screen else None
    except Exception:  # noqa: BLE001
        area = None
    if area is not None:
        sp = area.spaces.active
        sp.lens = LENS * 2.0                       # (a view's lens assumes a 72 mm sensor, a camera's 36 mm)
        r3d = sp.region_3d
        r3d.view_perspective = "PERSP"
        r3d.view_matrix = m.inverted()
        res = bpy.ops.fresing.camera_add(view="VIEW")
    else:
        res = bpy.ops.fresing.camera_add(view="SIDE", lens=int(LENS))
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add camera returned {res}")
    cam = scene.camera
    cam.name = CAMERA
    cam.data.lens = LENS
    cam.matrix_world = m
    from .. import cameras
    cameras._see_far_enough(scene)


def _camera_why(scene) -> str:
    if not scene.fresing.sea_cutaway:
        return "tick Cut-away behind the stern (5 Scene & Render) first: the water hides the touch-down"
    if touchdown(scene) is not None and scene.camera is not None:
        return ("the active camera does not look at the touch-down: turn the view into the cut-away until the cable "
                "meets the seabed in the middle, then Where I look now")
    return ""


def _still(scene):
    """Make > Picture quality Draft, the playhead at the lay's end, then 7 Render queue > Add > Current view."""
    s = scene.fresing
    s.quality = "draft"
    scene.frame_set(scene.frame_end)
    res = bpy.ops.fresing.queue_add(kind="STILL")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add to queue returned {res}")


def _queued(scene) -> bool:
    return any(j.kind == "STILL" for j in scene.fresing.queue)


NEXT = ("Next: the bend radius (MBR) along the whole cable and the tension at each station come with a later update.")

LAY = lesson(Lesson(
    "lay", "Lay vessel: a cable from the carousel into the sea",
    "One cable from a small carousel through two tensioners over the stern chute into the sea, the tensioners grip, "
    "the lay built, a camera at the touch-down",
    [
        Step("import.step", "Import the lay line",
             "Import STEP… read the workboat's lay line: a small carousel with a loading arm, two tensioners, two deck "
             "rollers and the stern chute. The cable is not in the file: you draw it.",
             more="Every part stands in its CAD place. Draft quality is enough to learn on.",
             do=import_model("lay"), done=lambda sc: sc.fresing.model_count > 0),
        Step("joints.rotate", "The loading arm slews: a rotate joint",
             "Select the loading arm, Add joint (4 Motion > Joints), Rotate, and click its round slew post: the arm "
             "turns about the standing post.",
             more="The arm guides the cable onto the carousel's layers. Once the cable is wound on, the app swings it "
                  "over the turn being paid out by itself.",
             parts=(ARM,), select=(ARM,), do=_arm, done=lambda sc: arm_joint(sc) is not None, why=_arm_why),
        Step("paths.lay_line", "Draw the cable route",
             "Draw cable route (4 Motion > Cables and paths), then click the top of the carousel's coil, the arm's "
             "guide sheave, the four rollers inside the tensioners, the two deck rollers and the chute, and press "
             "Enter: ONE cable, wound on the carousel. Under the list: a power cable, Ø 120 mm.",
             more="The carousel turns as a whole while the cable pays out, its top layer gets shorter and the arm "
                  "follows. Zoom in between a tensioner's tracks until the hover names a roller, then click it.",
             parts=("CABLE COIL", "GUIDE SHEAVE", "CABLE ROLLER", "DECK ROLLER", "STERN CHUTE"),
             do=_draw, done=_drawn, why=_draw_why),
        Step("offshore.sea_cable", "Into the sea",
             f"In 5 Scene & Render pick Open sea: water level {DRAFT:g} m (the draft), water depth {DEPTH:g} m. Then "
             f"in Cables and paths > Into the sea: layback {LAYBACK:g} m, press Into the sea.",
             more="The cable hangs from the chute in a curve down to the seabed and lies on it behind the touch-down. "
                  "The top tension shows in the cable's panel.",
             parts=("STERN CHUTE",), do=_sea, done=_in_sea),
        Step("paths.grip", "The tensioners grip",
             "Add track (4 Motion > Tracks and belts) four times – each tensioner's bottom and top track – with the "
             "cable as their speed. Both tensioners grip: the pads close on the cable.",
             more="For each track click its four wheels, Enter, one chain link, one pad, Enter. The tracks run at the "
                  "cable's speed; the cable stays straight between the pads.",
             parts=("DRIVE SPROCKET", "IDLER SPROCKET", "TRACK PAD"), do=_grip, done=_gripped, why=_grip_why,
             point={"panel": "FRESING_PT_tracks", "button": "fresing.track_add"}),
        Step("animation.motor", "The lay: a Run motor step",
             f"Add a Run motor step (Cables and paths), then in 6 Animation name it {ANIM}: {SPEED:g} m/min for "
             f"{SECONDS:g} s.",
             more=f"{SPEED:g} m/min for {SECONDS:g} s pays out {SPEED * SECONDS / 60.0:g} m: the carousel turns, the "
                  "tracks run, the arm swings.",
             do=_motor, done=lambda sc: lay_step(sc) is not None,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_motor_step"}),
        Step("animation.build", "Build and play",
             "Build & play: the cable pays out from the turning carousel, through the gripping tensioners, over the "
             "chute and down to the seabed.",
             do=_build, done=_built, play=True),
        Step("scene.camera", "A camera at the touch-down",
             "Tick Cut-away behind the stern (5 Scene & Render). Turn the view into the cut-away until you see the "
             "cable meet the seabed, then Add camera > Where I look now.",
             more="The cut-away takes the water away behind the stern, so the camera sees the cable hang down to the "
                  "seabed. The touch-down stays in the picture while the cable pays out.",
             do=_camera, done=_sees_touchdown, why=_camera_why,
             point={"panel": "FRESING_PT_camera", "button": "fresing.camera_add", "text": "Where I look now"}),
        Step("queue.still", "A Draft picture",
             "Picture quality Draft (Make), the playhead at the end, then Add > Current view (7 Render queue): a Draft "
             "picture of the stern and the touch-down waits in the queue.",
             more=NEXT,
             do=_still, done=_queued, told=lambda sc: NEXT),
    ]))
