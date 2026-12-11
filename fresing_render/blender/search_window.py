"""One search inside the app (task 0537c): Fresing > Search… and the Learning hub's field open one window that finds
functions, sections of the user guide and steps of the lessons while you type.

* **The rules** are the guide's own (``core/guide_search.py``, task 0537a) through ``core/app_search.py``: the same
  words, the own words list, typo help only when exact finds little. The index is made once per session from the
  function list, the guide's index shipped beside the guide (``<extension>/guide/guide_index.json``, written by
  ``tools/build_guide.py``; else the block inside ``user_guide.html``; in a developer checkout without the built guide
  only the functions' own titles) and the lessons' steps. Nothing reads the project: a search costs a few ms on any
  model.
* **The window** is a function window (``form_window``, task 0282) with only Close: one field, the rows under it as you
  type, grouped Functions · User guide · Lessons. Each row has the buttons that exist for it: **Go there** (opens its
  side-panel section and points at the button for a few seconds, ``usage.go`` as the favourites bar does; a menu
  function opens as its menu line does), **Show me** (its lesson at that step in a new project, the app doing it – else
  its Learning-hub stop), **Guide** (the user guide at its section).
* **Keys:** typing goes into the field; Return ends the typing, then ↑ ↓ pick a row and Return does its first button;
  Esc closes the window (``form_window``'s key).
* **Workspaces:** Go there opens what the project's workspace shows; a function it hides says which workspace shows it.
  Full access shows every function. The Client view: Go there and Guide work, Show me is greyed (it opens another
  project; the customer stays in the customer's project).
"""

from __future__ import annotations

import json
import os
import time

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import app_search as A
from ..core import functions as F
from ..core import guide_search as GS
from ..core.words import plural
from . import form_window, ui

IDNAME = "fresing.search"
INDEX_FILE = "guide_index.json"      # tools/build_guide.py writes it beside user_guide.html
WIDTH, HEIGHT = 600, 640
ICONS = {"function": "TOOL_SETTINGS", "guide": "HELP", "lesson": "PLAY"}

_IDX: dict = {"idx": None, "source": "", "ms": 0.0}
_STATE: dict = {"pick": 0, "msg": "", "rows": [], "text": None, "ms": 0.0}


# ---------------------------------------------------------------------------
# the index
# ---------------------------------------------------------------------------

def guide_folder() -> str:
    from . import updates
    return os.path.join(updates.PKG_DIR, "guide")


def read_sections(folder: str | None = None) -> tuple:
    """(the guide's entries, where they came from: "index" | "page" | "") – the shipped index file, else the page."""
    folder = folder or guide_folder()
    path = os.path.join(folder, INDEX_FILE)
    try:
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                return json.load(fh), "index"
        page = os.path.join(folder, "user_guide.html")
        if os.path.isfile(page):
            with open(page, encoding="utf-8") as fh:
                return GS.read_page_index(fh.read()), "page"
    except (OSError, ValueError) as exc:
        print("Fresing Render (search): the guide's index could not be read:", exc)
    return [], ""


def lesson_steps() -> list:
    """Every step of every lesson, as the index needs it."""
    from . import lesson, lessons  # noqa: F401 - the lessons register themselves when their package is read
    out = []
    for les in lesson.LESSONS.values():
        for n, st in enumerate(les.steps, 1):
            out.append(A.LessonStep(les.id, les.title, n, len(les.steps), st.title, st.function, st.say))
    return out


def index(fresh: bool = False) -> A.Index:
    """The search index (made once per session; ``fresh`` makes it again)."""
    if _IDX["idx"] is None or fresh:
        t0 = time.perf_counter()
        sections, source = read_sections()
        _IDX["idx"] = A.Index(sections, F.FUNCTIONS.values(), lesson_steps())
        _IDX["source"] = source
        _IDX["ms"] = 1000.0 * (time.perf_counter() - t0)
    return _IDX["idx"]


def find(text: str) -> list:
    """The rows for ``text`` (kept for the window's next redraw: a redraw searches only when the words changed)."""
    if text != _STATE["text"]:
        t0 = time.perf_counter()
        _STATE["rows"] = index().find(text) if text.strip() else []
        _STATE["ms"] = 1000.0 * (time.perf_counter() - t0)
        _STATE["text"] = text
        _STATE["pick"] = 0
    return _STATE["rows"]


# ---------------------------------------------------------------------------
# what a row's buttons do
# ---------------------------------------------------------------------------

def _scene(context):
    return getattr(context, "scene", None)


def workspace_of(context) -> str:
    from . import workspaces
    scene = _scene(context)
    try:
        return workspaces.name_of(scene) if scene is not None else ""
    except Exception:  # noqa: BLE001
        return ""


def shown(context, fid: str) -> bool:
    """Does the project's workspace show this function? (Full access and All functions show every one.)"""
    from . import workspaces
    scene = _scene(context)
    if scene is None or getattr(scene, "fresing", None) is None:
        return True
    try:
        return workspaces.shows(scene, fid)
    except Exception:  # noqa: BLE001
        return True


def shown_in(fid: str) -> list:
    """The built-in workspaces that show a function (their names)."""
    from ..core import workspaces as W
    f = F.FUNCTIONS.get(fid)
    if f is None:
        return []
    keys = [k for k in W.BUILTIN if k not in F.EVERYTHING and k != "client" and f.shown_in(k)]
    return [W.NAMES[k] for k in keys + ["all"] if k in W.NAMES]


def locked(context) -> bool:
    from . import lock
    try:
        return bool(lock.ON[0]) and lock.scene_locked(context)
    except Exception:  # noqa: BLE001
        return False


def show_me_of(row: A.Row) -> str:
    """What Show me does for a row: "lesson" (its lesson step), "tour" (its Learning-hub stop) or "" (none)."""
    if row.lesson:
        from . import lesson
        name, _, k = row.lesson.partition(":")
        les = lesson.LESSONS.get(name)
        if les is not None and k.isdigit() and 1 <= int(k) <= len(les.steps):
            return "lesson"
    if row.kind == "function" and row.tour:
        from . import tour
        if tour.find(row.tour) is not None:
            return "tour"
    return ""


def go_there(context, fid: str) -> str:
    """Go there: the function's section opens and its button is pointed at (as the favourites bar does). Returns ""
    when it worked, else the sentence the window shows."""
    from . import usage
    f = F.FUNCTIONS.get(fid)
    if f is None:
        return "This function is not in this version of the app."
    if not shown(context, fid):
        where = shown_in(fid)
        ws = workspace_of(context) or "this"
        if locked(context):
            return f"“{f.title}” is not part of the Client view: it shows only what a customer may use."
        return (f"“{f.title}” is not shown in the workspace “{ws}”" + (f" – “{where[0]}” shows it" if where else "")
                + ": switch with Workspace at the top of the left panel.")
    try:
        usage.go(context, fid)
    except Exception as exc:  # noqa: BLE001 - said in the window
        return f"It could not be opened: {exc}"
    return ""


def guide(anchor: str) -> str:
    from . import learning
    if not anchor:
        return "This has no section in the user guide yet."
    return "" if learning.open_guide(anchor) else "The user guide could not be opened."


def show_me(context, row_lesson: str, fid: str) -> str:
    """Show me: the lesson at its step in a new project (the app does it) – else the Learning-hub stop."""
    from . import learning, lesson, ops_learning
    if locked(context):
        return "Not in the Client view: Show me opens another project, and the Client view stays in this one."
    if row_lesson:
        name, _, k = row_lesson.partition(":")
        les = lesson.LESSONS.get(name)
        if les is not None and k.isdigit():
            ops_learning._open_later(les.id, "SHOW", at=int(k) - 1)
            return ""
    return learning.show_in_tour(context, fid) if fid else "Nothing to show for this row."


def first_action(row: A.Row) -> str:
    """What Return does for the picked row: its first button."""
    if row.kind == "function":
        return "GO"
    if row.kind == "lesson":
        return "SHOW"
    return "GUIDE"


def _set_msg(text: str) -> None:
    _STATE["msg"] = text
    from . import ops_setup
    ops_setup.redraw_all()


# ---------------------------------------------------------------------------
# the operators
# ---------------------------------------------------------------------------

def _typed(self, context):
    from . import ops_setup
    _STATE["msg"] = ""
    ops_setup.redraw_all()


class FRESING_OT_search(bpy.types.Operator):
    """Search the app: functions, the user guide and the lessons in one window. Type a few words (turntable, hose,
    logo …); each row has Go there, Show me and Guide where it has them"""

    bl_idname = "fresing.search"
    fr_form = "window"
    bl_label = "Search…"
    bl_options = {"INTERNAL"}

    text: StringProperty(name="Search", default="", options={"TEXTEDIT_UPDATE", "SKIP_SAVE"}, update=_typed,
                         description="Type a few words: the functions, the guide's sections and the lessons that "
                                     "hold them show under it while you type. Return ends the typing; then ↑ ↓ pick a "
                                     "row and Return opens it")

    def invoke(self, context, event):
        words = self.text
        res = form_window.open(self, context, width=WIDTH, height=HEIGHT, title="Search Fresing Render",
                               confirm=None, icon="VIEWZOOM")
        d = form_window.data(IDNAME, context)
        if d is not None and words and d.text != words:          # the Learning hub's words, also into an open window
            d.text = words
        _STATE["msg"] = ""
        return res

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        draw_window(self.layout, context, self.text)


def _button(layout, row: A.Row, how: str, text: str, icon: str, picked: bool, enabled: bool = True):
    sub = layout.row(align=True)
    sub.enabled = enabled
    op = sub.operator(FRESING_OT_search_do.bl_idname, text=text, icon=icon, depress=picked)
    op.how = how
    op.fid = row.fid
    op.anchor = row.guide
    op.lesson = row.lesson
    return op


def draw_window(layout, context, text: str) -> None:
    """The window's body: the field, then the rows."""
    row = layout.row(align=True)
    row.scale_y = 1.4
    row.activate_init = True
    d = form_window.data(IDNAME, context)
    if d is not None:
        row.prop(d, "text", text="", icon="VIEWZOOM", placeholder="Type a few words: turntable, hose, logo …")
    rows = find(text)
    line = layout.row()                                  # always drawn: the rows under it never move
    line.active = False
    if not text.strip():
        line.label(text="Functions, the user guide and the lessons – while you type")
    elif not rows:
        line.label(text=f"Nothing found for “{text.strip()}”", icon="INFO")
    elif all(r.typo for r in rows):
        close = sorted({w for r in rows for w in r.close})[:4]
        line.label(text=f"Nothing exact – close to: {', '.join(close)}", icon="INFO")
    elif all(r.partial for r in rows):
        line.label(text="Nothing holds every word – these hold the most", icon="INFO")
    else:
        line.label(text=plural(len(rows), "result") + " – Return, then ↑ ↓ and Return to open one")
    msg = layout.row()                                   # the last button's answer (kept as one row)
    msg.alert = bool(_STATE["msg"])
    msg.label(text=_STATE["msg"] or " ", icon="ERROR" if _STATE["msg"] else "BLANK1")
    if not text.strip():
        ui.hint(layout, context, "Go there opens the function in the side panel and points at its button. Show me "
                                 "lets the app do it in a lesson. Guide opens the user guide at its section.")
        return
    pick = min(_STATE["pick"], max(0, len(rows) - 1))
    client = locked(context)
    n = 0
    for title, grp in A.groups(rows):
        ui.gap(layout)
        layout.label(text=title)
        for r in grp:
            picked = n == pick
            n += 1
            box = layout.box()
            col = box.column(align=True)
            ui.wrap(col, context, r.title, icon="TRIA_RIGHT" if picked else ICONS[r.kind], inset=12)   # never cut off
            sub = col.row()
            sub.active = False
            sub.label(text=r.where)
            buttons = box.row(align=True)
            first = first_action(r)
            if r.kind == "function":
                ok = shown(context, r.fid)
                _button(buttons, r, "GO", "Go there", "RIGHTARROW", picked and first == "GO" and ok, enabled=ok)
            if show_me_of(r):
                _button(buttons, r, "SHOW", "Show me", "PLAY", picked and first == "SHOW", enabled=not client)
            if r.guide:
                _button(buttons, r, "GUIDE", "Guide", "HELP", picked and first == "GUIDE")


class FRESING_OT_search_do(bpy.types.Operator):
    """A search row's button"""

    bl_idname = "fresing.search_do"
    bl_label = "Search result"
    bl_options = {"INTERNAL"}

    how: EnumProperty(items=[("GO", "Go there", ""), ("SHOW", "Show me", ""), ("GUIDE", "Guide", "")],
                      options={"SKIP_SAVE"})
    fid: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    anchor: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    lesson: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        if props is None:
            return cls.__doc__
        f = F.FUNCTIONS.get(props.fid)
        if props.how == "GO":
            if f is None:
                return "Opens the function in the side panel"
            if f.panel in F.MENUS:
                return f"Does what its line does: {F.MENUS[f.panel]}"
            if not shown(context, props.fid):
                where = shown_in(props.fid)
                return ("Not in this project's workspace" + (f": “{where[0]}” shows it" if where else "")
                        + ". Switch with Workspace at the top of the left panel")
            return (f"Opens {A.place_of(f).split(': ', 1)[-1]} in the side panel and points at its button for a few "
                    "seconds")
        if props.how == "SHOW":
            if locked(context):
                return ("Not in the Client view: Show me opens another project (a lesson or the Learning hub), and "
                        "the Client view stays in the customer's project")
            if props.lesson:
                from . import lesson
                name, _, k = props.lesson.partition(":")
                les = lesson.LESSONS.get(name)
                title = les.title if les is not None else name
                return (f"Opens the lesson “{title}” at step {k} in a new project with the sample model: the app does "
                        "the step while you watch. Your open project is not changed (save it first)")
            return ("Opens the Learning hub at the stop that shows this function and points at its button (the "
                    "Learning hub is a project of its own: save yours first)")
        return "Opens the user guide in your web browser at this section"

    def invoke(self, context, event):
        if self.how == "SHOW" and bpy.data.is_dirty and not locked(context):
            from . import tour
            if not (not self.lesson and tour.is_tour(context.scene)):
                return context.window_manager.invoke_confirm(
                    self, event, title="Open it in another project?", confirm_text="Show me",
                    message="This project has changes that are not saved: they are lost. Save it first to keep them.")
        return self.execute(context)

    def execute(self, context):
        if self.how == "GO":
            why = go_there(context, self.fid)
        elif self.how == "SHOW":
            why = show_me(context, self.lesson, self.fid)
        else:
            why = guide(self.anchor)
        _set_msg(why)
        if why:
            self.report({"INFO"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_search_key(bpy.types.Operator):
    """↑ ↓ pick a row of the search window, Return opens it"""

    bl_idname = "fresing.search_key"
    bl_label = "Search window key"
    bl_options = {"INTERNAL"}

    key: EnumProperty(items=[("UP", "Up", ""), ("DOWN", "Down", ""), ("GO", "Open", "")], options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return form_window.key_of(getattr(context, "window", None)) == IDNAME     # elsewhere the key is Blender's

    def invoke(self, context, event):
        return self.execute(context)

    def execute(self, context):
        rows = _STATE["rows"]
        if self.key in ("UP", "DOWN"):
            if rows:
                step = -1 if self.key == "UP" else 1
                _STATE["pick"] = max(0, min(len(rows) - 1, _STATE["pick"] + step))
            _set_msg(_STATE["msg"])
            return {"FINISHED"}
        if not rows:
            return {"CANCELLED"}
        r = rows[min(_STATE["pick"], len(rows) - 1)]
        how = first_action(r)
        if how == "GO" and not shown(context, r.fid):
            how = "GUIDE"
        win, area, region = _main(context)
        override = {"window": win, "screen": win.screen, "area": area, "region": region} if win is not None else {}
        with context.temp_override(**override):
            return bpy.ops.fresing.search_do("INVOKE_DEFAULT", how=how, fid=r.fid, anchor=r.guide, lesson=r.lesson)


def _main(context):
    from . import ops_setup
    return ops_setup.main_view(context)


# ---------------------------------------------------------------------------
# the Learning hub's field
# ---------------------------------------------------------------------------

def _hub_typed(self, context):
    words = (self.fresing_search_hub or "").strip()
    if not words:
        return

    def later():
        wm = bpy.context.window_manager
        wm.fresing_search_hub = ""
        open_with(words)
        return None
    bpy.app.timers.register(later, first_interval=0.01)


def open_with(words: str = "") -> set:
    """Open the search window (from a timer, a test, the hub's field) with these words typed."""
    win, area, region = _main(bpy.context)
    if win is None:
        return {"CANCELLED"}
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        return bpy.ops.fresing.search("INVOKE_DEFAULT", text=words)


def draw_hub_field(layout, context) -> None:
    """The Learning hub's search field (Return opens the search window with the words)."""
    wm = context.window_manager
    if hasattr(wm, "fresing_search_hub"):
        layout.prop(wm, "fresing_search_hub", text="", icon="VIEWZOOM", placeholder="Search the app…")


# ---------------------------------------------------------------------------
# keys, register
# ---------------------------------------------------------------------------

# The window's page is a 3D view's toolbar region, where Blender's "Frames" keymap takes the arrows (key frames) and Esc
# first (form_window.py): our keys sit in that keymap, at its head; their poll is False outside the search window.
KEYS = (("UP_ARROW", "UP"), ("DOWN_ARROW", "DOWN"), ("RET", "GO"), ("NUMPAD_ENTER", "GO"))
_KEYMAPS: list = []


def add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    remove_keys()
    km = kc.keymaps.new(name="Frames", space_type="EMPTY")
    for key, what in KEYS:
        kmi = km.keymap_items.new(FRESING_OT_search_key.bl_idname, key, "PRESS", head=True)
        kmi.properties.key = what
        _KEYMAPS.append((km, kmi))


def remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


CLASSES = (FRESING_OT_search, FRESING_OT_search_do, FRESING_OT_search_key)


def register() -> None:
    """(The classes are registered with the app's others: ``CLASSES``.)"""
    bpy.types.WindowManager.fresing_search_hub = StringProperty(
        name="Search the app", default="", options={"SKIP_SAVE"}, update=_hub_typed,
        description="Type a few words and press Return: the search window opens with the functions, the guide's "
                    "sections and the lessons that hold them (also Fresing > Search…)")
    add_keys()


def unregister() -> None:
    remove_keys()
    try:
        del bpy.types.WindowManager.fresing_search_hub
    except AttributeError:
        pass
    _IDX["idx"] = None
