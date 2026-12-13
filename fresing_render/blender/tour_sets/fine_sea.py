"""Test tour set "fine_sea": The fine sea – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _check, _look, _shot, _update, stop, tour_set


@tour_set("fine_sea", "The fine sea", "test_crane_a.step", added="0.2.397", changed="0.2.397", order=480)
def build_fine_sea(b: Build):
    """The crane on a North Sea at Quality Medium, the camera 8 m above the water close to it. The fine sea itself is
    not made here (a few hundred MB): the stop asks the user to press Make the fine sea."""
    from mathutils import Vector

    from .. import cameras, sea_settings, surroundings
    sc, s = b.scene, b.s
    _look("PRODUCT")
    s.env_detail = "DETAILED"
    s.background = "SEA"
    s.sea_moving = s.sea_foam = True
    sea_settings.apply_type(sc, "NORTH_SEA")
    s.sea.quality = "MEDIUM"
    _update()
    level = surroundings.waterline(sc)
    cam = cameras.add_camera(sc, "ISO", 35.0, "Tour: the fine sea")
    eye, at = Vector((-30.0, -28.0, level + 8.0)), Vector((-12.0, -4.0, level + 2.0))
    cam.matrix_world = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = eye
    sc.camera = cam
    _shot(b, "@fine_sea")


def _fine_sea_setup(scene):
    """Task 0404: 5 Scene & Render open at the sea's More fold."""
    from .. import panels
    try:
        panels.open_to("FRESING_PT_scene")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


def _check_fine_sea(scene):
    """Task 0404: a North Sea at Medium asks for its fine sea (nothing made by itself) with its size and time first;
    until it is made the sea is drawn as Low."""
    from .. import sea_detail, surroundings
    from ...core import sea_detail as D
    _check(scene.fresing.sea.type == "NORTH_SEA" and scene.fresing.sea.quality == "MEDIUM",
           f"the sea is {scene.fresing.sea.type} at {scene.fresing.sea.quality}, not the North Sea at Medium")
    p = sea_detail.plan_of(scene)
    _check(p is not None and p.frames == round(D.LEVELS["MEDIUM"].loop * sea_detail.fps(scene)),
           "the North Sea at Medium has no fine sea to make")
    state, words = sea_detail.status(scene)
    mb, secs = D.estimate(p)
    if state == "made":
        sea = next((o for o in scene.objects if o.get(surroundings.TAG) == "sea"), None)
        _check(sea is not None and "fine" in sea.data.materials[0].name, "the fine sea is made but not drawn")
        return f"{words}; the sea draws it"
    _check(state == "missing" and f"{mb:,.0f} MB" in words, f"the Sea panel says '{words}'")
    return f"not made yet: '{words}' ({p.n} x {p.n}, {p.frames} frames)"


stop("fine_sea", LOOK, "fine_sea", "The fine sea: Quality Medium",
     "The crane on a grey-green North Sea, seen from 8 m above the water. In 5 Scene & Render > Background & "
     "surroundings > More, Quality is Medium and the line under it says 'Fine sea not made for this shot – Make it "
     "(~619 MB, ~23 s)': nothing is made by itself, and the sea is drawn as Low. Press Make the fine sea: it asks "
     "first (about 600 MB, about 20–30 s), then a progress line runs and you can keep working. Then the line says "
     "'Fine sea made for this shot', and a render (F12) close to the water shows short wind waves on the big ones and "
     "white water where crests break. The bin next to the button deletes it again.",
     where="5 Scene & Render > Background & surroundings > More > Quality", since="0.2.397", check=_check_fine_sea,
     setup=_fine_sea_setup, order=180)
