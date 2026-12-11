"""1 Import > Add model from project… (task 0523; user tests F2): a window that brings a model – or a subassembly – of
another project into this one, with its joints, cylinders, mechanisms, way covers, hoses, cables, drums, labels, logos
and looks (the core: ``copy.bring``; what comes along: the top of ``copy.py``).

The window: Recent projects first (Blender's own list of recently opened files), or Browse; the picked project's
picture (its saved thumbnail) and its models with their part counts – tick one or more, or a subassembly under
"Subassemblies"; **Beside what is there** (off: it stands at its own coordinates, so modules cut from one ship model
line up by themselves); **Add**. Move / turn opens for it then. Ctrl+Z takes it away again."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

import bpy
import bpy.utils.previews        # (task 0551c: at the top – imported inside ``picture`` it made ``bpy`` a local name
from bpy.props import BoolProperty, StringProperty

from ..core.words import plural
from . import build, copy, form_window

IDNAME = "fresing.add_from_project"
OPENED = [""]                       # what opening Move / turn after Add gave (tests)
_OPEN: set = set()                  # models whose subassemblies are shown ("<scene>\t<uid>")
_PREVIEWS: dict = {"coll": None}


# ---------------------------------------------------------------------------
# what the window shows
# ---------------------------------------------------------------------------

def recent(limit: int = 6) -> list:
    """Blender's recently opened projects that still exist (not the open one), newest first."""
    try:
        path = os.path.join(bpy.utils.user_resource("CONFIG"), "recent-files.txt")
        with open(path, encoding="utf-8") as f:
            lines = [ln.strip() for ln in f if ln.strip()]
    except OSError:
        return []
    here = os.path.normcase(os.path.abspath(bpy.data.filepath)) if bpy.data.filepath else ""
    out = []
    for p in lines:
        if p.lower().endswith(".blend") and os.path.isfile(p) and os.path.normcase(os.path.abspath(p)) != here \
                and p not in out:
            out.append(p)
        if len(out) >= limit:
            break
    return out


def kept(path: str):
    """What ``copy.read_project`` found for ``path`` – only when it was read already (a window draw never reads)."""
    if not path:
        return None
    key = os.path.normcase(os.path.abspath(path))
    got = copy._READ.get(key)
    if got is None:
        return None
    try:
        st = os.stat(path)
    except OSError:
        return None
    return got[2] if (got[0], got[1]) == (st.st_mtime, st.st_size) else None


def picture(path: str) -> int:
    """The icon id of a project file's saved thumbnail (0 without one, or in a background run)."""
    if bpy.app.background or not path:
        return 0
    try:
        if _PREVIEWS["coll"] is None:
            _PREVIEWS["coll"] = bpy.utils.previews.new()
        coll = _PREVIEWS["coll"]
        key = os.path.normcase(os.path.abspath(path))
        pv = coll.get(key) or coll.load(key, path, "BLEND")
        return pv.icon_id
    except Exception:  # noqa: BLE001 - a picture is never needed
        return 0


def _key(scene_name: str, uid: str) -> str:
    return f"{scene_name}\t{uid}"


def picked(picks: str) -> list:
    """[(scene name, part ID)] of the ticks."""
    out = []
    for line in (picks or "").split("\n"):
        if "\t" in line:
            sc, uid = line.split("\t", 1)
            if uid:
                out.append((sc, uid))
    return out


def _read(d, again: bool = False) -> dict:
    """Read the project the window names; a project with one model has it ticked. Task 0551c: its saved model list
    only (at once); a project saved by an older version is read in a background Blender (``start_reading``) – the
    window stays free, says so and has a Cancel."""
    path = bpy.path.abspath(d.path) if d.path else ""
    got = copy.read_project(path, again=again, quick=True)
    if got.get("older"):
        if READING["path"] != path or READING["proc"] is None:
            if not start_reading(path):     # (no Blender program to start: Blender as a Python module)
                got = copy.read_project(path, again=True)
    if not got["error"] and not got.get("older"):
        keys = {_key(sc["name"], m["uid"]) for sc in got["scenes"] for m in sc["models"]}
        keys |= {_key(sc["name"], s["uid"]) for sc in got["scenes"] for m in sc["models"] for s in m["subs"]}
        now = [k for k in d.picks.split("\n") if k in keys]
        models = [_key(sc["name"], m["uid"]) for sc in got["scenes"] for m in sc["models"]]
        if not now and len(models) == 1:
            now = models
        if "\n".join(now) != d.picks:
            d.picks = "\n".join(now)
    elif d.picks:
        d.picks = ""
    picture(path)
    return got


READING: dict = {"proc": None, "path": "", "out": "", "t0": 0.0}
READ_DONE: list = []                        # the paths a background read finished (newest last; the real-app test)


def reading(path: str = "") -> float:
    """Seconds the background read of ``path`` (any path when empty) has run; -1 when none runs."""
    if READING["proc"] is None or (path and READING["path"] != path):
        return -1.0
    return time.time() - READING["t0"]


def _blender_exe() -> str:
    """The Blender program to start in the background ("" when there is none: Blender as a Python module)."""
    exe = bpy.app.binary_path
    try:
        from .. import winexe
        exe = winexe.console_exe(exe) or exe          # Windows: blender.exe (no window: CREATE_NO_WINDOW below)
    except Exception:  # noqa: BLE001
        pass
    return exe if exe and os.path.isfile(exe) else ""


def start_reading(path: str) -> bool:
    """Task 0551c: the model list of a project, read by a background Blender (``models_listing.py`` as its script):
    when this project is big (``copy.big_here``) or the other one was saved by an older version (it has no list
    inside: the background Blender opens it). False when no Blender program can be started."""
    stop_reading()
    exe = _blender_exe()
    if not exe:
        return False
    out = os.path.join(tempfile.gettempdir(), f"fresing_models_{os.getpid()}_{int(time.time() * 1000)}.json")
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models_listing.py")
    kwargs = ({"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if sys.platform == "win32"
              else {"start_new_session": True})
    try:
        proc = subprocess.Popen([exe, "--background", "--factory-startup", "--python", script, "--", out, path],
                                cwd=os.path.dirname(exe), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                **kwargs)
    except OSError as exc:
        print("Fresing Render: Add model from project: the background read did not start:", exc)
        return False
    READING.update(proc=proc, path=path, out=out, t0=time.time())
    # (persistent: a timer that is not is dropped when another project is opened – the read would never end)
    if not bpy.app.timers.is_registered(_poll_reading):
        bpy.app.timers.register(_poll_reading, first_interval=0.25, persistent=True)
    return True


READ_LIMIT = 600.0                          # seconds a background read may take before it counts as failed


def stop_reading() -> None:
    proc = READING["proc"]
    if proc is not None:
        if proc.poll() is None:
            try:
                proc.kill()
            except OSError:
                pass
        try:                                # (Windows: its files are held until it has really ended)
            proc.wait(timeout=2.0)
        except (OSError, subprocess.TimeoutExpired):
            pass
    out = READING["out"]
    READING.update(proc=None, path="", out="", t0=0.0)
    for f in (out, out + ".part") if out else ():
        for _try in range(3):
            try:
                os.remove(f)
                break
            except FileNotFoundError:
                break
            except OSError:
                time.sleep(0.05)


def _poll_reading():
    import json
    proc = READING["proc"]
    if proc is None:
        return None
    if proc.poll() is None and time.time() - READING["t0"] < READ_LIMIT:
        _redraw()                           # (the seconds on the progress line)
        return 0.25
    path, out = READING["path"], READING["out"]
    try:
        with open(out, encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        got = None
    stop_reading()
    if got is None:
        copy.keep_listing(path, {"format": 0, "app": "", "scenes": []})["error"] = \
            "The project could not be read: Read the project tries again"
    else:
        copy.keep_listing(path, got)
        READ_DONE[:] = (READ_DONE + [path])[-10:]
    d = _data(bpy.context)
    if d is not None and bpy.path.abspath(d.path) == path:
        try:
            _read(d)                        # (the ticks: one model is ticked)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: Add model from project: reading failed:", exc)
    _redraw()
    return None



def _path_changed(self, context):
    try:
        _read(self)
    except Exception as exc:  # noqa: BLE001 - the window says it; never a traceback in an update
        print("Fresing Render: Add model from project: reading failed:", exc)


# ---------------------------------------------------------------------------
# the window
# ---------------------------------------------------------------------------

class FRESING_OT_add_from_project(bpy.types.Operator):
    """Brings a model of another project into this one, with its joints, cylinders, mechanisms, way covers, hoses,
    cables, drums, labels, logos and looks. Pick the project (recent ones first), tick the model, Add. It stands at its
    own coordinates (modules of one ship line up), or beside what is here. It is a copy: the other project stays as
    it is"""

    bl_idname = "fresing.add_from_project"
    fr_form = "window"
    bl_label = "Add model from project…"
    bl_options = {"REGISTER", "UNDO"}

    path: StringProperty(name="Project", subtype="FILE_PATH", update=_path_changed,
                         description="The project file (.blend) to bring a model from. The folder button picks "
                                     "another; Recent projects above are one click")
    picks: StringProperty(options={"SKIP_SAVE"})               # "<scene>\t<part ID>" per tick, one per line
    beside: BoolProperty(name="Beside what is there", default=False,
                         description="On: it lands beside the models here (along X, clear of them). Off: it stands "
                                     "at its own coordinates – where it stands in its own project – so modules cut "
                                     "from one ship model line up by themselves")

    @classmethod
    def poll(cls, context):
        from . import compat, lock
        if getattr(context.scene, "fresing", None) is None:
            return False
        if lock.ON[0]:
            cls.poll_message_set(lock.MESSAGE)
            return False
        why = compat.blocked()
        if why:
            cls.poll_message_set(why)
            return False
        from . import ops_import
        job = ops_import._ACTIVE_JOB
        if job is not None and not job.done:
            cls.poll_message_set("An import is running: wait until it is done")
            return False
        return True

    def invoke(self, context, event):
        if not self.path:
            rec = recent(1)
            if rec:
                self.path = rec[0]
        return form_window.open(self, context, width=460, height=620, title="Add model from project", confirm="Add")

    def draw(self, context):
        draw_window(self, self.layout, context)

    def execute(self, context):
        return add(self, context)


def draw_window(op, layout, context) -> None:
    from .ui import gap, hint, wrap
    rec = recent()
    if rec:
        layout.label(text="Recent projects", icon="TIME")
        col = layout.column(align=True)
        path_now = os.path.normcase(os.path.abspath(bpy.path.abspath(op.path))) if op.path else ""
        for p in rec:
            row = col.row(align=True)
            on = os.path.normcase(os.path.abspath(p)) == path_now
            row.operator("fresing.from_project_use", text=os.path.basename(p), icon="FILE_BLEND",
                         depress=on).path = p
        gap(layout)
    layout.prop(op, "path", text="")
    path = bpy.path.abspath(op.path) if op.path else ""
    got = kept(path)
    if not path:
        hint(layout, context, "Pick a project above, or with the folder button.")
        return
    if got is None or got.get("older"):
        secs = reading(path)
        if secs >= 0.0:
            row = layout.row()
            row.label(text=f"Reading the project… {secs:.0f} s", icon="SORTTIME")
            row.operator("fresing.from_project_cancel", text="Cancel", icon="X")
            hint(layout, context, "Its models are read in the background: keep working meanwhile. (A project "
                                  "saved by an older Fresing Render takes longer: save it once in this version.)")
            return
        layout.operator("fresing.from_project_read", text="Read the project", icon="FILE_REFRESH")
        return
    if got["error"]:
        wrap(layout, context, got["error"], icon="ERROR")
        layout.operator("fresing.from_project_read", text="Read the project", icon="FILE_REFRESH")
        return
    icon = picture(path)
    row = layout.row()
    if icon:
        row.template_icon(icon_value=icon, scale=5.0)
    col = row.column(align=True)
    col.label(text=os.path.basename(path))
    n = sum(len(sc["models"]) for sc in got["scenes"])
    col.label(text=plural(n, "model"))
    gap(layout)
    ticks = set(op.picks.split("\n")) if op.picks else set()
    many = len(got["scenes"]) > 1
    for sc in got["scenes"]:
        if many:
            layout.label(text=f"Scene {sc['name']}", icon="SCENE_DATA")
        box = layout.box()
        col = box.column(align=True)
        for m in sc["models"]:
            k = _key(sc["name"], m["uid"])
            row = col.row(align=True)
            op_t = row.operator("fresing.from_project_tick", text=f"{m['name']}  ·  {plural(m['parts'], 'part')}",
                                icon="CHECKBOX_HLT" if k in ticks else "CHECKBOX_DEHLT", emboss=False)
            op_t.key = k
            if m["subs"]:
                row.operator("fresing.from_project_subs", text="", emboss=False,
                             icon="DOWNARROW_HLT" if k in _OPEN else "RIGHTARROW").key = k
                if k in _OPEN:
                    for sub in m["subs"]:
                        ks = _key(sc["name"], sub["uid"])
                        r2 = col.row(align=True)
                        r2.separator(factor=2.0)
                        r2.operator("fresing.from_project_tick", text=sub["name"], emboss=False,
                                    icon="CHECKBOX_HLT" if ks in ticks else "CHECKBOX_DEHLT").key = ks
    gap(layout)
    layout.prop(op, "beside")
    hint(layout, context, "Off: it stands where it stands in its own project (modules of one ship line up). "
                          "It is a copy: a later change in the other project does not reach it.")
    note = last_note()
    if note:
        box = layout.box()
        for line in note:
            wrap(box, context, line)


def last_note() -> list:
    if not copy.LAST_BRING.get("roots"):
        return []
    return copy.summary(copy.LAST_BRING)


def add(op, context) -> set:
    """Add (the window's button): bring the ticked models, select them, open Move / turn."""
    scene = context.scene
    path = bpy.path.abspath(op.path) if op.path else ""
    picks = picked(op.picks)
    if not picks:
        msg = "Tick a model to bring first" if path else "Pick a project first"
        op.report({"WARNING"}, msg)
        return {"CANCELLED"}
    by_scene: dict = {}
    for sc, uid in picks:
        by_scene.setdefault(sc, []).append(uid)
    roots, lines = [], []
    try:
        for sc, uids in by_scene.items():
            p = copy.bring(scene, path, uids=uids, scene_name=sc, beside=op.beside)
            roots += p["roots"]
            lines.append(copy.summary(p)[0])
    except RuntimeError as exc:
        scene.fresing.last_message = str(exc)
        op.report({"ERROR"}, str(exc))
        return {"CANCELLED" if not roots else "FINISHED"}
    if not roots:
        op.report({"WARNING"}, "Nothing was brought")
        return {"CANCELLED"}
    for o in scene.objects:
        o.select_set(False)
    from . import ops_place
    tops = [bpy.data.objects[n] for n in roots if n in bpy.data.objects]
    for t in tops:                          # it can be placed at once
        ops_place.set_lock(t, False)
        t.select_set(True)
    context.view_layer.objects.active = tops[0]
    copy.LAST_BRING["roots"] = roots
    msg = " ".join(lines) + ". Ctrl+Z takes it away"
    scene.fresing.last_message = msg
    op.report({"INFO"}, msg)
    from . import ops_import
    ops_import.frame_views(context, scene)
    if not bpy.app.background and getattr(context, "window", None) is not None:
        def _open():
            try:
                OPENED[0] = str(bpy.ops.fresing.place_window("INVOKE_DEFAULT"))
            except RuntimeError as exc:     # a window opening already: the model is here all the same
                print("Fresing Render: Add model from project: Move / turn not opened:", exc)
            return None
        bpy.app.timers.register(_open, first_interval=0.2)
    return {"FINISHED"}


# ---------------------------------------------------------------------------
# the window's small buttons
# ---------------------------------------------------------------------------

def _data(context):
    return form_window.data(IDNAME, context)


class FRESING_OT_from_project_use(bpy.types.Operator):
    """Brings a model from this project: shows its models to tick"""

    bl_idname = "fresing.from_project_use"
    bl_label = "Use this project"
    bl_options = {"INTERNAL"}

    path: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        d = _data(context)
        if d is None:
            return {"CANCELLED"}
        d.path = self.path                  # (its update reads it)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_from_project_read(bpy.types.Operator):
    """Reads the project file again: its models, their part counts and its picture"""

    bl_idname = "fresing.from_project_read"
    bl_label = "Read the project"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        d = _data(context)
        if d is None:
            return {"CANCELLED"}
        _read(d, again=True)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_from_project_cancel(bpy.types.Operator):
    """Stops reading the project (it was saved by an older Fresing Render, so its models are read in the
    background). Read the project starts again"""

    bl_idname = "fresing.from_project_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        stop_reading()
        _redraw()
        return {"FINISHED"}


class FRESING_OT_from_project_tick(bpy.types.Operator):
    """Tick or untick this model (or subassembly): Add brings every ticked one"""

    bl_idname = "fresing.from_project_tick"
    bl_label = "Tick"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        d = _data(context)
        if d is None:
            return {"CANCELLED"}
        now = [k for k in d.picks.split("\n") if k]
        if self.key in now:
            now.remove(self.key)
        else:
            now.append(self.key)
        d.picks = "\n".join(now)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_from_project_subs(bpy.types.Operator):
    """Shows or hides this model's subassemblies, to bring only one of them"""

    bl_idname = "fresing.from_project_subs"
    bl_label = "Subassemblies"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        if self.key in _OPEN:
            _OPEN.discard(self.key)
        else:
            _OPEN.add(self.key)
        _redraw()
        return {"FINISHED"}


def _redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in getattr(wm, "windows", ()):
        for area in win.screen.areas:
            area.tag_redraw()


CLASSES = (FRESING_OT_add_from_project, FRESING_OT_from_project_use, FRESING_OT_from_project_read,
           FRESING_OT_from_project_cancel, FRESING_OT_from_project_tick, FRESING_OT_from_project_subs)


def unregister_previews() -> None:
    stop_reading()
    if bpy.app.timers.is_registered(_poll_reading):
        bpy.app.timers.unregister(_poll_reading)
    coll = _PREVIEWS.get("coll")
    if coll is not None:
        try:
            bpy.utils.previews.remove(coll)
        except Exception:  # noqa: BLE001
            pass
        _PREVIEWS["coll"] = None
