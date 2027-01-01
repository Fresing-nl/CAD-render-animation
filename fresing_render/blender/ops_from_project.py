"""1 Import > Add model from project… (task 0523; user tests F2): a window that brings a model – or a subassembly – of
another project into this one, with its joints, cylinders, mechanisms, way covers, hoses, cables, drums, labels, logos
and looks (the core: ``copy.bring``; what comes along: the top of ``copy.py``).

The window: Recent projects first (Blender's own list of recently opened files), or Browse; the picked project's
picture (its saved thumbnail) and its models with their part counts – tick one or more, or a subassembly under
"Subassemblies"; **Beside what is there** (off: it stands at its own coordinates, so modules cut from one ship model
line up by themselves); **Add**. Move / turn opens for it then. Ctrl+Z takes it away again.

Task 0625c (workshop presets P2): **Saved workshops** (the ``.frsurr`` files of the Surroundings folders,
``maker_presets.presets``) under Recent projects, each with its picture from above, name, badge and a tick; a picked
project's scene with a maker workshop has a row **Workshop · <line>** under its models (from the saved list alone – its
tick key ``"<scene>\tworkshop"``; the workshop's own door model is never listed: it comes with the workshop). For a
workshop **Beside what is there** = round the machine (on) / its own place (off); when this project has a workshop
already, **Replace it / Add to it** stands on one line above Add. Add brings the ticked models first, then the
workshops (round the models just brought), all in one undo step; the note says what came."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

import bpy
import bpy.utils.previews        # (task 0551c: at the top – imported inside ``picture`` it made ``bpy`` a local name
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core.words import plural
from . import build, copy, form_window

IDNAME = "fresing.add_from_project"
OPENED = [""]                       # what opening Move / turn after Add gave (tests)
WORKSHOP = "workshop"               # task 0625c: the tick key of a project's workshop is "<scene>\tworkshop"
SAVED = "@saved"                    # task 0625c: the tick key of a saved workshop is "@saved\t<its path>"
DOORS_UID = "fr-ws-doors"           # the workshop's own door model (maker_doors): it comes with the workshop
NOTE: list = []                     # task 0625c: what the last Add brought (the window's note)
_SAVED_LIST: dict = {"t": -1.0, "list": []}
_LINES: dict = {}                   # a workshop's settings text -> its one line (the window draws it often)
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
    """[(scene name, part ID)] of the ticked models (not the workshops: ``picked_workshops``, ``picked_saved``)."""
    out = []
    for line in (picks or "").split("\n"):
        if "\t" in line and not line.startswith(SAVED + "\t"):
            sc, uid = line.split("\t", 1)
            if uid and uid != WORKSHOP:
                out.append((sc, uid))
    return out


def picked_workshops(picks: str) -> list:
    """Task 0625c: the scenes of the picked project whose workshop is ticked."""
    return [ln.split("\t", 1)[0] for ln in (picks or "").split("\n")
            if ln.endswith("\t" + WORKSHOP) and not ln.startswith(SAVED + "\t")]


def picked_saved(picks: str) -> list:
    """Task 0625c: the paths of the ticked saved workshops."""
    return [ln.split("\t", 1)[1] for ln in (picks or "").split("\n") if ln.startswith(SAVED + "\t")]


def saved_key(path: str) -> str:
    return f"{SAVED}\t{path}"


def models_of(sc: dict) -> list:
    """A listed scene's models as the window shows them: the workshop's door model left out (it comes with the
    workshop)."""
    return [m for m in sc.get("models", ()) if m.get("uid") != DOORS_UID]


def saved_workshops(again: bool = False) -> list:
    """Task 0625c: the saved workshops of the Surroundings folders (``maker_presets.presets`` less the built-in halls –
    those are the Workshop tab's), looked at once every few seconds at most (the window draws often)."""
    now = time.time()
    if again or _SAVED_LIST["t"] < 0 or now - _SAVED_LIST["t"] > 3.0:
        try:
            from . import maker_presets
            _SAVED_LIST["list"] = [e for e in maker_presets.presets() if not e.builtin and e.path]
        except Exception as exc:  # noqa: BLE001 - no saved workshops: the window still brings models
            print("Fresing Render: Add model from project: the saved workshops could not be listed:", exc)
            _SAVED_LIST["list"] = []
        _SAVED_LIST["t"] = now
    return _SAVED_LIST["list"]


def workshop_line(entry: dict) -> str:
    """'2 rooms · 40.0 × 22.0 m · eaves 9.0 m · 3 doors' of a listed workshop (its settings text alone)."""
    import json
    text = (entry or {}).get("text", "")
    line = _LINES.get(text)
    if line is None:
        try:
            from ..core import workshop as W
            from ..core import workshop_presets as P
            from . import maker_workshop as MW
            line = P.line(P.summary(W.from_data(json.loads(text))), MW._show)
        except Exception:  # noqa: BLE001 - a text that cannot be read still lists the workshop
            line = "a workshop"
        if len(_LINES) > 64:
            _LINES.clear()
        _LINES[text] = line
    return line


def saved_picture(path: str) -> int:
    """The icon id of a saved workshop's picture from above (0 without one, or in a background run)."""
    if bpy.app.background or not path:
        return 0
    try:
        import hashlib
        from ..core import workshop_presets as P
        st = os.stat(path)
        tag = hashlib.sha1(f"{os.path.abspath(path)}|{st.st_mtime}|{st.st_size}".encode()).hexdigest()[:16]
        if _PREVIEWS["coll"] is None:
            _PREVIEWS["coll"] = bpy.utils.previews.new()
        coll = _PREVIEWS["coll"]
        key = "frsurr:" + tag
        pv = coll.get(key)
        if pv is None:
            data = P.picture_bytes(path)
            if not data:
                return 0
            png = os.path.join(tempfile.gettempdir(), f"fresing_ws_{tag}.png")
            if not os.path.isfile(png):
                with open(png, "wb") as fh:
                    fh.write(data)
            pv = coll.load(key, png, "IMAGE")
        return pv.icon_id
    except Exception:  # noqa: BLE001 - a picture is never needed
        return 0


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
    saved = [k for k in d.picks.split("\n") if k.startswith(SAVED + "\t")]     # (task 0625c: not the project's)
    if not got["error"] and not got.get("older"):
        keys = {_key(sc["name"], m["uid"]) for sc in got["scenes"] for m in models_of(sc)}
        keys |= {_key(sc["name"], s["uid"]) for sc in got["scenes"] for m in models_of(sc) for s in m["subs"]}
        shops = [_key(sc["name"], WORKSHOP) for sc in got["scenes"] if sc.get("workshop")]
        keys |= set(shops)
        now = [k for k in d.picks.split("\n") if k in keys]
        models = [_key(sc["name"], m["uid"]) for sc in got["scenes"] for m in models_of(sc)]
        if not now and len(models) == 1:
            now = models
        elif not now and not models and len(shops) == 1:      # a project with only a workshop: it is ticked
            now = shops
        now = saved + now
        if "\n".join(now) != d.picks:
            d.picks = "\n".join(now)
    elif d.picks != "\n".join(saved):
        d.picks = "\n".join(saved)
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
    cables, drums, labels, logos and looks – or a saved workshop, or another project's workshop. Pick the project
    (recent ones first), tick the model, Add. It stands at its own coordinates (modules of one ship line up), or beside
    what is here. It is a copy: the other project stays as it is"""

    bl_idname = "fresing.add_from_project"
    fr_form = "window"
    bl_label = "Add model from project…"
    bl_options = {"REGISTER", "UNDO"}

    path: StringProperty(name="Project", subtype="FILE_PATH", update=_path_changed,
                         description="The project file (.blend) to bring a model from. The folder button picks "
                                     "another; Recent projects above are one click")
    picks: StringProperty(options={"SKIP_SAVE"})               # "<scene>\t<part ID>" per tick, one per line
    beside: BoolProperty(name="Beside what is there", default=False,
                         description="On: it lands beside the models here (along X, clear of them); a workshop is put "
                                     "round the machine. Off: it stands at its own coordinates – where it stands in "
                                     "its own project – so modules cut from one ship model line up by themselves, and "
                                     "a workshop keeps its own place")
    how: EnumProperty(name="The workshop here", default="replace",
                      items=(("replace", "Replace it", "The workshop this project has now goes; the ticked one takes "
                                                       "its place (the models stay where they are)", 0),
                             ("add", "Add to it", "The ticked workshop joins the one this project has: corners within "
                                                  "5 cm are joined, so a hall built onto the side shares its wall", 1)),
                      description="This project has a workshop already: Replace it, or Add to it")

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
    ticks = set(op.picks.split("\n")) if op.picks else set()
    shops = saved_workshops()
    if shops:                               # task 0625c: the saved workshops of the Surroundings folders
        layout.label(text="Saved workshops", icon="HOME")
        col = layout.column(align=True)
        for e in shops:
            k = saved_key(e.path)
            row = col.row(align=True)
            pic = saved_picture(e.path)
            if pic:
                row.label(text="", icon_value=pic)
            row.operator("fresing.from_project_tick", text=f"{e.name}  ·  {e.badge}" if e.badge else e.name,
                         icon="CHECKBOX_HLT" if k in ticks else "CHECKBOX_DEHLT", emboss=False).key = k
        gap(layout)
    layout.prop(op, "path", text="")
    path = bpy.path.abspath(op.path) if op.path else ""
    got = kept(path)
    if not path:
        hint(layout, context, "Pick a project above, or with the folder button.")
        _draw_end(op, layout, context, ticks)
        return
    if got is None or got.get("older"):
        secs = reading(path)
        if secs >= 0.0:
            row = layout.row()
            row.label(text=f"Reading the project… {secs:.0f} s", icon="SORTTIME")
            row.operator("fresing.from_project_cancel", text="Cancel", icon="X")
            hint(layout, context, "Its models are read in the background: keep working meanwhile. (A project "
                                  "saved by an older Fresing Render takes longer: save it once in this version.)")
            _draw_end(op, layout, context, ticks)
            return
        layout.operator("fresing.from_project_read", text="Read the project", icon="FILE_REFRESH")
        _draw_end(op, layout, context, ticks)
        return
    if got["error"]:
        wrap(layout, context, got["error"], icon="ERROR")
        layout.operator("fresing.from_project_read", text="Read the project", icon="FILE_REFRESH")
        _draw_end(op, layout, context, ticks)
        return
    icon = picture(path)
    row = layout.row()
    if icon:
        row.template_icon(icon_value=icon, scale=5.0)
    col = row.column(align=True)
    col.label(text=os.path.basename(path))
    n = sum(len(models_of(sc)) for sc in got["scenes"])
    w = sum(1 for sc in got["scenes"] if sc.get("workshop"))
    col.label(text=plural(n, "model") + (f" · {plural(w, 'workshop')}" if w else ""))
    gap(layout)
    many = len(got["scenes"]) > 1
    for sc in got["scenes"]:
        if many:
            layout.label(text=f"Scene {sc['name']}", icon="SCENE_DATA")
        box = layout.box()
        col = box.column(align=True)
        for m in models_of(sc):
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
        if sc.get("workshop"):              # task 0625c: the scene's workshop, from the saved list alone
            k = _key(sc["name"], WORKSHOP)
            col.operator("fresing.from_project_tick", text=f"Workshop  ·  {workshop_line(sc['workshop'])}",
                         icon="CHECKBOX_HLT" if k in ticks else "CHECKBOX_DEHLT", emboss=False).key = k
    _draw_end(op, layout, context, ticks)


def _draw_end(op, layout, context, ticks) -> None:
    """Beside what is there, Replace it / Add to it (when a workshop is ticked and this project has one), the note."""
    from .ui import gap, hint, wrap
    gap(layout)
    layout.prop(op, "beside")
    shop = any(k.startswith(SAVED + "\t") or k.endswith("\t" + WORKSHOP) for k in ticks)
    hint(layout, context, ("Off: it stands where it stands in its own project (modules of one ship line up); a "
                           "workshop keeps its own place, on: round the machine. " if shop else
                           "Off: it stands where it stands in its own project (modules of one ship line up). ")
         + "It is a copy: a later change in the other project does not reach it.")
    if shop and has_workshop(getattr(context, "scene", None) or bpy.context.scene):
        row = layout.row(align=True)
        row.label(text="The workshop here:")
        row.prop(op, "how", expand=True)
    note = last_note()
    if note:
        box = layout.box()
        for line in note:
            wrap(box, context, line)


def has_workshop(scene) -> bool:
    try:
        return bool(scene.fresing.maker.workshop)
    except AttributeError:
        return False


def last_note() -> list:
    if NOTE:
        return list(NOTE)
    if not copy.LAST_BRING.get("roots"):
        return []
    return copy.summary(copy.LAST_BRING)


def add(op, context) -> set:
    """Add (the window's button): bring the ticked models, select them, open Move / turn."""
    scene = context.scene
    path = bpy.path.abspath(op.path) if op.path else ""
    picks = picked(op.picks)
    shops = picked_workshops(op.picks) if path else []
    saved = picked_saved(op.picks)
    if not picks and not shops and not saved:
        msg = "Tick a model or a workshop to bring first" if path else "Pick a project or a saved workshop first"
        op.report({"WARNING"}, msg)
        return {"CANCELLED"}
    by_scene: dict = {}
    for sc, uid in picks:
        by_scene.setdefault(sc, []).append(uid)
    roots, lines, more = [], [], []          # ``more`` (task 0983): what every scene's models left behind, not only
    NOTE.clear()                             # the last one's
    try:
        for sc, uids in by_scene.items():
            p = copy.bring(scene, path, uids=uids, scene_name=sc, beside=op.beside)
            roots += p["roots"]
            said = copy.summary(p)
            lines.append(said[0])
            more += [x for x in said[1:] if x not in more]
    except RuntimeError as exc:
        msg = str(exc)
        if roots:                            # an earlier scene's models are in: said, with what they left out
            msg = " ".join(lines) + f". Then it stopped: {exc}"
            NOTE[:] = lines + more + [f"Not brought: {exc}"]
            copy.LAST_BRING["roots"] = roots
        scene.fresing.last_message = msg
        op.report({"ERROR"}, msg)
        return {"CANCELLED" if not roots else "FINISHED"}
    try:
        lines += bring_workshops(scene, path, shops, saved, how=op.how, beside=op.beside)
    except Exception as exc:  # noqa: BLE001 - the models are in; the workshop's refusal is said in words
        why = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
        msg = f"The workshop was not brought: {why}"
        lines.append(msg)
        if not roots and len(lines) == 1:
            scene.fresing.last_message = msg
            op.report({"ERROR"}, msg)
            return {"CANCELLED"}
    if not roots:
        if not lines:
            op.report({"WARNING"}, "Nothing was brought")
            return {"CANCELLED"}
        NOTE[:] = lines
        msg = " ".join(lines) + ". Ctrl+Z takes it away"
        scene.fresing.last_message = msg
        op.report({"INFO"}, msg)
        from . import ops_import
        ops_import.frame_views(context, scene)
        return {"FINISHED"}
    if len(lines) > 1:                      # a workshop came along, or models of several scenes: the note says all
        NOTE[:] = lines + more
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


def bring_workshops(scene, path: str, scenes: list, saved: list, how: str = "replace", beside: bool = False) -> list:
    """Task 0625c: the ticked workshops into this project – each saved one (``maker_presets.load``) and each ticked
    scene's workshop of the project at ``path`` (from its listing: ``maker_presets.bring_from_project``). The first
    replaces the workshop here or is added to it (``how``), every later one is added; ``beside`` = round the machine,
    else its own place. No undo step of its own (Add is the one). Returns one line per workshop."""
    from . import maker_presets
    where = "model" if beside else "own"
    lines = []
    first = True
    entries = {e.path: e for e in saved_workshops()}
    for p in saved:
        e = entries.get(p)
        if e is None:                       # (no longer in the list: read it as a Mine one)
            e = maker_presets.Entry(p, os.path.splitext(os.path.basename(p))[0], "mine", "", path=p)
        got = maker_presets.load(e, scene)
        line = maker_presets.use(scene, got, how=how if first else "add", where=where)
        lines.append(f"Saved workshop {line}")
        first = False
    if scenes:
        listing = kept(path) or copy.read_project(path, quick=True)
        for sc_name in scenes:
            sc = next((s for s in listing.get("scenes", ()) if s.get("name") == sc_name), None)
            entry = (sc or {}).get("workshop")
            if not entry:
                raise RuntimeError(f"the scene {sc_name} of {os.path.basename(path)} has no workshop now: Read the "
                                   "project again")
            line = maker_presets.bring_from_project(scene, path, entry, how=how if first else "add", where=where)
            lines.append(f"Workshop from {os.path.basename(path)}: {line}")
            first = False
    return lines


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
