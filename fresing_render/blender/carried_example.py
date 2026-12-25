"""The example of material that parts carry (task 0898b): the invented excavator, dumper and mixer of test_earthworks.step
(tools/make_test_earthworks.py) set up as a user would. Shared by the test tour, the PC check, the tests and the guide's pictures."""

from __future__ import annotations

import math

import bpy

from . import joints
from .soil_example import PINS, named

MODEL = "test_earthworks.step"
ANIMATION = "Dig, load, tip and pour"
DUMPER, MIXER = (-1.3, 3.05), (1.5, 7.4)                          # m, as in the model's maker
TIP, HANG = (0.15, 0.86), (-0.025, 1.49)
SLOPE = math.radians(12.0)
DRUM_AT = (3.4, 0.0, 1.9)                                        # in the mixer, which stands turned round
WAY = 5.2                                                        # m the dumper drives
TIPS = 48.0                                                      # deg
WHEELS = ("WHEEL RL", "WHEEL RR", "WHEEL FL", "WHEEL FR")
# (joint, seconds from, seconds long, to in degrees – m for the dumper)
FILM = (("Boom", 0.0, 1.1, 16.0), ("Arm", 0.0, 1.1, -55.0), ("Bucket", 0.0, 1.1, -35.0),
        ("Boom", 1.1, 0.6, 28.0), ("Arm", 1.7, 2.2, 5.0), ("Bucket", 1.7, 2.2, 40.0), ("Boom", 1.7, 2.2, 22.0),
        ("Bucket", 3.9, 0.7, 88.0), ("Boom", 3.9, 1.5, -32.0), ("Arm", 4.4, 1.2, -20.0), ("Slew", 4.8, 1.6, 90.0),
        ("Bucket", 6.4, 1.2, -25.0), ("Slew", 8.2, 1.4, 20.0),
        ("Dumper", 8.4, 3.2, WAY), ("Tip", 12.0, 2.6, TIPS), ("Tailgate", 11.9, 0.9, -55.0))


def add_joints(scene) -> list:
    from mathutils import Vector

    def parts(*names):
        return [named(scene, n) for n in names]
    x_, y_, z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)

    def add(kind, names, at, way, name, limits=None):
        joints.create(scene, kind, parts(*names), Vector(at), Vector(way), name=name)
        if limits is not None:
            j = scene.fresing.joints[name]
            j.rot_min, j.rot_max = limits
            j.use_limits = True
    add("ROTATE", ("HOUSE", "CAB", "COUNTERWEIGHT", "BOOM", "ARM", "BUCKET", "BOOM PIN", "ARM PIN", "BUCKET PIN"), (0, 0, 0.6), z_, "Slew")
    for name, key, what in (("Boom", "BOOM", ("BOOM", "ARM", "BUCKET", "ARM PIN", "BUCKET PIN")),
                            ("Arm", "ARM", ("ARM", "BUCKET", "BUCKET PIN")), ("Bucket", "BUCKET", ("BUCKET",))):
        x, z = PINS[key]
        add("ROTATE", what, (x, 0, z), y_, name)
    dx, dy = DUMPER
    add("SLIDE", ("DUMPER.ASM",), (dx, dy, 0), x_, "Dumper")
    add("ROTATE", ("BED", "TAILGATE"), (dx + TIP[0], dy, TIP[1]), (0, -1, 0), "Tip", limits=(0.0, math.radians(TIPS)))
    add("ROTATE", ("TAILGATE",), (dx + HANG[0], dy, HANG[1]), (0, -1, 0), "Tailgate", limits=(math.radians(-60.0), 0.0))
    mx, my = MIXER
    add("ROTATE", ("DRUM",), (mx - DRUM_AT[0], my, DRUM_AT[2]), (math.cos(SLOPE), 0, math.sin(SLOPE)), "Drum")
    bpy.context.view_layer.update()
    return ["Slew", "Boom", "Arm", "Bucket", "Dumper", "Tip", "Tailgate", "Drum"]


def roll(scene) -> None:
    """The dumper's wheels turn with its way."""
    from mathutils import Vector
    for n, name in enumerate(WHEELS):
        x = DUMPER[0] + (0.55 if n < 2 else 3.3)
        joints.create(scene, "ROTATE", [named(scene, name)], Vector((x, DUMPER[1], 0.44)), Vector((0, 1, 0)), name=f"Wheel {n + 1}")
    for n in range(len(WHEELS)):
        joints.set_follows(scene, scene.fresing.joints[f"Wheel {n + 1}"], "Dumper", ratio=math.degrees(1.0 / 0.44) / 1000.0)      # ° per mm


def chute_mark() -> str:
    """The chute says itself what it is, as the app's own vehicles do: a gutter whose lower end is always open."""
    from ..core import carried_marks as CM
    (x0, z0), (x1, z1) = (0.64, 1.96), (-0.76, 0.96)
    d = math.hypot(x1 - x0, z1 - z0)
    u = ((x1 - x0) / d, (z1 - z0) / d)
    v = (-u[1], u[0]) if u[0] > 0 else (u[1], -u[0])
    end = [(x1, -0.41, z1), (x1, 0.41, z1), (x1 + v[0] * 0.25, 0.41, z1 + v[1] * 0.25), (x1 + v[0] * 0.25, -0.41, z1 + v[1] * 0.25)]
    return CM.mark("BED", lids=[CM.lid(end, "side", always=True)], up=(v[0], 0.0, v[1]), name="The chute", usual="Fresh concrete")


def add_parts(scene, ground: bool = True) -> list:
    """Bucket (digs), bed (a third full), drum, chute and formwork. ``ground`` False: no live ground, the bucket digs nothing."""
    from . import ops_carried as O
    from . import soil
    from ..core import carried_marks as CM
    named(scene, "CHUTE")[CM.MARK] = chute_mark()
    out = [O.add(scene, named(scene, "BED"), kind="WET_SAND", full=25.0).uid,
           O.add(scene, named(scene, "DRUM"), kind="CONCRETE", full=48.0).uid,
           O.add(scene, named(scene, "CHUTE"), kind="CONCRETE", full=0.0).uid,
           O.add(scene, named(scene, "FORMWORK"), kind="CONCRETE", full=0.0).uid,
           O.add(scene, named(scene, "BUCKET"), kind="WET_SAND", full=0.0, digs=ground).uid]
    if ground:
        s = soil.settings(scene)
        s.kind = "WET"
        s["level"] = 0.0
    return out


def add_animation(scene, parts=("excavator", "dumper", "mixer")):
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = ANIMATION, 1.0, "25"
    for name, start, long_, to in FILM:
        if ("dumper" if name in ("Dumper", "Tip", "Tailgate") else "excavator") not in parts:
            continue
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", name, start, long_, "SMOOTH", True
        if name == "Dumper":
            b.to_dist = to
        else:
            b.to_angle = math.radians(to)
    if "mixer" in parts:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", "Drum", 0.0, 15.0, "LINEAR", True
        b.to_angle = math.radians(360.0 * 4)
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return a


def set_up_test(scene, ground: bool = True) -> dict:
    names = add_joints(scene)
    roll(scene)
    rows = add_parts(scene, ground)
    a = add_animation(scene)
    return {"joints": names, "rows": rows, "animation": a.name}


def result(scene) -> dict:
    """The film's numbers for the tour, the PC check and the tests: m3 (loose) in the parts at the moments that count."""
    from . import carried, soil
    soil.prepare(scene)
    keep, out = scene.frame_current, {}
    try:
        for name, seconds in (("start", 0.0), ("dug", 4.0), ("loaded", 8.4), ("end", 1e9)):
            scene.frame_set(min(scene.frame_start + int(round(seconds * 25)), scene.frame_end))
            s = carried.state(scene)
            out[name] = s["in"]
            out["lost"] = max(out.get("lost", 0.0), s["lost"])
        out.update(pictures=s["pictures"], done=s["done"], worked=s["worked"])
    finally:
        scene.frame_set(keep)
    return out


def wrong(got: dict) -> str:
    """Why the film is not what it should be ("" = it is)."""
    if not got["done"] == got["pictures"] > 100:
        return f"only {got['done']} of {got['pictures']} pictures are worked out"
    if got["dug"]["BUCKET"] < 0.12:
        return f"the bucket took only {got['dug']['BUCKET']:.2f} m3 out of the ground"
    if got["loaded"]["BED"] < got["start"]["BED"] + 0.1:
        return "the dumper's bed did not get what the bucket let go"
    if got["end"]["BED"] > 0.3 * got["loaded"]["BED"]:
        return f"{got['end']['BED']:.2f} m3 stayed in the bed that was tipped"
    if got["end"]["FORMWORK"] < 0.3:
        return f"only {got['end']['FORMWORK']:.2f} m3 of concrete reached the formwork"
    if got["lost"] > 1e-4:
        return f"{got['lost']:.4f} m3 of material was lost"
    return ""


def words(got: dict) -> str:
    return (f"{got['dug']['BUCKET']:.2f} m³ dug, {got['loaded']['BED']:.2f} m³ in the bed, {got['end']['BED']:.2f} m³ left in it after it "
            f"tipped, {got['end']['FORMWORK']:.2f} m³ of concrete poured, nothing lost, {got['pictures']} pictures")


def camera_at(cam, look=(2.3, 3.4, 0.7), eye=(10.5, -6.0, 6.2)) -> None:
    from mathutils import Matrix, Vector
    look, eye = Vector(look), Vector(eye)
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
