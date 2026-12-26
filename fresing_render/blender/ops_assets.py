"""Fresing Settings > Assets: the button Check the pack (task 0357), and "Use the new Fresing looks" (task 0359).

**Use the new Fresing looks** (``fresing.assets_use_new``; the Fresing menu, Settings > Assets, the hint in 3 Looks)
opens a function window: what changes (``assets.changes``, by part – ``core/assets_use.rows``) and two small Draft
pictures from the active camera, now and with the new looks. The pictures come from a background Blender
(``assets_preview_runner.py``) that opens a COPY of the project (``bpy.data.libraries.write`` – no save handler runs,
nothing of the open project is touched) and makes the change there; **Cancel** therefore changes nothing. **OK** runs
``assets.apply``: a backup first (0246), then the change as the operator's one undo step. Not in the Client view
(``fresing.assets_use_new`` is not in ``lock.ALLOWED``).

It reads every file of the pack and compares size and sha256 with the pack's own list (``assets_pack.verify``) in a
helper thread, so the window stays alive while a big pack is read; a timer redraws the window until the answer is
there. In a background Blender it runs at once. The answer is kept in ``STATE`` (the page and the PC check read it).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import bpy

from ..core import assets_pack as ap
from ..core import assets_use as use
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


# ---------------------------------------------------------------------------
# Use the new Fresing looks (task 0359)
# ---------------------------------------------------------------------------

RUNNER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets_preview_runner.py")
PACKAGE = __package__.rsplit(".", 1)[0]
PACKAGE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LONGEST = 320                                      # the Draft pictures' long side, px

PICTURES: dict = {"state": "idle", "proc": None, "folder": "", "text": "", "seconds": 0.0, "started": 0.0,
                  "now": 0, "after": 0, "gen": 0, "log": None}
_PREVIEWS: dict = {"coll": None}


def why_not(context) -> str:
    """"" when "Use the new Fresing looks" can run, else one line why not."""
    from . import compat, lock
    scene = context.scene
    if scene is None:
        return use.NO_PACK
    try:
        locked = lock.scene_locked(context)
    except Exception:  # noqa: BLE001
        locked = False
    reg = assets.registry()
    blocked = compat.blocked(scene)
    return use.offer(reg.pack is not None, assets.use_pack(), locked, blocked or "")


def changes(scene) -> list:
    try:
        return assets.changes(scene)
    except Exception as exc:  # noqa: BLE001 - the window says nothing changes rather than a traceback
        print("Fresing Render (assets): what changes –", exc)
        return []


def offered(scene) -> str:
    """The 3 Looks hint's line ("" = no hint): a code project with a pack there, or newer looks for a pack project.
    Answers from memory (it is drawn)."""
    try:
        reg = assets.registry()
        if reg.pack is None:
            return ""
        src = assets.source(scene)
        newer = src == "pack" and assets.version(scene) != reg.version
        return use.hint(src, True, assets.use_pack(), assets.version(scene), reg.version, newer)
    except Exception:  # noqa: BLE001
        return ""


# the pictures ---------------------------------------------------------------

def _previews():
    if _PREVIEWS["coll"] is None:
        import bpy.utils.previews
        _PREVIEWS["coll"] = bpy.utils.previews.new()
    return _PREVIEWS["coll"]


def _command(folder: str) -> list:
    from .. import winexe
    exe = bpy.app.binary_path
    if exe and winexe.is_blender_program(exe):
        return [exe, "--background", "--python", RUNNER, "--", folder, PACKAGE]
    return [sys.executable, RUNNER, folder, os.path.basename(PACKAGE_DIR)]


def write_copy(path: str) -> None:
    """A copy of the open project for the pictures: every scene and what it uses, file paths absolute. No save
    handler runs and nothing of the open project changes (``libraries.write``, not a save)."""
    from . import close_up
    close_up.outside_write()                    # task 0918
    bpy.data.libraries.write(path, set(bpy.data.scenes), path_remap="ABSOLUTE", compress=False)


def pictures_stop(keep_files: bool = False) -> None:
    """Stop a picture job still running (Cancel, OK, another start) and tidy its folder."""
    proc = PICTURES.get("proc")
    if proc is not None and proc.poll() is None:
        try:
            proc.kill()
            proc.wait(5)
        except Exception:  # noqa: BLE001
            pass
    fh = PICTURES.get("log")
    if fh is not None:
        try:
            fh.close()
        except OSError:
            pass
    folder = PICTURES.get("folder")
    if folder and not keep_files:
        shutil.rmtree(folder, ignore_errors=True)
    PICTURES.update(proc=None, log=None, folder="" if not keep_files else folder)
    if PICTURES["state"] == "running":
        PICTURES["state"] = "idle"


def pictures_start(scene, wait: bool = False) -> str:
    """Start the two Draft pictures from the scene's camera in a background Blender. Returns the state:
    "running" (``wait``: "done" / "failed" once it ended), "nocamera" or "failed"."""
    pictures_stop()
    PICTURES.update(state="idle", text="", seconds=0.0, now=0, after=0, gen=PICTURES["gen"] + 1)
    cam = scene.camera
    if cam is None:
        PICTURES.update(state="nocamera", text=use.NO_CAMERA)
        return "nocamera"
    r = scene.render
    w, h = use.preview_size(r.resolution_x * r.pixel_aspect_x, r.resolution_y * r.pixel_aspect_y, LONGEST)
    folder = tempfile.mkdtemp(prefix="fresing_looks_")
    try:
        blend = os.path.join(folder, "copy.blend")
        write_copy(blend)
        reg = assets.registry()
        job = {"blend": blend, "scene": scene.name, "camera": cam.name, "width": w, "height": h,
               "source": assets.source(scene), "version": assets.version(scene)}
        with open(os.path.join(folder, "job.json"), "w", encoding="utf-8") as fh:
            json.dump(job, fh)
        env = dict(os.environ)
        env[ap.ENV] = reg.pack.root if reg.pack is not None else env.get(ap.ENV, "")
        cmd = _command(folder)
        if cmd[0] == sys.executable:
            env["PYTHONPATH"] = os.path.dirname(PACKAGE_DIR)
        kwargs = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if sys.platform == "win32" else {}
        log = open(os.path.join(folder, "log.txt"), "w", encoding="utf-8", errors="replace")
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, cwd=folder, **kwargs)
    except Exception as exc:  # noqa: BLE001
        shutil.rmtree(folder, ignore_errors=True)
        PICTURES.update(state="failed", text=use.PICTURES_FAILED.format(why=exc))
        return "failed"
    PICTURES.update(state="running", proc=proc, folder=folder, log=log, started=time.time(), text=use.PICTURES_WAIT)
    if wait:
        proc.wait(600)
        return pictures_poll()
    if not bpy.app.background:
        bpy.app.timers.register(_tick, first_interval=0.3)
    return "running"


def pictures_poll() -> str:
    """Read the job's answer once it is there; loads the two pictures for the window. Returns the state."""
    if PICTURES["state"] != "running":
        return PICTURES["state"]
    proc, folder = PICTURES["proc"], PICTURES["folder"]
    if proc is not None and proc.poll() is None:
        return "running"
    res = {}
    try:
        with open(os.path.join(folder, "result.json"), encoding="utf-8") as fh:
            res = json.load(fh)
    except (OSError, ValueError):
        res = {"ok": False, "error": "the background Blender stopped"}
    PICTURES["seconds"] = round(time.time() - PICTURES["started"], 1)
    PICTURES["result"] = res
    if not res.get("ok"):
        PICTURES.update(state="failed", text=use.PICTURES_FAILED.format(why=res.get("error") or "unknown"))
        pictures_stop(keep_files=True)
        PICTURES["state"] = "failed"
        return "failed"
    try:
        pc = _previews()
        for key in ("now", "after"):
            name = f"{key}_{PICTURES['gen']}"
            if name not in pc:
                pc.load(name, res[key], "IMAGE")
            PICTURES[key] = pc[name].icon_id
    except Exception as exc:  # noqa: BLE001 - e.g. Blender as a module draws no previews
        print("Fresing Render (assets): pictures –", exc)
    PICTURES.update(state="done", text="")
    fh = PICTURES.get("log")
    if fh is not None:
        try:
            fh.close()
        except OSError:
            pass
    PICTURES["log"] = None
    return "done"


def _tick():
    st = pictures_poll()
    from . import ops_setup
    try:
        ops_setup.redraw_all()
    except Exception:  # noqa: BLE001
        pass
    return 0.3 if st == "running" else None


def pictures_clear() -> None:
    pictures_stop()
    folder = PICTURES.get("folder")
    if folder:
        shutil.rmtree(folder, ignore_errors=True)
    PICTURES.update(state="idle", folder="", now=0, after=0, text="")
    pc = _PREVIEWS.get("coll")
    if pc is not None:
        try:
            pc.clear()
        except Exception:  # noqa: BLE001
            pass


# the operator ---------------------------------------------------------------

def _picture(col, title: str, icon: int, context) -> None:
    col.label(text=title)
    if icon:
        col.template_icon(icon_value=icon, scale=9.0)
    else:
        box = col.box()
        box.scale_y = 3.0
        box.label(text=PICTURES["text"] or use.PICTURES_WAIT, icon="RENDER_STILL")


def draw_window(layout, context, rows, why: str) -> None:
    """The window's body (the operator's draw; also the tests' and the guide's picture)."""
    from . import ui
    if why:
        ui.wrap(layout, context, why, icon="INFO")
        return
    ch = rows
    if not ch:
        ui.wrap(layout, context, use.NOTHING_CODE if assets.source(context.scene) != "pack" else use.NOTHING,
                icon="CHECKMARK")
    st = PICTURES["state"]
    if st in ("nocamera", "failed"):
        ui.hint(layout, context, PICTURES["text"])
    elif ch:
        split = layout.split(factor=0.5)
        _picture(split.column(), use.NOW, PICTURES["now"], context)
        _picture(split.column(), use.AFTER, PICTURES["after"], context)
    ui.gap(layout)
    box = layout.box()
    box.label(text="What changes", icon="MATERIAL")
    for row in ch:
        ui.wrap(box, context, row.text)
    if not ch:
        ui.hint(box, context, use.DONE_SOURCE if assets.source(context.scene) != "pack" else "Nothing")
    ui.hint(layout, context, use.KEEP)
    ui.hint(layout, context, use.BACKUP)


class FRESING_OT_assets_use_new(bpy.types.Operator):
    """Shows what changes when this project takes the Fresing assets pack's looks – two small pictures, now and with
    the new looks, and the list – and changes it only when you press OK. A backup is saved first, every group keeps its
    own colour, wear, rust and Adjust settings, and Ctrl+Z brings the old looks back. Also brings a newer pack version
    into a project that already uses the pack"""

    bl_idname = "fresing.assets_use_new"
    fr_form = "window"
    bl_label = "Use the new Fresing looks…"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        why = why_not(context)
        if why:
            cls.poll_message_set(why)
        return not why

    def invoke(self, context, event):
        from . import form_window
        scene = context.scene
        rows = use.rows(changes(scene))
        if rows:
            pictures_start(scene)
        else:
            pictures_clear()
        return form_window.open(self, context, width=620, height=440 + 24 * len(rows), title=use.TITLE,
                                confirm="OK", icon="MATERIAL", extra={"rows": rows})

    def draw(self, context):
        rows = getattr(self, "rows", None)
        if rows is None:
            rows = use.rows(changes(context.scene))
        draw_window(self.layout, context, rows, why_not(context))

    def cancel(self, context):
        pictures_clear()

    def execute(self, context):
        pictures_clear()
        scene = context.scene
        t0 = time.time()
        wm = context.window_manager
        busy = not bpy.app.background and wm is not None
        if busy:                                    # a big project: ~2.5 s (11,228 parts, most of it the backup)
            wm.progress_begin(0, 100)
            wm.progress_update(10)
            try:
                context.workspace.status_text_set(use.WORKING)
            except AttributeError:
                pass
        try:
            res = assets.apply(scene, backup=True)
        except Exception as exc:  # noqa: BLE001
            self.report({"ERROR"}, f"The new Fresing looks could not be used: {exc}")
            return {"CANCELLED"}
        finally:
            if busy:
                wm.progress_end()
                try:
                    context.workspace.status_text_set(None)
                except AttributeError:
                    pass
        LAST.update(seconds=round(time.time() - t0, 2), done=len(res.done), failed=len(res.failed), note=res.note,
                    backup=res.backup)
        if res.note and not res.done:
            self.report({"WARNING"}, res.note)
            return {"CANCELLED"} if not res.backup else {"FINISHED"}
        if res.note:
            self.report({"WARNING"}, res.note)
        elif res.done:
            self.report({"INFO"}, use.DONE.format(n=len(res.done)))
        else:
            self.report({"INFO"}, use.DONE_SOURCE)
        return {"FINISHED"}


LAST: dict = {}


def unregister_previews() -> None:
    pictures_clear()
    pc = _PREVIEWS.get("coll")
    if pc is not None:
        import bpy.utils.previews
        try:
            bpy.utils.previews.remove(pc)
        except Exception:  # noqa: BLE001
            pass
    _PREVIEWS["coll"] = None


CLASSES = (FRESING_OT_assets_check, FRESING_OT_assets_use_new)
