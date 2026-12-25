"""Spray water: a nozzle opens, shuts or swings (task 0898c; number 22). Its film is worked out by ``jets.bake``."""

from __future__ import annotations

from . import MARK, STATE, Kind, OnTimeLine

WORDS = {"ON": "Turn on", "OFF": "Turn off", "SWING": "Swing"}


def _row(b):
    from .. import jets
    scene = b.id_data
    return jets.get(scene, b.jet) if getattr(scene, "fresing", None) is not None else None


def label(b) -> str:
    it = _row(b)
    return f"{WORDS.get(b.jet_do, 'Spray')} {it.name if it is not None else 'a nozzle?'}"


def instant(b) -> bool:
    return b.jet_do != "SWING"


def after(scene, anim, blocks, warnings) -> None:
    from .. import jets
    jets.bake(scene, anim, blocks, warnings)


def cleared(scene) -> None:
    from .. import jets
    jets.after_clear(scene)


def draw(context, box, col, scene, a, b) -> None:
    from .. import jets
    from ..ui import split_props, where, wrap
    if not len(jets.items(scene)):
        wrap(box, context, f"No nozzle yet: select a part and press Sprays water ({where('jets')}).", icon="INFO", inset=12)
        return
    it = _row(b)
    row = box.row(align=True)
    row.label(text=it.name if it is not None else "Nothing picked", icon="MOD_FLUIDSIM")
    row.operator_menu_enum("fresing.jet_step_nozzle", "nozzle", text="Pick a nozzle")
    box.row(align=True).prop(b, "jet_do", expand=True)
    if b.jet_do == "SWING":
        col = split_props(box)
        col.prop(b, "jet_turn")
        col.prop(b, "jet_rise")
        box.operator("fresing.jet_step_here", icon="EYEDROPPER")


def draw_motion(col, b) -> None:
    if b.jet_do == "SWING":
        col.prop(b, "easing", text="Motion")


def add(context, a, b) -> None:
    """The nozzle picked in the list; the first step about it turns it on, the next one off."""
    from .. import jets
    scene = context.scene
    it = jets.active(scene)
    if it is None:
        return
    b.jet, b.jet_turn, b.jet_rise = it.key, it.turn, it.rise
    mine = [q for q in a.blocks if q.kind == "JET" and q.jet == it.key and q.jet_do != "SWING" and q.start <= b.start
            and q.as_pointer() != b.as_pointer()]
    was = max(mine, key=lambda q: q.start).jet_do == "ON" if mine else it.on
    b.jet_do = "OFF" if was else "ON"


def _role(_scene, b) -> str:
    return STATE if b.jet_do == "SWING" else MARK


def _track(_scene, b) -> tuple:
    if not b.jet:
        return ()
    return ("jet", b.jet, "way" if b.jet_do == "SWING" else "water")


def _check(_scene, b) -> str:
    return "" if _row(b) is not None else "pick a nozzle first"


KINDS = (Kind("JET", 22, "Spray water", "A nozzle opens, shuts or swings to another direction (5 Scene & Render > Sprays water). "
              "The water runs up, flies on where it was sent and dribbles out", "MOD_FLUIDSIM", label_of=label, instant=instant,
              after=after, cleared=cleared, draw=draw, draw_motion=draw_motion, add=add, new_duration=3.0,
              time_line=OnTimeLine(_role, _track, fills=False, check=_check)),)
