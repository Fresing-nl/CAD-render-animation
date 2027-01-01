"""The buttons, clicks and keys of the review of the motions (task 0779). What they do is in ``review_marks``; what is
drawn in ``ui_review``.

* The card is drawn in the 3D view, so its clicks come through ``fresing.review_press`` (left mouse, first in the "3D
  View" keymap): a press beside the card goes on to the view as before.
* A button that changes the project (Try, Apply, Reset, Checked) runs as an operator of its own from a timer
  (``later``): a button called inside another one would leave no undo step.
* Keys: only with a card open and the mouse over its 3D view. Esc passes on when there is nothing to put back.
"""

from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, IntProperty, StringProperty

from ..core import review_bar as B
from . import longjob, ui_review
from . import review_marks as M
from . import review_proposals as P

LOOKS = "the list and the test move of the review: the model is moved and put back, nothing is changed (task 0779)"
WITH_TRY = "it only looks: the model is moved and put back, the open try stays (task 0779)"
TICK = 0.05


def later(idname: str, **props) -> None:
    """Run ``fresing.<idname>`` as a button of its own, after this event (its undo step is its own)."""
    if bpy.app.background:
        getattr(bpy.ops.fresing, idname)("EXEC_DEFAULT", **props)
        return

    def run():
        win, area, region = ui_review.view_of()
        if win is None:
            return None
        try:
            with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
                getattr(bpy.ops.fresing, idname)("INVOKE_DEFAULT", True, **props)
        except RuntimeError as exc:
            M.S["said"] = str(exc).strip().removeprefix("Error: ")
        M.redraw()
        return None
    bpy.app.timers.register(run, first_interval=0.0)


def _undo_step(message: str) -> None:
    from . import review_try
    review_try._undo_step(message)


def leave_try(scene) -> str:
    """Back, next, another row, closing: an open try is put back first and said so."""
    from . import review_try as RT
    if RT.STAMP not in scene:
        return ""
    said = M.end_try(scene, keep=False)
    if RT.STAMP not in scene:
        _undo_step("Reset the try")
    return said


def _say_no(op, text: str) -> set:
    M.S["said"] = text
    op.report({"WARNING"}, text)
    M.redraw()
    return {"CANCELLED"}


# ------------------------------------------------------------------------------------------------ the list

# The row and the filter are get / set properties, never ``update=``: Blender works the whole scene out again after any
# set of a property with an update (task 0498) – and the list would then be read again for ever.
_ROW = [-1]
_FILTER = [2]


def _get_row(_self) -> int:
    return _ROW[0]


def _set_row(self, i: int) -> None:
    """A click on a row of the list opens its card."""
    _ROW[0] = i
    rows = self.fresing_review_rows
    if not M._FILLING[0] and 0 <= i < len(rows):
        context = bpy.context
        key = rows[i].key
        M.go(context, key, leave_try(context.scene))


def _get_filter(_self) -> int:
    return _FILTER[0]


def _set_filter(_self, v: int) -> None:
    _FILTER[0] = v
    M._fill(bpy.context.scene)


class FRReviewRow(bpy.types.PropertyGroup):
    """One line of the list (its name is Blender's own ``name``); the rest is in ``review_marks``."""
    key: StringProperty(options={"SKIP_SAVE"})


class FRESING_OT_review_go(bpy.types.Operator):
    """Opens the card of a motion over the 3D view: its parts light up and its row is picked in the side panel"""

    bl_idname = "fresing.review_go"
    bl_label = "Open a motion's card"
    bl_options = {"INTERNAL"}
    fr_client_view = LOOKS
    fr_with_try = "an open try is put back first, in words"

    way: EnumProperty(items=[("KEY", "This one", "The motion named by its key"),
                             ("NEXT", "Next", "The next motion of the list"),
                             ("BACK", "Back", "The motion before this one")], default="KEY",
                      options={"HIDDEN", "SKIP_SAVE"})
    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        scene = context.scene
        if M.S["rows"] is None or M.S["scene"] != scene.name:
            M.refresh(scene)
        key = self.key if self.way == "KEY" else M.beside(1 if self.way == "NEXT" else -1)
        if not key:
            M.S["said"] = "This is the last motion of the list" if self.way == "NEXT" else \
                "This is the first motion of the list"
            M.redraw()
            return {"CANCELLED"}
        said = leave_try(scene)
        return {"FINISHED"} if M.go(context, key, said) else {"CANCELLED"}


class FRESING_OT_review_next_open(bpy.types.Operator):
    """Opens the card of the next motion that is not checked yet"""

    bl_idname = "fresing.review_next_open"
    bl_label = "Go to the next unchecked"
    bl_options = {"INTERNAL"}
    fr_with_try = "an open try is put back first, in words"

    def execute(self, context):
        if M.S["rows"] is None or M.S["scene"] != context.scene.name:
            M.refresh(context.scene)
        rows = M.S["rows"]
        key = M.beside(1, unchecked=True) if M.current() is not None else \
            next((r["key"] for r in rows if r["mark"] != "stands"), "")
        if not key:
            text = "Every motion is checked" if all(r["mark"] == "stands" for r in rows) else \
                "This is the last motion that is not checked"
            M.S["said"] = text
            self.report({"INFO"}, text)
            M.redraw()
            return {"CANCELLED"}
        return {"FINISHED"} if M.go(context, key, leave_try(context.scene)) else {"CANCELLED"}


class FRESING_OT_review_close(bpy.types.Operator):
    """Closes the card over the 3D view. A value that is being tried is put back; the list stays"""

    bl_idname = "fresing.review_close"
    bl_label = "Close the card"
    bl_options = {"INTERNAL"}
    fr_client_view = LOOKS
    fr_with_try = "an open try is put back first, in words"

    def execute(self, context):
        said = leave_try(context.scene)
        M.close()
        M.S["said"] = said
        return {"FINISHED"}


class FRESING_OT_review_notes(bpy.types.Operator):
    """Settles whose review notes lie beside the project. Nothing is deleted: a folder of notes that is not this
    project's stays, under another name"""

    bl_idname = "fresing.review_notes"
    bl_label = "The project's review notes"
    bl_options = {"INTERNAL"}
    fr_with_try = "it only settles which folder the review notes lie in; the model and the open try stay (task 0835h)"

    action: EnumProperty(
        items=[("TAKE", "Use them", "The notes beside the project are this project's: go on with them"),
               ("ASIDE", "Start new notes", "The folder in the way gets another name; this project gets its own notes"),
               ("BRING", "Copy them here", "This project gets its own copy of its notes, beside it"),
               ("NEW", "Start new notes", "This project starts with no marks and cards")],
        options={"HIDDEN", "SKIP_SAVE"}, description="What to do with the notes")

    def execute(self, context):
        from ..core.review_store import Refused
        from . import review_things as R
        if M.locked(context.scene):
            return _say_no(self, "In the Client view the motions can only be looked at")
        try:
            said = R.solve(context.scene, self.action)
        except Refused as exc:
            M.changed()
            return _say_no(self, str(exc))
        M.changed()
        M.S["said"] = said
        self.report({"INFO"}, said)
        M.redraw()
        return {"FINISHED"}


# ------------------------------------------------------------------------------------------------ the test move

class FRESING_OT_review_move(bpy.types.Operator):
    """Moves the model through this motion once – to one end, to the other and back – and puts it back exactly as it
    stood. Press it again, or Esc, to stop. Nothing in the project changes"""

    bl_idname = "fresing.review_move"
    bl_label = "Test move"
    bl_options = {"INTERNAL"}
    fr_client_view = LOOKS
    fr_with_try = WITH_TRY

    drag: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The slider is dragged by the mouse")

    def execute(self, context):
        """Without a window (tests): the whole way at once, at 5 moments, and back."""
        why = M.start_move(context.scene)
        if why:
            return _say_no(self, why)
        mv = M.S["move"]
        try:
            for k in range(5):
                mv.at_time(k / 4 * M.SECONDS)
                context.view_layer.update()
        finally:
            M.stop_move()
        return {"FINISHED"}

    def invoke(self, context, event):
        if bpy.app.background or context.window is None:
            return self.execute(context)
        if M.S["move"] is not None:                       # pressed while it plays: stop
            M.stop_move()
            return {"FINISHED"}
        why = M.start_move(context.scene)
        if why:
            return _say_no(self, why)
        self._mv = M.S["move"]
        self._mv.playing = not self.drag
        self._timer = None if self.drag else context.window_manager.event_timer_add(1 / 30, window=context.window)
        self._area, self._region = context.area, context.region
        context.window_manager.modal_handler_add(self)
        if self.drag:
            self._to(context, event)
        M.redraw()
        return {"RUNNING_MODAL"}

    def _to(self, context, event) -> None:
        lay, cx, _cy = ui_review.placed(self._area, self._region, self._area.spaces.active.region_3d, context.scene)
        it = next((i for i in lay["items"] if i["id"] == "slider"), None) if lay is not None else None
        if it is not None:
            m = self._mv.m
            at = B.slider_at(it, event.mouse_x - self._region.x - cx)
            self._mv.to(m["lo"] + (m["hi"] - m["lo"]) * at)
            M.redraw()

    def _end(self, context) -> set:
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
        if M.S["move"] is self._mv:
            M.stop_move()
        M.redraw()
        return {"FINISHED"}

    def cancel(self, context) -> None:
        self._end(context)

    def modal(self, context, event):
        if M.S["move"] is not self._mv:                   # stopped by the button, a save, an undo, another motion
            return self._end(context)
        if longjob.is_undo(event):                        # the model stands as before first, then the key undoes
            self._end(context)
            return {"FINISHED", "PASS_THROUGH"}
        if self.drag:
            if event.type == "MOUSEMOVE":
                self._to(context, event)
            elif event.type in {"ESC", "RIGHTMOUSE"} or (event.type == "LEFTMOUSE" and event.value == "RELEASE"):
                return self._end(context)
            return {"RUNNING_MODAL"}
        if event.type == "ESC" and event.value == "PRESS":
            return self._end(context)
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        try:
            more = self._mv.at_time(time.perf_counter() - self._mv.t0)
        except Exception as exc:  # noqa: BLE001 – put back, said in words, never left half way
            self._end(context)
            return _say_no(self, f"The test move stopped: {exc}")
        M.redraw()
        return {"RUNNING_MODAL"} if more else self._end(context)


# ------------------------------------------------------------------------------------------------ try, apply, mark

class FRESING_OT_review_card_try(bpy.types.Operator):
    """Tries the typed value on the model: the model takes it at once, nothing counts until Apply"""

    bl_idname = "fresing.review_card_try"
    bl_label = "Try"
    bl_options = {"INTERNAL"}
    fr_with_try = "it opens a try (an open one is reset first)"

    field: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Which value of the card")
    text: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The typed value")

    def execute(self, context):
        from . import review_try as RT
        had = RT.STAMP in context.scene
        try:
            words = M.try_value(context.scene, self.field, self.text)
        except M.No as exc:
            if had and RT.STAMP not in context.scene:
                _undo_step("Reset the try")
            return _say_no(self, str(exc))
        _undo_step(f"Try: {words}")
        M.redraw()
        return {"FINISHED"}


class FRESING_OT_review_card_end(bpy.types.Operator):
    """Keeps the tried value (Apply) or puts the value from before back (Reset)"""

    bl_idname = "fresing.review_card_end"
    bl_label = "Apply or Reset"
    bl_options = {"INTERNAL"}
    fr_with_try = "it closes the try"

    keep: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Keep the tried value")

    def execute(self, context):
        if M.locked(context.scene):
            return _say_no(self, "In the Client view the motions can only be looked at")
        said = M.end_try(context.scene, self.keep)
        if not said:
            return _say_no(self, "No value is being tried")
        self.report({"INFO"}, said)
        _undo_step(said)
        M.redraw()
        return {"FINISHED"}


class FRESING_OT_review_mark(bpy.types.Operator):
    """Marks this motion as checked, with your name and the date, and opens the next one that is not checked. The mark
    is kept beside the project and falls off by itself when the motion changes"""

    bl_idname = "fresing.review_mark"
    bl_label = "Checked – next"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        try:
            key = M.mark(context.scene)
        except M.No as exc:
            return _say_no(self, str(exc))
        said = M.S["said"]
        if key:
            M.go(context, key, said)
        else:
            M.S["said"] = said + ". Every motion is checked"
            M.redraw()
        return {"FINISHED"}


# ------------------------------------------------------------------------------------------------ the checks

class FRESING_OT_review_check(bpy.types.Operator):
    """Moves every motion of the list at 5 to 8 places and looks for clashes, parts left behind and rods that come
    out. About 1 to 3 seconds per motion on a big model; the model is put back after each one. Stop works after the
    motion being checked"""

    bl_idname = "fresing.review_check"
    bl_label = "Check the motions"
    bl_options = {"UNDO"}

    only: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="One motion's key (empty: all of them)")

    def execute(self, context):
        try:
            job = M.job_start(context.scene, self.only)
        except M.No as exc:
            return _say_no(self, str(exc))
        job.run()
        self.report({"INFO"}, M.job_end(context.scene))
        return {"FINISHED"}

    def invoke(self, context, event):
        if bpy.app.background or context.window is None:
            return self.execute(context)
        try:
            M.job_start(context.scene, self.only)
        except M.No as exc:
            return _say_no(self, str(exc))
        self._scene = context.scene.name
        self._timer = context.window_manager.event_timer_add(0.02, window=context.window)
        context.window_manager.modal_handler_add(self)
        M.redraw()
        return {"RUNNING_MODAL"}

    def _over(self, context) -> set:
        context.window_manager.event_timer_remove(self._timer)
        scene = bpy.data.scenes.get(self._scene)
        if scene is None:
            M.S["job"] = None
            return {"CANCELLED"}
        self.report({"INFO"}, M.job_end(scene))
        return {"FINISHED"}

    def cancel(self, context) -> None:
        M.S["job"] = None

    def modal(self, context, event):
        job = M.S["job"]
        if job is None:                                   # another project was opened
            context.window_manager.event_timer_remove(self._timer)
            return {"CANCELLED"}
        if longjob.swallow_undo(self, context, event, "check of the motions"):
            return {"RUNNING_MODAL"}
        if event.type == "ESC" and event.value == "PRESS":
            job.stop()
            M.S["words"] = "Stopping after this motion…"
            return {"RUNNING_MODAL"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        try:
            more = job.step(TICK)
        except Exception as exc:  # noqa: BLE001 – said in words, never a panel that stays "checking"
            context.window_manager.event_timer_remove(self._timer)
            M.S["job"] = None
            return _say_no(self, f"The check stopped: {exc}")
        M.S["words"] = job.words
        M.redraw()
        return {"RUNNING_MODAL"} if more else self._over(context)


class FRESING_OT_review_check_stop(bpy.types.Operator):
    """Stops the check after the motion it is at (up to 7 seconds on a big model). What was checked so far is kept"""

    bl_idname = "fresing.review_check_stop"
    bl_label = "Stop"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return M.S["job"] is not None

    def execute(self, context):
        M.S["job"].stop()
        M.S["words"] = "Stopping after this motion…"
        M.redraw()
        return {"FINISHED"}


# ------------------------------------------------------------------------------------------------ typing a value

class FRESING_OT_review_type(bpy.types.Operator):
    """Type a value into the card's box: Enter tries it on the model, Esc leaves it as it was"""

    bl_idname = "fresing.review_type"
    bl_label = "Type a value to try"
    bl_options = {"INTERNAL"}
    fr_with_try = "it only types; Enter opens the try"

    def invoke(self, context, event):
        f = M.chip()
        if M.locked(context.scene) or M.S["card"] is None:
            return {"CANCELLED"}
        if f is None or f["switch"]:
            return _say_no(self, M.S["card"]["no_try"] or "There is no value to type here")
        M.stop_move()
        M.S["typed"] = ""
        self._key = M.S["key"]
        context.window_manager.modal_handler_add(self)
        M.redraw()
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        S = M.S
        if S["typed"] is None or S["key"] != self._key or not S["on"]:
            return {"CANCELLED"}
        if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE", "MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE"} \
                or event.type.startswith("TIMER"):
            return {"PASS_THROUGH"}
        if event.value != "PRESS":
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"}:
            return self._try()
        if event.type in {"LEFTMOUSE", "RIGHTMOUSE"}:     # Try on the card tries it; a click elsewhere leaves it
            area = context.area
            it, _x = ui_review.at(context, area, context.region, event.mouse_region_x, event.mouse_region_y)
            if it is not None and it["id"] == "try":
                return self._try()
            if it is not None and it["id"] in ("box", "card"):
                return {"RUNNING_MODAL"}
            S["typed"] = None
            M.redraw()
            return {"FINISHED", "PASS_THROUGH"}
        if event.type == "ESC":
            S["typed"] = None
            M.redraw()
            return {"FINISHED"}
        if event.type == "BACK_SPACE":
            S["typed"] = "" if event.ctrl else S["typed"][:-1]
        elif event.unicode and event.unicode.isprintable() and not (event.ctrl or event.alt):
            S["typed"] = (S["typed"] + event.unicode)[:24]
        M.redraw()
        return {"RUNNING_MODAL"}

    def _try(self) -> set:
        text, M.S["typed"] = M.S["typed"], None
        if text.strip():
            later("review_card_try", field=M.S["field"], text=text)
        M.redraw()
        return {"FINISHED"}


# ------------------------------------------------------------------------------------------------ mouse and keys

def press(id: str) -> None:
    """A button of the card."""
    from . import review_try as RT
    S = M.S
    if id.startswith("p_"):
        press_proposal(id)
    elif id in ("back", "next"):
        later("review_go", way="BACK" if id == "back" else "NEXT")
    elif id == "close":
        later("review_close")
    elif id == "small":
        S["small"] = not S["small"]
    elif id == "play":
        later("review_move")
    elif id == "box":
        later("review_type")
    elif id == "try" and S["typed"]:
        text, S["typed"] = S["typed"], None
        later("review_card_try", field=S["field"], text=text)
    elif id in ("apply", "reset") and RT.STAMP in bpy.context.scene:
        later("review_card_end", keep=id == "apply")
    elif id == "mark":
        later("review_mark")
    elif id == "check":
        later("review_check", only=S["key"])
    elif id.startswith("field:"):
        f = M.chip(id[6:])
        if f is not None and f["switch"]:
            later("review_card_try", field=f["id"])
        elif f is not None:
            S["field"] = f["id"]
            later("review_type")
    M.redraw()


def press_proposal(id: str) -> None:
    """A button of a proposal's card."""
    card = P.current()
    if card is None:
        return
    if id in ("p_back", "p_next"):
        mine = [c for c in P.S["order"] if P.S["cards"][c]["run"] == card["run"]]
        i = mine.index(card["id"]) + (1 if id == "p_next" else -1)
        if 0 <= i < len(mine):
            later("proposal_open", card=mine[i])
    elif id == "p_close":
        P.close()
    elif id == "p_all":
        later("proposal_accept_all", run=card["run"])
    elif id in ("p_accept", "p_skip") and card["state"] == P.WAITING:
        later("proposal_" + id[2:], card=card["id"])


class FRESING_OT_proposal_open(bpy.types.Operator):
    """Opens what a helper proposed over the 3D view: the parts it is about light up, and the card says what would change
    and what the checks say. Nothing changes until Accept"""

    bl_idname = "fresing.proposal_open"
    bl_label = "Open a proposed change"
    bl_options = {"INTERNAL"}
    fr_with_try = "an open try is put back first, in words"

    card: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The card's id")

    @classmethod
    def description(cls, context, properties):
        from . import ui_world_ai
        card = P.S["cards"].get(properties.card)
        if card and "world" in card and card["state"] == P.WAITING:
            ui_world_ai.highlight(card["id"])
            return card["title"] + ". Open the card to check the change at its mark"
        return " ".join(cls.__doc__.split())

    def execute(self, context):
        said = leave_try(context.scene)
        if not P.open_card(context.scene, self.card):
            return _proposal_no(self, "That card is gone")
        P.S["said"] = said
        return {"FINISHED"}


def _proposal_no(op, text: str) -> set:
    P.S["said"] = text
    op.report({"WARNING"}, text)
    M.redraw()
    return {"CANCELLED"}


def _go_on(context, card: str) -> None:
    """The next waiting card opens when the one that was open is dealt with; after the last one the bar stays on it."""
    if P.S["open"] == card:
        after = P.after(card)
        if after:
            P.open_card(context.scene, after)


class FRESING_OT_proposal_accept(bpy.types.Operator):
    """Writes what this card proposes into the project and checks it. Ctrl+Z takes the whole card back"""

    bl_idname = "fresing.proposal_accept"
    bl_label = "Accept"
    bl_options = {"INTERNAL"}

    card: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The card's id")

    def execute(self, context):
        try:
            card = P.accept(context.scene, self.card)      # its undo step is pushed there
        except P.No as exc:
            if self.card in P.S["cards"]:
                P.S["cards"][self.card]["said"] = str(exc)
            return _proposal_no(self, str(exc))
        P.S["said"] = "Accepted: " + card["title"] + "".join(f". {n}" for n in card["notes"])
        self.report({"INFO"}, P.S["said"])
        if all(c["level"] == "fine" for c in card["checks"]):
            _go_on(context, self.card)                     # a remark: the card stays, so it is read
        M.redraw()
        return {"FINISHED"}


class FRESING_OT_proposal_skip(bpy.types.Operator):
    """Leaves the project as it is and puts this card out of the way. The change list remembers that it was skipped"""

    bl_idname = "fresing.proposal_skip"
    bl_label = "Skip"
    bl_options = {"INTERNAL"}
    fr_with_try = "it changes nothing in the project"

    card: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The card's id")

    def execute(self, context):
        try:
            P.skip(context.scene, self.card)
        except P.No as exc:
            return _proposal_no(self, str(exc))
        P.S["said"] = "Skipped: " + P.S["cards"][self.card]["title"]
        _go_on(context, self.card)
        M.redraw()
        return {"FINISHED"}


class FRESING_OT_proposal_accept_all(bpy.types.Operator):
    """Accepts every waiting card of this request in its order, one undo step each. It stops at the first one with a
    problem, or whose value was changed meanwhile, and opens that card"""

    bl_idname = "fresing.proposal_accept_all"
    bl_label = "Accept all"
    bl_options = {"INTERNAL"}

    run: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The request's id")

    def execute(self, context):
        P.S["said"] = P.accept_all(context.scene, self.run)
        self.report({"INFO"}, P.S["said"])
        if P.S["open"]:
            P.open_card(context.scene, P.S["open"])
        M.redraw()
        return {"FINISHED"}


class FRESING_OT_review_press(bpy.types.Operator):
    """A click on the review's card over the 3D view"""

    bl_idname = "fresing.review_press"
    bl_label = "Click on the review's card"
    bl_options = {"INTERNAL"}
    fr_client_view = LOOKS

    @classmethod
    def poll(cls, context):
        from . import ui_world_ai
        return (ui_review.shows() or bool(ui_world_ai.VIEW["spots"])) and context.area is not None and context.area.type == "VIEW_3D"

    def invoke(self, context, event):
        it, _x = ui_review.at(context, context.area, context.region, event.mouse_region_x, event.mouse_region_y)
        if it is None:
            from . import ui_world_ai
            if cid := ui_world_ai.hit(context, event):
                later("proposal_open", card=cid)
                return {"FINISHED"}
            return {"PASS_THROUGH"}
        if it["id"] == "slider":
            bpy.ops.fresing.review_move("INVOKE_DEFAULT", drag=True)
        elif it["id"] != "card":
            press(it["id"])
        return {"FINISHED"}


class FRESING_OT_review_hover(bpy.types.Operator):
    """Says what a piece of the review's card does while the mouse is over it"""

    bl_idname = "fresing.review_hover"
    bl_label = "The review's card under the mouse"
    bl_options = {"INTERNAL"}
    fr_client_view = LOOKS

    @classmethod
    def poll(cls, context):
        from . import ui_world_ai
        return ui_review.shows() or bool(ui_world_ai.VIEW["spots"])

    def invoke(self, context, event):
        from . import ui_world_ai
        ui_world_ai.highlight(ui_world_ai.hit(context, event))
        it, _x = ui_review.at(context, context.area, context.region, event.mouse_region_x, event.mouse_region_y)
        id = it["id"] if it is not None and it["id"] != "card" else ""
        if id != M.S["hover"]:
            M.S["hover"] = id
            if context.area is not None:
                context.area.tag_redraw()
        return {"PASS_THROUGH"}


class FRESING_OT_review_key(bpy.types.Operator):
    """The review's keys while a card is open and the mouse is over the 3D view: the arrows go back and next, T types a
    value, Enter applies a tried value or marks the motion as checked, Esc puts a tried value back"""

    bl_idname = "fresing.review_key"
    bl_label = "Review: key"
    bl_options = {"INTERNAL"}
    fr_client_view = LOOKS

    do: EnumProperty(items=[("BACK", "Back", "The motion before this one"), ("NEXT", "Next", "The next motion"),
                            ("TYPE", "Type", "Type a value to try"),
                            ("ENTER", "Enter", "Apply a tried value, else checked and next"),
                            ("ESC", "Esc", "Put a tried value back")], options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return ui_review.shows() and M.S["move"] is None and M.S["job"] is None and context.area is not None \
            and context.area.type == "VIEW_3D" and context.area == ui_review.view_of(context)[1]

    def invoke(self, context, event):
        from . import review_try as RT
        trying = RT.STAMP in context.scene
        lock = M.locked(context.scene)
        if context.region is None or context.region.type != "WINDOW":
            return {"PASS_THROUGH"}
        if not M.S["on"]:                                 # a helper's proposal is the open card
            id = {"BACK": "p_back", "NEXT": "p_next", "ENTER": "p_accept"}.get(self.do, "")
            if lock or not id:
                return {"PASS_THROUGH"}
            press(id)
        elif self.do in ("BACK", "NEXT"):
            press(self.do.lower())
        elif lock or (self.do == "ESC" and not trying):
            return {"PASS_THROUGH"}
        elif self.do == "TYPE":
            press("box")
        elif self.do == "ESC":
            press("reset")
        else:
            press("apply" if trying else "mark")
        return {"FINISHED"}


CLASSES = (FRReviewRow, FRESING_OT_review_notes, FRESING_OT_review_go, FRESING_OT_review_next_open, FRESING_OT_review_close,
           FRESING_OT_review_move, FRESING_OT_review_card_try, FRESING_OT_review_card_end, FRESING_OT_review_mark,
           FRESING_OT_review_check, FRESING_OT_review_check_stop, FRESING_OT_review_type, FRESING_OT_review_press,
           FRESING_OT_review_hover, FRESING_OT_review_key, FRESING_OT_proposal_open, FRESING_OT_proposal_accept,
           FRESING_OT_proposal_skip, FRESING_OT_proposal_accept_all)
_KEYMAPS: list = []
# All in the keymap "Frames": Blender looks there before every other one of the 3D view (measured in the real app: an
# arrow, Esc or T in "3D View" never came – Frames, the parts' picture and the app's own T took them first)
KEYS = (("LEFT_ARROW", "BACK"), ("RIGHT_ARROW", "NEXT"), ("T", "TYPE"), ("RET", "ENTER"), ("NUMPAD_ENTER", "ENTER"),
        ("ESC", "ESC"))


def _esc_is_ours() -> bool:
    """A tried value stands on the open card: Esc puts it back (and does not end the parts' picture)."""
    from . import review_try as RT
    return bool(M.S["on"]) and RT.STAMP in bpy.context.scene and not M.locked(bpy.context.scene)


def register() -> None:
    WM = bpy.types.WindowManager
    WM.fresing_review_rows = CollectionProperty(type=FRReviewRow)
    WM.fresing_review_index = IntProperty(
        name="Motion", default=-1, get=_get_row, set=_set_row, options={"SKIP_SAVE"},
        description="The motion whose card is open. Click another one: its parts light up and its card opens")
    WM.fresing_review_filter = EnumProperty(
        name="Show", get=_get_filter, set=_set_filter, options={"SKIP_SAVE"},
        description="Which motions the list shows",
        items=[("OPEN", "Unchecked", "Only the motions that are not checked yet, or changed since"),
               ("SAYS", "Remarks", "Only the motions where a check says something"),
               ("ALL", "All", "Every motion of the project, from the base outwards")])
    M.register()
    from . import part_show, ui_world_ai
    ui_world_ai.register()
    part_show.ESC_FIRST.append(_esc_is_ours)
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_review_press.bl_idname, "LEFTMOUSE", "PRESS", head=True)))
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_review_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))
    km = kc.keymaps.new(name="Frames", space_type="EMPTY")
    for key, do in KEYS:
        kmi = km.keymap_items.new(FRESING_OT_review_key.bl_idname, key, "PRESS", head=True)
        kmi.properties.do = do
        _KEYMAPS.append((km, kmi))


def unregister() -> None:
    from . import ui_world_ai
    ui_world_ai.unregister()
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()
    from . import part_show
    if _esc_is_ours in part_show.ESC_FIRST:
        part_show.ESC_FIRST.remove(_esc_is_ours)
    M.close_quietly()
    M.unregister()
    for name in ("fresing_review_rows", "fresing_review_index", "fresing_review_filter"):
        if hasattr(bpy.types.WindowManager, name):
            delattr(bpy.types.WindowManager, name)
