"""Test tour set "real_rails": the railway of a real place, made from a map – its build and its stop.

Task 0906b (one file per set, task 0585d3): the western half of an invented station that ships with the app, made as the page
"Real place" makes it (``place_rails.example``, shared with the PC check's maker.real_rails), the test crane beside it. No network."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("real_rails", "Railways of a real place", "test_crane_a.step", added="next", order=498.6)
def build_real_rails(b: Build):
    from .. import place_rails
    place_rails.example(b.scene)
    b.scene.camera = place_rails.example_camera(b.scene, "Tour real rails")
    _shot(b, "@real_rails")


def _check(scene):
    from .. import place_rails
    return place_rails.check_example(scene)


stop("real_rails", LOOK, "real_rails", "The railway of a real place, made from a map",
     "A main line of two tracks that opens out into a station: tracks leave to the left and right through turnouts, rows of houses far "
     "to both sides, the test crane on the bare ground beside the line. The station is invented; it was made from a map file the way "
     "Real place makes one from a link. Open Fresing > Surroundings maker…, Outdoor, step 10 Railway tracks and click a track in the "
     "view: its points show, and it can be changed like one you drew yourself. In step 1 press Real place…: box 4 has the "
     "tick Railways with what was made under it.",
     where="Fresing > Surroundings maker… (Outdoor > 1 > Real place…)", since="next", check=_check, models=ALL, order=296.96)
