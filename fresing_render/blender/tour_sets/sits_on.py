"""Test tour set "sits_on": Sits on – its build and its stop (task 0694, user tests 0664 row 7).

A trolley slide joint made on its own, without "Sits on": 4 Motion > Joints offers "'Trolley' sits on BOOM.ASM" – one
click and the trolley rides the boom up."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _boom_joint, _check, _ob, _shot, _update, stop, tour_set

TROLLEY = "Trolley"


@tour_set("sits_on", "Sits on", "test_crane_a.step", added="0.2.543", changed="0.2.683", order=655)
def build_sits_on(b: Build):
    """The tour's boom joint and a trolley slide joint along X that sits on nothing (as Add joint makes it when only
    the trolley was selected)."""
    from mathutils import Vector

    from .. import joints
    sc = b.scene
    _boom_joint(sc)
    t = _ob(sc, "TROLLEY.ASM")
    joints.create(sc, "SLIDE", [t], t.matrix_world.translation.copy(), Vector((1, 0, 0)), name=TROLLEY)
    _shot(b, "@sits_on")


def _setup_sits_on(scene):
    """Go: the trolley sits on nothing again (a second Go after a click), its row picked, the line noted."""
    from .. import joints, panels
    j = scene.fresing.joints.get(TROLLEY)
    if j is None:
        return
    if j.base is not None:
        joints.set_base(scene, j, None)
        j = scene.fresing.joints.get(TROLLEY)
    names = [x.name for x in scene.fresing.joints]
    scene.fresing.joints_index = names.index(TROLLEY)
    joints.note_rests(scene, j)
    try:
        panels.open_to("FRESING_PT_joints")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


def _check_sits_on(scene):
    import bpy

    from .. import joints
    j = scene.fresing.joints.get(TROLLEY)
    _check(j is not None, f"no joint '{TROLLEY}'")
    if j.base is None:                                     # (the check clicks what the stop asks the user to click)
        hints = joints.rest_hints_for(scene, j) or joints.note_rests(scene, j)
        _check(len(hints) == 1, f"{len(hints)} 'sits on' lines for the trolley, not one")
        boom = _ob(scene, "BOOM.ASM")
        _check(hints[0]["onto"] == boom.name, f"it offers to sit on {hints[0]['onto']!r}, not on the boom")
        r = bpy.ops.fresing.joint_sits_on(joint=TROLLEY, onto=hints[0]["onto"])
        _check(r == {"FINISHED"} and j.base == boom, f"one click on Sits on did not take: {r}, sits on {j.base}")
    _check(not joints.rest_hints_for(scene, j), "the 'sits on' line still shows after the click")
    jb = scene.fresing.joints.get("Boom")
    part = _ob(scene, "TROLLEY")
    _update()
    p0 = part.matrix_world.translation.copy()
    was = joints.get_value(jb)
    joints.set_value(jb, was + math.radians(10))
    _update()
    moved = (part.matrix_world.translation - p0).length
    joints.set_value(jb, was)
    _update()
    _check(moved > 0.05, f"the boom 10° up moved the trolley only {moved * 1000:.0f} mm")
    return f"the trolley rides the boom: {moved * 1000:.0f} mm at 10°"


stop("sits_on", MOTION, "sits_on", "Sits on: trolley rides the boom",
     "4 Motion > Joints, the joint 'Trolley' picked: under its value a line \"'Trolley' sits on BOOM.ASM\" (the trolley "
     "rests on the boom but was made to sit on nothing). Click it once: the line goes, Sits on shows BOOM.ASM, and "
     "turning the Boom joint up now takes the trolley along. Beside each value '+ = up' (Boom) and '+ = to +X' "
     "(Trolley) say which way a positive value moves it.",
     where=places.where("FRESING_PT_joints"), since="0.2.543", select=("TROLLEY.ASM",), setup=_setup_sits_on,
     check=_check_sits_on, order=1045)
