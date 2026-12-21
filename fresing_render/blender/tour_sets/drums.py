"""Test tour set "drums": Drums and carousels – its build and its stop (task 0771).

The learning set of the lesson "Drums and carousels" (``lessons/drums.py``) on the spooling test model
(test_spool.step): the build runs the lesson's 12 steps (View, Show me and Build it yourself make the same project),
then saves a scene for the tour.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _camera, _check, _look, _shot, _update, stop, tour_set

DRUMS_ANIM = "Drum pays out"            # = lessons/drums.ANIM


@tour_set("drums", "Drums and carousels", "test_spool.step", added="next", order=226)
def build_drums(b: Build):
    """The drums lesson's 12 steps (the level wind's and the arm's joints, the wire and the power cable read with
    their kinds, the served look, the drum and the carousel with their followers, the drum full, the wire paid out and
    built), then a scene for the tour."""
    from .. import lesson
    from ..lessons import drums as D
    sc = b.scene
    _look("PRODUCT")
    lesson.run(sc, "drums")
    _update()
    _check(D.drum(sc) is not None and D.carousel(sc) is not None, "the drum or the carousel is missing")
    _camera(b, "ISO", "Tour view", lens=35.0)
    shot = _shot(b, "Tour: drums and carousels")
    a = sc.fresing.animations[DRUMS_ANIM]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_drums(scene):
    """Along the built film: the wire pays out 2 m, the drum turns and the level wind goes along the drum; the drum is
    nearly full (150 m on it at start), no warning on the drum or the carousel (the fleet angle is gone with the level wind);
    the wire is a Wire rope, the power cable a Ø 40 mm Power cable with the served look."""
    from .. import joints, paths, spool
    from ..lessons import drums as D
    w, p = D.wire(scene), D.power(scene)
    _check(w is not None and p is not None, "a cable is missing")
    _check(w.cable_kind == "ROPE", f"the wire's kind is {w.cable_kind}")
    _check(p.cable_kind == "POWER" and p.look == "SERVED" and abs(p.diameter - 0.04) < 5e-4,
           f"the power cable: {p.cable_kind}, {p.look}, Ø {p.diameter * 1000:.1f} mm")
    dr, car = D.drum(scene), D.carousel(scene)
    for sp in (dr, car):
        _check(sp is not None, "the drum or the carousel is missing")
        text, icon = spool.status(scene, sp)
        _check(icon != "ERROR", f"'{sp.name}': {text}")
    for it in (w, p):
        _check(paths.status(scene, it)[1] == "OK", f"'{it.name}' says: {paths.status(scene, it)[0]}")
    _check(float(dr.wound) >= D.FULL - 0.5, f"the drum has {dr.wound:.1f} m on it at start")
    seen = []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        _update()
        seen.append([joints.get_value(joints.find(scene, n))
                     for n in (paths.find(scene, w.name).joint, dr.joint, D.level_joint(scene).name)])
    pay, turn, level = (seen[1][k] - seen[0][k] for k in range(3))
    _check(abs(pay - 2.0) < 1e-3, f"{pay:.3f} m paid out (12 m/min for 10 s = 2 m)")
    _check(abs(turn) > math.radians(90.0), f"the drum turned only {math.degrees(abs(turn)):.0f}°")
    _check(abs(level) > 0.005, f"the level wind moved {level * 1000:.1f} mm")
    return (f"{pay:.2f} m paid out, the drum {math.degrees(abs(turn)):.0f}°, the level wind {abs(level) * 1000:.0f} mm; "
            f"drum: {spool.status(scene, dr)[0]}; carousel: {spool.status(scene, car)[0]}")


stop("drums", MOTION, "drums", "Drums and carousels: the drum pays out",
     "On the left the winch: its drum is nearly full to the flanges, every layer steel wire rope with its climbs at the "
     "flanges, and the wire runs over the level wind's sheave down to the weight. On the right the carousel: a black "
     "served power cable with yellow marker spirals comes off its coil round the guide sheave on the arm. Playing: the "
     "drum turns, the wire comes off wrap by wrap and the level wind goes along the drum with it.",
     where="4 Motion > Drums and carousels", animation=DRUMS_ANIM, play=True, since="next", check=_check_drums,
     auto="clip", order=726)
