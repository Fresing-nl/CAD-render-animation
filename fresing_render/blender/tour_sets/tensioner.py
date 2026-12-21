"""Test tour set "tensioner": Tensioners – its build and its stop (task 0771).

The learning set of the lesson "Tensioners" (``lessons/tensioner.py``) on the workboat lay line (test_lay_lesson.step,
the model of the lesson "Lay vessel"): the build runs the lesson's 8 steps (View, Show me and Build it yourself make the
same project), then saves a scene for the tour.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _camera, _check, _look, _shot, _update, stop, tour_set

TENSIONER_ANIM = "Tensioners"           # = lessons/tensioner.ANIM


@tour_set("tensioner", "Tensioners", "test_lay_lesson.step", added="next", order=227)
def build_tensioner(b: Build):
    """The tensioner lesson's 8 steps (the cable drawn, four tracks added – two per tensioner –, the first one following
    the cable, the cable into the sea, a Back tension, the lay built), then a scene for the tour."""
    from .. import lesson
    from ..lessons import tensioner as T
    sc = b.scene
    _look("PRODUCT")
    lesson.run(sc, "tensioner")
    _update()
    _check(len(sc.fresing.tracks) == 4, f"{len(sc.fresing.tracks)} tracks")
    _camera(b, "ISO", "Tour view", lens=35.0)
    shot = _shot(b, "Tour: tensioners")
    a = sc.fresing.animations[TENSIONER_ANIM]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    _check(T.cable(sc) is not None, "the cable is missing")


def _check_tensioner(scene):
    """Along the built film: the cable pays out 2 m and every track's run follows it; two grips close on the cable;
    each tensioner holds a share of the pull down to the 5 kN Back tension."""
    from .. import grips, joints, paths
    from ..lessons import tensioner as T
    it = T.cable(scene)
    _check(it is not None, "the cable is missing")
    _check(paths.status(scene, it)[1] == "OK", f"the cable says: {paths.status(scene, it)[0]}")
    names = [c.name for c in it.contacts if c.kind == "GRIP"]
    _check(len(names) == 2, f"grips: {names}")
    rows = grips.tensions(scene, it)
    _check(len(rows) == 2 and all(h > 0.0 for _n, _a, _b, h in rows), f"tensions: {rows}")
    _check(abs(rows[0][1] - T.BACK) < 0.5, f"the carousel side pulls {rows[0][1]:.1f} kN, not {T.BACK:g}")
    tracks = list(scene.fresing.tracks)
    _check(len(tracks) == 4, f"{len(tracks)} tracks")
    joint = joints.find(scene, it.joint)
    seen = []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        _update()
        seen.append(joints.get_value(joint))
    pay = seen[1] - seen[0]
    _check(abs(pay - 2.0) < 1e-3, f"{pay:.3f} m paid out (12 m/min for 10 s = 2 m)")
    for tr in tracks:
        _check(tr.joint == it.joint or tr.drive == it.joint, f"'{tr.name}' does not follow the cable")
    return (f"{pay:.2f} m paid out; " + "; ".join(f"{n} holds {h:.1f} kN ({a:.1f} → {b:.1f})"
                                                  for n, a, b, h in rows))


stop("tensioner", MOTION, "tensioner", "Tensioners: the tracks run with the cable",
     "The workboat's lay line: the cable comes off the carousel round the guide sheave, down over the inlet chute and "
     "straight through two tensioners – each a lower and an upper caterpillar track whose pads close on the cable – "
     "over the deck rollers and the stern chute into the sea. Playing: all four tracks run with the cable, the pads "
     "carrying it towards the stern.",
     where="4 Motion > Tracks and belts", animation=TENSIONER_ANIM, play=True, since="next", check=_check_tensioner,
     auto="clip", order=727)
