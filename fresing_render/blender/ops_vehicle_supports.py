"""Buttons of 4 Motion > Carry my model (task 0889d). The work: ``vehicle_supports.py``."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty

from . import hover, vehicle_supports as SU
from .vehicle_supports_settings import BODIES, HOWS

LOADS = [("ship_section", "Ship section", "", 0), ("monopile", "Monopile", "", 1), ("transition_piece", "Transition piece", "", 2), ("jacket_foot", "Jacket foot", "", 3),
         ("transformer", "Transformer", "", 4), ("column", "Refinery column", "", 5), ("bridge_beam", "Bridge beam", "", 6), ("tunnel_head", "Tunnel machine head", "", 7), ("separator", "Separator", "", 8)]
PIECES = [("stool", "Stool", "A steel stool with timber or rubber on top. Low down it is a stack of timber", 0), ("tower", "Jacking tower", "Steel frames stacked on four feet, for a load that stands high", 1),
          ("cross", "Beam across", "A steel beam across the bed with its stools", 2), ("saddle", "Saddle", "A curved bed under a tube", 3), ("stairs", "Steps", "Steps up to the bed, on the side you click", 4),
          ("chain", "Chain", "A chain with its tensioner from the nearest eye up to the load", 5), ("wire", "Wire", "A steel wire with its turnbuckle, higher up on the load", 6),
          ("cradle", "Cradle", "Two slanting pads under a tube", 7), ("trestle", "Trestle", "Four legs with two bars", 8), ("along", "Beam along", "A beam along the bed", 9)]
ORDER = ("stool", "cross", "along", "saddle", "cradle", "trestle", "tower", "stairs", "chain", "wire")
KINDS = [(k, t, "", n) for n, (k, t) in enumerate((("stool", "Stool"), ("cross", "Beam across"), ("along", "Beam along"), ("saddle", "Saddle"), ("cradle", "Cradle"), ("trestle", "Trestle"), ("tower", "Jacking tower")))]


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
    """Puts the selected model on a heavy transporter: beams and stools (saddles for a tube) under its strong low faces, lines enough for its weight, chains to hold it. The model is only lifted; Take it off puts it back. With a transporter selected as well, that one carries it. Pressed again, transporter and supports come anew; the supports you placed or changed stay"""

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
    """Adds one piece where you click: on the bed, on a beam or on the part of the load it is to hold; beside the load for a chain. It is made as high as it has to be"""

    bl_idname = "fresing.supports_add"
    bl_label = "Add a piece"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Piece", items=PIECES, options={"SKIP_SAVE"}, description="What is added")

    @classmethod
    def description(cls, context, properties):
        return next(p[2] for p in PIECES if p[0] == properties.kind) + ". Click where it goes"

    def invoke(self, context, event):
        self.top = SU.current(context).name
        if context.window is None or not any(a.type == "VIEW_3D" for a in context.window.screen.areas):
            return {"CANCELLED"}
        context.window.cursor_modal_set("CROSSHAIR")
        context.workspace.status_text_set("Click where it goes: on the bed, or on the part it is to stand under. Esc: stop")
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
            spot = spot_under(context, event, context.scene.objects.get(self.top), self.kind not in ("chain", "wire", "stairs"))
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


def spot_under(context, event, top, load=False):
    """(x, y) on the bed under the mouse, or None: not over a 3D view. The ray stops at the bed's own top, whatever lies in front of it; ``load``: at the load, when that is hit."""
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
        if load:
            hit = context.scene.ray_cast(context.evaluated_depsgraph_get(), a, d)
            if hit[0] and SU.top_of(hit[4]) == top and SU.PIECE not in hit[4] and SU.TIE not in hit[4]:
                p = inv @ hit[1]
                return float(p.x), float(p.y)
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
    """Press it after you moved or changed the model: every support gets the height it needs where it stands now, every chain is drawn anew. Under another model or weight the automatic supports are placed anew; yours stay"""

    bl_idname = "fresing.supports_fit"
    bl_label = "Fit again"

    def execute(self, context):
        top = SU.current(context)
        if self.tried(lambda: SU.fit(context.scene, top) or True) is None:
            return {"CANCELLED"}
        self.say(top, "Every support reaches the load")
        return {"FINISHED"}


def _bed_point(context, event, top, z):
    """(x, y) under the mouse at one height above the ground of the transporter, or None."""
    from bpy_extras import view3d_utils
    for area in context.window.screen.areas:
        if area.type != "VIEW_3D" or not (area.x <= event.mouse_x < area.x + area.width and area.y <= event.mouse_y < area.y + area.height):
            continue
        region = next(r for r in area.regions if r.type == "WINDOW")
        at, rv = (event.mouse_x - region.x, event.mouse_y - region.y), area.spaces.active.region_3d
        inv = top.matrix_world.inverted()
        a, d = inv @ view3d_utils.region_2d_to_origin_3d(region, rv, at), inv.to_3x3() @ view3d_utils.region_2d_to_vector_3d(region, rv, at)
        t = (z - a.z) / d.z if abs(d.z) > .02 else -1.0
        if t <= 0:
            return None
        p = a + d * t
        return float(p.x), float(p.y)
    return None


class _Mine(_Op):
    """For the selected supports."""

    @classmethod
    def poll(cls, context):
        if not picked(context)[1]:
            cls.poll_message_set("Click a support in the view first, or in the list")
            return False
        return True


def picked(context) -> tuple:
    """(the supports' empty, the selected supports that stand under one load)."""
    obs = [o for o in getattr(context, "selected_objects", []) if SU.PIECE in o and o.parent is not None]
    act = context.active_object if context.active_object in obs else (obs[0] if obs else None)
    top = act.parent if act is not None else None
    return top, SU.chosen(top, obs) if top is not None and SU.TEXT in top else []


def by_key(context, mode: str) -> bool:
    """G or R over the view with nothing but supports selected: they move as the button does it, their height follows. True when it began."""
    sel = context.selected_objects
    if mode not in ("TRANSLATE", "ROTATE") or not sel or not all(SU.PIECE in o for o in sel) or len(picked(context)[1]) != len(sel):
        return False
    try:
        return bpy.ops.fresing.supports_move("INVOKE_DEFAULT", turning=mode == "ROTATE") == {"RUNNING_MODAL"}
    except RuntimeError:
        return False


class FRESING_OT_supports_move(_Mine, bpy.types.Operator):
    """The selected supports follow the mouse over the bed, each as high as it has to be under the load all the way. X or Y: only along or only across. Click: done, Esc: back. The key G does the same, R turns. Stools on a beam go along with it"""

    bl_idname = "fresing.supports_move"
    bl_label = "Move"

    dx: FloatProperty(name="Along the bed", unit="LENGTH", options={"SKIP_SAVE"}, description="How far it moves along the bed; + is to the front")
    dy: FloatProperty(name="Across the bed", unit="LENGTH", options={"SKIP_SAVE"}, description="How far it moves across the bed; + is to the left side")
    turn: FloatProperty(name="Turn", unit="ROTATION", options={"SKIP_SAVE"}, description="How far it turns, seen from above")
    turning: BoolProperty(options={"SKIP_SAVE", "HIDDEN"}, description="The mouse turns it")
    copy: BoolProperty(options={"SKIP_SAVE", "HIDDEN"}, description="Move a copy")

    @classmethod
    def description(cls, context, properties):
        if properties.copy:
            return "The same supports once more; the copies follow the mouse. Click: done, Esc: no copy"
        if properties.turning:
            return "The mouse turns the selected supports round their middle. Ctrl: steps of 15 degrees. Click: done, Esc: back. The key R does the same"
        return cls.__doc__

    def _begin(self, context):
        top, obs = picked(context)
        new = SU.copy_pieces(context.scene, top, obs) if self.copy else []
        if new:
            _pick(context, new[0])
            for o in new:
                o.select_set(True)
        self._pull = SU.Pull(context.scene, top, new or obs, new)
        self._top, self._was = top.name, [o.name for o in obs]
        return top

    def execute(self, context):
        got = self.tried(lambda: self._begin(context))
        if got is None:
            return {"CANCELLED"}
        self._pull.to(self.dx, self.dy, self.turn)
        self._pull.done()
        self.say(got, "Moved")
        return {"FINISHED"}

    def invoke(self, context, event):
        if context.window is None or not any(a.type == "VIEW_3D" for a in context.window.screen.areas):
            return self.execute(context)
        top = self.tried(lambda: self._begin(context))
        if top is None:
            return {"CANCELLED"}
        self._z = sum(q.piece.at[2] for q in self._pull.start if q.key.name in self._pull.names) / max(1, len(self._pull.names))
        self._from, self._hold = _bed_point(context, event, top, self._z), ""
        self.dx = self.dy = self.turn = 0.0
        context.window.cursor_modal_set("SCROLL_XY" if not self.turning else "MOVE_X")
        self._words(context)
        hover.watch(self)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _words(self, context):
        from ..core import units_text as ut
        import math
        how = f"Turned {math.degrees(self.turn):.0f}°" if self.turning else f"{ut.m(self.dx, 2)} along, {ut.m(self.dy, 2)} across"
        more = "Ctrl: steps of 15°" if self.turning else "X: only along, Y: only across"
        context.workspace.status_text_set(f"{how}.   {more}.   Click: done, Esc: back")

    def _end(self, context, how):
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)
        self._pull = None
        return how

    def _back(self, context):
        self._pull.back()
        for n in self._was:
            ob = context.scene.objects.get(n)
            if ob is not None:
                ob.select_set(True)
                context.view_layer.objects.active = ob

    def modal(self, context, event):
        import math
        asked = hover.undo_asked(self, event)
        if asked == "done":
            return self._end(context, hover.passed(asked))
        if asked or event.value == "PRESS" and event.type in {"ESC", "RIGHTMOUSE"}:
            self._back(context)
            return self._end(context, hover.passed(asked) if asked else {"CANCELLED"})
        top = context.scene.objects.get(self._top)
        if top is None:
            return self._end(context, {"CANCELLED"})
        if event.value == "PRESS" and event.type in {"X", "Y"} and not self.turning:
            self._hold = "" if self._hold == event.type else event.type
        elif event.value == "PRESS" and event.type in {"LEFTMOUSE", "RET", "NUMPAD_ENTER"}:
            self._pull.done()
            self.say(top, "Turned" if self.turning else "Moved")
            return self._end(context, {"FINISHED"})
        elif event.type != "MOUSEMOVE":
            return {"PASS_THROUGH"} if event.type in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE"} else {"RUNNING_MODAL"}
        p = _bed_point(context, event, top, self._z)
        if p is None:
            return {"RUNNING_MODAL"}
        self._from = self._from or p
        if self.turning:
            c = self._pull.about
            t = math.atan2(p[1] - c[1], p[0] - c[0]) - math.atan2(self._from[1] - c[1], self._from[0] - c[0])
            t = (t + math.pi) % (2 * math.pi) - math.pi
            self.turn = round(t / math.radians(15)) * math.radians(15) if event.ctrl else t
        else:
            self.dx = 0.0 if self._hold == "Y" else p[0] - self._from[0]
            self.dy = 0.0 if self._hold == "X" else p[1] - self._from[1]
        self._pull.to(self.dx, self.dy, self.turn)
        self._words(context)
        for a in context.window.screen.areas:
            if a.type == "VIEW_3D":
                a.tag_redraw()
        return {"RUNNING_MODAL"}


class FRESING_OT_supports_quarter(_Mine, bpy.types.Operator):
    """Turns each selected support by a quarter where it stands"""

    bl_idname = "fresing.supports_quarter"
    bl_label = "Turn by 90°"

    def execute(self, context):
        import json
        import math
        top, obs = picked(context)
        for ob in obs:
            t = json.loads(ob[SU.PIECE]).get("turn", 0.0) + math.pi / 2
            if self.tried(lambda ob=ob, t=t: SU.set_one(context.scene, top, [ob], turn=(t + math.pi) % (2 * math.pi) - math.pi) or True) is None:
                return {"CANCELLED"}
        self.say(top, "Turned")
        return {"FINISHED"}


SETS = {"kind": "Kind", "body": "Made of", "top": "Under the load", "section": "Beam", "colour": "Paint"}


class FRESING_OT_supports_set(_Mine, bpy.types.Operator):
    """Changes the selected supports only. They are yours from then on: no button of the app changes them back"""

    bl_idname = "fresing.supports_set"
    bl_label = "Change these supports"

    what: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="What is changed")
    value: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="To what; nothing: by itself")

    @classmethod
    def description(cls, context, properties):
        if properties.what == "body" and properties.value in SU.M.BODIES:
            b = SU.M.BODIES[properties.value]
            return f"{next(q[2] for q in BODIES if q[0] == properties.value)}. {b.kg:.0f} kg a cubic metre ({b.kg_from}); reckoned with {b.press:g} N/mm² ({b.press_from})"
        if properties.what == "top" and properties.value in SU.M.TOPS and properties.value != "none":
            t = SU.M.TOPS[properties.value]
            return f"{t.label} between the support and the load. It may be pressed with {t.press:g} N/mm² ({t.source})"
        return cls.__doc__

    def execute(self, context):
        top, obs = picked(context)
        said = self.tried(lambda: SU.set_one(context.scene, top, obs, **{self.what: self.value or None}))
        if said is None:
            return {"CANCELLED"}
        if said:
            self.report({"WARNING"}, ". ".join(said))
        else:
            self.say(top, "Changed")
        return {"FINISHED"}


class FRESING_OT_supports_all(_Op, bpy.types.Operator):
    """Changes every support under this load, also those that have a material of their own"""

    bl_idname = "fresing.supports_all"
    bl_label = "All supports"

    what: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="What is changed")
    value: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="To what")

    def execute(self, context):
        scene, top = context.scene, SU.current(context)
        if self.what == "condition":
            from . import condition
            condition.set_machine(scene, top, self.value)
            return {"FINISHED"}
        said = self.tried(lambda: SU.set_all(scene, top, **{self.what: self.value}))
        if said is None:
            return {"CANCELLED"}
        self.say(top, ". ".join(said) or "All supports changed")
        return {"FINISHED"}


class FRESING_OT_supports_auto(_Op, bpy.types.Operator):
    """The app's own proposal again: place, height, sizes and materials. For one: it goes back where the app had put it. For all: also the ones you added go, and the ones you took away come back"""

    bl_idname = "fresing.supports_auto"
    bl_label = "Automatic again"

    every: BoolProperty(name="All of them", options={"SKIP_SAVE"}, description="Every support, not only the selected ones")

    def execute(self, context):
        top, obs = picked(context)
        if self.every or not obs:
            top, obs = SU.current(context), None
        said = self.tried(lambda: SU.automatic(context.scene, top, obs))
        if said is None:
            return {"CANCELLED"}
        if said:
            self.report({"INFO"}, said[0])
        else:
            self.say(top, "All supports are the app's own again" if obs is None else "Back where the app had put it")
        return {"FINISHED"}


class FRESING_OT_supports_pick(bpy.types.Operator):
    """Selects this support in the view. With Shift: as well as the others, to move them together"""

    bl_idname = "fresing.supports_pick"
    bl_label = "Select this support"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="Its object")
    more: BoolProperty(options={"SKIP_SAVE", "HIDDEN"}, description="Keep the others selected")

    def invoke(self, context, event):
        self.more = event.shift
        return self.execute(context)

    def execute(self, context):
        ob = context.scene.objects.get(self.name)
        if ob is None:
            return {"CANCELLED"}
        if self.more:
            for o in context.selected_objects:
                if SU.PIECE not in o:
                    o.select_set(False)
            on = not ob.select_get()
            ob.select_set(on)
            if on:
                context.view_layer.objects.active = ob
        else:
            _pick(context, ob)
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
           FRESING_OT_supports_off, FRESING_OT_supports_move, FRESING_OT_supports_quarter, FRESING_OT_supports_set, FRESING_OT_supports_all, FRESING_OT_supports_auto, FRESING_OT_supports_pick)
