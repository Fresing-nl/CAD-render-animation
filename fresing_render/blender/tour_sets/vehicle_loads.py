"""Test tour set "vehicle_loads": a machine of your own on a trailer (task 0884k) – its build and its stop.

The invented test truck stands on the first trailer the app proposes for it, behind a truck (``vehicle_loads.set_up_test``, shared
with the PC check's motion.vehicle_loads)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, LOOK, _camera, _check, _look, _shot, _update, stop, tour_set


@tour_set("vehicle_loads", "Your own machine on a trailer", "test_truck.step", added="next", order=268)
def build_vehicle_loads(b: Build):
    import numpy as np

    from .. import build, vehicle_loads as VL
    _look("PRODUCT")
    root = build.model_roots(b.scene)[0]
    VL.set_up_test(b.scene, root)
    _update()
    t = VL.on(root)
    pts = [o.matrix_world @ q for o in (t, t[VL.TRUCK]) for q in map(_vector, o.bound_box)]
    _camera(b, "ISO", "Tour view", points=np.array([tuple(p) for p in pts]))
    _shot(b, "@vehicle_load")


def _vector(q):
    from mathutils import Vector
    return Vector(q)


def _check_vehicle_load(scene):
    from .. import vehicle_loads as VL
    try:
        return VL.test_check(scene)
    except RuntimeError as exc:
        _check(False, str(exc))


stop("vehicle_load", LOOK, "vehicle_loads", "Your own machine on a trailer",
     "The test truck stands on a low trailer with its wheels on the bed, tied down with straps, behind a truck. Click the test truck, then "
     "'Take it off the trailer': it stands on the ground again and the trailer is gone. 'Which trailer?' shows three trailers that can "
     "carry it, each with the size of the whole transport and what is over the legal size.",
     where=places.where("FRESING_PT_vehicle_loads"), since="next", check=_check_vehicle_load, order=286)
