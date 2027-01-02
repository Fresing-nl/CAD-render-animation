"""1046b. A cover over two parts of the public mill."""
from ..tour import Build, LOOK, _camera, _shot, _update, stop, tour_set


@tour_set("wall_details", "Cover a machine", "test_mill.step", added="next", order=498.2)
def build_details(b: Build):
    from .. import wall_details
    wall_details.mill_cover(b.scene)
    _update()
    _camera(b)
    _shot(b, "@wall_details")


def check_cover(scene):
    from ..wall_details import DETAIL
    from ..tour import _check
    covers = [o for o in scene.objects if o.get(DETAIL) == "tarp"]
    _check(len(covers) == 1, "The mill needs one cover")
    ob = covers[0]
    _check(ob.parent is not None and ob.parent.name.startswith("SPINDLE HOUSING"), "The cover lost its mounting")
    _check(ob.data.shape_keys is not None and len(ob.data.shape_keys.animation_data.drivers) == 2,
           "The loose edges have lost their wind")
    return "One blue cover over the spindle housing and its motor"


stop("wall_details", LOOK, "wall_details", "Cover a machine",
     "A blue tarpaulin covers the head of the mill. Look for folds and ties along its bottom edge. "
     "Move closer to see the eyelets. The table and cutter below it stay visible.",
     where="5 Scene & Render > Wall details…", since="next", check=check_cover, order=296.92)
