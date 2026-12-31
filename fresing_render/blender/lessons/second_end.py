"""The lesson "The second end over the quadrant" (task 0772; task 0532g: on ONE cable): at the end of a lay the cable's
second end comes off the carousel, runs through the lay line, is held on the quadrant, goes down with it and is let go on
the seabed – on the invented workboat with its lay line (test_lay.step, tools/make_test_lay.py), whose quadrant hangs
beside the stern chute.

``arrange`` sets up what the lessons Lay vessel and Into the sea teach: the cable from the carousel into the sea, the
quadrant's joints (across, aft, up, tip), the pose "End on the quadrant" and the animation "Second end" up to there. The
steps are the second end's own work: when it comes off, the quadrant added as a wheel the cable reaches later, the end
held on it, the step that lowers it, the let go, the settling. Each step's ``do`` is the button's own call, or what the
button's clicks end in. The test tour's set "second_end" (``tour_sets/second_end.py``) runs these steps, the PC check's
line "cables.second_end" measures the film.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from ..lesson import Lesson, Step, lesson

SET = "second_end"
ROOT = "TEST.LAY"
ANIM = "Second end"
POSE = "End on the quadrant"
CABLE = "Lay cable"
FPS = 25
OFF_AT = 5.0                        # m paid out when the second end comes off the carousel
PAY = 27.9                          # m paid out when it lies on the quadrant
SPEED = 2.5                         # m/s: a time-lapse of the lay
DEPTH, LAYBACK = 20.0, 30.0
ACROSS, AFT, LIFT = 2.0, 4.2, -3.2  # m: where the quadrant takes the cable
DEEP = -24.5                        # m: how far down it goes
LOWER_AT, LOWER_FOR = 12.0, 8.0     # s
LET_GO = 20.4                       # s
LET_GO_FRAME = int(round(LET_GO * FPS)) + 1
SETTLE = 3.0                        # s
END = 26.0                          # s
PIVOT = Vector((1.2, 2.0, 3.7))     # m, in the model: the quadrant's own middle
JOINTS = (("Quadrant across", "SLIDE", (0, -1, 0)), ("Quadrant aft", "SLIDE", (-1, 0, 0)),
          ("Quadrant up", "SLIDE", (0, 0, 1)), ("Quadrant tip", "ROTATE", (0, -1, 0)))
CLICK = math.radians(60.0)          # where the quadrant's groove is clicked: this far aft of its top


# ---------------------------------------------------------------------------------------------------------------------
# the model, the cable, the quadrant's joints and the film up to the hold
# ---------------------------------------------------------------------------------------------------------------------

def _root(scene):
    from .. import build
    return next((o for o in build.model_roots(scene) if o.get(build.PROP_NAME) == ROOT), None)


def part(scene, name):
    from .. import build
    root = _root(scene)
    return next((o for o in scene.objects if o.get(build.PROP_NAME) == name and build.model_root_of(o) is root), None)


def cable(scene):
    from .. import paths
    return paths.find(scene, CABLE)


def anim(scene):
    return scene.fresing.animations.get(ANIM)


def _joint_step(a, joint, start, dur, to, easing="SMOOTH", name=""):
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", joint, start, dur, easing, True
    b.to_dist = to
    if name:
        b.name = name
    return b


def pose(scene, values: dict) -> None:
    from .. import joints
    for name, v in values.items():
        joints.set_value(joints.find(scene, name), v)
    bpy.context.view_layer.update()


def arrange(scene) -> None:
    """The lay as the earlier lessons make it, the quadrant on its joints, the pose and the animation up to the hold.
    Called by a new project and by step 1, once."""
    from .. import joints, paths, states
    root = _root(scene)
    if root is None or joints.find(scene, "Quadrant up") is not None:
        return
    s = scene.fresing
    s.env_detail = "SIMPLE"
    s.water_level = 0.0             # this film is laid out with the sea at the keel; said first, so none is suggested
    s.background, s.sea_depth = "SEA", DEPTH
    made = paths.set_up_lay_line(scene, depth=DEPTH, layback=LAYBACK)
    m = root.matrix_world.copy()
    q = part(scene, "QUADRANT.ASM")
    for name, kind, ax in JOINTS:       # (each made on the one before: the last one carries the quadrant)
        joints.create(scene, kind, [q], m @ PIVOT, (m.to_3x3() @ Vector(ax)).normalized(), name=name)
    bpy.context.view_layer.update()
    at = {"Quadrant across": ACROSS, "Quadrant aft": AFT, "Quadrant up": LIFT, made["joint"]: PAY}
    pose(scene, at)
    states.save_pose(scene, POSE, joints=list(at), places=False)
    pose(scene, {k: 0.0 for k in at})
    a = s.animations.get(paths.LAY_ANIMATION)
    a.blocks.clear()
    a.name, a.tail, a.fps = ANIM, 0.0, str(FPS)
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    _joint_step(a, made["joint"], 0.0, PAY / SPEED, PAY, "LINEAR", "The lay goes on")
    for name, start, dur, to, what in (("Quadrant up", 0.0, 1.0, 0.6, "The quadrant out of its saddle"),
                                       ("Quadrant aft", 0.9, 2.1, AFT, "… goes aft"),
                                       ("Quadrant up", 2.6, 1.8, -11.0, "… and under the cable"),
                                       ("Quadrant across", 4.0, 1.5, ACROSS, "… over to the lay line"),
                                       ("Quadrant up", 5.5, 3.0, LIFT, "It takes the cable"),
                                       ("Quadrant up", LET_GO + 1.0, END - LET_GO - 1.0, -6.0, "It comes back empty")):
        _joint_step(a, name, start, dur, to, name=what)
    s.animations_index = list(s.animations).index(a)
    bpy.context.view_layer.update()


def _import(scene):
    """Import STEP… of the lay vessel (Draft), then what the earlier lessons teach."""
    from .. import tour
    if _root(scene) is None:
        res = bpy.ops.fresing.import_step(filepath=tour.SETS[SET].models[0], quality="draft")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Import STEP returned {res}")
    arrange(scene)


def _ready(scene) -> bool:
    return anim(scene) is not None and cable(scene) is not None


# ---------------------------------------------------------------------------------------------------------------------
# the second end
# ---------------------------------------------------------------------------------------------------------------------

def _near(a, b, tol=0.05) -> bool:
    return abs(float(a) - float(b)) <= tol


def _active(scene) -> None:
    from .. import paths
    scene.fresing.cables_index = paths.index_of(scene, cable(scene))


def _off(scene):
    from .. import second_end
    _active(scene)
    second_end.comes_off(scene, cable(scene), OFF_AT)


def _off_done(scene) -> bool:
    it = cable(scene)
    return it is not None and _near(it.a_off_at, OFF_AT)


def _off_why(scene) -> str:
    it = cable(scene)
    return "" if it is None or it.a_off_at < 0.0 else f"type {OFF_AT:g} m (it is {it.a_off_at:.1f})"


def quadrant_index(scene) -> int:
    it = cable(scene)
    return next((k for k, c in enumerate(it.contacts) if c.name == "QUADRANT"), -1) if it is not None else -1


def click(scene):
    """(the part clicked, the point): the quadrant's groove, wherever the quadrant is."""
    from .. import hover, joints
    ob = part(scene, "QUADRANT")
    m = _root(scene).matrix_world
    shift = Vector((0.0, 0.0, 0.0))
    for name, _kind, ax in JOINTS[:3]:
        shift += Vector(ax) * joints.get_value(joints.find(scene, name))
    out = Vector((-math.sin(CLICK), 0.0, math.cos(CLICK)))
    got = hover.cast(scene, bpy.context.evaluated_depsgraph_get(), m @ (PIVOT + shift + out * 2.7),
                     (m.to_3x3() @ -out).normalized())
    return (got[0], got[2]) if got is not None and got[0] is not None else (ob, m @ (PIVOT + shift + out))


def _later(scene):
    from .. import second_end
    _active(scene)
    if quadrant_index(scene) < 0:
        second_end.add_later(scene, cable(scene), *click(scene))


def _later_done(scene) -> bool:
    return quadrant_index(scene) >= 0


def _hold(scene):
    from .. import second_end, states
    states.apply_pose(scene, POSE)
    bpy.context.view_layer.update()
    second_end.hold(scene, cable(scene), quadrant_index(scene))
    bpy.ops.fresing.pose_reset()                # (the film starts from the pose shown at Build: the CAD pose again)


def _held(scene) -> bool:
    from .. import second_end
    it = cable(scene)
    i = second_end.holder_index(it) if it is not None else -1
    return i >= 0 and _near(it.contacts[i].holds_at, PAY, 0.3)


def _hold_done(scene) -> bool:
    from .. import joints
    j = joints.find(scene, cable(scene).joint) if _held(scene) else None
    return j is not None and (bool(scene.fresing.anim_baked) or abs(joints.get_value(j)) < 0.01)


def _hold_why(scene) -> str:
    from .. import second_end
    it = cable(scene)
    i = second_end.holder_index(it) if it is not None else -1
    if i < 0:
        return ""
    if _held(scene):
        return "now press Reset pose: the film starts with the end still on the carousel"
    return f"hold it in the pose '{POSE}' ({PAY:g} m paid out; it holds from {it.contacts[i].holds_at:.1f} m)"


def lower_step(scene):
    a = anim(scene)
    return next((b for b in (a.blocks if a is not None else ()) if b.kind == "JOINT" and b.joint == "Quadrant up"
                 and b.to_dist < -15.0), None)


def _lower(scene):
    """6 Animation: Add step > Move joint, Quadrant up to -23 m, Starts at 12 s, 8 s."""
    s = scene.fresing
    a = anim(scene)
    s.animations_index = list(s.animations).index(a)
    b = lower_step(scene)
    if b is None:
        a.blocks_index = len(a.blocks) - 1
        res = bpy.ops.fresing.block_add(kind="JOINT")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add step returned {res}")
        b = a.blocks[len(a.blocks) - 1]
        b.joint = "Quadrant up"
    b.start_rule, b.start, b.duration, b.easing = "AT", LOWER_AT, LOWER_FOR, "SMOOTH"
    b.use_from, b.to_dist = True, DEEP
    b.name = "The quadrant goes down"


def _lower_done(scene) -> bool:
    b = lower_step(scene)
    return b is not None and _near(b.to_dist, DEEP, 0.5) and _near(b.start, LOWER_AT, 0.3) and _near(b.duration, LOWER_FOR, 0.3)


def _lower_why(scene) -> str:
    if lower_step(scene) is None:
        return ""
    return f"set the step's Move to {DEEP:g} m, Starts At {LOWER_AT:g} s, Duration {LOWER_FOR:g} s"


def _let_go(scene):
    from .. import paths
    if paths.let_go_frame(cable(scene), "a") >= 0:
        paths.hold(scene, cable(scene), "a")
    scene.frame_set(LET_GO_FRAME)
    paths.let_go(scene, cable(scene), "a", LET_GO_FRAME)


def _let_go_done(scene) -> bool:
    from .. import paths
    it = cable(scene)
    return it is not None and _hold_done(scene) and paths.let_go_frame(it, "a") == LET_GO_FRAME


def _let_go_why(scene) -> str:
    from .. import paths
    it = cable(scene)
    if it is None or paths.let_go_frame(it, "a") < 0:
        return ""
    return f"let go at frame {LET_GO_FRAME} ({LET_GO:g} s): hold it again, move the playhead there and Let go"


def _settle(scene):
    cable(scene).sea_settle = SETTLE


def _settle_done(scene) -> bool:
    it = cable(scene)
    return it is not None and _near(it.sea_settle, SETTLE, 0.3)


def _build(scene):
    s = scene.fresing
    s.animations_index = list(s.animations).index(anim(scene))
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _built(scene) -> bool:
    return scene.fresing.anim_baked == ANIM and _lower_done(scene) and _let_go_done(scene)


SECOND_END = lesson(Lesson(
    "second_end", "The second end over the quadrant",
    "The end of a lay on one cable: the second end comes off the carousel, runs through the line, is held on the "
    "quadrant, goes down with it and is let go on the seabed",
    [
        Step("import.step", "The workboat with its lay line",
             "One cable from the carousel over the stern chute into 20 m of water, and a quadrant beside the chute. The "
             "quadrant's joints and the motion \"Second end\" up to where it takes the cable are ready.",
             more="Made as in the lessons Lay vessel and Into the sea; this lesson is about the cable's other end.",
             do=_import, done=_ready),
        Step("paths.second_end", "The second end comes off",
             f"4 Motion > Cables and paths, Lay cable: beside Second end press Set… and type {OFF_AT:g} m. After "
             "that much paid out the end leaves the carousel, which then stands still.",
             more="The rest of the cable stays wound on it, as if it was cut there.",
             do=_off, done=_off_done, why=_off_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_end_off"}),
        Step("paths.second_end", "A quadrant the cable reaches later",
             "Press Add a wheel it reaches later and click the groove of the quadrant. The cable passes it by until "
             "the quadrant comes up under it.",
             parts=("QUADRANT",), do=_later, done=_later_done,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_wheel_later"}),
        Step("paths.second_end", "Hold the end",
             f"In 4 Motion > Saved poses go to \"{POSE}\". Pick QUADRANT in the list of what the cable touches and press "
             "Hold the end here: from now on the end is fastened there.",
             more="Told by the metres paid out, not by a frame: a changed animation still holds it at the right place.",
             parts=("QUADRANT",), do=_hold, done=_hold_done, why=_hold_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_hold_end"}),
        Step("animation.motor", "The quadrant goes down",
             f"6 Animation, {ANIM}: Add step > Move joint, Quadrant up, {DEEP:g} m, Starts at {LOWER_AT:g} s, "
             f"{LOWER_FOR:g} s. No step for the vessel: the app moves it on, so the cable's pull stays as it was.",
             do=_lower, done=_lower_done, why=_lower_why,
             point={"panel": "FRESING_PT_animation", "button": "fresing.block_add"}),
        Step("paths.second_end", "Let go",
             f"Move the playhead to {LET_GO:g} s (frame {LET_GO_FRAME}): the quadrant is near the seabed. Press the "
             "broken-chain button beside the cable's start: the end and its quadrant let go together.",
             do=_let_go, done=_let_go_done, why=_let_go_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_let_go"}),
        Step("offshore.settle", "It lies down on the seabed",
             f"In the cable's Into the sea fold: Settles in {SETTLE:g} s. The last stretch sinks and lies down flat in "
             "the bend it had.",
             do=_settle, done=_settle_done, point={"panel": "FRESING_PT_cables", "prop": "sea_settle"}),
        Step("animation.build", "Build & play",
             "Build & play: the end leaves the carousel, runs through both tensioners and over the chute, the quadrant "
             "takes it down and comes up empty.",
             parts=("QUADRANT",), do=_build, done=_built, play=True),
    ], arrange=arrange))
