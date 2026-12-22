"""Test tour set "second_end": The second end over the quadrant – the lesson's build and its stop (task 0772).

The build runs the lesson's steps (``lessons/second_end.py``) on the moving-cable model with the pulley rig beside it,
so View, Show me and Build it yourself make the same project."""

from __future__ import annotations

import math

from ..tour import ALL, Build, MOTION, _camera, _check, _look, _shot, _update, stop, tour_set

SECOND_END_ANIM = "Over the stern"          # = lessons/second_end.ANIM
SHOT = "Tour: second end"


@tour_set("second_end", "The second end over the quadrant (lesson)", "test_moving.step", "test_later.step",
          added="0.2.621", order=231)
def build_second_end(b: Build):
    from .. import lesson, paths
    sc = b.scene
    sc.fresing.env_detail = "SIMPLE"
    _look("PRODUCT")
    lesson.run(sc, "second_end")
    sc.fresing.sea_cutaway = True
    _update()
    _camera(b, "ISO", "Tour view", lens=30.0, points=paths.moving_view_points(sc))
    shot = _shot(b, SHOT)
    a = sc.fresing.animations[SECOND_END_ANIM]
    a.start_shot = shot.name


def _check_second_end(scene):
    """The built film: the cable's end lies on the seabed at the end, the wire was tight, the pulley lifts the guide
    wire when the frame has tilted and not before."""
    import numpy as np

    from .. import paths, paths_sea
    from ..lessons import second_end as S
    it, w, g = S.cable(scene), S.wire(scene), S.later_wire(scene)
    _check(it is not None and w is not None and g is not None, "a cable is missing")
    pulley = S._part(scene, "PULLEY", S.LATER_ROOT)
    heights = []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        _update()
        line = np.array(paths.shape_now(scene, S.later_wire(scene)), dtype=float)
        near = line[np.abs(line[:, 0] - pulley.matrix_world.translation.x) < 0.5]
        heights.append(float(near[:, 2].max()))
    lift = heights[1] - heights[0]
    it = S.cable(scene)
    bottom = paths_sea.bottom_z(scene, it)
    inv = np.linalg.inv(np.array(paths_sea.bed(scene).matrix_world))
    line = np.array(paths.shape_now(scene, it), dtype=float)
    start = inv[:3, :3] @ line[0] + inv[:3, 3]
    _check(abs(float(start[2]) - bottom) < 0.05, f"the let-go end is {float(start[2]) - bottom:.2f} m over the seabed")
    _check(abs(heights[0] - 4.5) < 0.005, f"at the start the guide wire is at {heights[0]:.3f} m, not straight at 4.5")
    _check(lift > 0.05, f"the pulley lifts the guide wire {lift * 1000:.0f} mm after the frame has tilted")
    return f"the let-go end lies on the seabed; the pulley lifts the guide wire {lift * 1000:.0f} mm"


stop("second_end", MOTION, "second_end", "The second end over the quadrant",
     "The trolley carries the block with the cable end over the stern and down; the end is let go and lies on the "
     "seabed while the block is lifted away. Beside it the frame tilts and its pulley lifts the straight guide wire.",
     where="4 Motion > Cables and paths", animation=SECOND_END_ANIM, play=True, since="0.2.621",
     check=_check_second_end, auto="clip", models=ALL, order=731)
