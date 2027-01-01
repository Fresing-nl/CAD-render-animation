"""Side panel: 4 Motion > Drive along a path (task 0846c), and the Drive step's box in 6 Animation. Layout rules: ui.py."""

from __future__ import annotations

import bpy

from ..core import drive as D
from ..core import drive_models, drive_take
from ..core.words import plural
from . import drive as DR
from . import drive_dots as DD
from . import drive_sea, ops_manoeuvres, ops_test_drive, units_fields, vehicle_drive
from .ui import _Panel, big, gap, header_status, hint, list_rows, split_props, steps, where, wrap


class FRESING_UL_drives(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        gone = DR.thing_of(context.scene, item) is None
        row = layout.split(factor=0.6, align=True)
        row.prop(item, "name", text="", emboss=False, icon="ERROR" if gone else "AUTO")
        ln = DD._LINES.get(item.name)
        row.label(text="nothing to move" if gone else ln["line"].foot.partition(" · ")[0] if ln and ln["line"] is not None else "")


class FRESING_UL_drive_takes(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.prop(item, "name", text="", emboss=False, icon="RADIOBUT_ON" if index == DR.take_index(data) else "RADIOBUT_OFF")


class FRESING_MT_drive_kind(bpy.types.Menu):
    bl_label = "Kind of vehicle"

    def draw(self, context):
        sea = drive_sea.at_sea(context.scene)
        if sea:
            self.layout.menu("FRESING_MT_drive_vessel", icon="MOD_OCEAN")
        for kind in drive_models.for_all():
            if kind == drive_sea.KIND:
                continue
            for preset in drive_models.presets(kind):
                op = self.layout.operator("fresing.drive_kind", text=preset or drive_models.title(kind))
                op.kind, op.preset = kind, preset


class FRESING_MT_drive_vessel(bpy.types.Menu):
    bl_label = "Vessel"

    def draw(self, context):
        for preset in drive_models.presets(drive_sea.KIND):
            op = self.layout.operator("fresing.drive_kind", text=preset)
            op.kind, op.preset = drive_sea.KIND, preset


class FRESING_PT_drive(_Panel, bpy.types.Panel):
    bl_label = "Drive along a path"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="AUTO")

    def draw_header_preset(self, context):
        scene = context.scene
        n = len(DR.items(scene))
        gone = sum(1 for it in DR.items(scene) if DR.thing_of(scene, it) is None)
        t = len(scene.fresing.trains)                      # (task 0905e2: trains on tracks, in the fold below)
        header_status(self.layout, f"{gone} without a thing" if gone else ", ".join(
            [plural(k, w) for k, w in ((n, "path"), (t, "train")) if k]) or "none",
                      icon="ERROR" if gone else "NONE", alert=bool(gone))

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        steps(layout, context, ["Select a machine, a vehicle or a prop",
                                "Draw a path…: click along the ground, Enter ends it. Or Drive it yourself…: the arrow keys, Enter "
                                "keeps it",
                                "In the view: drag a point, press on the line for a new one, X deletes, right click for a stop "
                                "or a speed",
                                "Add to animation, then Build & play"],
              key="fr_how_drive", used=len(s.drives) > 0)
        gap(layout)
        big(layout, "fresing.drive_draw", "Draw a path…", "GREASEPENCIL")
        big(layout, "fresing.drive_live", "Drive it yourself…", "EVENT_UP_ARROW")
        layout.operator("fresing.drive_road", text="Along a road…", icon="CURVE_PATH")
        ops_test_drive.draw_rows(layout, scene)
        ops_manoeuvres.draw_menu(layout, context)
        from . import ui_rail_drive, ui_vehicle_combos
        if not len(s.drives):
            hint(layout, context, "Anything goes along a path: a machine, a vehicle, a pallet. It follows the ground.")
            ui_vehicle_combos.draw(layout, context)
            ui_rail_drive.draw(layout, context)
            return
        row = layout.row()
        row.template_list("FRESING_UL_drives", "", s, "drives", s, "drives_index", rows=list_rows(len(s.drives), 1, 5))
        row.column(align=True).operator("fresing.drive_remove", text="", icon="REMOVE")
        item = DR.active(scene)
        if item is None:
            ui_vehicle_combos.draw(layout, context)
            ui_rail_drive.draw(layout, context)
            return
        ob = DR.thing_of(scene, item)
        if len(item.takes):
            row = layout.row()
            row.template_list("FRESING_UL_drive_takes", "", item, "takes", item, "take", rows=list_rows(len(item.takes), 1, 5))
            sub = row.column(align=True)
            sub.enabled = len(item.takes) > 1
            sub.operator("fresing.drive_take_remove", text="", icon="REMOVE")
        gap(layout)
        row = layout.row(align=True)
        row.label(text=DR.shown_name(ob) if ob is not None else "Nothing to move", icon="OBJECT_DATA" if ob is not None else "ERROR")
        row.operator("fresing.drive_thing", text="Use selected", icon="EYEDROPPER")
        try:
            drive, unit = DR.read(item), DR.unit_of(item)[1]
        except ValueError as exc:
            wrap(layout, context, str(exc), icon="ERROR", alert=True)
            return
        if len(drive_models.kinds()) > 1:
            split = layout.split(factor=0.4)
            name = split.row()
            name.alignment = "RIGHT"
            name.label(text="Drives as")
            known = drive.kind in drive_models.kinds()
            split.menu("FRESING_MT_drive_kind", text=vehicle_drive.drives_as(item, drive) if known else "Pick one")
        if drive.kind == "spmt":                                       # task 0889c
            from .ui_transporter import draw_program
            draw_program(layout, item, drive)
        ops_manoeuvres.draw_tow(layout, scene, item)
        col = split_props(layout)
        col.prop(item, "speed_shown", text=f"Speed ({unit})")
        if drive.kind == "glide":
            units_fields.prop(col, item, "radius", "Bend radius")
        land = drive.kind != drive_sea.KIND                            # (a vessel floats; her bow is set in Vessel motion)
        row = col.row()
        row.enabled = land
        row.prop(item, "ride", text="On the ground")
        row = layout.row()
        row.enabled = land
        row.operator("fresing.drive_front", icon="LOOP_BACK")

        # -- the picked dot (always drawn, so nothing moves when one is clicked)
        gap(layout)
        _dot(layout, item, drive, unit)
        row = layout.row()
        row.enabled = DR.picked(item) is not None
        row.operator("fresing.drive_live", text="Drive again from this dot…", icon="LOOP_FORWARDS").again = True
        gap(layout)
        layout.operator("fresing.drive_draw", text="Add to the end of the path…", icon="ADD").more = True
        big(layout, "fresing.drive_add_step", "Add to animation", "RENDER_ANIMATION")
        _state(layout, context, scene, item)
        ui_vehicle_combos.draw(layout, context)
        ui_rail_drive.draw(layout, context)


def _dot(layout, item, drive, unit) -> None:
    got = DR.picked(item)
    row = layout.row(align=True)
    if got is None:
        row.label(text="No dot picked: click one in the view", icon="DOT")
        fld, text = "dot_wait", "Stands here (s)"
    else:
        what, _i, _k = got
        fld, text, title = {"point": ("dot_wait", "Stands here (s)", "Point"), "speed": ("dot_speed", f"Here ({unit})", "Speed dot"),
                            "heading": ("dot_angle", "Turned (°)", "Turn dot"), "turn": ("dot_angle", "Turns (°)", "Turn on the spot"),
                            "stand": ("dot_wait", "Stands here (s)", "Holds her place")}[what]
        ln = DD._LINES.get(item.name)
        dot = next((d for d in ln["line"].dots if d.id == got), None) if ln and ln["line"] is not None else None
        row.label(text=dot.text if dot is not None else title, icon="DOT")
        op = row.operator("fresing.drive_here", text="", icon="X")
        op.what, op.picked = "DELETE", True
    col = split_props(layout)
    col.enabled = got is not None
    col.prop(item, fld, text=text)


def _state(layout, context, scene, item) -> None:
    """Its length and time, and what is to know about it – at the bottom, so nothing above it moves."""
    got = DD._LINES.get(item.name)
    if got is None or got["line"] is None:                         # (not drawn in the view yet)
        try:
            text = DR.summary(scene, item)
            notes = DR.track_of(scene, item).notes
        except (ValueError, RuntimeError) as exc:
            wrap(layout, context, str(exc), icon="ERROR", alert=True)
            return
    else:
        text = f"{got['line'].foot} · {plural(DR.count(DR.read(item)), 'point')}"
        notes = got["line"].track.notes if got["line"].track is not None else []
    layout.label(text=text, icon="TIME")
    try:
        said = drive_take.driven_words(DR.read(item), DR.model_of(item))
    except ValueError:
        said = ""
    if said:
        hint(layout, context, said)
    from . import drive_road
    if drive_road.words(item):                                     # task 0847d
        hint(layout, context, drive_road.words(item))
    if DR.SAID[0]:
        wrap(layout, context, DR.SAID[0], icon="ERROR", alert=True)
    for t in notes[:4]:
        wrap(layout, context, t[0].upper() + t[1:], icon="INFO")
    from . import ops_wading
    ops_wading.draw(layout, context, scene, item)                  # task 0874: how deep its way goes into the sea


def draw_step(context, box, col, scene, a, b) -> None:
    """The Drive step's rows in 6 Animation."""
    col.prop_search(b, "drive", scene.fresing, "drives", text="Drive", icon="AUTO")
    item = DR.get(scene, b.drive)
    why = DR.problem(scene, item, b.drive)
    if why:
        wrap(box, context, why[0].upper() + why[1:], icon="ERROR", alert=True, inset=12)
    else:
        hint(box, context, f"Takes {b.duration:.1f} s – from its path and speeds in {where('FRESING_PT_drive')}", inset=12)
    from . import animation, vehicle_blur                              # task 0847e
    box.prop(b, "drive_blur")
    hint(box, context, vehicle_blur.why(scene, item, animation.fps_of(a)), inset=12)


CLASSES = (FRESING_UL_drives, FRESING_UL_drive_takes, FRESING_MT_drive_vessel, FRESING_MT_drive_kind)
PANELS = (FRESING_PT_drive,)
