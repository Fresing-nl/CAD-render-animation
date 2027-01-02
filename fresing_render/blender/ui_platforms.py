"""Platform on cylinders: the four pages of the Set-up window, and 4 Motion > Platforms on cylinders (task 0857e). Same
layout rules as ui.py. The buttons: ops_platforms.py; the work: platforms.py."""

from __future__ import annotations

import textwrap

import bpy

from ..core import platform as P
from ..core.words import plural
from . import build, platforms as PL, ui, units_fields
from .ui import BIG, _has_project, _Panel, big, gap, header_status, list_rows, steps, where, wrap

ICON = "CON_FOLLOWTRACK"
KIND = "PLATFORM"
SEP = ";"
LABELS = {"height": "Height", "shift_x": "Shift forward", "shift_y": "Shift sideways", "tilt_x": "Tilt sideways",
          "tilt_y": "Tilt forward", "turn": "Turn"}
_KEPT: dict = {}            # what a page needs of the model, per state of the project (a page draws at every mouse move)


def _kept(scene, item, what: str, make):
    key = (item.uid, what)
    state = (hash(item.data), hash(item.made), len(scene.fresing.joints), len(scene.fresing.cylinders), len(bpy.data.objects),
             item.base.name if item.base is not None else "", item.plat.name if item.plat is not None else "")
    hit = _KEPT.get(key)
    if hit is None or hit[0] != state:
        if len(_KEPT) > 60:
            _KEPT.clear()
        hit = _KEPT[key] = (state, make())
    return hit[1]


def _label(ob) -> str:
    return str(ob.get(build.PROP_NAME, ob.name)) if ob is not None else ""


def _both(layout, context):
    item = PL.active(context.scene)
    if item is None or item.base is None or item.plat is None:
        wrap(layout, context, PL.GONE if item is not None and (item.data or item.made) else
             "Click the base (step 1) and the platform (step 2) first", icon="INFO")
        return None
    return item


# ---------------------------------------------------------------------------------------------------------------------
# the pages
# ---------------------------------------------------------------------------------------------------------------------

def _base_done(context) -> str:
    item = PL.active(context.scene)
    return _label(item.base) if item is not None else ""


def _pick_row(layout, context, item, what: str) -> None:
    col = layout.column()
    col.enabled = item is None or not PL.is_made(item)
    big(col, "fresing.platform_pick", "Use clicked", "RESTRICT_SELECT_OFF").what = what


def _base(layout, context):
    from .ui_setup import done_line
    item = PL.active(context.scene)
    wrap(layout, context, "Click the part the cylinders stand on in the main window – the ring or plate with their lower "
                          "sockets –, then press Use clicked.", icon="INFO")
    _pick_row(layout, context, item, "base")
    if _base_done(context):
        done_line(layout, context, _base_done(context))
    if item is not None and PL.is_made(item):
        ui.hint(layout, context, f"'{item.name}' is set up. Another base: remove its set-up first.")


def _plat_done(context) -> str:
    item = PL.active(context.scene)
    return _label(item.plat) if item is not None else ""


def _plat(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    item = PL.active(scene)
    wrap(layout, context, "Click the part the cylinders carry, then press Use clicked. The cylinders between the two are looked "
                          "for at once.", icon="INFO")
    _pick_row(layout, context, item, "plat")
    if item is None or item.plat is None:
        return
    done_line(layout, context, _plat_done(context))
    layout.prop(item, "name", text="Name")
    if item.base is None:
        return
    gap(layout)
    layout.label(text="Rides on it")
    d = PL.draft(item)
    objs = _kept(scene, item, "rides", lambda: [(u, _label(o), sum(1 for p in PL.ball_pick.parts_of([o])))
                                                for u in d["move"] + d["also"] for o in PL._objs(scene, [u])])
    col = layout.column(align=True)
    for u, name, n in objs:
        row = col.row(align=True)
        row.label(text=f"{name} ({plural(n, 'part')})" if n != 1 else name, icon="OUTLINER_OB_MESH", translate=False)
        row.operator("fresing.platform_show", text="", icon="RESTRICT_SELECT_OFF").parts = u
        if u in d["also"]:
            row.operator("fresing.platform_not_also", text="", icon="X").uid = u
    layout.operator("fresing.platform_also", icon="ADD")
    gap(layout)
    layout.label(text="Its front looks along")
    layout.row(align=True).prop(item, "front", expand=True)


def _legs_done(context) -> str:
    item = PL.active(context.scene)
    if item is None or item.base is None or item.plat is None:
        return ""
    n = sum(1 for g in PL.draft(item)["legs"] if g["use"])
    return plural(n, "cylinder") if not P.count_problem(n) else ""


def _legs(layout, context):
    from .ui_setup import done_line
    item = _both(layout, context)
    if item is None:
        return
    d = PL.draft(item)
    wrap(layout, context, "Cylinders with a ball at both ends, one in the base and one in the platform: three or six. One without "
                          "a tick was not certain: read why, and tick it if it carries the platform.", icon="INFO")
    col = layout.column(align=True)
    for i, g in enumerate(d["legs"]):
        row = col.row(align=True)
        op = row.operator("fresing.platform_use", text="", icon="CHECKBOX_HLT" if g["use"] else "CHECKBOX_DEHLT", emboss=False)
        op.index, op.on = i, not g["use"]
        row.label(text=g["name"], translate=False)
        row.operator("fresing.platform_show", text="", icon="RESTRICT_SELECT_OFF").parts = SEP.join(g["b"] + g["r"] + g["s"])
        if g["why"]:
            wrap(col, context, g["why"], icon="QUESTION")
    if not d["legs"]:
        ui.hint(layout, context, "No cylinder was found between the two.")
    big(layout, "fresing.platform_leg", "Add clicked", "ADD")
    layout.operator("fresing.platform_find", icon="VIEWZOOM")
    if _legs_done(context):
        done_line(layout, context, _legs_done(context))
    else:
        wrap(layout, context, P.count_problem(sum(1 for g in d["legs"] if g["use"])), icon="INFO")


def _try_done(context) -> str:
    item = PL.active(context.scene)
    return f"{item.name} is set up" if item is not None and PL.is_made(item) and not PL.is_stale(item) else ""


def draw_sliders(layout, context, item) -> None:
    """Where the platform is: always the same rows; what the cylinders say stands on one line under them."""
    scene = context.scene
    text, bad = PL.state_words(scene, item)
    why = PL.problem(scene, item)
    keys = [k for k in P.KEYS if k in PL.joints_of(scene, item)] if PL.is_made(item) else list(P.OF[3])
    col = layout.column(align=True)
    col.enabled = not why
    for k in keys:
        units_fields.prop(col, item, k, LABELS[k])
    alert = bad and PL.is_made(item)
    two = layout.column(align=True)                         # always two rows: what stands below never moves
    two.alert = alert
    lines = (textwrap.wrap(text, ui._chars_per_line(context, 22)) + [""] * 2)[:2]
    for i, t in enumerate(lines):
        two.label(text=t, icon="BLANK1" if i else "ERROR" if alert else "INFO", translate=False)
    row = layout.row()
    row.enabled = not why
    row.operator("fresing.platform_start", icon="LOOP_BACK")


def draw_still(layout, context, item) -> None:
    from . import vessel_motion
    split = layout.split(factor=0.62, align=True)
    split.prop(item, "still")
    sub = split.row(align=True)
    sub.enabled = item.still
    sub.prop(item, "good", text="", slider=True)
    on = vessel_motion.effective(context.scene)
    ui.hint(layout, context, "Its cylinders take up the ship's motion." if on else
            f"The ship does not move now: switch on Vessel motion in {where('FRESING_PT_vessel_motion')}.")


def _try(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    item = _both(layout, context)
    if item is None:
        return
    notes = _kept(scene, item, "notes", lambda: PL.notes(scene, item))
    bad = [t for t, stops in notes if stops]
    for t, stops in notes:
        wrap(layout, context, t, icon="ERROR" if stops else "INFO", alert=stops)
    if not bad:
        done_line(layout, context, "Everything fits")
    col = layout.column()
    col.enabled = not bad
    big(col, "fresing.platform_make", "Set it up again" if PL.is_made(item) else "Set it up", ICON)
    if PL.is_made(item):
        gap(layout)
        box = layout.box()
        draw_sliders(box, context, item)
        gap(box)
        draw_still(box, context, item)
        _guess(layout, context, item)


def _guess(layout, context, item) -> None:
    rough = [c.name for c in PL.cylinders_of(context.scene, item) if not c.measured]
    if rough:
        ui.hint(layout, context, f"The stroke of {', '.join(repr(n) for n in rough)} could not be read from its shapes: it is a "
                                 f"guess. Type the real one in {where('FRESING_PT_cylinders')}.")


SETUPS = {KIND: ("Platform on cylinders", [("The base", _base), ("The platform", _plat), ("Its cylinders", _legs),
                                          ("Check and try", _try)])}
CHECKS = {KIND: [_base_done, _plat_done, _legs_done, _try_done]}
KIND_ICONS = {KIND: ICON}


# ---------------------------------------------------------------------------------------------------------------------
# 4 Motion > Platforms on cylinders
# ---------------------------------------------------------------------------------------------------------------------

class FRESING_UL_platforms(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon=ICON)
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        if not PL.is_made(item):
            sub.label(text="not set up")
        elif PL.problem(context.scene, item) or PL.film_words(item)[0]:
            sub.alert = True
            sub.label(text="check", icon="ERROR")
        else:
            sub.label(text="", icon="CHECKMARK")


class FRESING_PT_platforms(_Panel, bpy.types.Panel):
    bl_label = "Platforms on cylinders"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon=ICON)

    def draw_header_preset(self, context):
        its = PL.platforms(context.scene)
        bad = sum(1 for i in its if PL.is_made(i) and (PL.problem(context.scene, i) or PL.film_words(i)[0]))
        header_status(self.layout, f"{bad} of {len(its)}" if bad else str(len(its)) if len(its) else "none", alert=bool(bad),
                      limit=11)

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        steps(layout, context, ["Press 'Platform on cylinders…', click the base, then the platform: the three or six cylinders "
                                "between them are found",
                                "Move the sliders: the cylinders follow, and a slider stops where the first one is at the end of "
                                "its stroke",
                                "On a ship: tick Keep still at sea. Build & play then says whether every cylinder reaches through "
                                "the whole film"],
              key="fr_how_platforms", used=bool(len(s.platforms)))
        gap(layout)
        if not len(s.platforms):
            big(layout, "fresing.platform_setup", "Platform on cylinders…", ICON, BIG).new = True
            return
        row = layout.row()
        row.template_list("FRESING_UL_platforms", "", s, "platforms", s, "platforms_index",
                          rows=list_rows(len(s.platforms), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.platform_setup", text="", icon="ADD").new = True
        col.operator("fresing.platform_remove", text="", icon="REMOVE")
        col.operator("fresing.platform_show", text="", icon="RESTRICT_SELECT_OFF")
        item = PL.active(context.scene)
        big(layout, "fresing.platform_setup", "Change its set-up…" if item is not None else "Platform on cylinders…", ICON)
        if item is None:
            return
        gap(layout)
        draw_sliders(layout, context, item)
        gap(layout)
        draw_still(layout, context, item)
        _guess(layout, context, item)
        gap(layout)
        layout.label(text="In the built film")
        lines, good = PL.film_words(item)
        for t in lines:
            wrap(layout, context, t, icon="ERROR", alert=True)
        if not lines:
            ui.hint(layout, context, good or "After Build & play this says whether every cylinder reaches.")


CLASSES = (FRESING_UL_platforms, FRESING_PT_platforms)
