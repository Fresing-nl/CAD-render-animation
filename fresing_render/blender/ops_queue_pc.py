"""The PC's one render queue (task 0515, user tests V9): move a job up or down the list (any project's), and the one
question when the app closes while a later start waits ("3 jobs wait for 22:00 – keep the start?").

Ctrl+Q asks it (an add-on key in "Window"; its ``poll`` is true only while a later start waits, otherwise Blender's
own Ctrl+Q runs). The window's close button cannot be asked: then the start is kept (``queue.at_exit``)."""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from ..core import queue_store as qs
from . import queue


class FRESING_OT_queue_move(bpy.types.Operator):
    """Moves the selected job one place up or down the queue: the queue renders from the top. Jobs of other projects
    can be moved too"""

    bl_idname = "fresing.queue_move"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Move in the queue"

    step: IntProperty(default=-1, min=-1, max=1, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if properties.step < 0:
            return "Moves the selected job one place up: it renders sooner. Jobs of other projects can be moved too"
        return "Moves the selected job one place down: it renders later. Jobs of other projects can be moved too"

    @classmethod
    def poll(cls, context):
        s = getattr(context.scene, "fresing", None)
        return s is not None and 0 <= s.queue_index < len(s.queue)

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        job = s.queue[s.queue_index]
        if job.status == "RUNNING":
            self.report({"INFO"}, "This job is rendering now")
            return {"CANCELLED"}
        if not queue.may_change(scene, job):         # task 0551a: the Client view moves its own jobs only
            self.report({"INFO"}, queue.CLIENT_WORDS)
            return {"CANCELLED"}
        try:
            moved = queue.move_job(scene, job.job_id, self.step)
        except qs.Busy as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if not moved:
            return {"CANCELLED"}
        queue.redraw()
        return {"FINISHED"}


class FRESING_OT_queue_again(bpy.types.Operator):
    """Retries a stopped or failed job at the next start if the queue is running or you set Start later.
    Otherwise only this job starts now"""

    bl_idname = "fresing.queue_again"
    fr_try_gate = "starts a render"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Render again"

    job_id: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    with_waiting: BoolProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.with_waiting:
            return ("Puts this job back in the queue and starts all waiting jobs in order. "
                    "Other stopped or failed jobs stay out")
        return cls.__doc__

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        ids = [j.job_id for j in s.queue]
        jid = self.job_id or (ids[s.queue_index] if 0 <= s.queue_index < len(ids) else "")
        if jid not in ids:
            return {"CANCELLED"}
        s.queue_index = ids.index(jid)
        if not queue.may_change(scene, s.queue[s.queue_index]):
            self.report({"INFO"}, queue.CLIENT_WORDS)
            return {"CANCELLED"}
        try:
            if not queue.again(scene, jid):
                return {"CANCELLED"}
            if queue.is_running(scene):
                msg = "It waits again: it renders at the next Start queue"
            elif queue.delay_pending():
                msg = f"It waits again: it starts with the others at {queue.delay_clock()}"
            else:
                if self.with_waiting:
                    # Use Start queue itself for memory, clash and time checks.
                    return bpy.ops.fresing.queue_start("EXEC_DEFAULT" if bpy.app.background else "INVOKE_DEFAULT")
                queue.start(context, only={jid})
                msg = "Rendering this job again, in the background – only this one starts"
        except (qs.Busy, RuntimeError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        s.last_message = msg
        self.report({"INFO"}, msg)
        queue.redraw()
        return {"FINISHED"}


class FRESING_OT_queue_customer_copy(bpy.types.Operator):
    """Saves a copy of the finished video under a name you choose. An existing file keeps its name and the copy gets a number"""

    bl_idname = "fresing.queue_customer_copy"
    bl_label = "Save customer copy"

    job_id: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default="*.mp4", options={"HIDDEN"})

    def invoke(self, context, event):
        self.filepath = "Video.mp4"
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        from ..core import picture_file
        row = next((j for j in context.scene.fresing.queue if j.job_id == self.job_id), None)
        if not (row and row.status == "DONE" and row.kind == "ANIMATION" and row.output.lower().endswith(".mp4")
                and os.path.isfile(row.output) and queue.may_change(context.scene, row)):
            self.report({"WARNING"}, "Select a finished video that is still in its folder")
            return {"CANCELLED"}
        path = bpy.path.abspath(self.filepath)
        if not os.path.basename(path).strip():
            self.report({"WARNING"}, "Give the video a file name")
            return {"CANCELLED"}
        try:
            saved = picture_file.put(row.output, bpy.path.ensure_ext(path, ".mp4"))
        except (OSError, picture_file.Broken) as exc:
            self.report({"WARNING"}, f"Could not save the copy – {picture_file.words(exc)}")
            return {"CANCELLED"}
        context.scene.fresing.last_message = f"Saved a copy to {saved}"
        self.report({"INFO"}, context.scene.fresing.last_message)
        return {"FINISHED"}


def waiting_words() -> str:
    """'3 jobs wait for 22:00 – keep the start?' ('' when no later start waits)."""
    if not queue.delay_pending():
        return ""
    n = queue.waiting_count() if queue.pc_mode() else sum(
        1 for j in bpy.context.scene.fresing.queue if j.status == "WAITING")
    return qs.keep_start_words(n, queue.delay_clock()) if n else ""


def keep_and_quit(keep: bool) -> str:
    """What the question's buttons do: the renderer starts now and waits for the time (keep), or the start goes.
    Returns the renderer's folder ('' when none was started)."""
    qdir = ""
    if keep and queue.delay_pending():
        when = queue._DELAY["when"]
        try:
            queue.snapshot(bpy.context.scene)        # the open project's jobs: a copy as it is now
        except Exception as exc:  # noqa: BLE001 - its jobs then render the saved file
            print("Fresing Render: the queue's copy of the project was not made:", exc)
        try:                                         # task 0551a: also while a render still runs (it waits for it)
            qdir = queue.spawn_waiting(when)
        except Exception as exc:  # noqa: BLE001 - never stop the app from closing; say why
            print("Fresing Render: the later start was not kept:", exc)
    queue.cancel_delay()
    return qdir


class FRESING_OT_queue_quit(bpy.types.Operator):
    """Closes the app. While the render queue waits for a later start, it asks first whether to keep that start: the
    renderer then waits for the time by itself"""

    bl_idname = "fresing.queue_quit"
    bl_label = "Quit"

    answer: EnumProperty(items=[("ASK", "Ask", ""), ("KEEP", "Keep the start", ""), ("DROP", "Cancel the start", "")],
                         default="ASK", options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return queue.delay_pending()                  # otherwise Ctrl+Q is Blender's own

    def invoke(self, context, event):
        if self.answer != "ASK":
            return self.execute(context)
        text = waiting_words()
        if not text:
            return self.execute(context)

        def draw(menu, _context):
            layout = menu.layout
            layout.operator_context = "EXEC_DEFAULT"
            if queue.is_running(context.scene):     # task 0551a (0515 #2): it waits for the render too
                layout.label(text=queue.renderer_busy_words(queue.delay_clock()), icon="INFO")
            else:
                layout.label(text="The renderer waits for the time by itself; the PC must stay on", icon="INFO")
            o = layout.operator(FRESING_OT_queue_quit.bl_idname, text="Keep the start and quit", icon="TIME")
            o.answer = "KEEP"
            o = layout.operator(FRESING_OT_queue_quit.bl_idname, text="Cancel the start and quit", icon="CANCEL")
            o.answer = "DROP"

        context.window_manager.popup_menu(draw, title=text, icon="QUESTION")
        return {"CANCELLED"}

    def execute(self, context):
        keep_and_quit(self.answer != "DROP")
        bpy.ops.wm.quit_blender("INVOKE_DEFAULT")    # Blender's own question about unsaved changes still comes
        return {"FINISHED"}


class FRESING_OT_queue_later(bpy.types.Operator):
    """Leaves the queue as it is: nothing starts now. Close other programs and start again, or use Start later and
    close the app – the renderer then has the PC's memory to itself"""

    bl_idname = "fresing.queue_later"
    fr_client_view = "the memory question's Later (task 0551a) – the queue acts on the Client view's own project only"
    bl_label = "Later"

    def execute(self, context):
        msg = "Not started – the jobs wait in 7 Render queue"
        context.scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


def ask_memory(op, context, prop: str = "memory_ok"):
    """Task 0551a (0552 F7): before a renderer starts, when the project will not fit in the PC's free memory, say so
    with Start anyway / Later – never start silently into an out-of-memory kill. Returns {"CANCELLED"} when it asked
    (the answer runs the operator again), None when it fits."""
    if getattr(op, prop, False) or bpy.app.background or queue.is_running(context.scene):
        return None
    from . import server_link
    note = "" if server_link.is_on() else queue.memory_words(context.scene)     # task 0878b: not this PC's memory
    if not note:
        return None
    idname = op.bl_idname

    def draw(menu, _context):
        layout = menu.layout
        layout.operator_context = "INVOKE_DEFAULT"
        o = layout.operator(idname, text="Start anyway", icon="PLAY")
        setattr(o, prop, True)
        layout.operator(FRESING_OT_queue_later.bl_idname, text="Later", icon="TIME")

    context.window_manager.popup_menu(draw, title=note, icon="ERROR")
    return {"CANCELLED"}


CLASSES = (FRESING_OT_queue_move, FRESING_OT_queue_again, FRESING_OT_queue_customer_copy,
           FRESING_OT_queue_quit, FRESING_OT_queue_later)
_KEYMAPS: list = []


def register() -> None:
    queue.register_runtime()
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:                                    # a background run: no keys
        return
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    kmi = km.keymap_items.new(FRESING_OT_queue_quit.bl_idname, "Q", "PRESS", ctrl=True, head=True)
    _KEYMAPS.append((km, kmi))


def unregister() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()
