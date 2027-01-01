"""4 Motion > Carry my model: the user's model on a heavy transporter (task 0889d). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import support_picture, transporter as T, units_fields, vehicle_supports as SU
from .ops_vehicle_supports import KINDS, LOADS, ORDER, PIECES, picked
from .vehicle_supports_settings import BODIES
from .ui import _Panel, big, gap, header_status, hint, split_props, steps, wrap

SAID = "An estimate that looks right; it is no transport plan"          # spmt.SAID


class FRESING_MT_supports_load(bpy.types.Menu):
    bl_label = "A load of our own"

    def draw(self, context):
        self.layout.operator_context = "EXEC_DEFAULT"
        for kind, title, _t, _n in LOADS:
            self.layout.operator("fresing.supports_load", text=title).kind = kind


class FRESING_MT_supports_add(bpy.types.Menu):
    bl_label = "Add a piece"

    def draw(self, context):
        self.layout.operator_context = "INVOKE_DEFAULT"
        titles = {q[0]: q[1] for q in PIECES}
        for kind in ORDER:
            if kind == "stairs":
                self.layout.separator()
            self.layout.operator("fresing.supports_add", text=titles[kind]).kind = kind


def _choose(layout, what, rows, op="fresing.supports_set"):
    for value, title in rows:
        o = layout.operator(op, text=title)
        o.what, o.value = what, value


class FRESING_MT_supports_kind(bpy.types.Menu):
    bl_label = "Kind"

    def draw(self, context):
        _choose(self.layout, "kind", [q[:2] for q in KINDS])


class FRESING_MT_supports_body(bpy.types.Menu):
    bl_label = "Made of"

    def draw(self, context):
        kinds = {SU.sup_of(o).kind for o in picked(context)[1]}
        _choose(self.layout, "body", [("", "As all supports"), *(q[:2] for q in BODIES if any(SU.M.may(k, q[0]) for k in kinds))])


class FRESING_MT_supports_top(bpy.types.Menu):
    bl_label = "Under the load"

    def draw(self, context):
        _choose(self.layout, "top", [("", "As all supports"), *((k, t.label) for k, t in SU.M.TOPS.items())])


class FRESING_MT_supports_section(bpy.types.Menu):
    bl_label = "Beam"

    def draw(self, context):
        _choose(self.layout, "section", [("", "By itself"), *((k, k) for k in SU.M.SECTIONS)])


class FRESING_MT_supports_tower(bpy.types.Menu):
    bl_label = "Tower for"

    def draw(self, context):
        _choose(self.layout, "section", [("", "By itself"), *((k, f"{k} t") for k in SU.E.TOWERS)])


PAINTS = [("blue", "Blue"), ("yellow", "Yellow"), ("grey", "Grey"), ("red", "Red")]


class FRESING_MT_supports_paint(bpy.types.Menu):
    bl_label = "Paint"

    def draw(self, context):
        _choose(self.layout, "colour", [("", "As all supports"), *PAINTS])


class FRESING_MT_supports_all_body(bpy.types.Menu):
    bl_label = "All made of"

    def draw(self, context):
        _choose(self.layout, "body", [q[:2] for q in BODIES], "fresing.supports_all")


class FRESING_MT_supports_all_top(bpy.types.Menu):
    bl_label = "All under the load"

    def draw(self, context):
        _choose(self.layout, "top", [(k, t.label) for k, t in SU.M.TOPS.items()], "fresing.supports_all")


class FRESING_MT_supports_all_paint(bpy.types.Menu):
    bl_label = "All painted"

    def draw(self, context):
        _choose(self.layout, "colour", PAINTS, "fresing.supports_all")


class FRESING_MT_supports_condition(bpy.types.Menu):
    bl_label = "Condition"

    def draw(self, context):
        _choose(self.layout, "condition", [("NEW", "New"), ("SLIGHT", "Slightly worn"), ("WORN", "Worn out")], "fresing.supports_all")


class FRESING_PT_vehicle_supports(_Panel, bpy.types.Panel):
    bl_label = "Carry my model"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="PACKAGE")

    def draw_header_preset(self, context):
        n = len(SU.tops(context.scene))
        header_status(self.layout, f"{n} carried" if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        q, top = scene.fresing.vehicle_support, SU.current(context)
        steps(layout, context, ["Select your model (a hollow machine: type its weight)", "Press Carry my model: transporter, beams, stools and chains come by themselves",
                                "Click a support: move it with G (its height follows), give it a size or a material; Delete takes it away", "Make it drive in Heavy transporters"], key="fr_how_supports", used=top is not None)
        gap(layout)
        big(layout, "fresing.supports_carry", "Carry my model", "PACKAGE")
        from . import dunnage
        dunnage.panel(layout, context)
        layout.menu("FRESING_MT_supports_load", icon="MESH_CYLINDER")
        gap(layout)
        col = split_props(layout)
        col.prop(q, "tonnes", text="Weight (t)")
        col.prop(q, "style")
        col.prop(q, "how")
        col.prop(q, "body")
        col.prop(q, "top")
        col.prop(q, "colour")
        col.prop(q, "lines")
        col.prop(q, "trains")
        units_fields.prop(col, q, "higher", "Higher by")
        gap(layout)
        if top is None:
            hint(layout, context, f"The model is only lifted: Take it off puts it back where it stood. {SAID}.")
            return
        self.found(context, layout, scene, top)

    def found(self, context, layout, scene, top):
        root, item, text = SU.load_of(scene, top), SU.item_of(scene, top), SU.kept(top)
        box = layout.box()
        box.label(text=SU.name_of(root) if root is not None else "gone from the scene", icon="OBJECT_DATA" if root is not None else "ERROR")
        if root is None or item is None or T.top_of(scene, item) is None:
            wrap(box, context, "Its transporter or its load is no longer in the scene", icon="ERROR", alert=True)
            box.operator("fresing.supports_off", icon="LOOP_BACK")
            return
        lay = T.machine(item.top)[0]
        icon = support_picture.icon(scene, top)
        if icon:
            box.template_icon(icon_value=icon, scale=7.0)
        t, said = lay.per_line(text["tonnes"] + text.get("extra", 0.0))
        source = {"shapes": "from its shapes", "typed": "as typed", "own": "about"}.get(text.get("source"), "")
        box.label(text=f"{text['tonnes']:.0f} t ({source}) on {plural(len(lay.lines), 'pair')} of wheels")
        wrap(box, context, said)
        self.one(box, context, top)
        self.supports(box, context, top)
        self.every(box, top, text)
        col = box.column(align=True)
        col.operator("fresing.supports_fit", icon="FILE_REFRESH")
        col.operator_menu_enum("fresing.supports_lash", "how", icon="LINKED")
        col.operator("fresing.supports_stands", icon="TRIA_DOWN_BAR")
        box.operator("fresing.supports_off", icon="LOOP_BACK")
        rows = [(title, q["said"]) for title, _o, q in SU.listed(top) if q.get("said")]
        for title, one in rows[:4]:                                   # at the bottom: it moves no row
            wrap(box, context, f"{title} {one}", icon="ERROR", alert=True)
        if len(rows) > 4:
            wrap(box, context, f"… and {len(rows) - 4} more: marked in the list", icon="ERROR", alert=True)
        for one in text.get("said", []):
            wrap(box, context, one, icon="ERROR", alert=True)

    def supports(self, box, context, top):
        rows = SU.listed(top)
        mine = sum(bool(q.get("mine")) for _t, _o, q in rows)
        head, body = box.panel("fr_supports_list", default_closed=len(rows) > 24)
        head.label(text=plural(len(rows), "support") + (f", {mine} yours" if mine else ""))
        if body is not None:
            col = body.column(align=True)
            for title, ob, q in rows:
                row = col.row(align=True).split(factor=.62, align=True)
                over = q.get("can") is not None and q.get("share", 0) > q["can"] * 1.005
                row.operator("fresing.supports_pick", text=title + (" (yours)" if q.get("mine") else ""), depress=ob.select_get(), icon="ERROR" if q.get("said") else "USER" if q.get("mine") else "BLANK1").name = ob.name
                share = f"{q.get('share', 0):.0f}"
                sub = row.row()
                sub.alert = over
                sub.label(text=f"{share} of {q['can']:.0f} t" if q.get("can") is not None else f"{share} t")
        row = box.row(align=True)
        row.menu("FRESING_MT_supports_add", icon="ADD")
        row.operator("fresing.supports_remove", icon="REMOVE")

    def one(self, box, context, top):
        """The selected support: always here, so nothing jumps when another is clicked."""
        own, obs = picked(context)
        obs = obs if own == top else []
        head, body = box.panel("fr_supports_one", default_closed=False)
        names = {o.name: t for t, o, _q in SU.listed(top)}
        head.label(text="No support selected" if not obs else names.get(obs[0].name, "") if len(obs) == 1 else plural(len(obs), "support") + " selected")
        if body is None:
            return
        if not obs:
            hint(body, context, "Click one in the view or in the list. Shift: several")
            return
        q = SU.json.loads((context.active_object if context.active_object in obs else obs[0])[SU.PIECE])
        row = body.row(align=True)
        row.operator_context = "INVOKE_DEFAULT"
        row.operator("fresing.supports_move", icon="ORIENTATION_GLOBAL")
        row.operator("fresing.supports_move", text="Copy", icon="DUPLICATE").copy = True
        row = body.row(align=True)
        row.operator_context = "INVOKE_DEFAULT"
        row.operator("fresing.supports_move", text="Turn", icon="DRIVER_ROTATIONAL_DIFFERENCE").turning = True
        row.operator("fresing.supports_quarter")
        kind, own_, size = q["kind"], q.get("set", {}), q["size"]
        beam = kind in SU.E.BEAMS
        col = split_props(body)
        menu(col, "Kind", "FRESING_MT_supports_kind", SU.E.TITLES[kind])
        if beam:
            menu(col, "Beam", "FRESING_MT_supports_section", own_.get("section", "By itself"))
        if kind == "tower":
            menu(col, "Tower for", "FRESING_MT_supports_tower", f"{size.get('tonnes', 127)} t")
        else:
            menu(col, "Made of", "FRESING_MT_supports_body", SU.M.BODIES[size.get("body", "steel")].label)
        if not beam:
            menu(col, "Under the load", "FRESING_MT_supports_top", SU.M.TOPS[size.get("top", "timber")].label)
        menu(col, "Paint", "FRESING_MT_supports_paint", dict(PAINTS).get(own_.get("colour"), "As all supports"))
        now = context.scene.fresing.vehicle_support.now
        for key, label, _lo, _hi in SU.E.SIZES[kind]:
            col.prop(now, key, text=label)
        col.prop(now, "x")
        col.prop(now, "y")
        col.prop(now, "turn")
        body.operator("fresing.supports_auto", icon="LOOP_BACK")

    def every(self, box, top, text):
        head, body = box.panel("fr_supports_all", default_closed=True)
        head.label(text="All supports")
        if body is None:
            return
        col = split_props(body)
        menu(col, "Made of", "FRESING_MT_supports_all_body", SU.M.BODIES[text.get("body", "steel")].label)
        menu(col, "Under the load", "FRESING_MT_supports_all_top", SU.M.TOPS[text.get("top", "timber")].label)
        menu(col, "Paint", "FRESING_MT_supports_all_paint", dict(PAINTS).get(text.get("colour"), "Blue"))
        from . import condition
        menu(col, "Condition", "FRESING_MT_supports_condition", {"NEW": "New", "SLIGHT": "Slightly worn", "WORN": "Worn out"}[condition.level_of(top)])
        col.prop(bpy.context.scene.fresing.vehicle_support, "tags")
        body.operator("fresing.supports_auto", text="All automatic again", icon="LOOP_BACK").every = True


def menu(col, label, idname, text):
    """A choice in the row's right half, as a setting shows it."""
    row = col.split(factor=.4, align=True)
    left = row.row()
    left.alignment = "RIGHT"
    left.label(text=label)
    row.menu(idname, text=text)


CLASSES = (FRESING_MT_supports_load, FRESING_MT_supports_add, FRESING_MT_supports_kind, FRESING_MT_supports_body, FRESING_MT_supports_top, FRESING_MT_supports_section, FRESING_MT_supports_tower,
           FRESING_MT_supports_paint, FRESING_MT_supports_all_body, FRESING_MT_supports_all_top, FRESING_MT_supports_all_paint, FRESING_MT_supports_condition)
PANELS = (FRESING_PT_vehicle_supports,)
