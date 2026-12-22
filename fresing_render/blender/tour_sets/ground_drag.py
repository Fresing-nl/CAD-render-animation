"""Test tour set "ground_drag": Drag over the ground (task 0797) – its build and its stops.

The test crane dragged off its pad onto the hillside of the made-up terrain, leaning with the ground, and an IBC tank
beside it that stays upright (``ground_drag.set_up_test``, shared with the PC check's place.ground_drag)."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _check, _ob, _shot, stop, tour_set


@tour_set("ground_drag", "Drag over the ground", "test_crane_a.step", added="next", order=615)
def build_ground_drag(b: Build):
    """Task 0797: the crane on the hillside (Follow the ground) and an IBC tank beside it (Stay upright)."""
    from .. import ground_drag
    ground_drag.set_up_test(b.scene)
    ground_drag.test_camera(b.scene, "Tour hillside")
    _shot(b, "@ground_lean")


def _lean(ob) -> float:
    return math.degrees(math.acos(max(-1.0, min(1.0, ob.matrix_world.to_3x3().normalized().col[2][2]))))


def _check_ground_lean(scene):
    from .. import ground_drag
    ob = _ob(scene, "TEST.CRANE")
    a = _lean(ob)
    sink, gap = ground_drag.stands(scene, ob)
    _check(8.0 < a < 15.0, f"the crane leans {a:.1f}°, not about 11°")
    _check(sink < 0.002 and gap < 0.005, f"the crane sinks {sink * 1000:.1f} mm in the ground or floats "
           f"{gap * 1000:.1f} mm above it")
    return f"leans {a:.1f}°, sinks {sink * 1000:.1f} mm"


def _check_ground_upright(scene):
    from .. import ground_drag, surroundings
    ob = surroundings.props(scene)[0]
    a = _lean(ob)
    sink, gap = ground_drag.stands(scene, ob)
    _check(a < 0.01, f"the tank leans {a:.2f}°: it must stay upright")
    _check(sink < 0.002 and gap < 0.005, f"the tank sinks {sink * 1000:.1f} mm in the ground or floats "
           f"{gap * 1000:.1f} mm above it")
    return f"upright, sinks {sink * 1000:.1f} mm"


stop("ground_lean", MOTION, "ground_drag", "Drag over the ground: the crane leans with the hill",
     "The crane stands on the hillside, off its pad, and leans about 11° with the ground: Follow the ground. Try it: "
     "press on the crane and drag it over the ground, let go – its height and its lean follow; Ctrl+Z puts it back.",
     where=places.where("FRESING_PT_place") + " > Drag over the ground", since="next", select=("TEST.CRANE",),
     check=_check_ground_lean, order=983)

stop("ground_upright", MOTION, "ground_drag", "Drag over the ground: an IBC tank stays upright",
     "The tank beside the crane stands straight (Stay upright): its highest corner touches the slope, nothing "
     "sinks into it, and the gap under its other end shows. Follow the ground in Place lays it on the slope.",
     where=places.where("FRESING_PT_place") + " > Drag over the ground", since="next",
     shot="Drag over the ground: the crane leans with the hill", check=_check_ground_upright, order=986)
