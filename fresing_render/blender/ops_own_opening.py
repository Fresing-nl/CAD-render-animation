"""1046c. Inspect, then copy a project mesh or reuse a fitting from this PC."""
from __future__ import annotations

import json
from pathlib import Path
import re
import uuid

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty
import numpy as np

from ..core import own_opening as own
from ..core.building import BuildingError
from . import compat, maker_blocks as blocks, maker_workshop as mw, maker_window


def shelf():
    return Path(bpy.utils.user_resource("CONFIG", path="Fresing fittings", create=True))


def read(item):
    if not re.fullmatch(r"[a-f0-9]{32}", item):
        raise BuildingError("Choose a saved fitting on this PC.")
    path = shelf() / (item+".json")
    if path.stat().st_size > 12_000_000:
        raise BuildingError("This saved fitting is too large.")
    return own.checked(json.loads(path.read_text(encoding="utf-8")))


def save(p, name):
    item = uuid.uuid4().hex
    with (shelf() / (item+".json")).open("x", encoding="utf-8") as f:
        json.dump(dict(p, name=name[:60]), f, allow_nan=False, separators=(",", ":"))
    return item


def capture(context):
    mk = context.scene.fresing.maker
    if mk.fitting_file:
        return read(mk.fitting_file)
    ob = context.scene.objects.get(mk.fitting_source)
    if not ob or ob.type != "MESH" or blocks.BODY in ob:
        raise BuildingError("Choose an upright mesh or an imported STEP part first.")
    ev = ob.evaluated_get(context.evaluated_depsgraph_get())
    me = ev.data
    if not 0 < len(me.loop_triangles) <= own.LIMIT:
        raise BuildingError("Pick a part with 1 to 20,000 triangles.")
    matrix = ev.matrix_world.to_3x3()
    v = [tuple(matrix @ a.co) for a in me.vertices]
    t = [list(f.vertices) for f in me.loop_triangles]
    if matrix.determinant() < 0:
        t = [row[::-1] for row in t]
    palette = {}
    for i, slot in enumerate(ev.material_slots):
        if slot.material:
            rgb = np.clip(slot.material.diffuse_color[:3], 0, 1)
            palette[i] = "#" + "".join(f"{round(c**(1/2.2)*255):02x}" for c in rgb)
            if slot.material.diffuse_color[3] < .95:
                palette[i] += "g"
    colours = [palette.get(f.material_index, "#b3b0a7") for f in me.loop_triangles]
    return own.capture(mk.fitting_kind, v, t, colours, mk.fitting_front, mk.fitting_edge/1000, mk.fitting_grow)


def block_fit(scene, p, clear=False):
    mk = scene.fresing.maker
    ob, side, slot = blocks.picked(scene), mk.block_side, mk.fitting_slot
    if not ob or not side or (mk.fitting_scope == "one" and not slot):
        raise BuildingError("Use Pick side and click the opening first.")
    data = blocks.read(ob)
    style = data["edits"].get(side)
    if style not in blocks.bb.ST.ids():
        style = data["blocks"][int(side.split(".")[0])].get("style", data["style"])
    key = mk.fitting_scope+":"+dict(one=slot, floor=side, side=side.rsplit(".", 1)[0], style=style)[mk.fitting_scope]
    rules = data.setdefault("fittings", {}).setdefault(key, {})
    if clear:
        if not rules:
            raise BuildingError("There is no personal choice at this level.")
        del data["fittings"][key]
    else:
        rules[p["kind"]] = p
    _, notes = blocks.build(scene, data, ob, require=None if clear else (key, p["kind"]))
    blocks.choose(scene, ob, side, slot)
    return " ".join(notes)


def _changed(mk, context):
    mk.fitting_info = ""


def _choices(keys):
    return [(k, k.capitalize(), "Use "+k) for k in keys]


MAKER_PROPS = {
    "fitting_more": BoolProperty(name="My own window or door", description="Show how to copy a fitting to the picked building"),
    "fitting_slot": StringProperty(name="Opening", description="The opening last picked in Outdoor"),
    "fitting_source": StringProperty(update=_changed, name="Object", description="Choose one upright mesh in the project, including an imported STEP part"),
    "fitting_file": StringProperty(name="Saved copy", description="Use a fitting kept on this PC"),
    "fitting_name": StringProperty(name="Name", description="Give the copy on this PC a name for your next project"),
    "fitting_kind": EnumProperty(update=_changed, name="Use as", items=_choices(own.KINDS), description="Tell the building what the picked part is"),
    "fitting_front": EnumProperty(update=_changed, name="Front", items=_choices(("auto", *own.FRONTS)),
                                  description="Face this side out of the wall. Auto takes the thinner horizontal direction"),
    "fitting_grow": EnumProperty(update=_changed, name="Stretch", items=_choices(("fixed", "width", "height", "both")),
                                 description="Let the middle follow the opening in the chosen directions. Fixed moves the wall instead"),
    "fitting_edge": FloatProperty(update=_changed, name="Keep edges (mm)", default=75, min=0, max=1000,
                                 description="Keep this much frame at either end unchanged when stretching the middle"),
    "fitting_scope": EnumProperty(name="Where", description="Choose how much of this building uses this part",
                                items=[("one", "One opening", "Change only the opening you clicked"),
                                       ("floor", "One storey", "Change this row of the picked side"),
                                       ("side", "One side", "Use all matching openings on the picked side"),
                                       ("style", "This style here", "Use this style with your part on this building only")]),
    "fitting_info": StringProperty(name="Size", description="Read the width, height, depth and front before fitting"),
}


class FRESING_OT_own_opening(bpy.types.Operator):
    """Check or copy a personal part. The shared style and source stay as they are"""

    bl_idname = "fresing.own_opening"
    bl_label = "My own fitting"
    bl_options = {"UNDO", "INTERNAL"}
    action: StringProperty(description="Choose what to do with the part")
    item: StringProperty(description="Choose a fitting saved on this PC")
    workshop: BoolProperty(description="Fit this part in the Workshop")

    @classmethod
    def description(cls, context, props):
        return {"read": "Read the size and front of this part before fitting it",
                "save": "Keep a separate copy on this PC for other projects. Undo does not remove that file",
                "load": "Use this saved copy and show its size",
                "object": "Choose a project object again",
                "fit": "Put this copy into matching openings of this building. Undo puts the old ones back",
                "clear": "Remove your choices at this scope and show what was there before"}.get(props.action, cls.__doc__)

    def execute(self, context):
        scene = context.scene
        mk = scene.fresing.maker
        try:
            if compat.blocked(scene) or mw.locked(scene):
                raise BuildingError("This project is locked.")
            msg = ""
            if self.action == "object":
                mk.fitting_file = mk.fitting_info = ""
            elif self.action == "clear":
                msg = apply_part(scene, None, self.workshop, True)
            else:
                p = read(self.item) if self.action == "load" else capture(context)
                w, depth, h = p["size"]
                if self.action == "load":
                    mk.fitting_file = self.item
                    mk.fitting_name = p.get("name", p["kind"])
                if self.action == "save":
                    save(p, mk.fitting_name.strip() or mk.fitting_source or p["kind"])
                    msg = "Saved on this PC."
                if self.action == "fit":
                    msg = apply_part(scene, p, self.workshop, False)
                mk.fitting_info = f'{p["kind"].title()}  {w:.2f} × {h:.2f} m · {depth*1000:.0f} mm deep · {p["front"]}'
            self.report({"INFO"}, msg or mk.fitting_info or "Choose a project object.")
            maker_window.redraw()
            return {"FINISHED"}
        except (ValueError, KeyError, TypeError, RuntimeError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}


def apply_part(scene, p, workshop, clear):
    if workshop:
        from . import own_workshop
        return own_workshop.apply(scene, p, clear)
    return block_fit(scene, p, clear)


class FRESING_MT_own_opening(bpy.types.Menu):
    bl_idname = "FRESING_MT_own_opening"
    bl_label = "Saved fittings"

    def draw(self, context):
        found = False
        for path in sorted(shelf().glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True):
            try:
                p = read(path.stem)
                label = f'{p["name"]} · {p["kind"]}'
            except (OSError, ValueError, TypeError, KeyError):
                continue
            op = self.layout.operator("fresing.own_opening", text=label)
            op.action, op.item = "load", path.stem
            found = True
        if not found:
            self.layout.label(text="Save a part first")


def draw(col, context, workshop=False):
    mk = context.scene.fresing.maker
    col.prop(mk, "fitting_more", toggle=True, icon="WINDOW")
    if not mk.fitting_more:
        return
    box = col.box()
    row = box.row(align=True)
    if mk.fitting_file:
        row.operator("fresing.own_opening", text="Use object").action = "object"
        row.label(text=mk.fitting_name)
    else:
        row.prop_search(mk, "fitting_source", context.scene, "objects", text="")
    row.menu("FRESING_MT_own_opening", text="Saved")
    if not mk.fitting_file:
        row = box.row(align=True)
        row.prop(mk, "fitting_kind", text="")
        row.prop(mk, "fitting_front")
        row = box.row(align=True)
        row.prop(mk, "fitting_grow")
        if mk.fitting_grow != "fixed":
            row.prop(mk, "fitting_edge", text="Edge mm")
        row = box.row(align=True)
        row.prop(mk, "fitting_name", text="")
        row.operator("fresing.own_opening", text="Save as mine").action = "save"
    box.operator("fresing.own_opening", text="Read size and front").action = "read"
    box.label(text=mk.fitting_info or "Check the size and front before fitting")
    row = box.row(align=True)
    row.prop(mk, "fitting_scope", text="")
    for action, text in (("fit", "Fit here"), ("clear", "Reset")):
        op = row.operator("fresing.own_opening", text=text)
        op.action, op.workshop = action, workshop


CLASSES = (FRESING_OT_own_opening, FRESING_MT_own_opening)
