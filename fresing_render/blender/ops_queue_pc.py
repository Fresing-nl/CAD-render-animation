"""The PC's one render queue (task 0515, user tests V9): move a job up or down the list (any project's), and the one
question when the app closes while a later start waits ("3 jobs wait for 22:00 – keep the start?").

Ctrl+Q asks it (an add-on key in "Window"; its ``poll`` is true only while a later start waits, otherwise Blender's
own Ctrl+Q runs). The window's close button cannot be asked: then the start is kept (``queue.at_exit``)."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, IntProperty

from ..core import queue_store as qs
from . import queue


class FRESING_OT_queue_move(bpy.types.Operator):
    """Moves the selected job one place up or down the queue: the queue renders from the top. Jobs of other projects
    can be moved too"""

    bl_idname = "fresing.queue_move"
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
        if not queue.move_job(scene, job.job_id, self.step):
            return {"CANCELLED"}
        queue.redraw()
        return {"FINISHED"}


def waiting_words() -> str:
    """'3 jobs wait for 22:00 – keep the start?' ('' when no later start waits)."""
    if not queue.delay_pending():
        return ""
    n = queue.waiting_count() if queue.pc_mode() else sum(
        1 for j in bpy.context.scene.fresing.queue if j.status in qs.PENDING)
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
        qdir = queue.spawn_waiting(when)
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


CLASSES = (FRESING_OT_queue_move, FRESING_OT_queue_quit)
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
