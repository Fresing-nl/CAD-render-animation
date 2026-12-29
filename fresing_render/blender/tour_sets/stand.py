"""Test tour set "stand": the crane on an exhibition stand – its build and its stop (task 0643).

One file per set (task 0585d3), loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and its stop at
their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _camera, _check, _shot, _update, stop, tour_set


@tour_set("stand", "The crane on an exhibition stand", "test_crane_a.step", added="0.2.657", changed="0.2.685", order=499)
def build_stand(b: Build):
    s = b.s
    s.env_detail = "SIMPLE"
    s.env_stand_kit, s.env_stand_style, s.env_stand_things = "", "DARK", True
    s.background = "SHOWROOM"
    _update()
    _camera(b, "LOW", "Tour view")
    _shot(b, "@showroom")


def _check_stand(scene):
    """The stand stands round the crane with a logo (or a name) on its wall, and no wall is nearer than the way round."""
    from ...core import showroom as R
    from .. import showroom_looks, surroundings
    root = surroundings.root_object()
    _check(root is not None and root["fr_kind"] == "SHOWROOM", "the exhibition stand is not there")
    names = {ob.name.split(": ")[-1].split(".")[0] for ob in surroundings._objects(scene)}
    _check({"back", "side", "floor", "contact"} <= names, f"a part of the stand is missing: {sorted(names)}")
    _check("logo" in names or "name" in names, "there is no logo and no name on the wall")
    kit = showroom_looks.kit(scene)
    _check(float(root["fr_seen"]) > 0.5, f"only {float(root['fr_seen']):.0%} of the logo shows past the crane")
    return f"style {R.STYLES[('WHITE', 'DARK', 'WOOD').index(scene.fresing.env_stand_style)]}, kit '{kit.name}', " \
           f"{float(root['fr_seen']):.0%} of the logo's place shows past the crane"


stop("showroom", LOOK, "stand", "The crane on an exhibition stand",
     "The crane on a dark exhibition stand: a gloss floor with a coloured edge, two walls with lines of light and a band in "
     "the brand kit's first colour, the kit's logo on a light box with the web address under it, a light frame above, and a "
     "counter with a person, two stools and a leaflet stand. Choose another Style or Brand kit: the stand changes at once. "
     "Turn the view behind a wall: the wall is not drawn, so the crane stays in sight.",
     where="5 Scene & Render > Background & surroundings > Background: Exhibition stand", check=_check_stand,
     since="0.2.657", order=299)
