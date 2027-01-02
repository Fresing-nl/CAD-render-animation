"""Project names (task 0291): a new project is named after its first model; Save as offers "<name> (1)".

* **Save** (Ctrl+S, File > Save, the Client view's File > Save) of a project never saved opens Blender's file browser
  with the name filled in: the first model imported (``core/project_name.proposal``), in the first model's STEP
  folder (Locations, task 0272, has no projects folder). Setting Settings > General "Name of a new project": First
  model's name / Leave empty. A saved project: Blender's own Save, unchanged.
* **Save as…** (Ctrl+Shift+S, File > Save As…) of a saved project opens a small box with "<name> (1)" – the next free
  number in the project's folder – already selected: type over it, Save. The box's folder field (its folder button
  picks another folder, task 0463) is the only choice: one Save, no second file window. A project never saved: as Save.
* Blender's File menu keeps all its entries: its own draw runs with a stand-in layout that hands its Save and Save As
  entries to the app's operators (``_file_menu``); every other entry and every appended function stay Blender's.
* **Any other way to the save browser** (the "Save changes?" question when closing, Save as and update …): a draw
  handler of the file browser fills in the proposal once when Blender's own name ("untitled.blend") is there.
* Task 0419: Save refuses while someone else has the project open (``project_lock.refuse_save``); Blender's own saves
  of it fail on purpose (``project_lock._guard``).
* An already saved project is never renamed by the app (``wm.save_mainfile`` on a saved project is left alone).
"""

from __future__ import annotations

import os

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import project_name as core

BLENDER_DEFAULT = ("untitled.blend", "", ".blend")   # the names Blender puts in a new project's save browser (".blend":
                                                     # what it makes of an empty name)
_S: dict = {"handler": None, "done": set(), "keys": [], "menu": None}
FILLED = [0]                                  # browsers the fallback filled in (tests, the PC check)


# ---------------------------------------------------------------------------
# the first model and the proposal
# ---------------------------------------------------------------------------

def first_model(scene=None):
    """The model root imported first (``build.PROP_IMPORTED``; older projects: by name), or None."""
    from . import build
    scene = scene if scene is not None else bpy.context.scene
    try:
        from . import samples
        roots = [r for r in build.model_roots(scene) if samples.TAG not in r]
    except Exception:  # noqa: BLE001
        return None
    if not roots:
        return None
    return min(roots, key=lambda r: (float(r.get(build.PROP_IMPORTED, 1e18)), r.name))


# ---------------------------------------------------------------------------
# task 0522 (user tests F1): a model is named after its file
# ---------------------------------------------------------------------------

MODEL_NAME = "fr_model_name"      # on a model root: the model's name as the user sees it (the file's at the import)
UPDATED = "fr_updated"            # on a model root: when the last model update was made (seconds)


def name_new(root) -> str:
    """A new import: the model is named after its file ("crane_revB"); the STEP's own root name stays the object's
    and the part tree's. Returns the name ("" = the file gave none: the old way)."""
    from . import build
    name = core.from_file(str(root.get(build.PROP_SOURCE, "") or ""))
    if name:
        root[MODEL_NAME] = name
    return name


def own_name(root) -> str:
    """The model's own name (a new import's file name, or what Rename gave it); a project made before 0522: its
    CAD name, as it always showed."""
    from . import build
    name = str(root.get(MODEL_NAME, "") or "")
    return name or str(root.get(build.PROP_NAME, "") or root.name)


def labels(scene=None) -> dict:
    """{root object name: the model's name as shown} – two models of one file: "crane_revB", "crane_revB (2)"."""
    from . import build, panel_cache
    scene = scene if scene is not None else bpy.context.scene
    try:                                   # the panel's kept list: never a pass over the scene per redraw (0482)
        roots = sorted(panel_cache.model_roots(scene), key=lambda r: (float(r.get(build.PROP_IMPORTED, 1e18)), r.name))
    except Exception:  # noqa: BLE001
        return {}
    return dict(zip((r.name for r in roots), core.labels([own_name(r) for r in roots])))


def label(root, scene=None) -> str:
    """The model's name as shown (1 Import, 2 Structure's top row, the project's proposal)."""
    if root is None:
        return ""
    if MODEL_NAME not in root:
        return own_name(root)          # an older project: as it was (no other model's name to tell apart from)
    return labels(scene).get(root.name, own_name(root))


def source_line(root) -> str:
    """"from crane_revB.step · updated 4 Dec" for a model's line in 1 Import."""
    from . import build
    upd = root.get(UPDATED)
    imp = root.get(build.PROP_IMPORTED)
    return core.source_line(str(root.get(build.PROP_SOURCE, "") or ""), float(imp) if imp else None,
                            float(upd) if upd else None)


def after_update(old_name: str, new_root) -> None:
    """A model update keeps the model's own name and notes its date (the root may be a new object)."""
    if new_root is None:
        return
    import time
    if old_name:
        new_root[MODEL_NAME] = old_name
    new_root[UPDATED] = time.time()


def model_name(scene=None) -> str:
    """The first model's name as a file name ("" when there is none): its own name (task 0522: the file's), else its
    CAD name, else its object name, else its STEP file's name."""
    from . import build
    root = first_model(scene)
    if root is None:
        return ""
    for raw in (root.get(MODEL_NAME, ""), root.get(build.PROP_NAME, ""), root.name,
                os.path.splitext(os.path.basename(str(root.get(build.PROP_SOURCE, ""))))[0]):
        name = core.clean(str(raw or ""))
        if name:
            return name
    return ""


def model_title(scene=None) -> str:
    """The first model's name as the first save proposes it (a model inside the app: named after its file, task 0463);
    "" when there is no model."""
    name = model_name(scene)
    root = first_model(scene)
    if name and root is not None:
        from . import build
        src = str(root.get(build.PROP_SOURCE, ""))
        if src and _inside_app(os.path.dirname(src)):
            base = os.path.splitext(os.path.basename(src))[0].replace("_", " ").replace(".", " ").strip()
            return core.clean(base[:1].upper() + base[1:].lower()) or name
    return name


def mode() -> str:
    from . import prefs
    try:
        m = prefs.get().new_project_name
    except Exception:  # noqa: BLE001
        return core.DEFAULT_MODE
    return m if m in core.MODES else core.DEFAULT_MODE


def proposal(scene=None) -> str:
    """The file name (without .blend) the first save proposes. A model whose STEP lies inside the app (learning set,
    lesson, sample; task 0463) is named after its file in plain words ("Test crane"), never TEST.CRANE."""
    name = model_title(scene)
    return core.proposal(name, mode())


def folder(scene=None) -> tuple[str, str]:
    """(folder, where): the folder the first save opens in and in words which one it is. The first model's STEP
    folder when it is there; else Documents."""
    from . import build
    root = first_model(scene)
    src = str(root.get(build.PROP_SOURCE, "")) if root is not None else ""
    d = os.path.dirname(src) if src else ""
    if d and os.path.isdir(d) and not _inside_app(d):       # task 0463: a STEP of the app's own samples / lessons
        return d, "the first model's folder"
    try:
        from . import rule_sets
        docs = rule_sets.documents_dir()     # (Windows asks the system: OneDrive may have moved it)
    except Exception:  # noqa: BLE001
        docs = ""
    if docs and os.path.isdir(docs):
        mine = os.path.join(docs, "Fresing Render")
        if _inside_app(d) and os.path.isdir(mine):
            return mine, "your projects folder"
        return docs, "Documents"
    return "", "Blender's last folder"


def _inside_app(path: str) -> bool:
    """True when ``path`` lies inside the add-on's own folder (its test models, lessons, samples)."""
    if not path:
        return False
    try:
        pkg = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return os.path.commonpath([pkg, os.path.realpath(path)]) == pkg
    except ValueError:
        return False


def proposed_path(scene=None) -> str:
    """The path the first save's browser opens with: folder + proposal (+ .blend); a folder with a separator at its
    end when the proposal is empty ("Leave empty"). A backup opened by hand: its project's folder and the next free name
    (task 0983)."""
    try:
        from ..core import backups
        home, of = backups.project_of(bpy.data.filepath)
        if of:
            return os.path.join(home, core.file_name(core.next_free_in(home, of)))
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the backup's project could not be told:", exc)
    d, _where = folder(scene)
    name = core.file_name(proposal(scene))
    if not d:
        return name
    return os.path.join(d, name) if name else d.rstrip("\\/") + os.sep


def save_as_proposal(project_path: str | None = None) -> str:
    """Save as on a saved project: "<name> (n)", the next free n in its folder."""
    p = project_path if project_path is not None else bpy.data.filepath
    return core.next_free_in(os.path.dirname(p), core.stem_of(p))


def _invoke_browser(filepath: str) -> set:
    if bpy.app.background:               # no browser there: Blender would save straight away, over a file too
        print("Fresing Render: no file browser in a background Blender:", filepath)
        return {"CANCELLED"}
    try:
        return bpy.ops.wm.save_as_mainfile("INVOKE_DEFAULT", filepath=filepath)
    except RuntimeError as exc:
        print("Fresing Render: the save browser could not open:", exc)
        return {"CANCELLED"}


def _saved() -> str:
    """The project's own file – '' for a project never saved and for a recovered copy or Blender autosave (task 0706,
    0663: its first Save asks where, like a new project's)."""
    try:
        from . import backups
        return backups.project_file()
    except Exception:  # noqa: BLE001
        return bpy.data.filepath


def _locked() -> bool:
    try:
        from . import lock
        return bool(lock.ON[0])
    except Exception:  # noqa: BLE001
        return False


# ---------------------------------------------------------------------------
# the operators
# ---------------------------------------------------------------------------

class FRESING_OT_save(bpy.types.Operator):
    """Saves the project. A project never saved: the file browser opens with the first model's name filled in, in
    its STEP folder (Fresing Settings > General: Name of a new project). A saved project is saved under its own name –
    not while someone else has it open ("In use by …"): then use Save As… to keep your changes"""

    bl_idname = "fresing.save"
    fr_try_gate = "writes the project to a file"  # task 0777
    fr_client_view = "saves the project (task 0291) – it opens in the Client view again"
    bl_label = "Save"
    bl_options = {"INTERNAL"}

    show_save_modified_images_dialog: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, default=False)

    def invoke(self, context, event):
        return self.execute(context)

    def execute(self, context):
        from . import compat
        if compat.refuse_save(self):         # task 0352: a project from a newer app is never saved over itself
            return {"CANCELLED"}
        from . import project_lock
        if _saved() and project_lock.refuse_save(self):   # task 0419: never over a colleague's open project
            return {"CANCELLED"}
        if _saved():
            res = bpy.ops.wm.save_mainfile("EXEC_DEFAULT")
            if _locked() and "FINISHED" in res:            # task 0449 (owner's pick P2): says what the save keeps
                from . import lock
                self.report({"INFO"}, lock.SAVED)
            return res
        return _invoke_browser(proposed_path(context.scene))


_SHOWN = {"folder": None}


def _redraw_when_changed(folder: str) -> None:
    """Task 0494 (row 28): the dialog kept showing the old folder after the folder button's pick until the next try.
    When the folder differs from the one drawn last, ask every window to draw once more from a timer."""
    if _SHOWN["folder"] == folder:
        return
    first = _SHOWN["folder"] is None
    _SHOWN["folder"] = folder
    if first or bpy.app.background:
        return

    def again():
        try:
            for win in bpy.context.window_manager.windows:
                for area in win.screen.areas:
                    area.tag_redraw()
        except Exception:  # noqa: BLE001
            pass
        return None
    bpy.app.timers.register(again, first_interval=0.05)


class FRESING_OT_save_as(bpy.types.Operator):
    """Saves the project as a new project file. A saved project: proposes "name (1)" – the next free number in its
    folder – selected, so you can type another name before saving. A project never saved: as Save"""

    bl_idname = "fresing.save_as"
    fr_try_gate = "writes the project to a file"  # task 0777
    fr_form = "popup"                 # one name, selected to type over, then Save (task 0291)
    bl_label = "Save As…"
    bl_options = {"INTERNAL"}

    name: StringProperty(name="Name", description="The new project's file name (.blend is added). It is saved in "
                                                  "the folder below (the project's own by default)")
    folder: StringProperty(name="Folder", subtype="DIR_PATH",
                           description="The folder the new project is saved in. The folder button picks another "
                                       "one; then Save saves there, once (task 0463)")
    show_save_modified_images_dialog: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, default=False)

    @classmethod
    def poll(cls, context):
        return not _locked()             # the Client view: Save As is off (lock.py)

    def invoke(self, context, event):
        if refuse_newer(self):           # task 0522 (F5): a newer project's copy would be look-only too
            return {"CANCELLED"}
        if not _saved():
            return _invoke_browser(proposed_path(context.scene))
        self.name = save_as_proposal()
        self.folder = os.path.dirname(bpy.data.filepath)
        from . import tour
        own_name, own_folder = tour.save_as_defaults(context.scene)       # task 0499: a Learning hub project: its
        if own_name:                                                    # title, in Documents (not "Test tour … files")
            self.name, self.folder = core.next_free_in(own_folder, own_name), own_folder
        _SHOWN["folder"] = None
        return context.window_manager.invoke_props_dialog(self, width=460, title="Save as a new project",
                                                          confirm_text="Save")

    def draw(self, context):
        layout = self.layout
        layout.activate_init = True      # the name field opens in edit mode, all of it selected: type over it
        layout.prop(self, "name", text="")
        problem = core.typed_problem(self.name)
        layout.prop(self, "folder", text="")        # its folder button only picks the folder: one save, in the box
        _redraw_when_changed(self.folder)
        if problem:
            row = layout.row()
            row.alert = True
            row.label(text=problem, icon="ERROR")

    def execute(self, context):
        if refuse_newer(self):
            return {"CANCELLED"}
        if not _saved():
            return _invoke_browser(proposed_path(context.scene))
        problem = core.typed_problem(self.name)
        if problem:
            self.report({"ERROR"}, problem)
            return {"CANCELLED"}
        folder = self.folder.strip() if self.folder else ""
        if folder and not os.path.isdir(bpy.path.abspath(folder)):
            self.report({"ERROR"}, "That folder is not there")
            return {"CANCELLED"}
        path = target(self.name, folder=bpy.path.abspath(folder) if folder else None)
        from . import project_lock
        if project_lock.refuse_save(self, path):    # task 0494: someone has that file open – one plain message, no write
            return {"CANCELLED"}
        if os.path.exists(path):         # never over another file without a question: Blender's browser asks
            self.report({"WARNING"}, f"{os.path.basename(path)} is there already: pick a name in the file browser")
            return _invoke_browser(path)
        from . import tour
        if tour.is_tour(context.scene):
            tour.make_own(context.scene, os.path.splitext(os.path.basename(path))[0])   # task 0499: his names now
        try:
            bpy.ops.wm.save_as_mainfile("EXEC_DEFAULT", filepath=path)
        except RuntimeError as exc:
            self.report({"ERROR"}, f"Could not save {path}: {exc}")
            return {"CANCELLED"}
        from . import review_things
        why = review_things.after_save_as()          # task 0835h: the review notes come along; when not, it is said
        self.report({"WARNING"} if why else {"INFO"}, f"Saved as {os.path.basename(path)}" + (f". {why}" if why else ""))
        return {"FINISHED"}


REFUSED_AS = [0]                          # Save As refused for a newer project (tests, the PC check)


def refuse_newer(op=None) -> bool:
    """Task 0522 (user tests F5): Save As of a project from a newer app is refused – its copy could only be looked at
    too (``compat.save_hook`` keeps the newer stamp). The message offers Update now."""
    from . import compat
    st = compat.newer()
    if not st:
        return False
    REFUSED_AS[0] += 1
    note = compat.save_as_note()
    if op is not None:
        try:
            op.report({"WARNING"}, note)
        except Exception:  # noqa: BLE001
            pass
    compat._say(note)
    _offer_update(note)
    return True


def _offer_update(note: str) -> None:
    """A small window with the reason and Update now (``fresing.update_check``: looks for the new version, then
    offers to install it)."""
    if bpy.app.background:
        return

    def show():
        try:
            wm = bpy.context.window_manager
            win = wm.windows[0] if wm and wm.windows else None
            if win is None:
                return None

            def draw(menu, _context):
                col = menu.layout.column()
                for part in note.split(". "):
                    col.label(text=part.rstrip(".") + ".")
                col.operator_context = "EXEC_DEFAULT"
                col.operator("fresing.update_check", text="Update now", icon="FILE_REFRESH")
            with bpy.context.temp_override(window=win, screen=win.screen):
                wm.popup_menu(draw, title="Not saved: a project from a newer Fresing Render", icon="ERROR")
        except Exception as exc:  # noqa: BLE001
            print(f"Fresing Render: {exc}")
        return None
    bpy.app.timers.register(show, first_interval=0.1)


def target(name: str, project_path: str | None = None, folder: str | None = None) -> str:
    p = project_path if project_path is not None else bpy.data.filepath
    return os.path.join(folder or os.path.dirname(p), core.file_name(name))


class FRESING_OT_save_as_browse(bpy.types.Operator):
    """Opens Blender's file browser to save the project as a new project file in another folder, with the name
    typed in the box"""

    bl_idname = "fresing.save_as_browse"
    fr_try_gate = "writes the project to a file"  # task 0777
    bl_label = "Other folder…"
    bl_options = {"INTERNAL"}

    filepath: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, subtype="FILE_PATH")

    @classmethod
    def poll(cls, context):
        return not _locked()

    def invoke(self, context, event):
        return self.execute(context)

    def execute(self, context):
        if refuse_newer(self):
            return {"CANCELLED"}
        if self.filepath:
            return _invoke_browser(self.filepath)
        if bpy.data.filepath:
            return _invoke_browser(target(save_as_proposal()))
        return _invoke_browser(proposed_path(context.scene))


# ---------------------------------------------------------------------------
# Blender's File menu: Save and Save As go to the app's operators
# ---------------------------------------------------------------------------

REDIRECT = {"wm.save_mainfile": "fresing.save", "wm.save_as_mainfile": "fresing.save_as"}


class _Layout:
    """A stand-in for the menu's layout: Blender's "Save" and "Save As…" (not Save Copy, Save Incremental) call the
    app's operators; everything else goes to the real layout."""

    def __init__(self, layout):
        object.__setattr__(self, "_real", layout)
        object.__setattr__(self, "_seen", set())

    def __getattr__(self, name):
        return getattr(self._real, name)

    def __setattr__(self, name, value):
        setattr(self._real, name, value)

    def operator(self, idname, *args, **kw):
        new = REDIRECT.get(idname)
        if new is not None and idname not in self._seen and _has(new):
            self._seen.add(idname)       # the first of each: "Save As…" – "Save Copy…" stays Blender's
            return self._real.operator(new, *args, **kw)
        return self._real.operator(idname, *args, **kw)


class _Menu:
    def __init__(self, menu):
        self.layout = _Layout(menu.layout)
        self._menu = menu

    def __getattr__(self, name):
        return getattr(self._menu, name)


def _has(idname: str) -> bool:
    cat, name = idname.split(".")
    return hasattr(getattr(bpy.types, f"{cat.upper()}_OT_{name}", None), "bl_idname")


def file_menu_draw(self, context):
    """Blender's own File menu, drawn with the stand-in layout – or (task 0367) the quiet window's shorter one."""
    from . import quiet
    try:
        if quiet.file_menu(self, context):
            return None
    except Exception as exc:  # noqa: BLE001 - Blender's own then
        print("Fresing Render: quiet File menu not drawn:", exc)
    orig = _S["menu"][0] if _S["menu"] else None
    if orig is None:
        return None
    try:
        return orig(_Menu(self), context)
    except Exception:  # noqa: BLE001 - never lose the File menu: Blender's own drawing then
        return orig(self, context)


def _swap_file_menu(on: bool) -> None:
    from . import quiet
    cls = getattr(bpy.types, "TOPBAR_MT_file", None)
    if cls is None:
        return
    funcs = quiet.draw_funcs(cls)
    if on and _S["menu"] is None:
        i = quiet._own(cls, funcs)
        if i >= 0:
            _S["menu"] = (funcs[i], file_menu_draw)
            funcs[i] = file_menu_draw
    elif not on and _S["menu"] is not None:
        orig, mine = _S["menu"]
        for i, f in enumerate(funcs):
            if f is mine:
                funcs[i] = orig
        _S["menu"] = None


def menu_swapped() -> bool:
    return _S["menu"] is not None


# ---------------------------------------------------------------------------
# any other way to the save browser: fill in the proposal once
# ---------------------------------------------------------------------------

def _key(screen, space) -> tuple:
    """One save browser, for this session. Not its memory address alone: a new browser often gets the address of the
    one just closed, was taken for it and kept Blender's own name (task 0791). Its screen is new each time and has a
    number Blender never gives twice in a session."""
    return screen.session_uid, space.as_pointer()


def _save_browsers():
    """(screen, space, operator) of every open save browser."""
    wm = bpy.context.window_manager
    for win in (wm.windows if wm else ()):
        for area in (win.screen.areas if win.screen else ()):
            if area.type != "FILE_BROWSER":
                continue
            space = area.spaces.active
            op = getattr(space, "active_operator", None)
            idname = (getattr(op, "bl_idname", "") or "").lower()
            if "save_as_mainfile" in idname or "save_mainfile" in idname:
                yield win.screen, space, op


def fill_browsers() -> int:
    """A never-saved project's save browser that shows Blender's own name gets the proposal (once per browser).
    Returns how many were filled."""
    n = 0
    if bpy.data.filepath:
        return 0
    for screen, space, op in _save_browsers():
        key = _key(screen, space)
        if key in _S["done"]:
            continue
        _S["done"].add(key)
        params = space.params
        if params is None or getattr(getattr(op, "properties", None), "copy", False):
            continue
        if (params.filename or "").lower() not in BLENDER_DEFAULT:
            continue                     # the app's own operators already put a name in
        path = proposed_path(bpy.context.scene)
        d, name = os.path.split(path)
        if name == params.filename and (not d or os.path.normpath(d) == os.path.normpath(_dir(params))):
            continue
        try:
            if d:
                params.directory = d.encode("utf-8") if isinstance(params.directory, bytes) else d
            params.filename = name
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: could not fill in the project name:", exc)
            continue
        n += 1
        FILLED[0] += 1
    return n


def _dir(params) -> str:
    d = params.directory
    return d.decode("utf-8", "surrogateescape") if isinstance(d, bytes) else d


def _fill_timer():
    try:
        fill_browsers()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (project name):", exc)
    return None


def _on_browser_draw():
    """Draw handler of every file browser: cheap – a timer does the work once a save browser of a new project is
    seen."""
    if bpy.data.filepath:
        return
    space = bpy.context.space_data
    screen = bpy.context.screen
    if space is None or screen is None or _key(screen, space) in _S["done"]:
        return
    if not bpy.app.timers.is_registered(_fill_timer):
        bpy.app.timers.register(_fill_timer, first_interval=0.0)


@persistent
def _forget(_dummy=None):
    _S["done"].clear()


# ---------------------------------------------------------------------------
# keys: Ctrl+S / Ctrl+Shift+S
# ---------------------------------------------------------------------------

KEYS = (("fresing.save", {"ctrl": True}), ("fresing.save_as", {"ctrl": True, "shift": True}))


def _add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    for idname, mods in KEYS:
        kmi = km.keymap_items.new(idname, "S", "PRESS", **mods)
        _S["keys"].append((km, kmi))


def _remove_keys() -> None:
    for km, kmi in _S["keys"]:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _S["keys"].clear()


class FRESING_OT_model_rename(bpy.types.Operator):
    """Gives the model another name – the name 1 Import, 2 Structure's top row and a new project's first save use.
    Its file and its parts' names stay as they are"""

    bl_idname = "fresing.model_rename"
    fr_form = "popup"                 # one name, selected to type over, then Rename (task 0522)
    bl_label = "Rename…"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    root: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    name: StringProperty(name="Name", description="The model's new name, e.g. \"Crane rev B\"")

    @classmethod
    def poll(cls, context):
        return not _locked()             # the Client view renames nothing

    def invoke(self, context, event):
        root = bpy.data.objects.get(self.root)
        if root is None:
            return {"CANCELLED"}
        self.name = label(root, context.scene)
        return context.window_manager.invoke_props_dialog(self, width=360, title="Rename the model",
                                                          confirm_text="Rename")

    def draw(self, context):
        layout = self.layout
        layout.activate_init = True
        layout.prop(self, "name", text="")
        problem = core.rename_problem(self.name)
        if problem:
            row = layout.row()
            row.alert = True
            row.label(text=problem, icon="ERROR")

    def execute(self, context):
        root = bpy.data.objects.get(self.root)
        if root is None:
            self.report({"ERROR"}, "That model is not in the project any more")
            return {"CANCELLED"}
        problem = core.rename_problem(self.name)
        if problem:
            self.report({"ERROR"}, problem)
            return {"CANCELLED"}
        root[MODEL_NAME] = self.name.strip()
        try:
            from . import panel_cache
            panel_cache.drop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import logic
            logic.rebuild_tree(context.scene)
        except Exception:  # noqa: BLE001
            pass
        self.report({"INFO"}, f"The model is now called {self.name.strip()}")
        return {"FINISHED"}


class FRESING_OT_open_read_only(bpy.types.Operator):
    """Keeps this project read-only while a colleague has it open: nothing is saved over their file (Save, backups,
    the render queue and model updates are off). Save As… still makes your own copy to work on"""

    bl_idname = "fresing.open_read_only"
    fr_client_view = "makes a colleague's project read-only – saves nothing (task 0522)"
    bl_label = "Open read-only"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        from . import project_lock
        note = project_lock.open_read_only()
        if not note:
            self.report({"WARNING"}, "Nobody else has this project open: it is yours to work on")
            return {"CANCELLED"}
        self.report({"INFO"}, note)
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# task 0560 (0550 D): "Save changes before closing?" goes on after Save
# ---------------------------------------------------------------------------

_PENDING = {"action": "", "filepath": ""}      # waiting for a save browser: what to do when the file is saved
WENT = []                                      # what was done (tests): "NEW" / "OPEN" / "QUIT"
_ACTIONS = (("NEW", "New project", "Starts a new empty project"),
            ("OPEN", "Open", "Opens another project"),
            ("QUIT", "Quit", "Closes Fresing Render"),
            ("DRIVE", "Test drive", "Starts a test drive in a new project"))      # task 0916a: filepath = "<vehicle>|<ground>"


def go_on(action: str, filepath: str = "") -> set:
    """The thing the user asked for, without Blender's own question (it already was asked)."""
    WENT.append(action)
    if bpy.app.background and action == "QUIT":
        return {"FINISHED"}                      # never quits a test
    if action == "NEW":
        from . import quiet
        result = bpy.ops.wm.read_homefile("EXEC_DEFAULT", app_template=quiet.template())
        if "FINISHED" in result and filepath == "START":
            from . import scene_start
            try:
                scene_start.apply(bpy.context.scene)
            except (OSError, KeyError, TypeError, ValueError, RuntimeError) as exc:
                bpy.context.scene.fresing.last_message = f"Could not use your start scene: {exc}"
        return result
    if action == "OPEN":
        if filepath:
            return bpy.ops.wm.open_mainfile("EXEC_DEFAULT", filepath=filepath)
        return bpy.ops.wm.open_mainfile("INVOKE_DEFAULT")
    if action == "DRIVE":
        from . import ops_test_drive
        return ops_test_drive.start_later(filepath)
    return bpy.ops.wm.quit_blender("EXEC_DEFAULT")


def save_then(action: str, filepath: str = "", op=None) -> set:
    """Save, then go on. A saved project is saved at once; one never saved opens the save browser with the model's name
    (never "Untitled.blend") and goes on when the file is written (``after_save``); a refused save stops here."""
    from . import backups
    if _saved():
        from . import compat, project_lock
        if compat.refuse_save(op) or project_lock.refuse_save(op):
            return {"CANCELLED"}
        try:
            done = "FINISHED" in bpy.ops.wm.save_mainfile("EXEC_DEFAULT")
        except RuntimeError as exc:              # Blender says itself what went wrong
            if op is not None:
                op.report({"ERROR"}, f"Not saved: {exc}")
            done = False
        if not done or backups.save_failed():    # (task 0983: Blender says FINISHED on a full disk; the message is out)
            return {"CANCELLED"}
        return go_on(action, filepath)
    _PENDING.update(action=action, filepath=filepath)
    res = _invoke_browser(proposed_path(bpy.context.scene))
    if "CANCELLED" in res:
        _PENDING.update(action="", filepath="")
    return res


@persistent
def after_save(_dummy=None, *_args):
    """The save browser's file was written: do what was asked – from a timer, never inside the save: opening another
    project there frees the one Blender is still saving (task 0791: a crash at the next open, now and then). A
    background Blender runs no timers: a test calls ``go_on_pending`` once the save is over."""
    if not _PENDING["action"] or not bpy.data.filepath or bpy.app.background:
        return
    if not bpy.app.timers.is_registered(go_on_pending):
        bpy.app.timers.register(go_on_pending, first_interval=0.2)


def go_on_pending() -> None:
    """What was asked before the save browser opened, now that its file is written."""
    action, filepath = _PENDING["action"], _PENDING["filepath"]
    _PENDING.update(action="", filepath="")
    from . import backups
    if action and not backups.save_failed():
        go_on(action, filepath)


class FRESING_OT_close_go(bpy.types.Operator):
    """Goes on without saving: the changes are lost"""

    bl_idname = "fresing.close_go"
    bl_label = "Don't save"
    bl_options = {"INTERNAL"}

    action: EnumProperty(items=_ACTIONS, default="NEW", options={"HIDDEN", "SKIP_SAVE"})
    filepath: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        return go_on(self.action, self.filepath)


class FRESING_OT_close_ask(bpy.types.Operator):
    """New project, Open or Quit. With unsaved changes: Save changes before closing? – Save saves (asks for a name
    when the project has none) and then goes on; Don't save goes on; Cancel stays"""

    bl_idname = "fresing.close_ask"
    fr_form = "popup"                 # one question: Save changes before closing? Save / Don't save / Cancel (task 0560)
    bl_label = "New project"
    bl_options = {"INTERNAL"}

    action: EnumProperty(items=_ACTIONS, default="NEW", options={"HIDDEN", "SKIP_SAVE"})
    filepath: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    use_start: BoolProperty(name="Use my start scene", options={"SKIP_SAVE"},
                            description="Use your saved camera, light, weather, looks and picture settings")
    offer_start: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})
    clean: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        from . import scene_start
        self.offer_start = self.action == "NEW" and scene_start.path().is_file()
        self.clean = not bpy.data.is_dirty
        if self.clean:
            if self.offer_start:
                return context.window_manager.invoke_props_dialog(self, width=340, title="New project", confirm_text="Create")
            return go_on(self.action, self.filepath)
        return context.window_manager.invoke_props_dialog(self, width=360, title="Save changes before closing?",
                                                          confirm_text="Save")

    def destination(self):
        return "START" if self.offer_start and self.use_start else self.filepath

    def draw(self, context):
        col = self.layout.column()
        if self.offer_start:
            col.prop(self, "use_start")
        if self.clean:
            return
        name = os.path.basename(bpy.data.filepath) or "This project"
        col.label(text=f"{name} has changes that are not saved.")
        op = col.operator("fresing.close_go", text="Don't save", icon="TRASH")
        op.action, op.filepath = self.action, self.destination()

    def execute(self, context):
        if self.clean and not bpy.data.is_dirty:
            return go_on(self.action, self.destination())
        return save_then(self.action, self.destination(), self)


CLASSES = (FRESING_OT_close_ask, FRESING_OT_close_go, FRESING_OT_save, FRESING_OT_save_as, FRESING_OT_save_as_browse, FRESING_OT_model_rename,
           FRESING_OT_open_read_only)


def register() -> None:
    """The keys, the File menu and the browser handler (the classes are registered with the app's others)."""
    if after_save not in bpy.app.handlers.save_post:
        bpy.app.handlers.save_post.append(after_save)
    if bpy.app.background:
        return
    _add_keys()
    _swap_file_menu(True)
    if _S["handler"] is None:
        _S["handler"] = bpy.types.SpaceFileBrowser.draw_handler_add(_on_browser_draw, (), "WINDOW", "POST_PIXEL")
    if _forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_forget)


def unregister() -> None:
    if after_save in bpy.app.handlers.save_post:
        bpy.app.handlers.save_post.remove(after_save)
    if _forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_forget)
    if _S["handler"] is not None:
        try:
            bpy.types.SpaceFileBrowser.draw_handler_remove(_S["handler"], "WINDOW")
        except (ValueError, RuntimeError):
            pass
        _S["handler"] = None
    if bpy.app.timers.is_registered(_fill_timer):
        bpy.app.timers.unregister(_fill_timer)
    _swap_file_menu(False)
    _remove_keys()


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: the name a new project's first save proposes (task 0291): its preference (drawn in prefs.draw_general).
# ---------------------------------------------------------------------------------------------------------------------

PREFS = {
    "new_project_name": EnumProperty(
        name="Name of a new project",
        items=(("model", "First model's name", "The first save of a new project proposes the name of the first model "
                "you imported (without an Inventor version like \" v8\"), in that model's folder"),
               ("empty", "Leave empty", "The first save of a new project proposes no name: you type one")),
        default="model",
        description="What the first save of a new project proposes as its file name. Save as on a saved project "
                    "always proposes its name with (1), (2) …"),
}
