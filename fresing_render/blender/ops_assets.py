"""Fresing Settings > Assets: the button Check the pack (task 0357).

It reads every file of the pack and compares size and sha256 with the pack's own list (``assets_pack.verify``) in a
helper thread, so the window stays alive while a big pack is read; a timer redraws the window until the answer is
there. In a background Blender it runs at once. The answer is kept in ``STATE`` (the page and the PC check read it).
"""

from __future__ import annotations

import threading
import time

import bpy

from ..core import assets_pack as ap
from ..core import assets_view as view
from . import assets

STATE: dict = {"state": "idle", "text": "", "ok": None, "done": 0, "total": 0, "seconds": 0.0, "thread": None}


def reset() -> None:
    STATE.update(state="idle", text="", ok=None, done=0, total=0, seconds=0.0, thread=None)


def _work(pack: ap.Pack) -> None:
    t0 = time.time()

    def progress(done, total):
        STATE["done"], STATE["total"] = done, total

    try:
        v = ap.verify(pack, progress)
        text = view.check_text(v, time.time() - t0)
        STATE.update(ok=v.ok, text=text, seconds=time.time() - t0)
    except Exception as exc:  # noqa: BLE001 - never a traceback in the window
        STATE.update(ok=False, text=f"The pack could not be checked: {exc}", seconds=time.time() - t0)
    STATE["state"] = "done"


def check_now(pack: ap.Pack | None = None) -> str:
    """Check at once (tests, the PC check, a background Blender); returns the result line."""
    pack = pack or assets.registry().pack
    reset()
    if pack is None:
        STATE.update(state="done", ok=False, text=view.NO_PACK)
        return STATE["text"]
    STATE["state"] = "running"
    _work(pack)
    return STATE["text"]


def _redraw():
    wm = bpy.context.window_manager
    for win in wm.windows:
        for area in win.screen.areas:
            area.tag_redraw()
    return None if STATE["state"] != "running" else 0.3


class FRESING_OT_assets_check(bpy.types.Operator):
    """Reads every file of the Fresing assets pack and compares its size and checksum with the pack's own list.
    Takes a few seconds for a big pack. It changes nothing"""

    bl_idname = "fresing.assets_check"
    bl_label = "Check the pack"

    @classmethod
    def poll(cls, context):
        return STATE["state"] != "running"

    def execute(self, context):
        pack = assets.registry().pack
        if pack is None:
            reset()
            STATE.update(state="done", ok=False, text=view.NO_PACK)
            return {"CANCELLED"}
        if bpy.app.background:
            check_now(pack)
            return {"FINISHED"}
        reset()
        STATE["state"] = "running"
        t = threading.Thread(target=_work, args=(pack,), name="fresing-assets-check", daemon=True)
        STATE["thread"] = t
        t.start()
        bpy.app.timers.register(_redraw, first_interval=0.3)
        return {"FINISHED"}


CLASSES = (FRESING_OT_assets_check,)
