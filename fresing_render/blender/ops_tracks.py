"""Operators for tracks and belts (4 Motion > Tracks and belts, task 0079).

**Make a track / Make a digging chain** (task 0868b, ``_Maker``) take only the wheels at the ends, or a plain block, and
make the rest (chain_make.py). The work is in tracks.py; here is what a button does with clicks. **Add track** starts a click picker with the hover
highlight (hover.py) that takes three kinds of click in turn, the status bar saying which: the wheels round the loop
(Enter when all are clicked), one link of the chain, then a pad or plate if the links carry them (Enter: done). The
same button runs without a mouse with ``"EXEC_DEFAULT"`` and the parts' object names in ``wheels``, ``chain`` and
``riders`` (the test tour, the tests, the demo). A refusal changes nothing: what tracks.py refuses is shown as an
error with its sentence.
"""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, StringProperty

from ..core import units_text as ut
from ..core.words import plural
from . import chain_make, hover, joints, tracks
from .ops_flex import _name, _say, _select
from .ops_paths import MOTOR_SPEED, MOTOR_TIME, _redraw

_KEYS = "  Esc / right-click: cancel.  Middle mouse / scroll: move the view"
SEP = ";"


def _item(context):
    return tracks.active(context.scene)


def _names(text: str) -> list:
    return [t.strip() for t in str(text).split(SEP) if t.strip()]


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        return scene is not None and hasattr(scene, "fresing") and scene.fresing.model_count > 0


class _NeedsItem(_Op):
    @classmethod
    def poll(cls, context):
        return super().poll(context) and _item(context) is not None


def add_motor_step(scene, item):
    """A Run motor step on the track's speed joint (with the other Run motor steps, else at the end) of the selected animation (a new one when there is
    none): 10 m/min for 5 s. Returns (animation, step)."""
    from . import animation
    s = scene.fresing
    a = animation.active(scene)
    if a is None:
        name = animation.unique_name(scene)
        a = s.animations.add()
        a.name = name
        s.animations_index = len(s.animations) - 1
    # task 0453 (row 14): a track's motor starts WITH the other Run motor steps of this animation (tracks of one
    # machine run together); only the first one goes at the end of what is there
    motors = [b.start for b in a.blocks if b.kind == "MOTOR"]
    start = min(motors) if motors else max((animation.block_end(b) for b in a.blocks), default=0.0)
    b = a.blocks.add()
    lead = tracks.lead_name(item)
    b.kind, b.joint, b.start, b.duration, b.easing = "MOTOR", lead, round(start, 2), MOTOR_TIME, "LINEAR"
    _set_speed(scene, item, b, 60.0 * item.make.speed if item.make.on else MOTOR_SPEED)
    a.blocks_index = len(a.blocks) - 1
    return a, b


def _set_speed(scene, item, b, mmin: float) -> None:
    """A Run motor step runs the chain ``mmin`` m/min."""
    j = joints.find(scene, tracks.lead_name(item))
    if j is not None and j.kind == "ROTATE":            # task 0529: a followed drive turns as fast as gives that speed
        g, _why = tracks._metres_per(scene, item, j)
        b.speed_rpm = round(mmin / (joints.TURN * abs(g)), 2) if g else 12.0
    else:
        b.speed_mmin = mmin


def speed_to_steps(scene, item) -> int:
    """Task 0868b: the made chain's Speed changed: the Run motor steps on its own speed joint run at it. How many."""
    n = 0
    if item.made_joint and not item.drive:
        for a in scene.fresing.animations:
            for b in a.blocks:
                if b.kind == "MOTOR" and b.joint == item.joint:
                    _set_speed(scene, item, b, 60.0 * item.make.speed)
                    n += 1
    return n


class FRESING_OT_track_add(_Op, bpy.types.Operator):
    """Makes a track or belt run: its links, pads and plates go round its wheels with the cable (or a joint you
    pick) and the wheels turn with them. Press this, then click the wheels round the loop and press Enter, then
    click one link of the chain, then a pad or plate if it has them, and press Enter. Esc cancels"""

    bl_idname = "fresing.track_add"
    bl_label = "Add track"

    wheels: StringProperty(name="Wheels", options={"SKIP_SAVE", "HIDDEN"},
                           description="The wheels' object names, separated by ';' (scripts and tests). Empty: "
                                       "clicks in the 3D view")
    chain: StringProperty(name="Link", options={"SKIP_SAVE", "HIDDEN"},
                          description="One link of the chain (its object name)")
    riders: StringProperty(name="Pads and plates", options={"SKIP_SAVE", "HIDDEN"},
                           description="One pad, one plate … (object names separated by ';'); their copies ride "
                                       "along")
    joint: StringProperty(name="Speed", options={"SKIP_SAVE", "HIDDEN"},
                          description="The joint the track runs with. Empty: the cable that runs nearest it, else "
                                      "a new joint")

    # ---- the click picker -------------------------------------------------------------------------------------
    def _prompt(self) -> str:
        if self._phase == "WHEELS":
            n = len(self._wheels)
            if n < 2:
                return f"Click the wheels round the loop: sprockets, idlers, rollers ({n} so far)."
            return f"{plural(n, 'wheel')} clicked: click the next one, or press Enter when all are clicked."
        if self._phase == "LINK":
            return "Click one link of the chain (a part with a pin or hole at each end)."
        n = len(self._riders)
        return (f"Click a pad or plate that rides on the links ({n} so far), or press Enter: done." if n else
                "No pad yet: click one, or press Enter for a track without pads.")

    def _note(self, ob, name):
        if self._phase == "WHEELS":
            return f"Wheel {len(self._wheels) + 1}: {name}"
        if self._phase == "LINK":
            links = self._link(ob)[0]
            return f"Link: {len(links)} like it · {name}" if links else f"Link: {name}"
        return f"Rides on the links: {name}"

    def _link(self, ob):
        """(the links a click on ``ob`` would take, '' | why it is no link (hover), the whole sentence (click)).
        Kept per part while the picker runs: finding the copies goes over the model."""
        got = self._found.get(ob.name)
        if got is None:
            scene = bpy.context.scene
            wheels = [bpy.data.objects.get(n) for n in self._wheels]
            try:
                got = (tracks.links_of_click(scene, wheels, ob), "", "")
            except tracks.TrackError as exc:
                got = ([], str(getattr(exc, "short", exc)), str(exc))
            self._found[ob.name] = got
        return got

    def _refuse(self, ob):
        taken = {o.name for o in tracks.track_parts(bpy.context.scene)}
        if ob.name in taken:
            return "is part of a track already"
        if ob.name in self._wheels or ob.name == self._chain or ob.name in self._riders:
            return "was clicked already"
        if self._phase == "WHEELS" and tracks.wheel_axis(ob) is None:
            return "has no round face: click a sprocket, idler or roller"
        if self._phase == "WHEELS" and not tracks.wheel_round(ob):
            return "is not round all the way (a plate behind a wheel's hole?): click the wheel itself"
        if self._phase == "LINK" and self._link(ob)[1]:
            return f"Not a link – {self._link(ob)[1]}"
        if self._phase == "RIDERS" and ob.name in self._links:
            return "is a link of the chain, not a pad or plate"
        return ""

    def invoke(self, context, event):
        if self.chain:
            return self.execute(context)
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        self._phase, self._wheels, self._chain, self._riders = "WHEELS", [], "", []
        self._found, self._links = {}, set()
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, self._prompt() + _KEYS, point=True,
                    note=lambda ob, name, *_a: self._note(ob, name),
                    refuse=lambda ob, *_a: self._refuse(ob))
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def _next(self, context):
        hover.prompt(context, self._prompt() + _KEYS)
        _redraw(context)

    def modal(self, context, event):
        from .ops_motion import over_panel
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type in {"RET", "NUMPAD_ENTER", "SPACE"} and event.value == "PRESS":
            if self._phase == "WHEELS":
                if len(self._wheels) < 2:
                    hover.prompt(context, "A track needs at least 2 wheels. " + self._prompt() + _KEYS)
                    return {"RUNNING_MODAL"}
                self._phase = "LINK"
                self._next(context)
                return {"RUNNING_MODAL"}
            if self._phase == "RIDERS":
                self._end(context)
                return self._make(context)
            return {"RUNNING_MODAL"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            hover.prompt(context, "Missed the model. " + self._prompt() + _KEYS)
            return {"RUNNING_MODAL"}
        ob = res[0]
        why = self._refuse(ob)
        if why:
            said = self._link(ob)[2] if why.startswith("Not a link") else ""
            hover.prompt(context, (said or f"'{_name(ob)}' {why}. " + self._prompt()) + _KEYS)
            return {"RUNNING_MODAL"}
        if self._phase == "WHEELS":
            self._wheels.append(ob.name)
        elif self._phase == "LINK":
            self._chain = ob.name
            self._links = set(self._link(ob)[0])
            self._phase = "RIDERS"
        else:
            self._riders.append(ob.name)
        self._next(context)
        return {"RUNNING_MODAL"}

    def _make(self, context):
        self.wheels = SEP.join(self._wheels)
        self.chain = self._chain
        self.riders = SEP.join(self._riders)
        result = self.execute(context)
        _redraw(context)
        return result

    # ---- the work ---------------------------------------------------------------------------------------------
    def execute(self, context):
        scene = context.scene
        objs = bpy.data.objects
        wheels = [objs.get(n) for n in _names(self.wheels)]
        chain = objs.get(self.chain) if self.chain else None
        riders = [objs.get(n) for n in _names(self.riders)]
        missing = [n for n, o in zip(_names(self.wheels), wheels) if o is None]
        missing += [self.chain] if self.chain and chain is None else []
        missing += [n for n, o in zip(_names(self.riders), riders) if o is None]
        if missing:
            _say(context, self, f"There is no part '{missing[0]}'", "ERROR")
            return {"CANCELLED"}
        if chain is None:
            _say(context, self, "Press this in the 3D view, then click the wheels, a link and the pads", "WARNING")
            return {"CANCELLED"}
        try:
            item = tracks.add(scene, wheels, chain, riders, joint=self.joint)
        except tracks.TrackError as exc:
            _say(context, self, str(exc), "ERROR")
            return {"CANCELLED"}
        except Exception as exc:                      # noqa: BLE001 - a fault in the app: named, in full on the console
            import traceback
            traceback.print_exc()
            _say(context, self, f"The track could not be made (a fault in the app: {type(exc).__name__}: {exc})",
                 "ERROR")
            return {"CANCELLED"}
        notes = [n for n in item.notes.split("\n") if n]
        for n in notes[1:4]:
            self.report({"INFO"}, n)
        pads = item.parts - item.links
        what = (f"{plural(item.links, 'link')} and {plural(pads, 'part')} riding on them run" if pads else
                f"{plural(item.links, 'link')} (no pads) run")
        text = f"Track '{tracks.label(item)}': {what} round {plural(len(item.wheels), 'wheel')} with '{item.joint}'"
        _say(context, self, text + (f". {notes[0]}" if notes else ""))
        return {"FINISHED"}


class FRESING_OT_track_remove(_NeedsItem, bpy.types.Operator):
    """Takes the chosen track off the list. Its links, pads and plates show exactly as in the CAD file again (a track
    or digging chain the app made is gone, the block it stood for is back) and the joints the app made for it go;
    joints you made yourself stay. Nothing is deleted from the model"""

    bl_idname = "fresing.track_remove"
    bl_label = "Remove track"

    def execute(self, context):
        scene = context.scene
        name = tracks.label(_item(context))
        tracks.remove(scene, scene.fresing.tracks_index)
        _say(context, self, f"Track '{name}' removed from the list: it shows as in the CAD file again")
        return {"FINISHED"}


class FRESING_OT_track_select(_NeedsItem, bpy.types.Operator):
    """Selects the chosen track's links, pads and plates in the 3D view. So you can see which track of the machine
    this line of the list is"""

    bl_idname = "fresing.track_select"
    bl_label = "Select"
    bl_options = {"REGISTER"}

    def execute(self, context):
        item = _item(context)
        parts = tracks.parts_of(context.scene, item)
        if item.make.on and not parts:                     # (a made chain is no part: its wheels show which one it is)
            parts = tracks.wheel_parts(context.scene, item)
        if not _select(context, parts):
            _say(context, self, f"'{tracks.label(item)}' is hidden or its parts are gone: nothing to select",
                 "WARNING")
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_track_motor_step(_NeedsItem, bpy.types.Operator):
    """Adds a step 'Run motor' on this track's speed joint to the selected animation: 5 seconds at 10 m/min, or at the
    Speed of a track or digging chain the app made.
    Then set the speed and the time in 6 Animation and press Build & play: the pads run round and the wheels
    turn"""

    bl_idname = "fresing.track_motor_step"
    bl_label = "Add a Run motor step"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item = _item(context)
        lead = tracks.lead_name(item)
        return bool(lead) and joints.find(context.scene, lead) is not None

    def execute(self, context):
        item = _item(context)
        a, b = add_motor_step(context.scene, item)
        _say(context, self, f"Step 'Run motor' added to animation '{a.name}': '{tracks.lead_name(item)}' runs the "
             f"chain at {_speed_text(item)} for {b.duration:.0f} s. Set it in 6 Animation, then press Build & play")
        return {"FINISHED"}


def _speed_text(item) -> str:
    if item.make.on:
        return ut.old(float(item.make.speed), "speed", "m_s", 2)
    return ut.old(MOTOR_SPEED / 60.0, "speed", "m_min", 0)


class FRESING_OT_track_follow_cable(_NeedsItem, bpy.types.Operator):
    """Makes the chosen track run with the cable that runs beside it, instead of its own speed. Its pads then move
    with the cable, exactly as fast. Clear Follows to go back to its own speed"""

    bl_idname = "fresing.track_follow_cable"
    bl_label = "Follow this cable"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and not _item(context).drive

    def execute(self, context):
        scene = context.scene
        item = _item(context)
        near = tracks.own_speed_beside(scene, item)
        if near is None:
            _say(context, self, "No cable runs beside this track", "WARNING")
            return {"CANCELLED"}
        cable, name = near[0], tracks.label(item)
        label = tracks._cable_label(cable)
        item.drive = cable.joint
        _say(context, self, f"Track '{name}' now runs with cable '{label}'")
        return {"FINISHED"}


class FRESING_OT_track_drive_radius(_NeedsItem, bpy.types.Operator):
    """Takes the radius of the wheel selected in the list below as the radius of the joint the track follows. Use it
    when that joint turns a sprocket of the same size as this wheel (a motor on another shaft)"""

    bl_idname = "fresing.track_drive_radius"
    bl_label = "From wheel"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item = _item(context)
        return bool(item.drive) and 0 <= item.wheels_index < len(item.wheels) \
            and item.wheels[item.wheels_index].rate > 0.0

    def execute(self, context):
        item = _item(context)
        w = item.wheels[item.wheels_index]
        item.drive_radius = 1.0 / float(w.rate)          # (one tooth per link: the chain's run per radian)
        _say(context, self, f"Radius {ut.mm(item.drive_radius, 1)}, from '{w.name}'")
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# tracks and digging chains the app makes (task 0868b)
# ---------------------------------------------------------------------------

class _Maker(_Op):
    """The click picker of Make a track / Make a digging chain: the wheels at the ends (the first = the sprocket), Enter;
    for a track one click on a plain block instead."""

    WHAT = "TRACK"
    clear_leftovers: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, default=False)

    wheels: StringProperty(name="Wheels", options={"SKIP_SAVE", "HIDDEN"},
                           description="The wheels' object names, the drive first, separated by ';' (scripts and tests). "
                                       "Empty: clicks in the 3D view")

    def _prompt(self) -> str:
        n = len(self._wheels)
        if not n:
            return ("Click the drive wheel (sprocket) at one end – or one plain block that stands for the track."
                    if self.WHAT == "TRACK" else "Click the drive wheel of the chain.")
        if n == 1:
            return "Click the wheel at the other end."
        return f"{n} wheels clicked: press Enter to make it, or click another wheel at an end of the loop."

    def _block(self, ob) -> bool:
        """A click on ``ob`` means the block."""
        return self.WHAT == "TRACK" and not self._wheels and not self._round(ob)

    @staticmethod
    def _round(ob) -> bool:
        return tracks.wheel_axis(ob) is not None and tracks.wheel_round(ob)

    def _note(self, ob, name):
        if self._block(ob):
            return f"Block: a track takes the place of {name}"
        return f"{'Drive wheel' if not self._wheels else f'Wheel {len(self._wheels) + 1}'}: {name}"

    def _refuse(self, ob):
        if ob.name in self._wheels:
            return "was clicked already"
        if ob.get(tracks.TAG) or any(w.part == ob for t in bpy.context.scene.fresing.tracks for w in t.wheels):
            return "belongs to a track already"
        if not self._block(ob) and not self._round(ob):
            return "is not round all the way: click a wheel or disc"
        return ""

    def invoke(self, context, event):
        if self.wheels or getattr(self, "block", ""):
            old = tracks.leftovers(context.scene, _names(self.wheels))
            if old and not self.clear_leftovers:
                self.clear_leftovers = True
                return context.window_manager.invoke_confirm(
                    self, event, title="Remove the old loop's joints?",
                    message=f"The loop is gone. Remove its {plural(len(old), 'joint')} and make the new loop?",
                    confirm_text="Remove and make")
            return self.execute(context)
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        self._wheels = []
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, self._prompt() + _KEYS, point=True,
                    note=lambda ob, name, *_a: self._note(ob, name),
                    refuse=lambda ob, *_a: self._refuse(ob))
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
        if event.type in {"RET", "NUMPAD_ENTER", "SPACE"} and event.value == "PRESS":
            if len(self._wheels) < 2:
                hover.prompt(context, "It needs a wheel at both ends. " + self._prompt() + _KEYS)
                return {"RUNNING_MODAL"}
            self._end(context)
            self.wheels = SEP.join(self._wheels)
            return self._done(context)
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            hover.prompt(context, "Missed the model. " + self._prompt() + _KEYS)
            return {"RUNNING_MODAL"}
        ob = res[0]
        why = self._refuse(ob)
        if why:
            hover.prompt(context, f"'{_name(ob)}' {why}. " + self._prompt() + _KEYS)
            return {"RUNNING_MODAL"}
        if self._block(ob):
            self._end(context)
            self.block = ob.name
            return self._done(context)
        self._wheels.append(ob.name)
        hover.prompt(context, self._prompt() + _KEYS)
        _redraw(context)
        return {"RUNNING_MODAL"}

    def _done(self, context):
        if tracks.leftovers(context.scene, _names(self.wheels)):
            make = bpy.ops.fresing.track_make if self.WHAT == "TRACK" else bpy.ops.fresing.digging_chain_make
            make("INVOKE_DEFAULT", wheels=self.wheels)
            return {"CANCELLED"}
        result = self.execute(context)
        _redraw(context)
        return result

    def execute(self, context):
        scene = context.scene
        word = "track" if self.WHAT == "TRACK" else "digging chain"
        names = _names(self.wheels)
        block = getattr(self, "block", "")
        for n in names + ([block] if block else []):
            if bpy.data.objects.get(n) is None:
                _say(context, self, f"There is no part '{n}'", "ERROR")
                return {"CANCELLED"}
        if not names and not block:
            _say(context, self, "Press this in the 3D view, then click the wheels", "WARNING")
            return {"CANCELLED"}
        old = tracks.leftovers(scene, names)
        if old:
            if not self.clear_leftovers:
                _say(context, self, "An old loop left joints on these wheels. Use Make again to confirm removal.", "WARNING")
                return {"CANCELLED"}
            from . import paths
            paths._remove_joints(scene, old)
        def failed(message):
            if old:
                # The confirmed removal must still be undoable if the new chain does not fit.
                _say(context, self, f"{message} Undo to restore the old loop's joints.", "WARNING")
                return {"FINISHED"}
            _say(context, self, message, "ERROR")
            return {"CANCELLED"}

        try:
            item = chain_make.make(scene, self.WHAT, [bpy.data.objects[n] for n in names],
                                   bpy.data.objects[block] if block else None)
        except tracks.TrackError as exc:
            return failed(str(exc))
        except Exception as exc:                      # noqa: BLE001 - a fault in the app: named, in full on the console
            import traceback
            traceback.print_exc()
            return failed(f"The {word} could not be made (a fault in the app: {type(exc).__name__}: {exc})")
        round_ = f"in place of '{tracks._name(item.make.block)}'" if block else \
            f"round {plural(len(item.wheels), 'wheel')}"
        text = f"'{tracks.label(item)}': {plural(item.links, 'link')} of {ut.mm(item.pitch, 0)} {round_}. Change its " \
               "sizes under the list; Add a Run motor step makes it run"
        if item.make.boom:
            text += f". It gets longer with '{item.make.boom}'"
        _say(context, self, text)
        return {"FINISHED"}


class FRESING_OT_track_make(_Maker, bpy.types.Operator):
    """Makes a crawler track for a machine that has only wheels or a plain block there. Press this, then click the drive
    wheel and the wheel at the other end and press Enter – or click the block. The app makes shoes, links, rollers and
    sprocket teeth that fit; pick the kind of shoe and the sizes below the list. Esc cancels"""

    bl_idname = "fresing.track_make"
    bl_label = "Make a track"

    block: StringProperty(name="Block", options={"SKIP_SAVE", "HIDDEN"},
                          description="The plain part the track takes the place of (its object name)")


class FRESING_OT_digging_chain_make(_Maker, bpy.types.Operator):
    """Makes a digging chain round a boom. Press this, then click the drive wheel at the head and the wheel at the nose
    and press Enter. The app makes links, teeth and scraper bars; their sizes and pattern are below the list. When a
    slide joint makes the boom longer the chain gets more links. Esc cancels"""

    bl_idname = "fresing.digging_chain_make"
    bl_label = "Make a digging chain"

    WHAT = "CHAIN"


class FRESING_OT_track_read_again(_NeedsItem, bpy.types.Operator):
    """Reads the wheels of this made track or digging chain again: after you put a wheel or the boom on another joint.
    Its sizes stay. Build animation does the same by itself"""

    bl_idname = "fresing.track_read_again"
    bl_label = "Read the wheels again"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and _item(context).make.on

    def execute(self, context):
        item = _item(context)
        try:
            chain_make.read_again(context.scene, item)
        except tracks.TrackError as exc:
            _say(context, self, str(exc), "ERROR")
            return {"CANCELLED"}
        item = _item(context)
        _say(context, self, f"'{tracks.label(item)}' read again: {plural(item.links, 'link')}"
             + (f", longer with '{item.make.boom}'" if item.make.boom else ""))
        return {"FINISHED"}


class FRESING_OT_track_more_pairs(_NeedsItem, bpy.types.Operator):
    """Shows unused copies of this pair of wheels in the same model. Confirm to make a loop with the same settings on each pair"""

    bl_idname = "fresing.track_more_pairs"
    bl_label = "More wheel pairs like these two…"
    fr_form = "popup"

    def invoke(self, context, event):
        item = _item(context)
        self._pairs = [(a.name, b.name) for a, b in chain_make.more_pairs(context.scene, item)]
        if not self._pairs:
            self.report({"WARNING"}, f"No free pair matching '{item.name}'. Choose a loop on two repeated wheels.")
            return {"CANCELLED"}
        self._key = tracks.key_of(item)
        return context.window_manager.invoke_props_dialog(self, width=480, confirm_text="Make these loops")

    def draw(self, context):
        self.layout.label(text=plural(len(self._pairs), "pair") + " of free wheels, drive first")
        for a, b in self._pairs:
            self.layout.label(text=f"{a}  →  {b}")

    def execute(self, context):
        scene, item = context.scene, _item(context)
        pairs = chain_make.more_pairs(scene, item)
        if not pairs or getattr(self, "_key", tracks.key_of(item)) != tracks.key_of(item) or (
                hasattr(self, "_pairs") and self._pairs != [(a.name, b.name) for a, b in pairs]):
            self.report({"WARNING"}, "The matching wheels changed. Pick the loop and look again.")
            return {"CANCELLED"}
        settings = {k: getattr(item.make, k) for k in chain_make.FIELDS}
        start, index = len(scene.fresing.tracks), scene.fresing.tracks_index
        try:
            for pair in pairs:
                chain_make.make(scene, settings["what"], pair, settings=settings)
        except Exception as exc:
            while len(scene.fresing.tracks) > start:
                tracks.remove(scene, len(scene.fresing.tracks) - 1)
            scene.fresing.tracks_index = index
            self.report({"ERROR"}, f"Could not make a loop on '{pair[0].name}'. Check the wheels. {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, plural(len(pairs), "loop") + " made")
        return {"FINISHED"}


CLASSES = (FRESING_OT_track_more_pairs, FRESING_OT_track_make, FRESING_OT_digging_chain_make, FRESING_OT_track_read_again, FRESING_OT_track_add, FRESING_OT_track_remove, FRESING_OT_track_select, FRESING_OT_track_motor_step,
           FRESING_OT_track_follow_cable, FRESING_OT_track_drive_radius)
