"""Test tour set "copy": Copy and paste – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ...core import places
from ..tour import ALL, Build, MOTION, _camera, _check, _ob, _shot, _studio, _update, stop, tour_set


@tour_set("copy", "Copy and paste", "test_crane_a.step", added="0.2.227", changed="0.2.227", order=620)
def build_copy(b: Build):
    """The crane with the crane lesson's joints, cylinder and animation, copied with Copy / Paste: a second crane
    beside it with its own joints "Boom (2)" and "Trolley (2)" and its own cylinder; the copy's boom is up 25°, the
    original's at its CAD place, so the two show they move by themselves."""
    import math

    from .. import animation, copy, joints, lesson, ops_place
    sc = b.scene
    lesson.run(sc, "crane")
    animation.clear_keys(sc)
    _studio(b)
    p = copy.paste(sc, [_ob(sc, "TEST.CRANE")])
    ops_place.set_lock(_ob(sc, "TEST.CRANE (2)"), False)            # as Paste leaves it: ready for Place
    joints.set_value(joints.find(sc, "Boom (2)"), math.radians(25.0))
    copy.LAST.clear()
    copy.LAST.update(p)
    _update()
    _camera(b, "ISO", "Tour view")
    _shot(b, "@copy")


def _copy_setup(scene):
    from .. import panels
    try:
        panels.open_to("FRESING_PT_place")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


def _check_copy(scene):
    import math

    from .. import build, copy, cylinders, joints
    s = scene.fresing
    roots = {r.get(build.PROP_NAME): r for r in build.model_roots(scene)}
    _check(set(roots) == {"TEST.CRANE", "TEST.CRANE (2)"}, f"the models are {sorted(roots)}, not the crane and its copy")
    names = [j.name for j in s.joints]
    _check(names == ["Boom", "Trolley", "Boom (2)", "Trolley (2)"], f"the joints are {names}")
    _check(all(joints.is_valid(j) for j in s.joints) and len(s.cylinders) == 2
           and all(cylinders.is_valid(c) for c in s.cylinders), "a joint or cylinder of the copy is broken")
    a, c = roots["TEST.CRANE"], roots["TEST.CRANE (2)"]
    boom = [o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "BOOM"]
    _check(len(boom) == 2 and boom[0].data is boom[1].data, "the copy's boom does not share its shape")
    up = math.degrees(joints.get_value(joints.find(scene, "Boom (2)")))
    _check(abs(up - 25.0) < 0.05 and abs(joints.get_value(joints.find(scene, "Boom"))) < 1e-6,
           f"the copy's boom is at {up:.1f}°, not 25° (the original's at 0°)")
    dx = c.matrix_world.translation.x - a.matrix_world.translation.x
    _check(dx > 1.0, f"the copy stands {dx * 1000:.0f} mm from the crane, not beside it")
    _check(c.get(copy.GROUP) and c.get(copy.GROUP) == a.get(copy.GROUP), "the copy is not in the crane's copy group")
    return f"2 cranes {dx * 1000:.0f} mm apart, joints {names}, copy's boom {up:.0f}°"


stop("copy", MOTION, "copy", "Copy: crane and its own joints",
     "Two cranes side by side: the right one is a copy made with Copy and Paste (right-click > Copy, then Paste or "
     "Ctrl+V). It has its own joints 'Boom (2)' and 'Trolley (2)' and its own cylinder 'Luffing cylinder (2)' (4 "
     "Motion): its boom is up 25°, the original's is down – they move by themselves. 2 Structure shows two models, "
     "'TEST.CRANE' and 'TEST.CRANE (2)'. Its parts share their shapes with the original.",
     where=places.where("FRESING_PT_place") + " > Copy / Paste", since="0.2.227", select=("TEST.CRANE (2)",),
     check=_check_copy, setup=_copy_setup, models=ALL, order=1000)       # task 0773: the crane and its copy
