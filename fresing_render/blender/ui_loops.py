"""4 Motion > Closed rings (task 0857f): parts that hold each other in a ring, which joints are the user's and which the app
works out. The buttons: ``ops_loops.py``; the work: ``loops.py``."""

from __future__ import annotations

import bpy

from ..core import units
from ..core.words import plural
from . import joints, loops
from .ui import _Panel, big, gap, header_status, hint, list_rows, steps, where, wrap

ICONS = {"ROD": "SPHERE", "BALL": "MESH_UVSPHERE", "PIN": "MESH_CIRCLE", "SLOT": "ARROW_LEFTRIGHT"}
OPEN = "Does not close"


def value_words(j) -> str:
    v = joints.get_value(j)
    return units.show(v, "angle", mdec=1) if j.kind == "ROTATE" else units.show(v, "size", mdec=1)


class FRESING_UL_loops(bpy.types.UIList):
    """What holds the rings together: rods, balls, pins and slots."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        bad = loops.problem(context.scene, item)
        if item.kind == "ROD":
            row.label(text=item.rod, icon=ICONS["ROD"], translate=False)
        else:
            row.prop(item, "name", text="", emboss=False, icon=ICONS.get(item.kind, "NONE"))
        if bad:
            row.label(text="", icon="ERROR")


class FRESING_PT_loops(_Panel, bpy.types.Panel):
    bl_label = "Closed rings"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="CON_FOLLOWPATH")

    def draw_header_preset(self, context):
        s = context.scene.fresing
        if not loops.active(context.scene):
            header_status(self.layout, "none")
        elif s.loops_note:
            header_status(self.layout, "look here", alert=True)
        else:
            n = sum(worked for _n, worked in loops.rows(context.scene))
            header_status(self.layout, f"{plural(n, 'joint')} worked out", limit=22)

    def draw(self, context):
        layout, scene = self.layout, context.scene
        s = scene.fresing
        steps(layout, context, [
            f"Give every part that turns or slides its joint, as always ({where('joints')})",
            "A rod with a ball at both ends: Add rod under Cylinders, then \"A rod keeps two parts apart\" here",
            "A pin, a ball or a slot: press \"These two stay together here\" and click both parts",
            "Drag the joints that stay yours: the app works out the others"], key="fr_how_loops", used=bool(len(s.loops)))
        gap(layout)
        big(layout, "fresing.loop_hold", "These two stay together here", "EYEDROPPER")
        rods = loops.free_rods(scene)
        row = layout.row()
        if len(rods) > 1:
            row.menu("FRESING_MT_loop_rods", text=f"A rod keeps two parts apart ({len(rods)})", icon="SPHERE")
        else:
            row.operator("fresing.loop_rod", text=f"Rod '{rods[0].name}' keeps two parts apart" if rods else
                         "A rod keeps two parts apart", icon="SPHERE").rod = rods[0].name if rods else ""
        if not loops.active(scene):
            return
        gap(layout)
        row = layout.row()
        row.template_list("FRESING_UL_loops", "", s, "loops", s, "loops_index", rows=list_rows(len(s.loops), 2, 6))
        row.column(align=True).operator("fresing.loop_remove", text="", icon="REMOVE")
        if 0 <= s.loops_index < len(s.loops):
            t = s.loops[s.loops_index]
            bad = loops.problem(scene, t)
            wrap(layout, context, f"{loops.tie_name(t)}: {bad}" if bad else loops.words(scene, t),
                 icon="ERROR" if bad else "BLANK1", alert=bool(bad))
        gap(layout)
        box = layout.box()
        found = loops.rows(scene)
        row = box.row()
        row.label(text="Joints of the ring" if len(loops.plan(scene).rings) < 2 else "Joints of the rings")
        sub = row.row()
        sub.alignment = "RIGHT"
        sub.label(text="who moves it")
        for name, worked in found:
            j = s.joints[name]
            row = box.row(align=True)
            row.label(text=name, icon="DRIVER_ROTATIONAL_DIFFERENCE" if j.kind == "ROTATE" else "DRIVER_DISTANCE",
                      translate=False)
            sub = row.row(align=True)
            sub.ui_units_x = 4.2
            sub.enabled = not worked and not j.follows
            if worked or j.follows:
                sub.label(text=value_words(j))
            else:
                sub.prop(j.motion, f'["{joints.VALUE}"]', text="")
            sub = row.row(align=True)
            sub.ui_units_x = 4.4
            op = sub.operator("fresing.loop_whose", text="the app" if worked else "you", depress=not worked)
            op.joint, op.mine = name, worked
        # (always there: the panel stays still)
        if s.loops_note:
            wrap(layout, context, s.loops_note, icon="ERROR", alert=True)
        else:
            hint(layout, context, "The ring closes. Press \"the app\" to take a joint yourself: another one is worked out "
                                  "instead")


CLASSES = (FRESING_UL_loops, FRESING_PT_loops)
