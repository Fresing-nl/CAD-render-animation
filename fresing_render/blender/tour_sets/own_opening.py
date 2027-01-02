"""1046c. One floor gets the owner's two-light casement."""
from ..tour import ALL, Build, LOOK, _close_camera, _shot, stop, tour_set


def example(scene):
    from ...core import block_body, own_opening
    from .. import maker_blocks as blocks, ops_own_opening
    data = blocks.recipe(scene, [block_body.box(12, 0, 21, 6, 6.4)])
    data.update(kind="row", style="nl_thirties", number=113)
    ob, _ = blocks.build(scene, data)
    blocks.choose(scene, ob, "0.0.1")
    scene.fresing.maker.fitting_scope = "floor"
    ops_own_opening.block_fit(scene, own_opening.sample())
    return ob


@tour_set("own_opening", "My own window or door", "test_crane_a.step", added="next", order=498.23)
def build_mine(b: Build):
    example(b.scene)
    _close_camera(b, (16.5, 0, 3.2), 9, "Two lights")
    _shot(b, "@own_opening")


def check(scene):
    from .. import maker_blocks, own_distance
    ob = maker_blocks.picked(scene)
    if not ob or own_distance.ATTR not in ob.data.attributes or "floor:0.0.1" not in maker_blocks.read(ob)["fittings"]:
        raise RuntimeError("The upper row lost its own windows.")
    return "The upstairs windows have two lights and a narrow pane above them."


stop("own_opening", LOOK, "own_opening", "My own window or door",
     "Upstairs, each window has a narrow pane over two tall panes. In Outdoor, choose More, "
     "then My own window or door. Reset this storey to see the original windows.",
     where="Fresing > Surroundings maker… > Outdoor > More",
     since="next", check=check, models=ALL, order=296.925)
