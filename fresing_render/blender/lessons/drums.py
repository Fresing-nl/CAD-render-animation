"""The lesson "Drums and carousels" (task 0771): a winch drum and a carousel on the public spooling test model
(test_spool.step, tools/make_test_spool.py: a winch whose wire rope runs from a spiral-grooved drum over a level-wind
sheave to a weight; beside it a carousel whose power cable comes off its coil round a guide sheave on a slewing arm).
12 steps: the level wind's slide joint, the wire read from CAD and given its kind (Wire rope: the CAD sheaves stop
warning), Add drum (the app makes the drum's joint – and warns of the fleet angle), the level wind follows the layer
(the warning goes), a full drum, the arm's slew joint, the power cable read with a kind and a standard size, the served
look, Add carousel with the arm following, and a Run motor step that pays the wire out, built and played.

Each step's ``do`` is the button's own call (``bpy.ops.fresing.…``), or for a click on the model the function the
click ends in (Add joint's click → ``joints.create``; Add drum's click on the barrel → ``fresing.spool_add`` with the
part and the axis the click reads). The test tour's set "drums" (``tour_sets/drums.py``) runs these steps: View, Show
me and Build it yourself make the same project.
"""

from __future__ import annotations

import math

import bpy

from ..lesson import Lesson, Step, lesson

ROOT = "TEST.SPOOL"
WIRE_PART, POWER_PART = "WIRE ROPE", "POWER CABLE"
DRUM_AXIS = ((0.0, 0.0, 450.0), (0.0, 1.0, 0.0))        # model mm: the drum's axis (a point, its direction)
TURNTABLE_AXIS = ((4000.0, 0.0, 0.0), (0.0, 0.0, 1.0))  # ... the carousel's
LEVEL_AT = (800.0, 0.0, 300.0)                          # the level wind slides along the rail (+Y) here
ARM_AT = (6600.0, 0.0, 0.0)                             # the arm slews about its standing post here
LEVEL, ARM_SLEW = "LEVEL WIND.ASM slide", "ARM.ASM rotate"   # the names Add joint gives them (task 0771)
FULL = 150.0                     # m: "On it at start" for a nearly full drum (it holds ~207 m; the follower's
                                 # drum, its barrel clicked elsewhere, held 166 m – task 0771)
POWER_SIZE = "P40"               # the power cable's standard size: Ø 40 mm
SPEED, SECONDS = 12.0, 10.0      # the wire pays out 12 m/min for 10 s: 2 m
ANIM = "Drum pays out"


def _root(scene):
    from .. import build
    return next((o for o in build.model_roots(scene) if o.get(build.PROP_NAME) == ROOT), None)


def _part(scene, name):
    from .. import build
    hits = sorted((o for o in scene.objects if o.get(build.PROP_NAME) == name),
                  key=lambda o: str(o.get(build.PROP_UID, o.name)))
    return hits[0] if hits else None


def _world(scene, at_mm, axis=None):
    """A model point (mm) – and a direction – in world."""
    from mathutils import Matrix, Vector
    root = _root(scene)
    m = root.matrix_world if root is not None else Matrix()
    p = m @ (Vector(at_mm) * 0.001)
    return p if axis is None else (p, (m.to_3x3() @ Vector(axis)).normalized())


def _model(scene) -> bool:
    return _root(scene) is not None and _part(scene, "WINCH DRUM") is not None


def _import(scene):
    from .. import tour
    model = tour.SETS["drums"].models[0]
    res = bpy.ops.fresing.import_step(filepath=model, quality="draft")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Import STEP returned {res}")


# ---------------------------------------------------------------------------------------------------------------------
# joints
# ---------------------------------------------------------------------------------------------------------------------

def _joint(scene, part, kind, along):
    """The joint of ``kind`` that moves ``part`` (by name) with its axis along ``along`` (world, within 18°), however
    it was made, or None."""
    from mathutils import Vector

    from .. import joints
    want = Vector(along).normalized()
    for j in scene.fresing.joints:
        if j.kind != kind or not any(m.obj is not None and m.obj.get("fr_name") == part for m in j.members):
            continue
        try:
            if abs(joints.axis_world(j)[1].normalized().dot(want)) > 0.95:
                return j
        except Exception:  # noqa: BLE001
            continue
    return None


def level_joint(scene):
    return _joint(scene, "LEVEL WIND.ASM", "SLIDE", _world(scene, (0, 0, 0), DRUM_AXIS[1])[1])


def arm_joint(scene):
    return _joint(scene, "ARM.ASM", "ROTATE", _world(scene, (0, 0, 0), TURNTABLE_AXIS[1])[1])


def _any_joint_why(part, kind, words, good):
    def why(scene) -> str:
        if good(scene) is None and any(j.kind == kind and any(m.obj is not None and m.obj.get("fr_name") == part for m in j.members)
               for j in scene.fresing.joints):
            return (f"the joint does not run {words}: click the eyedropper beside Axis (4 Motion > Joints > Set-up), "
                    "then the face it runs along – or Do it for me")
        return ""
    return why


def _level(scene):
    """Add slide joint, then a click on the level wind's rail (its long side runs along the drum): the carriage slides
    along it."""
    from .. import joints
    if level_joint(scene) is not None:
        return
    ob = _part(scene, "LEVEL WIND.ASM")
    p, d = _world(scene, LEVEL_AT, (0.0, 1.0, 0.0))
    with joints._batch(scene, objs=[ob]):
        joints.create(scene, "SLIDE", [ob], p, d, name=LEVEL)


def _arm(scene):
    """Add rotate joint, then a click on the arm's round slew post: the arm turns about it."""
    from .. import joints
    if arm_joint(scene) is not None:
        return
    ob = _part(scene, "ARM.ASM")
    p, d = _world(scene, ARM_AT, (0.0, 0.0, 1.0))
    with joints._batch(scene, objs=[ob]):
        joints.create(scene, "ROTATE", [ob], p, d, name=ARM_SLEW)


def _wiggle(get, amount):
    def show(scene, t):
        from .. import joints
        j = get(scene)
        if j is not None:
            joints.set_value(j, amount * math.sin(math.pi * min(1.0, max(0.0, t))))
    return show


# ---------------------------------------------------------------------------------------------------------------------
# the cables
# ---------------------------------------------------------------------------------------------------------------------

def cable_of(scene, part):
    """The cable read from the CAD part ``part`` (by name), or None."""
    from .. import paths
    for it in paths.items(scene):
        ob = getattr(it, "part", None)
        if ob is not None and ob.get("fr_name") == part:
            return it
    return None


def wire(scene):
    return cable_of(scene, WIRE_PART)


def power(scene):
    return cable_of(scene, POWER_PART)


def _active(scene, it) -> None:
    s = scene.fresing
    names = [c.name for c in s.cables]
    if it is not None and it.name in names:
        s.cables_index = names.index(it.name)


def _read(part):
    def do(scene):
        """Click the CAD cable in the 3D view, then Add cable (Cables and paths): the app reads it from the part."""
        if cable_of(scene, part) is not None:
            return
        res = bpy.ops.fresing.cable_add(part=_part(scene, part).name)
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add cable returned {res}")
    return do


def _wire_kind(scene):
    it = wire(scene)
    _active(scene, it)
    it.cable_kind = "ROPE"


def _wire_kinded(scene) -> bool:
    it = wire(scene)
    return it is not None and it.cable_kind == "ROPE"


def _power(scene):
    """Add cable on the power cable, then under the list Kind Power cable and Size 40 mm."""
    _read(POWER_PART)(scene)
    it = power(scene)
    _active(scene, it)
    if it.cable_kind != "POWER":
        it.cable_kind = "POWER"
    it = power(scene)
    if it.size_id != POWER_SIZE:
        it.size = POWER_SIZE


def _power_ok(scene) -> bool:
    it = power(scene)
    return it is not None and it.cable_kind == "POWER" and abs(float(it.diameter) - 0.04) < 0.0005


def _power_why(scene) -> str:
    it = power(scene)
    if it is None:
        return ""
    if it.cable_kind != "POWER":
        return "under the list: Kind Power cable"
    return "under the list: Size 40 mm (the standard size nearest the CAD cable's Ø)"


def _served(scene):
    it = power(scene)
    _active(scene, it)
    it.look = "SERVED"


def _is_served(scene) -> bool:
    it = power(scene)
    return it is not None and it.look == "SERVED"


# ---------------------------------------------------------------------------------------------------------------------
# the drum and the carousel
# ---------------------------------------------------------------------------------------------------------------------

def spool_of(scene, it, kind):
    """The drum or carousel (``kind``) the cable ``it`` comes off, or None."""
    from .. import spool
    if it is None:
        return None
    for sp in scene.fresing.spools:
        if sp.cable == it.name and sp.kind == kind:
            return spool.find(scene, sp.name)
    return None


def drum(scene):
    return spool_of(scene, wire(scene), "DRUM")


def carousel(scene):
    return spool_of(scene, power(scene), "CAROUSEL")


def _add(kind, part, cable_get, axis):
    def do(scene):
        """Add drum / Add carousel, then a click on the barrel / turntable (the click gives its round face's axis)."""
        it = cable_get(scene)
        if spool_of(scene, it, kind) is not None:
            return
        _active(scene, it)
        o, d = _world(scene, axis[0], axis[1])
        res = bpy.ops.fresing.spool_add(kind=kind, part=_part(scene, part).name, cable=it.name, has_axis=True,
                                        axis_o=tuple(o), axis_d=tuple(d))
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add {kind.lower()} returned {res}")
    return do


def _spools_index(scene, sp) -> None:
    s = scene.fresing
    names = [x.name for x in s.spools]
    if sp is not None and sp.name in names:
        s.spools_index = names.index(sp.name)


def _follows(get_spool, get_joint):
    def done(scene) -> bool:
        sp, j = get_spool(scene), get_joint(scene)
        return sp is not None and j is not None and any(f.joint == j.name for f in sp.followers)
    return done


def _follow(get_spool, get_joint):
    def do(scene):
        """This joint follows the layer: pick the joint in the list."""
        from .. import spool
        sp, j = get_spool(scene), get_joint(scene)
        if any(f.joint == j.name for f in sp.followers):
            return
        _spools_index(scene, sp)
        spool.add_follower(scene, sp, j.name)
    return do


def _full(scene):
    """In the drum's settings: On it at start 150 m."""
    sp = drum(scene)
    _spools_index(scene, sp)
    sp.wound = FULL


def _is_full(scene) -> bool:
    sp = drum(scene)
    return sp is not None and float(sp.wound) >= FULL - 0.5


def _carousel_ok(scene) -> bool:
    return _follows(carousel, arm_joint)(scene)


def _carousel(scene):
    _add("CAROUSEL", "TURNTABLE", power, TURNTABLE_AXIS)(scene)
    _follow(carousel, arm_joint)(scene)


def _carousel_why(scene) -> str:
    if carousel(scene) is not None:
        return "now the arm: This joint follows the layer, pick ARM.ASM rotate"
    if power(scene) is not None and drum(scene) is not None and spool_of(scene, power(scene), "DRUM") is not None:
        return "the power cable was put on a drum: Remove it (−) and press Add carousel, then click the turntable"
    return ""


def _drum_why(scene) -> str:
    it = wire(scene)
    if it is not None and spool_of(scene, it, "CAROUSEL") is not None:
        return "the wire was put on a carousel: Remove it (−) and press Add drum, then click the drum's barrel"
    return ""


# ---------------------------------------------------------------------------------------------------------------------
# the film
# ---------------------------------------------------------------------------------------------------------------------

def _near(a, b, tol=0.05) -> bool:
    return abs(float(a) - float(b)) <= tol


def pay_step(scene):
    """(animation, step): a Run motor step on the wire's speed at ``SPEED`` m/min for ``SECONDS`` s, or None."""
    it = wire(scene)
    if it is None or not it.joint:
        return None
    for a in scene.fresing.animations:
        for b in a.blocks:
            if (b.kind == "MOTOR" and b.joint == it.joint and _near(b.speed_mmin, SPEED)
                    and _near(b.duration, SECONDS)):
                return a, b
    return None


def _motor(scene):
    """Cables and paths: Add a Run motor step (the wire chosen), then in 6 Animation 12 m/min for 10 s; Build & play."""
    s = scene.fresing
    got = pay_step(scene)
    if got is None:
        it = wire(scene)
        mine = next(((a, b) for a in s.animations for b in a.blocks if b.kind == "MOTOR" and b.joint == it.joint),
                    None)
        if mine is None:
            _active(scene, it)
            res = bpy.ops.fresing.cable_motor_step()
            if res != {"FINISHED"}:
                raise RuntimeError(f"Add a Run motor step returned {res}")
            a = s.animations[s.animations_index]
            b = a.blocks[len(a.blocks) - 1]
        else:
            a, b = mine
        if s.animations.get(ANIM) is None:
            a.name = ANIM
        a.tail, a.fps = 0.0, "25"
        a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
        b.start, b.duration, b.easing, b.speed_mmin = 0.0, SECONDS, "LINEAR", SPEED
        got = pay_step(scene)
    s.animations_index = list(s.animations).index(got[0])
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _built(scene) -> bool:
    got = pay_step(scene)
    return got is not None and scene.fresing.anim_baked == got[0].name


def _motor_why(scene) -> str:
    it = wire(scene)
    if it is None:
        return ""
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "MOTOR" and b.joint == it.joint:
                if not (_near(b.speed_mmin, SPEED) and _near(b.duration, SECONDS)):
                    return f"in 6 Animation: the step's Speed {SPEED:g} m/min and Duration {SECONDS:g} s"
                return "now Build & play"
    return ""


def _drum_status(scene) -> str:
    from .. import spool
    sp = drum(scene)
    return "" if sp is None else spool.status(scene, sp)[0]


DRUMS = lesson(Lesson(
    "drums", "Drums and carousels",
    "A winch drum with its level wind and a carousel with its loading arm: the cables read from CAD, their kinds and "
    "the served look, the drum filled, the arm and the level wind following the layer, the wire paid out",
    [
        Step("import.step", "A winch drum and a carousel",
             "Two machines are in: on the left a winch – its wire rope runs from the drum over the sheave on a level "
             "wind down to a weight; on the right a carousel whose power cable comes off its coil round the guide "
             "sheave on a slewing arm.",
             more="Their wire and cable are stiff CAD solids: you read them as cables, then the drum and the carousel "
                  "make them come off wrap by wrap. Draft quality is enough to learn on.",
             do=_import, done=_model),
        Step("joints.slide", "The level wind slides: a slide joint",
             "The level wind is selected. Add slide joint (4 Motion > Joints), then click the short end face of "
             "its rail on the base: the carriage with its sheave slides along the drum.",
             more="A level wind lays the wire wrap by wrap: as the drum turns, it goes along the drum one groove per "
                  "turn. You never drive it yourself – the drum does (five steps on).",
             parts=("LEVEL WIND.ASM", "LEVEL WIND RAIL"), select=("LEVEL WIND.ASM",), do=_level,
             done=lambda sc: level_joint(sc) is not None,
             why=_any_joint_why("LEVEL WIND.ASM", "SLIDE", "along the drum", level_joint),
             show=_wiggle(level_joint, 0.15)),
        Step("offshore.cables", "Read the wire rope",
             "Click the wire rope in the 3D view, then Add cable (4 Motion > Cables and paths): the app reads it from "
             "the CAD part – from the drum over the sheave to the weight. It warns: the wire bends tighter than its "
             "smallest bend.",
             more="Without a kind the smallest bend is 10 × Ø: a 20 mm wire may not bend tighter than 0.2 m, and this "
                  "sheave is 0.1 m. The next step fixes that the right way.",
             parts=(WIRE_PART,), do=_read(WIRE_PART), done=lambda sc: wire(sc) is not None,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_add"}),
        Step("paths.cable_kinds", "Its kind: Wire rope",
             "Under the list pick Kind: Wire rope. The look turns to steel strands, the Size reads As measured in the "
             "CAD file, and the bends round the CAD sheaves are no longer judged.",
             more="A wire rope bends by the rope rule (a sheave at least 20 × the rope's Ø), and the sheaves the CAD "
                  "model already wraps it round are its designer's choice: they are not judged. A kind brings its "
                  "look, its colours and its standard sizes.",
             do=_wire_kind, done=_wire_kinded, point={"panel": "FRESING_PT_cables", "prop": "cable_kind"}),
        Step("offshore.spool", "The wire comes off a drum",
             "Add drum (4 Motion > Drums and carousels), then click the drum's barrel: the app makes the drum's "
             "joint, reads its layers and draws the wire on it. It warns in red: Fleet angle 13.8°.",
             more="From now on the drum turns as fast as the wire pays out – faster as the layers get smaller. The "
                  "fleet angle: the wire runs from the drum's far flange to the sheave at 13.8° – far more than the "
                  "1.5° a grooved drum likes. A level wind is the answer.",
             parts=("WINCH DRUM",), do=_add("DRUM", "WINCH DRUM", wire, DRUM_AXIS),
             done=lambda sc: drum(sc) is not None, why=_drum_why,
             point={"panel": "FRESING_PT_spools", "button": "fresing.spool_add"}),
        Step("offshore.spool", "The level wind follows the layer",
             "This joint follows the layer (under the drum's settings), pick LEVEL WIND.ASM slide (the level "
             "wind's joint): it goes along the drum with "
             "the wrap being paid out, and the red fleet angle goes.",
             more="It goes back and forth one groove per turn and turns round at the flanges – Across the drum, "
                  "picked by itself for a slide joint along the drum.",
             parts=("LEVEL WIND.ASM",), do=_follow(drum, level_joint), done=_follows(drum, level_joint),
             point={"panel": "FRESING_PT_spools", "button": "fresing.spool_follower_add"},
             told=lambda sc: _drum_status(sc)),
        Step("offshore.spool", "A full drum",
             f"In the drum's settings type On it at start: {FULL:g} m. The drum fills nearly to its flanges – "
             "every layer is wire, with its climbs at the flanges.",
             more="The app read 50 m from where the CAD wire leaves the drum; the line under the list says how much "
                  "it holds (about 207 m). More than that is refused: Overfills. Pay out more than is on it and it says "
                  "Runs empty – the drum stops at its anchor.",
             parts=("WINCH DRUM",), do=_full, done=_is_full, point={"panel": "FRESING_PT_spools", "prop": "wound"}),
        Step("joints.rotate", "The arm slews: a rotate joint",
             "The carousel's arm is selected. Add rotate joint, then click its round slew post: the arm turns about "
             "the standing post with its guide sheave.",
             parts=("ARM.ASM",), select=("ARM.ASM",), do=_arm, done=lambda sc: arm_joint(sc) is not None,
             why=_any_joint_why("ARM.ASM", "ROTATE", "about a standing axis", arm_joint),
             show=_wiggle(arm_joint, math.radians(15.0))),
        Step("paths.cable_kinds", "The power cable: a kind and a standard size",
             "Click the power cable, Add cable; then under the list Kind Power cable and Size 40 mm: a standard size "
             "sets the diameter and the smallest bend at once.",
             more="Change the diameter or the Min. bend by hand and the Size reads Custom. Offshore power cable has "
                  "the big sizes (100 – 300 mm): too thick for this small carousel's guide sheave.",
             parts=(POWER_PART,), do=_power, done=_power_ok, why=_power_why,
             point={"panel": "FRESING_PT_cables", "prop": "size"}),
        Step("offshore.served_cable", "The served look",
             "Look: Served cable (yarn). The cable gets black yarn wound round it with two yellow marker lines that "
             "spiral round it once per metre – they run along as it pays out.",
             more="That is how large export and array cables look. Pitch, the bands' width and the yarn are in its "
                  "settings below.",
             parts=(POWER_PART,), do=_served, done=_is_served, point={"panel": "FRESING_PT_cables", "prop": "look"}),
        Step("offshore.spool", "The cable comes off a carousel, the arm follows",
             "Add carousel, click the turntable; then This joint follows the layer, pick ARM.ASM rotate (the arm's "
             "joint): the arm swings so "
             "its guide stays over the turn being paid out.",
             more="The top layer gets smaller turn by turn while the carousel turns. The arm swings inwards or "
                  "outwards layer by layer (Arm over the coil).",
             parts=("TURNTABLE", "ARM.ASM"), do=_carousel, done=_carousel_ok, why=_carousel_why,
             point={"panel": "FRESING_PT_spools", "button": "fresing.spool_add", "text": "Add carousel"}),
        Step("animation.motor", "The drum pays out: Build and play",
             "Choose the wire in 4 Motion > Cables and paths, Add a Run motor step – it comes with the wire's joint "
             "picked; in 6 Animation set it to "
             f"{SPEED:g} m/min for {SECONDS:g} s. Then Build & play: the drum turns, the wire comes off wrap by wrap "
             "and the level wind goes along.",
             more="One cable speed drives it all: the drum's turn, the level wind and the free wire. The power cable "
                  "has a speed joint of its own – a second Run motor step would pay it out too.",
             do=_motor, done=_built, why=_motor_why, play=True,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_motor_step"}),
    ]))
