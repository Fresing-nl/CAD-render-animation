"""Fresing > Units ▸ and Settings > Units (task 0536b; prototype of prep P0536b).

The menu (pick 3): Metric · Imperial · Company / Department (task 0536c: the set-up files' presets, read-only, a lock)
· Mine · Save · Save as… · Per kind…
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
    "Units: Metric (Learning hub)"."""
    if UC._S["metric_here"]:
        return "Units: Metric (Learning hub)"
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
        _org_menu(layout, st)                       # task 0536c: the organisation's presets, read-only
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


def org_groups(st) -> list:
    """[(badge, [OrgPreset])] – company presets first, then department ones; one group per set-up badge (a badge in
    two set-ups shows twice, 0507's rule)."""
    out: list = []
    for o in st.org:
        if out and out[-1][0] == (o.badge, o.setup):
            out[-1][1].append(o)
        else:
            out.append(((o.badge, o.setup), [o]))
    return [(b[0], items) for b, items in out]


def _org_menu(layout, st) -> None:
    for badge, items in org_groups(st):
        layout.separator()
        layout.label(text=f"{badge} (read-only)", icon="LOCKED")
        for o in items:
            on = st.from_name == o.key and not st.changed()
            layout.operator("fresing.units_use", text=o.preset.name,
                            icon="RADIOBUT_ON" if on else "RADIOBUT_OFF").name = o.key


def draw_menu_line(layout) -> None:
    """The one line ``ui_topbar.TOPBAR_MT_fresing.draw`` calls."""
    layout.menu(MENU, text=menu_text(), icon="DRIVER_DISTANCE")


FOLD = "fr_units_kinds"


def draw_page(layout, context) -> None:
    """Settings > Units: the set in use and its presets, the sign / knot / fraction, the 13 kinds in a fold (open when
    the set is "(changed)" or Custom), this project's Units for outputs."""
    st = UC.store()
    w = UC.ui(context)
    now = st.label()
    col = layout.column()
    badge = st.badge()
    col.label(text=f"In use: {now}" + (f"  ·  {badge}" if badge else ""),       # on its own row: never cut off
              icon="LOCKED" if badge else "DRIVER_DISTANCE")
    row = col.row(align=True)
    if badge:                                     # task 0536c: an organisation preset is read-only – copy it first
        row.operator("fresing.units_copy", text="Copy to mine", icon="DUPLICATE").name = st.from_name
    else:
        row.operator("fresing.units_save", text="Save", icon="FILE_TICK")
    row.operator("fresing.units_save_as", text="Save as…", icon="ADD")
    grid = col.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
    for p in U.BUILTIN:
        grid.operator("fresing.units_use", text=p.name, depress=now == p.name).name = p.name
    for o in st.org:
        r = grid.row(align=True)
        r.operator("fresing.units_use", text=o.preset.name, icon="LOCKED",
                   depress=st.from_name == o.key and not st.changed()).name = o.key
        r.operator("fresing.units_copy", text="", icon="DUPLICATE").name = o.key
    for p in st.mine:
        r = grid.row(align=True)
        r.operator("fresing.units_use", text=p.name, depress=now == p.name).name = p.name
        r.operator("fresing.units_rename", text="", icon="GREASEPENCIL").name = p.name
        r.operator("fresing.units_delete", text="", icon="X").name = p.name
    if UC._S["metric_here"]:
        ui.hint(col, context, "This is a Learning hub project: it shows Metric while it is open (its numbers "
                              "are metric). Your choice holds everywhere else")
    if st.org:
        groups = " and ".join(dict.fromkeys(o.badge for o in st.org))
        ui.hint(col, context, f"With a lock: {groups} presets from your set-up file – use them as they are, or Copy "
                              "to mine to change one" + ("" if st.chosen or not st.org_standard else
                                                         ". You use your organisation's standard until you choose"))
    ui.hint(col, context, "Your units are kept for you, never in a project: a project sent to a client opens in "
                          "the client's own units")
    ui.gap(layout, line=True)

    col = layout.column()
    sp = ui.split_props(col)
    sp.prop(w, "decimal")
    sp.prop(w, "knot")
    r = sp.row()
    r.enabled = "ft_in" in (st.working.units["size"], st.working.units["distance"])
    r.prop(w, "fraction")
    ui.hint(col, context, TIP_HINT)
    ch = UC.user_choice()
    ui.hint(col, context, f"Examples: {U.show(0.0135, 'size', choice=ch)} · {U.show(124.0, 'distance', choice=ch)} · "
                          f"{U.show(12500, 'mass', choice=ch)} · {U.show(9.5, 'speed', choice=ch)} · "
                          f"{U.show(2.0 * 1852 / 3600, 'sea_speed', choice=ch)}")
    ui.gap(layout, line=True)

    body = ui.fold(layout, FOLD, "Per kind of measurement", icon="PREFERENCES",
                   closed=not (now.endswith("(changed)") or now == "Custom"), state=now)
    if body is not None:
        grid = body.grid_flow(row_major=True, columns=3, even_columns=False, align=False)
        grid.label(text="")
        grid.label(text="Unit")
        grid.label(text="Decimals")
        for kind in U.KINDS:
            grid.label(text=U.TITLES[kind])
            grid.prop(w, f"unit_{kind}", text="")
            grid.prop(w, f"dec_{kind}", text="")
    ui.gap(layout, line=True)

    col = layout.column()
    col.label(text="This project", icon="FILE_BLEND")
    r = col.row()
    r.enabled = not _client_view(context)                 # a project change: not in the Client view (Q6)
    r.prop(w, "output")
    ui.hint(col, context, "Plan sheet, drawings, the 3D page and video labels. Kept in the project, so they stay the "
                          "same on every PC")


TIP_HINT = UC.TIP + ". Blender's own number fields show your unit of sizes"


def _client_view(context) -> bool:
    try:
        from . import workspaces
        return bool(workspaces.locked(context.scene))
    except Exception:  # noqa: BLE001
        return False


CLASSES = (TOPBAR_MT_fresing_units,)
