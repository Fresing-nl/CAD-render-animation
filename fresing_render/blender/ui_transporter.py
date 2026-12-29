"""4 Motion > Heavy transporters, a Bed step's rows, and how a transporter goes in Drive along a path (task 0889c). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core import heavy_drive as H
from ..core.vehicles import spmt
from ..core.words import plural
from . import drive as DR, transporter as T, transporter_load as L, units_fields, vehicles as V
from .ops_transporter import WAYS, piece_of
from .ui import _Panel, big, gap, header_status, hint, list_rows, split_props, steps, where, wrap


class FRESING_UL_transporters(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.prop(item, "name", text="", emboss=False, icon="AUTO" if T.top_of(context.scene, item) is not None else "ERROR")


class FRESING_MT_transporter_program(bpy.types.Menu):
    bl_label = "How it goes"

    def draw(self, context):
        for k, (title, _text) in H.PROGRAMS.items():
            self.layout.operator("fresing.transporter_program", text=title).program = k


class FRESING_PT_transporters(_Panel, bpy.types.Panel):
    bl_label = "Heavy transporters"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="AUTO")

    def draw_header_preset(self, context):
        n = len(T.items(context.scene))
        header_status(self.layout, plural(n, "transporter") if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        s = scene.fresing
        steps(layout, context, ["Put a transporter down, or select one that stands there",
                                "Select what it should carry, press Add selected",
                                "Press a ready way: each adds ordinary steps to the animation",
                                f"Drag its paths in the view ({where('FRESING_PT_drive')}), then Build & play"], key="fr_how_transporters", used=len(s.transporters) > 0)
        gap(layout)
        big(layout, "fresing.transporter_add", "Put a transporter down", "ADD")
        root = V.of(context.active_object) if context.active_object is not None else None
        if T.is_transporter(root) and T.of(scene, root) is None:
            layout.operator("fresing.transporter_let_drive", icon="PLAY")
        if not len(s.transporters):
            hint(layout, context, "A bed on rows of wheel pairs that all steer. It drives under a load, lifts it and takes it round a corner, level.")
            return
        row = layout.row()
        row.template_list("FRESING_UL_transporters", "", s, "transporters", s, "transporters_index", rows=list_rows(len(s.transporters), 1, 5))
        row.column(align=True).operator("fresing.transporter_remove", text="", icon="REMOVE")
        it = T.active(scene)
        if it is None:
            return
        top = T.top_of(scene, it)
        if top is None:
            wrap(layout, context, "This transporter is no longer in the scene: remove it from the list", icon="ERROR", alert=True)
            return
        lay, m = T.machine(top)
        gap(layout)
        col = split_props(layout)
        col.enabled = not s.anim_baked
        units_fields.prop(col, it, "height", "Bed height")
        col.prop(it, "lean_long", text="Front up (°)")
        col.prop(it, "lean_side", text="Left up (°)")
        split_props(layout).prop(it, "may_lean", text="May lean (°)")

        gap(layout)
        box = layout.box()
        row = box.row()
        row.label(text="Load", icon="PACKAGE")
        row.operator("fresing.transporter_load", icon="ADD")
        for i, q in enumerate(it.loads):
            r = box.row(align=True)
            there = q.thing is not None and scene.objects.get(q.thing.name) == q.thing
            r.label(text=DR.shown_name(q.thing) if there else "gone from the scene", icon="OBJECT_DATA" if there else "ERROR")
            r.operator("fresing.transporter_unload", text="", icon="X").index = i
        if not len(it.loads):
            hint(box, context, "Nothing yet: select a thing in the view")
        lead = T.get(scene, it.with_) or it
        got = L.on_lines(scene, lead)
        row = split_props(box)
        row.prop(lead, "load_t", text="Weight (t)")
        over = got["line"] > got["may"] + .05
        wrap(box, context, f"{'Too much' if over else 'With its own weight'}: {got['line']:.0f} t on each line. It may carry {got['may']:.0f} t{'' if got['typed'] else ' (estimate)'}."
             if got["load"] > 0 else f"No load yet. A line may carry {got['may']:.0f} t, its own weight included.", icon="ERROR" if over else "NONE", alert=over)
        if len(s.transporters) > 1:
            split_props(layout).prop_search(it, "with_", s, "transporters", text="Goes along with", icon="LINKED")

        gap(layout)
        layout.label(text="Ready ways")
        col = layout.column(align=True)
        col.enabled = not it.with_
        for what, title, _text, _n in WAYS[:2]:
            col.operator("fresing.transporter_way", text=title, icon="TRIA_UP_BAR" if what == "UNDER" else "TRIA_DOWN_BAR").what = what
        row = col.row(align=True)
        row.operator("fresing.transporter_way", text="Corner left", icon="LOOP_BACK").what = "LEFT"
        row.operator("fresing.transporter_way", text="Corner right", icon="LOOP_FORWARDS").what = "RIGHT"
        r = col.row(align=True)
        r.enabled = it.ship is not None
        r.operator("fresing.transporter_way", text="Onto the ship", icon="MOD_OCEAN").what = "SHIP"
        layout.operator("fresing.transporter_bed", icon="ADD")
        col = split_props(layout)
        col.prop(it, "ship")
        sub = col.column()
        sub.enabled = it.ship is not None
        sub.prop(it, "ramp")
        units_fields.prop(sub, it, "ship_gives", "Goes down")

        gap(layout)
        hint(layout, context, f"{plural(lay.lines_long, 'line')}, bed from {m.t.low:.2f} to {m.t.high:.2f} m. Carries about {lay.most:.0f} t. {spmt.SAID}. "
                              f"It drives {3.6 * H.top_with(got['share']):.1f} km/h at most{' with this load' if got['load'] > 0 else ''}.")
        for t in T.SAID.get(it.name, [])[:3]:
            wrap(layout, context, t[0].upper() + t[1:], icon="ERROR", alert=True)


def draw_program(layout, item, drive) -> None:
    """In Drive along a path: how the picked piece (else the first one) is driven."""
    i = piece_of(item)
    p = drive.pieces[i] if 0 <= i < len(drive.pieces) else None
    split = layout.split(factor=.4)
    name = split.row()
    name.alignment = "RIGHT"
    name.label(text="How it goes" if len(drive.pieces) < 2 else f"Piece {i + 1} goes")
    split.menu("FRESING_MT_transporter_program", text=H.PROGRAMS[H.program(p)][0] if p is not None and p.kind == "drive" else "On the spot")
    layout.operator("fresing.transporter_spot", icon="FILE_REFRESH")


def draw_step(context, box, col, scene, b) -> None:
    """A Bed step's rows in 6 Animation."""
    col.prop_search(b, "bed_of", scene.fresing, "transporters", text="Transporter", icon="AUTO")
    col.prop(b, "bed_load", text="Load")
    units_fields.prop(col, b, "bed_height", "Bed height")
    col.prop(b, "bed_long", text="Front up (°)")
    col.prop(b, "bed_side", text="Left up (°)")
    it = T.get(scene, b.bed_of)
    top = T.top_of(scene, it)
    if top is None:
        wrap(box, context, f"Pick a transporter ({where('FRESING_PT_transporters')})", icon="ERROR", alert=True, inset=12)
        return
    t = T.machine(top)[1].t
    if not t.low - 1e-4 <= b.bed_height <= t.high + 1e-4:
        wrap(box, context, f"Its bed goes from {t.low:.2f} to {t.high:.2f} m", icon="ERROR", alert=True, inset=12)


CLASSES = (FRESING_UL_transporters, FRESING_MT_transporter_program)
PANELS = (FRESING_PT_transporters,)
