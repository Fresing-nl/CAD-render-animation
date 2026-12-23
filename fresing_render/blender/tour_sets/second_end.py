"""Test tour set "second_end": The second end over the quadrant – the lesson's build and its stop (task 0772; task 0532g:
on ONE cable).

The build runs the lesson's steps (``lessons/second_end.py``) on the workboat with its lay line, so View, Show me and
Build it yourself make the same project."""

from __future__ import annotations

from ..tour import Build, MOTION, _camera, _check, _look, _shot, _update, stop, tour_set

SECOND_END_ANIM = "Second end"              # = lessons/second_end.ANIM
SHOT = "Tour: second end"


@tour_set("second_end", "The second end over the quadrant (lesson)", "test_lay.step", added="0.2.621", changed="0.2.646", order=231)
def build_second_end(b: Build):
    import numpy as np

    from .. import lesson
    sc = b.scene
    _look("PRODUCT")
    lesson.run(sc, "second_end")
    sc.fresing.sea_cutaway = True
    _update()
    # (from behind the stern: from the bow side the hull hides the quadrant on its way down)
    _camera(b, "ISO_LEFT", "Tour view", lens=35.0, points=np.array([(6.0, -2.5, 6.0), (6.0, 3.0, 6.5), (-22.0, 0.0, -20.0),
                                                                    (-4.0, 0.0, -20.0), (-3.0, 0.0, 6.5)]))
    shot = _shot(b, SHOT)
    sc.fresing.animations[SECOND_END_ANIM].start_shot = shot.name


def _check_second_end(scene):
    """The built film: the end leaves the carousel, rides on one spot of the quadrant, lies on the seabed at the end; the
    cable keeps its length from the moment the end is off."""
    import numpy as np

    from .. import paths, second_end
    from ..lessons import second_end as S
    it = S.cable(scene)
    _check(it is not None and len(paths.items(scene)) == 1, "the film is not made with one cable")
    fps = S.FPS
    frames = {"spool": 25, "off": int(6.0 * fps), "held": int((S.LOWER_AT + 2.0) * fps), "deep": S.LET_GO_FRAME - 2,
              "end": scene.frame_end}
    length, spot, states = {}, [], {}
    for name, f in frames.items():
        scene.frame_set(f)
        _update()
        it = S.cable(scene)
        states[name] = second_end.state(scene, it)
        line = np.array(paths.shape_now(scene, it), dtype=float)
        length[name] = float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
        if name in ("held", "deep"):
            q = S.part(scene, "QUADRANT")
            spot.append((np.linalg.inv(np.array(q.matrix_world)) @ np.append(line[0], 1.0))[:3]
                        * float(q.matrix_world.to_scale()[0]))
            last = second_end.ahead(scene, it)
    low = float(line[0, 2]) - float(line[-1, 2])
    _check([states[k] for k in frames] == ["SPOOL", "OFF", "HELD", "HELD", "HELD"], f"the end is {states}")
    drift = max(abs(length[k] - length["off"]) for k in ("held", "deep", "end"))
    _check(drift < 0.002, f"the cable's length changes by {drift * 1000:.1f} mm once its end is off")
    moved = float(np.linalg.norm(spot[1] - spot[0]))
    _check(moved < 0.001, f"the end slides {moved * 1000:.1f} mm on the quadrant")
    _check(abs(low) < 0.05, f"the let-go end lies {low:.2f} m over the cable on the seabed")
    _check(last > 5.0, f"the vessel went on {last:.1f} m while the quadrant went down")
    return (f"one cable, {length['off']:.1f} m from the off on (within {drift * 1000:.1f} mm), the end on one spot of the "
            f"quadrant, the vessel {last:.1f} m further")


stop("second_end", MOTION, "second_end", "The second end over the quadrant",
     "The cable's second end leaves the carousel – which then stands still –, runs over the guide sheave, through both "
     "tensioners and over the stern chute. The quadrant comes up under the cable, holds the end and takes it down to the "
     "seabed; there it lets go, the end lies down flat in the bend it had, and the quadrant comes up empty.",
     where="4 Motion > Cables and paths", animation=SECOND_END_ANIM, play=True, since="0.2.621", changed="0.2.646",
     check=_check_second_end, auto="clip", order=731)
