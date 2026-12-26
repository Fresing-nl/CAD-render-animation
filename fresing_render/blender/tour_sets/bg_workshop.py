"""Test tour set "bg_workshop": the one-click background "Workshop with overhead crane" – its build and its stop.

Task 0639a (one file per set, task 0585d3); ``order=`` puts the set and its stop at their place in the tour."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _check, _shot, stop, tour_set


@tour_set("bg_workshop", "Workshop with overhead crane", "test_mill.step", added="0.2.651", order=496.7)
def build_bg_workshop(b: Build):
    """The mill's import, the background picked round it, seen at eye height from the load bay."""
    from .. import bg_workshop
    b.s.env_detail = "SIMPLE"
    bg_workshop.set_up_test(b.scene)
    _shot(b, "@bg_workshop")


def _check_bg_workshop(scene):
    from .. import bg_workshop
    try:
        return bg_workshop.check_test(scene)
    except ValueError as exc:
        _check(False, str(exc))


stop("bg_workshop", LOOK, "bg_workshop", "Workshop with overhead crane",
     "The test mill in a 30 x 15 m workshop made round it with one click: a yellow 10 t overhead crane on its way to the mill, "
     "red welding curtains at the far end, a rack with steel along the wall, workbenches, gas bottles; behind you the end "
     "door stands open to the yard. On the top bar, Lead motions > Lift and move takes the hook from inside the "
     "open door to over the mill. Pick another Background and the workshop goes again; change it in Fresing > "
     "Surroundings maker… and it stays yours.",
     where="5 Scene & Render > Background & surroundings > Background", shot="@bg_workshop", since="0.2.651",
     check=_check_bg_workshop, models=ALL, order=298.7)
