"""Bed (number 20, task 0889c): the bed of a modular transporter goes up, down or leans, and takes or leaves its load. ``blender/transporter.py`` works
out the arms, the wheels and the load once every step has said its part."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    what = {"TAKE": "lifts the load", "LEAVE": "sets the load down"}.get(b.bed_load, f"to {b.bed_height:.2f} m")
    return f"Bed: {b.bed_of} {what}" if b.bed_of else "Bed up or down"


def bake(k, b, f0, f1) -> None:
    from .. import transporter
    transporter.bed_step(k, b, f0, f1)


def cleared(scene) -> None:
    from .. import transporter
    transporter.stand_all(scene)


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_transporter import draw_step
    draw_step(context, box, col, scene, b)


def add(context, a, b) -> None:
    from .. import transporter
    it = transporter.active(context.scene)
    if it is not None:
        b.bed_of, b.bed_height = it.name, it.height
    b.easing = "SMOOTH"


def _check(scene, b) -> str:
    from .. import transporter
    return "" if transporter.top_of(scene, transporter.get(scene, b.bed_of)) is not None else "pick a transporter first"


def _track(_scene, b) -> tuple:
    return ("bed", b.bed_of) if b.bed_of else ()


def _name(b) -> str:
    return {"TAKE": "Lifted", "LEAVE": "Set down"}.get(b.bed_load, f"Bed {b.bed_height:.2f} m")


KINDS = (Kind("BED", 20, "Bed up or down", "Moves the bed of a modular transporter up or down or leans it, and lifts its load off its stands or sets it "
              "down (4 Motion > Heavy transporters)", "TRIA_UP_BAR", motion=True, new_duration=12.0, label_of=label, bake=bake, draw=draw, add=add, cleared=cleared,
              time_line=OnTimeLine(STATE, _track, fills=False, check=_check, name_of=_name)),)
