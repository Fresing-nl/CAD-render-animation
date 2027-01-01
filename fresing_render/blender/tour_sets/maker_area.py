"""Test tour set "maker_area": a yard made with one button round the test crane (task 0860h) – its build and its stop.

An industrial yard, small, number 2 (``ops_maker_area.set_up_test``, shared with the PC check's maker.area)."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("maker_area", "A generated yard round the crane", "test_crane_a.step", added="0.2.757", order=498.8)
def build_maker_area(b: Build):
    from .. import ops_maker_area as O
    O.set_up_test(b.scene)
    b.scene.camera = O.test_camera(b.scene, "Tour generated yard")
    _shot(b, "@maker_area")


def _check(scene):
    from .. import ops_maker_area
    return ops_maker_area.check_test(scene)


stop("maker_area", LOOK, "maker_area", "A generated yard",
     "The orange test crane stands on a fenced yard at work that one button made: a hall, a gate with a lodge on the road, stores, "
     "painted lines, a lorry, a forklift and people. Open Fresing > Surroundings maker…, tab Outdoor, and press Generate a yard, quay "
     "or field…. Press Again: another yard stands round the crane, and the crane stays where it is; Back brings this one back. Pull Quiet to busy to 0 % and press Generate: the same yard, nobody at work. Click Quay "
     "and press Generate: the crane stands on a quay by the sea. In step 12 Surfaces, quays, fences pick the fence and change "
     "Mesh to Steel pales. Ctrl+Z takes one step back at a time.",
     where="Fresing > Surroundings maker… (Outdoor, Generate a yard, quay or field…)", since="0.2.757", check=_check, models=ALL, order=298.8)
