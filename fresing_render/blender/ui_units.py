"""Fresing > Units ▸ and Settings > Units (task 0536b) – PROTOTYPE of prep P0536b (branch ``prep/0536b-units-choice``).

The menu (pick 3): Metric · Imperial · Company / Department (0536c fills it) · Mine · Save · Save as… · Per kind…
The page: the units in use (label + Save / Save as…), one row per kind (13: unit + decimals), the decimal sign, the
knot symbol, feet + inches' fraction, your presets, this project's "Units for outputs", the Blender-fields hint.
"""

from __future__ import annotations

import bpy

from ..core import units as U
from ..core import units_store as S
from . import ui
from . import units_choice as UC

MENU = "TOPBAR_MT_fresing_units"


def menu_text() -> str:
    """The Fresing menu's line: "Units: Metric", "Units: Offshore (changed)" – in a Learning hub project
    "Units: Metric (test tour)"."""
    if UC._S["metric_here"]:
        return "Units: Metric (test tour)"
    return "Units: " + UC.store().label()


class TOPBAR_MT_fresing_units(bpy.types.Menu):
    bl_label = "Units"
    bl_idname = MENU

    def draw(self, context):
        layout = self.layout
        st = UC.store()
        now = st.label()
        for p in U.BUILTIN:
            op = layout.operator("fresing.units_use", text=p.name,
                                 icon="RADIOBUT_ON" if now == p.name else "RADIOBUT_OFF")
            op.name = p.name
        # 0536c: company / department presets here, under their own heading, read-only
        if st.mine:
            layout.separator()
            layout.label(text="Mine")
            for p in st.mine:
                op = layout.operator("fresing.units_use", text=p.name,
                                     icon="RADIOBUT_ON" if now == p.name else "RADIOBUT_OFF")
                op.name = p.name
        if now.endswith("(changed)") or now == "Custom":
            layout.separator()
            layout.label(text=now, icon="RADIOBUT_ON")
        layout.separator()
        layout.operator("fresing.units_save", text="Save", icon="FILE_TICK")
        layout.operator("fresing.units_save_as", text="Save as…", icon="ADD")
        op = layout.operator("fresing.settings", text="Per kind…", icon="PREFERENCES")
        op.tab = "units"


def draw_menu_line(layout) -> None:
    """The one line ``ui_topbar.TOPBAR_MT_fresing.draw`` calls."""
    layout.menu(MENU, text=menu_text(), icon="DRIVER_DISTANCE")


def draw_page(layout, context) -> None:
    """Settings > Units."""
    st = UC.store()
    w = UC.ui(context)
    col = layout.column()
    row = col.row(align=True)
    row.label(text=f"In use: {st.label()}", icon="DRIVER_DISTANCE")
    sub = row.row(align=True)
    sub.operator("fresing.units_save", text="Save")
    sub.operator("fresing.units_save_as", text="Save as…")
    row = col.row(align=True)
    for p in U.BUILTIN:
        row.operator("fresing.units_use", text=p.name, depress=st.label() == p.name).name = p.name
    for p in st.mine:
        r = row.row(align=True)
        r.operator("fresing.units_use", text=p.name, depress=st.label() == p.name).name = p.name
        r.operator("fresing.units_delete", text="", icon="X").name = p.name
    if UC._S["metric_here"]:
        ui.hint(col, context, "This is a Learning hub project: it shows Metric while it is open (the test tour's numbers "
                              "are metric). Your choice holds everywhere else")
    ui.hint(col, context, "Your units are kept for you, never in a project: a project sent to a client opens in "
                          "the client's own units")
    ui.gap(layout, line=True)

    col = layout.column()
    col.label(text="Per kind of measurement", icon="PREFERENCES")
    grid = col.grid_flow(row_major=True, columns=3, even_columns=False, align=False)
    for kind in U.KINDS:
        grid.label(text=U.TITLES[kind])
        grid.prop(w, f"unit_{kind}", text="")
        grid.prop(w, f"dec_{kind}", text="Decimals")
    ui.gap(layout, line=True)

    col = layout.column()
    sp = ui.split_props(col)
    sp.prop(w, "decimal")
    sp.prop(w, "knot")
    ftin = "ft_in" in (st.working.units["size"], st.working.units["distance"])
    r = sp.row() if hasattr(sp, "row") else sp
    r.enabled = ftin
    r.prop(w, "fraction")
    ch = UC.user_choice()
    ui.hint(col, context, f"Examples: {U.show(0.0135, 'size', choice=ch)} · {U.show(124.0, 'distance', choice=ch)} · "
                          f"{U.show(12500, 'mass', choice=ch)} · {U.show(9.5, 'speed', choice=ch)} · "
                          f"{U.show(2.0 * 1852 / 3600, 'sea_speed', choice=ch)}")
    ui.hint(col, context, "Blender's own number fields (part sizes, places, the camera) show your unit of sizes, "
                          "always with a point. Type 2.5 there, not 2,5 – that reads as 2 + 5")
    ui.gap(layout, line=True)

    col = layout.column()
    col.label(text="This project", icon="FILE_BLEND")
    col.prop(w, "output")
    ui.hint(col, context, "Plan sheet, drawings, the 3D page and video labels. Kept in the project, so they stay the "
                          "same on every PC")


CLASSES = (TOPBAR_MT_fresing_units,)
