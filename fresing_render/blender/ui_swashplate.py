"""Swashplate: the three pages of the Set-up window, and 4 Motion > Swashplates (task 0857g). Same layout rules as ui.py. The
buttons: ops_swashplate.py; the work: swashplate.py."""

from __future__ import annotations

import textwrap

import bpy

from ..core import swashplate as S
from ..core.words import plural
from . import swashplate as SW, ui, units_fields
from .ui import BIG, _has_project, _Panel, big, gap, header_status, list_rows, steps, where, wrap

ICON = "FORCE_VORTEX"
KIND = "SWASHPLATE"
SEP = ";"
LABELS = {"height": "All blades", "tilt_y": "Tilt back / forward", "tilt_x": "Tilt left / right", "rotor": "Rotor"}
PARTS = {"house": ("Housing", "stands still under the rings, with the lower balls of the cylinders in it"),
         "mast": ("Mast", "the shaft that turns the rotor"),
         "tilt": ("Tilting ring", "the lower ring: it tilts and does not turn"),
         "turn": ("Turning ring", "the upper ring: it turns with the rotor"),
         "blade": ("One blade", "any of them, or the grip that holds it")}
WORDS = {"BALL": "Ball", "LEG": "Cylinder", "LINK": "Blade", "SCISSOR": "Scissor link", "HOLD": "Lower scissor link", "PIN": "Pin"}
TIPS = {"BALL": "the rings tilt on it", "SCISSOR": "takes the turning ring along", "HOLD": "keeps the tilting ring from turning",
        "PIN": "keeps the tilting ring from turning"}
_KEPT: dict = {}            # what a page needs of the model, per state of the project (a page draws at every mouse move)


def _kept(scene, item, what: str, make):
    key = (item.uid, what)
    state = (hash(item.data), hash(item.made), len(scene.fresing.joints), len(scene.fresing.cylinders), len(bpy.data.objects))
    hit = _KEPT.get(key)
    if hit is None or hit[0] != state:
        if len(_KEPT) > 60:
            _KEPT.clear()
        hit = _KEPT[key] = (state, make())
    return hit[1]


def _five(layout, context):
    item = SW.active(context.scene)
    if not SW.picked(item):
        wrap(layout, context, SW.GONE if item is not None and SW.is_made(item) else "Click the five parts of step 1 first", icon="INFO")
        return None
    return item


# ---------------------------------------------------------------------------------------------------------------------
# the pages
# ---------------------------------------------------------------------------------------------------------------------

def _parts_done(context) -> str:
    return "Five parts" if SW.picked(SW.active(context.scene)) else ""


def _parts(layout, context):
    item = SW.active(context.scene)
    have = {k: getattr(item, k) if item is not None else None for k in SW.PICKS}
    todo = next((k for k in SW.PICKS if have[k] is None), "")
    made = item is not None and SW.is_made(item)
    wrap(layout, context, f"Click this part in the main window, then press the blue button: {PARTS[todo][0].lower()} – {PARTS[todo][1]}."
         if todo else "All five are known. Another part for a line: click it, then press the arrow of that line.", icon="INFO")
    col = layout.column()
    col.enabled = bool(todo) and not made
    big(col, "fresing.swash_pick", f"Use clicked: {PARTS[todo or 'blade'][0].lower()}", "RESTRICT_SELECT_OFF").what = todo or "blade"
    gap(layout)
    col = layout.column(align=True)
    for k in SW.PICKS:
        row = col.row(align=True)
        split = row.split(factor=0.52, align=True)
        split.label(text=PARTS[k][0], icon="CHECKMARK" if have[k] is not None else "RIGHTARROW" if k == todo else "DOT")
        split.label(text=SW._label(have[k]) if have[k] is not None else "–", translate=False)
        sub = row.row(align=True)
        sub.enabled = not made
        sub.operator("fresing.swash_pick", text="", icon="RESTRICT_SELECT_OFF").what = k
    if item is not None:
        gap(layout)
        layout.prop(item, "name", text="Name")
        layout.label(text="The helicopter's front looks along")
        layout.row(align=True).prop(item, "front", expand=True)
    if made:
        ui.hint(layout, context, f"'{item.name}' is set up. Other parts: remove its set-up first.")


def _found_done(context) -> str:
    item = SW.active(context.scene)
    if not SW.picked(item):
        return ""
    n = len(SW.used(SW.draft(item), "LINK"))
    return plural(n, "blade") if not S.count_problem(n) else ""


def _found(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    item = _five(layout, context)
    if item is None:
        return
    d = SW.draft(item)
    wrap(layout, context, "What hangs on the five parts. A line without a tick was not certain: read why, and tick it if it belongs "
                          "to it. The arrow shows it in the model.", icon="INFO")
    col = layout.column(align=True)
    n = 0
    for i, r in enumerate(d["rows"]):
        n += r["k"] == "LINK"
        row = col.row(align=True)
        sub = row.row(align=True)
        sub.enabled = not r["bad"]
        op = sub.operator("fresing.swash_use", text="", icon="CHECKBOX_HLT" if r["use"] else "CHECKBOX_DEHLT", emboss=False)
        op.index, op.on = i, not r["use"]
        split = row.split(factor=0.36, align=True)
        split.label(text=f"Blade {n}" if r["k"] == "LINK" else WORDS[r["k"]])
        split.label(text=r["name"], translate=False)
        row.operator("fresing.swash_show", text="", icon="RESTRICT_SELECT_OFF").parts = SEP.join([*r["parts"], *r.get("blade", ())])
        if r["why"]:
            wrap(col, context, r["why"], icon="QUESTION")
    big(layout, "fresing.swash_add", "Add clicked", "ADD")
    layout.operator("fresing.swash_find", icon="VIEWZOOM")
    if _found_done(context):
        done_line(layout, context, _found_done(context))
    else:
        wrap(layout, context, S.count_problem(len(SW.used(d, "LINK"))), icon="INFO")
    gap(layout)
    layout.label(text="Moves along")
    col = layout.column(align=True)
    names = _kept(scene, item, "names", lambda: {u: SW._label(o) for us in [*d["move"].values(), *d["also"].values()] for u in us
                                                 for o in SW._objs(scene, [u])})
    for body, word in (("mast", "Mast"), ("tilt", "Tilting ring"), ("turn", "Turning ring"), ("blade", "Blade 1")):
        row = col.row(align=True)
        split = row.split(factor=0.42, align=True)
        split.label(text=word)
        us = d["move"].get(body, d["also"].get(body, []))
        split.label(text=names.get(us[0], "") + (f" + {len(us) - 1}" if len(us) > 1 else "") if us else "", translate=False)
        row.operator("fresing.swash_also", text="", icon="ADD").body = body
        for u in d["also"].get(body, ()):
            row = col.row(align=True)
            row.label(text=names.get(u, ""), icon="BLANK1", translate=False)
            row.operator("fresing.swash_not_also", text="", icon="X").uid = u


def _try_done(context) -> str:
    item = SW.active(context.scene)
    return f"{item.name} is set up" if item is not None and SW.is_made(item) and not SW.is_stale(item) else ""


def draw_sliders(layout, context, item) -> None:
    """The four sliders: always the same rows; what a link or cylinder says stands on two fixed lines under them."""
    scene = context.scene
    text, bad = SW.state_words(scene, item)
    why = SW.problem(scene, item)
    col = layout.column(align=True)
    col.enabled = not why
    for k in ("height", "tilt_y", "tilt_x", "rotor"):
        units_fields.prop(col, item, k, LABELS[k])
    alert = bad and SW.is_made(item)
    rows = layout.column(align=True)                        # always three rows: what stands below never moves
    two = rows.column(align=True)
    two.alert = alert
    lines = (textwrap.wrap(text, ui._chars_per_line(context, 22)) + [""] * 2)[:2]
    for i, t in enumerate(lines):
        two.label(text=t, icon="BLANK1" if i else "ERROR" if alert else "INFO", translate=False)
    rows.label(text=SW.blade_words(scene, item), icon="BLANK1", translate=False)
    row = layout.row()
    row.enabled = not why
    row.operator("fresing.swash_start", icon="LOOP_BACK")


def _try(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    item = _five(layout, context)
    if item is None:
        return
    notes = _kept(scene, item, "notes", lambda: SW.notes(scene, item))
    bad = [t for t, stops in notes if stops]
    for t, stops in notes:
        wrap(layout, context, t, icon="ERROR" if stops else "INFO", alert=stops)
    if not bad:
        done_line(layout, context, "Everything fits")
    col = layout.column()
    col.enabled = not bad
    big(col, "fresing.swash_make", "Set it up again" if SW.is_made(item) else "Set it up", ICON)
    if SW.is_made(item):
        gap(layout)
        draw_sliders(layout.box(), context, item)
        _guess(layout, context, item)


def _guess(layout, context, item) -> None:
    rough = [c.name for c in SW.rods_of(context.scene, item) if not c.one_part and not c.measured]
    if rough:
        ui.hint(layout, context, f"The stroke of {', '.join(repr(n) for n in rough)} could not be read from its shapes: it is a "
                                 f"guess. Type the real one in {where('FRESING_PT_cylinders')}.")


SETUPS = {KIND: ("Swashplate", [("The five parts", _parts), ("What was found", _found), ("Check and try", _try)])}
CHECKS = {KIND: [_parts_done, _found_done, _try_done]}
KIND_ICONS = {KIND: ICON}


# ---------------------------------------------------------------------------------------------------------------------
# 4 Motion > Swashplates
# ---------------------------------------------------------------------------------------------------------------------

class FRESING_UL_swashplates(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon=ICON)
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        if not SW.is_made(item):
            sub.label(text="not set up")
        elif SW.problem(context.scene, item):
            sub.alert = True
            sub.label(text="check", icon="ERROR")
        else:
            sub.label(text="", icon="CHECKMARK")


class FRESING_PT_swashplates(_Panel, bpy.types.Panel):
    bl_label = "Swashplates"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon=ICON)

    def draw_header_preset(self, context):
        its = SW.swashplates(context.scene)
        bad = sum(1 for i in its if SW.is_made(i) and SW.problem(context.scene, i))
        header_status(self.layout, f"{bad} of {len(its)}" if bad else str(len(its)) if len(its) else "none", alert=bool(bad),
                      limit=11)

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        steps(layout, context, ["Press 'Swashplate…' and click five parts of the helicopter's rotor: housing, mast, both rings, one blade",
                                "Its links, cylinders and other blades are found. A line without a tick was not certain: look at it",
                                "Press Set it up and move the four sliders. In an animation use its joints in steps, poses or a "
                                "Run motor step for the rotor"],
              key="fr_how_swashplates", used=bool(len(s.swashplates)))
        gap(layout)
        if not len(s.swashplates):
            big(layout, "fresing.swash_setup", "Swashplate…", ICON, BIG).new = True
            return
        row = layout.row()
        row.template_list("FRESING_UL_swashplates", "", s, "swashplates", s, "swashplates_index",
                          rows=list_rows(len(s.swashplates), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.swash_setup", text="", icon="ADD").new = True
        col.operator("fresing.swash_remove", text="", icon="REMOVE")
        col.operator("fresing.swash_show", text="", icon="RESTRICT_SELECT_OFF")
        item = SW.active(context.scene)
        big(layout, "fresing.swash_setup", "Change its set-up…" if item is not None else "Swashplate…", ICON)
        if item is None:
            return
        gap(layout)
        draw_sliders(layout, context, item)
        _guess(layout, context, item)


CLASSES = (FRESING_UL_swashplates, FRESING_PT_swashplates)
