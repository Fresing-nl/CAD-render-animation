"""Truck crane (number 22, task 0897b): the loader crane of a truck sets itself up, lifts one thing to another place, or folds. Its length comes from the way
the hook goes (``blender/loader_crane.py``); Build writes every piece's place at every frame."""

from __future__ import annotations

from . import PLAY, Kind, OnTimeLine


def label(b) -> str:
    from .. import loader_crane
    return loader_crane.label(b)


def prepare(scene, anim, b, warnings) -> None:
    from .. import loader_crane
    loader_crane.prepare(scene, anim, b, warnings)


def bake(k, b, f0, f1) -> None:
    from .. import loader_crane
    loader_crane.bake(k, b, f0, f1)


def cleared(scene) -> None:
    from .. import loader_crane
    loader_crane.cleared(scene)


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_loader_crane import draw_step
    draw_step(context, box, col, scene, a, b)


def add(context, a, b) -> None:
    from .. import loader_crane
    root = loader_crane.truck_of(context.active_object)
    if root is None:
        root = next((r for r in loader_crane.trucks(context.scene) if loader_crane.is_ready(r)), None)
    if root is not None:
        b.crane_truck = root.name


def _track(scene, b) -> tuple:
    return ("truck crane", b.crane_truck) if b.crane_truck else ()


def _check(scene, b) -> str:
    from .. import loader_crane
    return loader_crane.problem(scene, b)


def _read(scene, b, before) -> None:
    from .. import loader_crane
    loader_crane.read(scene, b, before)


TIME_LINE = OnTimeLine(PLAY, _track, check=_check, read=_read)

KINDS = (Kind("TRUCK_CRANE", 22, "Truck crane", "The loader crane of a truck sets itself up, lifts one thing to another place, or folds for the road. "
              "The way the hook goes gives the step its length", "MOD_SIMPLEDEFORM", motion=True, length="PROGRAM", label_of=label, prepare=prepare,
              bake=bake, draw=draw, add=add, cleared=cleared, time_line=TIME_LINE),)
