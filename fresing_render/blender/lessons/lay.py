"""The lay lesson (task 0535; user tests C7, study 0532 pick 7 + notes n6, n8): on the invented workboat line
(test_lay_lesson.step: a small carousel with a loading arm, an inlet chute, two tensioners, two deck rollers, the stern
chute) ONE power
cable is drawn from the carousel over every station into the sea, both tensioners grip it, a camera in the cut-away
looks at the touch-down and a 10 s lay is built. 10 steps – the lay only (task 0532d: the bend and the pull along the cable last) (no pull-in, no quadrant: 0532g / 0532h).
Task 0716: the lesson's model passes its own bend check (no red line at the end), steps 4 and 6 wait for their numbers,
the camera comes before Build (Build keeps it) and shows ship, cable and seabed; a second camera "Whole lay".

Each step's ``do`` is the button's own call (``bpy.ops.fresing.…``), or for clicks on the model the function the clicks
end in (Draw cable route's Enter → ``paths.draw_cable`` from the plain clicks ``clicks``; Add track's Enter
→ ``tracks.add`` from ``paths.lay_tracks``; a click on the arm's slew post → ``joints.create``). The test tour's set
"lay" (``tour_sets/lay.py``) runs these steps first: View, Show me and Build it yourself make the same project.
"""

from __future__ import annotations

import math

import bpy

from ..lesson import Lesson, Step, import_model, lesson, own_jobs

ARM = "ARM.ASM"                   # the loading arm (its joint: "Arm slew", +Z through LAY_PIVOT)
DEPTH = 20.0                      # m of water under the line (5 Scene & Render > Background: Open sea)
DRAFT = 2.0                       # m: the workboat's draft – the water level over the keel (as the sea cable set)
LAYBACK = 35.0                    # m behind the chute to the touch-down (task 0716: not the 30 m default – the user types it)
SPEED = 12.0                      # m/min, for SECONDS s: 2 m paid out
SECONDS = 10.0
ANIM = "Lay"
CAMERA = "Touch-down"
WHOLE = "Whole lay"               # task 0716: a camera over the cut-away that shows the whole lay, carousel to seabed
LENS = 14.0                       # mm: wide, so the hanging cable and the touch-down both show
MARGIN = 0.06                     # the touch-down must lie this far inside the picture's edges
AIM = math.radians(40.0)          # ... and within this angle of where the camera looks (the import's camera is not it)
# task 0716: the clicks of "Draw cable route" on the lesson's line (test_lay_lesson.step, tools/make_test_lay.py
# ``model(lesson=True)``: the carousel a little higher, a guide sheave and an inlet chute of radius 1.3 m – more than
# the cable's MBR – so the cable enters the tensioners straight), model mm: (where the ray starts, its direction, the
# part it must hit) – the coil's top 30° before the cable comes off, the guide sheave from aft and below, the inlet
# chute, the tensioners' four cable rollers, the two deck rollers and the stern chute from above
CLICKS = ((((19270.0, -206.0, 4300.0), (0.0, 0.0, -1.0)), "CABLE COIL"),
          (((16000.0, 0.0, 3977.0), (0.9979, 0.0, -0.0647)), "GUIDE SHEAVE"),
          (((15400.0, 0.0, 4600.0), (0.0, 0.0, -1.0)), "INLET CHUTE"),
          (((14200.0, 0.0, 4470.0), (0.0, 0.0, -1.0)), "CABLE ROLLER"),
          (((11400.0, 0.0, 4470.0), (0.0, 0.0, -1.0)), "CABLE ROLLER"),
          (((10400.0, 0.0, 4470.0), (0.0, 0.0, -1.0)), "CABLE ROLLER"),
          (((7600.0, 0.0, 4470.0), (0.0, 0.0, -1.0)), "CABLE ROLLER"),
          (((6000.0, 0.0, 4600.0), (0.0, 0.0, -1.0)), "DECK ROLLER"),
          (((4300.0, 0.0, 4600.0), (0.0, 0.0, -1.0)), "DECK ROLLER"),
          (((2000.0, 0.0, 4600.0), (0.0, 0.0, -1.0)), "STERN CHUTE"))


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


def _near(a, b, tol=0.05) -> bool:
    return abs(float(a) - float(b)) <= tol


def motor_step(scene):
    """A Run motor step on the lesson cable's speed that pays it out (speed > 0), as the user may have set it, or None."""
    it = cable(scene)
    if it is None or not it.joint:
        return None
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "MOTOR" and b.joint == it.joint and b.speed_mmin > 0.0 and b.duration > 0.0:
                return a, b
    return None


def lay_step(scene):
    """The lesson's lay (task 0716: only with its numbers): a Run motor step on the lesson cable's speed at ``SPEED``
    m/min for ``SECONDS`` s, in the animation named ``ANIM`` – (animation, step), or None."""
    it = cable(scene)
    if it is None or not it.joint:
        return None
    a = scene.fresing.animations.get(ANIM)
    for b in (a.blocks if a is not None else ()):
        if b.kind == "MOTOR" and b.joint == it.joint and _near(b.speed_mmin, SPEED) and _near(b.duration, SECONDS):
            return a, b
    return None


def _motor_why(scene) -> str:
    got = motor_step(scene)
    if got is None:
        return ""
    a, b = got
    off = []
    if not _near(b.speed_mmin, SPEED):
        off.append(f"Speed {SPEED:g} m/min (it is {b.speed_mmin:g})")
    if not _near(b.duration, SECONDS):
        off.append(f"Duration {SECONDS:g} s (it is {b.duration:g})")
    if a.name != ANIM:
        off.append(f"the animation's name {ANIM} (it is '{a.name}')")
    return ("in 6 Animation set " + " and ".join(off)) if off else ""


def _sea_set(scene) -> bool:
    """Step 4 done (task 0716: only with the lesson's numbers): the cable into the sea, Open sea with water level
    ``DRAFT`` and depth ``DEPTH``, the layback typed as ``LAYBACK`` (not the 30 m default)."""
    s = scene.fresing
    it = cable(scene)
    return (it is not None and it.b_kind == "SEA" and s.background == "SEA" and _near(s.water_level, DRAFT)
            and _near(it.sea_depth or s.sea_depth, DEPTH) and _near(it.sea_layback, LAYBACK))


def _sea_why(scene) -> str:
    s = scene.fresing
    it = cable(scene)
    if it is None or it.b_kind != "SEA":
        return ""
    off = []
    if s.background != "SEA":
        off.append("Open sea in 5 Scene & Render > Background")
    if not _near(s.water_level, DRAFT):
        off.append(f"water level {DRAFT:g} m (it is {s.water_level:g})")
    if not _near(it.sea_depth or s.sea_depth, DEPTH):
        off.append(f"water depth {DEPTH:g} m (it is {it.sea_depth or s.sea_depth:g})")
    if not _near(it.sea_layback, LAYBACK):
        off.append(f"layback {LAYBACK:g} m in Into the sea (it is {it.sea_layback:g})")
    return ("set " + ", ".join(off)) if off else ""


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


def _frame(scene):
    """(cable, touch-down, aft unit, starboard unit, water z) in world, or None before Into the sea."""
    import numpy as np
    it = cable(scene)
    tdp = touchdown(scene)
    if it is None or tdp is None:
        return None
    u = np.array(it.sea_dir, dtype=float)
    u[2] = 0.0
    u /= max(float(np.linalg.norm(u)), 1e-12)                      # aft, flat
    side = np.cross(np.array([0.0, 0.0, 1.0]), u)                  # to starboard of a vessel sailing forward
    return it, tdp, u, side, float(tdp[2]) + float(it.sea_depth or scene.fresing.sea_depth)


def _look(loc, target):
    from mathutils import Matrix, Vector
    look = Vector(tuple(target - loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    return Matrix.Translation(Vector(tuple(loc))) @ look


def carousel_top(scene):
    """The middle of the carousel coil's top (world, numpy), or None: what the "Whole lay" view keeps in sight."""
    import numpy as np
    from mathutils import Vector

    from .. import build
    root = _root(scene)
    coil = next((o for o in scene.objects if o.get(build.PROP_NAME) == "CABLE COIL"
                 and (root is None or build.model_root_of(o) is root)), None)
    if coil is None:
        return None
    pts = np.array([tuple(coil.matrix_world @ Vector(c)) for c in coil.bound_box])
    mid = 0.5 * (pts.min(0) + pts.max(0))
    mid[2] = pts[:, 2].max()
    return mid


def stern(scene):
    """The chute's top (where the cable leaves the ship) in world, or None: what the lesson's views keep in sight."""
    import numpy as np
    root = _root(scene)
    if root is None:
        return None
    m = np.array(root.matrix_world)
    return m[:3, :3] @ np.array([2.0, 0.0, 4.5]) + m[:3, 3]


def touchdown_view(scene):
    """Where a camera in the cut-away looks at the touch-down (4 x 4 world matrix), or None (task 0716: it shows the
    ship, the cable and the seabed): 14 m under the water, 12 m aft of the touch-down and 10 m to starboard (inside the
    box the cut-away takes away), looking forward at the middle of the hanging cable – the stern and the chute at the
    top, the cable hanging down to the seabed, the touch-down and the laid cable on the sandy seabed in front."""
    got = _frame(scene)
    top = stern(scene)
    if got is None or top is None:
        return None
    _it, tdp, u, side, water = got
    loc = tdp + 12.0 * u + 10.0 * side
    loc[2] = water - 14.0
    target = 0.5 * (top + tdp)
    target[2] = water - 12.0
    return _look(loc, target)


def whole_view(scene):
    """The "Whole lay" camera (task 0716; 4 x 4 world matrix) or None: 20 m over the water above the cut-away, 7.5 m
    aft of the transom and 10 m to starboard, looking forward and down – the carousel, the tensioners, the chute and the
    cable down to the seabed in one picture."""
    import numpy as np
    got = _frame(scene)
    root = _root(scene)
    if got is None or root is None:
        return None
    _it, tdp, u, side, water = got
    m = np.array(root.matrix_world)
    car = carousel_top(scene)
    if car is None:
        return None
    loc = m[:3, 3] + 7.5 * u + 10.0 * side                          # (from the transom, model x 0)
    loc[2] = water + 20.0
    target = 0.6 * car + 0.4 * tdp
    target[2] = water - 2.0
    return _look(loc, target)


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
                return (f"'{j.name}' does not turn about a standing axis: click the arm's round slew post (the "
                        "eyedropper beside Axis, 4 Motion > Joints > Set-up) – or Do it for me")
    return ""


def _draw(scene):
    """Draw cable route: the coil (a carousel clicked first always gets its layers), the guide sheave, the four
    tensioner rollers, the two deck rollers, the chute, Enter – the clicks end in ``paths.draw_cable``; then the look
    and size under the list (power cable, Ø 120 mm)."""
    from .. import paths
    start, wheels = clicks(scene, _root(scene))
    item, _notes = paths.draw_cable(scene, start, wheels, None, name=paths.LAY_CABLE, look="POWER", diameter=0.12,
                                    wind=True)
    _active(scene, paths.find(scene, paths.LAY_CABLE))


def clicks(scene, root=None) -> tuple:
    """The lesson's plain clicks of Draw cable route (``CLICKS``): ``(start, wheels)`` as the tool makes them – rays from
    the 3D view onto the parts (``hover.cast``, ``drawn.spot``), as ``paths.lay_clicks`` does on the full lay line."""
    import numpy as np
    from mathutils import Matrix, Vector

    from .. import build, drawn, hover, paths
    m = root.matrix_world if root is not None else Matrix()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    got = []
    for (o, d), want in CLICKS:
        origin = m @ (Vector(o) * 0.001)
        ob, index, loc, normal = hover.cast(scene, dg, origin, (m.to_3x3() @ Vector(d)).normalized())
        if ob is None or ob.get(build.PROP_NAME) != want:
            raise paths.PathError(f"The lesson's click on '{want}' hit {ob.get(build.PROP_NAME) if ob else 'nothing'}.")
        got.append((ob, index, loc, normal))
    ob, index, loc, normal = got[0]
    return drawn.spot(ob, index, loc, normal), [(ob, np.array(loc), False) for ob, _, loc, _ in got[1:]]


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
    got = motor_step(scene)                     # task 0766 (helper C): a step the user added is set, not doubled
    if got is None:
        _active(scene, cable(scene))
        res = bpy.ops.fresing.cable_motor_step()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add a Run motor step returned {res}")
        a = s.animations[s.animations_index]
        b = a.blocks[len(a.blocks) - 1]
    else:
        a, b = got
    if s.animations.get(ANIM) is None:
        a.name = ANIM
    a.tail, a.fps = 0.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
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
    return scene.fresing.anim_baked == ANIM and lay_step(scene) is not None


def _add_camera(scene, name: str, m) -> None:
    """Add camera > Where I look now with the view turned to ``m`` (4 x 4 world). Without a 3D view (the test tour's
    build): Add camera, then the camera put at that place."""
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
    cam.name = name
    cam.data.lens = LENS
    cam.matrix_world = m


def _camera(scene):
    """5 Scene & Render: tick Cut-away behind the stern, turn the view into the cut-away until it looks at the
    touch-down, then Add camera > Where I look now (task 0716: before Build, so Build keeps it as the lay's camera).
    The lesson first leaves a second camera, "Whole lay", over the cut-away (``whole_view``): the whole lay in one
    picture, in the camera list."""
    s = scene.fresing
    if not s.sea_cutaway:
        s.sea_cutaway = True
    m = touchdown_view(scene)
    if m is None:
        raise RuntimeError("the cable does not touch the seabed: Into the sea first")
    w = whole_view(scene)
    if w is not None and bpy.data.objects.get(WHOLE) is None:
        _add_camera(scene, WHOLE, w)
    _add_camera(scene, CAMERA, m)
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
    return any(j.kind == "STILL" and j.quality == "draft" for j in own_jobs(scene))


TRY_MBR = 1.5                           # m: a larger Min. bend typed to see the warning name the stations (task 0532d)
OWN_MBR = 1.2                           # m: the cable's own, from its data sheet (10 × Ø 120)


def _along(scene):
    """4 Motion > Cables and paths > Along the cable: Min. bend 1.5 m typed (the warning names the stations under it,
    the tightest first), then the cable's own 1.2 m."""
    _active(scene, cable(scene))
    for mbr in (TRY_MBR, OWN_MBR):
        it = cable(scene)
        it.mbr = mbr
        bpy.context.view_layer.update()


def _along_done(scene) -> bool:
    it = cable(scene)
    return it is not None and abs(float(it.mbr) - OWN_MBR) < 0.005


def _along_why(scene) -> str:
    it = cable(scene)
    if it is None or float(it.mbr) <= 0.0:
        return f"type the cable's own Min. bend from its data sheet: {OWN_MBR:g} m"
    if float(it.mbr) > OWN_MBR:
        return f"now type the cable's own {OWN_MBR:g} m back: nothing is red then"
    return f"type {OWN_MBR:g} m: the cable's own Min. bend"


NEXT = ("Next: the tensioners' pull as a curve over the lay comes with a later update.")

LAY = lesson(Lesson(
    "lay", "Lay vessel: a cable from the carousel into the sea",
    "One cable from a small carousel through two tensioners over the stern chute into the sea, the tensioners grip, "
    "a camera at the touch-down, the lay built",
    [
        Step("import.step", "Import the lay line",
             "Import STEP… read the workboat's lay line: a small carousel with a loading arm, an inlet chute, two "
             "tensioners, two deck rollers and the stern chute. The cable is not in the file: you draw it.",
             more="The words: the carousel is the turning table the cable is coiled on; a tensioner is a pair of "
                  "caterpillar tracks that squeeze the cable and hold its weight; the stern chute is the curved "
                  "trough it leaves the ship over. The cable bends only round large wheels: up round the guide "
                  "sheave and down over the inlet chute in front of the tensioners, so it enters them straight. "
                  "Draft quality is enough to learn on.",
             do=import_model("lay"), done=lambda sc: sc.fresing.model_count > 0),
        Step("joints.rotate", "The loading arm slews: a rotate joint",
             "Select the loading arm, Add joint (4 Motion > Joints), Rotate, and click its round slew post: the arm "
             "turns about the standing post.",
             more="The arm guides the cable onto the carousel's layers. Once the cable is wound on, the app swings it "
                  "over the turn being paid out by itself.",
             parts=(ARM,), select=(ARM,), do=_arm, done=lambda sc: arm_joint(sc) is not None, why=_arm_why),
        Step("paths.lay_line", "Draw the cable route",
             "Draw cable route (4 Motion > Cables and paths), then click the top of the carousel's coil, the arm's "
             "guide sheave, the inlet chute, each tensioner once (one click takes the rollers inside it), the two "
             "deck rollers and the stern chute, and press Enter: ONE cable, wound on the carousel. Under the list: a "
             "power cable, Ø 120 mm.",
             more="The carousel turns as a whole while the cable pays out, its top layer gets shorter and the arm "
                  "follows. The hover names what a click takes: on a tensioner, its cable rollers. "
                  "The sheave and the chutes are larger than the cable may bend (its MBR, the smallest bend "
                  "radius: 10 × Ø = 1.2 m here), so no bend warning shows.",
             parts=("CABLE COIL", "GUIDE SHEAVE", "INLET CHUTE", "CABLE ROLLER", "DECK ROLLER", "STERN CHUTE"),
             do=_draw, done=_drawn, why=_draw_why),
        Step("offshore.sea_cable", "Into the sea",
             f"In 5 Scene & Render pick Open sea: water level {DRAFT:g} m (the draft), water depth {DEPTH:g} m. Then "
             f"in Cables and paths press Into the sea, then type {LAYBACK:g} m in the Layback field that shows.",
             more="The cable hangs from the chute in a curve down to the seabed and lies on it behind the touch-down "
                  "(where it first touches the seabed). The layback is how far behind the chute that is, measured "
                  "flat. The top tension (the pull at the chute) shows in the cable's panel.",
             parts=("STERN CHUTE",), do=_sea, done=_sea_set, why=_sea_why),
        Step("paths.grip", "The tensioners grip",
             "Add track (4 Motion > Tracks and belts) four times – each tensioner's bottom and top track – with the "
             "cable as their speed. Both tensioners grip: the pads close on the cable.",
             more="For each track click its four wheels, Enter, one chain link, one pad, Enter. The tracks run at the "
                  "cable's speed; the cable stays straight between the pads.",
             parts=("DRIVE SPROCKET", "IDLER SPROCKET", "TRACK PAD"), do=_grip, done=_gripped, why=_grip_why,
             point={"panel": "FRESING_PT_tracks", "button": "fresing.track_add"}),
        Step("animation.motor", "The lay: a Run motor step",
             f"Add a Run motor step (Cables and paths), then in 6 Animation set it to {SPEED:g} m/min for "
             f"{SECONDS:g} s and name the animation {ANIM} (double-click its name in the list).",
             more=f"{SPEED:g} m/min for {SECONDS:g} s pays out {SPEED * SECONDS / 60.0:g} m: the carousel turns, the "
                  "tracks run, the arm swings.",
             do=_motor, done=lambda sc: lay_step(sc) is not None, why=_motor_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_motor_step"}),
        Step("scene.camera", "A camera at the touch-down",
             "Tick Cut-away behind the stern (5 Scene & Render). Turn the view into the cut-away until you see the "
             "stern, the hanging cable and the seabed, then Add camera > Where I look now.",
             more="The cut-away takes the water away behind the stern, so the camera sees the cable hang down to the "
                  f"seabed. Make it before Build: Build keeps the camera it finds. Do it for me also leaves a camera "
                  f"'{WHOLE}' above the cut-away – the whole lay in one picture (Camera, Use camera).",
             do=_camera, done=_sees_touchdown, why=_camera_why,
             point={"panel": "FRESING_PT_camera", "button": "fresing.camera_add", "text": "Where I look now"}),
        Step("animation.build", "Build and play",
             "Build & play: the cable pays out from the turning carousel, through the gripping tensioners, over the "
             "chute and down to the seabed, seen from the touch-down camera.",
             do=_build, done=_built, play=True),
        Step("queue.still", "A Draft picture",
             "Picture quality Draft (Make), the playhead at the end, then Add > Current view (7 Render queue): a Draft "
             "picture of the stern and the touch-down waits in the queue.",
             do=_still, done=_queued),
        Step("paths.along", "The bend and the pull along the cable",
             "Open Along the cable (Cables and paths): every station from the carousel's inner turns to the "
             f"touch-down, with its bend and its pull. Type Min. bend {TRY_MBR:g} m: the warning names the carousel's "
             f"inner turns, the guide sheave and the inlet chute, the tightest first. Then type the cable's own "
             f"{OWN_MBR:g} m.",
             more="Min. bend is the cable's MBR from its data sheet; without it the app takes 10 × Ø. Every place "
                  "the cable bends is checked over the whole lay – the turns still on the carousel too – and the "
                  "eye shows the tightest in the view. The pull grows with the height the cable hangs from: it is "
                  "largest at the top of the stern chute and falls to the pull at the touch-down. The tensioners "
                  "hold the rest and share it evenly; friction is left out.",
             parts=("CABLE COIL", "GUIDE SHEAVE", "INLET CHUTE"), do=_along, done=_along_done, why=_along_why,
             told=lambda sc: NEXT),
    ]))
