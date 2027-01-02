"""1046a. An office and a loading bay against its side."""
from ..tour import ALL, Build, LOOK, _close_camera, _shot, stop, tour_set


@tour_set("shape_building", "Building from a shape", "test_crane_a.step", added="next", order=498.2)
def build_shape(b: Build):
    from .. import maker_blocks
    maker_blocks.example(b.scene)
    _close_camera(b, (21, 4, 3), 15, "Joined blocks")
    _shot(b, "@shape_building")


def check(scene):
    from .. import maker_blocks
    return maker_blocks.check_example(scene)


stop("shape_building", LOOK, "shape_building", "Building from a shape",
     "A two-storey office has a low wing with loading gates. In Outdoor, choose More and Pull side. "
     "Click the office front, move towards you and click again. The wing keeps its gates.",
     where="Fresing > Surroundings maker… > Outdoor > Building from a shape",
     since="next", check=check, models=ALL, order=296.92)
