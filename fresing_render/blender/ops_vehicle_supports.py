"""Buttons of 4 Motion > Carry my model (task 0889d). The work: ``vehicle_supports.py``."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, FloatProperty

from . import hover, vehicle_supports as SU
from .vehicle_supports_settings import HOWS

LOADS = [("ship_section", "Ship section", "", 0), ("monopile", "Monopile", "", 1), ("transition_piece", "Transition piece", "", 2), ("jacket_foot", "Jacket foot", "", 3),
         ("transformer", "Transformer", "", 4), ("column", "Refinery column", "", 5), ("bridge_beam", "Bridge beam", "", 6), ("tunnel_head", "Tunnel machine head", "", 7)]
PIECES = [("stool", "Stool", "A steel stool with timber or rubber on top. Low down it is a stack of timber", 0), ("tower", "Jacking tower", "Steel frames stacked on four feet, for a load that stands high", 1),
          ("cross", "Beam across", "A steel beam across the bed with its stools", 2), ("saddle", "Saddle", "One saddle more under a tube", 3), ("stairs", "Steps", "Steps up to the bed, on the side you click", 4),
          ("chain", "Chain", "A chain with its tensioner from the nearest eye up to the load", 5), ("wire", "Wire", "A steel wire with its turnbuckle, higher up on the load", 6)]


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if SU.current(context) is None:
            cls.poll_message_set("Carry a model first, or select one of those that are carried")
            return False
        return True

    def tried(self, fn):
        """Do it, or say in words why not."""
        try:
            return fn()
        except (ValueError, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return None

    def say(self, top, text):
        said = SU.kept(top).get("said", []) if top is not None else []
        self.report({"WARNING"} if said else {"INFO"}, ". ".join([text, *said]))


def _pick(context, ob):
    for o in context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    context.view_layer.objects.active = ob


class FRESING_OT_supports_carry(_Op, bpy.types.Operator):
    """Puts the selected model on a heavy transporter: beams and stools (saddles for a tube) under its strong low faces, lines enough for its weight, chains to hold it. The model is only lifted; Take it off puts it back. With a transporter selected as well, that one carries it"""

    bl_idname = "fresing.supports_carry"
    bl_label = "Carry my model"

    @classmethod
    def poll(cls, context):
        if context.mode != "OBJECT" or SU.target(context)[0] is None:
            cls.poll_message_set("Select your model first: a machine, a part or any thing in the view")
            return False
        return True

    def execute(self, context):
        thing, item = SU.target(context)
        top = self.tried(lambda: SU.carry(context.scene, thing, item))
        if top is None:
            return {"CANCELLED"}
        _pick(context, thing)
        self.say(top, f"'{SU.name_of(thing)}' stands on '{SU.item_of(context.scene, top).name}'")
        return {"FINISHED"}


class FRESING_OT_supports_load(bpy.types.Operator):
    """Puts a big load of the app's own in the scene, at the 3D cursor, to try a transporter with. Change its sizes afterwards in the box at the lower left"""

    bl_idname = "fresing.supports_load"
    bl_label = "A load of our own"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Load", items=LOADS, description="Which load is made")
    long: FloatProperty(name="Length", default=0.0, min=0.0, max=100.0, unit="LENGTH", options={"SKIP_SAVE"}, description="0: its usual length")
    wide: FloatProperty(name="Width or diameter", default=0.0, min=0.0, max=26.0, unit="LENGTH", options={"SKIP_SAVE"}, description="0: its usual width")
    high: FloatProperty(name="Height", default=0.0, min=0.0, max=30.0, unit="LENGTH", options={"SKIP_SAVE"}, description="0: its usual height")
    top: FloatProperty(name="Diameter above", default=0.0, min=0.0, max=9.0, unit="LENGTH", options={"SKIP_SAVE"}, description="0: its usual diameter at the top end")

    def _sizes(self) -> list:
        """(the button's setting, the load's size) of the chosen load."""
        return [("wide" if s.id == "foot" else s.id, s) for s in SU.HL.loads()[self.kind].sizes]

    def draw(self, context):
        self.layout.use_property_split = True
        self.layout.prop(self, "kind")
        for name, s in self._sizes():
            self.layout.prop(self, name, text=s.label)

    def execute(self, context):
        # (a size out of range goes to the nearest that is made)
        want = {s.id: min(max(getattr(self, name), s.low), s.high) if getattr(self, name) > 0 else s.usual for name, s in self._sizes()}
        for name, s in self._sizes():
            setattr(self, name, want[s.id])
        ob = SU.add_load(context.scene, self.kind, tuple(context.scene.cursor.location), **want)
        _pick(context, ob)
        self.report({"INFO"}, f"{ob.name}: about {SU.HL.tonnes(SU.HL.new(self.kind, **want)):.0f} t. Press Carry my model")
        return {"FINISHED"}


class FRESING_OT_supports_add(_Op, bpy.types.Operator):
    """Adds one piece where you click: on the bed or a beam for a support, beside the load for a chain. It is made as long as it has to be"""

    bl_idname = "fresing.supports_add"
    bl_label = "Add a piece"
    bl_options = {"REGISTER", "UNDO", "BLOCKING"}

    kind: EnumProperty(name="Piece", items=PIECES, options={"SKIP_SAVE"}, description="What is added")

    @classmethod
    def description(cls, context, properties):
        return next(p[2] for p in PIECES if p[0] == properties.kind) + ". Click where it goes"

    def invoke(self, context, event):
        self.top = SU.current(context).name
        if context.window is None or not any(a.type == "VIEW_3D" for a in context.window.screen.areas):
            return {"CANCELLED"}
        context.window.cursor_modal_set("CROSSHAIR")
        context.workspace.status_text_set("Click where it goes, on the bed or beside the load. Esc: stop")
        hover.watch(self)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context, how):
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)
        return how

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)
        if asked:
            return self._end(context, hover.passed(asked))
        if event.value == "PRESS" and event.type in {"ESC", "RIGHTMOUSE"}:
            return self._end(context, {"CANCELLED"})
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            spot = spot_under(context, event, context.scene.objects.get(self.top))
            if spot is None:
                return {"PASS_THROUGH"}                       # buttons in the side panel keep working
            top = context.scene.objects.get(self.top)
            out = self.tried(lambda: SU.add_piece(context.scene, top, self.kind, *spot)) if top is not None else None
            if out is None:
                return {"RUNNING_MODAL"}
            _pick(context, out[0])
            self.say(top, f"Added: {out[0].name}")
            return self._end(context, {"FINISHED"})
        return {"PASS_THROUGH"}

    def execute(self, context):
        """Without a click (a script): at the middle of the bed."""
        top = SU.current(context)
        out = self.tried(lambda: SU.add_piece(context.scene, top, self.kind, SU.kept(top)["cog"][0], 0.0))
        if not out:
            return {"CANCELLED"}
        _pick(context, out[0])
        return {"FINISHED"}


def spot_under(context, event, top):
    """(x, y) on the bed under the mouse, or None: not over a 3D view. The ray stops at the bed's own top, whatever lies in front of it."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    if top is None:
        return None
    for area in context.window.screen.areas:
        if area.type != "VIEW_3D" or not (area.x <= event.mouse_x < area.x + area.width and area.y <= event.mouse_y < area.y + area.height):
            continue
        region = next(r for r in area.regions if r.type == "WINDOW")
        if any(r.type != "WINDOW" and r.width > 1 and r.x <= event.mouse_x < r.x + r.width and r.y <= event.mouse_y < r.y + r.height for r in area.regions):
            return None
        at = (event.mouse_x - region.x, event.mouse_y - region.y)
        rv = area.spaces.active.region_3d
        a, d = view3d_utils.region_2d_to_origin_3d(region, rv, at), view3d_utils.region_2d_to_vector_3d(region, rv, at)
        item = SU.item_of(context.scene, top)
        if item is None:
            return None
        lay = SU.T.machine(item.top)[0]
        inv = top.matrix_world.inverted()
        a, d = inv @ a, inv.to_3x3() @ d
        if abs(d.z) < 1e-4:
            return None
        p = a + d * ((lay.free()[3] - a.z) / d.z)
        return (float(p.x), float(p.y)) if isinstance(p, Vector) else None
    return None


class FRESING_OT_supports_remove(bpy.types.Operator):
    """Takes the selected supports and chains away. The Delete key does the same"""

    bl_idname = "fresing.supports_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not any(SU.PIECE in o or SU.TIE in o for o in context.selected_objects):
            cls.poll_message_set("Select a stool, a beam or a chain first")
            return False
        return True

    def execute(self, context):
        n = SU.remove_pieces(context.scene, list(context.selected_objects))
        self.report({"INFO"}, f"{n} taken away")
        return {"FINISHED"}


class FRESING_OT_supports_fit(_Op, bpy.types.Operator):
    """Press it after you moved a support or the model: every stool gets the height it needs where it stands now, every chain is drawn anew"""

    bl_idname = "fresing.supports_fit"
    bl_label = "Fit again"

    def execute(self, context):
        top = SU.current(context)
        if self.tried(lambda: SU.fit(context.scene, top) or True) is None:
            return {"CANCELLED"}
        self.say(top, "Every support reaches the load")
        return {"FINISHED"}


class FRESING_OT_supports_stands(_Op, bpy.types.Operator):
    """Puts steel stands on the ground under the ends of the beams, where the film brings the transporter (without a film: where it stands). Then 'Set down and drive out' leaves the model on them"""

    bl_idname = "fresing.supports_stands"
    bl_label = "Stands to leave it on"

    def execute(self, context):
        got = self.tried(lambda: SU.stands(context.scene, SU.current(context)))
        if got is None:
            return {"CANCELLED"}
        self.report({"INFO"}, f"{len(got)} stands. Now press 'Set down and drive out' in Heavy transporters")
        return {"FINISHED"}


class FRESING_OT_supports_lash(_Op, bpy.types.Operator):
    """Ties the model down anew, in another way"""

    bl_idname = "fresing.supports_lash"
    bl_label = "Tie it down"

    how: EnumProperty(name="Tied down with", items=HOWS, options={"SKIP_SAVE"}, description="How the model is tied down on the bed")

    def execute(self, context):
        n = self.tried(lambda: SU.lash(context.scene, SU.current(context), self.how))
        if n is None:
            return {"CANCELLED"}
        if not n and self.how != "none":
            self.report({"WARNING"}, "No place was found for them: try another kind, or add a chain by a click")
        return {"FINISHED"}


class FRESING_OT_supports_off(_Op, bpy.types.Operator):
    """Puts the model back where it stood and takes its supports away. A transporter that was made for it goes too, unless it has paths of its own"""

    bl_idname = "fresing.supports_off"
    bl_label = "Take it off"

    def execute(self, context):
        note = self.tried(lambda: SU.take_off(context.scene, SU.current(context)))
        if note is None:
            return {"CANCELLED"}
        if note:
            self.report({"INFO"}, note)
        return {"FINISHED"}


CLASSES = (FRESING_OT_supports_carry, FRESING_OT_supports_load, FRESING_OT_supports_add, FRESING_OT_supports_remove, FRESING_OT_supports_fit, FRESING_OT_supports_stands, FRESING_OT_supports_lash,
           FRESING_OT_supports_off)
