"""Test tour set "cablelift": a crane lifts three cables from a rack over a machine (task 0870d) – its build and its stop.

The invented rack (tools/make_test_cable_rack.py) stands beside the invented machine of tools/make_test_ground_cables.py; one of the app's
own cranes lays the cables over the three quadrants, then the machine drives off (``cable_lift_example.set_up_test``, shared with the PC
check's motion.cable_lift)."""

from __future__ import annotations

from ...core import places
from ..tour import ALL, Build, MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("cablelift", "Cables lifted over a machine", "test_ground_cables.step", added="0.2.716", order=269)
def build_cablelift(b: Build):
    import bpy
    from mathutils import Vector

    from .. import build, cable_lift_example as EX
    machine = build.model_roots(b.scene)[0]
    rack, crane = EX.place(bpy.context)
    got = EX.set_up_test(b.scene, machine, rack, crane, short=True)
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=28.0)
    look, at = Vector((4.0, -3.0, 2.6)), Vector((17.0, -19.0, 10.0))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    a = got["animation"]
    a.start_shot = _shot(b, "@cable_lift").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_cable_lift(scene):
    from .. import cable_lift, cable_lift_example as EX
    items = cable_lift.sets(scene)
    _check(len(items) == 1 and len(items[0].rows) == 3, "the step does not lift three cables")
    bad = [f"{r.name}: {r.problem}" for r in items[0].rows if r.problem or r.until < 1]
    _check(not bad, "; ".join(bad[:2]) or "a cable is not lifted")
    got = EX.test_check(scene)
    _check(got["off"] < 0.002, f"the slings are {got['off'] * 1000:.0f} mm beside the hook")
    _check(got["seam"] < 0.03, f"a cable jumps {got['seam'] * 1000:.0f} mm as it is let go")
    _check(6.0 < got["high"] < 7.5, f"the cables are lifted {got['high']:.1f} m high, expected 6 – 7.5 m")
    return f"3 cables lifted up to {got['high']:.1f} m, the slings on the hook, no jump as they are let go"


stop("cable_lift", MOTION, "cablelift", "A crane lifts three cables over",
     "Press Build & play. The crane's hook goes to the rack, takes the first cable with two slings, lifts it over the machine and lays it "
     "over the farthest quadrant; then the second and the third. A cable that lies stays. After the last one the machine drives off under "
     "them and they go down its guide. In 6 Animation the step 'Lift 3 cables over' has the list, the heights and the times.",
     where=places.where("FRESING_PT_animation"), animation="Three cables over the machine", play=True, since="0.2.716",
     check=_check_cable_lift, auto="clip", models=ALL, order=678)
