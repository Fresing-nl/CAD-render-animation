"""Test tour set "outdoor_beach": a typical beach round the machine (task 0873a) – its build and its stop.

Low dunes with a way down, two sand bars, the sea at mean level, the test crane driven into the water
(``maker_coast.set_up_test``, shared with the PC check's maker.beach)."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("outdoor_beach", "A beach with the sea in it", "test_crane_a.step", added="0.2.674", changed="0.2.685", order=498.5)
def build_outdoor_beach(b: Build):
    """Task 0873a: the test beach, seen over the water."""
    from .. import maker_coast
    maker_coast.set_up_test(b.scene)
    b.scene.camera = maker_coast.test_camera(b.scene, "Tour beach")
    _shot(b, "@outdoor_beach")


def _check_beach(scene):
    from .. import maker_coast
    return maker_coast.check_test(scene)


stop("outdoor_beach", LOOK, "outdoor_beach", "A beach with the sea in it",
     "Seen over the water: the crane stands with its foot in the sea, on the sand under it. Behind it the wet beach, "
     "darker and shining, then the dry sand and low dunes with a wide gap and a concrete track down to the beach. The coast "
     "goes on to the left and the right. Behind the dunes lies flat grass with a farm track. Open Fresing > Surroundings maker…, Outdoor: under 1 Ground area press In the "
     "water, Water line, Dry beach and Behind the dunes – the crane goes there and stands on the sand; Water level… puts the sea at low or "
     "high tide; Beach: change it… opens the choices, and another number gives another beach. Brushes, paint, roads and "
     "plants work on it as on any ground.",
     where="Fresing > Surroundings maker… (Outdoor > 1 Ground area > Beach…)", since="0.2.674", check=_check_beach,
     models=ALL, order=296.95)
