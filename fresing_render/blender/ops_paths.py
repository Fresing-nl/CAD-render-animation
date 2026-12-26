"""Operators for cables and paths (4 Motion > Cables and paths, task 0078).

The work is in paths.py; here is what a button does with the selection or with a click. Three things to know:

* **A button that needs a part asks for a click.** Add cable, Add (+) under "What it touches" and the two end
  buttons start a click picker with the hover highlight (hover.py): the status bar says what to click, Esc cancels.
  Add cable skips the click when the part that is selected is named like a cable (``cable_target``).
* **The same buttons without a mouse.** Each picker also runs with ``"EXEC_DEFAULT"`` and ``part`` = the object's
  name (the test tour, the tests, scripts); the contact picker takes the clicked point in ``point`` (world).
* **A refusal changes nothing.** What paths.py refuses (``PathError``) is shown as an error with its sentence. A
  cable whose part cannot be read is taken off the list again, with the joint that was made for it.
"""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, StringProperty

from ..core import units_text as ut
from ..core.words import plural
from . import animation, flex, hover, joints, paths, route_help, second_end
from . import units_fields as UF
from .ops_flex import _name, _say, _select, clicked, selected_parts

KIND_WORDS = {"SHEAVE": "sheave", "ROLLER": "roller", "CHUTE": "chute", "BEND": "bend", "GRIP": "grip"}
FLIPS = ("SHEAVE", "CHUTE", "BEND")       # the kinds whose side can be flipped with the button
ROPE_WORDS = ("ROPE", "ROPES", "WIREROPE", "SEIL", "DRAHTSEIL", "STAHLSEIL", "STAALKABEL", "STAALDRAAD", "TROS",
              "TROSSEN", "HAWSER")        # a part named so starts with the steel wire rope look
MOTOR_SPEED = 10.0                        # m/min: the speed of a new Run motor step (a usual lay speed)
MOTOR_TIME = 5.0                          # s
_KEYS = " Esc / right-click: cancel.  Middle mouse / scroll: move the view"


# ---------------------------------------------------------------------------
# what the buttons work on
# ---------------------------------------------------------------------------

def _item(context):
    return paths.active(context.scene)


def chosen_contact(context):
    """(the chosen cable, the place of the contact chosen under "What it touches") or (cable or None, -1)."""
    item = _item(context)
    if item is None or not 0 <= item.contacts_index < len(item.contacts):
        return item, -1
    return item, item.contacts_index


def meant(context):
    """The one part the selection means: the part that was clicked (a click may select its whole subassembly),
    else the active one of the selected parts. None when no part is selected."""
    one = clicked(context)
    if one is not None:
        return one
    parts = selected_parts(context)
    return parts[0] if parts else None


def cable_target(context):
    """The part "Add cable" takes without asking for a click: the part the selection means, when its name or
    material group says cable or wire rope and it is no cable yet. None: the button asks for a click."""
    ob = meant(context)
    if ob is None:
        return None
    return ob if any(o == ob for o in paths.candidates(context.scene)) else None


def rope_named(ob) -> bool:
    """The part's name says steel wire rope (not an electric cable)."""
    words = _name(ob).upper().replace(".", " ").replace("_", " ").replace("-", " ").split()
    return any(w in ROPE_WORDS for w in words)


def add_from(scene, part, joint: str = "") -> tuple:
    """A new cable read from ``part``: (its name, the notes of the reading). ``joint``: an existing slide joint as
    its speed ('' = a new joint, task 0079: "Speed from joint"). Raises paths.PathError with a plain reason and
    leaves nothing behind then: no line in the list, no joint."""
    s = scene.fresing
    was, count = s.cables_index, len(s.cables)
    try:
        item = paths.add_cable(scene, _name(part) if part is not None else "", joint=joint)
        notes = paths.read_cad(scene, item, part)
    except Exception as exc:                      # noqa: BLE001 - nothing half made stays, whatever went wrong
        while len(s.cables) > count:
            paths.remove(scene, len(s.cables) - 1)
        s.cables_index = was
        if isinstance(exc, paths.PathError):
            raise
        import traceback
        traceback.print_exc()                     # a fault in the app: named with the part, in full on the console
        raise paths.PathError(f"'{_name(part)}' could not be read (a fault in the app: {type(exc).__name__}: "
                              f"{exc})") from exc
    item = s.cables[len(s.cables) - 1]
    if rope_named(part) and item.look != "ROPE":
        item.look = "ROPE"                        # (its update gives it a rope's lay length)
    return s.cables[len(s.cables) - 1].name, notes


def _tell(context, op, notes: list) -> None:
    """The notes of a reading: the first one is the message, the others are listed before it."""
    for note in notes[1:5]:
        op.report({"INFO"}, note)
    _say(context, op, notes[0] if notes else "Done")


def _refuse(context, op, exc) -> set:
    _say(context, op, str(exc), "ERROR")
    return {"CANCELLED"}


def _redraw(context) -> None:
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()


def add_motor_step(scene, item):
    """A Run motor step on the cable's speed joint at the end of the selected animation (a new animation when
    there is none): 10 m/min for 5 s, at a steady speed. Returns (animation, step)."""
    s = scene.fresing
    a = animation.active(scene)
    if a is None:
        name = animation.unique_name(scene)
        a = s.animations.add()
        a.name = name
        s.animations_index = len(s.animations) - 1
    start = max((animation.block_end(b) for b in a.blocks), default=0.0)
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "MOTOR", item.joint, round(start, 2), MOTOR_TIME, "LINEAR"
    b.speed_mmin = MOTOR_SPEED
    a.blocks_index = len(a.blocks) - 1
    return a, b


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        return scene is not None and hasattr(scene, "fresing") and scene.fresing.model_count > 0


class _NeedsItem(_Op):
    """A button that works on the cable chosen in the list."""

    @classmethod
    def poll(cls, context):
        return super().poll(context) and _item(context) is not None


class _NeedsOn(_NeedsItem):
    """A button that changes the path of the chosen cable: grey while that cable is switched off (it then shows
    as in the CAD file, and the panel says how to switch it on)."""

    @classmethod
    def poll(cls, context):
        return super().poll(context) and bool(_item(context).enabled)


class _NeedsContact(_NeedsOn):
    """A button that works on the contact chosen under "What it touches"."""

    @classmethod
    def poll(cls, context):
        return super().poll(context) and chosen_contact(context)[1] >= 0


class _Pick:
    """A click picker with the hover highlight. ``prompt`` is shown in the status bar, ``note`` beside the mouse,
    ``refuse`` (why this part will not do) in red; ``picked(context, part, point)`` does the work and returns the
    operator's result (``point``: where the click landed, world; None without a click)."""

    prompt = ""

    def note(self, context, ob, name: str) -> str:
        return name

    def refuse(self, context, ob) -> str:
        return ""

    def begin(self, context):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, self.prompt + " " + _KEYS, point=True,
                    note=lambda ob, name, *_a: self.note(context, ob, name),
                    refuse=lambda ob, *_a: self.refuse(context, ob))
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        from .ops_motion import over_panel
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            hover.prompt(context, "Missed the model. " + self.prompt + "  Esc: cancel")
            return {"RUNNING_MODAL"}
        ob, index, loc, normal = res
        self._face = (int(index), tuple(normal))        # (what ``picked`` may ask: the face clicked, task 0851e)
        self._end(context)
        result = self.picked(context, ob, tuple(loc))
        _redraw(context)
        return result

    def named(self):
        """The object ``part`` names (scripts, tests, the test tour), or None."""
        return bpy.data.objects.get(self.part) if self.part else None


# ---------------------------------------------------------------------------
# the list of cables
# ---------------------------------------------------------------------------

class FRESING_OT_cable_add(_Pick, _Op, bpy.types.Operator):
    """Makes a cable or wire rope run over its rollers, sheaves and chutes: the app reads its route and diameter
    from the CAD part, lays it on everything it touches and makes all of that turn with it. Click the cable in
    the 3D view first, or press this and click it then. Then give it a speed in 6 Animation"""

    bl_idname = "fresing.cable_add"
    bl_label = "Add cable"
    prompt = "Click the cable or wire rope."

    part: StringProperty(name="Part", options={"SKIP_SAVE", "HIDDEN"},
                         description="The cable's part (the name of its object). Empty: the selected part, or a "
                                     "click in the 3D view")
    joint: StringProperty(name="Speed from joint", options={"SKIP_SAVE", "HIDDEN"},
                          description="An existing slide joint as the cable's speed (metres paid out). Empty: the "
                                      "joint chosen under Speed from joint in the panel, else a new one")

    def note(self, context, ob, name):
        return f"Cable: {name}"

    def refuse(self, context, ob):
        scene = context.scene
        for it in paths.items(scene):
            if it.part == ob:
                return f"is cable '{paths.label(it)}' already"
        if any(o == ob for o in flex.flex_parts(scene)):
            return "follows the motion as a hose already"
        return ""

    def invoke(self, context, event):
        if self.part or cable_target(context) is not None:
            return self.execute(context)
        return self.begin(context)

    def execute(self, context):
        ob = self.named() if self.part else (cable_target(context) or meant(context))
        if ob is None:
            _say(context, self, f"There is no part '{self.part}'" if self.part else
                 "First click the cable in the 3D view, then press this", "WARNING")
            return {"CANCELLED"}
        return self.picked(context, ob, None)

    def picked(self, context, ob, _point):
        scene = context.scene
        joint = self.joint or scene.fresing.cable_speed
        try:
            _name_, notes = add_from(scene, ob, joint=joint)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        if joint and joint == scene.fresing.cable_speed:
            scene.fresing.cable_speed = ""           # (one cable per speed joint: the next one starts empty)
        _tell(context, self, notes)
        return {"FINISHED"}


class FRESING_OT_cable_add_all(_Op, bpy.types.Operator):
    """Looks for the parts that are named like a cable or a wire rope and adds them all at once, each read from
    its own CAD part. Parts that turn out to be something else are left as they are and named in the message. A
    cable with another name is not found: click it yourself and press Add cable"""

    bl_idname = "fresing.cable_add_all"
    bl_label = "Find cables and add all"

    def execute(self, context):
        scene = context.scene
        found = [ob.name for ob in paths.candidates(scene)]
        if not found:
            _say(context, self, "No part is named like a cable or a wire rope. Click the cable yourself, then "
                 "press Add cable", "WARNING")
            return {"CANCELLED"}
        added, refused = [], []
        for name in found:                        # by name: adding one makes joints, which re-parents parts
            ob = bpy.data.objects.get(name)
            try:
                added.append(add_from(scene, ob)[0])
            except paths.PathError as exc:
                why = str(exc)
                refused.append(why if f"'{_name(ob)}'" in why else f"'{_name(ob)}': {why}")
        left = ""
        if refused:
            left = refused[0] if len(refused) == 1 else \
                f"{plural(len(refused), 'part')} left out (the first: {refused[0]})"
        if not added:
            _say(context, self, left, "ERROR")
            return {"CANCELLED"}
        names = ", ".join(f"'{n}'" for n in added[:4]) + (" …" if len(added) > 4 else "")
        _say(context, self, f"{plural(len(added), 'cable')} added: {names}" + (f". {left}" if left else ""),
             "WARNING" if refused else "INFO")
        return {"FINISHED"}


class FRESING_OT_cable_remove(_NeedsItem, bpy.types.Operator):
    """Takes the chosen cable off the list. Its part shows exactly as in the CAD file again and the joints the
    app made for it go; joints you made yourself stay. Nothing is deleted from the model"""

    bl_idname = "fresing.cable_remove"
    bl_label = "Remove cable"

    def execute(self, context):
        scene = context.scene
        name = paths.label(_item(context))
        paths.remove(scene, scene.fresing.cables_index)
        _say(context, self, f"Cable '{name}' removed from the list: it shows as in the CAD file again")
        return {"FINISHED"}


class FRESING_OT_cable_read(_NeedsItem, bpy.types.Operator):
    """Reads the chosen cable from its CAD part again: its route, its diameter and everything it touches. Use it
    after the model was changed, or to get back a contact you removed. What you added or flipped by hand
    stays"""

    bl_idname = "fresing.cable_read"
    bl_label = "From CAD cable again"

    def execute(self, context):
        scene = context.scene
        item = _item(context)
        if item.part is None or item.part.name not in scene.objects:
            _say(context, self, f"Cable '{paths.label(item)}': its part is gone from the model. Remove it from the "
                 "list and add the cable again", "ERROR")
            return {"CANCELLED"}
        try:
            notes = paths.read_cad(scene, item, item.part)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        _tell(context, self, notes)
        return {"FINISHED"}


class FRESING_OT_cable_select(_NeedsItem, bpy.types.Operator):
    """Selects the chosen cable's part in the 3D view. So you can see which cable of the machine this line of the
    list is"""

    bl_idname = "fresing.cable_select"
    bl_label = "Select"
    bl_options = {"REGISTER"}

    def execute(self, context):
        item = _item(context)
        if not _select(context, paths.parts_of(context.scene, item)):
            _say(context, self, f"'{paths.label(item)}' is hidden or its part is gone: nothing to select", "WARNING")
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_cable_motor_step(_NeedsItem, bpy.types.Operator):
    """Adds a step 'Run motor' on this cable's speed to the selected animation: 10 m/min for 5 seconds. Then set
    the speed and the time in 6 Animation and press Build & play: the cable runs and everything it touches
    turns"""

    bl_idname = "fresing.cable_motor_step"
    bl_label = "Add a Run motor step"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item = _item(context)
        if item.a_kind == "GROUND":
            cls.poll_message_set("This cable runs because the machine drives: it needs no motor")
            return False
        return bool(item.joint) and joints.find(context.scene, item.joint) is not None

    def execute(self, context):
        scene = context.scene
        item = _item(context)
        a, b = add_motor_step(scene, item)
        _say(context, self, f"Step 'Run motor' added to animation '{a.name}': '{paths.label(item)}' runs at "
             f"{ut.old(MOTOR_SPEED / 60.0, 'speed', 'm_min', 0)} for {b.duration:.0f} s. Set it in 6 Animation, then press Build & play")
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# what the chosen cable touches
# ---------------------------------------------------------------------------

class FRESING_OT_cable_contact_add(_Pick, _NeedsOn, bpy.types.Operator):
    """Adds a part to what the cable runs over. Press this, then click the roller, sheave or chute in the 3D view,
    at the place where the cable should lie on it: the app puts it at its place along the cable and makes it
    turn with the cable. Esc cancels"""

    bl_idname = "fresing.cable_contact_add"
    bl_label = "Add what the cable touches"
    prompt = "Click a roller, sheave or chute, where the cable should lie on it."

    part: StringProperty(name="Part", options={"SKIP_SAVE", "HIDDEN"},
                         description="The roller, sheave or chute (the name of its object). Empty: a click in "
                                     "the 3D view")
    point: FloatVectorProperty(name="Point", size=3, subtype="XYZ", options={"SKIP_SAVE", "HIDDEN"},
                               description="Where on the part the cable should lie, in world coordinates. All "
                                           "zero: where the cable passes nearest")

    def note(self, context, ob, name):
        return f"Cable over {name}"

    def refuse(self, context, ob):
        item = _item(context)
        if item is not None and ob == item.part:
            return "is the cable itself: click a roller, sheave or chute"
        if ob.type != "MESH" or ob.data is None or "fr_axes" not in ob.data:
            return "has no round face: click a roller, sheave or round chute"
        return ""

    def invoke(self, context, event):
        return self.execute(context) if self.part else self.begin(context)

    def execute(self, context):
        ob = self.named()
        if ob is None:
            _say(context, self, f"There is no part '{self.part}'" if self.part else
                 "Press this in the 3D view, then click a roller, sheave or chute", "WARNING")
            return {"CANCELLED"}
        return self.picked(context, ob, tuple(self.point) if any(self.point) else None)

    def picked(self, context, ob, point):
        scene = context.scene
        try:
            at = paths.add_contact(scene, _item(context), ob, hit=point)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        item = _item(context)
        c = item.contacts[at]
        _say(context, self, f"'{c.name}' added as a {KIND_WORDS[c.kind]}: number {at + 1} of "
             f"{len(item.contacts)} along '{paths.label(item)}'")
        return {"FINISHED"}


class FRESING_OT_cable_contact_remove(_NeedsContact, bpy.types.Operator):
    """Takes the chosen part off the cable's list: the cable no longer runs over it and it stops turning with the
    cable. A joint the app made for it goes, one you made yourself stays. The app says so when the cable has no
    path without it"""

    bl_idname = "fresing.cable_contact_remove"
    bl_label = "Remove from the cable"

    def execute(self, context):
        scene = context.scene
        item, index = chosen_contact(context)
        name = item.contacts[index].name
        try:
            paths.remove_contact(scene, item, index)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        _say(context, self, f"'{name}' removed: cable '{paths.label(_item(context))}' no longer runs over it")
        return {"FINISHED"}


class FRESING_OT_cable_contact_flip(_NeedsContact, bpy.types.Operator):
    """Lays the cable round the other side of the chosen sheave, chute or bend. Use it when the app laid the
    cable over a wheel it should run under, or the other way round. The app says so when the cable cannot go
    round that side"""

    bl_idname = "fresing.cable_contact_flip"
    bl_label = "Flip side"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item, index = chosen_contact(context)
        return item.contacts[index].kind in FLIPS

    def execute(self, context):
        scene = context.scene
        item, index = chosen_contact(context)
        name = item.contacts[index].name
        if item.contacts[index].kind not in FLIPS:
            return _refuse(context, self, paths.PathError(
                f"'{name}' cannot be flipped: only a sheave, a chute or a bend has a side"))
        try:
            paths.flip_contact(scene, item, index)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        _say(context, self, f"Cable '{paths.label(_item(context))}' now goes round the other side of '{name}'")
        return {"FINISHED"}


class _MoveBase(_NeedsContact):
    step = 1

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item, index = chosen_contact(context)
        why = route_help.can_move(item, index, cls.step)
        if why:
            cls.poll_message_set(why)
        return not why

    def execute(self, context):
        item, index = chosen_contact(context)
        name = item.contacts[index].name
        try:
            at = route_help.move_contact(context.scene, item, index, self.step)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        item = _item(context)
        _say(context, self, f"'{name}' is number {at + 1} of {len(item.contacts)} along '{paths.label(item)}' now")
        return {"FINISHED"}


class FRESING_OT_cable_contact_up(_MoveBase, bpy.types.Operator):
    """The cable runs over the chosen sheave, chute or bend earlier: it goes one wheel up in the list, nearer the
    cable's start. Use it when the cable goes to and fro between two wheels because their order is wrong"""

    bl_idname = "fresing.cable_contact_up"
    bl_label = "Earlier along the cable"
    step = -1


class FRESING_OT_cable_contact_down(_MoveBase, bpy.types.Operator):
    """The cable runs over the chosen sheave, chute or bend later: it goes one wheel down in the list, nearer the
    cable's end. Use it when the cable goes to and fro between two wheels because their order is wrong"""

    bl_idname = "fresing.cable_contact_down"
    bl_label = "Later along the cable"
    step = 1


class FRESING_OT_cable_contact_turns(_NeedsContact, bpy.types.Operator):
    """Takes this chute as a sheave: it gets a joint and turns with the cable. When you clicked the frame a sheave sits in,
    the sheave takes its place in the list. For a real chute, which the cable slides over, leave it as it is"""

    bl_idname = "fresing.cable_contact_turns"
    bl_label = "It is a sheave: it turns"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item, index = chosen_contact(context)
        return item.contacts[index].kind == "CHUTE" and item.a_kind != "GROUND"

    def execute(self, context):
        item, index = chosen_contact(context)
        try:
            name = route_help.as_sheave(context.scene, item, index)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        _say(context, self, f"'{name}' is a sheave of cable '{paths.label(_item(context))}' now: it turns with it")
        return {"FINISHED"}


class FRESING_OT_cable_contact_later(_NeedsContact, bpy.types.Operator):
    """Tick it for a sheave or chute the cable does not touch in the CAD pose but reaches later (a pulley on a frame
    that tilts up into the cable): the cable then runs straight past it until it meets it, and bends round it from
    there on that side. Untick it and the cable goes round it from the start again"""

    bl_idname = "fresing.cable_contact_later"
    bl_label = "Only when the cable reaches it"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item, index = chosen_contact(context)
        return item.contacts[index].kind in paths.LATER_KINDS

    def execute(self, context):
        item, index = chosen_contact(context)
        c = item.contacts[index]
        try:
            said = paths.set_reaches_later(context.scene, item, index, not paths.reaches_later(c))
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        if said:
            _say(context, self, said)
        return {"FINISHED"}


class FRESING_OT_cable_grip_closes(_NeedsContact, bpy.types.Operator):
    """The other track's pads close on the cable, this track's stand still. A squeeze joint the app made moves to the other track's carriage"""

    bl_idname = "fresing.cable_grip_closes"
    bl_label = "Switch side"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item, index = chosen_contact(context)
        return item.contacts[index].kind == "GRIP"

    def execute(self, context):
        from . import grips
        item, index = chosen_contact(context)
        c = item.contacts[index]
        if c.kind != "GRIP":
            return _refuse(context, self, paths.PathError(f"'{c.name}' is not a grip"))
        if len(grips.track_keys(c)) != 2:
            return _refuse(context, self, paths.PathError(f"'{c.name}' has no two tracks to switch between"))
        name = c.name
        grips.switch_side(context.scene, item, c)          # (writes the contact list again)
        _say(context, self, f"The other track of '{name}' closes now")
        return {"FINISHED"}


def end_word(end: str) -> str:
    """What the panel calls an end: 'start' (A) or 'end' (B)."""
    return "start" if str(end).upper() == "A" else "end"


class FRESING_OT_cable_end(_Pick, _NeedsOn, bpy.types.Operator):
    """Fixes this end of the cable to a part: press this, then click the part in the 3D view where the end sits. The end
    goes there and moves with that part from then on. Esc cancels"""

    bl_idname = "fresing.cable_end"
    bl_label = "End on a part"

    end: EnumProperty(name="End", default="B", options={"SKIP_SAVE"},
                      description="Which end of the cable this is about",
                      items=[("A", "Start", "The start of the cable: where the paid-out cable comes from"),
                             ("B", "End", "The end of the cable: where the paid-out cable goes to")])
    free: BoolProperty(name="Free end", default=False, options={"SKIP_SAVE"},
                       description="Make it a free end that touches no part, instead of fixing it to a part")
    part: StringProperty(name="Part", options={"SKIP_SAVE", "HIDDEN"},
                         description="The part the end is fixed to (the name of its object). Empty: a click in the "
                                     "3D view")

    @classmethod
    def description(cls, context, properties):
        word = end_word(properties.end)
        if properties.free:
            return (f"Makes the cable's {word} a free end again: it touches no part and runs straight on from the "
                    f"nearest thing the cable bends round. Set how far it runs on under More, Free at {word}")
        return (f"Fixes the cable's {word} to a part: press this, then click the part in the 3D view where the {word} sits. "
                f"The {word} goes there and moves with that part from then on. Esc cancels")

    @property
    def prompt(self):
        return f"Click the part the cable's {end_word(self.end)} is fixed to, where it sits."

    def note(self, context, ob, name):
        return f"The {end_word(self.end)} moves with {name}"

    def refuse(self, context, ob):
        item = _item(context)
        return "is the cable itself: click the part its end is fixed to" if item is not None and ob == item.part \
            else ""

    def invoke(self, context, event):
        return self.execute(context) if self.free or self.part else self.begin(context)

    def execute(self, context):
        if self.free:
            return self.picked(context, None, None)
        ob = self.named()
        if ob is None:
            _say(context, self, f"There is no part '{self.part}'" if self.part else
                 "Press this in the 3D view, then click the part the end is fixed to", "WARNING")
            return {"CANCELLED"}
        return self.picked(context, ob, None)

    def picked(self, context, ob, point):
        scene = context.scene
        word = end_word(self.end)
        try:
            spot = None
            if ob is not None and point is not None:        # task 0851e: the end goes where it was clicked
                from . import drawn
                index, normal = self._face
                try:
                    spot = drawn.spot(ob, index, point, normal)
                except drawn.DrawError as exc:
                    raise paths.PathError(str(exc)) from None
            paths.set_end(scene, _item(context), self.end, ob, spot=spot)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        name = paths.label(_item(context))
        _say(context, self, f"The {word} of '{name}' is a free end again" if ob is None else
             f"The {word} of '{name}' now moves with '{_name(ob)}'")
        return {"FINISHED"}


def let_go_what(item, which: str) -> str:
    """What "Let go here" acts on, in words: 'the start', 'the end' or the contact's name."""
    w = str(which).upper()
    if w in ("A", "B"):
        return f"the {end_word(w)}"
    i = int(which)
    return f"'{item.contacts[i].name}'" if 0 <= i < len(item.contacts) else "the contact"


class FRESING_OT_cable_let_go(_NeedsOn, bpy.types.Operator):
    """From the frame shown on, this contact or end no longer moves with what carries it: it stays where it is at
    this frame, whatever its part does next (for a cable into the sea it stays on the seabed and passes aft with
    it). Use it where the cable slides off a quadrant or chute, or its end is let go. Build & play reads it again"""

    bl_idname = "fresing.cable_let_go"
    bl_label = "Let go here"

    which: StringProperty(name="Which", default="A", options={"SKIP_SAVE"},
                          description="'A' the cable's start (the default), 'B' its end; empty: the contact chosen "
                                      "under What it touches")
    hold: BoolProperty(name="Hold again", default=False, options={"SKIP_SAVE"},
                       description="Take back Let go: it moves with what carries it again")

    @classmethod
    def description(cls, context, properties):
        what = {"A": "the cable's start", "B": "the cable's end", "": "this contact"}.get(properties.which.upper(),
                                                                                        "this end of the cable")
        if properties.hold:
            return (f"Takes back Let go: {what} moves with what carries it again, at every frame. The frame it "
                    "was let go at is forgotten")
        return (f"From the frame shown on, {what} no longer moves with what carries it: it stays where it is at "
                "this frame (for a cable into the sea it stays on the seabed and passes aft with it). Use it where "
                "the cable slides off a quadrant or chute, or its end is let go. Build & play reads it again")

    def _which(self, context) -> str:
        if self.which.upper() in ("A", "B"):
            return self.which.lower()
        _item_, index = chosen_contact(context)
        return str(index)

    def execute(self, context):
        scene = context.scene
        item = _item(context)
        which = self._which(context)
        if which == "-1":
            _say(context, self, "Choose a contact under What it touches first", "WARNING")
            return {"CANCELLED"}
        what = let_go_what(item, which)
        name = paths.label(item)
        try:
            if self.hold:
                paths.hold(scene, item, which)
            else:
                paths.let_go(scene, item, which)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        if self.hold:
            _say(context, self, f"{what[:1].upper() + what[1:]} of '{name}' moves with what carries it again")
        else:
            _say(context, self, f"{what[:1].upper() + what[1:]} of '{name}' stays where it is from frame "
                 f"{scene.frame_current} on")
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# the second end (task 0532g): it comes off the carousel, a wheel holds it, it is let go on the seabed
# ---------------------------------------------------------------------------

_PAID = UF.shown("metres", "distance")       # the typed metres, shown in the user's distance unit


class FRESING_OT_cable_end_off(_NeedsOn, bpy.types.Operator):
    """Says after how many metres paid out the second end comes off the drum or carousel; the rest stays on board,
    as if the cable was cut there. Press it, type the metres and press OK, then pay the cable out past that"""

    bl_idname = "fresing.cable_end_off"
    fr_form = "popup"                 # task 0532g: one number typed for the chosen cable
    bl_label = "The end comes off after"
    bl_options = {"REGISTER", "UNDO"}

    metres: FloatProperty(name="Metres", default=0.0, min=0.0, soft_max=100000.0, options={"HIDDEN"},
                          description="The metres paid out when the second end leaves the drum or carousel")
    paid: FloatProperty(name="Paid out", precision=1, step=100, get=_PAID[0], set=_PAID[1],
                        description="How far the cable is paid out when the second end leaves the drum or carousel: "
                                    "at most what is wound on it. Type it, then press OK")
    stays: BoolProperty(name="Stays on board", default=False, options={"SKIP_SAVE", "HIDDEN"},
                        description="Take the number off again: the second end stays on the drum or carousel")

    @classmethod
    def description(cls, context, properties):
        if properties.stays:
            return ("The second end stays on board again: the cable comes off its drum or carousel as far as it is "
                    "paid out. A wheel that held the end holds it no more")
        return ("Says after how many metres paid out the second end comes off the drum or carousel; the rest stays "
                "on board, as if the cable was cut there. Press it, type the metres and press OK")

    def invoke(self, context, event):
        if self.stays:
            return self.execute(context)
        item = _item(context)
        self.metres = max(float(item.a_off_at), 0.0)
        return context.window_manager.invoke_props_dialog(self, width=300)

    def draw(self, context):
        col = self.layout.column()
        col.label(text=f"{ut.m(second_end.metres_wound(context.scene, _item(context)), 1)} are wound on it")
        col.prop(self, "paid", text=UF.label("Paid out", "distance"))

    def execute(self, context):
        scene = context.scene
        item = _item(context)
        name = paths.label(item)
        if self.stays:
            second_end.forget(scene, item)
            _say(context, self, f"The second end of '{name}' stays on board")
            return {"FINISHED"}
        try:
            more = second_end.comes_off(scene, item, float(self.metres))
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        _say(context, self, f"The second end of '{name}' comes off after {ut.m(self.metres, 1)} paid out"
             + (f". {more}" if more else ""))
        return {"FINISHED"}


class FRESING_OT_cable_wheel_later(_Pick, _NeedsOn, bpy.types.Operator):
    """Adds the wheel that takes the cable's second end later (a quadrant), wherever it stands now: press this, then
    click the bottom of its groove in the 3D view. The cable runs straight past it until it reaches it. Esc cancels"""

    bl_idname = "fresing.cable_wheel_later"
    bl_label = "Add a wheel it reaches later"
    prompt = "Click the bottom of the groove of the quadrant, sheave or chute the cable reaches later."

    part: StringProperty(name="Part", options={"SKIP_SAVE", "HIDDEN"},
                         description="The quadrant, sheave or chute (the name of its object). Empty: a click in "
                                     "the 3D view")
    point: FloatVectorProperty(name="Point", size=3, subtype="XYZ", options={"SKIP_SAVE", "HIDDEN"},
                               description="The place in the groove that was clicked, in world coordinates")

    def note(self, context, ob, name):
        return f"Later over {name}"

    def refuse(self, context, ob):
        item = _item(context)
        if item is not None and ob == item.part:
            return "is the cable itself: click a quadrant, sheave or chute"
        if ob.type != "MESH" or ob.data is None or "fr_axes" not in ob.data:
            return "has no round face: click a quadrant, sheave or round chute"
        return ""

    def invoke(self, context, event):
        return self.execute(context) if self.part else self.begin(context)

    def execute(self, context):
        ob = self.named()
        if ob is None or not any(self.point):
            _say(context, self, f"There is no part '{self.part}'" if self.part and ob is None else
                 "Press this in the 3D view, then click the bottom of the groove of a quadrant, sheave or chute",
                 "WARNING")
            return {"CANCELLED"}
        return self.picked(context, ob, tuple(self.point))

    def picked(self, context, ob, point):
        scene = context.scene
        try:
            at = second_end.add_later(scene, _item(context), ob, point)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        item = _item(context)
        _say(context, self, f"'{item.contacts[at].name}' added: '{paths.label(item)}' runs past it until it "
             "reaches it")
        return {"FINISHED"}


class FRESING_OT_cable_hold_end(_NeedsContact, bpy.types.Operator):
    """Fastens the cable's second end on the chosen wheel, where the end is in the pose shown. First pay out until the
    end lies on the wheel, then press this. From there on the end goes where the wheel goes"""

    bl_idname = "fresing.cable_hold_end"
    bl_label = "Hold the end here"

    release: BoolProperty(name="Hold no more", default=False, options={"SKIP_SAVE", "HIDDEN"},
                          description="Take the hold off again: the end runs on with the pay-out")

    @classmethod
    def description(cls, context, properties):
        if properties.release:
            return ("Removes the hold: nothing holds the second end any more, it runs on with the cable's speed. "
                    "A Let go of the end is removed with it")
        return ("Fastens the cable's second end on this wheel, where the end is in the pose shown. First pay out "
                "until the end lies on the wheel, then press this. From there on the end goes where the wheel goes")

    def execute(self, context):
        scene = context.scene
        item, index = chosen_contact(context)
        name, cable = item.contacts[index].name, paths.label(item)
        if self.release:
            second_end.unhold(scene, item)
            _say(context, self, f"Nothing holds the end of '{cable}' any more")
            return {"FINISHED"}
        try:
            pay = second_end.hold(scene, item, index)
        except paths.PathError as exc:
            return _refuse(context, self, exc)
        _say(context, self, f"'{name}' holds the end of '{cable}' from {ut.m(pay, 1)} paid out")
        return {"FINISHED"}



def _undo_step(message: str) -> None:
    """Task 0722: a stopped re-bake takes the Build off (keys cleared) and ends CANCELLED, which pushes no step of its
    own: push one, so Ctrl+Z next finds the project as its last step says."""
    from . import ops_panels
    ops_panels.undo_step(message)


class FRESING_OT_rebake(bpy.types.Operator):
    """Works the built hoses, drag chains and cables into the sea out again after the sea, the vessel motion, its
    speed or the water level changed. It starts by itself; press Cancel (or Esc) to stop it – the built animation is
    then taken off and you press Build again"""

    bl_idname = "fresing.rebake"
    fr_client_view = "cables follow a sea change the Client view may make"
    bl_label = "Work the cables out again"
    bl_options = {"UNDO", "INTERNAL"}

    flex: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE"})
    cables: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE"})
    cameras: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE"})

    _timer = None
    _gen = None

    TICK = 0.15                                 # s of work between two redraws

    def _todo(self):
        return {k: True for k, on in (("flex", self.flex), ("paths", self.cables), ("cameras", self.cameras)) if on}

    def execute(self, context):
        from . import rebake
        notes = rebake.run_now(context.scene, self._todo())
        for n in notes:
            self.report({"WARNING"}, n)
        return {"FINISHED"}

    def invoke(self, context, event):
        from . import rebake
        if rebake.running():
            return {"CANCELLED"}
        scene = context.scene
        self._notes = []
        self._gen = rebake.steps(scene, self._todo(), self._notes)
        rebake._STATE.update(running=True, cancel=False, progress=0.0, scene=scene.name)
        wm = context.window_manager
        self._timer = wm.event_timer_add(0.01, window=context.window)
        wm.modal_handler_add(self)
        self._status(context)
        return {"RUNNING_MODAL"}

    def _status(self, context, text=None) -> None:
        from . import rebake
        try:
            context.workspace.status_text_set(text if text is not None else
                                              f"Working the cables out again for the new sea: "
                                              f"{100.0 * rebake.progress():.0f} % – Esc or Cancel to stop")
        except Exception:  # noqa: BLE001 - (no workspace: no status line)
            pass

    def _stop(self, context) -> None:
        from . import rebake
        rebake._STATE.update(running=False, cancel=False, progress=0.0)
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        try:
            context.workspace.status_text_set(None)
        except Exception:  # noqa: BLE001
            pass
        flex._redraw_views()

    def modal(self, context, event):
        import time

        from . import longjob, rebake
        if longjob.swallow_undo(self, context, event, "re-bake of the cables"):
            return {"RUNNING_MODAL"}
        if event.type == "ESC" or rebake._STATE["cancel"]:
            self._gen.close()
            self._stop(context)
            rebake.cancelled(context.scene)
            _undo_step(rebake.CANCELLED)
            self.report({"WARNING"}, rebake.CANCELLED)
            return {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        try:
            while time.perf_counter() - t0 < self.TICK:
                rebake._STATE["progress"] = next(self._gen)
        except StopIteration:
            self._stop(context)
            msg = "Cables and hoses worked out again for the new sea"
            context.scene.fresing.last_message = msg
            for n in self._notes:
                self.report({"WARNING"}, n)
            return {"FINISHED"}
        except Exception as exc:  # noqa: BLE001 - say what went wrong, never leave it "running"
            self._stop(context)
            rebake.cancelled(context.scene)
            _undo_step(rebake.CANCELLED)
            self.report({"ERROR"}, f"The cables could not be worked out again ({exc}): {rebake.CANCELLED}")
            return {"CANCELLED"}
        self._status(context)
        flex._redraw_views()
        return {"RUNNING_MODAL"}


class FRESING_OT_rebake_cancel(bpy.types.Operator):
    """Stops working the cables out again for the new sea. The built animation is taken off: press Build again"""

    bl_idname = "fresing.rebake_cancel"
    fr_client_view = "cables follow a sea change the Client view may make"
    bl_label = "Cancel"

    def execute(self, context):
        from . import rebake
        rebake._STATE["cancel"] = True
        return {"FINISHED"}

class FRESING_OT_cable_tightest_frame(_NeedsItem, bpy.types.Operator):
    """Task 0532d: goes to the frame where the cable bends tightest."""
    bl_idname = "fresing.cable_tightest_frame"
    bl_label = "Go to frame"
    bl_description = ("Moves the playhead to the frame where this cable bends tightest in the animation you built. "
                      "Press it after Build & play, then look at the red ring in the view")
    bl_options = {"REGISTER", "UNDO"}

    @staticmethod
    def frame_of(item):
        from . import lay_stations
        t = lay_stations.along_info(item).get("tightest") if item is not None else None
        return None if not t or t.get("frame") is None else int(t["frame"])

    @classmethod
    def poll(cls, context):
        return super().poll(context) and cls.frame_of(_item(context)) is not None

    def execute(self, context):
        frame = self.frame_of(_item(context))
        if frame is None:
            return _refuse(context, self, RuntimeError("No tightest bend is known yet: press Build & play first"))
        context.scene.frame_set(frame)
        return {"FINISHED"}


CLASSES = (FRESING_OT_cable_tightest_frame, FRESING_OT_cable_add, FRESING_OT_cable_add_all, FRESING_OT_cable_remove, FRESING_OT_cable_read,
           FRESING_OT_cable_select, FRESING_OT_cable_motor_step, FRESING_OT_cable_contact_add,
           FRESING_OT_cable_contact_remove, FRESING_OT_cable_contact_flip, FRESING_OT_cable_contact_later,
           FRESING_OT_cable_contact_up, FRESING_OT_cable_contact_down, FRESING_OT_cable_contact_turns,
           FRESING_OT_cable_grip_closes,
           FRESING_OT_cable_end,
           FRESING_OT_cable_let_go, FRESING_OT_rebake, FRESING_OT_rebake_cancel,
           FRESING_OT_cable_end_off, FRESING_OT_cable_wheel_later, FRESING_OT_cable_hold_end)
