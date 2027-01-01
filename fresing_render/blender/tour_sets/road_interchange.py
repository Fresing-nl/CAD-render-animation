"""Test tour set "road_interchange": a motorway with a diamond beside the test crane – its build and its stop.

Task 0629e: on the test crane's terrain (made larger for it) an interchange put down with one call of the page's own function, a
country road drawn on from one of its ends (``maker_roads.set_up_interchange``, shared with the PC check's
scene.road_interchange). ``order=`` puts the set after the crossing and the roundabout."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("road_interchange", "A motorway with an interchange", "test_crane_a.step", added="0.2.729", order=497.7)
def build_road_interchange(b: Build):
    """Task 0629e: a motorway past the test crane, a road over it on a bridge, two roundabouts and four slip roads."""
    from .. import cameras, maker_roads, maker_terrain
    maker_terrain.set_up_test(b.scene)
    maker_roads.set_up_interchange(b.scene)
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour interchange", points=maker_roads.interchange_view(b.scene))
    _shot(b, "@road_interchange")


def _check(scene):
    from .. import maker_roads
    return maker_roads.check_interchange(scene)


stop("road_interchange", LOOK, "road_interchange", "A motorway with an interchange",
     "A motorway with two lanes each way, hard shoulders and guard rails runs past the crane. A country road passes over it on "
     "a concrete bridge with a pier in the middle. On each side of the bridge there is a roundabout, and four slip roads go "
     "down to the motorway and up from it. The grass banks rise to the bridge on both sides. No hole or step shows where a "
     "road leaves another. Open the Surroundings maker, 6 Roads, and click Interchange 1 in the list: pick another Shape and "
     "the whole interchange changes. Drag its middle in the view: its roads come along.",
     where="Fresing > Surroundings maker… (Outdoor) > 6 Roads", since="0.2.729", check=_check, order=296.9)
