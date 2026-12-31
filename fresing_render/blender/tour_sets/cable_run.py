"""Test tour set "cable_run": a machine lays two cables from the beach inland to an open pit (task 0879b) – its build and its stop.

The plain box on tracks of tools/make_test_run_box.py on the app's own beach (``cable_run_example.set_up``, its short line, shared with the
PC check's motion.cable_run)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

ANIM = "Cable run"


@tour_set("cable_run", "A cable run inland", "test_run_box.step", added="0.2.741", order=269)
def build_cable_run(b: Build):
    from .. import cable_run
    from .. import cable_run_example as X
    got = X.set_up(b.scene, short=True)
    cable_run.settings(b.scene).camera = False                  # (the stop has a camera of its own, over the pit)
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=32.0)
    X.camera(b.scene, got, cam)
    a = got["animation"]
    a.name, a.start_shot = ANIM, _shot(b, "@cable_run").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_run(scene):
    from .. import cable_run_example as X
    keep = scene.frame_current
    try:
        got = X.result(scene)
    finally:
        scene.frame_set(keep)
    _check(got["pit"] > 1.8, f"the pit is only {got['pit']:.2f} m deep")
    _check(got["ends"] == 2, f"{got['ends']} cables end in the pit, expected 2")
    _check(got["goes_in"] > 0.8, f"where the tool goes in again only {100 * got['goes_in']:.0f} % of its depth is open at the guide")
    _check(got["between"] < 0.1 and got["foot"] < 1.0, f"ground {got['between'] * 100:.0f} cm high between the guide and the pit, {got['foot']:.1f} m apart")
    _check(got["air"] < 0.01, f"the cables' ends stand {got['air'] * 100:.0f} cm over the pit's floor")
    _check(got["slot"] > 0.8, f"the slot behind the tool is only {got['slot']:.2f} m deep")
    _check(got["turf"] > 50, f"only {got['turf']} pieces of torn grass")
    _check(got["marks"] > 0.03, "the turn on the spot left no marks")
    return (f"{got['pieces']} pieces of film, two cables end in a pit {got['pit']:.1f} m deep, {got['turf']} pieces of torn grass, "
            f"marks up to {got['marks'] * 100:.0f} cm high")


stop("cable_run", MOTION, "cable_run", "Two cables from beach to pit",
     "Press Build & play and wait until the bars are full (about a minute). A plain box on tracks digs a slot and lays two cables in it, through "
     "the gap in the dunes and into the grass. It lifts its tool, turns on the spot and goes on; the tracks leave churned ground there and the grass "
     "lies torn beside the slot. The cables lie in an open bow there. At the end they come out of the guide one after the other, and then "
     "they lie ready in an open pit. In 4 Motion > Cable run, Everything goes through stands beside a tick. Drag a dot of the line "
     "sideways until it turns red, then press Round it.",
     where=places.where("FRESING_PT_cable_run"), animation=ANIM, play=True, since="0.2.741", check=_check_run,
     auto="clip", order=679)
