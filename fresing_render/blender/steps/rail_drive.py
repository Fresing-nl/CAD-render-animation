"""Train (number 23, task 0905e2): a train goes along the tracks as 4 Motion > Drive along a path > Trains on tracks has it. Its length comes from
its ride (``blender/rail_drive.py``); Build writes its vehicles', bogies' and wheelsets' keys."""

from __future__ import annotations

from . import PLAY, Kind, OnTimeLine


def label(b) -> str:
    from .. import rail_drive
    return rail_drive.step_label(b)


def prepare(scene, anim, b, warnings) -> None:
    from .. import rail_drive
    rail_drive.prepare(scene, anim, b, warnings)


def bake(k, b, f0, f1) -> None:
    from .. import rail_drive
    rail_drive.bake(k, b, f0, f1)


def cleared(scene) -> None:
    from .. import rail_drive
    rail_drive.cleared(scene)


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_rail_drive import draw_step
    draw_step(context, box, col, scene, a, b)


def add(context, a, b) -> None:
    from .. import rail_drive
    it = rail_drive.active(context.scene)
    if it is not None:
        b.train = it.name
        rail_drive.retime(context.scene, a, b)


def _track(scene, b) -> tuple:
    return ("train", b.train) if b.train else ()


def _check(scene, b) -> str:
    from .. import rail_drive
    return rail_drive.problem(scene, rail_drive.get(scene, b.train), b.train)


def _read(scene, b, before) -> None:
    from .. import animation, rail_drive
    rail_drive.retime(scene, animation.anim_of_block(scene, b), b)


TIME_LINE = OnTimeLine(PLAY, _track, check=_check, read=_read)

KINDS = (Kind("TRAIN", 23, "Train", "Drives a train along the tracks to the places you clicked, or as you drove it by hand, set in 4 Motion > "
              "Drive along a path > Trains on tracks. The ride gives the step its length", "TRACKING", motion=True, length="PROGRAM",
              label_of=label, prepare=prepare, bake=bake, draw=draw, add=add, cleared=cleared, time_line=TIME_LINE),)
