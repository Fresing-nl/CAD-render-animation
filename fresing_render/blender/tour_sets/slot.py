"""Test tour set "slot": a chain digs a deep, narrow slot (task 0920) – its build and its stop.

The plain box on two tracks of tools/make_test_slot_box.py on the app's own beach (``slot_example.set_up``, shared with the PC check's
motion.slot, which lays a cable in it as well)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

ANIM = "A deep slot"


@tour_set("slot", "Live ground - a deep, narrow slot", "test_slot_box.step", added="0.2.725", order=618.7)
def build_slot(b: Build):
    from .. import slot_example as X
    got = X.set_up(b.scene, cables=False, **X.DRY)      # (short and steep: cables cannot follow its first metres)
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=28.0)
    X.camera(b.scene, got, cam, b.scene.frame_start, before_build=True)
    a = got["animation"]
    a.name, a.start_shot = ANIM, _shot(b, "@deep_slot").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def say(got: dict) -> str:
    """What is wrong with the slot of ``slot_example.result`` ("" = nothing)."""
    import numpy as np
    if not 3.8 < got["deep"] < 4.6:
        return f"the slot is {got['deep']:.2f} m deep, not about 4.2 m"
    if not 0.6 < got["wide"] < 1.0:
        return f"the slot is {got['wide']:.2f} m wide, not about 0.65 m"
    if "mouth" not in got:                                     # (without cables)
        return ""
    if abs(got["mouth"]) > 0.08:
        return f"the cable shoe stands {got['mouth'] * 100:.0f} cm off the slot's bottom"
    level = got["at"] > got["deep"] - 0.5
    if level.sum() < 20 * got["cables"]:
        return "no cables lie in the slot"
    off = float(np.percentile(np.abs(got["lies"][level]), 95))
    if off > 0.03:
        return f"the cables lie {off * 100:.1f} cm off the slot's bottom"
    return ""


def _check_slot(scene):
    from .. import slot_example as X
    keep = scene.frame_current
    try:
        got = X.result(scene)
    finally:
        scene.frame_set(keep)
    wrong = say(got)
    _check(not wrong, wrong)
    return f"slot {got['deep']:.1f} m deep, {got['wide']:.2f} m wide"


stop("deep_slot", MOTION, "slot", "Live ground: a deep, narrow slot",
     "Press Build & play and wait until the bar is full. The boom goes down, its chain digs a slot 4 m deep and less than a metre wide. Its "
     "walls stand straight, low heaps lie beside it, the shoe for the cables follows in the open slot and behind it the slot "
     "falls shut. In the panel, pick Digging chain in the list: the box Digs a narrow slot has the width, how long it "
     "stays open and how much falls shut. Try Shuts within 2 m and Build again. It looks right, it is no calculation.",
     where=places.where("FRESING_PT_soil"), animation=ANIM, play=True, since="0.2.725", check=_check_slot, auto="clip", order=989.8)
