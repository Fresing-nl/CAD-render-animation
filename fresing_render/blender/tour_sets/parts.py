"""Test tour set "parts": the parts library (tasks 0859b, 0859j) – its build and its stops.

The lesson "Parts you can resize" (``lessons/parts.py``) on the test crane, and one more part of every group beside it; one stop
for each group."""

from __future__ import annotations

from ...core import places
from ..tour import ALL, Build, MOTION, _check, _shot, stop, tour_set


#: what the lesson does not put down: one more of every group, on the floor round the crane (kind, typed, eye → point, m)
MORE = (("stairs", "1500 x 800", ((-3.0, -6.0, 3.5), (-2.6, 1.6, 0.0))),
        ("handrail", "3 m", ((-3.0, -6.0, 3.5), (-3.0, -0.4, 0.0))),
        ("valve_gate", "DN 100", ((1.0, -6.0, 3.0), (1.0, -2.4, 0.0))),
        ("cabinet", "800 x 1600 x 400", ((-2.0, -6.0, 3.0), (-2.0, -2.0, 0.0))),
        ("signal_lamp", "", ((-0.5, -6.0, 3.0), (-0.5, -2.4, 0.0))),
        ("bollard", "250", ((6.0, -6.0, 3.0), (5.6, -2.2, 0.0))),
        ("hatch_cover", "600 x 600", ((7.0, -5.0, 3.5), (7.0, 2.2, 0.0))))
#: the kinds of each group's stop, as the set builds them
GROUPS = {"parts_fasteners": ("bolt_set",), "parts_steel": ("beam", "stairs", "handrail"), "parts_pipes": ("pipe", "valve_gate"),
          "parts_drives": ("motor", "gearbox_line", "gears"), "parts_controls": ("cabinet", "signal_lamp"),
          "parts_ship": ("bollard", "hatch_cover")}


@tour_set("parts", "Parts you can resize", "test_crane_a.step", added="0.2.669", changed="0.2.707", order=616)
def build_parts(b: Build):
    """Task 0859j: the lesson's project (``lessons/parts.py``) and one part of each group more beside it."""
    from .. import lesson
    from ..lessons import parts as L
    L.arrange(b.scene)
    lesson.run(b.scene, "parts")
    for kind, text, ray in MORE:
        L.put(b.scene, kind, text, ray)
    _camera(b.scene)
    for sid in ("parts_library", *GROUPS, "parts_own"):
        _shot(b, "@" + sid)


def _camera(scene):
    from mathutils import Matrix, Vector
    from .. import cameras
    at, look = Vector((1.0, -11.5, 6.0)), Vector((1.8, 0.0, 0.6))
    cam = cameras.add_camera(scene, "FRONT", 35.0, "Tour parts")
    cam.matrix_world = Matrix.LocRotScale(at, (look - at).to_track_quat("-Z", "Y"), None)


def _of(scene) -> dict:
    """kind -> [root] of the parts of the project."""
    from .. import parts
    out: dict = {}
    for r in parts.roots(scene):
        out.setdefault(parts.data(r)["kind"], []).append(r)
    return out


def _group(sid: str):
    def check(scene):
        from .. import parts
        got = _of(scene)
        missing = [k for k in GROUPS[sid] if k not in got]
        _check(not missing, f"missing: {', '.join(missing)}")
        return EXTRA.get(sid, _count)(scene, got)
    return check


def _count(scene, got) -> str:
    return ", ".join(k.replace("_", " ") for k in got)[:120]


def _fasteners(scene, got) -> str:
    from .. import parts
    s = parts.settings(got["bolt_set"][0])
    _check(s["n"] == 4 and s["d"] == 24, f"{s['n']} bolts M{s['d']} instead of 4 x M24")
    return "4 bolts M24 in the four holes of the foot"


def _steel(scene, got) -> str:
    from .. import parts
    sizes = [parts.settings(r)["size"] for r in got["beam"]]
    _check(sizes == [210, 210], f"the beams are HEB {sizes}")
    return "two beams HEB 210 x 2000, stairs and a handrail"


def _pipes(scene, got) -> str:
    from .. import parts
    from ..parts_example import pipe_ok
    s = parts.settings(got["pipe"][0])
    _check(pipe_ok(s), f"expected DN 100 with a bend, 2000 x 1000 mm, got DN {s['dn']} {s['run']}, {s['a']} x {s['b']} mm")
    return "a DN 100 pipe with a bend, 2000 x 1000 mm, and flanges, a gate valve"


def _drives(scene, got) -> str:
    from .. import joints, parts
    motor = parts.turns(scene, got["motor"][0])
    _check(bool(motor), "the motor has no joint")
    lead = joints.find(scene, motor[0])
    followers = [joints.find(scene, n) for n in parts.turns(scene, got["gearbox_line"][0])]
    _check(any(j.follows == lead.name for j in followers), "the gearbox does not turn with the motor")
    _check(abs(joints.get_value(lead)) > 0.1, "the motor is not turned")
    _check(len(parts.turns(scene, got["gears"][0])) == 2, "the gears do not turn")
    return "the motor turns its gearbox, the gears turn together"


def _controls(scene, got) -> str:
    return "a control cabinet and a signal lamp"


def _ship(scene, got) -> str:
    return "a bollard and a hatch cover"


EXTRA = {"parts_fasteners": _fasteners, "parts_steel": _steel, "parts_pipes": _pipes, "parts_drives": _drives,
         "parts_controls": _controls, "parts_ship": _ship}


def _check_parts(scene):
    from .. import parts
    n = len(parts.roots(scene))
    _check(n >= 14, f"{n} parts in the project instead of 14 or more")
    return f"{n} parts of the library"


def _check_own(scene):
    from .. import parts_example
    return parts_example.keep_and_write(scene)


ADD = places.where("FRESING_PT_parts") + " > Add a part…"

stop("parts_library", MOTION, "parts", "Parts you can resize",
     "The crane with parts of the library on and round it: a beam on the base, bolts in the foot's four holes, a pipe, a motor "
     "with its gearbox, gears, stairs, controls and ship fittings. Try it: click a part and type another size in its box, or pull "
     "its green arrow; Add a part… puts another one on your mouse.",
     where=ADD, since="0.2.669", changed="0.2.707", models=ALL, check=_check_parts, order=988)
stop("parts_fasteners", MOTION, "parts", "Parts: a bolt in every hole",
     "Bolts for a hole pattern on the yellow foot: one click in one hole put a bolt of the right thread and length into all four. "
     "Try it: click the bolts and open All sizes – Studs, Nuts and washers.",
     where=ADD, since="0.2.707", models=ALL, check=_group("parts_fasteners"), order=988.1)
stop("parts_steel", MOTION, "parts", "Parts: steel and stairs",
     "Two beams HEB 210 (a size that does not exist, made anyway), stairs and a handrail on the floor. Try it: click a beam and "
     "pull the green arrow at its top.",
     where=ADD, since="0.2.707", models=ALL, check=_group("parts_steel"), order=988.2)
stop("parts_pipes", MOTION, "parts", "Parts: pipes and valves",
     "A DN 100 pipe with a bend and flanges through three clicked points, and a gate valve whose hand wheel turns.",
     where=ADD, since="0.2.707", models=ALL, check=_group("parts_pipes"), order=988.3)
stop("parts_drives", MOTION, "parts", "Parts: motor, gearbox, gears",
     "A motor with a gearbox on its shaft, and a gear pair. Try it: 4 Motion > Joints, drag the motor's joint: the gearbox's "
     "output turns slower.",
     where=ADD, since="0.2.707", models=ALL, check=_group("parts_drives"), order=988.35)
stop("parts_controls", MOTION, "parts", "Parts: controls",
     "A control cabinet with its door and a signal lamp. Try it: type red amber green in the lamp's box.",
     where=ADD, since="0.2.707", models=ALL, check=_group("parts_controls"), order=988.4)
stop("parts_ship", MOTION, "parts", "Parts: ship and quay",
     "A bollard and a hatch cover. Try it: click the hatch and press Make it turn: it opens.",
     where=ADD, since="0.2.707", models=ALL, check=_group("parts_ship"), order=988.45)
stop("parts_own", MOTION, "parts", "Keep a part, save it as STEP",
     "The same project. Try it: click a beam, press Keep this part… and give it a name: it then stands in Add a part… under My own, "
     "in every project. Save as STEP… writes it as a solid for Inventor or Fusion; Esc stops the writing.",
     where=places.where("FRESING_PT_parts") + " > Keep this part…", since="0.2.701", changed="0.2.707", models=ALL, check=_check_own,
     order=988.5)
