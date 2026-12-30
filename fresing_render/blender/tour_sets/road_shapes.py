"""Test tour set "road_shapes": two motorways that cross and a stack put on them from "What fits here" – its build and its stops.

Task 0629f: on the test crane's terrain (made larger for it) two motorways drawn, one over the other, then the shape picked from what
fits (``maker_roads.set_up_crossing``, shared with the PC check's scene.road_shapes)."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("road_shapes", "Two motorways that cross", "test_crane_a.step", added="next", order=497.8)
def build_road_shapes(b: Build):
    """Task 0629f: two motorways at 78 degrees; What fits here; a stack on four levels put on them."""
    from .. import cameras, maker_roads
    maker_roads.set_up_crossing(b.scene, "stack", big=True)
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour stack", points=maker_roads.interchange_view(b.scene, 260.0))
    _shot(b, "@road_shapes")


def _check(scene):
    from .. import maker_roads
    return maker_roads.check_interchange(scene)


stop("road_shapes", LOOK, "road_shapes", "Two motorways and a stack on four levels",
     "Two motorways cross beside the crane. Four slip roads for turning left go over and under them on long concrete decks, four for "
     "turning right lie outside. No column stands on a road, and each deck is flat enough for a truck. Open the Surroundings maker, 6 "
     "Roads, and click Interchange 1 in the list. Press What fits here: a list opens with the shapes that fit, smallest first, with "
     "their length, height and metres of bridge. Pick Cloverleaf: the loops lie where the long decks were. Drag the square dot at the "
     "side to make it larger or smaller; when it gets too small, the line at the bottom says which rule is broken.",
     where="Fresing > Surroundings maker… (Outdoor) > 6 Roads", since="next", check=_check, order=296.95)
