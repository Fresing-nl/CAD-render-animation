"""The table window "Sling colours and sizes…" (task 0657c; designed in ``tasks/0657_prep/DESIGN.md`` §2.2, §2.6).

A company (or a user) makes its sling table here: per kind – round sling, web sling – the rows (WLL, colour, width,
thickness, eye, stripes, a Default tick); for chains and wire ropes (task 0657e) the size, a chain's grade, the WLL of one
leg and what is marked on a sling of 2 and of 3 or 4 legs, the tag's colour; the lengths it keeps, Save to Company / Department / Mine. The table is a
Lifting equipment library item of kind ``sling_standard`` (``core/sling_standard.py``, task 0657a); the window writes
**only that file** – it never changes a project (a sling picked in the Lifting gear window keeps the look it was
stamped with; a newer table is taken there with its own button, task 0657b).

* **One draft** (``core/sling_draft.py``) lives while the window is open (``_S``); the window's values are the
  operator's properties, each one ``get`` / ``set`` onto the draft, so nothing is copied back and forth. ``invoke``
  starts the draft: the table in use (a table of the company is opened to be changed), or – when that is the built-in
  EN 1492 code – a new table started from it.
* **Buttons** (their own operators, they change the draft only): pick a row, Add row, Remove row, Fill with usual sizes, Open a table, New
  table (from EN 1492), Save, Use this table.
* **It asks before anything is lost** (task 0833c; ``_S["ask"]``, answered with ``fresing.sling_table_answer``): Save over
  something else in the folder (Replace / Save under another name / Cancel), Open and Start from EN 1492 with changes no
  file has (Go on without saving / Cancel). Closing the window and Edit… again keep such changes.
* **Drawing writes nothing**: which folders can be written to is tried when the window opens and at a button
  (``look_at_folders``), never in a draw.
* **Settings > General > Sling colours and sizes**: which table is in use (``sling_table`` – Automatic = the first
  Company table, then Department, then Mine, else EN 1492; or one table; or EN 1492 itself) and Edit…
* A refused row is marked in the list and its reason stands under it; **Save** is refused with every reason in words;
  a folder that cannot be written to (Company on a read-only share) is said so, not tried silently.

Client view: not on ``lock.ALLOWED`` – the buttons are refused there, as the library's other editors.
"""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, StringProperty

from ..core import sling_draft as SD
from ..core import sling_standard as SS
from ..core.settings_pages import Section

KEY = "sling_table"           # the setting, declared in sling_tables.py (task 0657b)
_S: dict = {"draft": None, "message": "", "folder": "", "folders": [], "tables": None, "src": None,
            "ask": None, "bad": False, "can": {}}


# ---------------------------------------------------------------------------------------------------------------------
# the tables of the library

def tables(force: bool = False) -> list:
    from . import sling_tables
    return sling_tables.tables(force)


def chosen() -> str:
    from . import sling_tables
    return sling_tables.chosen()


def in_use() -> SS.Standard:
    from . import sling_tables
    return sling_tables.in_use()


def table_by_id(sid: str) -> SS.Standard | None:
    if sid == SS.BUILTIN_ID:
        return SS.the_builtin()
    return SS.find(tables(), sid)


def key_of(std: SS.Standard) -> str:
    """The setting's / a menu line's text for a table (its id, with the name when two tables share it)."""
    return SS.key_of(std, tables())


def label_of(std: SS.Standard) -> str:
    if std.builtin:
        return SS.BUILTIN_NAME
    badge = {"company": "Company", "department": "Department", "mine": "Mine"}.get(std.level, "")
    return f"{std.name} v{std.version}" + (f" ({badge})" if badge else "")


def in_use_label() -> str:
    c = chosen()
    if not c:
        return "Automatic"
    std = table_by_id(c)
    return label_of(std) if std is not None else "A table that is not here now"


# ---------------------------------------------------------------------------------------------------------------------
# the draft

def draft() -> SD.Draft:
    if _S["draft"] is None:
        start(None)
    return _S["draft"]


def start(table_id: str | None) -> SD.Draft:
    """The draft for a window: the table asked for, else the one in use – a table of the library is opened to be
    changed, the built-in EN 1492 code gives a new table started from it."""
    std = table_by_id(table_id) if table_id else in_use()
    if std is None or std.builtin:
        return new_table()
    _S.update(draft=SD.from_standard(std), message="", bad=False, ask=None, folder=_folder_of(std))
    return _S["draft"]


def _folder_of(std: SS.Standard) -> str:
    """The Lifting equipment folder a table lies in ('' when it is none of them, or cannot be written to): Save goes back
    to where the table came from."""
    import os
    up = os.path.dirname(os.path.dirname(std.path)) if std.path else ""
    return next((f[0] for f in save_folders() if f[2] and up and SD.L.same_path(f[0], up)), "")


def new_table() -> SD.Draft:
    """A new table from the EN 1492 code, under a name nothing has yet ("My slings", "My slings 2" …)."""
    _S.update(draft=SD.new_draft(SD.free_name("My slings", taken_names()), SS.the_builtin()), message="", bad=False,
              ask=None)
    return _S["draft"]


def taken_names() -> set:
    """Every name in use in the Lifting equipment folders."""
    out = {t.name for t in tables()}
    for f in save_folders():
        out |= SD.names_in(f[0])
    return out


def look_at_folders() -> None:
    """Try which folders can be written to (a small file made and taken away again): when the window opens and at a
    button – never while it is drawn."""
    _S["can"] = {}
    for loc in _locs():
        if loc.reach and loc.path not in _S["can"]:
            _S["can"][loc.path] = SD.L.writable(loc.path)


def _locs() -> list:
    from . import locations
    try:
        return list(locations.folders("lifting"))
    except Exception:  # noqa: BLE001
        return []


def save_folders() -> list:
    """[(path, "Mine: path", writable)] of the Lifting equipment folders the table can go into: the ones that can be
    written to first (Mine first), then the others marked read-only – picking one of those says so when saved. What
    ``look_at_folders`` found; a folder it did not see yet counts as writable (Save tries it for real)."""
    out, seen = [], []
    for loc in sorted(_locs(), key=lambda x: 0 if x.level == "mine" else 1):
        if not loc.reach or any(SD.L.same_path(loc.path, s) for s in seen):
            continue
        seen.append(loc.path)
        ok = _S["can"].get(loc.path, True)
        out.append((loc.path, f"{loc.badge}: {loc.path}" + ("" if ok else " (read-only)"), ok))
    out.sort(key=lambda o: 0 if o[2] else 1)
    return out


def folder() -> str:
    """The folder the next Save goes into: the one picked, else the first that can be written to."""
    fl = save_folders()
    _S["folders"] = fl
    if _S["folder"] and any(f[0] == _S["folder"] for f in fl):
        return _S["folder"]
    return fl[0][0] if fl else ""


# ---------------------------------------------------------------------------------------------------------------------
# the window's values: get / set onto the draft (defined above the class, as Blender reads them while the file loads)

def _g_name(_s):
    return draft().std.name


def _s_name(_s, v):
    draft().std.name = str(v)


KIND_ITEMS = [("round_sling", "Round slings", "Round slings (EN 1492-2): the sizes your company keeps"),
              ("web_sling", "Web slings", "Web slings (EN 1492-1, flat woven): the sizes your company keeps"),
              ("chain", "Chains", "Chain slings: the sizes and grades your company keeps. Without a row here the Lifting "
               "gear window lists the built-in EN 818-4 sizes"),
              ("wire_rope", "Wire ropes", "Wire rope slings: the sizes your company keeps. Without a row here the Lifting "
               "gear window lists the built-in planning sizes")]


def _g_kind(_s):
    return SD.KINDS.index(draft().kind)


def _s_kind(_s, v):
    draft().select(kind=SD.KINDS[int(v)])


def _field(name: str):
    def get(_s):
        return draft().field(name)

    def set_(_s, v):
        draft().set_field(name, v)
    return get, set_


_g_wll, _s_wll = _field("wll")
_g_colour, _s_colour = _field("colour")
_g_width, _s_width = _field("width")
_g_thickness, _s_thickness = _field("thickness")
_g_eye, _s_eye = _field("eye")
_g_stripes, _s_stripes = _field("stripes")
_g_label, _s_label = _field("label")
_g_default, _s_default = _field("default")
_g_diameter, _s_diameter = _field("diameter")
_g_wll2, _s_wll2 = _field("wll2")
_g_wll4, _s_wll4 = _field("wll4")
GRADE_ITEMS = [("8", "Grade 8", "Grade 8 chain (EN 818-2 / -4)"),
               ("10", "Grade 10", "Grade 10 chain: about a quarter more WLL than grade 8 at the same size")]


def _g_grade(_s):
    return 1 if draft().field("grade") == 10 else 0


def _s_grade(_s, v):
    draft().set_field("grade", 10 if int(v) else 8)


def _g_swatch(_s):
    c = SS.screen(draft().field("colour"))
    return tuple(c) if c else (0.5, 0.5, 0.5)


def _s_swatch(_s, v):
    draft().set_field("colour", "#%02X%02X%02X" % tuple(max(0, min(255, round(float(x) * 255))) for x in v[:3]))


def _g_lengths(_s):
    return draft().lengths_text()


def _s_lengths(_s, v):
    draft().set_lengths_text(v)


_FOLDER_KEEP: list = []


def _folder_items(_s, _ctx):
    fl = save_folders()
    _S["folders"] = fl
    _FOLDER_KEEP[:] = [(f[0], f[1], "Save the table into this Lifting equipment folder") for f in fl] \
        or [("", "No folder to save into", "Add a Lifting equipment folder in Fresing Settings > Locations")]
    return _FOLDER_KEEP


def _g_folder(_s):
    cur = folder()
    keys = [i[0] for i in _FOLDER_KEEP] if _FOLDER_KEEP else []
    if not keys:
        _folder_items(None, None)
        keys = [i[0] for i in _FOLDER_KEEP]
    return keys.index(cur) if cur in keys else 0


def _s_folder(_s, v):
    keys = [i[0] for i in _FOLDER_KEEP]
    if 0 <= int(v) < len(keys):
        _S["folder"] = keys[int(v)]


def _main_view(context) -> dict | None:
    """The main window's 3D view as a context override, when the button was pressed in a page window (the Lifting gear
    window, Fresing Settings): a window is made from a piece of the view it is opened from, and theirs are small
    (task 0657d: from the gear window it came out 180 px high). None: open it from where we are."""
    from . import ops_setup
    if context.window is None or not ops_setup.is_page_window(context.window):
        return None
    for win in context.window_manager.windows:
        if ops_setup.is_page_window(win) or ops_setup.tab_of(win) or win.screen.get(ops_setup.OUTPUT_MARK):
            continue
        views = [a for a in win.screen.areas if a.type == "VIEW_3D"]
        if views:
            area = max(views, key=lambda a: a.width * a.height)
            region = next(r for r in area.regions if r.type == "WINDOW")
            return {"window": win, "screen": win.screen, "area": area, "region": region}
    return None


class FRESING_OT_sling_tables(bpy.types.Operator):
    """Make your own sling colours and sizes: the WLL, colour, width and thickness of each round and web sling your company keeps, its chains and wire ropes, and the lengths. It is saved as a file in your Lifting equipment folder; a Fresing Settings choice says which table the Lifting gear window uses"""
    bl_idname = "fresing.sling_tables"
    bl_label = "Sling colours and sizes…"
    bl_options = {"INTERNAL"}
    fr_form = "window"

    start: StringProperty(
        name="Table", default="", options={"HIDDEN", "SKIP_SAVE"},
        description="The id of the table to open (empty: the table in use)")
    name: StringProperty(
        name="Name", get=_g_name, set=_s_name, maxlen=100,
        description="The table's name, as your company calls it (it names the file and is shown in the Lifting gear "
                    "window: 'From: <name> v3'). Change it to save a separate table: the old one stays as it is")
    kind: EnumProperty(
        name="Kind", items=KIND_ITEMS, get=_g_kind, set=_s_kind,
        description="Which sling the list below holds: round slings, web slings, chains or wire ropes")
    row_wll: FloatProperty(
        name="WLL", get=_g_wll, set=_s_wll, min=0.0, soft_max=100.0, precision=2,
        description="The working load limit of the picked row, in tonnes for a straight lift: a chain's or a wire rope's "
                    "for one leg. Two rows of round or web slings cannot have the same WLL")
    row_colour: StringProperty(
        name="Colour", get=_g_colour, set=_s_colour, maxlen=20,
        description="The row's colour: an EN 1492 name (violet, green, yellow, grey, red, brown, blue, orange) or a "
                    "#RRGGBB code. A colour that is not EN's colour for that WLL gets a warning, so check that "
                    "everyone on site knows your code. A chain's or a wire rope's is the colour of the sling's tag; "
                    "leave it empty for a plain metal one")
    row_swatch: FloatVectorProperty(
        name="Colour", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0, get=_g_swatch, set=_s_swatch,
        description="Pick the row's colour on the colour wheel (it is written as a #RRGGBB code)")
    row_width: FloatProperty(
        name="Width", get=_g_width, set=_s_width, min=0.0, soft_max=500.0, precision=1,
        description="The sling's width in mm: a round sling's one strand flattened, a web sling's band (5 to 1000)")
    row_thickness: FloatProperty(
        name="Thickness", get=_g_thickness, set=_s_thickness, min=0.0, soft_max=100.0, precision=1,
        description="The sling's thickness in mm when it carries a load (1 to 100)")
    row_eye: FloatProperty(
        name="Eye", get=_g_eye, set=_s_eye, min=0.0, soft_max=1000.0, precision=0,
        description="A web sling's sewn eye in mm; 0 = the app's rule for that size")
    row_stripes: IntProperty(
        name="Stripes", get=_g_stripes, set=_s_stripes, min=-1, soft_max=20,
        description="A web sling's tracer stripes along its length: -1 = one per tonne of WLL (the app's rule), "
                    "0 = none")
    row_diameter: FloatProperty(
        name="Diameter", get=_g_diameter, set=_s_diameter, min=0.0, soft_max=100.0, precision=1,
        description="The size in mm: the steel of a chain's link (4 to 60), or the wire rope (4 to 200). The leg is "
                    "drawn in this size")
    row_grade: EnumProperty(
        name="Grade", items=GRADE_ITEMS, get=_g_grade, set=_s_grade,
        description="The chain's grade, as stamped on its links and its tag. The same size in the other grade is a row of its own")
    row_wll2: FloatProperty(
        name="WLL, 2 legs", get=_g_wll2, set=_s_wll2, min=0.0, soft_max=200.0, precision=2,
        description="What your tag says for a sling of 2 legs up to 45°, in tonnes. The app never rates such a sling "
                    "higher; 0 = not said (the app counts 1.4 × one leg)")
    row_wll4: FloatProperty(
        name="WLL, 3–4 legs", get=_g_wll4, set=_s_wll4, min=0.0, soft_max=300.0, precision=2,
        description="What your tag says for a sling of 3 or 4 legs up to 45°, in tonnes. The app never rates such a "
                    "sling higher; 0 = not said (the app counts 2.1 × one leg at most)")
    row_label: StringProperty(
        name="Label", get=_g_label, set=_s_label, maxlen=40,
        description="An optional name for the row, shown in the Size list of the Lifting gear window instead of the "
                    "colour ('3.2 t blue')")
    row_default: BoolProperty(
        name="Default", get=_g_default, set=_s_default,
        description="Make this the size a new sling of this kind gets when it is dropped in the Lifting gear window. "
                    "Without a Default row the 2 t row (or the nearest) is used")
    lengths: StringProperty(
        name="Lengths", get=_g_lengths, set=_s_lengths, maxlen=400,
        description="The lengths in metres your company keeps for this kind, like 1, 1.5, 2, 3, 4, 6. A sling can "
                    "still be given another length in the Lifting gear window; it is then marked 'not in your list'")
    save_to: EnumProperty(
        name="Save to", items=_folder_items, get=_g_folder, set=_s_folder,
        description="Which Lifting equipment folder the table is saved into: Company (shared, if you may write "
                    "there), Department or Mine. Folders you cannot write to are marked read-only")

    @classmethod
    def poll(cls, context):
        return True

    def invoke(self, context, event):
        from . import form_window
        enter(self.start)
        size = {"width": 820, "height": 860, "title": "Sling colours and sizes", "confirm": None}
        main = _main_view(context)          # pressed in the gear window or Settings: not cut from their small areas
        if main is None:
            return form_window.open(self, context, **size)
        with context.temp_override(**main):
            return form_window.open(self, context, **size)

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        from . import ui_sling_tables
        ui_sling_tables.draw(self, context)


def _form_changed(context) -> None:
    for win in context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def say(message: str = "", bad: bool = False, ask: dict | None = None) -> None:
    """The window's one line under Save: an answer, or a question (``ask``) with its buttons."""
    _S.update(message=message, bad=bad, ask=ask)


def _ask_leave(d: SD.Draft, what: str, table_id: str = "") -> None:
    say(f"'{d.std.name}' has changes that are not saved. Go on without saving them?", True,
        {"kind": "leave", "what": what, "table_id": table_id})


def _open(what: str, table_id: str) -> None:
    if what == "new":
        new_table()
    elif table_by_id(table_id) is None:
        say("That table is not here now: look again in Fresing Settings > Locations.", True)
    else:
        start(table_id)


def enter(table_id: str = "") -> None:
    """The window opens (or comes to the front): on the table asked for – unless changes no file has are still there."""
    look_at_folders()
    d, std = _S["draft"], table_by_id(table_id) if table_id else None
    if d is None or not d.dirty:
        start(table_id or None)
    elif std is not None and std.id != d.std.id:
        _ask_leave(d, "open", table_id)
    else:                                       # closed with changes no file has: they are still here
        say("Your changes from before are still here – not saved yet.")


def _save(over=None, beside: bool = False) -> None:
    """Save the draft, or put the question of what is in its place into the window."""
    from . import lifting, project_lock
    d, by = draft(), project_lock.me()["user"]
    look_at_folders()
    try:
        path = d.save_beside(folder(), taken_names(), by) if beside else d.save(folder(), over, by)
    except SD.Conflict as exc:
        say(str(exc), True, {"kind": "save", "conflict": exc})
        return
    except SD.DraftError as exc:
        say(str(exc), True)
        return
    lifting.library(force=True)
    tables(force=True)
    say(f"Saved {d.std.name} v{d.std.version}: {path}")


class _Button:
    """What the window's small buttons share (a mixin: a registered operator is never subclassed)."""
    bl_options = {"INTERNAL"}

    def _done(self, context, message: str = "", bad: bool = False):
        say(message, bad)
        return self._shown(context)

    def _shown(self, context):
        _form_changed(context)
        return {"FINISHED"}


class FRESING_OT_sling_table_pick(_Button, bpy.types.Operator):
    """Pick this row to change it: its WLL, colour, size and eye are edited under the list"""
    bl_idname = "fresing.sling_table_pick"
    bl_label = "Pick row"
    index: IntProperty(default=0, options={"HIDDEN"}, description="The row's place in the list")

    def execute(self, context):
        draft().select(index=self.index)
        return self._done(context)


class FRESING_OT_sling_table_add(_Button, bpy.types.Operator):
    """Add a row after the picked one: the next free tonne, EN's colour for it and the picked row's size – then change what is different"""
    bl_idname = "fresing.sling_table_add"
    bl_label = "Add row"

    def execute(self, context):
        try:
            draft().add_row()
        except SD.DraftError as exc:
            return self._done(context, str(exc), True)
        return self._done(context)


class FRESING_OT_sling_table_remove(_Button, bpy.types.Operator):
    """Remove the picked row from the table (the file only changes when you press Save)"""
    bl_idname = "fresing.sling_table_remove"
    bl_label = "Remove row"

    def execute(self, context):
        try:
            draft().remove_row()
        except SD.DraftError as exc:
            return self._done(context, str(exc), True)
        return self._done(context)


class FRESING_OT_sling_table_fill(_Button, bpy.types.Operator):
    """Fill the empty list with the built-in sizes: EN 818-4's grade 8 chains, planning sizes of wire rope, or EN 1492's slings. Then remove what your company does not keep and check each WLL against your maker's certificates"""
    bl_idname = "fresing.sling_table_fill"
    bl_label = "Fill with usual sizes"

    def execute(self, context):
        try:
            draft().fill()
        except SD.DraftError as exc:
            return self._done(context, str(exc), True)
        return self._done(context, "Filled with the built-in sizes: check each WLL against your maker's certificates.")


class FRESING_OT_sling_table_open(_Button, bpy.types.Operator):
    """Open this table in the window to change it. Nothing is saved until you press Save; a table of the company is saved as a new version"""
    bl_idname = "fresing.sling_table_open"
    bl_label = "Open table"
    table_id: StringProperty(default="", options={"HIDDEN"}, description="The id of the table to open")

    def execute(self, context):
        look_at_folders()
        d = draft()
        if d.dirty and table_by_id(self.table_id) is not None:
            _ask_leave(d, "open", self.table_id)
        else:
            _open("open", self.table_id)
        return self._shown(context)


class FRESING_OT_sling_table_new(_Button, bpy.types.Operator):
    """Start a new table from the EN 1492 colour code: the same colours and sizes, under a name of your own. Change what your company does differently, then Save"""
    bl_idname = "fresing.sling_table_new"
    bl_label = "Start from EN 1492"

    def execute(self, context):
        look_at_folders()
        d = draft()
        if d.dirty:
            _ask_leave(d, "new")
        else:
            _open("new", "")
        return self._shown(context)


class FRESING_OT_sling_table_save(_Button, bpy.types.Operator):
    """Save the table as a file in the folder picked under Save to, with its version raised by one. Slings already in a project keep the colours they were given until you take the newer table there"""
    bl_idname = "fresing.sling_table_save"
    bl_label = "Save"

    def execute(self, context):
        _save()
        return self._shown(context)


ANSWERS = [
    ("CANCEL", "Cancel", "Change nothing: your table stays in the window as it is"),
    ("REPLACE", "Replace", "Write your table over what is in the folder now. What was there is gone"),
    ("RENAME", "Save under another name", "Save your table beside it, as a table of its own with a number after its "
     "name. What is in the folder stays as it is"),
    ("LEAVE", "Go on without saving", "Leave the changes made in the window: they are gone"),
]
QUESTIONS = {"save": ("REPLACE", "RENAME", "CANCEL"), "leave": ("LEAVE", "CANCEL")}     # the buttons of each question


class FRESING_OT_sling_table_answer(_Button, bpy.types.Operator):
    """Answers the question under Save to"""
    bl_idname = "fresing.sling_table_answer"
    bl_label = "Answer"
    answer: EnumProperty(
        name="Answer", options={"HIDDEN"}, description="What to do",
        items=ANSWERS)

    @classmethod
    def description(cls, context, properties):
        return next(t for k, _n, t in ANSWERS if k == properties.answer)

    def execute(self, context):
        ask = _S["ask"] or {}
        kind = ask.get("kind", "")
        if kind == "save" and self.answer == "REPLACE":
            _save(over=ask["conflict"])
        elif kind == "save" and self.answer == "RENAME":
            _save(beside=True)
        elif kind == "leave" and self.answer == "LEAVE":
            _open(ask["what"], ask["table_id"])
        else:
            say()
        return self._shown(context)


class FRESING_OT_sling_table_use(_Button, bpy.types.Operator):
    """Use this table for the colours and sizes of new slings in the Lifting gear window. Slings already in a project keep their look"""
    bl_idname = "fresing.sling_table_use"
    bl_label = "Use this table"
    table_id: StringProperty(default="", options={"HIDDEN"},
                             description="The id of the table; empty = Automatic")

    def execute(self, context):
        from . import prefs
        p = prefs.get()
        if p is None:
            return self._done(context, "The settings are not ready.", True)
        setattr(p, KEY, self.table_id)
        return self._done(context)


class FRESING_MT_sling_in_use(bpy.types.Menu):
    bl_label = "Sling colours and sizes in use"
    bl_description = "Which sling table the Lifting gear window uses"

    def draw(self, context):
        lay = self.layout
        now = chosen()
        for tid, text in [("", "Automatic (Company, then Department, then Mine, else EN 1492)")] + \
                [(key_of(t), label_of(t)) for t in tables()] + [(SS.BUILTIN_ID, SS.BUILTIN_NAME)]:
            op = lay.operator("fresing.sling_table_use", text=text,
                              icon="CHECKBOX_HLT" if tid == now else "CHECKBOX_DEHLT")
            op.table_id = tid


class FRESING_MT_sling_open(bpy.types.Menu):
    bl_label = "Open a table"
    bl_description = "Open one of your sling tables in the window to change it"

    def draw(self, context):
        lay = self.layout
        ts = tables()
        if not ts:
            lay.label(text="No table of yours yet: Start from EN 1492.")
        for t in ts:
            lay.operator("fresing.sling_table_open", text=label_of(t)).table_id = key_of(t)


CLASSES = (FRESING_OT_sling_tables, FRESING_OT_sling_table_pick, FRESING_OT_sling_table_add,
           FRESING_OT_sling_table_remove, FRESING_OT_sling_table_fill, FRESING_OT_sling_table_open, FRESING_OT_sling_table_new,
           FRESING_OT_sling_table_save, FRESING_OT_sling_table_answer, FRESING_OT_sling_table_use,
           FRESING_MT_sling_in_use, FRESING_MT_sling_open)


# ---------------------------------------------------------------------------------------------------------------------
# Fresing Settings > General > Sling colours and sizes (task 0585f: a section in its own module)

# the setting ``sling_table`` itself is declared by sling_tables.py (task 0657b)


def draw_settings(layout, context, p) -> None:
    col = layout.column()
    col.label(text="Sling colours and sizes", icon="OUTLINER_OB_ARMATURE")
    row = col.row(align=True)
    row.menu("FRESING_MT_sling_in_use", text=in_use_label())
    row.operator("fresing.sling_tables", text="Edit…")


SETTINGS_SECTIONS = (Section("general", "sling_tables", 80, draw_settings),)
