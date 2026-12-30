"""The Exploded views window's page (task 0480c): the list of views, Explode, Shown, the clicked piece's row.

Drawn by ``fresing.xv_window``'s ``draw`` inside a function window (0282's ``form_window``). The order follows the
panel rules of ``ui.py``: steps top to bottom, choices above their button, the clicked piece's details under the list.
The rows that come and go (the merged line, the gone rows) sit at the bottom of their box (the panel stays still).
"""

from __future__ import annotations

import bpy

from . import units_fields as UF
from ..core import xviews as X
from ..core.words import plural
from . import build, ui, xviews
from ..core import units_text as ut


class FRESING_UL_xviews(bpy.types.UIList):
    """The project's exploded views: click one to show it and edit it, double-click to rename"""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon="FULLSCREEN_EXIT")
        moved, kept = X.counts(item.parts)
        sub = row.row()
        sub.alignment = "RIGHT"
        sub.label(text=f"{moved} moved" if moved else (f"{kept} kept" if kept else ""))


def levels(scene, uid: str, mdl) -> list:
    """[the top-level piece … the clicked part]: the levels one click can mean (below the model's own top)."""
    ob = mdl.by_uid.get(uid)
    out = []
    while ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS and not ob.get(build.PROP_ROOT):
        out.append(ob)
        ob = build.logical_parent(ob)
    out.reverse()
    top = mdl.whole(scene)
    if top in out:
        out = out[out.index(top) + 1:] or out
    return out


def draw_page(layout, context) -> None:
    scene = context.scene
    s = scene.fresing
    st = context.window_manager.fresing_xv
    if xviews.locked(scene):                   # task 0480g: the Client view's lock – nothing here changes the project
        layout.label(text="Client view: read only – Lead motions on the top bar plays the views", icon="LOCKED")
        layout = layout.column()
        layout.enabled = False
    # 1 · the views
    row = layout.row()
    row.template_list("FRESING_UL_xviews", "", s, "exploded_views", s, "exploded_views_index", rows=3)
    col = row.column(align=True)
    col.operator("fresing.xv_new", text="", icon="ADD")
    col.operator("fresing.xv_duplicate", text="", icon="DUPLICATE")
    col.operator("fresing.xv_remove", text="", icon="REMOVE")
    col.separator()
    col.menu("FRESING_MT_xv_from_pose", text="", icon="ARMATURE_DATA")     # task 0551b: New from a saved pose
    v = xviews.active_view(scene)
    if v is None:
        ui.hint(layout, context, "Explode makes an exploded view of the whole model in one click. Then click any part "
                                 "or sub-assembly in the 3D view to move it. Or start from a saved pose that moved "
                                 "parts apart: From pose.")
        row = ui.big_row(layout, ui.BIG)
        row.operator("fresing.xv_explode", text="Explode", icon="FULLSCREEN_EXIT", depress=True)
        row.menu("FRESING_MT_xv_from_pose", text="From pose", icon="ARMATURE_DATA")
        return
    mdl = xviews.model(scene)
    ui.gap(layout)
    # 2 · what it explodes, how, Explode
    box = layout.box()
    tgt = mdl.target(scene, v)
    row = box.row(align=True)
    row.label(text=f"Explodes: {xviews.name_of(tgt) if tgt is not None else 'a sub-assembly that is gone'}"
              if v.target else "Explodes: the whole model", icon="OUTLINER_OB_GROUP_INSTANCE")
    sub = row.row(align=True)
    sub.alignment = "RIGHT"
    sub.operator("fresing.xv_use_clicked", text="Use clicked", icon="EYEDROPPER")
    if v.target:
        sub.operator("fresing.xv_whole", text="", icon="WORLD")
    col = box.column()
    col.use_property_split = True
    col.use_property_decorate = False
    col.prop(v, "kind", text="Kind")
    col.prop(v, "spread", text="Spread", slider=True)
    ui.primary(box, "fresing.xv_explode", "Explode", "FULLSCREEN_EXIT")
    if v.kind == "REALISTIC":                                   # task 0480i: one line, always drawn (panel stays still)
        from . import freeways
        row = box.row(align=True)
        if freeways.running():
            row.progress(factor=freeways.progress(), text=freeways.summary(scene, v))
            row.operator("fresing.xv_realistic_cancel", text="", icon="CANCEL")
        else:
            row.label(text=freeways.summary(scene, v), icon="SORT_ASC")
        text, icon = freeways.touch_line(scene, v)               # task 1000a: these two are always drawn too
        box.label(text=text, icon=icon)
        box.operator("fresing.xv_start", text=freeways.start_text(scene, v), icon="TRIA_DOWN_BAR")
    layout.prop(st, "shown", text="Shown", slider=True)
    row = layout.row(align=True)                                # task 0480h: trail lines (always drawn: panel stays still)
    row.prop(v, "trail", text="Trail lines", toggle=True, icon="IPO_LINEAR")
    sub = row.row(align=True)
    sub.enabled = bool(v.trail)
    sub.prop(v, "trail_dashed", text="Dashed", toggle=True)
    sub.prop(v, "trail_width", text="Width")
    sub.prop(v, "trail_colour", text="")
    row = layout.row(align=True)                                # task 0480j: always drawn (panel stays still)
    row.prop(v, "unscrew", text="Unscrew fasteners", toggle=True, icon="FILE_REFRESH")
    sub = row.row(align=True)
    sub.alignment = "RIGHT"
    sub.label(text=xviews.unscrew_words(scene, v))
    moved, kept = X.counts(v.parts)
    ui.hint(layout, context, f"{plural(moved, 'piece')} moved by you · {kept} kept in place")
    ui.gap(layout)
    # 3 · the clicked piece
    box = layout.box()
    cur = mdl.by_uid.get(st.current) if st.current else None
    if cur is None:
        box.label(text="Click a part or sub-assembly in the 3D view", icon="RESTRICT_SELECT_OFF")
        ui.hint(box, context, "One click picks what the app's click picks (2 Structure's setting); the Level row then "
                              "goes down to the part and back up.")
    else:
        lv = levels(scene, st.clicked or st.current, mdl)
        if len(lv) > 1:
            row = box.row(align=True)
            row.label(text="Level")
            for o in lv:
                uid = xviews.uid_of(o)
                op = row.operator("fresing.xv_level", text=xviews.name_of(o)[:16], depress=(uid == st.current))
                op.uid = uid
        off = xviews.current_offset(scene)
        dist = off.length * xviews.drawn_share(scene, st.current) if off is not None else 0.0      # as drawn (#7)
        box.label(text=f"{xviews.name_of(cur)}: {ut.mm(dist)}, {xviews.why_of(scene, st.current)}",
                  icon="OBJECT_DATA")
        way_text, way = xviews.way_of(cur)
        if v.kind == "REALISTIC":                               # task 0480i: its way out and its part of the slider
            _realistic_rows(box, context, scene, v, st)
        else:
            ui.hint(box, context, f"Moves along {way_text} (the yellow line)" if way is not None
                    else "Moves along the way Explode moved it; X / Y / Z pick another axis")
        from . import ops_xviews
        if ops_xviews.dragging():                 # task 0600: while a drag runs, its keys on the button's row
            ui.big_row(box, ui.MEDIUM).label(text=ops_xviews.LINE, icon="VIEW_PAN")
        else:
            ui.big(box, "fresing.xv_drag", "Drag in the view", "VIEW_PAN")
        row = box.row(align=True)
        UF.prop(row, st, "x_mm", text="X")
        UF.prop(row, st, "y_mm", text="Y")
        UF.prop(row, st, "z_mm", text="Z")
        row = box.row(align=True)
        row.operator("fresing.xv_reset_part", text="Reset this part", icon="LOOP_BACK")
        r = xviews.row_of(v, st.current)
        row.operator("fresing.xv_keep", text="Keep in place", icon="PINNED", depress=bool(r is not None and r.keep))
        if xviews.is_merged(cur):                                  # M1 (owner's pick): a sub-assembly made one object
            ui.gap(box)
            n = int(cur.get("fr_merged", 0) or 0)
            box.label(text=f"{xviews.name_of(cur)} is one object ({plural(n, 'part')} merged at import)",
                      icon="INFO")
            ui.hint(box, context, "It moves as a whole: its parts cannot come apart. To take it apart, import the model "
                                  "again with a deeper level, or one object per sub-assembly off.")
            box.operator("fresing.xv_import_settings", text="Import settings…", icon="IMPORT")
    gone = xviews.gone(scene, v)
    if gone:
        ui.gap(layout)
        ui.hint(layout, context, f"{plural(len(gone), 'row')} of parts the model no longer has: they wait and move "
                                 "nothing.")
        layout.operator("fresing.xv_remove_gone", text="Remove rows of parts that are gone", icon="TRASH")


def _realistic_rows(box, context, scene, v, st) -> None:
    """The clicked piece in a realistic take-apart: its way out (or why it stays), its part of the slider, Leaves
    together with…"""
    from . import freeways
    got = freeways.answer_of(scene, v, st.current)
    if got is None:
        text = ("Working out the ways out …" if freeways.running() else
                "A sub-assembly: its parts leave one by one (Leaves together with… > As one keeps it whole)"
                if freeways.ready(scene, v) else "Press Explode to work out its way out")
    else:
        text = freeways.words(*got)
    ui.hint(box, context, text)
    row = box.row(align=True)
    row.prop(st, "win_from", text="From")
    row.prop(st, "win_to", text="To")
    box.operator("fresing.xv_together", text=freeways.together_text(scene, v, st.current), icon="LINKED")


CLASSES = (FRESING_UL_xviews,)
