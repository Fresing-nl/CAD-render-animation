"""Vehicles' long shapes made by helper programs, before they are needed (task 0836g). What they are: ``core/vehicles/ahead.py``.

``ensure(specs)`` makes what is missing and waits – from a thread, or where nobody is at the window. ``when_ready(op, context, specs, do,
what)`` is for buttons: everything there -> ``do(op, context)`` at once; else the shapes are made while the app stays usable, with the
progress in the status bar and Esc to stop, then ``do``. Nothing in the project changes before ``do``."""
from __future__ import annotations

import threading
import time

import bpy

from ..core import clash_pool
from ..core.vehicles import ahead, spec
from ..core.words import plural

IDLE = 30.0                                # s the helpers stay for the next vehicle
NEEDS = 700 << 20                          # bytes of free memory a helper should have
_LOCK = threading.RLock()                  # one at a time: two who want the same shape never make it twice
S: dict = {"pool": None, "last": 0.0, "closer": None, "job": None}


def _pool(n: int, full: bool) -> clash_pool.Pool:
    """Helpers for ``n`` jobs; those that are still up are used again."""
    p, most = S["pool"], clash_pool.default_helpers()
    free = clash_pool.free_memory()
    n = min(n, most, max(1, free // NEEDS) if free else most)
    # A single Full truck can mean 33 small jobs. Each helper loads its
    # own Blender, which costs much more than the shapes it is making.
    if full:
        n = min(n, 1)
    if p is not None:
        count = len(p.helpers)
        if (count == n if full else count >= n):
            return p
    close()
    from .. import winexe
    exe = bpy.app.binary_path
    p = S["pool"] = clash_pool.Pool(n, blender=exe if exe and winexe.is_blender_program(exe) else None, master_waits=True, master_helps=False)
    p.start()
    return p


def close() -> None:
    with _LOCK:
        p, S["pool"] = S["pool"], None
        if p is not None:
            p.close()


def _close_later() -> None:
    def look():
        with _LOCK:
            S["closer"] = None
            if S["pool"] is None:
                return
            if time.monotonic() - S["last"] >= IDLE - 1:
                close()
            else:
                _close_later()
    if S["closer"] is None:
        t = S["closer"] = threading.Timer(IDLE, look)
        t.daemon = True
        t.start()


def folder() -> str:
    from . import vehicles
    return vehicles._folder()


def ensure(specs, levels=ahead.LEVELS, base: str | None = None, say=None, stop=lambda: False, parts: bool = False) -> bool:
    """Make every long shape these vehicles need (``parts``: with wheels that turn, for vehicles that are coupled). ``say(share done)``; ``stop()`` True = give up (then False comes back)."""
    base = folder() if base is None else base
    if not ahead.missing(specs, base, levels, parts):
        return True
    full = any(spec.is_full(sp) for sp in specs)
    while not _LOCK.acquire(timeout=.1):
        if stop():
            return False
    try:
        jobs = ahead.missing(specs, base, levels, parts)                    # (another may have made them meanwhile)
        if not jobs:
            return True
        for f in _pool(len(jobs), full).run("vehicles.ahead.job", jobs, {}):
            if say is not None:
                say(f)
            if stop():
                close()                                              # (a helper in the middle of a shape is of no use any more)
                return False
        return True
    finally:
        try:
            if full:
                close()  # the shapes are on disk before the project builds its own meshes
            else:
                S["last"] = time.monotonic()
                _close_later()
        finally:
            _LOCK.release()


class Job:
    """The making of shapes beside the app, for a button that waits for them."""

    def __init__(self, specs, do, what: str, parts: bool = False):
        self.do, self.what, self.scene, self.parts = do, what, bpy.context.scene.name, parts
        self.share, self.stopped, self.over, self.error = 0.0, False, False, ""
        self.base = folder()
        self.specs = [dict(s) for s in specs]
        self.thread = threading.Thread(target=self._run, name="FR vehicle shapes", daemon=True)
        self.thread.start()

    def _run(self) -> None:
        try:
            ensure(self.specs, base=self.base, say=lambda f: setattr(self, "share", f), stop=lambda: self.stopped, parts=self.parts)
        except Exception as exc:  # noqa: BLE001 - ``do`` makes them itself, only slower
            print(f"Fresing Render: vehicles' shapes: {exc}")
        self.over = True


def when_ready(op, context, specs, do, what: str = "vehicle", parts: bool = False) -> set:
    jobs = ahead.missing(specs, folder(), parts=parts)
    if not jobs:
        return do(op, context)
    if bpy.app.background:
        ensure(specs, parts=parts)
        return do(op, context)
    if S["job"] is not None:
        op.report({"WARNING"}, "Vehicles are being made already: wait for them, or press Esc")
        return {"CANCELLED"}
    S["job"] = Job(specs, do, what, parts)
    from . import vehicle_hold
    vehicle_hold.start_soon("fresing.veh_shapes")
    op.report({"INFO"}, f"Making {plural(len(jobs), 'new shape')} first, once on this PC. Progress is in the bar at the bottom; Esc stops it")
    return {"CANCELLED"}                                             # (nothing changed yet: no undo step)


class FRESING_OT_veh_shapes(bpy.types.Operator):
    """Makes the shapes of new vehicles, once on this PC, then puts the vehicles there. You can go on working; Esc stops it"""
    bl_idname = "fresing.veh_shapes"
    bl_label = "Making vehicles"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        self.job = S["job"]
        if self.job is None:
            return {"CANCELLED"}
        wm = context.window_manager
        self.timer = wm.event_timer_add(.25, window=context.window)
        wm.progress_begin(0, 100)
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        return {"CANCELLED"}

    def cancel(self, context):
        self.job.stopped = True
        if S["job"] is self.job:
            S["job"] = None
        wm = context.window_manager
        wm.event_timer_remove(self.timer)
        wm.progress_end()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        from . import longjob
        j = self.job
        if longjob.swallow_undo(self, context, event, "making of the vehicles"):
            return {"RUNNING_MODAL"}
        if event.type == "ESC" and event.value == "PRESS" or context.scene is None or context.scene.name != j.scene:
            self.cancel(context)
            self.report({"INFO"}, "Stopped: nothing was changed")
            return {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        if not j.over:
            context.window_manager.progress_update(int(100 * j.share))
            context.workspace.status_text_set(f"Making the shapes of the {j.what}, once on this PC: {100 * j.share:.0f} % · Esc stops")
            return {"PASS_THROUGH"}
        self.cancel(context)
        try:
            return j.do(self, context)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            self.report({"WARNING"}, f"The {j.what} could not be made: {exc}")
            return {"CANCELLED"}


CLASSES = (FRESING_OT_veh_shapes,)


def unregister() -> None:
    if S["job"] is not None:
        S["job"].stopped = True
        S["job"] = None
    close()
