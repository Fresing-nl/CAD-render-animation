"""Drive (number 18, task 0846c): a thing goes along its path of 4 Motion > Drive along a path. Its length comes from the
plan (``blender/drive.py``); Build writes its place at every frame."""

from __future__ import annotations

from . import PLAY, Kind, OnTimeLine


def label(b) -> str:
    from .. import drive
    return drive.step_label(b)


def prepare(scene, anim, b, warnings) -> None:
    from .. import drive
    drive.prepare(scene, anim, b, warnings)


def bake(k, b, f0, f1) -> None:
    from .. import drive
    drive.bake(k, b, f0, f1)


def after(scene, anim, blocks, warnings) -> None:
    from .. import drive
    drive.after(scene, anim, blocks, warnings)


def cleared(scene) -> None:
    from .. import drive
    drive.cleared(scene)


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_drive import draw_step
    draw_step(context, box, col, scene, a, b)


def add(context, a, b) -> None:
    from .. import drive
    it = drive.active(context.scene)
    if it is not None:
        b.drive = it.name
        drive.retime(context.scene, a, b)


def _track(scene, b) -> tuple:
    """The thing it moves: two paths of one thing are one track."""
    from .. import drive
    item = drive.get(scene, b.drive)
    ob = item.thing if item is not None else None
    return ("drive", ob.name if ob is not None else b.drive) if b.drive else ()


def _check(scene, b) -> str:
    from .. import drive
    return drive.problem(scene, drive.get(scene, b.drive), b.drive)


def _read(scene, b, before) -> None:
    from .. import animation, drive
    drive.retime(scene, animation.anim_of_block(scene, b), b)


TIME_LINE = OnTimeLine(PLAY, _track, check=_check, read=_read)

KINDS = (Kind("DRIVE", 18, "Drive", "Moves a machine, a vehicle or a prop along its path over the ground, at the speeds and "
              "with the stops set in 4 Motion > Drive along a path. The path gives the step its length", "AUTO",
              motion=True, length="PROGRAM", label_of=label, prepare=prepare, bake=bake, draw=draw, add=add, after=after,
              cleared=cleared, time_line=TIME_LINE),)
