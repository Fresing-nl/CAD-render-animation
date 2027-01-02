"""Side panel: 4 Motion > Truck crane (task 0897b), and the Truck crane step's box in 6 Animation. Layout rules: ui.py."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import loader_crane as LC
from . import ops_loader_crane as O
from . import units_fields
from .ui import _Panel, big, gap, header_status, hint, split_props, steps, wrap


def _steps(scene) -> list:
    from . import animation
    a = animation.active(scene)
    return LC.steps_of(a) if a is not None else []


class FRESING_PT_truck_crane(_Panel, bpy.types.Panel):
    bl_label = "Truck crane"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="MOD_SIMPLEDEFORM")

    def draw_header_preset(self, context):
        n = sum(1 for b in _steps(context.scene) if b.crane_job == "LIFT")
        header_status(self.layout, plural(n, "lift") if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        its = _steps(scene)
        steps(layout, context, ["Click a truck that has a crane",
                                "Lift something…: click the thing, then click where it goes – the ground, the bed, another truck, a floor",
                                "Click the next thing, or Enter to end it",
                                "Build & play in 6 Animation. Order, height, speed and side are in the steps there"],
              key="fr_how_truck_crane", used=bool(its))
        gap(layout)
        big(layout, "fresing.crane_lift", "Lift something…", "TRIA_UP")
        root = O.first_truck(context)
        if root is None:
            hint(layout, context, "Click a truck with a crane first." if LC.trucks(scene) else
                 "Add a truck or choose a crane in the truck’s options.")
            return
        gap(layout)
        layout.label(text=LC.shown(root), icon="AUTO")
        hint(layout, context, LC.class_words(root))
        mine = [b for b in its if b.crane_truck == root.name]
        if mine:
            layout.label(text=f"{plural(sum(b.crane_job == 'LIFT' for b in mine), 'lift')} · {sum(b.duration for b in mine):.0f} s", icon="TIME")
        layout.operator("fresing.crane_plain", icon="LOOP_BACK")


def draw_step(context, box, col, scene, a, b) -> None:
    """The step's rows in 6 Animation."""
    col.prop_search(b, "crane_truck", scene, "objects", text="Truck", icon="AUTO")
    col.prop(b, "crane_job", text="Does")
    if b.crane_job == "LIFT":
        row = col.row(align=True)
        row.prop_search(b, "crane_thing", scene, "objects", text="Lifts", icon="OBJECT_DATA")
        row.operator("fresing.crane_thing", text="", icon="EYEDROPPER")
        i = next((i for i, x in enumerate(a.blocks) if x.as_pointer() == b.as_pointer()), -1)
        box.operator("fresing.crane_lift", text="Click another place…", icon="CURSOR").step = i
    col = split_props(box)
    if b.crane_job == "LIFT":
        col.prop(b, "crane_to", text="To")
        col.prop(b, "crane_turn", text="Turned by")
        units_fields.prop(col, b, "crane_height", "At least so high")
        col.prop(b, "crane_side", text="Goes round")
        col.prop(b, "crane_gear", text="Hangs in")
        col.prop(b, "crane_weight", text="Weight (t)")
        root = scene.objects.get(b.crane_truck)
        if not LC.spec_of(root) or not LC.of(root).crane.winch:
            col.prop(b, "crane_swing", text="Swings")
    col.prop(b, "crane_speed", text="Speed")
    why = LC.problem(scene, b)
    if why:
        wrap(box, context, why[0].upper() + why[1:], icon="ERROR", alert=True, inset=12)
    else:
        hint(box, context, f"Takes {b.duration:.1f} s – worked out from the way at Build & play", inset=12)
        if b.crane_job == "LIFT" and LC.estimate(b):
            hint(box, context, LC.estimate(b), inset=12)


PANELS = (FRESING_PT_truck_crane,)
CLASSES = ()
