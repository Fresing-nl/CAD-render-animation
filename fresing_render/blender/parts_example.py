"""The parts library shown on the test crane (task 0859b): the five first kinds put on by the hand of ``ops_parts`` – the same rays,
typed sizes and clicks as the mouse gives. The tour's set "parts", the PC check's ``structure.parts`` and the guide's picture share it."""
from __future__ import annotations

import math
import os
import tempfile
import time

import bpy
from mathutils import Matrix, Vector

from . import build, joints, ops_parts as O, parts

SCREW = (0.1, 0.975, 0.56)                # m: the screw taken out: its hole gets the bolt
TURN = math.radians(35)


def named(scene, name: str):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)


def put(scene, kind: str, text: str, *rays):
    """Pick ``kind``, type ``text``, click at every (eye, point) of ``rays`` (more than one = a line)."""
    h = O.Hold(scene, kind)
    for c in text:
        h.type(c)
    h.take()                                     # Enter ends the size before L starts a line
    if len(rays) > 1 and not h.line:
        h.type("L")
        h.take()                                 # L alone can also start a size, as for an angle
    ready = False
    for eye, at in rays:
        bpy.context.view_layer.update()
        o = Vector(eye)
        h.aim(scene, bpy.context.evaluated_depsgraph_get(), o, (Vector(at) - o).normalized())
        ready = h.click()
    if not ready and not h.enough():
        raise RuntimeError(f"the {kind} was not put down")
    return O.put_down(bpy.context, h)[0]


def set_up_test(scene) -> dict:
    """-> {kind: its root}. The boom's pin turns by hand (joint "Pin", at 35°) and the wheel with it."""
    from . import logic
    screw = min((o for o in build.iter_parts(scene) if o.get(build.PROP_NAME, "").startswith("ISO 4762 M24")),
                key=lambda o: (o.matrix_world.translation - Vector(SCREW)).length)
    logic.set_hidden_many([screw], True)
    pin = named(scene, "BOOM.PIN")
    joints.create(scene, "ROTATE", [pin], pin.matrix_world.translation, Vector((0, 1, 0)), name="Pin")
    out = {"beam": put(scene, "beam", "HEB 160 x 1200", ((3.0, -3.0, 4.0), (1.9, 0.35, 0.5))),
           "bolt": put(scene, "bolt", "", ((0.05, 0.975, 2.5), (0.1125, 0.975, 0.53))),
           "wheel": put(scene, "wheel", "400 x 60", ((0.3, 0.6, 4.0), (0.465, 1.09, 2.435))),
           "pipe": put(scene, "pipe", "DN 100", *(((-1.0, -6.0, 3.0), p) for p in ((0.0, -1.2, 0.0), (2.0, -1.2, 0.0), (2.0, -0.2, 0.0)))),
           "gears": put(scene, "gears", "", ((-1.0, -6.0, 3.0), (3.2, -1.0, 0.0)))}
    O.select(bpy.context, out["gears"])
    if "FINISHED" not in bpy.ops.fresing.part_turn():
        raise RuntimeError("Make it turn did nothing")
    joints.set_value(joints.find(scene, "Pin"), TURN)
    bpy.context.view_layer.update()
    return out


def test_camera(scene, name: str):
    """From the front, all five in the picture."""
    from . import cameras
    at, look = Vector((-0.4, -6.2, 3.6)), Vector((1.6, 0.4, 0.95))
    cam = cameras.add_camera(scene, "FRONT", 35.0, name)
    cam.matrix_world = Matrix.LocRotScale(at, (look - at).to_track_quat("-Z", "Y"), None)
    return cam


def pipe_ok(s) -> bool:
    """The three clicks of the example, measured to and from the bend in mm."""
    return s["dn"] == 100 and s["run"] == "bend" and s["a"] == 2000 and s["b"] == 1000


def faults(scene) -> list:
    """What is not as ``set_up_test`` left it, in words (the tour's and the PC check's look)."""
    out, got = [], {parts.data(r)["kind"]: r for r in parts.roots(scene)}
    if set(got) != {"beam", "bolt", "wheel", "pipe", "gears"}:
        return [f"the scene holds {', '.join(sorted(got)) or 'no part'} instead of the five kinds"]
    s = {k: parts.settings(r) for k, r in got.items()}
    on = {k: getattr(parts.host(r), "name", "") for k, r in got.items()}
    if s["bolt"]["d"] != 24 or on["bolt"] != named(scene, "PEDESTAL").name:
        out.append(f"the bolt is M{s['bolt']['d']} on '{on['bolt']}', not the M24 its hole wants")
    away = got["wheel"].matrix_world.translation - named(scene, "BOOM.PIN").matrix_world.translation
    if s["wheel"]["bore"] != 100 or math.hypot(away.x, away.z) > 1e-3:
        out.append(f"the wheel's bore is {s['wheel']['bore']} mm, {1000 * math.hypot(away.x, away.z):.1f} mm beside the pin of 100")
    turn = parts.turns(scene, got["wheel"])
    if not turn or joints.find(scene, turn[0]).follows != "Pin":
        out.append("the wheel does not turn with the pin")
    if s["beam"]["length"] != 1200 or on["beam"] != named(scene, "BASE").name:
        out.append("the beam does not stand on the base with its 1200 mm")
    if not pipe_ok(s["pipe"]):
        out.append("the pipe should be DN 100 with a bend and lengths of 2000 and 1000 mm")
    if len(parts.turns(scene, got["gears"])) != 2:
        out.append("the gears do not turn")
    return out


def keep_and_write(scene, folder: str = "") -> str:
    """The beam kept and the beam and the wheel written as STEP, in ``folder`` or one that is gone afterwards – never in the user's own;
    RuntimeError in words when something is not as it should be, else a line for the tour."""
    from . import ops_parts_own as OWN
    if not folder:
        with tempfile.TemporaryDirectory(prefix="fresing_parts_", ignore_cleanup_errors=True) as tmp:
            return keep_and_write(scene, tmp)
    got = {parts.data(r)["kind"]: r for r in parts.roots(scene)}
    p, _lost = OWN.kept_of(scene, got["beam"], "Own beam")
    path = os.path.join(folder, "Own beam" + OWN.PF.EXT)
    OWN.PF.write(p, path, "")
    if OWN.load(path).settings() != parts.settings(got["beam"]):
        raise RuntimeError("the kept beam has another size than the beam")
    step = os.path.join(folder, "Beam and wheel.step")
    other = got.get("wheel") or got["pipe"]                             # (the tour's set has a pipe, no wheel: task 0859j)
    t = OWN.StepTask(OWN.job_of([got["beam"], other], True, "Beam and wheel"), step)
    while not t.poll():
        time.sleep(0.05)
    if t.error or not os.path.isfile(step):
        raise RuntimeError(f"no STEP file: {t.error}")
    return f"a kept part of {os.path.getsize(path)} bytes; {t.result['bodies']} solids in a STEP file of {os.path.getsize(step) // 1000} kB"
