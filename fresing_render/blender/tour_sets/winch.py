"""Test tour set "winch": Winch, sheaves and a moving end – its build and its stop (task 0766).

The learning set of the lesson "Winch, sheaves and a moving end" (``lessons/winch.py``): the winch model
(test_paths_a.step) and the davit (test_swivel.step) 6 m beside it; the build runs the lesson's steps (View, Show me and
Build it yourself make the same project), then saves a scene for the tour.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import ALL, Build, MOTION, _camera, _check, _look, _shot, _surround, _update, stop, tour_set

WINCH_ANIM = "Winch at work"            # = lessons/winch.ANIM


@tour_set("winch", "Winch, sheaves and a moving end", "test_paths_a.step", "test_swivel.step", added="0.2.599", changed="0.2.604",
          order=255)
def build_winch(b: Build):
    """The winch lesson's 12 steps (the davit put beside the winch, the A-frame's luff, the drum's turn, the wire drawn
    over both sheaves replacing the CAD rope and kept tight, the davit's slew and swivel joints, its wire read and
    turned by the swivel, one lead motion, its step built), then a scene for the tour."""
    from .. import lesson
    from ..lessons import winch as W
    sc = b.scene
    W.arrange(sc)
    _look("PRODUCT")
    _surround(b, "FACTORY")
    lesson.run(sc, "winch")
    _update()
    _check(W.wire(sc) is not None and W.davit_wire(sc) is not None, "a wire is missing")
    _camera(b, "ISO", "Tour view", lens=30.0)
    shot = _shot(b, "Tour: winch and davit")
    a = sc.fresing.animations[WINCH_ANIM]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_winch(scene):
    """Along the built film: the A-frame luffs 12° forward and the davit slews 45°; the winch pays out as the A-frame
    goes forward (its wire kept tight, the CAD rope hidden), the swivel head turns with the davit wire by more than 10°,
    both wires say OK."""
    from .. import joints, paths
    from ..lessons import winch as W
    w, dw = W.wire(scene), W.davit_wire(scene)
    _check(w is not None and dw is not None, "a wire is missing")
    for it in (w, dw):
        _check(paths.status(scene, it)[1] == "OK", f"'{it.name}' says: {paths.status(scene, it)[0]}")
    _check(W._replaced(scene), "the CAD wire rope is not replaced by the drawn wire")
    luff, slew = W.joint_of(scene, W.AFRAME, False), W.joint_of(scene, W.DAVIT, True)
    head = W.joint_of(scene, W.HEAD, True)
    seen = []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        _update()
        pay = joints.find(scene, paths.find(scene, w.name).joint)
        seen.append([joints.get_value(x) for x in (luff, slew, head, pay)])
    d_luff, d_slew, d_head, d_pay = (seen[1][k] - seen[0][k] for k in range(4))
    _check(abs(math.degrees(d_luff) - math.degrees(W.LUFF_TO)) < 0.5, f"the A-frame luffed {math.degrees(d_luff):.1f}°")
    _check(abs(math.degrees(d_slew) - math.degrees(W.SLEW_TO)) < 0.5, f"the davit slewed {math.degrees(d_slew):.1f}°")
    _check(abs(math.degrees(d_head)) > 10.0, f"the swivel head turned only {math.degrees(d_head):.1f}°")
    _check(abs(d_pay) > 0.01, f"the winch paid out {d_pay * 1000:.0f} mm while the A-frame luffed")
    return (f"A-frame {math.degrees(d_luff):.1f}°, davit {math.degrees(d_slew):.1f}°, swivel head "
            f"{math.degrees(d_head):.1f}°, winch {d_pay * 1000:+.0f} mm")


stop("winch", MOTION, "winch", "Winch, sheaves and a swivel",
     "On the left a deck winch: its grey wire runs from the drum up over the sheave at the top of a yellow A-frame, "
     "down under a second sheave between its legs and over the chute, hanging free. On the right a yellow davit with "
     "a wire over a sheave on a swivel head into an orange hook block. Playing: the A-frame tips forward and the drum "
     "turns to pay out, so the wire stays tight; then the davit slews round and the swivel head turns so its wire "
     "always runs straight into the sheave.",
     where="Lead motions (top bar) and 4 Motion > Cables and paths", animation=WINCH_ANIM, play=True,
     since="0.2.599", check=_check_winch, auto="clip", models=ALL, order=725)     # task 0773: about both models
