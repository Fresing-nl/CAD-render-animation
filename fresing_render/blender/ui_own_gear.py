"""Make lifting gear – the window's page (task 0606): steps 1–5, ONE open at a time (owner's note: it fits a 1080p
screen, the steps fold), and "6 Keep it" always in view. Drawn in the toolbar region of the window's left 3D view (a
region without tabs, as Fresing Settings' page and the Lifting gear window's pages); at a large UI scale the region
scrolls."""
from __future__ import annotations

import os

import bpy

from ..core import lifting_own as LO
from ..core import units_text as UT
from ..core.words import plural
from . import own_gear as OG

TITLES = {"model": ("1", "The model", "IMPORT"), "kind": ("2", "What it is", "TOOL_SETTINGS"),
          "points": ("3", "Where it hangs, where loads hang", "EMPTY_SINGLE_ARROW"),
          "wll": ("4", "WLL and mass", "MOD_PHYSICS"), "name": ("5", "Name and picture", "IMAGE_DATA")}
ROWS = 8                        # a point list longer than this shows ROWS at a time (◀ ▶): the open step stays short
FOOTER_LINES = 2                # at most 2 red and 2 amber lines in "6 Keep it" (the page stays still)


def _wrap(layout, context, text, icon="NONE", alert=False):
    from .ui import wrap
    return wrap(layout, context, text, icon=icon, alert=alert)


def state(step: str) -> str:
    """A step's state for its title row."""
    it = OG.S["item"]
    f = bpy.context.window_manager.own_gear_fields
    if step == "model":
        busy, pct = OG.reading()
        if busy:
            return f"reading … {pct:.0f} %"
        if it is None:
            return "not picked"
        src = {"FILE": os.path.basename(OG.S["file"]), "PROJECT": "selected parts"}.get(OG.S["door"], "opened again")
        return f"{src} · {plural(len(OG.S['parts']), 'part')}"
    if it is None:
        return ""
    if step == "kind":
        return str(LO.KINDS[it.kind][2])
    if step == "points":
        return f"{len(it.ticked('top'))} top · {len(it.ticked('bottom'))} bottom"
    if step == "wll":
        if it.positions:
            n = sum(1 for p in f.positions if p.wll > 0)
            return f"WLL {n} of {len(it.positions)} typed"
        return (f"WLL {UT.t(f.wll)}" if f.wll > 0 else "WLL not typed") + (f" · {UT.t(it.mass, 2)}" if it.mass else "")
    if step == "name":
        return it.name or "no name"
    return ""


def _step_row(layout, step: str, opened: bool, done: bool):
    num, title, icon = TITLES[step]
    row = layout.row(align=True)
    left = row.row(align=True)
    left.alignment = "LEFT"
    left.operator("fresing.own_gear_step", text="", emboss=False,
                  icon="DOWNARROW_HLT" if opened else "RIGHTARROW").step = step
    left.operator("fresing.own_gear_step", text=f"{num}  {title}", emboss=False, icon=icon).step = step
    r = row.row(align=True)
    r.alignment = "RIGHT"
    r.active = done
    r.alert = not done and step != "kind" and OG.S["item"] is not None
    r.operator("fresing.own_gear_step", text=state(step), emboss=False,
               icon="CHECKMARK" if done else "NONE").step = step


class FRESING_PT_own_gear_page(bpy.types.Panel):
    """The Make lifting gear window: steps 1–5, one open at a time, and Keep it"""
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "Make lifting gear"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        from . import own_gear_view
        return own_gear_view.is_page(context)

    def draw(self, context):
        layout = self.layout
        f = context.window_manager.own_gear_fields
        opened = OG.S["open"]
        cs = OG.checks()
        for step in OG.STEPS:
            done = OG.step_done(step, cs)
            is_open = step == opened
            _step_row(layout, step, is_open, done)
            if is_open:
                box = layout.box().column()
                getattr(self, "draw_" + step)(box, context, f)
            layout.separator(factor=0.4)
        from . import ui
        ui.gap(layout, line=True)
        layout.label(text="6  Keep it", icon="FILE_TICK")
        self.draw_keep(layout, context, f, cs)
        if OG.S["msg"]:
            _wrap(layout, context, OG.S["msg"], icon="ERROR" if OG.S["bad"] else "INFO", alert=OG.S["bad"])
        layout.separator()
        layout.operator("fresing.own_gear_close", text="Close", icon="X")

    # ---- the steps ----
    def draw_model(self, layout, context, f):
        busy, pct = OG.reading()
        layout.row().prop(f, "door", expand=True)
        if busy:
            row = layout.row(align=True)
            row.label(text=f"Reading {os.path.basename(OG.S['file'])} … {pct:.0f} %", icon="TIME")
            row.operator("fresing.own_gear_cancel", text="Cancel", icon="X")
        elif f.door == "FILE":
            from . import ui
            ui.big(layout, "fresing.own_gear_file", "Pick a STEP file…", icon="FILEBROWSER")
            from . import ui as _ui
            _ui.hint(layout, context, "It is read in the background; nothing enters your project until Use once")
        else:
            n = len(context.selected_objects) if context.selected_objects is not None else 0
            from . import ui
            ui.big(layout, "fresing.own_gear_selected", f"Use the {plural(n, 'selected part')}" if n else
                   "Use the selected parts", icon="RESTRICT_SELECT_OFF")
            ui.hint(layout, context, "Select the item's parts or its sub-assembly in the main 3D view first")
        if OG.S["item"] is not None and OG.S["read_s"] is not None and OG.S["find_s"] is not None:
            layout.label(text=f"{plural(len(OG.S['parts']), 'part')} – read in {OG.S['read_s']:.1f} s, points "
                              f"found in {OG.S['find_s'] * 1000:.0f} ms", icon="CHECKMARK")
        elif OG.S["door"] == "EDIT" and OG.S["item"] is not None:
            layout.label(text=f"'{OG.S['item'].name}' opened again", icon="CHECKMARK")

    def draw_kind(self, layout, context, f):
        layout.prop(f, "kind", text="")
        from .ops_own_gear import WHAT
        _wrap(layout, context, WHAT.get(f.kind, ""), icon="INFO")

    def _point_list(self, layout, context, it, where, rows, title):
        n = sum(1 for q in rows if q.sure)
        head = layout.row(align=True)
        head.label(text=f"{title} ({n} of {len(rows)} ticked)")
        first = 0
        if len(rows) > ROWS:
            key = "page_" + where
            first = max(0, min(int(OG.S.get(key, 0)), len(rows) - ROWS))
            nav = head.row(align=True)
            nav.alignment = "RIGHT"
            nav.operator("fresing.own_gear_rows", text="", icon="TRIA_UP").where = where + ":-"
            nav.operator("fresing.own_gear_rows", text="", icon="TRIA_DOWN").where = where + ":+"
        col = layout.column(align=True)
        for i in range(first, min(len(rows), first + ROWS)):
            q = rows[i]
            r = col.row(align=True)
            op = r.operator("fresing.own_gear_tick", text="", emboss=False,
                            icon="CHECKBOX_HLT" if q.sure else "CHECKBOX_DEHLT")
            op.where, op.index = where, i
            r.label(text=q.label + ("  (spare)" if q.spare else ""))
            s = r.row()
            s.alignment = "RIGHT"
            s.active = False
            s.label(text=(f"Ø{UT.mm(q.bore)}  " if q.bore else "") + f"z {UT.m(q.p[2], 2)}")
        if len(rows) > ROWS:
            g = col.row()
            g.active = False
            g.label(text=f"{first + 1}–{min(len(rows), first + ROWS)} of {len(rows)}")

    def draw_points(self, layout, context, f):
        it = OG.S["item"]
        if it is None:
            _wrap(layout, context, "Pick the model first (step 1)", icon="INFO")
            return
        self._point_list(layout, context, it, "top", it.top, "Top – where it hangs")
        self._point_list(layout, context, it, "bottom", it.bottom, "Bottom – where loads hang")
        if it.left_out:
            col = layout.column(align=True)
            col.active = False
            for i, q in enumerate(it.left_out[:4]):
                r = col.row(align=True)
                op = r.operator("fresing.own_gear_tick", text="", emboss=False, icon="ADD")
                op.where, op.index = "", i
                r.label(text=f"{q.label}: {q.why}")
            if len(it.left_out) > 4:
                col.label(text=f"… {len(it.left_out) - 4} more not used (click them on the right to add)")
        if it.positions:
            layout.label(text="Positions (load points used together)")
            row = layout.row(align=True)
            for i, p in enumerate(it.positions):
                row.operator("fresing.own_gear_position", text=p.name, depress=i == it.position).index = i
        layout.row().prop(f, "click_as", expand=True)
        from . import ui
        ui.hint(layout, context, "Click a hole on the right to add it, a marker to tick or untick it. Ctrl+Z over "
                                 "this window undoes its last change")

    def draw_wll(self, layout, context, f):
        it = OG.S["item"]
        if it is None:
            _wrap(layout, context, "Pick the model first (step 1)", icon="INFO")
            return
        if it.positions:
            col = layout.column(align=True)
            for i, p in enumerate(f.positions):
                r = col.row(align=True)
                r.alert = p.wll <= 0
                r.prop(p, "name", text="")
                r.prop(p, "wll", text="WLL (t)")
            from . import ui
            ui.hint(layout, context, "One WLL per position, from the plate; a position's name can be typed over")
        else:
            r = layout.row()
            r.alert = f.wll <= 0
            r.prop(f, "wll", text="WLL (t)")
        m = it.mass_model
        _wrap(layout, context, (f"Own mass {UT.t(m, 2)} from the model" if m else "No mass from the model") +
              (" (some parts are not closed solids: type the plate's mass)" if it.open_parts else ""), icon="INFO")
        layout.prop(f, "mass_plate", text="Mass on the plate (t)")
        r = layout.row(align=True)
        r.prop(f, "angle", text="Top sling angle limit (°)")
        r.prop(f, "angle_from", text="")

    def draw_name(self, layout, context, f):
        layout.prop(f, "name", text="Name")
        icon = OG.S.get("icon", 0)
        if icon:
            layout.template_icon(icon_value=icon, scale=7.0)
        from . import ui
        ui.hint(layout, context, "The picture its card and node show, made from the model")

    def draw_keep(self, layout, context, f, cs):
        col = layout.column(align=True)
        red = [c for c in cs if c.level == LO.RED]
        amber = [c for c in cs if c.level == LO.AMBER]
        shown = red[:FOOTER_LINES] + amber[:FOOTER_LINES]
        for c in shown:
            _wrap(col, context, c.words, icon="ERROR" if c.level == LO.RED else "INFO", alert=c.level == LO.RED)
        more = len(red) + len(amber) - len(shown)
        if more > 0:
            col.label(text=f"… {more} more")
        if OG.S["item"] is None:
            _wrap(col, context, "Pick the model first (step 1)", icon="INFO")
        from .ops_own_gear import default_keep
        first = default_keep()
        order = ("ONCE", "SAVE") if first == "ONCE" else ("SAVE", "ONCE")
        row = layout.row(align=True)
        row.scale_y = 1.4
        row.enabled = OG.S["item"] is not None and not LO.refuses(cs)
        for how in order:
            row.operator("fresing.own_gear_keep", text="Use once" if how == "ONCE" else "Save to my library",
                         depress=how == first, icon="CHECKMARK" if how == first else "NONE").how = how
        from . import ui
        ui.hint(layout, context, "Which one is first: Fresing Settings > General > Own lifting gear")


class FRESING_OT_own_gear_rows(bpy.types.Operator):
    """Show the next or the previous points of a long list"""
    bl_idname = "fresing.own_gear_rows"
    bl_label = "More points"
    where: bpy.props.StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        which, _sep, way = self.where.partition(":")
        key = "page_" + which
        OG.S[key] = max(0, int(OG.S.get(key, 0)) + (ROWS if way == "+" else -ROWS))
        OG.redraw()
        return {"FINISHED"}


CLASSES = (FRESING_PT_own_gear_page, FRESING_OT_own_gear_rows)
