"""Test tour set "bg_workshop_small": the background "Workshop with overhead crane" in its size Small workshop.

Task 0639d (one file per set, task 0585d3); ``order=`` puts the set and its stop at their place in the tour."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _check, _shot, stop, tour_set


@tour_set("bg_workshop_small", "Small workshop", "test_mill.step", added="0.2.759", order=496.75)
def build_bg_workshop_small(b: Build):
    """The mill's import, the small workshop picked round it, seen at eye height from the corner beside the open door."""
    from .. import bg_workshop
    b.s.env_detail = "SIMPLE"
    bg_workshop.set_up_small(b.scene)
    _shot(b, "@bg_workshop_small")


def _check_bg_workshop_small(scene):
    from .. import bg_workshop
    _check(scene.fresing.env_workshop_size == "SMALL", "Size is not on Small workshop")
    try:
        return bg_workshop.check_test(scene)
    except ValueError as exc:
        _check(False, str(exc))


stop("bg_workshop_small", LOOK, "bg_workshop_small", "Small workshop, light crane",
     "The test mill in a small workshop of about 6 x 6 m made close round it: painted block walls, a workbench with a vice "
     "and a tool board, a red cabinet, a shelf, and a yellow 2 t light crane hanging from the roof. Click Size: Crane hall "
     "and the big hall stands there instead; Small workshop brings this room back. On the top bar, Lead motions > Lift "
     "and move takes the hook from the open door to over the mill, "
     "its push-button pendant clear of the column.",
     where="5 Scene & Render > Background & surroundings > Size", shot="@bg_workshop_small", since="0.2.759",
     check=_check_bg_workshop_small, models=ALL, order=298.75)
