"""Side panel: 5 Scene & Render > Let it float (task 0840b). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core import units_text as ut
from ..core.words import plural
from . import floaters, units_fields as UF
from .ui import _Panel, big, gap, header_status, hint, list_rows, split_props, steps, wrap


class FRESING_UL_floaters(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.label(text=item.name or "?", icon="MOD_OCEAN" if item.obj is not None else "ERROR")
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        sub.label(text=f"let go {item.release:.1f} s" if item.start == "RELEASE" else "")


class FRESING_PT_floaters(_Panel, bpy.types.Panel):
    bl_label = "Let it float"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="MOD_OCEAN")

    def draw_header_preset(self, context):
        n = len(floaters.items(context.scene))
        header_status(self.layout, plural(n, "thing") if n else "none")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        fl = floaters.settings(scene)
        n = len(fl.items)
        steps(layout, context, ["Pick the Open sea in Background & surroundings",
                                "Click a part, a sub-assembly or a prop and press Let it float",
                                "Build & play: the waves lift, tilt and carry it"],
              key="fr_how_floaters", used=bool(n))
        gap(layout)
        big(layout, "fresing.float_add", "Let it float", "MOD_OCEAN")
        if not n:
            hint(layout, context, "Or right-click the thing in the view > Let it float.")
            return
        row = layout.row()
        row.template_list("FRESING_UL_floaters", "", fl, "items", fl, "index", rows=list_rows(n, 2, 6))
        row.operator("fresing.float_remove", text="", icon="X")
        if 0 <= fl.index < n:
            self._thing(layout, context, scene, fl.items[fl.index])
        gap(layout)
        col = layout.column(align=True)
        col.prop(fl, "wet", text="Foam and wet band")
        col.prop(scene.fresing, "float_bump")
        col.prop(scene.fresing, "float_ship_waves")
        self._state(layout, context, scene, n)

    def _thing(self, layout, context, scene, it):
        if it.obj is None:
            wrap(layout, context, "It is no longer in the project: remove it from the list.", icon="ERROR", alert=True)
            return
        b = floaters.body(scene, it)
        text, bad = floaters.words(scene, it)
        wrap(layout, context, text + ("" if text.endswith(".") else "."), icon="ERROR" if bad else "INFO")

        gap(layout)
        layout.row(align=True).prop(it, "weight_mode", expand=True)
        col = split_props(layout)
        if it.weight_mode == "TYPED":
            col.prop(it, "weight", text="Weight")
        elif not isinstance(b, str):
            says = floaters.weight_says(it)
            layout.label(text=f"{ut.kg(b.mass)}" + (f" – {says}" if says else ""), icon="BLANK1")
        if not it.obj.get("fr_prop"):
            layout.prop(it, "watertight")

        gap(layout)
        layout.row(align=True).prop(it, "start", expand=True)
        if it.start == "RELEASE":
            split_props(layout).prop(it, "release", text="Let go at")
            layout.operator("fresing.float_release_step", icon="NLA")
        UF.prop(split_props(layout), it, "line", text="Line")

    def _state(self, layout, context, scene, n):
        """What there is to say about the sea and the Build: always at the bottom, one line."""
        if floaters.sea_object() is None:
            wrap(layout, context, "No sea yet: pick the Open sea in Background & surroundings.", icon="INFO")
        elif floaters.stale(scene):
            wrap(layout, context, "Something changed since the last Build: press Build & play again.", icon="FILE_REFRESH")
        elif scene.fresing.anim_baked and floaters.cost_words(scene):
            hint(layout, context, floaters.cost_words(scene) + ".")
        elif n > floaters.WET_MAX and floaters.settings(scene).wet:
            hint(layout, context, f"More than {floaters.WET_MAX} things: no foam and no wet band.")
        else:
            hint(layout, context, "Build & play works out how it moves.")


CLASSES = (FRESING_UL_floaters, FRESING_PT_floaters)
