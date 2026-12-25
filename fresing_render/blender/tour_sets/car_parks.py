"""Test tour set "car_parks": bays on a deck, a car park and a multi-storey (task 0895c) – its build and its stop.

``maker_car_park.example`` on the invented deck pontoon (test_deck.step, tools/make_test_deck.py), shared with the PC check's scene.car_parks."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("car_parks", "Car parks", "test_deck.step", added="next", order=498.7)
def build_car_parks(b: Build):
    from .. import maker_car_park as M
    M.example(b.scene)
    b.scene.camera = M.example_camera(b.scene, "Tour car parks")
    _shot(b, "@car_parks")


def _check(scene):
    from .. import maker_car_park as M
    return M.check_example(scene)


stop("car_parks", LOOK, "car_parks", "Car parks: bays on a deck, a car park, a multi-storey",
     "In front a dark blue pontoon: bays with white lines on its deck, half of them with a car, none on the grey hatch or under the white "
     "house. Behind it a car park on asphalt with trees, lamp posts and a barrier, half full; behind that a car park of three floors with "
     "ramps, slats along its sides and cars on its roof. Open Fresing > Surroundings maker…, Outdoor, step 9 Car parks: pick Car park 2 "
     "in the list and drag Filled – cars come and go, the others stay where they are; 60° stands the bays slanted. Press Slots here…, "
     "click the grey hatch: it says that the surface is too small. Ctrl+Z takes every change back.",
     where="Fresing > Surroundings maker… (Outdoor > 9 Car parks)", since="next", check=_check, models=ALL, order=296.97)
