"""File > Model for 3D printing… (task 0871): the window, the making (progress, Cancel) and what came out.

The choices are the project's (``scene.fresing.printing``, a joint's ``print_moves`` / ``print_style``); the window draws
them and says before anything is made what a scale does (``blender/print_model.Reading``). Make runs
``fresing.print_model`` in the main window as a job: the parts are read (once), the work runs in a program of its own,
Esc or Cancel ends that program, and the last set of files stays as it was (``core/print_set``, task 0935). When it is done a second window lists the pieces, the joints and what was changed."""

from __future__ import annotations

import atexit
import os
import time

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import print_model as core
from ..core import print_set
from ..core.words import plural
from . import files, form_window, longjob, print_model, ui

STATE: dict = {"running": False, "share": 0.0, "text": "", "task": None, "reading": None, "result": None, "folder": "",
               "where": "", "trial": None, "opens": 0.0}
SHOWN = 5                                                       # rows of a list before "… and n more"


def _status(context, text) -> None:
    try:
        context.workspace.status_text_set(text)
    except (AttributeError, RuntimeError):
        pass


def _redraw(context) -> None:
    for win in getattr(getattr(context, "window_manager", None), "windows", []) or []:
        for area in win.screen.areas:
            area.tag_redraw()


def _and(words: str) -> str:
    return f". {words}" if words else ""


def place_words(scene, ratio: float) -> tuple:
    """Two lines before anything is made: the folder, and what happens to the set that is there (looked at once a second)."""
    out, mine = print_model.folder(scene), print_model.marks()
    key = (out, round(ratio, 2), tuple(mine))
    old = STATE.get("place")
    if old is None or old[0] != key or time.monotonic() - old[1] > 1.0:
        old = STATE["place"] = (key, time.monotonic(), print_set.plan_words(out, ratio, mine))
    return old[2]


def reading(context, again: bool = False):
    """The look at the machine the window's words come from: made when the window opens, kept until Look again."""
    key = (context.scene.session_uid, tuple(j.name for j in print_model.ticked(context.scene)))
    if STATE["reading"] is None or again or STATE["reading"][0] != key:
        STATE["reading"] = (key, print_model.Reading(context))
    return STATE["reading"][1]


# ---- the joints tried before Make (task 1010) -----------------------------------------------------------------------

BY_ITSELF = 400                                                 # parts: a bigger machine is tried at a click
QUIET = 1.0                                                     # s without a change before it starts


class _Try:
    """One trial: for which choices, since when they stand still, the program, what it said."""

    def __init__(self, key: str):
        self.key, self.since, self.task, self.got, self.error, self.asked = key, time.monotonic(), None, None, "", False

    def stop(self) -> None:
        if self.task is not None:
            self.task.cancel()
            self.task = None


def stop_trial() -> None:
    """The window closed, Make took over, the app ends: its program goes too."""
    if STATE["trial"] is not None:
        STATE["trial"].stop()
        STATE["trial"] = None


def trial_step(context, force: bool = False) -> bool:
    """One look at the trial (a timer's, or a test's): start it when the choices stand still, take what it said. True = there
    is something new to draw."""
    scene = context.scene
    if STATE["running"] or not print_model.ticked(scene):
        stop_trial()
        return False
    r = reading(context)
    key = print_model.trial_key(scene, r)
    t = STATE["trial"]
    if t is None or t.key != key:
        stop_trial()
        t = STATE["trial"] = _Try(key)
        t.asked = force
        if not force:
            return True
    t.asked = t.asked or force
    if t.task is not None:
        was = (t.task.share, t.task.text)
        if not t.task.poll():
            return (t.task.share, t.task.text) != was
        t.got, t.error, t.task = t.task.result, t.task.error, None
        return True
    if t.got is not None or t.error or not (t.asked or r.count <= BY_ITSELF and time.monotonic() - t.since > QUIET):
        return False
    try:
        t.task = print_model.Trial(*print_model.collect_joints(context))
    except (ValueError, OSError, RuntimeError) as e:
        t.error = str(e)
    return True


def _trial_timer():
    """Runs while the window is open."""
    try:
        if STATE["running"] or not form_window.is_open(FRESING_OT_print_model.bl_idname):
            stop_trial()
            if not STATE["running"] and time.monotonic() < STATE["opens"]:
                return 0.3                                      # the window is still on its way
            return None
        wm = bpy.context.window_manager
        with bpy.context.temp_override(window=next(w for w in wm.windows if w.parent is None)):
            if trial_step(bpy.context):
                _redraw(bpy.context)
    except (RuntimeError, ReferenceError, StopIteration, AttributeError) as e:
        print("Fresing Render, the joints before Make:", e)
        stop_trial()
        return None
    return 0.3


def trial_now(scene, r):
    """The trial of the choices as they stand, or None: it is of other ones."""
    t = STATE["trial"]
    return t if t is not None and t.key == print_model.trial_key(scene, r) else None


def trial_line(scene, r) -> tuple:
    """(words, icon, may be started by hand): one line that is always there."""
    t = trial_now(scene, r)
    if not print_model.ticked(scene):
        return "No joint is ticked: the model is stiff", "INFO", False
    if t is not None and t.got is not None:
        n, bad = len(t.got["joints"]), len(t.got["stiff"])
        look = sum(1 for j in t.got["joints"] if j["warn"])
        if bad or look:
            return f"Tried: {n - look} of {n + bad} joints move freely", "ERROR", False
        return ("Tried: the joint moves freely" if n == 1 else f"Tried: all {n} joints move freely"), "CHECKMARK", False
    if t is not None and t.error:
        return f"Could not be tried: {t.error}", "ERROR", False
    if t is not None and t.task is not None:
        return f"Trying the joints: {int(100 * t.task.share)} %", "SORTTIME", False
    if r.count > BY_ITSELF:
        return "The joints were not tried yet", "QUESTION", True
    return "The joints are tried in a moment", "SORTTIME", False


class FRESING_OT_print_try(bpy.types.Operator):
    """Works the joints out now, before you make the model: which go together by hand and move, which would be printed stiff
    and what helps. On a big machine this takes a while; you can keep working"""

    bl_idname = "fresing.print_try"
    bl_label = "Try the joints"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        trial_step(context, force=True)
        if not bpy.app.background and not bpy.app.timers.is_registered(_trial_timer):
            bpy.app.timers.register(_trial_timer, first_interval=0.3)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_print_eye(bpy.types.Operator):
    """Tries a wider eye in this print or prints the joint fixed. The original model keeps its shape and movement"""

    bl_idname = "fresing.print_eye"
    bl_label = "Hinge on the print"
    bl_options = {"INTERNAL", "UNDO"}

    joint: StringProperty(options={"HIDDEN"}, description="Which hinge to print")
    choice: EnumProperty(items=[("FIXED", "Print it fixed", "Join the two sides in the print"),
                                ("THICK", "Thicker on the print only", "Try a wider hinge eye and check the movement again")])

    def execute(self, context):
        j = context.scene.fresing.joints.get(self.joint)
        if j is None or j.frame is None:
            self.report({"WARNING"}, "The hinge is gone. Press Look again in Model for 3D printing.")
            return {"CANCELLED"}
        key = j.frame.session_uid
        if self.choice == "FIXED":
            j.print_moves = False
            print_model.WIDER.discard(key)
        elif key in print_model.WIDER:
            print_model.WIDER.remove(key)
        else:
            print_model.WIDER.add(key)
        stop_trial()
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_print_colour(bpy.types.Operator):
    """Prints this colour with the other one of the two spools: light becomes dark, dark becomes light"""

    bl_idname = "fresing.print_colour"
    bl_label = "Light or dark"
    bl_options = {"INTERNAL", "UNDO"}

    colour: StringProperty(name="Colour", options={"HIDDEN"}, description="The machine's colour, #RRGGBB")

    def execute(self, context):
        now = print_model.swapped(context.scene)
        now = [c for c in now if c != self.colour] if self.colour in now else [*now, self.colour]
        context.scene.fresing.print_swap = " ".join(now)
        _redraw(context)
        return {"FINISHED"}


def _list(col, context, title: str, rows: list, icon: str = "NONE") -> None:
    if not rows:
        return
    col.label(text=title, icon=icon)
    sub = col.column(align=True)
    sub.enabled = False
    for t in rows[:SHOWN]:
        ui.wrap(sub, context, t)
    if len(rows) > SHOWN:
        sub.label(text=f"… and {len(rows) - SHOWN} more (all of them are on the picture sheet)")


def size_words(scene, r) -> tuple:
    """(the scale, the machine's size on the print as text)."""
    s = scene.fresing.printing
    n = print_model.ratio(s, r.longest)
    a, b, c = (x * 1000.0 / n for x in r.size)
    return n, f"1 : {n:.4g}  =  {a:.0f} × {b:.0f} × {c:.0f} mm assembled"


LOOPS_OUT = "Leave these chains out"


def before_words(scene, r) -> dict:
    """What this scale does, before anything is made: {"thick": [...], "gone": [...], "joints": [...], "look": [...],
    "still": [...], "left": [...]} – the same words Make's list has. ``joints`` stay stiff, ``look`` = they move, but …: from
    the trial when it is done, before that a chain that holds a joint and what is plainly too small."""
    st = core.settings(print_model.settings(scene, r.longest))
    n = st["ratio"]
    gone = [f"{c} × {name}" for name, c in r.gone(n, st["wall"], st["small"])]
    eye = print_model.eye_needed(st)
    t = trial_now(scene, r)
    tried = t.got if t is not None else None
    thick = tried["thick"] if tried else [
        f"{name}: about {t:.2f} mm, minimum wall {st['wall']:g} mm" for name, t in r.thin(n, st["wall"], st["small"])]
    small = [words for _n, words in tried["stiff"]] if tried else [
        f"{name}: the chain {loop} runs over wheels on both its sides and is printed as one stiff piece. Tick {LOOPS_OUT}"
        for name, loop in r.loops.items()]
    look = [f"{j['name']}: moves, but {j['warn']}" for j in tried["joints"] if j["warn"]] + tried["look"] if tried else []
    for j in print_model.ticked(scene):
        f, room = r.eye_room(j, n, eye)
        if f > 1.0 and tried is None and j.name not in r.loops:
            small.append(f"{j.name}: eye needs {eye:.1f} mm, {room}. Try about 1 : {core.round_scale(n / f)}")
    return {"thick": thick, "pins": tried["pins"] if tried else [], "gone": gone, "joints": small, "look": look,
            "still": [f"{n}: {why}" for n, why in r.still], "left": [f"{n}: {why}" for n, why in r.left]}


class FRESING_OT_print_model(bpy.types.Operator):
    """Makes a model of the machine for a 3D printer that moves like the machine: closed pieces that fit your printer,
    joints with their pins and stops, and a picture sheet that says how it goes together. Pick the size and the printer,
    then press Make; the files go to a folder of their own"""

    bl_idname = "fresing.print_model"
    fr_try_gate = "writes the model out to files"
    fr_form = "window"
    bl_label = "Model for 3D printing"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and not STATE["running"]

    def invoke(self, context, event):
        why = print_model.why_not(context)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        print_model.WIDER.clear()
        reading(context, again=True)
        STATE["opens"] = time.monotonic() + 20.0
        if not bpy.app.background and not bpy.app.timers.is_registered(_trial_timer):
            bpy.app.timers.register(_trial_timer, first_interval=0.6)
        return form_window.open(self, context, width=470, height=860, title="Model for 3D printing", confirm="Make",
                                icon="MESH_CUBE", min_width=400)

    def draw(self, context):
        draw_form(self.layout, context)

    def execute(self, context):
        why = print_model.why_not(context)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        stop_trial()
        try:
            job, meshes = print_model.collect(context)
            out = print_model.folder(context.scene)
            self._task = print_model.Task(job, meshes, out)
        except (ValueError, OSError) as e:
            self.report({"ERROR"}, f"The model could not be started: {e}")
            return {"CANCELLED"}
        STATE.update(running=True, share=0.0, text="Starting", task=self._task, folder=out, result=None, where="")
        if bpy.app.background or context.window is None:
            while not self._task.poll():
                self._wait()
            return self._finish(context)
        wm = context.window_manager
        self._timer = wm.event_timer_add(0.2, window=context.window)
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    @staticmethod
    def _wait():
        time.sleep(0.05)

    _timer = None
    _task = None

    def _finish(self, context):
        STATE.update(running=False, task=None)
        t = self._task
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        _status(context, None)
        _redraw(context)
        if t.error:
            context.scene.fresing.last_message = f"The model for 3D printing was not made: {t.error}{_and(t.where)}"
            self.report({"ERROR"}, context.scene.fresing.last_message)
            return {"CANCELLED"}
        STATE.update(result=t.result, folder=t.out, where=t.where)
        msg = print_model.summary(t.result) + _and(t.where)
        context.scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        if not bpy.app.background:
            bpy.app.timers.register(_show_result, first_interval=0.3)
        return {"FINISHED"}

    def cancel(self, _context):                                    # another project, the app closes (task 0973)
        if self._task is not None:
            self._task.cancel()
        STATE.update(running=False, task=None)

    def modal(self, context, event):
        if longjob.swallow_undo(self, context, event, "model for 3D printing"):
            return {"RUNNING_MODAL"}
        t = self._task
        if event.type == "ESC" or t.done and t.result is None and not t.error:
            t.cancel()
            STATE.update(running=False, task=None)
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
            _status(context, None)
            _redraw(context)
            context.scene.fresing.last_message = "The model for 3D printing was cancelled" + _and(t.where)
            self.report({"INFO"}, context.scene.fresing.last_message)
            return {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        if t.poll():
            return self._finish(context)
        if (t.share, t.text) != (STATE["share"], STATE["text"]):
            STATE.update(share=t.share, text=t.text)
            _status(context, f"Model for 3D printing: {t.text} ({int(100 * t.share)} %) – Esc cancels")
            _redraw(context)
        return {"RUNNING_MODAL"}


def draw_form(layout, context) -> None:
    scene = context.scene
    s = scene.fresing.printing
    r = reading(context)
    col = layout.column()
    col.use_property_split = False
    col.prop(s, "title", text="Name", placeholder=print_model.title(scene))
    ui.gap(col)
    # 1: how big
    col.label(text="How big")
    col.row().prop(s, "size_by", expand=True)
    if s.size_by == "SCALE":
        col.row().prop(s, "scale_pick", expand=True)
        if s.scale_pick == "OWN":
            col.prop(s, "scale_own")
    else:
        col.prop(s, "length")
    row = col.row()
    row.label(text=size_words(scene, r)[1])
    row.operator(FRESING_OT_print_look.bl_idname, text="", icon="FILE_REFRESH")
    ui.hint(col, context, "Make spreads the pieces over as many beds as needed.")
    ui.gap(col)
    # 2: the printer
    col.label(text="Printer")
    col.prop(s, "printer", text="")
    if s.printer == "OWN":
        col.row().prop(s, "space", text="")
        col.prop(s, "wall")
    col.prop(s, "how")
    ui.gap(col)
    # 3: what moves
    js = print_model.rows(scene)
    head = col.row()
    head.label(text="What moves")
    if js:
        head.label(text=f"{len(print_model.ticked(scene))} of {len(js)}")
    box = col.column(align=True)
    st = core.settings(print_model.settings(scene, r.longest))
    eye = print_model.eye_needed(st)
    trial = trial_now(scene, r)
    refused = dict(trial.got["stiff"]) if trial and trial.got else {}
    for j in js[:24]:
        row = box.row(align=True)
        row.prop(j, "print_moves", text=j.name)
        sub = row.row(align=True)
        sub.enabled = j.print_moves
        sub.prop(j, "print_style", text="")
        if j.print_moves and j.kind == "ROTATE" and j.print_style in ("AUTO", "HINGE", "LOOSE"):
            factor, room = r.eye_room(j, st["ratio"], eye)
            wide = print_model.wider(j)
            if wide or (j.name in refused if trial and trial.got else factor > 1):
                ui.hint(box, context, f"{j.name} needs a {eye:.1f} mm eye. {room}.")
                buttons = box.row(align=True)
                for choice, label in (("FIXED", "Print it fixed"), ("THICK", "Thicker on the print only")):
                    op = buttons.operator("fresing.print_eye", text=label, depress=wide and choice == "THICK")
                    op.joint, op.choice = j.name, choice
    if len(js) > 24:
        box.label(text=f"… and {len(js) - 24} more joints, as they are ticked")
    if not js:
        ui.hint(box, context, "No joints yet: the model is printed stiff. Add them in 4 Motion > Joints.")
    else:
        col.prop(s, "pin")
        row = col.row()
        row.prop(s, "own_gap")
        sub = row.row()
        sub.enabled = s.own_gap
        sub.prop(s, "gap", text="mm")
        words, icon, ask = trial_line(scene, r)
        row = col.row()
        row.label(text=words, icon=icon)
        sub = row.row()
        sub.enabled = ask
        sub.operator(FRESING_OT_print_try.bl_idname)
    if r.has_loop:
        col.prop(scene.fresing, "print_loops_out")
    col.prop(s, "strip")
    ui.gap(col)
    # 4: the plate
    col.prop(s, "base")
    if s.base:
        col.row().prop(s, "letters", expand=True)
        col.prop(s, "logo")
        row = col.row()
        row.prop(s, "ground")
        sub = row.row()
        sub.enabled = s.ground
        sub.prop(s, "trench", text="mm deep")
    ui.gap(col)
    more = ui.fold(col, "print_more", "More", icon="PREFERENCES")
    if more is not None:
        more.prop(s, "small")
        more.prop(s, "inside")
        more.prop(s, "infill")
        more.prop(scene.fresing, "print_room")
        more.prop(scene.fresing, "print_two")
        if scene.fresing.print_two:
            box = more.column(align=True)
            for c, names, tone in print_model.tones(scene, r)[:12]:
                row = box.split(factor=0.7, align=True)
                row.label(text=names, icon="DOT")
                row.operator(FRESING_OT_print_colour.bl_idname, text="Light" if tone == "light" else "Dark").colour = c
        more.prop(s, "folder")
    # where it goes: always two lines, so nothing below moves (task 0935)
    ui.gap(col)
    name, what = place_words(scene, print_model.settings(scene, r.longest)["ratio"])
    col.label(text=f"Goes into “{name}”", icon="FILE_FOLDER")
    row = col.row()
    row.active = False
    row.label(text=what, icon="BLANK1")
    # 5: what this size does
    w = before_words(scene, r)
    ui.gap(col)
    col.label(text="At this size")
    info = col.column()
    if not any(w.values()):
        ui.hint(info, context, "No thin or small parts found in this check.")
    _list(info, context, "Cannot move – printed stiff", w["joints"], "ERROR")
    _list(info, context, "Moves, but look at this", w["look"], "INFO")
    _list(info, context, "Not ticked – printed stiff", w["still"])
    _list(info, context, "Left out, between parts that move", w["left"])
    _list(info, context, "Replaced by a pin or thread", w["pins"])
    trial = trial_now(scene, r)
    title = "Made thicker in the trial" if trial and trial.got else "May need thickening (estimate)"
    _list(info, context, title, w["thick"])
    _list(info, context, "Left out, too small", w["gone"])
    if s.inside:
        ui.hint(info, context, "Parts nobody sees from outside are left out too: Make looks for them.")


class FRESING_OT_print_look(bpy.types.Operator):
    """Looks at the machine again: press it after you showed, hid or moved parts while this window was open"""

    bl_idname = "fresing.print_look"
    bl_label = "Look again"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        reading(context, again=True)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_print_cancel(bpy.types.Operator):
    """Stops making the model for 3D printing. The files of the last time stay as they were"""

    bl_idname = "fresing.print_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return STATE["task"] is not None

    def execute(self, context):
        STATE["task"].cancel()
        return {"FINISHED"}


def _show_result():
    try:
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
            bpy.ops.fresing.print_result("INVOKE_DEFAULT")
    except (RuntimeError, IndexError):
        pass
    return None


class FRESING_OT_print_result(bpy.types.Operator):
    """What came out of the last model for 3D printing: the pieces, the joints, and what was changed or left out"""

    bl_idname = "fresing.print_result"
    fr_form = "window"
    bl_label = "Your model for 3D printing"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return STATE["result"] is not None

    def invoke(self, context, event):
        return form_window.open(self, context, width=470, height=620, title="Your model for 3D printing", confirm=None,
                                icon="MESH_CUBE", min_width=400)

    def draw(self, context):
        draw_result(self.layout, context, STATE["result"], STATE["folder"])

    def execute(self, context):
        return {"FINISHED"}


def draw_result(layout, context, got: dict | None, folder: str) -> None:
    col = layout.column()
    if got is None:                                            # nothing made since the app started
        ui.hint(col, context, "Nothing was made yet: File > Model for 3D printing…")
        return
    grams = sum(p["grams"] for p in got["pieces"])
    col.label(text=f"{plural(len(got['pieces']), 'piece')} on {plural(got['beds'], 'bed')}, about {grams:.0f} g", icon="CHECKMARK")
    if STATE["where"]:
        ui.hint(col, context, STATE["where"])
    if got["wrong"]:
        _list(col, context, "Did not pass the check: do not print these", [f"{n}: {w}" for n, _k, w in got["wrong"]], "ERROR")
    row = col.row(align=True)
    row.operator(FRESING_OT_print_open.bl_idname, text="Open the picture sheet", icon="FILE_IMAGE").what = "SHEET"
    row.operator(FRESING_OT_print_open.bl_idname, text="Show in folder", icon="FILE_FOLDER").what = "FOLDER"
    ui.gap(col)
    if got["joints"]:
        col.label(text="Joints that work")
        sub = col.column(align=True)
        for j in got["joints"]:
            t = f"{j['name']}: " + ("on a thread" if j["style"] == "THREAD" else f"eye {j['eye']:.1f} mm"
                                    + (f" (the scale gives {j['was']:.1f})" if j["was"] and j["eye"] > 1.02 * j["was"] else ""))
            if j.get("warn"):
                ui.wrap(sub, context, f"{t} – {j['warn']}", icon="ERROR")
            else:
                sub.label(text=t, icon="CHECKMARK")
        ui.gap(col)
    if got["bought"]:
        col.label(text="To buy")
        sub = col.column(align=True)
        for what, n in got["bought"]:
            sub.label(text=f"{n} × {what}", icon="DOT")
        ui.gap(col)
    notes = got["notes"]
    _list(col, context, "Joints", [t for k, _n, t in notes if k == "joint"], "ERROR")
    _list(col, context, "Look at this", [t for k, _n, t in notes if k in ("loose", "held", "bump", "deep", "stand", "thin")])
    _list(col, context, "Left out", [t for k, _n, t in notes if k in ("left", "lost", "small")])
    _list(col, context, "Replaced by a pin or thread", [t for k, _n, t in notes if k == "pin"])
    _list(col, context, "Made thicker or mended", [t for k, _n, t in notes if k in ("thick", "sheet", "hole", "mend")])


class FRESING_OT_print_open(bpy.types.Operator):
    """Opens what was made: the picture sheet (PDF) or the folder with the files for your slicer"""

    bl_idname = "fresing.print_open"
    bl_label = "Open"
    bl_options = {"INTERNAL"}

    what: EnumProperty(name="What", items=[("SHEET", "Picture sheet", "The PDF with the pieces and how they go together"),
                                           ("FOLDER", "Folder", "The folder with the files")],
                       description="What to open")

    def execute(self, context):
        got = STATE["result"] or {}
        sheet = next((f for f in got.get("files", []) if f.lower().endswith(".pdf")), "")
        path = os.path.join(STATE["folder"], sheet or core.LIST)
        why = files.open_path(path) if self.what == "SHEET" else files.show_in_folder(path)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


def menu_line(layout) -> None:
    """The File menu's line, under Export mesh…"""
    if STATE["running"]:
        layout.operator(FRESING_OT_print_cancel.bl_idname, icon="CANCEL",
                        text=f"Cancel the model for 3D printing ({int(100 * STATE['share'])} %)")
        return
    layout.operator_context = "INVOKE_DEFAULT"
    layout.operator(FRESING_OT_print_model.bl_idname, text="Model for 3D printing…", icon="MESH_CUBE")


atexit.register(stop_trial)
CLASSES = (FRESING_OT_print_eye, FRESING_OT_print_model, FRESING_OT_print_look, FRESING_OT_print_try, FRESING_OT_print_colour, FRESING_OT_print_cancel, FRESING_OT_print_result,
           FRESING_OT_print_open)
