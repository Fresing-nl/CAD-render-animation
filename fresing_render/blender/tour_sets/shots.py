"""Test tour set "shots": Three shots proposed for the test gantry – its build and its stop (task 0784).

One file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and each stop at their place in
the tour."""

from __future__ import annotations

from ..tour import Build, OUT, _check, _look, _shot, _update, stop, tour_set


@tour_set("shots", "Three shots", "test_gantry.step", added="0.2.615", changed="0.2.649", order=654)
def build_shots(b: Build):
    from .. import shot_proposals as SP
    sc = b.scene
    _look("PRODUCT")
    SP.forget()                          # the same three every time, whatever this session proposed before
    cams = SP.propose(sc)
    _check(len(cams) == 3, f"{len(cams)} cameras instead of three")
    sc.camera = cams[0]
    _update()
    _shot(b, "@shots")
    SP.forget()


def _check_shots(scene):
    """Three cameras with the names of the rules; the first two keep the whole gantry inside the picture and fill it,
    and no two of the three show the same view (45° apart, or one shows at least twice the width)."""
    import numpy as np

    from ...core import shot_rules as R
    from .. import cameras, shot_proposals as SP
    cams = sorted((c for c in cameras.fr_cameras(scene) if c.name.startswith("Shot ")), key=lambda c: c.name)
    _check(len(cams) == 3, f"{len(cams)} cameras called 'Shot …' instead of three")
    points, _motion = SP.motion_points(scene)
    middle = (points.min(axis=0) + points.max(axis=0)) / 2.0
    fills, views = [], []
    for c, kind in zip(cams, ("hero", "other", "detail")):
        _check(SP.kind_of(c) == kind, f"'{c.name}' is not the {kind} shot")
        if kind == "detail":
            mark = cameras.focus_marker(c)
            _check(mark is not None, f"'{c.name}' has no sharp spot")
            views.append(SP.view_of(c, np.array(mark.matrix_world.translation)))
            continue
        got = SP.shares(scene, c, points)
        bad = R.check_framing(got)
        _check(not bad, f"'{c.name}': {'; '.join(bad)}")
        fills.append(max(got[:2]))
        views.append(SP.view_of(c, middle))
    for i, j in ((0, 1), (0, 2), (1, 2)):
        _check(R.differ(views[i], views[j]), f"'{cams[i].name}' and '{cams[j].name}' show almost the same")
    return "the machine fills " + " and ".join(f"{100 * f:.0f} %" for f in fills) + " of the picture"


stop("shots", OUT, "shots", "Three shots proposed",
     "The gantry from three cameras the app chose by its own rules: the whole machine (you look through it now), its "
     "other side, and a close-up; each name says what the shot is for. Click each in the camera list: the whole machine stays inside the picture in the "
     "first two.", where="5 Scene & Render > Camera > Propose three shots", check=_check_shots, since="0.2.615", order=1325)
