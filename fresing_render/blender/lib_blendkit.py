"""Blendkit in the asset picker (task 0511; study 0286 pick blendkit-button). Their add-on, their account, their server.

* **Not installed:** a line "Blendkit  Get…" under the picker's Source list opens blendkit.com/get-blendkit in the browser.
* **Installed:** the line reads "Blendkit  Open". Blendkit's panel lives in Blender's own sidebar (tab "Blendkit"), which
  the quiet workspaces hide, so Open shows all of Blender (``fresing.blender_all``), opens the sidebar and its tab; Back
  to the Fresing window returns. Their search bar is started when their operator is there.
* **Their downloads on this PC** (``<home>/blenderkit_data`` and the project's folder) are listed read-only as
  "Blendkit (on this PC)" with the licence their own metadata inside the file gives (read once per file, in a timer step,
  cached by size and time; unreadable → "see Blendkit"). ``fr_lib`` gets source ``blendkit``, ``pass_on`` True for CC0,
  False ("project only") for Royalty Free.
* The company switch (``libraries.policy``) hides the line and the source. Never any request of ours to Blendkit.
"""

from __future__ import annotations

import json
import os
import threading
import time

import bpy

from .areas import set_regions
from ..core import asset_picker as AP
from ..core import blendkit as core
from ..core import libraries as LB
from . import libraries

KEY = "blendkit"
CACHE_FILE = "fresing_blendkit.json"
TTL = 30.0
ICONS = {"prop": "MESH_CUBE", "material": "MATERIAL", "hdri": "IMAGE_BACKGROUND"}

_STATE: dict = {"found": [], "time": -1e9, "busy": False, "meta": None, "reading": False}


# ---------------------------------------------------------------------------------------------- their add-on


def module_name() -> str:
    """The name of their add-on in Blender (enabled first, else installed), or "" when it is not there."""
    try:
        for name in bpy.context.preferences.addons.keys():
            if core.is_module(name):
                return name
    except Exception:  # noqa: BLE001
        pass
    try:
        import addon_utils
        for mod in addon_utils.modules(refresh=False):
            if core.is_module(getattr(mod, "__name__", "")):
                return mod.__name__
    except Exception:  # noqa: BLE001
        pass
    return ""


def enabled() -> bool:
    try:
        return any(core.is_module(n) for n in bpy.context.preferences.addons.keys())
    except Exception:  # noqa: BLE001
        return False


def installed() -> bool:
    return bool(module_name())


def _prefs():
    for name in bpy.context.preferences.addons.keys():
        if core.is_module(name):
            return bpy.context.preferences.addons[name].preferences
    return None


def folders() -> list:
    """Where their downloads can be: their own settings' global folder and project sub-folder, else the defaults."""
    glob = proj = ""
    p = _prefs()
    try:
        glob = bpy.path.abspath(getattr(p, "global_dir", "") or "") if p is not None else ""
        sub = getattr(p, "project_subdir", "") or "" if p is not None else ""
        proj = bpy.path.abspath(sub) if sub and bpy.data.is_saved else ""
    except Exception:  # noqa: BLE001
        pass
    return core.download_folders(glob, proj)


def allowed() -> bool:
    """The company switch (0506 / 0507) lets this source show."""
    try:
        return KEY in (libraries.policy().get("sources") or [])
    except Exception:  # noqa: BLE001
        return True


def sync() -> None:
    """Show the source (its row, its items) only while their add-on is on this PC."""
    LB.show(KEY, installed())


# ---------------------------------------------------------------------------------------------- metadata (their licence)


def _cache_path() -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), CACHE_FILE)


def _meta() -> dict:
    if _STATE["meta"] is None:
        try:
            with open(_cache_path(), encoding="utf-8") as f:
                data = json.load(f)
            _STATE["meta"] = data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            _STATE["meta"] = {}
    return _STATE["meta"]


def _save_meta() -> None:
    try:
        tmp = _cache_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(_STATE["meta"] or {}), f)      # (a copy: a helper thread may save while it grows)
        os.replace(tmp, _cache_path())
    except OSError as exc:
        print("Fresing Render: the Blendkit notes were not written:", exc)


def meta_of(found: core.Found):
    """The cached licence note of a downloaded file when its size and time still fit; None = not read yet."""
    row = _meta().get(found.path)
    if isinstance(row, dict) and row.get("size") == found.size and abs(row.get("mtime", 0) - found.mtime) < 1:
        return row
    return None


def read_meta(found: core.Found) -> dict:
    """Read the licence word, author and name from the asset's own metadata in its file: it is linked for a moment
    (never appended) and its library taken away again. Main thread. Unreadable → an empty note."""
    note = {"size": found.size, "mtime": found.mtime, "license": "", "author": "", "name": ""}
    lib = None
    try:
        with bpy.data.libraries.load(found.path, link=True, assets_only=True) as (src, dst):
            for attr in ("objects", "collections", "materials", "worlds", "images"):
                names = list(getattr(src, attr, []) or [])
                if names:
                    setattr(dst, attr, names[:1])
                    break
        for attr in ("objects", "collections", "materials", "worlds", "images"):
            for idb in list(getattr(bpy.data, attr)):
                if getattr(idb, "library", None) is not None and idb.library.filepath and \
                        os.path.normcase(bpy.path.abspath(idb.library.filepath)) == os.path.normcase(found.path):
                    lib = idb.library
                    ad = getattr(idb, "asset_data", None)
                    if ad is not None and not note["license"]:
                        note["license"] = str(getattr(ad, "license", "") or "")
                        note["author"] = str(getattr(ad, "author", "") or "")
                        if not note["license"]:      # their add-on also writes "license:<word>" as an asset tag
                            note["license"] = core.tag_value([t.name for t in ad.tags], "license")
                        note["name"] = idb.name
    except Exception as exc:  # noqa: BLE001 - one unreadable file never stops the list
        print("Fresing Render: Blendkit's file was not read:", found.path, exc)
    finally:
        if lib is not None:
            try:
                bpy.data.libraries.remove(lib)
            except Exception:  # noqa: BLE001
                pass
    _meta()[found.path] = note
    return note


HELPER_TIME = 60.0                      # seconds a helper may take, plus ``HELPER_PER_FILE`` a file
HELPER_PER_FILE = 3.0


def _blender_exe() -> str:
    """The Blender program to start in the background ("" when there is none: Blender as a Python module)."""
    exe = getattr(bpy.app, "binary_path", "") or ""
    try:
        from .. import winexe
        exe = winexe.console_exe(exe) or exe          # Windows: blender.exe (no window: CREATE_NO_WINDOW below)
    except Exception:  # noqa: BLE001
        pass
    return exe if exe and os.path.isfile(exe) else ""


def helper_command(out: str, paths: list) -> tuple:
    """(command, working folder) of the helper that reads ``paths``: Blender in the background with an empty project
    (``--factory-startup``), or – Blender as a Python module – this Python with ``bpy``."""
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blendkit_meta.py")
    exe = _blender_exe()
    if exe:
        return ([exe, "--background", "--factory-startup", "-noaudio", "--python", script, "--", out] + list(paths),
                os.path.dirname(exe))
    import sys                           # (-I: the script's folder is not put first on the path – blender/ holds a
    return [sys.executable, "-I", script, "--", out] + list(paths), None   # copy.py and a queue.py)


def read_in_helper(found: list) -> dict | None:
    """Task 0704 (0668 FG 9): the notes of ``found`` read by a helper Blender, never in the open project (linking a
    file there cost 1.3–1.6 s at 25,000 objects). Any thread. None when no helper ran (it could not start, took too
    long or wrote nothing)."""
    import subprocess
    import sys
    import tempfile
    if not found:
        return {}
    out = os.path.join(tempfile.gettempdir(), f"fresing_blendkit_{os.getpid()}_{threading.get_ident()}_"
                                              f"{int(time.time() * 1000)}.json")
    cmd, cwd = helper_command(out, [f.path for f in found])
    kwargs = ({"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if sys.platform == "win32"
              else {"start_new_session": True})
    try:
        subprocess.run(cmd, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                       timeout=HELPER_TIME + HELPER_PER_FILE * len(found), check=False, **kwargs)
        with open(out, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print("Fresing Render: Blendkit's licences were not read by a helper:", exc)
        return None
    finally:
        for f in (out, out + ".part"):
            try:
                os.remove(f)
            except OSError:
                pass
    if not isinstance(raw, dict):
        return None
    notes = {}
    for f in found:
        row = raw.get(f.path)
        if not isinstance(row, dict):
            continue
        lic = str(row.get("license") or "")
        if not lic:                                    # their add-on also writes "license:<word>" as an asset tag
            lic = core.tag_value([str(t) for t in row.get("tags") or []], "license")
        notes[f.path] = {"size": f.size, "mtime": f.mtime, "license": lic, "author": str(row.get("author") or ""),
                         "name": str(row.get("name") or "")}
        if not row.get("ok"):
            print("Fresing Render: Blendkit's file was not read:", f.path, row.get("error", ""))
    return notes


def _read_batch(todo: list) -> bool:
    """Read ``todo``'s notes in a helper and keep them (a helper thread in the window). False: no helper ran – the
    caller reads them the old way, one per timer step."""
    notes = read_in_helper(todo)
    if notes is None:
        return False
    meta = _meta()
    for f in todo:                                     # a file the helper did not answer for: an empty note
        meta[f.path] = notes.get(f.path) or {"size": f.size, "mtime": f.mtime, "license": "", "author": "",
                                             "name": ""}
    _save_meta()
    return True


def _read_next() -> float | None:
    """A timer (only when no helper could run): one file per step; ends when every file has its note."""
    todo = [f for f in _STATE["found"] if meta_of(f) is None]
    if not todo:
        _STATE["reading"] = False
        _save_meta()
        libraries.picker_changed()
        return None
    read_meta(todo[0])
    if len(todo) == 1:
        _save_meta()
    libraries.picker_changed()
    return 0.05


def read_all_now() -> None:
    """Every note at once (tests, the PC check, the background)."""
    for f in _STATE["found"]:
        if meta_of(f) is None:
            read_meta(f)
    _save_meta()


def _start_reading() -> None:
    """Task 0704: the unread files go to a helper Blender in a helper thread – Blender's own thread never links
    their files into the open project. Only if no helper runs: the old way, one file per timer step."""
    if _STATE["reading"] or bpy.app.background:
        return
    todo = [f for f in _STATE["found"] if meta_of(f) is None]
    if not todo:
        return
    _STATE["reading"] = True

    def work():
        ok = False
        try:
            ok = _read_batch(todo)
        except Exception as exc:  # noqa: BLE001 - the old way then
            print("Fresing Render: Blendkit's licences:", exc)
        if ok:
            _STATE["reading"] = False
            libraries.picker_changed()
            return

        def later():                       # on Blender's thread
            if not bpy.app.timers.is_registered(_read_next):
                bpy.app.timers.register(_read_next, first_interval=0.2, persistent=True)
            return None
        try:
            bpy.app.timers.register(later, first_interval=0.05, persistent=True)
        except Exception as exc:  # noqa: BLE001 - never leave "reading" on for good
            print("Fresing Render: Blendkit's licences:", exc)
            _STATE["reading"] = False

    threading.Thread(target=work, daemon=True).start()


# ---------------------------------------------------------------------------------------------- the list


def refresh(force: bool = False, wait: bool = False) -> None:
    fresh = time.monotonic() - _STATE["time"] < TTL
    if (fresh and not force) or (_STATE["busy"] and not wait):
        return
    _STATE["time"] = time.monotonic()
    where = folders()
    if wait or bpy.app.background:
        _STATE["found"] = core.scan(where)
        return
    _STATE["busy"] = True

    def work():
        try:
            _STATE["found"] = core.scan(where)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: Blendkit's folders were not read:", exc)
        finally:
            _STATE["busy"] = False
            libraries.picker_changed()

    threading.Thread(target=work, daemon=True).start()


def item_of(found: core.Found, note: dict | None):
    text, pass_on = core.licence_of((note or {}).get("license"))
    side = LB.sidecar(**{k: v for k, v in core.sidecar_for(found, note).items()
                         if k in ("name", "kind", "source", "source_id", "source_url", "licence", "licence_url",
                                  "pass_on", "author")}, sha256="")
    return AP.Item(key=f"blendkit:{found.path}", kind=found.kind, name=(note or {}).get("name") or found.name,
                   source=KEY, source_label="Blendkit", licence=text, may_travel=LB.travel_text(pass_on),
                   on_pc=True, size_bytes=found.size, author=(note or {}).get("author", ""),
                   icon=ICONS.get(found.kind, "FILE"), file=found.path, sidecar=side,
                   note="" if note else "Reading its licence from the file…")


def entries(kind: str) -> list:
    if not installed():
        return []
    refresh()
    _start_reading()
    return [item_of(f, meta_of(f)) for f in _STATE["found"] if f.kind == kind]


def forget() -> None:
    _STATE.update(found=[], time=-1e9, meta=None, reading=False)


# ---------------------------------------------------------------------------------------------- the line + buttons


def draw_line(layout, context) -> None:
    """Under the Source list: "Blendkit  Get…" or "Blendkit  Open" (hidden by the company switch: ``draw_extras``)."""
    sync()
    row = layout.row(align=True)
    row.label(text="Blendkit", icon="URL")
    if installed():
        row.operator("fresing.blendkit_open", text=core.LINE_OPEN)
    else:
        row.operator("fresing.blendkit_get", text=core.LINE_GET)


def open_url(url: str) -> None:
    """The browser opens the address (the only thing this task ever sends anywhere – and not from the app)."""
    bpy.ops.wm.url_open(url=url)


class FRESING_OT_blendkit_get(bpy.types.Operator):
    """Blendkit's own add-on; you sign in with your own Blendkit account. Free assets without an account; paid plans per seat. Opens their install page in your browser"""

    bl_idname = "fresing.blendkit_get"
    bl_label = "Get Blendkit…"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return allowed()

    def execute(self, context):
        open_url(core.GET_URL)
        self.report({"INFO"}, "Blendkit's page is open in your browser. Install their add-on there, then come back here.")
        return {"FINISHED"}


def show_panel(context) -> str:
    """Make their sidebar tab visible in the main 3D view; returns a plain line for the user."""
    done = False
    for win in context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            try:
                set_regions(area, show_region_ui=True)
            except Exception:  # noqa: BLE001
                continue
            for region in area.regions:
                if region.type == "UI":
                    try:
                        region.active_panel_category = "Blendkit"
                    except Exception:  # noqa: BLE001 - the tab is then one click away
                        pass
            done = True
            break
        if done:
            break
    if done:
        try:   # their own search bar, when their operator is there (it needs the 3D view's window)
            bpy.ops.view3d.run_assetbar_start_modal("INVOKE_DEFAULT")
        except Exception:  # noqa: BLE001
            pass
        return "Blendkit's panel is in the sidebar of the 3D view (tab Blendkit)."
    return "Open a 3D view to see Blendkit's panel."


class FRESING_OT_blendkit_open(bpy.types.Operator):
    """Shows Blendkit's own panel (search, drag and drop). Blender's own panels are shown for that; Back to the Fresing window returns. What you download shows in this window under Blendkit (on this PC)"""

    bl_idname = "fresing.blendkit_open"
    bl_label = "Open Blendkit"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return allowed() and installed()

    def execute(self, context):
        name = module_name()
        if name and not enabled():
            try:
                import addon_utils
                addon_utils.enable(name, default_set=True, persistent=True)
            except Exception as exc:  # noqa: BLE001
                self.report({"ERROR"}, f"Blendkit could not be turned on: {exc}")
                return {"CANCELLED"}
        from . import quiet
        if not quiet.all_shown(context.scene):
            try:
                bpy.ops.fresing.blender_all()
            except Exception as exc:  # noqa: BLE001 - e.g. the Client view's lock: say so
                self.report({"WARNING"}, f"Blender's own panels could not be shown ({exc}).")
        self.report({"INFO"}, show_panel(context))
        forget_time()
        return {"FINISHED"}


def forget_time() -> None:
    _STATE["time"] = -1e9              # look at the folders again at the next draw: a download may have come


CLASSES = (FRESING_OT_blendkit_get, FRESING_OT_blendkit_open)


def register() -> None:
    libraries.register_source(KEY, entries, show=False, label=core.SOURCE_LABEL)
    libraries.register_draw(KEY, draw_line)
    sync()


def unregister() -> None:
    libraries.unregister_source(KEY)
    LB.show(KEY, False)
    forget()
