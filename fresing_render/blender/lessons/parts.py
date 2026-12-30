"""The lesson "Parts you can resize" (task 0859j), on the public test crane: a beam typed as a size, made longer and given a size
that does not exist; a bolt in every hole of the pedestal's foot; a pipe with a bend and its flanges; a motor with a gearbox on its
shaft, turned by its joint; gears made to turn; a part kept as your own and placed again; STEP out. 13 steps.

Each step's ``do`` is what the click ends in: the hand of ``ops_parts`` (``Hold``) for putting a part down, ``parts_drives.change``
for a size, the button's own operator for Make it turn. The tour's set "parts" runs these steps (View, Show me and Build it yourself
make the same project). Show me and View write the kept part and the STEP file into a temporary folder, never into yours; in Build it
yourself the two buttons mark the step when you press them (``ops_parts_own``)."""

from __future__ import annotations

import math
import tempfile
import time
import os

import bpy
from mathutils import Vector

from ..lesson import Lesson, Step, lesson, mark, marked

SET = "parts"
TYPED = "HEB 160 x 1200"
LONGER = 2000
NOT_SOLD = 210                      # a HEB that does not exist
KEPT, STEP_DONE = "parts.kept", "parts.step"
SCREWS = "ISO 4762 M24"             # the four screws of the pedestal's foot: taken out, their holes get the bolt set
TURN = math.radians(40)
BEAM_RAY = ((3.0, -3.0, 4.0), (1.9, 0.35, 0.5))
BEAM2_RAY = ((3.0, -3.0, 4.0), (3.4, 2.5, 0.5))
HOLE_RAY = ((0.05, 0.975, 2.5), (0.1125, 0.975, 0.53))
PIPE_RAYS = tuple(((-1.0, -6.0, 3.0), p) for p in ((0.0, -1.2, 0.0), (2.0, -1.2, 0.0), (2.0, -0.2, 0.0)))
MOTOR_RAY = ((3.9, -6.0, 3.0), (3.9, -1.1, 0.0))
GEARS_RAY = ((-1.0, -6.0, 3.0), (6.0, 0.2, 0.0))


# ---------------------------------------------------------------------------------------------------------------------
# finding things
# ---------------------------------------------------------------------------------------------------------------------

def arrange(scene) -> None:
    """The pedestal's four M24 foot screws are taken out: a new project and the import step call it, once."""
    from .. import build, logic
    screws = [o for o in build.iter_parts(scene) if o.get(build.PROP_NAME, "").startswith(SCREWS)]
    if screws and not scene.get("fr_lesson_screws"):
        logic.set_hidden_many(screws, True)
        scene["fr_lesson_screws"] = True
        bpy.context.view_layer.update()


def of(scene, kind: str) -> list:
    """The library parts of ``kind``, in the order they were put down (their names count up)."""
    from .. import parts
    return sorted((r for r in parts.roots(scene) if parts.data(r)["kind"] == kind), key=lambda r: r.name)


def one(scene, kind: str):
    got = of(scene, kind)
    return got[0] if got else None


def _sets(scene, kind: str) -> list:
    from .. import parts
    return [parts.settings(r) for r in of(scene, kind)]


def _named(name: str):
    """``select=``: the first part of the kind."""
    def select(scene):
        return [r for r in (one(scene, name),) if r is not None]
    return select


def put(scene, kind: str, text: str, *rays, s: dict | None = None):
    """Pick ``kind``, type ``text``, click at every (eye, point) of ``rays`` (more than one = a line): the hand of the mouse."""
    from .. import parts_example
    if s is None:
        return parts_example.put(scene, kind, text, *rays)
    from .. import ops_parts as O
    h = O.Hold(scene, kind, s)
    bpy.context.view_layer.update()
    o = Vector(rays[0][0])
    h.aim(scene, bpy.context.evaluated_depsgraph_get(), o, (Vector(rays[0][1]) - o).normalized())
    if not h.click() and not h.enough():
        raise RuntimeError(f"the {kind} was not put down")
    return O.put_down(bpy.context, h)[0]


# ---------------------------------------------------------------------------------------------------------------------
# the steps
# ---------------------------------------------------------------------------------------------------------------------

def _import(scene):
    from .. import tour
    if not any(o.get("fr_name") == "PEDESTAL" for o in scene.objects):
        res = bpy.ops.fresing.import_step(filepath=tour.SETS[SET].models[0], quality="draft")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Import STEP returned {res}")
    arrange(scene)


def _imported(scene) -> bool:
    return bool(scene.get("fr_lesson_screws"))


def _beam(scene):
    if one(scene, "beam") is None:
        put(scene, "beam", TYPED, BEAM_RAY)


def _has_beam(scene) -> bool:
    from ...core import parts as core
    start = core.get("beam").settle({}).s
    return any(s != start for s in _sets(scene, "beam"))


def _change(scene, root, s: dict) -> None:
    from .. import parts_drives as D
    D.change(scene, root, s)


def _longer(scene):
    from .. import parts
    r = one(scene, "beam")
    if r is None:
        raise RuntimeError("put the beam down first")
    _change(scene, r, dict(parts.settings(r), length=LONGER))


def _is_longer(scene) -> bool:
    return any(s["length"] >= 1400 and s["length"] != 3000 for s in _sets(scene, "beam"))


def _no_size(scene):
    from .. import parts
    r = one(scene, "beam")
    if r is None:
        raise RuntimeError("put the beam down first")
    k = parts.kind_of(r)
    t = k.read(f"HEB {NOT_SOLD} x {LONGER}", parts.settings(r))
    _change(scene, r, t.anyway or t.s)


def _unsold(scene) -> bool:
    from ...core import parts as core
    k = core.get("beam")
    return any(s["size"] not in k.table("size", s) for s in _sets(scene, "beam"))


def _bolts(scene):
    if one(scene, "bolt_set") is None:
        put(scene, "bolt_set", "", HOLE_RAY)


def _foot_bolts(scene):
    from ...core.parts.fasteners import hole_warning
    from .. import parts
    for root in of(scene, "bolt_set"):
        s, host = parts.settings(root), parts.host(root)
        if host is not None and host.get("fr_name") == "PEDESTAL" and s["n"] == 4 and s["points"]:
            yield hole_warning(s["d"], 26)             # the four holes in make_test_crane.py


def _bolted(scene) -> bool:
    return any(not warning for warning in _foot_bolts(scene))


def _pipe(scene):
    if one(scene, "pipe") is None:
        put(scene, "pipe", "DN 100", *PIPE_RAYS)


def _piped(scene) -> bool:
    from ..parts_example import pipe_ok
    return any(pipe_ok(s) for s in _sets(scene, "pipe"))


def _motor(scene):
    if one(scene, "motor") is None:
        put(scene, "motor", "4 kW", MOTOR_RAY)


def port_point(root, gives: bool = True) -> Vector:
    """The world place (m) of the shaft end of a library part."""
    from .. import parts_drives as D
    q = next(p for p in D.ports(root) if p.gives == gives)
    return (D._still(root) @ D.frame(q)).translation


def _gearbox(scene):
    motor = one(scene, "motor")
    if motor is None:
        raise RuntimeError("put the motor down first")
    if one(scene, "gearbox_line") is None:
        at = port_point(motor)
        put(scene, "gearbox_line", "", ((at.x, at.y - 3.0, at.z + 2.0), tuple(at)))


def _on_motor(scene) -> bool:
    from .. import joints, parts
    motor = one(scene, "motor")
    if motor is None:
        return False
    lead = set(parts.turns(scene, motor))
    return any((j := joints.find(scene, n)) is not None and j.follows in lead
               for r in of(scene, "gearbox_line") for n in parts.turns(scene, r))


def _motor_joint(scene):
    from .. import joints, parts
    motor = one(scene, "motor")
    names = parts.turns(scene, motor) if motor is not None else []
    return joints.find(scene, names[0]) if names else None


def _turn(scene):
    from .. import joints
    j = _motor_joint(scene)
    if j is None:
        raise RuntimeError("the motor has no joint: put a gearbox on its shaft first")
    joints.set_value(j, TURN)
    bpy.context.view_layer.update()


def _turned(scene) -> bool:
    from .. import joints
    j = _motor_joint(scene)
    return j is not None and abs(joints.get_value(j)) > 0.1


def _gears(scene):
    from .. import parts
    if one(scene, "gears") is None:
        put(scene, "gears", "", GEARS_RAY)
    r = one(scene, "gears")
    if not parts.turns(scene, r):
        parts.turn(scene, r)                                # what the button's click calls


def _geared(scene) -> bool:
    from .. import parts
    return any(len(parts.turns(scene, r)) == 2 for r in of(scene, "gears"))


def _keep(scene):
    from .. import ops_parts_own as OWN
    r = one(scene, "beam")
    if r is None:
        raise RuntimeError("put the beam down first")
    with tempfile.TemporaryDirectory(prefix="fresing_lesson_", ignore_cleanup_errors=True) as tmp:
        p, _lost = OWN.kept_of(scene, r, "Lesson beam")
        OWN.PF.write(p, os.path.join(tmp, "Lesson beam" + OWN.PF.EXT), "")
    mark(scene, KEPT)


def _again(scene):
    from .. import parts
    first = one(scene, "beam")
    if first is None:
        raise RuntimeError("put the beam down first")
    if not _twice(scene):
        put(scene, "beam", "", BEAM2_RAY, s=parts.settings(first))


def _twice(scene) -> bool:
    got = [s for s in _sets(scene, "beam")]
    return any(got[i] == got[j] for i in range(len(got)) for j in range(i + 1, len(got)))


def _step(scene):
    from .. import ops_parts_own as OWN
    beams = of(scene, "beam")
    if not beams:
        raise RuntimeError("put the beam down first")
    with tempfile.TemporaryDirectory(prefix="fresing_lesson_", ignore_cleanup_errors=True) as tmp:
        path = os.path.join(tmp, "Lesson beams.step")
        t = OWN.StepTask(OWN.job_of(beams, True, "Lesson beams"), path)
        while not t.poll():
            time.sleep(0.05)
        if t.error or not os.path.isfile(path):
            raise RuntimeError(f"no STEP file: {t.error}")
    mark(scene, STEP_DONE)


def _why_hole(scene) -> str:
    if of(scene, "bolt_set") and not _bolted(scene):
        warning = next(_foot_bolts(scene), "")
        if warning:
            return warning + ". Choose M24 or smaller"
        return ("click inside one of the four empty holes of the yellow foot, not beside it: the bolts then take every "
                "hole. Undo, or Do it for me")
    return ""


ADD = {"panel": "FRESING_PT_parts", "button": "fresing.materials", "text": "Add a part…"}

PARTS = lesson(Lesson(
    "parts", "Parts you can resize",
    "Beams, bolts, pipes, motors and gears from the parts library: type or pull their size, bolt every hole, turn a drive, keep "
    "a part and save it as STEP",
    [
        Step("import.step", "The test crane",
             "The crane is in. The four screws of the yellow foot are taken out, so their holes are empty.",
             more="Draft quality is enough to learn on.", do=_import, done=_imported),
        Step("structure.parts", "A beam by its size",
             "Add a part… (2 Structure > Parts library), double-click Beam, type HEB 160 x 1200 and click on the dark base: "
             "the beam stands there, 1200 long.",
             more="The text by the mouse says what you typed and what it stands on. Esc takes it off the mouse, R turns it "
                  "15°.",
             parts=("BASE",), do=_beam, done=_has_beam, point=ADD),
        Step("structure.parts_size", "Pull it longer",
             "Click the beam, then pull the green arrow at its top until it reads about 2000 (or type HEB 160 x 2000 in "
             "its box and press Enter).",
             more="The new shape shows as an outline while you pull and is made when you let go. Only what you change "
                  "changes.",
             select=_named("beam"), do=_longer, done=_is_longer),
        Step("structure.parts_size", "A size that does not exist",
             f"Type HEB {NOT_SOLD} in the box and press Enter: there is no HEB {NOT_SOLD}, so the app takes HEB 200 and says "
             f"so. Press Make it HEB {NOT_SOLD} anyway.",
             more="Sizes come from the standards' tables. Make it … anyway draws exactly what you typed.",
             select=_named("beam"), do=_no_size, done=_unsold),
        Step("structure.parts", "A bolt in every hole",
             "Add a part… > Bolts for a hole pattern, then click inside one of the four empty holes of the yellow foot: all four "
             "get a bolt of the right thread and length.",
             more="The thread is the biggest that goes through the holes, the length follows from how thick the foot is. Type "
                  "a size first to choose another: M20, socket, nut.",
             parts=("PEDESTAL",), do=_bolts, done=_bolted, why=_why_hole, point=ADD),
        Step("structure.parts", "A pipe with a bend",
             "Add a part… > Pipe with flanges. Type DN 100, press Enter, then L. Click the floor in front of the crane. "
             "Move right, type 2000 and click. Move towards the crane, type 1000 and click.",
             more="The two lengths in mm run to and from the bend. For more corners take Pipe along a line. "
                  "Enter ends it, Backspace takes the last point back.",
             do=_pipe, done=_piped, point=ADD),
        Step("structure.parts", "A motor",
             "Add a part… > Electric motor, type 4 kW and click on the floor to the right of the pipe.",
             more="Motors are sized by their power or their frame: 132M, flange or foot.", do=_motor,
             done=lambda sc: one(sc, "motor") is not None, point=ADD),
        Step("structure.parts", "A gearbox on the motor",
             "Add a part… > In-line gearbox and click on the motor's shaft end: the gearbox takes the motor's flange, the key sits "
             "in its bore and both turn together.",
             more="What goes on a shaft of a library part takes its size and turns with it: no joint to make.",
             select=_named("motor"), do=_gearbox, done=_on_motor, point=ADD),
        Step("structure.parts_turn", "Turn the motor",
             "4 Motion > Joints: click the motor's joint and drag its value: the gearbox's output turns slower, at its ratio.",
             more="The same joint goes into a Joint step of an animation, or a motor in the Joint's set-up.",
             select=_named("motor"), do=_turn, done=_turned, point={"panel": "FRESING_PT_joints"}),
        Step("structure.parts_turn", "Gears: Make it turn",
             "Add a part… > Gear pair and click on the floor beside the crane, then press Make it turn in the box: the two "
             "gears turn together at their ratio.",
             more="The same button takes the joints away again.", select=_named("gears"), do=_gears, done=_geared),
        Step("structure.parts_own", "Keep a part of your own",
             "Click the beam, press Keep this part…, give it a name and press Keep: it now stands in Add a part… under My own.",
             more="Only the settings are kept, a small file in your own folder; it never changes by itself.",
             select=_named("beam"), do=_keep, done=lambda sc: marked(sc, KEPT)),
        Step("structure.parts_own", "Place it again",
             "Add a part… > My own, double-click your part and click on the base: the same beam, with its size and looks.",
             more="It is used in every project of yours, and by your department or company when you keep it there.",
             do=_again, done=_twice, point=ADD),
        Step("structure.parts_step", "Out as STEP",
             "Shift-click both beams, then Save as STEP… and pick a folder: true solids for Inventor or Fusion.",
             more="Tick Where it stands to keep the parts at their places. The file is written beside the app; Esc stops it.",
             select=lambda sc: of(sc, "beam"), do=_step, done=lambda sc: marked(sc, STEP_DONE)),
    ], arrange=arrange))
