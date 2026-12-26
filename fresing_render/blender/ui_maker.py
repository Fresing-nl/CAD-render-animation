"""The Surroundings maker's page (task 0619): drawn in the toolbar region of the window's 3D view
(``maker_window.py``), beside the view of the floor.

Top: the tabs **Outdoor · Workshop** and **Simple | More**. The Workshop tab's steps, top to bottom – today only the
first, **1 Floor plan**; steps 2–7 are ``ui_maker_workshop.py`` (task 0620c). The Outdoor tab says it comes with a later update.
Lengths through ``core/units.py`` (stored in metres).
"""

from __future__ import annotations

import bpy

from ..core import plan as P
from ..core import units
from . import maker_plan, maker_window

DRAW_TIMES: list = []            # the last draws' times (s): tests and the PC check read them


def _box_title(col, number: str, title: str, state: str = "") -> None:
    row = col.row(align=True)
    row.label(text=f"{number}  {title}" if number else title)
    if state:
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        sub.active = False
        sub.label(text=state)


def _hint(layout, context, text: str) -> None:
    from .ui import hint
    hint(layout, context, text)


def draw_plan(layout, context) -> None:
    scene = context.scene
    mk = scene.fresing.maker
    p = mk.plan
    more = mk.mode == "MORE"
    box = layout.box()
    col = box.column()
    has = maker_plan.has_plan(scene)
    state = maker_plan.summary(scene) if has else "none yet"
    if more and mk.tab == "WORKSHOP":           # task 0620c: a fold, one of the Workshop steps (one open at a time)
        from . import ui, ui_maker_workshop as UW
        col = ui.fold(col, UW.FOLD + "plan", "1  Floor plan", closed=not UW.default_open(scene, "plan"),
                      state=state)
        if col is None:
            return
    else:
        _box_title(col, "1", "Floor plan", state)
    if not has:
        _hint(col, context, "A picture, a PDF page or a DXF of your workshop: it lies on the floor under the machine, "
                            "so the walls can be drawn over it.")
        row = col.row()
        row.scale_y = 1.4
        row.operator("fresing.plan_load", text="Load plan… (picture, PDF, DXF)", icon="FILEBROWSER", depress=True)
        if not P.have_pdf():
            _hint(col, context, P.PDF_MISSING)
        return
    row = col.row(align=True)
    row.label(text=p.file_name, icon={"PICTURE": "IMAGE_DATA", "PDF": "DOCUMENTS", "DXF": "MESH_GRID"}[p.kind])
    row.operator("fresing.plan_load", text="Load another…", icon="FILEBROWSER")
    if p.kind == "PDF":
        row = col.row(align=True)
        row.prop(p, "page")
        row.label(text=f"of {p.pages}")
    if p.kind == "DXF":
        shown = sum(1 for ly in p.layers if ly.use)
        if more:
            col.label(text=f"Layers: {shown} of {len(p.layers)} shown · the drawing's unit: {p.unit_text}")
            col.template_list("FRESING_UL_plan_layers", "", p, "layers", p, "layer_index",
                              rows=max(3, min(8, len(p.layers))))
            if p.left_out:
                _hint(col, context, "Left out (the plan shows lines only): " + p.left_out)
        else:
            col.label(text=f"Layers: {shown} of {len(p.layers)} shown (More: pick them)")
    for _key, text in maker_plan.offers(scene):
        _hint(col, context, text)
        col.operator("fresing.plan_smaller", icon="IMAGE_REFERENCE")
    col.separator()
    row = col.row(align=True)
    row.scale_y = 1.25
    row.operator("fresing.plan_scale_clicks", text="Set the scale", icon="DRIVER_DISTANCE", depress=not p.scaled)
    sub = row.row(align=True)
    sub.alignment = "RIGHT"
    sub.label(text=units.show(maker_plan.long_side_m(scene), "distance") + " long")
    if not p.scaled:
        _hint(col, context, "Click two points whose distance you know – the ends of a wall or of a dimension line – "
                            "then type that distance.")
    row = col.row(align=True)
    row.operator("fresing.plan_move", text="Move", icon="VIEW_PAN")
    row.operator("fresing.plan_turn", text="Turn", icon="FILE_REFRESH")
    row.operator("fresing.maker_frame", text="", icon="ZOOM_ALL")
    if more:
        c2 = col.column(align=True)
        c2.prop(p, "x")
        c2.prop(p, "y")
        c2.prop(p, "turn")
    col.prop(p, "fade", slider=True)
    col.prop(p, "in_picture")
    col.separator()
    col.operator("fresing.plan_remove", text="Remove the plan", icon="TRASH")


def draw_window(layout, context) -> None:
    scene = context.scene
    if scene is None:
        return
    mk = scene.fresing.maker
    col = layout.column()
    row = col.row()
    row.scale_y = 1.3
    row.prop(mk, "tab", expand=True)
    row = col.row()
    row.prop(mk, "mode", expand=True)
    sub = row.row()                                # task 0700 (0665 row 12): the window's own Close (Esc too)
    sub.scale_x = 0.9
    sub.operator("fresing.maker_close", text="Close", icon="X")
    col.separator()
    if mk.tab == "OUTDOOR":
        from . import ui_maker_outdoor             # task 0627b: the terrain, its brushes, ground kinds and the Map
        ui_maker_outdoor.draw(col, context)
        return
    from . import ui_maker_workshop        # task 0620c: steps 2–7 (More) or the Simple page
    if mk.mode == "MORE":
        ui_maker_workshop.one_open(scene)
    draw_plan(col, context)
    ui_maker_workshop.draw(col, context)


class FRESING_UL_plan_layers(bpy.types.UIList):
    """The DXF plan's layers: tick the ones to show (and to snap to)."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "use", text="")
        row.label(text=item.name)
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        sub.active = False
        sub.label(text=str(item.count))


class FRESING_PT_maker_window(bpy.types.Panel):
    """The Surroundings maker's page (task 0619)."""
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "Surroundings maker"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        return maker_window.window_of(context) is not None

    def draw(self, context):
        import time
        t0 = time.perf_counter()
        draw_window(self.layout, context)
        DRAW_TIMES.append(time.perf_counter() - t0)
        del DRAW_TIMES[:-50]


CLASSES = (FRESING_UL_plan_layers, FRESING_PT_maker_window)
