"""Test tour set "findjoints": Find joints… – its build and its stop (task 0754).

The plain crane, no joint made: 4 Motion > Joints > Find joints… shows the boom's joint, the trolley's and the luffing
cylinder as arrows and in the tick list; the check makes them, turns the boom and takes them away again."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _check, _ob, _shot, _update, stop, tour_set


@tour_set("findjoints", "Find joints", "test_crane_a.step", added="0.2.623", changed="0.2.662", order=657)
def build_find_joints(b: Build):
    """The crane as it is imported: nothing moves yet."""
    _shot(b, "@find_joints")


def clear(scene) -> None:
    """Take off what Find joints made (a second Go, the end of the check)."""
    from .. import auto_joints, cylinders, joints
    auto_joints.forget()
    for name in [c.name for c in scene.fresing.cylinders]:
        cylinders.remove(scene, cylinders.find(scene, name))
    for name in [j.name for j in scene.fresing.joints]:
        joints.remove(scene, joints.find(scene, name))
    _update()


def _setup_find(scene):
    from .. import panels
    clear(scene)
    try:
        panels.open_to("FRESING_PT_joints")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


def check_crane(scene) -> str:
    """Look, make what is ticked, turn the boom: also the PC check's line (``pccheck/lines/motion.py``)."""
    from .. import auto_joints, joints
    clear(scene)
    auto_joints.look(scene)
    rows = [(r.kind, r.name) for r in auto_joints.rows()]
    _check(rows == [("turn", "BOOM.ASM"), ("slide", "TROLLEY.ASM"), ("cylinder", "HYDRAULIC CYLINDER.BARREL")],
           f"it found {rows}")
    trolley = auto_joints.rows()[1]
    _check([r.ticked for r in auto_joints.rows()] == [True, False, True], "the trolley (seen by its name only) starts ticked")
    auto_joints.tick(trolley.id)
    res = auto_joints.make(scene, record=False)
    _check(len(res["made"]) == 3 and not res["failed"], f"made {res['made']}, failed {res['failed']}")
    tip = _ob(scene, "TROLLEY")
    j = joints.find(scene, res["made"][0][2])
    _update()
    p0, rod = tip.matrix_world.translation.copy(), _ob(scene, "HYDRAULIC CYLINDER.ROD")
    r0 = rod.matrix_world.translation.copy()
    joints.set_value(j, math.radians(10))
    _update()
    _update()
    up = tip.matrix_world.translation.z - p0.z
    follows = (rod.matrix_world.translation - r0).length
    joints.set_value(j, 0.0)
    _check(up > 0.05, f"+10° moves the trolley on the boom {up * 1000:.0f} mm up")
    _check(follows > 0.005, "the cylinder does not follow the boom")
    auto_joints.look(scene)
    _check(not auto_joints.rows(), "it proposes again what is there already")
    clear(scene)
    return f"found and made 2 joints and 1 cylinder; at 10° the trolley goes {up * 1000:.0f} mm up"


stop("find_joints", MOTION, "findjoints", "Find joints: what can move",
     "4 Motion > Joints: click Find joints…. A window lists what the app found: the boom that turns on its pin, the "
     "trolley that slides on the boom and the luffing cylinder. On the model a yellow ring round the boom's pin (it has a "
     "doubt), green arrows on the cylinder and a red arrow on the trolley: only its name says it, so it is not ticked – "
     "tick it. Make the ticked makes all; one Ctrl+Z takes them away again.",
     where=places.where("FRESING_PT_joints"), since="0.2.623", setup=_setup_find, check=check_crane, order=1047)
