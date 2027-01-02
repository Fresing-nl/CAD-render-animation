"""Look stop for life around a crane."""
from ..tour import LOOK, _camera, _check, _look, _shot, _update, stop, tour_set


@tour_set("life", "Birds by the sea", "test_crane_a.step", added="next", order=521)
def make(b):
    import bpy
    _look("PRODUCT")
    b.s.env_detail = "SIMPLE"
    b.s.background = "SEA"
    _update()
    _camera(b, "ISO", "Coast", lens=24.)
    b.scene.frame_end = 96
    bpy.ops.fresing.life()
    _shot(b, "@life")


def check(scene):
    _check("gull" in scene.fresing.life_kinds.split(), "No path for a gull")
    _check(any(o.get("fr_life") == "display" for o in scene.objects), "The movement table is missing")
    return "Gulls flying"


stop("life", LOOK, "life", "Birds by the sea",
     "The crane stays in front. Scrub the time line to see the gulls turn and glide above the sea.",
     where="5 Scene & Render > Life", since="next", check=check, order=191)
