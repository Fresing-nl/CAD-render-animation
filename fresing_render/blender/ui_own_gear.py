"""PREP 0606 PROTOTYPE – the Make lifting gear window's page: six steps, ONE open at a time (owner's note: fits a
1080p screen, steps fold). Drawn in the toolbar region of the window's left 3D view (a region without tabs, as
Fresing Settings' page and the Lifting gear window's pages). Never merged."""
from __future__ import annotations

import os

import bpy

from ..core import lifting_own as LO
from ..core.words import plural
from . import own_gear as OG

TITLES = {"model": ("1", "The model", "IMPORT"), "kind": ("2", "What it is", "TOOL_SETTINGS"),
          "points": ("3", "Where it hangs, where loads hang", "EMPTY_SINGLE_ARROW"),
          "wll": ("4", "WLL and mass", "MOD_PHYSICS"), "name": ("5", "Name and picture", "IMAGE_DATA")}


def _wrap(layout, context, text, icon="NONE", alert=False):
    from .ui import wrap
    return wrap(layout, context, text, icon=icon, alert=alert)


def _state(step: str) -> str:
    it = OG.S["item"]
    f = bpy.context.window_manager.fr_own_gear
    if step == "model":
        if OG.S["job"] is not None:
            return "reading …"
        if it is None:
            return "not picked"
        return (os.path.basename(OG.S["file"]) if OG.S["door"] == "FILE" else "selected parts") + \
            f" · {plural(len(OG.S['parts']), 'part')}"
    if it is None:
        return ""
    if step == "kind":
        return str(LO.KINDS[f.kind][2])
    if step == "points":
        return f"{len(it.ticked('top'))} top · {len(it.ticked('bottom'))} bottom"
    if step == "wll":
        w = it.position_wll()
        return (f"WLL {w:g} t" if w else "WLL not typed") + (f" · {it.mass:.2f} t" if it.mass else "")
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
    r.active = False
    r.operator("fresing.own_gear_step", text=_state(step), emboss=False,
               icon="CHECKMARK" if done else "NONE").step = step


class FRESING_PT_own_gear_page(bpy.types.Panel):
    """The Make lifting gear window: six steps, one open at a time"""
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "Make lifting gear"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        return OG.is_page(context)

    def draw(self, context):
        layout = self.layout
        f = context.window_manager.fr_own_gear
        opened = OG.S["open"]
        for step in OG.STEPS:
            done = OG.step_done(step)
            is_open = step == opened
            _step_row(layout, step, is_open, done)
            if is_open:
                box = layout.column()
                getattr(self, "draw_" + step)(box, context, f)
            layout.separator(factor=0.4)
        from . import ui
        ui.gap(layout, line=True)
        layout.label(text="6  Keep it", icon="FILE_TICK")
        self.draw_keep(layout, context, f)
        if OG.S["msg"]:
            _wrap(layout, context, OG.S["msg"], icon="ERROR" if OG.S["bad"] else "INFO", alert=OG.S["bad"])
        layout.separator()
        row = layout.row()
        row.operator("fresing.own_gear_close", text="Close", icon="X")

    # ---- the steps ----
    def draw_model(self, layout, context, f):
        layout.row().prop(f, "door", expand=True)
        if f.door == "FILE":
            layout.operator("fresing.own_gear_file", icon="FILEBROWSER")
            if OG.S["file"]:
                layout.label(text=os.path.basename(OG.S["file"]), icon="FILE")
        else:
            n = len(context.selected_objects)
            layout.operator("fresing.own_gear_selected", icon="RESTRICT_SELECT_OFF",
                            text=f"Use the {plural(n, 'selected part')}" if n else "Use the selected parts")
            if not n:
                _wrap(layout, context, "Select the item's parts or its sub-assembly in the main 3D view first")
        if OG.S["item"] is not None and OG.S["read_s"] is not None:
            layout.label(text=f"{plural(len(OG.S['parts']), 'part')} – read in {OG.S['read_s']:.1f} s, points "
                              f"found in {OG.S['find_s'] * 1000:.0f} ms", icon="CHECKMARK")

    def draw_kind(self, layout, context, f):
        layout.prop(f, "kind", text="")
        from .ops_own_gear import WHAT
        _wrap(layout, context, WHAT.get(f.kind, ""))

    def draw_points(self, layout, context, f):
        it = OG.S["item"]
        if it is None:
            _wrap(layout, context, "Pick the model first (step 1)")
            return
        for where, rows, title in (("top", it.top, "Top – where it hangs"),
                                   ("bottom", it.bottom, "Bottom – where loads hang")):
            n = sum(1 for q in rows if q.sure)
            layout.label(text=f"{title} ({n} of {len(rows)} ticked)")
            col = layout.column(align=True)
            for i, q in enumerate(rows):
                r = col.row(align=True)
                op = r.operator("fresing.own_gear_tick", text="", emboss=False,
                                icon="CHECKBOX_HLT" if q.sure else "CHECKBOX_DEHLT")
                op.where, op.index = where, i
                r.label(text=q.label + ("  (spare)" if q.spare else ""))
                s = r.row()
                s.alignment = "RIGHT"
                s.active = False
                s.label(text=(f"Ø{q.bore * 1000:.0f} mm  " if q.bore else "") + f"z {q.p[2]:+.2f} m")
        if it.left_out:
            col = layout.column(align=True)
            col.active = False
            for i, q in enumerate(it.left_out):
                r = col.row(align=True)
                op = r.operator("fresing.own_gear_tick", text="", emboss=False, icon="ADD")
                op.where, op.index = "", i
                r.label(text=f"{q.label}: {q.why}")
        if it.positions:
            layout.label(text="Positions (load points used together)")
            col = layout.column(align=True)
            for i, p in enumerate(it.positions):
                r = col.row(align=True)
                r.operator("fresing.own_gear_position", text=p.name, depress=i == it.position).index = i
        layout.row().prop(f, "click_as", expand=True)
        from . import ui
        ui.hint(layout, context, "Click a hole on the right to add it, a marker to tick or untick it. Ctrl+Z here "
                                 "undoes the window's last change")

    def draw_wll(self, layout, context, f):
        it = OG.S["item"]
        if it is None:
            _wrap(layout, context, "Pick the model first (step 1)")
            return
        if it.positions:
            col = layout.column(align=True)
            for i, p in enumerate(f.positions):
                r = col.row(align=True)
                r.alert = p.wll <= 0
                r.prop(p, "wll", text=f"WLL at {p.name} (t)")
        else:
            r = layout.row()
            r.alert = f.wll <= 0
            r.prop(f, "wll", text="WLL (t)")
        m = it.mass_model
        layout.label(text=(f"Own mass {m:.2f} t from the model" if m else "No mass from the model") +
                     (" (some parts are not closed)" if it.open_parts else ""), icon="INFO")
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

    def draw_keep(self, layout, context, f):
        cs = OG.checks()
        col = layout.column(align=True)
        red = [c for c in cs if c.level == LO.RED]
        amber = [c for c in cs if c.level == LO.AMBER]
        for c in (red[:2] + amber[:2]):                 # at most four lines: the page stays still enough to fit 1080p
            _wrap(col, context, c.words, icon="ERROR" if c.level == LO.RED else "INFO", alert=c.level == LO.RED)
        if len(red) + len(amber) > 4:
            col.label(text=f"… {len(red) + len(amber) - 4} more")
        if not cs and OG.S["item"] is None:
            _wrap(col, context, "Pick the model first (step 1)")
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


CLASSES = (FRESING_PT_own_gear_page,)
