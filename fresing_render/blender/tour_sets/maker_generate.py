"""Test tour set "maker_generate": a workshop made with one button round the mill – its build and its stop.

Task 0860b (one file per set, task 0585d3): Generate… of the Surroundings maker, a machine shop, size M, number 217
(``ops_maker_generate.set_up_test``, shared with the PC check's maker.generate). ``order=`` puts the set and its stop at
their place in the tour (behind the ready-made hall)."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("maker_generate", "A generated workshop round the mill", "test_mill.step", added="0.2.671", order=496.7)
def build_maker_generate(b: Build):
    """The mill's import, the machine shop with number 217 round it, seen at eye height."""
    from .. import maker_workshop, ops_maker_generate
    ops_maker_generate.set_up_test(b.scene)
    _outside, inside = maker_workshop.test_cameras(b.scene)
    b.scene.camera = inside
    _shot(b, "@maker_generate")


def _check_generated(scene):
    from .. import ops_maker_generate
    return ops_maker_generate.check_test(scene)


stop("maker_generate", LOOK, "maker_generate", "A generated workshop",
     "The test mill stands on the free floor of a machine shop that one button made: walls, roof, doors, windows, crane, "
     "lamps and looks. Open Fresing > Surroundings maker…, tab Workshop, Simple, and press Generate…: seven kinds with a "
     "picture, a size, and the number 217. Press Again a few times: each time another machine shop stands round the mill "
     "and the mill stays where it is; Back brings the one before. Type 217 and press Generate: this workshop is back. "
     "Ctrl+Z takes one step back at a time.",
     where="Fresing > Surroundings maker… (Workshop, Simple, Generate…)", since="0.2.671", check=_check_generated, models=ALL,
     order=298.7)
