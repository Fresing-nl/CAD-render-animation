"""Test tour set "lamps": lamps that work (task 0836a) – its build and its stop.

A truck, its trailer and a van made of plain boxes beside the test crane at night (``lamps_bench.set_up_test``, shared
with the PC check's scene.vehicle_lamps)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, LOOK, _check, _shot, _update, stop, tour_set


@tour_set("lamps", "Vehicle lamps", "test_crane_a.step", added="0.2.653", changed="0.2.685", order=617)
def build_lamps(b: Build):
    """Task 0836a: the lamps' bench at night, the truck driving, the van with its hazard lamps."""
    from .. import lamps_bench
    lamps_bench.set_up_test(b.scene)
    _update()
    _shot(b, "@vehicle_lamps")


def _check_vehicle_lamps(scene):
    from .. import lamps
    now = lamps.power_now(scene)
    dipped = [w for name, w in now if "Dipped" in name]
    _check(sum(w > 1.0 for w in dipped) >= 1, f"the headlamps do not light the road ({dipped})")
    _check(not any(w > 0.0 for name, w in now if "Stop" in name), "a stop lamp is on while the truck drives")
    keep, seen = scene.frame_current, []
    try:
        for f in range(1, 26):
            scene.frame_set(f)
            seen.append(max(w for name, w in lamps.power_now(scene) if "indicator" in name))
    finally:
        scene.frame_set(keep)
    _check(max(seen) > 0.0 and min(seen) == 0.0, "the van's hazard lamps do not flash")
    return f"{sum(w > 1.0 for w in dipped)} headlamp lights on, hazard lamps flash, {len(now)} real lights"


stop("vehicle_lamps", LOOK, "lamps", "Vehicle lamps at night",
     "A truck with a trailer and a van, plain boxes, at night beside the crane: the headlamps light the road in front "
     "of them, small lamps glow in their own colour (white in front, amber at the sides, red behind). Press Play "
     "(Space): the van's four indicators flash together. The row under Work lights sets how many lamps light the "
     "ground: Few, Normal or All.",
     where=places.where("FRESING_PT_weather") + " > Vehicle lamps that light the ground", since="0.2.653",
     check=_check_vehicle_lamps, order=285)
