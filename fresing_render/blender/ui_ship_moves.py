"""4 Motion > Big ships, and a Big ship step's rows in 6 Animation (task 0890f). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core import boats as B, ship_moves as M
from ..core.words import plural
from . import boats as BB, drive as DR, ship_moves as S, units_fields
from .ops_ship_moves import NEEDS, WAYS
from .ui import _Panel, big, gap, header_status, hint, list_rows, split_props, steps, where, wrap

ICONS = {"ON": "TRIA_DOWN_BAR", "OFF": "TRIA_UP_BAR", "ROLL": "AUTO", "LEGS": "EMPTY_SINGLE_ARROW", "GANGWAY": "TRACKING_FORWARDS", "CRANES": "SORT_DESC", "HATCHES": "MESH_GRID", "PIPE": "CURVE_PATH"}


def can(root) -> dict:
    """{what: does she have the part for it?} of the ready moves; worked out once per ship."""
    kinds = {w.kind for w in S.could(root)}
    lim = S.limits(root)
    return {w[0]: lim.sinks if w[0] in ("ON", "OFF") else NEEDS[w[0]] in kinds for w in WAYS}


class FRESING_UL_big_ships(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.prop(item, "name", text="", emboss=False, icon="MOD_OCEAN" if S.top_of(context.scene, item) is not None else "ERROR")


class FRESING_MT_big_ship_part(bpy.types.Menu):
    bl_label = "Part"

    def draw(self, context):
        from . import animation
        a = animation.active(context.scene)
        b = a.blocks[a.blocks_index] if a is not None and 0 <= a.blocks_index < len(a.blocks) else None
        root = S.top_of(context.scene, S.get(context.scene, b.ship_of)) if b is not None and b.kind == "SHIP" else None
        got = [w for w in S.could(root) if w.kind not in ("legs", "gangway")] if root is not None else []
        for w in got:
            self.layout.operator("fresing.big_ship_part", text=w.title).part = w.title
        if not got:
            self.layout.label(text="No part of hers moves so")


class FRESING_PT_big_ships(_Panel, bpy.types.Panel):
    bl_label = "Big ships"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="MOD_OCEAN")

    def draw_header_preset(self, context):
        n = len(S.items(context.scene))
        header_status(self.layout, plural(n, "ship") if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        s = scene.fresing
        steps(layout, context, ["Put a ship down on the water, or select one that is there",
                                "Select what she should carry, press Make it her load",
                                "Press a ready move: each adds ordinary steps to the animation",
                                f"Change them in {where('FRESING_PT_animation')}, then Build & play"], key="fr_how_big_ships", used=len(s.big_ships) > 0)
        gap(layout)
        big(layout, "fresing.big_ship_add", "Put a ship down", "ADD")
        root = S.ship_root(context.active_object)
        if root is not None and S.of(scene, root) is None:
            layout.operator("fresing.big_ship_take", icon="PLAY")
        if not len(s.big_ships):
            hint(layout, context, "A ship that sinks and lifts a load that floats in, lowers her ramp for trucks, stands up on her legs.")
            return
        row = layout.row()
        row.template_list("FRESING_UL_big_ships", "", s, "big_ships", s, "big_ships_index", rows=list_rows(len(s.big_ships), 1, 5))
        row.column(align=True).operator("fresing.big_ship_remove", text="", icon="REMOVE")
        it = S.active(scene)
        if it is None:
            return
        top = S.top_of(scene, it)
        if top is None:
            wrap(layout, context, "This ship is no longer in the scene: remove her from the list", icon="ERROR", alert=True)
            return
        may, lim = can(top), S.limits(top)
        gap(layout)
        box = layout.box()
        row = box.row()
        row.label(text="Load", icon="PACKAGE")
        row.operator("fresing.big_ship_load", icon="ADD")
        box.prop(it, "load", text="")
        col = split_props(box)
        col.enabled = lim.sinks
        units_fields.prop(col, it, "load_draught", "Lies deep")
        col.prop(it, "side", text="Comes in over")
        units_fields.prop(col, it, "crib", "Cribbing")
        col.prop(it, "tugs")

        gap(layout)
        layout.label(text="Ready moves")
        col = layout.column(align=True)
        for what, title, _text, _n in WAYS:
            r = col.row(align=True)
            r.enabled = may[what]
            r.operator("fresing.big_ship_way", text=title, icon=ICONS[what]).what = what
        layout.operator("fresing.big_ship_step", icon="ADD")

        gap(layout)
        col = split_props(layout)
        col.prop(it, "waves", text="On the waves")
        col.prop(it, "dip", text="Stern first (°)")
        col.prop(it, "water")
        r = col.column()
        r.enabled = may["GANGWAY"]
        r.prop(it, "gangway_to", text="Gangway to")
        r = col.column()
        r.enabled = may["LEGS"]
        units_fields.prop(r, it, "bed", "Water depth")
        gap(layout)
        info = f"{B.title(BB.spec(top))}. "
        info += f"Her deck lies {lim.deck:.1f} m over the water; she may go {lim.most:.1f} m deeper, {lim.most - lim.deck:.1f} m of water over it. " if lim.sinks else "Her deck does not go under water. "
        warning = S.water_warning(scene)
        if warning:
            wrap(layout, context, warning, icon="ERROR", alert=True)
        else:
            hint(layout, context, info + M.SAID)


def draw_step(context, box, col, scene, b) -> None:
    """A Big ship step's rows in 6 Animation."""
    col.prop_search(b, "ship_of", scene.fresing, "big_ships", text="Ship", icon="MOD_OCEAN")
    col.prop(b, "ship_does", text="What")
    it = S.get(scene, b.ship_of)
    top = S.top_of(scene, it)
    if top is None:
        wrap(box, context, f"Pick a ship ({where('FRESING_PT_big_ships')})", icon="ERROR", alert=True, inset=12)
        return
    if b.ship_does == "SINK":
        units_fields.prop(col, b, "ship_down", "Deeper")
        col.prop(b, "ship_trim", text="Bow up (°)")
        col.prop(b, "ship_heel", text="Port side up (°)")
        lim = S.limits(top)
        if b.ship_down > lim.most + .005:
            wrap(box, context, f"She goes {lim.most:.1f} m deeper at the most: {lim.why}", icon="ERROR", alert=True, inset=12)
    elif b.ship_does in ("IN", "OUT"):
        ob = S.load_of(scene, it)
        wrap(box, context, f"Load: {DR.shown_name(ob)}" if ob is not None else f"Pick her load first ({where('FRESING_PT_big_ships')})", icon="PACKAGE" if ob is not None else "ERROR", alert=ob is None, inset=12)
    elif b.ship_does == "PART":
        split = col.split(factor=.4)
        name = split.row()
        name.alignment = "RIGHT"
        name.label(text="Part")
        split.menu("FRESING_MT_big_ship_part", text=b.ship_part or "Pick one")
        col.prop(b, "ship_share", text="To")
        w = next((w for w in S.could(top) if w.title == b.ship_part), None)
        r = col.row()
        r.enabled = w is not None and w.kind == "crane"
        r.prop(b, "ship_turn", text="Turned (°)")
        col.prop(b, "ship_shut")
    elif b.ship_does == "JACK":
        units_fields.prop(col, b, "ship_air", "Out of the water")
    else:
        col.prop(it, "gangway_to", text="Gangway to")


CLASSES = (FRESING_UL_big_ships, FRESING_MT_big_ship_part)
PANELS = (FRESING_PT_big_ships,)
