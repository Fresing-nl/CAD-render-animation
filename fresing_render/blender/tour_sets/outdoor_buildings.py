"""Test tour set "outdoor_buildings": buildings on the ground – its build and its stop.

Task 0630b (one file per set, task 0585d3; a set of its own – owner: not in the set "maker"): the test crane inside a
hall on hilly ground, an office and a store fitted to the hill, an asphalt yard in front of the hall
(``maker_site.set_up_test``, shared with the PC check's maker.buildings). ``order=`` puts the set and its stop at their
place in the tour (after the outdoor set)."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("outdoor_buildings", "Buildings on the ground", "test_crane_a.step", added="0.2.626", changed="0.2.685", order=498)
def build_outdoor_buildings(b: Build):
    """Task 0630b: the test site round the crane, seen from high in front of the hall."""
    from .. import maker_site
    maker_site.set_up_test(b.scene)
    b.scene.camera = maker_site.test_camera(b.scene, "Tour buildings")
    _shot(b, "@outdoor_buildings")


def _check_buildings(scene):
    from .. import maker_site
    return maker_site.check_test(scene)


stop("outdoor_buildings", LOOK, "outdoor_buildings", "Buildings on the ground",
     "Seen from high in front: a hall with a dark pitched roof stands level where the machine is (the test crane is "
     "inside it), a dark asphalt yard along its front and a concrete apron before each door. A flat-roofed office stands "
     "higher on the slope to the right, a small store turned at an angle on the ground behind to the left. Each building has its "
     "own flat ground with a gravel strip round its walls, and the grass runs up to it without a step or a gap. Open "
     "Fresing > Surroundings maker…, Outdoor: move the mouse over the store in the window's view – it is outlined; "
     "press and drag it: a light blue form follows, R turns it, and when you let go the store, its ground and its "
     "apron stand there. Ctrl+Z puts it back. Step 8 Buildings lists the three buildings and the yard.",
     where="Fresing > Surroundings maker… (Outdoor > 8 Buildings)", since="0.2.626", check=_check_buildings, models=ALL,
     order=296.9)
