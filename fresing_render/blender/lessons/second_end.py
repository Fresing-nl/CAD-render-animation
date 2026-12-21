"""The lesson "The second end over the quadrant" (task 0772): the cable's last end carried over the stern and let down
onto the seabed, on the public moving-cable model (test_moving.step, tools/make_test_moving.py: a gantry over the
stern, a trolley with a tilting hanger and a block with a sheave – the stand-in for a quadrant), with the "reached
later" rig (test_later.step, tools/make_test_later.py) beside it for the pulley the cable meets only after a frame has
tilted.

``arrange`` sets up what the Winch and Basics lessons already teach: the joints Travel, Tilt, Lower and "Frame tilt",
and the animation "Over the stern" that moves them. The steps are the cable work: the end read and put into the sea
(the hang-off moves from the horn to the sheave by itself), the lift wire kept tight by its winch, the end and the
sheave let go so they lie down on the seabed, settling while the vessel sails on, and the pulley's tick "Only when
the cable reaches it". Each step's ``do`` is the button's own call, or what the button's clicks end in. The test
tour's set "second_end" (``tour_sets/second_end.py``) runs these steps.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from ..lesson import Lesson, Step, lesson

SET = "second_end"
MOVING_ROOT, LATER_ROOT = "TEST.MOVING", "TEST.LATER"
RIG_AT = (0.0, 9.0, 0.0)            # m: the pulley rig stands this far to port of the stern
ANIM = "Over the stern"
FPS = 25
LET_GO_FRAME = 231                  # 9.2 s: the block is near the seabed
SETTLE, SPEED_KN = 2.0, 3.0
DRAFT, DEPTH, LAYBACK, LAID = 2.0, 15.0, 25.0, 40.0
FRAME_TILT = math.radians(7.0)      # (10° would dip the arm's back end into its pedestal)
CABLE_MBR, WIRE_MBR = 0.35, 0.1     # m: the data sheets' smallest bends (the test model's sheaves are small)
MM = 0.001


# ---------------------------------------------------------------------------------------------------------------------
# the two models and their motion
# ---------------------------------------------------------------------------------------------------------------------

def _root(scene, name):
    from .. import build
    return next((o for o in build.model_roots(scene) if o.get(build.PROP_NAME) == name), None)


def _part(scene, name, root_name=MOVING_ROOT):
    from .. import build
    root = _root(scene, root_name)
    hits = sorted((o for o in scene.objects if o.get(build.PROP_NAME) == name
                   and (root is None or build.model_root_of(o) is root)),
                  key=lambda o: str(o.get(build.PROP_UID, o.name)))
    return hits[0] if hits else None


def arrange(scene) -> None:
    """The pulley rig beside the stern, the joints of both and the animation "Over the stern" (the Winch lesson and
    Basics teach these; this one starts from them). Called by a new project and by step 1, once."""
    from .. import joints, paths
    moving, rig = _root(scene, MOVING_ROOT), _root(scene, LATER_ROOT)
    if moving is None or rig is None:
        return
    if not rig.get("fr_lesson_placed"):
        rig.location = rig.location + Vector(RIG_AT)
        rig["fr_lesson_placed"] = True
        bpy.context.view_layer.update()
    s = scene.fresing
    if joints.find(scene, "Travel") is not None:
        return
    m = moving.matrix_world.copy()

    def at(x, y, z):
        return m @ Vector((x * MM, y * MM, z * MM))

    def way(x, y, z):
        return (m.to_3x3() @ Vector((x, y, z))).normalized()

    with joints._batch(scene):
        joints.create(scene, "SLIDE", [_part(scene, "CARRIER.ASM")], at(8000, 0, 7300), way(-1, 0, 0), name="Travel")
        joints.create(scene, "ROTATE", [_part(scene, "HANGER.ASM")], at(8000, 0, 6500), way(0, 1, 0), name="Tilt")
        joints.create(scene, "SLIDE", [_part(scene, "LOWER.ASM")], at(8000, 0, 5150), way(0, 0, -1), name="Lower")
        arm = _part(scene, "TILT ARM.ASM", LATER_ROOT)
        joints.create(scene, "ROTATE", [arm], rig.matrix_world @ Vector((1.5, 0.0, 3.9)), Vector((0.0, -1.0, 0.0)),
                      name="Frame tilt")
    for jname, hi in (("Travel", 12.0), ("Tilt", math.radians(40.0)), ("Lower", 12.0),
                      ("Frame tilt", FRAME_TILT * 2)):
        j = joints.find(scene, jname)
        if j.kind == "ROTATE":
            j.rot_min, j.rot_max = 0.0, hi
        else:
            j.slide_min, j.slide_max = 0.0, hi
        j.use_limits = True
    a = s.animations.add()
    a.name, a.tail, a.fps = ANIM, 0.0, str(FPS)
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    for jname, start, dur, to in (("Travel", 0.0, 4.0, 10.5), ("Tilt", 4.0, 1.0, math.radians(30.0)),
                                  ("Lower", 5.0, 4.0, 9.0), ("Lower", 9.5, 2.0, 4.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", jname, start, dur, "SMOOTH"
        b.use_from = True
        if jname == "Tilt":
            b.to_angle = to
        else:
            b.to_dist = to
    s.animations_index = len(s.animations) - 1
    bpy.context.view_layer.update()


def _import(scene):
    """Import STEP… of the stern, then of the pulley rig (Draft); the rig put beside it, the joints and the motion."""
    from .. import tour
    for m in tour.SETS[SET].models:
        want = MOVING_ROOT if "moving" in m else LATER_ROOT
        if _root(scene, want) is not None:
            continue
        res = bpy.ops.fresing.import_step(filepath=m, quality="draft")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Import STEP returned {res}")
    arrange(scene)


def _ready(scene) -> bool:
    from .. import joints
    return joints.find(scene, "Frame tilt") is not None


# ---------------------------------------------------------------------------------------------------------------------
# the cable and the wire
# ---------------------------------------------------------------------------------------------------------------------

def _from_part(scene, part: str):
    from .. import build
    for it in scene.fresing.cables:
        if it.part is not None and it.part.get(build.PROP_NAME) == part:
            return it
    return None


def cable(scene):
    return _from_part(scene, "CABLE")


def wire(scene):
    return _from_part(scene, "LIFT WIRE")


def _active(scene, it) -> None:
    names = [c.name for c in scene.fresing.cables]
    if it is not None and it.name in names:
        scene.fresing.cables_index = names.index(it.name)


def _add_cable(scene, part: str):
    if _from_part(scene, part) is not None:
        return
    ob = _part(scene, part)
    res = bpy.ops.fresing.cable_add(part=ob.name)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add cable returned {res}")


def _read(scene):
    _add_cable(scene, "CABLE")
    cable(scene).mbr = CABLE_MBR


def _read_done(scene) -> bool:
    it = cable(scene)
    return it is not None and _near(it.mbr, CABLE_MBR, 0.005)


def _read_why(scene) -> str:
    return "" if cable(scene) is None else f"type the cable's Min. bend from its data sheet: {CABLE_MBR:g} m"


def in_sea(scene) -> bool:
    it = cable(scene)
    return it is not None and it.b_kind == "SEA"


def _near(a, b, tol=0.05) -> bool:
    return abs(float(a) - float(b)) <= tol


def _sea(scene):
    """5 Scene & Render > Background: Open sea, water level 2 m, 15 m deep; Cables and paths > Into the sea, layback
    20 m, on the seabed 40 m."""
    s = scene.fresing
    if s.background != "SEA":
        s.background = "SEA"
    s.water_level, s.sea_depth = DRAFT, DEPTH
    it = cable(scene)
    _active(scene, it)
    if it.b_kind != "SEA":
        res = bpy.ops.fresing.cable_sea_add()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Into the sea returned {res}")
    it = cable(scene)
    it.sea_depth, it.sea_layback, it.sea_laid = DEPTH, LAYBACK, LAID


def _sea_done(scene) -> bool:
    s = scene.fresing
    it = cable(scene)
    return (in_sea(scene) and s.background == "SEA" and _near(s.water_level, DRAFT)
            and _near(_depth(s, it), DEPTH) and _near(it.sea_layback, LAYBACK))


def _depth(s, it) -> float:
    """The water depth the cable lies in: its own Water depth, or (0) the sea's."""
    return it.sea_depth if it.sea_depth > 0.0 else s.sea_depth


def _sea_why(scene) -> str:
    s = scene.fresing
    it = cable(scene)
    if not in_sea(scene):
        return ""
    off = []
    if s.background != "SEA":
        off.append("Open sea in 5 Scene & Render > Background")
    if not _near(s.water_level, DRAFT):
        off.append(f"water level {DRAFT:g} m (it is {s.water_level:g})")
    if not _near(_depth(s, it), DEPTH):
        off.append(f"water depth {DEPTH:g} m (it is {_depth(s, it):g})")
    if not _near(it.sea_layback, LAYBACK):
        off.append(f"layback {LAYBACK:g} m (it is {it.sea_layback:g})")
    return ("set " + ", ".join(off)) if off else ""


def _tight(scene):
    _add_cable(scene, "LIFT WIRE")
    it = wire(scene)
    _active(scene, it)
    it.look = "ROPE"
    wire(scene).mbr = WIRE_MBR
    wire(scene).keep_tight = True


def _tight_done(scene) -> bool:
    it = wire(scene)
    return it is not None and bool(it.keep_tight) and it.look == "ROPE" and _near(it.mbr, WIRE_MBR, 0.005)


def _tight_why(scene) -> str:
    it = wire(scene)
    if it is None:
        return "select the thin grey lift wire over the trolley's head sheave, then Add cable"
    off = []
    if it.look != "ROPE":
        off.append("look Wire rope")
    if not _near(it.mbr, WIRE_MBR, 0.005):
        off.append(f"Min. bend {WIRE_MBR:g} m (under More)")
    if not it.keep_tight:
        off.append("tick Winch keeps it tight")
    return ("set " + ", ".join(off)) if off else ""


def sheave_index(scene):
    it = cable(scene)
    return next((k for k, c in enumerate(it.contacts) if c.name == "SHEAVE"), None) if it is not None else None


def _let_go(scene):
    """Playhead at 9.2 s (frame 231): Let go here for the cable's start, then for the SHEAVE contact."""
    from .. import paths
    scene.frame_set(LET_GO_FRAME)
    for which in ("a", str(sheave_index(scene))):
        it = cable(scene)
        if paths.let_go_frame(it, which) < 0:
            paths.let_go(scene, it, which, LET_GO_FRAME)


def _let_go_done(scene) -> bool:
    from .. import paths
    it = cable(scene)
    k = sheave_index(scene)
    return (it is not None and k is not None and abs(paths.let_go_frame(it, "a") - LET_GO_FRAME) <= 5
            and abs(paths.let_go_frame(it, str(k)) - LET_GO_FRAME) <= 5)


def _let_go_why(scene) -> str:
    from .. import paths
    it = cable(scene)
    k = sheave_index(scene)
    if it is None or k is None:
        return ""
    got = [paths.let_go_frame(it, w) for w in ("a", str(k))]
    if got[0] < 0:
        return "Let go here for the cable's start too (under the list, with nothing picked in the contacts)"
    if got[1] < 0:
        return "now pick SHEAVE in the list of what the cable touches, and Let go here again"
    return f"let go at frame {LET_GO_FRAME} (9.2 s): move the playhead there, take back and Let go again"


def _settle(scene):
    w = scene.fresing.weather
    w.enabled = True
    w.vessel_speed = SPEED_KN
    it = cable(scene)
    it.sea_speed = "WEATHER"
    it.sea_settle = SETTLE


def _settle_done(scene) -> bool:
    w = scene.fresing.weather
    it = cable(scene)
    return (it is not None and w.enabled and w.vessel_speed > 0.0 and it.sea_speed == "WEATHER"
            and _near(it.sea_settle, SETTLE, 0.3))


def _settle_why(scene) -> str:
    w = scene.fresing.weather
    it = cable(scene)
    if it is None:
        return ""
    off = []
    if not w.enabled:
        off.append("tick Weather & time (5 Scene & Render)")
    elif w.vessel_speed <= 0.0:
        off.append(f"Vessel (kn) {SPEED_KN:g}")
    if it.sea_speed != "WEATHER":
        off.append("Vessel speed: from Weather & time")
    if not _near(it.sea_settle, SETTLE, 0.3):
        off.append(f"Settles in {SETTLE:g} s")
    return "; ".join(off)


# ---------------------------------------------------------------------------------------------------------------------
# the pulley the cable reaches later
# ---------------------------------------------------------------------------------------------------------------------

def later_wire(scene):
    from .. import build
    rig = _root(scene, LATER_ROOT)
    for it in scene.fresing.cables:
        for c in it.contacts:
            if c.name == "PULLEY" and c.carrier is not None and build.model_root_of(c.carrier) is rig:
                return it
    return next((it for it in scene.fresing.cables
                 if it.part is None and any(c.name == "PULLEY" for c in it.contacts)), None)


def pulley_index(scene):
    it = later_wire(scene)
    return next((k for k, c in enumerate(it.contacts) if c.name == "PULLEY"), None) if it is not None else None


def clicks(scene):
    """The clicks of Draw cable route on the pulley rig: the start post's face, the pulley (from above, flipped: round
    its underside, the only way it can be drawn now), the end post's face."""
    from .. import drawn, hover, paths
    rig = _root(scene, LATER_ROOT)
    off = rig.matrix_world.translation
    dg = bpy.context.evaluated_depsgraph_get()

    def cast(x, y, z, d):
        return hover.cast(scene, dg, Vector((x * MM, y * MM, z * MM)) + off, Vector(d))

    a = drawn.spot(*cast(8600, 0, 4500, (-1, 0, 0)))
    b = drawn.spot(*cast(-1000, 0, 4500, (1, 0, 0)))
    pulley = _part(scene, "PULLEY", LATER_ROOT)
    hit = off + Vector((4500.0 * MM, 0.0, (3900.0 + 400.0 - 60.0) * MM))
    return paths, a, (pulley, hit, True), b


def _draw(scene):
    if later_wire(scene) is not None:
        return
    paths, a, wheel, b = clicks(scene)
    item, _notes = paths.draw_cable(scene, a, [wheel], b, name="Guide wire", diameter=0.12)
    item.mbr = 0.1
    _active(scene, later_wire(scene))


def _draw_done(scene) -> bool:
    return later_wire(scene) is not None


def _tick(scene):
    from .. import paths
    it = later_wire(scene)
    k = pulley_index(scene)
    _active(scene, it)
    if not paths.reaches_later(it.contacts[k]):
        paths.set_reaches_later(scene, it, k, True)


def _tick_done(scene) -> bool:
    from .. import paths
    it = later_wire(scene)
    k = pulley_index(scene)
    return it is not None and k is not None and paths.reaches_later(it.contacts[k])


def frame_step(scene):
    a = scene.fresing.animations.get(ANIM)
    return next((b for b in (a.blocks if a is not None else ()) if b.kind == "JOINT" and b.joint == "Frame tilt"),
                None)


def _frame_step(scene):
    """6 Animation: Add step > Move joint, Frame tilt to 10°, Starts At 0 s, 4 s."""
    s = scene.fresing
    a = s.animations.get(ANIM)
    s.animations_index = list(s.animations).index(a)
    b = frame_step(scene)
    if b is None:
        a.blocks_index = len(a.blocks) - 1
        res = bpy.ops.fresing.block_add(kind="JOINT")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add step returned {res}")
        b = a.blocks[len(a.blocks) - 1]
        b.joint = "Frame tilt"
    b.start_rule, b.start, b.duration, b.easing = "AT", 0.0, 4.0, "SMOOTH"
    b.use_from, b.to_angle = True, FRAME_TILT
    b.name = "The frame tilts"


def _frame_done(scene) -> bool:
    b = frame_step(scene)
    return (b is not None and _near(b.to_angle, FRAME_TILT, math.radians(0.5)) and b.start < 0.05
            and _near(b.duration, 4.0, 0.3))


def _frame_why(scene) -> str:
    b = frame_step(scene)
    if b is None:
        return ""
    return "set the step's Move to 7°, Starts At 0 s, Duration 4 s"


def _build(scene):
    s = scene.fresing
    s.animations_index = list(s.animations).index(s.animations.get(ANIM))
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _built(scene) -> bool:
    return scene.fresing.anim_baked == ANIM and _frame_done(scene) and _tick_done(scene) and _let_go_done(scene)


SECOND_END = lesson(Lesson(
    "second_end", "The second end over the quadrant",
    "The cable's last end carried over the stern: into the sea with its hang-off moving, the lift wire kept tight, the "
    "end let go onto the seabed, and a pulley the cable meets only after its frame has tilted",
    [
        Step("import.step", "The stern and a pulley rig",
             "A gantry over the stern carries a trolley, a tilting hanger and a block with a sheave – it stands in for "
             "the quadrant. Beside it a pulley rig. The joints and the motion \"Over the stern\" are ready.",
             more="Joints and motions are made as in Winch and Basics; this lesson is about the cable.",
             do=_import, done=_ready),
        Step("offshore.cables", "The cable end",
             "The black cable is selected for you: press Add cable (4 Motion > Cables and paths). It goes round the "
             f"sheave and over the horn. Then open More in its box and type its data sheet's Min. bend {CABLE_MBR:g} m.",
             more="Lost the selection? Click CABLE in 2 Structure.",
             parts=("CABLE",), select=("CABLE",), do=_read, done=_read_done, why=_read_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_add"}),
        Step("offshore.sea_cable", "Into the sea",
             f"Open sea, water level {DRAFT:g} m, depth {DEPTH:g} m (5 Scene & Render > Background). In the cable's "
             f"box: Into the sea, then Layback {LAYBACK:g} m there. The hang-off moves to the sheave past the horn.",
             do=_sea, done=_sea_done, why=_sea_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_sea_add"}),
        Step("offshore.moving_cable", "The winch keeps the lift wire tight",
             "The grey lift wire is selected for you: press Add cable. In its box: look Wire rope, open More for "
             f"Min. bend {WIRE_MBR:g} m, and tick Winch keeps it tight: its winch pays out as the trolley travels.",
             parts=("LIFT WIRE",), select=("LIFT WIRE",), do=_tight, done=_tight_done, why=_tight_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_add"}),
        Step("offshore.moving_cable", "Let go",
             "Pick CABLE in the cable list and move the playhead to 9.2 s (frame 231). Press the broken-chain button "
             "beside the start's end, then pick SHEAVE in what the cable touches and press Let go here.",
             more="What is let go stays where it was at that frame and lies on the seabed; the block is lifted away.",
             do=_let_go, done=_let_go_done, why=_let_go_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_let_go"}),
        Step("offshore.settle", "It lies down on the seabed",
             f"5 Scene & Render: tick Weather & time, Vessel (kn) {SPEED_KN:g}. In the cable's Into the sea fold: Vessel "
             f"speed from Weather & time, Settles in {SETTLE:g} s: the bight lays itself flat as the vessel sails on.",
             do=_settle, done=_settle_done, why=_settle_why,
             point={"panel": "FRESING_PT_cables", "prop": "sea_settle"}),
        Step("paths.draw_cable", "A guide wire past a pulley",
             "Cables and paths > Draw cable route: click the post on the right, the pulley (click it twice: it goes "
             "round the other side), then the post on the left, Enter.",
             more="The pulley sits on a tilting arm, 20 cm under the wire: the wire cannot bend round it yet.",
             parts=("START POST", "PULLEY", "END POST"), do=_draw, done=_draw_done,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_draw"}),
        Step("paths.draw_cable", "Only when the cable reaches it",
             "Pick PULLEY in the list of what the wire touches and tick Only when the cable reaches it: the wire runs "
             "straight past until the pulley meets it.",
             do=_tick, done=_tick_done, point={"panel": "FRESING_PT_cables", "button": "fresing.cable_contact_later"}),
        Step("animation.motor", "The frame tilts",
             "6 Animation, Over the stern: Add step > Move joint, Frame tilt, 7°, Starts at 0 s, 4 s.",
             do=_frame_step, done=_frame_done, why=_frame_why,
             point={"panel": "FRESING_PT_animation", "button": "fresing.block_add"}),
        Step("animation.build", "Build & play",
             "Build & play: the trolley goes aft, the end goes over the stern and down, is let go and lies on the "
             "seabed. Beside it the frame tilts and the pulley lifts the guide wire.",
             parts=("GANTRY", "PULLEY", "START POST", "END POST"), do=_build, done=_built, play=True),
    ], arrange=arrange))
