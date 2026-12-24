"""Test tour set "under_water": the camera under water (task 0841) – its build and its stops."""

from __future__ import annotations

from ..tour import Build, LOOK, _look, _shot, stop, tour_set


@tour_set("under_water", "The camera under water", "test_thrusters.step", added="0.2.665", order=481)
def build_under_water(b: Build):
    """The test vessel's stern on a Tropical sea: one camera under the hull, one with its lens in the surface."""
    from .. import underwater
    _look("PRODUCT")
    cams = underwater.set_up_test(b.scene)
    _shot(b, "@under_water")
    b.scene.fresing.sea_under_look = "CINEMA"
    _shot(b, "@under_water_looks")
    b.scene.fresing.sea_under_look = "REAL"
    b.scene.camera = cams["half"]
    _shot(b, "@half_in_water")
    b.scene.camera = cams["under"]


def _check_under(scene):
    from .. import underwater
    return underwater.check_text(scene)


stop("under_water", LOOK, "under_water", "Under the hull",
     "The camera is under water, below the stern: blue-green water that hides what is far away, the two thrusters, the "
     "surface overhead with the sky bright in it and the hull mirrored round that, a net of light on the sea floor and "
     "on the hull, small bits floating. You did not switch anything on: any camera you put under the surface shows this. "
     "Move the camera up out of the water and the sea looks as always.",
     where="5 Scene & Render > Background & surroundings", since="0.2.665", check=_check_under, order=290.5)

def _check_look(scene):
    from .. import underwater
    if scene.fresing.sea_under_look != "CINEMA":
        raise AssertionError(f"the saved scene's look is {scene.fresing.sea_under_look}, not Deep blue")
    return "Deep blue; " + underwater.check_text(scene)


stop("under_water_looks", LOOK, "under_water", "Six looks under water",
     "The same view in the look Deep blue: dark blue below, bright above, sunbeams, the hull and thrusters clear. Pick the others under "
     "Look under water: Clear, Bright turquoise, Murky green, Plain (for explaining) and As the ocean type. Open Adjust the look under water and drag a slider: the picture follows. This saved "
     "scene keeps its own look; Go to another stop and it is back to the ocean type's.",
     where="5 Scene & Render > Background & surroundings", since="0.2.665", check=_check_look, order=290.55)

stop("half_in_water", LOOK, "under_water", "Half in, half out",
     "The lens is in the water's surface: sky and the ship's side above the waterline, the hull and the thrusters under "
     "it, and between them the surface itself, seen from below. No black band and no white line. In a film the camera "
     "may sink or rise through this.",
     where="5 Scene & Render > Background & surroundings", since="0.2.665", check=_check_under, order=290.6)
