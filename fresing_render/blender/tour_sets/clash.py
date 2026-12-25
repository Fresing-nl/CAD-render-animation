"""Test tour set "clash": Clash check – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _camera, _check, _joint_step, _look, _ob, _shot, _surround, stop, tour_set

CLASH_ARMS = (("Arm B", "ARM.B.ASM", (1.0, 0.0, 0.0), 90.0), ("Arm A", "ARM.A.ASM", (0.0, 0.044, 0.0), -90.0))

CLASH_DEPTH = 6.0                # mm: arm A's underside goes this far into arm B (tools/make_test_clash.py)


def clash_arms(scene, a, seconds: float = 1.0) -> None:
    """The clash test model: a joint on each arm's pin; arm B turns into place, then arm A turns down onto it until
    A's underside is 6.0 mm inside B (also used by the PC check and the tests)."""
    from mathutils import Vector

    from .. import joints
    for k, (name, asm, pivot, deg) in enumerate(CLASH_ARMS):
        if joints.find(scene, name) is None:
            joints.create(scene, "ROTATE", [_ob(scene, asm)], Vector(pivot), Vector((0, 0, 1)), name=name)
        _joint_step(a, name, k * seconds, seconds, math.radians(deg))


@tour_set("clash", "Clash check", "test_clash.step", added="0.2.53", changed="0.2.285", order=290)
def build_clash(b: Build):
    sc = b.scene
    _look("PRODUCT")
    _surround(b, "FACTORY")
    _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: clash check")
    clash_arms(sc, _animation(b, "Arms meet", shot.name))


def _clash_setup(scene):
    """Go: check the built animation and show its clash (as clicking Check for clashes, then the row)."""
    from .. import clash
    clash.check(scene)
    c = clash.settings(scene)
    if len(c.rows):
        c.rows_index = 0                      # what a click on the row does: frame, selection, red


def _check_clash(scene):
    from .. import clash
    c = clash.settings(scene)
    if not c.checked:
        clash.check(scene)
    rows = [r for r in c.rows if r.kind == "CLASH"]
    _check(len(rows) == 1, f"{len(rows)} clashes found, not 1: " + "; ".join(f"{r.label_a} × {r.label_b}"
                                                                           for r in rows[:3]))
    r = rows[0]
    _check({r.label_a, r.label_b} == {"ARM.A", "ARM.B"}, f"the clash is {r.label_a} × {r.label_b}, not the arms")
    _check(c.in_model == 0, f"{c.in_model} overlaps in the model itself, not 0 (the pins turning in the arms' bores)")
    _check(abs(r.depth * 1000 - CLASH_DEPTH) < 0.2, f"the arms are {r.depth * 1000:.2f} mm deep, not 6.0 mm")
    _check(r.frame_to == scene.frame_end, f"the clash ends at frame {r.frame_to}, not at the end")
    return f"ARM.A × ARM.B, frames {r.frame_from}–{r.frame_to}, {r.depth * 1000:.1f} mm"


stop("clash", MOTION, "clash", "Clash check: two arms meet",
     "Arm B turns into place, then arm A comes down onto it and runs 6 mm into it. 6 Animation > Clash check "
     "lists ARM.A × ARM.B, deepest 6.0 mm at the last frame; that row is clicked: both arms are selected and drawn "
     "red in the 3D view (their own colour stays in renders). The pins the arms turn on are not listed, also not "
     "under 'In the model itself' (no such list shows).", where="6 Animation > Clash check",
     since="0.2.53", changed="0.2.285", animation="Arms meet", at=1.0, select=("ARM.A", "ARM.B"), check=_check_clash,
     setup=_clash_setup, order=870)


def _film_check_setup(scene):
    """Go: the check Render animation makes by itself, then Look (nothing renders)."""
    from .. import clash, film_check
    a = scene.fresing.animations["Arms meet"]
    job = film_check.Job(scene, [(a.name, (0, 0))], "", {})
    for _p in film_check.work(scene, job):
        pass
    if len(clash.settings(scene).rows):
        clash.settings(scene).rows_index = 0


def _check_film_check(scene):
    from .. import film_check
    rec = film_check.record_of(scene, "Arms meet")
    if rec is None:
        _film_check_setup(scene)
        rec = film_check.record_of(scene, "Arms meet")
    _check(rec is not None, "the film's check was not kept")
    _check(rec["n"] == 1 and abs(rec["worst"] * 1000 - CLASH_DEPTH) < 0.2,
           f"{rec['n']} clashes, worst {rec['worst'] * 1000:.2f} mm, not 1 of 6.0 mm")
    return f"{rec['a']} in {rec['b']}, {rec['worst'] * 1000:.1f} mm"


stop("film_check", MOTION, "clash", "Clashes are seen before the render",
     "Press Render animation at the bottom of 6 Animation: in its place you see how far the clash check is, then the "
     "question '1 clash, 6.0 mm: ARM.A in ARM.B' with Look and Render anyway. Look goes to the moment the arms are "
     "deepest in each other, both red. Press Cancel to render nothing.", where="6 Animation > Render animation",
     since="next", animation="Arms meet", at=1.0, select=("ARM.A", "ARM.B"), check=_check_film_check,
     setup=_film_check_setup, order=875)
