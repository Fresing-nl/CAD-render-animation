"""Test tour set "jets": Sprays water (task 0898c) – its build and its stops: a water truck drives, its spray bar wets the road,
its monitor swings over a container; a hand nozzle and a burst pipe (``blender/jets_example.py``, shared with the PC check)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, LOOK, MOTION, _check, _look, _shot, _update, stop, tour_set


@tour_set("jets", "Sprays water", "test_jets.step", added="next", order=236)
def build_jets(b: Build):
    from .. import jets_example as X
    sc = b.scene
    _look("PRODUCT")
    a = X.set_up(sc, film=True)["animation"]
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    X.camera(sc, "Tour: water")
    _update()
    a.start_shot = _shot(b, "@jets").name


def _keys(scene) -> dict:
    from .. import jets
    return {it.name: it.key for it in jets.items(scene)}


def _check_jets(scene):
    from .. import jets, jets_example as X
    k = _keys(scene)
    _check(set(k) == {"Fire monitor", "Spray bar", "Cone", "Broken pipe"}, f"these spray: {', '.join(sorted(k))}")
    jets.refresh(scene)
    cone, pipe = X.seen(scene, k["Cone"]), X.seen(scene, k["Broken pipe"])
    _check(cone["lumps"] > 200 and 5.0 < cone["far"] < 25.0, f"the hand nozzle's water: {cone}")
    _check(pipe["lumps"] > 200 and pipe["wet"] > 1.0, f"the burst pipe's water: {pipe}")
    return f"{jets.words(scene, jets.get(scene, k['Cone']))}; the pipe wets {pipe['wet']:.0f} m²"


def _check_film(scene):
    """Nothing before the monitor opens; its water comes down on the container while it swings; the road stays wet."""
    from .. import jets, jets_example as X
    k = _keys(scene)
    fps = scene.render.fps / scene.render.fps_base
    first = scene.frame_start
    at = {}
    for s in (0.3, 3.0, 5.0, X.OFF + 0.3, X.END):
        scene.frame_set(first + round(s * fps))
        _update()
        at[s] = (X.seen(scene, k["Fire monitor"]), X.seen(scene, k["Spray bar"]))
    _check(at[0.3][0]["lumps"] == 0, "water came out before the monitor was turned on")
    far = at[3.0][0]["far"]
    _check(30.0 < far < 70.0, f"the monitor's water reaches {far:.0f} m, not 30 to 70")
    _check(at[X.OFF + 0.3][0]["lumps"] > 100, "the water in the air was gone as soon as the monitor was shut")
    _check(at[X.END][0]["lumps"] < 100, "water still flies 3 s after the monitor was shut")
    run = jets.runs(scene)[k["Fire monitor"]]
    box = X.named(scene, "CONTAINER")
    at_box = run.hits.at[..., 2] > 0.3
    _check(bool(at_box.any()), f"the water never came down on {box.name}")
    wet = [at[s][1]["wet"] for s in (0.3, 3.0, 5.0)]
    _check(wet[0] < wet[1] < wet[2] and at[X.END][1]["wet"] >= wet[2] - 1.0, f"the wet road: {wet}")
    return f"the monitor reaches {far:.0f} m and hits the container; the road behind the truck: {at[X.END][1]['wet']:.0f} m² wet"


stop("jets", LOOK, "jets", "Sprays water: a hand nozzle and a burst pipe",
     "Before any Build: the nozzle in the stand sprays a cone, water bursts out of the pipe, the ground under both is wet and "
     "dark. Click Cone in the list: a line in the view ends in a dot where the water lands. Drag the dot: the water follows. The "
     "line at the bottom of the panel says how much water it is and how far it goes.",
     where=places.where("FRESING_PT_jets"), since="next", check=_check_jets, order=179)

stop("jets_film", MOTION, "jets", "Sprays water: the monitor swings over the container",
     "The truck drives and its spray bar leaves a wet lane on the road. The monitor on its tank opens, swings over the blue "
     "container and shuts. Water that is in the air flies on where it was sent: the arc bends while the monitor turns, and "
     "after it shuts the last water still comes down.",
     where=places.where("FRESING_PT_jets") + "; 6 Animation", since="next", animation="Sprays water", play=True,
     check=_check_film, auto="clip", order=695)
