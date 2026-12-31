"""The bridges, tunnels, walls … of the Outdoor tab's **Railway tracks** step (task 0904g), drawn by ``ui_maker_rails``: what the next one is – a picture, a name, one plain
sentence – with its button, and the picked one's settings. The rows are always the same ones, greyed where a kind has no such setting: the page stays still."""

from __future__ import annotations

import os
import textwrap

import bpy

from ..core import rail_work_kinds as WK
from . import ops_maker_rails as OR
from . import ops_maker_water as OW
from . import ops_rail_works as OP
from . import rails
from . import units_fields as UF

FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "rail_works")
_PICTURES: dict = {"coll": None}


def picture_file(kind: str) -> str:
    return os.path.join(FOLDER, kind + ".jpg")


def picture(kind: str) -> int:
    """The icon id of a kind's picture (0 in a background run, or when it cannot be read)."""
    if bpy.app.background:
        return 0
    try:
        from bpy.utils import previews
        if _PICTURES["coll"] is None:
            _PICTURES["coll"] = previews.new()
        coll = _PICTURES["coll"]
        return (coll.get(kind) or coll.load(kind, picture_file(kind), "IMAGE")).icon_id
    except Exception:  # noqa: BLE001 – the name is beside it
        return 0


def unregister() -> None:
    if _PICTURES["coll"] is not None:
        from bpy.utils import previews
        previews.remove(_PICTURES["coll"])
        _PICTURES["coll"] = None


def _words(c, words: str, rows: int) -> None:
    for line in (textwrap.wrap(words, 38) + [""] * rows)[:rows]:        # (always as many rows: the page stays still)
        r = c.row()
        r.active = False
        r.label(text=line)


def draw_new(col, scene, mk) -> None:
    from .ui_maker_rails import PICTURE
    box = col.box().column()
    box.label(text="Bridges, tunnels, walls and more")
    row = box.row()
    if picture(OP.FORM["kind"]):
        row.template_icon_view(mk, "rail_work_new", show_labels=True, scale=PICTURE, scale_popup=5.0)
    c = row.column(align=True)
    c.prop(mk, "rail_work_new", text="")
    _words(c, WK.KINDS[OP.FORM["kind"]].words if OP.FORM["kind"] in WK.KINDS else OP.FIT_WORDS, 4)
    row = box.row()
    row.scale_y = 1.2
    on = OW.running() and isinstance(OR.tool(), OP.FRESING_OT_rail_work_put)
    row.operator("fresing.rail_work_put", icon="RESTRICT_SELECT_OFF", depress=on)


def draw_work(col, scene, mk, k) -> None:
    """The picked one: its kind (a bridge can become another), its place, side, look, distance, what the track lies on."""
    from .ui_maker_rails import PICTURE
    kind = WK.KINDS[k.kind]
    row = col.row()
    if picture(k.kind):
        row.template_icon_view(mk, "rail_work_kind", show_labels=True, scale=PICTURE, scale_popup=5.0)
    c = row.column(align=True)
    if kind.group == "bridge":
        c.prop(mk, "rail_work_kind", text="")
    else:
        c.label(text=kind.name)
    _words(c, kind.words, 4)
    c = col.column(align=True)
    c.label(text=f"On {OR.name(rails.net(scene), k.on)}, metres along it")
    row = c.row(align=True)
    UF.prop(row, mk, "rail_work_from")
    UF.prop(row, mk, "rail_work_to")
    col.prop(mk, "rail_work_look")
    row = col.row(align=True)
    if kind.sides:
        row.prop(mk, "rail_work_side", expand=True)
    elif kind.decks:
        row.prop(mk, "rail_work_deck", expand=True)
    else:
        row.active = False
        row.label(text="On both sides")
    row = col.row(align=True)
    if kind.span:
        UF.prop(row, mk, "rail_work_span", text=kind.span_words)
    else:
        row.active = False
        row.label(text="")
    split = col.split(factor=0.5, align=True)
    if kind.id == "tunnel":
        split.prop(mk, "rail_work_mouth", text="")
        split.prop(mk, "rail_work_mouth2", text="")
    else:
        split.active = False
        split.label(text="")
    own = kind.group in ("bridge", "tunnel")
    c = col.column()
    c.enabled = own
    c.row(align=True).prop(mk, "rail_work_stuff", expand=True)
    split = c.split(factor=0.5)
    split.prop(mk, "rail_work_care", text="")
    split.prop(mk, "rail_work_paint")
