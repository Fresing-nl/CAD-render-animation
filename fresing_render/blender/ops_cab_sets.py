"""Full interiors on the vehicle page. Only the existing Place and Change buttons edit the project."""
from pathlib import Path
import textwrap

import bpy
from bpy.props import StringProperty, FloatVectorProperty, IntProperty

from ..core import brand, ral
from ..core.vehicles import cab_sets as C, paint, spec, page as PG
from ..core.vehicles.looks.cab_materials import linear
from . import ops_vehicles as O, ops_truck_page as T, vehicle_pictures as VP


def _step(_wm):
    return C.current_step(O.page().sp) if O.page() else 1


def _set_step(_wm, step):
    if O.page():
        O.page().interior(step=step)
        O.ready()


def colour(path):
    def get(_wm):
        sp = O.page().sp if O.page() else {}
        palette = C.palette(sp)
        if path in C.COLOURS:
            return linear(palette[C.COLOURS.index(path)])
        return linear(C.piece_palette(sp, slot)[index])

    def put(_wm, rgb):
        if O.page():
            O.page().choose(path, ral.rgb_to_hex([brand.linear_to_srgb(c) for c in rgb]))
            O.ready()

    if path in C.COLOURS:
        slot, index = "", C.COLOURS.index(path)
    else:
        slot, index = next((s, i) for s in C.CHANNELS for k, i in C.swatches(s) if k == path)
    return FloatVectorProperty(name=C.COLOURS[index][4:].capitalize(), size=3, subtype="COLOR", min=0., max=1.,
                               description="Pick a trim colour. Your choice stays when you move the refit slider",
                               get=get, set=put)


def declare():
    wm = bpy.types.WindowManager
    wm.fr_v_refit = IntProperty(name="Refit", min=1, max=5, get=_step, set=_set_step,
                                description="Move from the factory trim to a full rebuild. Keep your hand-picked pieces")
    O.NUMBERS["fr_v_refit"] = True


def preview(key):
    if bpy.app.background:
        return 0
    import bpy.utils.previews as previews
    if VP.S["coll"] is None:
        VP.S["coll"] = previews.new()
    coll = VP.S["coll"]
    name = "interior_"+key
    if name not in coll:
        path = Path(__file__).resolve().parents[1]/"data"/"cab_sets"/(key+".jpg")
        if not path.exists():
            return 0
        coll.load(name, str(path), "IMAGE")
    return coll[name].icon_id


class FRESING_OT_cab_interior(O._Page, bpy.types.Operator):
    """Fit the interior to this cab. See what changed below the pictures and adjust any part under More"""
    bl_idname = "fresing.cab_interior"
    bl_label = "Interior"

    action: StringProperty(default="set", options={"HIDDEN", "SKIP_SAVE"})
    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        return {"random": "Vary the upholstery and the arrangement. Keep the style, colours and hand-picked parts. Use invented names",
                "saved": "Take just the inside of this saved truck, without any typed names. Your truck keeps its size and steering side",
                "wear": "Set the truck’s wear without moving the dirt slider or changing the interior",
                "material": "Use this finish on all the parts that take it. You can still change each one separately",
                "sewing": "Use this stitch pattern on all the inserts that take it",
                "reset": "Start over with the selected interior. Release your hand-picked pieces and colours, keeping accessories"}.get(
                    properties.action, cls.__doc__)

    def execute(self, context):
        p = O.page()
        if not spec.is_full(p.sp):
            return {"CANCELLED"}
        if self.action == "saved":
            saved = next((r.sp for r in T.rows() if r.path == self.key), None)
            if not saved:
                p.said = ["That saved truck is no longer available."]
            else:
                p.interior(saved=saved)
        elif self.action == "random":
            p.interior(seed=O._new_seed())
        elif self.action == "reset":
            p.interior(reset=True)
        elif self.action == "wear":
            p.set_paint(wear=self.key)
        elif self.action in ("material", "sewing"):
            picks = C.finishes(p.sp, self.action).get(self.key)
            if picks:
                p._set({**picks[1], "cab_manual": C.pin(p.sp, picks[1])})
        else:
            p.interior(self.key)
        return self.done()


def button(row, text, action, key="", on=False):
    op = row.operator("fresing.cab_interior", text=text, depress=on)
    op.action, op.key = action, key


class FRESING_MT_cab_saved(bpy.types.Menu):
    bl_label = "Use saved interior"
    bl_description = "Choose a truck from Save as mine. Only its interior comes over"

    def draw(self, context):
        trucks = [r for r in T.rows() if r.sp and r.sp.get("kind") == "truck" and r.sp.get("cab_interior")]
        for row in trucks:
            button(self.layout, row.name, "saved", row.path)
        if not trucks:
            self.layout.label(text="Choose an interior and press Save as mine… first")


class FRESING_MT_cab_finish(bpy.types.Menu):
    bl_label = "Cab finish"
    bl_description = "Choose a finish for every piece that can take it"

    def draw(self, context):
        kind = context.fr_cab_kind
        for key, (title, fields) in sorted(C.finishes(O.page().sp, kind).items()):
            button(self.layout, f"{title} ({len(fields)})", kind, key)


class FRESING_MT_cab_piece(bpy.types.Menu):
    bl_label = "Choose a fitting"
    bl_description = "Choose a piece or its finish. Hover over a grey choice to see what would have to change"

    def draw(self, context):
        p, name = O.page(), context.fr_vpath
        f = spec.field_of(p.sp, name)
        for option in f.options:
            row = self.layout.row()
            row.enabled = not p.why_not(name, option.id)
            op = row.operator("fresing.veh_set", text=option.label, depress=p.sp.get(name) == option.id)
            op.path, op.value = name, option.id


CLASSES = (FRESING_OT_cab_interior, FRESING_MT_cab_saved, FRESING_MT_cab_finish, FRESING_MT_cab_piece)


def draw(layout, context, p, fs):
    from .ui import fold
    from .ui_vehicles import field_row, _menu, _pictures
    sp = p.sp
    wm = context.window_manager
    key = sp.get("cab_interior")
    title = C.STEPS[C.current_step(sp)-1] if key in C.SETS else "Choose an interior"
    layout.prop(wm, "fr_v_refit", text=title, slider=True)
    grid = layout.grid_flow(row_major=True, columns=5, even_columns=True, align=True)
    for k, style in C.SETS.items():
        cell = grid.column(align=True)
        icon = preview(k)
        if icon:
            cell.template_icon(icon_value=icon, scale=3.6)
        button(cell, style.title, "set", k, key == k)
    row = layout.row(align=True)
    for k in C.COLOURS[:3]:
        col = row.column(align=True)
        col.label(text=k[4:].capitalize())
        col.prop(wm, O.prop_of(k), text="")
    body = fold(layout, "fr_cab_more", "More", state="Materials, parts and personal things")
    if body is not None:
        row = body.row(align=True)
        button(row, "Random in this style", "random")
        button(row, "Reset hand picks", "reset")
        row = body.row(align=True)
        row.operator("fresing.veh_save", icon="FILE_TICK")
        row.menu("FRESING_MT_cab_saved")
        row = body.row(align=True)
        for kind, title in (("material", "Material for all"), ("sewing", "Stitch pattern")):
            cell = row.row(align=True)
            cell.context_string_set("fr_cab_kind", kind)
            cell.menu("FRESING_MT_cab_finish", text=title)
        row = body.row(align=True)
        row.label(text="Thread")
        row.prop(wm, O.prop_of("cab_thread"), text="")
        op = row.operator("fresing.veh_set", text="Use accent")
        op.path, op.act = "cab_thread", "AUTO"
        for f in fs:
            if f.id in C.ACCESSORIES:
                field_row(body, sp, f)
        row = body.row(align=True)
        for k in ("washed", "worn", "faded"):
            button(row, paint.WEAR[k][0], "wear", k, sp["paint"].get("wear") == k)
        body.prop(wm, "fr_v_dirt", slider=True)
        for f in fs:
            if f.id in C.META + C.ACCESSORIES + C.COLOURS or f.id.endswith("_dye"):
                continue
            if f.sort != "one":
                field_row(body, sp, f)
                continue
            row = body.row(align=True)
            row.label(text=f.label)
            _menu(row, f.id, PG.label(f, sp.get(f.id)) or "Standard", menu="FRESING_MT_cab_piece")
            _pictures(row, f.id, "")
            if f.id in C.CHANNELS and sp.get(f.id) not in (None, "standard"):
                colours = body.row(align=True)
                for path, i in C.swatches(f.id):
                    cell = colours.row(align=True)
                    cell.label(text=C.COLOURS[i][4:].capitalize())
                    cell.prop(wm, O.prop_of(path), text="")
                    if sp.get(path):
                        op = cell.operator("fresing.veh_set", text="", icon="LOOP_BACK")
                        op.path, op.act = path, "AUTO"
    for line in p.said:
        for text in textwrap.wrap(line, 62):
            layout.label(text=text, icon="INFO")
