"""Lift a cable over (number 21, task 0870d): a crane takes cables from a rack and lays each over its quadrant. Its length comes from
the times of its cables (``blender/cable_lift.py``); Build writes the crane, the slings and the cables."""

from __future__ import annotations

from . import PLAY, Kind, OnTimeLine


def label(b) -> str:
    from .. import cable_lift
    return cable_lift.step_label(b)


def prepare(scene, anim, b, warnings) -> None:
    from .. import cable_lift
    cable_lift.prepare(scene, anim, b, warnings)


def bake(k, b, f0, f1) -> None:
    from .. import cable_lift
    cable_lift.bake(k, b, f0, f1)


def cleared(scene) -> None:
    from .. import cable_lift
    cable_lift.cleared(scene)


def retimed(scene, a) -> None:
    from .. import cable_lift
    cable_lift.tidy(scene)


def duplicate(context, a, src, nb) -> None:
    from .. import cable_lift
    nb.cable_lift = cable_lift.copy_set(context.scene, src.cable_lift)


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_cable_lift import draw_step
    draw_step(context, box, col, scene, a, b)


def _track(scene, b) -> tuple:
    """The crane it moves: two lifts with one crane are one track."""
    from .. import cable_lift
    item = cable_lift.get(scene, b.cable_lift)
    return ("cable_lift", item.crane.name) if item is not None and item.crane is not None else ()


def _check(scene, b) -> str:
    from .. import cable_lift
    return cable_lift.problem(scene, cable_lift.get(scene, b.cable_lift), b.cable_lift)


def _read(scene, b, before) -> None:
    from .. import animation, cable_lift
    cable_lift.retime(scene, animation.anim_of_block(scene, b), b)


KINDS = (Kind("CABLE_LIFT", 21, "Lift a cable over", "A crane takes cables from a rack, one after another, lifts each over the machine and "
              "lays it over its quadrant. There it becomes the machine's own cable, which goes into the ground when the machine drives. "
              "The cables' times give the step its length", "HOOK",
              motion=True, length="PROGRAM", label_of=label, prepare=prepare, bake=bake, draw=draw, cleared=cleared,
              retimed=retimed, duplicate=duplicate, time_line=OnTimeLine(PLAY, _track, check=_check, read=_read)),)
