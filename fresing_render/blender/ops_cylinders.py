"""Operators for cylinders (task 0013): pick barrel and rod, click the two pins, follow or drive the arm.

Task 0857a: each click also says whether it hit a ball (``ball_pick.at``). Two balls make ball ends, two pins what they
always made; one of each, or a small piece of a ball, and a small menu asks (nothing is made until it is answered).
Add rod: a rod of one part between two balls, found by themselves from one click."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, IntProperty, StringProperty

from ..core.words import plural
from . import ball_pick, build, cylinders, hover, joints, logic, own_chain
from .ops_motion import _redraw, over_panel, selected_movers
from ..core import units


def _active(context):
    s = context.scene.fresing
    if 0 <= s.cylinders_index < len(s.cylinders):
        return s.cylinders[s.cylinders_index]
    return None


def _valid(context) -> bool:
    c = _active(context)
    return c is not None and cylinders.is_valid(c)


def _names(objs, n: int = 2) -> str:
    names = [o.get(build.PROP_NAME, o.name) for o in objs]
    return ", ".join(names[:n]) + (f" +{len(names) - n}" if len(names) > n else "")


def _say(context, op, text: str, level: str = "INFO") -> None:
    context.scene.fresing.last_message = text
    op.report({level}, text)


def _overlaps(a, b) -> bool:
    """The same object, or one inside the other (a subassembly and one of its parts)."""
    return a is b or joints._is_cad_ancestor(a, b) or joints._is_cad_ancestor(b, a)


def add_picks(target: list, other: list, movers: list) -> tuple[list, list, list]:
    """Task 0290: several parts or subassemblies per item. ``movers`` added to ``target`` (objects): a pick that is
    already there, or inside one that is, is skipped; a subassembly takes the place of picks inside it. Picks of
    ``other`` that overlap a new one leave it (a part may not be in two items). Returns (target, other, taken from
    other)."""
    target, other = list(target), list(other)
    for ob in movers:
        if any(t is ob or joints._is_cad_ancestor(t, ob) for t in target):
            continue
        target = [t for t in target if not joints._is_cad_ancestor(ob, t)] + [ob]
    taken = [o for o in other if any(_overlaps(o, ob) for ob in movers)]
    other = [o for o in other if o not in taken]
    return target, other, taken


def _fill(coll, objs) -> None:
    coll.clear()
    for ob in objs:
        coll.add().obj = ob


SEVERAL = "Shift+click or Ctrl+click (in the view or in 2 Structure) selects several"


class FRESING_OT_cylinder_pick_parts(bpy.types.Operator):
    """Adds the selected subassemblies or parts to the cylinder's barrel or rod (each can be several). Click them in
    the view or in 2 Structure first; Shift+click or Ctrl+click selects several"""

    bl_idname = "fresing.cylinder_pick_parts"
    bl_label = "Add selected"
    bl_options = {"REGISTER", "UNDO"}

    role: EnumProperty(items=[("BARREL", "Barrel", ""), ("ROD", "Rod", "")], default="BARREL",
                       options={"SKIP_SAVE"})
    action: EnumProperty(items=[("ADD", "Add selected", ""), ("DROP", "Drop", ""), ("CLEAR", "Clear", "")],
                         default="ADD", options={"SKIP_SAVE"})
    index: IntProperty(default=-1, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        what = "rod" if properties.role == "ROD" else "barrel"
        if properties.action == "DROP":
            return f"Takes this one off the {what}: it stays where it is and does not move with the cylinder"
        if properties.action == "CLEAR":
            return f"Empties the {what}: pick its parts again with Add selected"
        if properties.role == "ROD":
            return ("Adds the selected subassemblies or parts to the cylinder's rod: the part that slides out, with "
                    f"its piston and eye. {SEVERAL}; press again to add more")
        return ("Adds the selected subassemblies or parts to the cylinder's barrel: the tube with its end cap, "
                f"gland and eye. {SEVERAL}; press again to add more")

    def execute(self, context):
        s = context.scene.fresing
        word = "Rod" if self.role == "ROD" else "Barrel"
        target, other = (s.cyl_pick_rod, s.cyl_pick_barrel) if self.role == "ROD" else (s.cyl_pick_barrel,
                                                                                         s.cyl_pick_rod)
        if self.action == "CLEAR":
            target.clear()
            _say(context, self, f"{word}: cleared")
            return {"FINISHED"}
        if self.action == "DROP":
            objs = cylinders._objs(target)
            if not 0 <= self.index < len(objs):
                return {"CANCELLED"}
            del objs[self.index]
            _fill(target, objs)
            _redraw(context)
            return {"FINISHED"}
        movers = selected_movers(context)
        if not movers:
            _say(context, self, f"Nothing selected: click the {word.lower()} first", "WARNING")
            return {"CANCELLED"}
        objs, rest, taken = add_picks(cylinders._objs(target), cylinders._objs(other), movers)
        _fill(target, objs)
        if taken:
            _fill(other, rest)                          # the same parts cannot be both
        text = f"{word}: {_names(objs, 3)}"
        if taken:
            text += f" (taken off the {'barrel' if self.role == 'ROD' else 'rod'}: {_names(taken)})"
        _say(context, self, text)
        return {"FINISHED"}


def add_reason(context) -> str:
    """Task 0495: why Add cylinder cannot be pressed now ('' when it can): the picks' check, or what is missing."""
    s = context.scene.fresing
    barrel = [r.obj for r in s.cyl_pick_barrel if r.obj is not None]
    rod = [r.obj for r in s.cyl_pick_rod if r.obj is not None]
    return cylinders.check_parts(context.scene, barrel, rod)


def pick_part(context, role: str, ob) -> None:
    """The picker's click: the part ``ob`` (not its subassembly) joins this role's picks and leaves the other's."""
    s = context.scene.fresing
    word = "Rod" if role == "ROD" else "Barrel"
    target, other = (s.cyl_pick_rod, s.cyl_pick_barrel) if role == "ROD" else (s.cyl_pick_barrel, s.cyl_pick_rod)
    objs, rest, taken = add_picks(cylinders._objs(target), cylinders._objs(other), [ob])
    _fill(target, objs)
    if taken:
        _fill(other, rest)
    text = f"{word}: {_names(objs, 3)}"
    if taken:
        text += f" (taken off the {'barrel' if role == 'ROD' else 'rod'}: {_names(taken)})"
    s.last_message = text


class FRESING_OT_cylinder_pick_view(bpy.types.Operator):
    """Click the barrel's or rod's part in the view: the part under the mouse is added (not its whole subassembly).
    Click as many as you need; Esc or right-click ends"""

    bl_idname = "fresing.cylinder_pick_view"
    bl_label = "Pick in the view…"
    bl_options = {"REGISTER", "UNDO"}

    role: EnumProperty(items=[("BARREL", "Barrel", ""), ("ROD", "Rod", "")], default="BARREL",
                       options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        what = "rod" if properties.role == "ROD" else "barrel"
        return (f"Click the {what}'s parts in the view: each click adds the part under the mouse, not the whole "
                "subassembly it sits in. Click as many as you need; Esc or right-click ends")

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, "")
        self._added = 0
        self._status(context, "Click a part")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _word(self):
        return "rod" if self.role == "ROD" else "barrel"

    def _status(self, context, text):
        hover.prompt(context, f"{self._word().capitalize()}: {text}.  Esc / right-click: done.  "
                              "Middle mouse / scroll: move the view")

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)       # task 0681: Ctrl+Z / Ctrl+Shift+Z ends the pick, then undoes
        if asked:
            self._end(context)
            return hover.passed(asked, changed=self._added > 0)
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE", "RET"} and event.value == "PRESS":
            self._end(context)
            return {"FINISHED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            self._status(context, "missed the model: click a part")
            return {"RUNNING_MODAL"}
        pick_part(context, self.role, res[0])
        self._added += 1
        self._status(context, f"{_names([res[0]])} added; click another part")
        _redraw(context)
        return {"RUNNING_MODAL"}


class FRESING_OT_cylinder_take_fixed(bpy.types.Operator):
    """Adds the parts fixed to the barrel (a ring, a hose fitting) to the barrel, so they move with it and nothing
    stays behind when the arm moves"""

    bl_idname = "fresing.cylinder_take_fixed"
    bl_label = "Also take them"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        barrel = cylinders._objs(s.cyl_pick_barrel)
        rod = cylinders._objs(s.cyl_pick_rod)
        extra = cylinders.fixed_parts(context.scene, barrel, rod)
        if not extra:
            return {"CANCELLED"}
        objs, _rest, _taken = add_picks(barrel, rod, extra)
        _fill(s.cyl_pick_barrel, objs)
        _say(context, self, f"Barrel: also {plural(len(extra), 'part')} fixed to it ({_names(extra, 3)})")
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------------------------------
# two clicks on the ends: pins or balls (task 0857a)
# ---------------------------------------------------------------------------------------------------------------------

_ASKED: dict = {}                # what the question "ball ends or pins?" is about, until it is answered


def click_end(res) -> dict:
    """One click on an end (``hover.pick``'s answer) as both things it can mean, kept on the part that was clicked: no
    pointer is kept across events (task 0681)."""
    ob, index, loc, normal = res
    origin, direction, desc = joints.axis_from_hit(ob, index, loc, normal)
    end = ball_pick.mated(bpy.context.scene, ob, ball_pick.at(ob, index, loc))
    return {"part": ob.name, "desc": desc, "kind": end.kind, "words": end.words,
            "PINS": joints._local_axis(ob, origin, direction),
            "BALLS": joints._local_axis(ob, end.point, direction)}


def ends_of(first: dict, second: dict) -> str:
    """"PINS", "BALLS", or "" – not certain: ask."""
    kinds = {first["kind"], second["kind"]}
    return "BALLS" if kinds == {"BALL"} else "PINS" if kinds == {"PIN"} else ""


def ask_ends(context, job: dict) -> None:
    """The question, as a small menu at the mouse. Nothing is made until it is answered."""
    _ASKED.clear()
    _ASKED.update(job)
    a, b = job["first"], job["second"]

    def menu(m, _context):
        col = m.layout.column()
        for ends, text, icon in (("BALLS", "Ball ends: it points any way", "SPHERE"),
                                 ("PINS", "Pins: it turns in one plane", "CON_LOCKTRACK")):
            col.operator("fresing.cylinder_ends", text=text, icon=icon).ends = ends
    context.window_manager.popup_menu(menu, title=f"You clicked {a['words']} and {b['words']}. What holds it?",
                                      icon="QUESTION")


def button_up(op, context, event) -> set:
    """The second click did not say it by itself (``op._job``): the question opens when the mouse button comes up. Opened
    on the way down, the letting go of that same click answered it (found in the real app)."""
    if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
        return {"CANCELLED"}
    if event.type != "LEFTMOUSE" or event.value != "RELEASE":
        return {"RUNNING_MODAL"}
    ask_ends(context, op._job)
    return {"CANCELLED"}


def make_ends(context, op, job: dict, ends: str) -> set:
    """The cylinder of ``job`` (two clicks; ``cylinder``: give this one new ends, else a new one) with these ends."""
    scene = context.scene
    s = scene.fresing
    first, second = job["first"], job["second"]
    refs = [scene.objects.get(x["part"]) for x in (first, second)]
    if None in refs:
        _say(context, op, "A part you clicked is not in the project any more: click the two ends again", "ERROR")
        return {"CANCELLED"}
    a, b = (first[ends], refs[0]), (second[ends], refs[1])
    name = job.get("cylinder", "")
    try:
        if name:
            c = cylinders.find(scene, name)
            if c is None:
                raise RuntimeError(f"'{name}' is not in the project any more")
            c = repin_local(scene, c, a, b, ends)
            notes = [n for n in [c.get("_notes", "")] if n]
        else:
            barrel, rod = cylinders._objs(s.cyl_pick_barrel), cylinders._objs(s.cyl_pick_rod)
            c, notes = cylinders.create_local(scene, barrel, rod, a, b, ends=ends)
    except RuntimeError as exc:
        _say(context, op, str(exc), "ERROR")
        return {"CANCELLED"}
    if name:
        _say(context, op, f"{'Ball ends' if ends == 'BALLS' else 'Pins'} of '{c.name}' set"
                          + (f". {' '.join(notes)}" if notes else ""))
        return {"FINISHED"}
    s.cyl_pick_barrel.clear()
    s.cyl_pick_rod.clear()
    if ends == "PINS" and any(not x["desc"].startswith("round") for x in (first, second)):
        notes.insert(0, "A pin was clicked on a flat face: click the pin itself or its hole for its exact centre "
                        "(Set-up > Pins again)")
    msg = f"Cylinder '{c.name}' added" + (", a ball at both ends" if ends == "BALLS" else "")
    if notes:
        msg += ". " + " ".join(notes)
    _say(context, op, msg)
    _redraw(context)
    return {"FINISHED"}


class FRESING_OT_cylinder_ends(bpy.types.Operator):
    """The answer to "ball ends or pins?" after two clicks that did not say it by themselves"""

    bl_idname = "fresing.cylinder_ends"
    bl_label = "Ends of the cylinder"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    ends: EnumProperty(items=[("PINS", "Pins", ""), ("BALLS", "Ball ends", "")], default="BALLS",
                       options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if properties.ends == "BALLS":
            return ("A ball at both ends: the cylinder points any way, whichever way the machine moves. It turns the "
                    "shortest way from how it was drawn, so it does not spin about its own line")
        return "It turns about the pins, in one plane, as most cylinders do. An end that is a ball counts as a pin there"

    @classmethod
    def poll(cls, context):
        return bool(_ASKED)

    def execute(self, context):
        job = dict(_ASKED)
        _ASKED.clear()
        if not job:
            return {"CANCELLED"}
        return make_ends(context, self, job, self.ends)


class FRESING_OT_cylinder_add(bpy.types.Operator):
    """Adds a cylinder made of the barrel and rod picked above. Then click the barrel's end (on the machine side), then
    the rod's end (on the moving part): the pin, the hole it is in, or the ball. Two balls: it points any way. Esc
    cancels"""

    bl_idname = "fresing.cylinder_add"
    bl_label = "Add cylinder"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        s = context.scene.fresing
        return any(r.obj for r in s.cyl_pick_barrel) and any(r.obj for r in s.cyl_pick_rod)

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        s = context.scene.fresing
        barrel = [r.obj for r in s.cyl_pick_barrel if r.obj is not None]
        rod = [r.obj for r in s.cyl_pick_rod if r.obj is not None]
        reason = cylinders.check_parts(context.scene, barrel, rod)
        if reason:                                   # say so before the clicks, not after
            _say(context, self, reason, "WARNING")
            return {"CANCELLED"}
        self._first, self._job = None, None
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, "")
        self._status(context, "1 of 2: click the BARREL's end (on the machine side): the pin, its hole, or the ball")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _status(self, context, text):
        hover.prompt(context, f"{text}.  Esc / right-click: cancel.  Middle mouse / scroll: move the view")

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)       # task 0681: nothing is made before the second click
        if asked:
            self._end(context)
            return hover.passed(asked)
        if self._job:
            return button_up(self, context, event)
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            self._status(context, "Missed the model: click a pin, the hole it is in, or a ball")
            return {"RUNNING_MODAL"}
        end = click_end(res)
        if self._first is None:
            self._first = end
            self._status(context, f"That is {end['words']}. 2 of 2: now click the ROD's end (on the moving part): the "
                                  "pin, its hole, or the ball")
            return {"RUNNING_MODAL"}
        self._end(context)
        job = {"first": self._first, "second": end}
        ends = ends_of(self._first, end)
        if not ends:
            self._job = job
            return {"RUNNING_MODAL"}
        return make_ends(context, self, job, ends)


class FRESING_OT_cylinder_rod_add(bpy.types.Operator):
    """Adds a rod of one part with a ball at both ends: a tie rod, a stabiliser, a steering rod. Click the rod: its two
    balls and the parts they sit in are found by themselves. Not certain: it asks for the two ends. Esc cancels"""

    bl_idname = "fresing.cylinder_rod_add"
    bl_label = "Add rod"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        self._rod, self._first = "", None
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, "")
        FRESING_OT_cylinder_add._status(self, context, "Click the rod (one part, with a ball at both ends)")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)       # nothing is made before the last click
        if asked:
            FRESING_OT_cylinder_add._end(self, context)
            return hover.passed(asked)
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            FRESING_OT_cylinder_add._end(self, context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            FRESING_OT_cylinder_add._status(self, context, "Missed the model: click " + (
                "one end of the rod" if self._rod else "the rod"))
            return {"RUNNING_MODAL"}
        scene = context.scene
        if not self._rod:
            reason = cylinders.check_parts(scene, [res[0]], [], one_part=True)
            got, ends = (None, reason) if reason else ball_pick.rod_ends(scene, res[0])
            if got is None and not reason:           # not certain: ask for its ends
                self._rod = res[0].name
                FRESING_OT_cylinder_add._status(self, context, f"{ends}. 1 of 2: click its first end: the ball, or "
                                                               "the socket or hole it sits in")
                return {"RUNNING_MODAL"}
            FRESING_OT_cylinder_add._end(self, context)
            if got is None:
                _say(context, self, reason, "WARNING")
                return {"CANCELLED"}
            return self._make(context, got, [(c, on) for c, _r, on in ends], res[0])
        end = click_end(res)
        if self._first is None:
            self._first = end
            FRESING_OT_cylinder_add._status(self, context, f"That is {end['words']}. 2 of 2: now click its other end")
            return {"RUNNING_MODAL"}
        FRESING_OT_cylinder_add._end(self, context)
        rod = scene.objects.get(self._rod)
        refs = [scene.objects.get(x["part"]) for x in (self._first, end)]
        if rod is None or None in refs:
            _say(context, self, "A part you clicked is not in the project any more: add the rod again", "ERROR")
            return {"CANCELLED"}
        pts = [joints._world_axis(ref, x["BALLS"]).translation for ref, x in zip(refs, (self._first, end))]
        return self._make(context, [rod], [(p, None if cylinders._inside(ref, [rod]) else ref)
                                           for p, ref in zip(pts, refs)])

    def _make(self, context, objs, ends, clicked=None):
        try:
            c, notes = cylinders.create_rod(context.scene, objs, *ends)
        except RuntimeError as exc:
            _say(context, self, str(exc), "ERROR")
            return {"CANCELLED"}
        more = [cylinders.label(p) for p in ball_pick.parts_of(objs) if clicked is not None and p != clicked]
        if more:                                     # never without a word: what goes along
            names = ", ".join(f"'{n}'" for n in more[:3]) + (f" and {plural(len(more) - 3, 'more part')}" if len(more) > 3 else "")
            notes.insert(0, f"{names} on it {'goes' if len(more) == 1 else 'go'} along (change it under Set-up)")
        _say(context, self, f"Rod '{c.name}' added: its ends sit in '{cylinders.label(c.frame.parent)}' and "
                            f"'{cylinders.label(c.pin.parent)}'" + (". " + " ".join(notes) if notes else ""))
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_cylinder_pins(bpy.types.Operator):
    """Click the two ends again: first the barrel's (machine side), then the rod's (moving part) – the pins, their holes,
    or the balls. The parts, stroke and mode stay. Esc cancels"""

    bl_idname = "fresing.cylinder_pins"
    bl_label = "Pins again"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _valid(context)

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        self._first, self._job = None, None
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, "")
        FRESING_OT_cylinder_add._status(self, context, "1 of 2: click the first end again (the barrel's, on the machine side): the pin, its hole, or the ball")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)       # task 0681: nothing changes before the second click
        if asked:
            FRESING_OT_cylinder_add._end(self, context)
            return hover.passed(asked)
        if self._job:
            return button_up(self, context, event)
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            FRESING_OT_cylinder_add._end(self, context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            return {"RUNNING_MODAL"}
        end = click_end(res)
        if self._first is None:
            self._first = end
            FRESING_OT_cylinder_add._status(self, context, f"That is {end['words']}. 2 of 2: now click the other end "
                                                           "(the rod's, on the moving part)")
            return {"RUNNING_MODAL"}
        FRESING_OT_cylinder_add._end(self, context)
        c = _active(context)
        job = {"first": self._first, "second": end, "cylinder": c.name}
        ends = "BALLS" if c.one_part else ends_of(self._first, end)
        if not ends:
            self._job = job
            return {"RUNNING_MODAL"}
        return make_ends(context, self, job, ends)


def repin(scene, c, barrel_click, rod_click, ends: str = "PINS"):
    """Give a cylinder new pins (clicks as (origin, direction, clicked part) in the current pose)."""
    # the clicks kept on the parts that were clicked, before anything moves (the arm may be turned)
    return repin_local(scene, c, cylinders.pin_click(*barrel_click), cylinders.pin_click(*rod_click), ends)


def repin_local(scene, c, pin_b, pin_r, ends: str = "PINS"):
    """Give a cylinder new ends (clicks kept on the clicked parts: ``cylinders.pin_click``). The parts, lengths, mode
    and place in the list stay. When the new ends do not work the cylinder stays as it was."""
    one_part = bool(c.one_part)
    name, mode, idx = c.name, c.mode, scene.fresing.cylinders_index
    lengths = (c.closed_length, c.full_stroke, c.measured)
    again = not one_part and "BALLS" in (ends, c.ends)        # task 0857a: other ends, another length and stroke …
    parts = (cylinders.barrel_objs(c), cylinders.rod_objs(c), cylinders.stage_objs(c))
    with own_chain.cad_pose(scene, cylinders.pose_objs(c)):           # task 0488a: its own chains only
        spec = cylinders.to_spec(cylinders.find(scene, name))
        if again:                                             # … unless the user typed the numbers
            c = cylinders.find(scene, name)
            cylinders.estimate(scene, c)
            again = abs(c.closed_length - lengths[0]) + abs(c.full_stroke - lengths[1]) < 1e-5
    cylinders.remove(scene, cylinders.find(scene, name))
    s = scene.fresing
    try:
        c, notes = cylinders.create_local(scene, parts[0], parts[1], pin_b, pin_r, name=name, stages=parts[2],
                                          ends=ends, one_part=one_part)
    except RuntimeError as exc:
        by_uid = {o.get(build.PROP_UID): o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS}
        cylinders.rebuild_from_specs(scene, [spec], by_uid)          # back as it was
        s.cylinders.move(len(s.cylinders) - 1, idx)
        s.cylinders_index = idx
        raise RuntimeError(f"{exc} {'The rod keeps its old ends' if one_part else 'The cylinder keeps its old pins'}") from exc
    if not one_part and not again:                                   # (a rod of one part: its own length, just read)
        c["closed_length"], c["full_stroke"], c["measured"] = lengths
    cylinders._carry_id(scene, c, spec.get("id"))                   # task 0776: the same cylinder, new pins
    s.cylinders.move(len(s.cylinders) - 1, idx)
    s.cylinders_index = idx
    c = s.cylinders[idx]
    if mode == "DRIVE":
        try:
            cylinders.set_mode(scene, c, "DRIVE")
        except RuntimeError as exc:
            notes.append(f"It follows its arm now: {exc}")
    c["_notes"] = " ".join(notes)
    return c


class FRESING_OT_cylinder_remove(bpy.types.Operator):
    """Removes the cylinder: its barrel and rod go back to their CAD place. The arm and its joint stay"""

    bl_idname = "fresing.cylinder_remove"
    bl_label = "Remove cylinder"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _active(context) is not None

    def execute(self, context):
        c = _active(context)
        name = c.name
        cylinders.remove(context.scene, c)
        _say(context, self, f"Cylinder '{name}' removed")
        return {"FINISHED"}


class FRESING_OT_cylinder_mode(bpy.types.Operator):
    """Follows the arm: the cylinder goes along with the arm. Drives the arm: you set the stroke and the arm's
    joint turns to match"""

    bl_idname = "fresing.cylinder_mode"
    bl_label = "Cylinder moves"
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(items=[("FOLLOW", "Follows the arm", ""), ("DRIVE", "Drives the arm", "")],
                       default="FOLLOW", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if properties.mode == "DRIVE":
            text = ("You set the stroke (how far the rod is out) and the arm's joint turns to match. The joint's limits "
                    "become the cylinder's: fully in … fully out")
            c = _active(context)
            if c is not None:
                j, reason = cylinders.arm_joint(context.scene, c)
                if j is None:
                    text += f". Not possible now: {reason}"
            return text
        return ("The cylinder goes along with whatever moves the arm (its joint, a pose, an animation step): the "
                "barrel turns about its pin, the rod slides so its eye stays on its pin")

    @classmethod
    def poll(cls, context):
        return _valid(context)

    def execute(self, context):
        c = _active(context)
        try:
            msg = cylinders.set_mode(context.scene, c, self.mode)
        except RuntimeError as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        if msg:
            _say(context, self, msg)
        return {"FINISHED"}


class FRESING_OT_cylinder_stroke(bpy.types.Operator):
    """Moves the rod fully in, fully out, or back to where it is in the CAD model; the arm moves to match"""

    bl_idname = "fresing.cylinder_stroke"
    bl_label = "Set stroke"
    bl_options = {"REGISTER", "UNDO"}

    target: EnumProperty(items=[("IN", "Fully in", ""), ("CAD", "CAD", ""), ("OUT", "Fully out", "")],
                         default="CAD", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        return {"IN": "Moves the rod fully in (stroke 0); the arm moves to match",
                "OUT": "Moves the rod fully out (the full stroke); the arm moves to match",
                "CAD": "Puts the arm back where it is in the CAD model, with the rod as drawn there"}[properties.target]

    @classmethod
    def poll(cls, context):
        c = _active(context)
        return c is not None and cylinders.is_valid(c) and c.mode == "DRIVE"

    def execute(self, context):
        scene = context.scene
        c = _active(context)
        try:
            if self.target == "CAD":
                j, reason = cylinders.arm_joint(scene, c)
                if j is None:
                    raise RuntimeError(reason)
                joints.set_value(j, 0.0)
                cylinders._update(scene)
            else:
                cylinders.set_stroke(scene, c, 0.0 if self.target == "IN" else c.full_stroke)
        except RuntimeError as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_cylinder_estimate(bpy.types.Operator):
    """Reads the closed length and the full stroke from the parts again: how far the piston can go back to the end
    cap and out to the gland. Check them against the cylinder's data sheet"""

    bl_idname = "fresing.cylinder_estimate"
    bl_label = "From the model"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _valid(context)

    def execute(self, context):
        scene = context.scene
        name = _active(context).name
        with own_chain.cad_pose(scene, cylinders.pose_objs(cylinders.find(scene, name))):
            measured = cylinders.estimate(scene, cylinders.find(scene, name))
        c = cylinders.find(scene, name)
        msg = cylinders.sync_limits(scene, c)
        how = ("measured from the piston, end cap and gland" if measured else
               "a rough guess (no piston or gland found): please type the data sheet's values")
        _say(context, self, f"Closed {units.show(c.closed_length, 'size', mdec=0)}, stroke "
                          f"{units.show(c.full_stroke, 'size', mdec=0)}: {how}"
             + (f". {msg}" if msg else ""))
        return {"FINISHED"}


class FRESING_OT_cylinder_parts(bpy.types.Operator):
    """Changes what the cylinder is made of, or which part holds a pin, using the selected parts; or selects the
    cylinder's parts"""

    bl_idname = "fresing.cylinder_parts"
    bl_label = "Cylinder parts"
    bl_options = {"REGISTER", "UNDO"}

    action: EnumProperty(items=[("BARREL", "Barrel", ""), ("ROD", "Rod", ""), ("STAGES", "Stages", ""),
                                ("NO_STAGES", "No stages", ""), ("BARREL_PIN", "Barrel pin on", ""),
                                ("ROD_PIN", "Rod pin on", ""), ("SELECT", "Select", ""), ("DROP", "Drop", "")],
                         default="SELECT", options={"SKIP_SAVE"})
    role: EnumProperty(items=[("BARREL", "Barrel", ""), ("ROD", "Rod", ""), ("STAGES", "Stages", "")],
                       default="BARREL", options={"SKIP_SAVE"})
    index: IntProperty(default=-1, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if properties.action == "DROP":
            what = {"BARREL": "barrel", "ROD": "rod", "STAGES": "stages"}[properties.role]
            return (f"Takes this one off the cylinder's {what}: it goes back to its CAD place and no longer moves "
                    "with the cylinder (the barrel and the rod keep at least one)")
        return {
            "BARREL": f"Adds the selected subassemblies or parts to this cylinder's barrel ({SEVERAL}). The travel "
                      "is read again from all its parts",
            "ROD": f"Adds the selected subassemblies or parts to this cylinder's rod ({SEVERAL}). The travel is read "
                   "again from all its parts",
            "STAGES": "Telescopic cylinder: adds the selected sections between the barrel and the rod; each slides out "
                      f"the same share of the rod's travel ({SEVERAL})",
            "NO_STAGES": "No telescopic sections: they go back to their CAD place",
            "BARREL_PIN": "The barrel's pin sits in the selected part instead (a part on the machine side that does "
                          "not move with the arm)",
            "ROD_PIN": "The rod's pin sits in the selected part instead (a part that moves with the arm)",
            "SELECT": "Selects the cylinder's parts in the view",
        }[properties.action]

    @classmethod
    def poll(cls, context):
        return _valid(context)

    def execute(self, context):
        scene = context.scene
        c = _active(context)
        if self.action == "SELECT":
            for ob in context.selected_objects:
                ob.select_set(False)
            tree = logic.Tree(scene)
            for m in cylinders.members(c):
                for d in [m] + tree.descendants(m):
                    if d.visible_get() and not d.hide_select:
                        d.select_set(True)
            return {"FINISHED"}
        now = {"barrel": cylinders.barrel_objs(c), "rod": cylinders.rod_objs(c), "stages": cylinders.stage_objs(c)}
        movers = selected_movers(context)
        if self.action == "DROP":
            key = self.role.lower()
            objs = now[key]
            if not 0 <= self.index < len(objs):
                return {"CANCELLED"}
            if key != "stages" and len(objs) == 1:
                _say(context, self, f"The {'rod' if c.one_part else key} needs at least one part: add the new one first",
                     "WARNING")
                return {"CANCELLED"}
            value = [o for i, o in enumerate(objs) if i != self.index]
        else:
            key = {"BARREL": "barrel", "ROD": "rod", "STAGES": "stages", "NO_STAGES": "stages",
                   "BARREL_PIN": "barrel_carrier", "ROD_PIN": "rod_carrier"}[self.action]
            if self.action == "NO_STAGES":
                value = []
            elif not movers:
                _say(context, self, "Nothing selected: click the part(s) first", "WARNING")
                return {"CANCELLED"}
            elif key.endswith("carrier"):
                ob = context.active_object if context.active_object in movers else movers[0]
                value = ob
            else:
                value, _rest, _taken = add_picks(now[key], [], movers)
        try:
            c = cylinders.rebuild(scene, c, **{key: value})
        except RuntimeError as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        if key in ("barrel", "rod"):
            # the travel read again from all its parts – unless it was typed (not measured) and still cannot be read
            name, was = c.name, (c.closed_length, c.full_stroke, c.measured)
            with own_chain.cad_pose(scene, cylinders.pose_objs(cylinders.find(scene, name))):
                now = cylinders.estimate(scene, cylinders.find(scene, name))
            c = cylinders.find(scene, name)
            if not (now or was[2]):
                c["closed_length"], c["full_stroke"], c["measured"] = was
            cylinders.sync_limits(scene, c)
        if self.action == "STAGES":
            _say(context, self, f"{plural(len(value), 'stage')}: each slides out "
                                "the same share of the rod's travel")
        elif key in ("barrel", "rod", "stages") and self.action != "NO_STAGES":
            word = "Rod" if cylinders.find(scene, c.name).one_part else key.capitalize()
            _say(context, self, f"{word}: {_names(value, 3)}" if value else "No stages")
        return {"FINISHED"}


CLASSES = (FRESING_OT_cylinder_pick_parts, FRESING_OT_cylinder_pick_view, FRESING_OT_cylinder_take_fixed,
           FRESING_OT_cylinder_ends, FRESING_OT_cylinder_add, FRESING_OT_cylinder_rod_add, FRESING_OT_cylinder_pins,
           FRESING_OT_cylinder_remove, FRESING_OT_cylinder_mode, FRESING_OT_cylinder_stroke,
           FRESING_OT_cylinder_estimate, FRESING_OT_cylinder_parts)
