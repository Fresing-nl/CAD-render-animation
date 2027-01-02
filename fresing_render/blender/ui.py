"""Side panel in the 3D viewport: 1 Import, 2 Structure, 3 Looks, (4 Motion,) 5 Scene & Render.

Layout rules for every section (read top to bottom, no jumping back up):
* what you choose before an action sits above its button; the main button of a section is big;
* each list shows names only, the details of the selected item are in the box right under it;
* one-time and rarely used settings are in a closed "More" fold at the end;
* the panel header shows an icon and the state of the section, also when it is folded – every sub-panel too
  (``draw_header_preset`` + ``header_status``).
* **Separation (task 0062):** a panel is a row of steps (how-to · choices · main button · list · details · more) with
  a ``gap()`` between two steps; buttons of different steps never touch. The numbered how-to is ``steps(..., key=,
  used=)``: a fold "How it works" that closes once the project has the thing. A hint is grey (``hint()``, or
  ``wrap(icon="INFO")``); red (``alert=True``) only for a problem. ONE blue button per section (``primary()``): the
  one thing the section is for; a sub-panel's main button is ``big()`` – big, grey. When the thing a sub-panel needs
  is not there, its body is one ``missing()`` line with the button that gets it. Nothing is cut off with "…" at the
  default width. A text that names a place in the side panel asks ``where()``.
* The headers themselves (title row, fold arrow, open or folded) are drawn by ``panels.py`` for every panel class:
  a panel file only says ``draw_header`` (its icon), ``draw_header_preset`` (its state) and ``draw`` (its body).
* One word per action: Remove (out of the project) · Clear (a list, a cache, a result) · Delete (a file in the
  library) · Show in folder · Add (a new thing) · Use as (the clicked part) · Back to … (says where to) · Find ·
  Set-up (the noun), Set up (the verb).
"""

from __future__ import annotations

import contextlib
import json
import os
import textwrap

import bpy

from . import units_fields as UF
from ..core import fasteners, materials_lib, presets, studio
from ..core.words import plural, triangles as triangles_text, verb
from ..core import surroundings as env
from . import build, cameras, logic, materials, panel_cache

CATEGORY = "Fresing"
from ..core.repo import DOCS_URL  # noqa: E402  (task 0384)
PHOTOS_URL = f"{DOCS_URL}/SURROUNDINGS.md#getting-360-photos"
BIG = 1.5            # height of the main button of a section
MEDIUM = 1.25


class _Panel:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY


def _has_model(context) -> bool:
    return context.scene.fresing.model_count > 0


# ---------------------------------------------------------------------------
# helpers shared by all sections
# ---------------------------------------------------------------------------


_POPOVER = {"units": 0}      # > 0 while a panel's body is drawn in a popover of that width (Make, task 0062)


@contextlib.contextmanager
def popover_width(units: int):
    """While a side-panel body is drawn in a popover: texts wrap at the popover's width (not the side panel's)
    and the body's main button (``big()``) is blue – in a popover it is the one thing to press."""
    old = _POPOVER["units"]
    _POPOVER["units"] = units
    try:
        yield
    finally:
        _POPOVER["units"] = old


def _chars_per_line(context, inset: int = 0) -> int:
    if _POPOVER["units"]:
        return max(18, int((_POPOVER["units"] * 20 - 34 - inset) / 6.6))
    region = getattr(context, "region", None)
    width = getattr(region, "width", 0) or 300
    try:
        scale = context.preferences.system.ui_scale or 1.0
    except AttributeError:
        scale = 1.0
    return max(18, int((width / scale - 34 - inset) / 6.6))


def wrap(layout, context, text: str, icon: str = "NONE", inset: int = 0, alert: bool = False):
    """A message on as many lines as it needs (Blender cuts long labels off with '...'). A plain hint
    (``icon="INFO"``, no alert) is drawn grey, so the real warnings stand out."""
    col = layout.column(align=True)
    col.alert = alert
    if icon == "INFO" and not alert:
        col.active = False
    lines = textwrap.wrap(text, _chars_per_line(context, inset + (22 if icon != "NONE" else 0))) or [""]
    for i, line in enumerate(lines):
        col.label(text=line, icon=icon if i == 0 else ("BLANK1" if icon != "NONE" else "NONE"))
    return col


def hint(layout, context, text: str, inset: int = 0):
    """A grey hint without an icon, on as many lines as it needs."""
    col = wrap(layout, context, text, inset=inset)
    col.active = False
    return col


def gap(layout, line: bool = False, size: float = 1.0) -> None:
    """The space between two steps of a panel (the separation rule at the top of this file); ``line``: with a
    thin line, between two parts that have nothing to do with each other."""
    if line:
        layout.separator(factor=0.5 * size)
        layout.separator(type="LINE")
        layout.separator(factor=0.5 * size)
    else:
        layout.separator(factor=size)


def _keep_howto() -> bool:
    try:
        from . import prefs
        p = prefs.get()
        return bool(p is not None and p.keep_howto)
    except Exception:  # noqa: BLE001 - drawing never fails over a preference
        return False


def steps(layout, context, lines: list[str], key: str = "", used: bool = False):
    """The numbered how-to of a panel, in a fold "How it works" (task 0062, ``key`` = the fold's id, like
    "fr_how_cutaway"): open while the project does not have the thing yet, closed once it does (``used``); the
    user can open and close it, and Preferences > "Keep How it works open" keeps them all open. Without ``key``:
    a plain box (inside a box, where a fold cannot be drawn). Returns the box, or None when folded."""
    if key:
        closed = bool(used) and not _keep_howto()
        body = fold(layout, f"{key}_{'u' if closed else 'n'}", "How it works", icon="QUESTION", closed=closed)
        if body is None:
            return None
        box = body.box()
    else:
        box = layout.box()
    col = box.column(align=True)
    for i, line in enumerate(lines, 1):
        for k, part in enumerate(textwrap.wrap(line, _chars_per_line(context, 40)) or [""]):
            col.label(text=f"{i}.  {part}" if k == 0 else f"     {part}")
    return box


_OPEN_FOLDS = bool(os.environ.get("FRESING_UI_OPEN_FOLDS"))     # screenshots of everything

# What a lesson hooks in (blender/highlight.py, task 0062): "fold" = fn(idname) -> True when the fold must be open
# now (the lesson points into it); "header" = fn(layout, panel class name) draws the marker in a panel's title row.
HOOKS = {"fold": None, "header": None}


FOLDS: dict = {}             # task 0481a: the app's own folds: id -> open (only those clicked; else their code's default)


def fold_is_open(idname: str, closed: bool = True) -> bool:
    if _OPEN_FOLDS:
        return True
    return FOLDS.get(idname, not closed)


def fold_set(idname: str, on: bool) -> None:
    FOLDS[idname] = bool(on)


def fold(layout, idname: str, title: str, icon: str = "NONE", closed: bool = True, state: str = ""):
    """A foldable part of a panel; returns its body layout or None when folded. ``state``: a short grey text on the
    right of its title row (e.g. "3 in the cache").

    Task 0481a: the app's own fold row (Blender's ``layout.panel`` draws a box round its header and keeps its state per
    region): the arrow in the app colour, the title beside it, the whole row one button (``fresing.fold_toggle``), the
    body indented; open or closed is kept in ``FOLDS`` (like ``panels.OPEN``: per session, in the project only with
    "Keep sections as I left them"). In the side panel the arrow carries a marker, so the overlay draws a dashed line
    down the body that ends where the body ends (``side_look.close_folds``). A lesson that points into the fold opens
    it (``HOOKS["fold"]``) and its body stays the lesson's stand-in layout."""
    from . import side_look
    forced = HOOKS["fold"]
    forced = forced is not None and forced(idname)     # a lesson points into this fold: open, whatever it was
    opened = forced or fold_is_open(idname, closed)
    marks = side_look.marks_here()
    kind = ("fold" if opened else "foldc") if marks else ""
    row = layout.row(align=True)
    left = row.row(align=True)
    left.alignment = "LEFT"
    left.operator("fresing.fold_toggle", text="", emboss=False, **side_look.arrow_kw(opened, kind)).key = idname
    left.operator("fresing.fold_toggle", text=title, emboss=False, icon=icon).key = idname
    if state:
        r = row.row(align=True)
        r.alignment = "RIGHT"
        r.active = False
        r.operator("fresing.fold_toggle", text=state, emboss=False).key = idname
    else:
        row.operator("fresing.fold_toggle", text=" ", emboss=False).key = idname
    if not opened:
        return None
    split = layout.split(factor=0.06)
    split.label(text="")
    body = split.column()
    try:
        from . import highlight
        body = highlight.fold_body(layout, body, forced)
    except Exception:  # noqa: BLE001 - no lesson module: the body as it is
        pass
    if marks:
        side_look.opened_fold(body, idname)
    return body


def context_wm():
    return bpy.context.window_manager


def where(panel: str, fold: str = "") -> str:
    """Where a panel sits, for hints and messages: "6 Animation > Labels" (core/places.py)."""
    from ..core import places
    return places.where(panel, fold)


def missing(layout, context, text: str, op: str = "", op_text: str = "", icon: str = "INFO", op_icon: str = "NONE"):
    """The whole body of a sub-panel whose thing is not there (no sea, no vessel, no axis joint): ONE line that
    says what is missing and, with ``op``, the button that gets it. Returns that button's operator (or None)."""
    col = layout.column(align=True)
    wrap(col, context, text, icon=icon)
    if not op:
        return None
    return col.operator(op, text=op_text, icon=op_icon) if op_text else col.operator(op, icon=op_icon)


def big_row(layout, scale: float = BIG):
    row = layout.row(align=True)
    row.scale_y = scale
    return row


def split_props(layout):
    """Label on the left, field on the right, labels never cut off."""
    col = layout.column(align=True)
    col.use_property_split = True
    col.use_property_decorate = False
    return col


def header_status(layout, text: str, icon: str = "NONE", alert: bool = False, limit: int = 14) -> None:
    """Short state text on the right of a panel header (kept short: the title must stay readable)."""
    if len(text) > limit:
        text = text[:limit - 1] + "…"
    row = layout.row(align=True)
    row.alignment = "RIGHT"
    row.alert = alert
    row.label(text=text, icon=icon)


def use_button(row, idname: str, name: str) -> None:
    """The small 'Use' button at the end of a list row; the name gets the rest of the row."""
    sub = row.row(align=True)
    sub.ui_units_x = 2.6
    sub.operator(idname, text="Use").name = name


def primary(layout, idname: str, text: str, icon: str, scale: float = BIG):
    """The ONE main button of a section: big and blue, so it is found at a glance (Import STEP…, Sort parts into
    groups, Render image, Start queue; the Make button of a Make popover – Build & play is on the left panel since
    task 0278). A sub-panel's main button is ``big()``."""
    row = big_row(layout, scale)
    return row.operator(idname, text=text, icon=icon, depress=True)


def big(layout, idname: str, text: str, icon: str = "NONE", scale: float = MEDIUM):
    """A sub-panel's main button: big, but grey – blue is kept for the section's one main button."""
    row = big_row(layout, scale)
    return row.operator(idname, text=text, icon=icon, depress=bool(_POPOVER["units"]))


def list_rows(n: int, lo: int = 3, hi: int = 8) -> int:
    """List height that fits the items: no tall empty lists, no endless ones."""
    return max(lo, min(hi, n))


# =============================================================================
# 1 Import
# =============================================================================


class FRESING_PT_import(_Panel, bpy.types.Panel):
    bl_label = "1  Import"
    bl_order = 0

    def draw_header(self, context):
        self.layout.label(icon="IMPORT")

    def draw_header_preset(self, context):
        from . import surroundings_first                          # task 0746: machines only, never doors / cranes
        text = surroundings_first.import_status(context.scene)
        if text:
            header_status(self.layout, text)

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        from . import ops_import, project_lock
        busy = project_lock.warning()
        if project_lock.read_only():               # task 0522 (F4)
            box = layout.box()
            box.label(text=project_lock.read_only_title(), icon="LOCKED")
            wrap(box, context, "Saving is off. File > Save As… makes your own copy to work on", inset=12)
        elif busy:
            box = layout.box()
            box.alert = True
            box.label(text=f"In use by {busy}", icon="ERROR")
            wrap(box, context, "Save your changes under another name (File > Save As)", inset=12)
            box.operator("fresing.open_read_only", icon="LOCKED")

        job = ops_import._ACTIVE_JOB
        if job is not None and not job.done:
            box = layout.box()
            box.label(text="Importing…", icon="SORTTIME")
            box.progress(factor=max(0.0, min(1.0, job.pct / 100.0)), text=f"{job.pct:.0f}%")
            wrap(box, context, job.message, inset=12)
            box.label(text="Esc in the viewport cancels", icon="CANCEL")
        else:
            # choose first, then import
            col = split_props(layout)
            row = col.row(align=True)
            row.prop(s, "import_quality", text="Detail", expand=True)
            col.prop(s, "import_up_axis", text="Up axis")
            primary(layout, "fresing.import_step", "Import STEP…", "IMPORT")
            hint(layout, context, "or drag a .step file onto the view")
            layout.operator("fresing.import_mesh", text="Import mesh model…", icon="MESH_DATA")
            layout.operator("fresing.add_from_project", text="Add model from project…", icon="FILE_BLEND")

        roots = panel_cache.model_roots(context.scene)
        if roots:
            gap(layout)
        from . import project_name
        names = project_name.labels(context.scene)
        for root in roots:
            box = layout.box()
            row = box.row(align=True)                  # task 0522 (F1): named after its file, Rename… beside it
            row.label(text=names.get(root.name, root.name), icon="OUTLINER_OB_GROUP_INSTANCE")
            if not _client_locked(context) and not root.get("fr_lifting"):
                row.operator("fresing.model_rename", text="Rename…").root = root.name
            src = project_name.source_line(root)
            if src:
                box.label(text=src)
            try:
                st = json.loads(root.get("fr_stats", "{}"))
            except ValueError:
                st = {}
            if st:
                col = box.column(align=True)
                col.label(text=f"{plural(st.get('placed_parts', 0), 'part')}, {st.get('unique_parts', 0)} different")
                helpers = st.get("mesh_helpers", 0)
                col.label(text=f"{triangles_text(st.get('triangles_unique', 0))} · read in "
                               f"{st.get('seconds_total', 0):.0f} s"
                               + (f" on {plural(helpers, 'core')}" if helpers else ""))
            from . import mesh_import
            if mesh_import.is_mesh_model(root):        # task 0117: where it came from and whom to credit
                col = box.column(align=True)
                col.label(text=f"Mesh model: {os.path.basename(root.get(build.PROP_SOURCE, '') or '')}",
                          icon="MESH_DATA")
                credit = root.get(mesh_import.PROP_CREDIT, "")
                wrap(col, context, f"Credit: {credit}" if credit else "No credit line in the file: check its licence",
                     icon="COPY_ID" if credit else "ERROR", inset=12)
                for note in mesh_import.notes(root)[:4]:
                    wrap(col, context, note, icon="INFO", inset=12)
                op_id = "fresing.import_mesh"
            else:
                op_id = "fresing.import_step"
            if not root.get("fr_lifting") and not _client_locked(context):   # task 0289: Up axis after the import
                up = logic.up_axis_of(root)
                row = box.row(align=True)
                row.label(text="Up axis")
                for ax in ("Z", "Y"):
                    op = row.operator("fresing.model_up_axis", text=f"{ax} up", depress=(up == ax))
                    op.root, op.axis = root.name, ax
            if root.get("fr_lifting"):                 # a crane of the lifting plan (task 0214): Remove + Place
                hint(box, context, "A crane of the lifting plan: to change it, Remove it in 8 Lifting plan and "
                                   "place it again.")
            elif not _client_locked(context):          # the Client view never replaces a model
                op = box.operator(op_id, text="Update to new revision…", icon="FILE_REFRESH")
                op.update_root = root.name
        from . import update_motion
        last = update_motion.report(context.scene)
        if not s.report_title and last:
            layout.operator("fresing.report_clear", text="Last model update", icon="FILE_REFRESH").reopen = True
        if s.report_title:
            box = layout.box()
            box.label(text="Parts")
            row = box.row()
            wrap(row.column(), context, s.report_title, icon="INFO", inset=40)
            row.operator("fresing.report_clear", text="", icon="X", emboss=False)
            if len(s.report_new):
                wrap(box, context, f"New ({len(s.report_new)}): "
                     + ", ".join(x.text for x in list(s.report_new)[:6]) + (" …" if len(s.report_new) > 6 else ""),
                     inset=12)
                box.operator("fresing.report_select_new", icon="RESTRICT_SELECT_OFF")
            if len(s.report_missing):
                wrap(box, context, f"Missing ({len(s.report_missing)}): "
                     + ", ".join(x.text for x in list(s.report_missing)[:6])
                     + (" …" if len(s.report_missing) > 6 else ""), inset=12)
            for line in s.report_left:             # task 0342: what the import settings left out
                wrap(box, context, "Left out: " + line.text, icon="FILTER", inset=12)
            from . import reimport
            for note in s.report_notes:
                if note.uid.startswith(reimport.CHANGED):          # task 0390: parts that changed shape
                    wrap(box, context, note.text, icon="INFO", inset=12)
                    box.operator("fresing.report_select_changed", icon="RESTRICT_SELECT_OFF")
                    continue
                wrap(box, context, note.text, icon="ERROR", inset=12)
            if last.get("title") == s.report_title and not _client_locked(context):
                update_motion.draw(box, context, last["rows"], applied=True, lanes=last.get("lanes", ()))
        if s.last_message and s.last_message != s.report_title and not (job is not None and not job.done):
            wrap(layout, context, s.last_message, icon="CHECKMARK" if s.last_message.startswith("Imported")
                 else "INFO")
        gap(layout)
        _draw_imported(layout, context)
        body = fold(layout, "fr_import_more", "More")
        if body:
            hint(body, context, "Imports are stored, so an unchanged file opens again in seconds.")
            body.operator("fresing.clear_cache", icon="TRASH")


def _draw_imported(layout, context) -> None:
    """Task 0289: the Imported models fold – every stored import, newest first, with Import again, Show in folder and
    Remove from cache."""
    from ..core import import_cache
    from . import ops_import
    items = import_cache.entries(ops_import.cache_root())
    items = [e for e in items if e.state != import_cache.OLD]
    state = f"{len(items)} in the cache" if items else "none in the cache"
    body = fold(layout, "fr_import_cached", "Imported models", state=state)
    if not body:
        return
    if not items:
        hint(body, context, "Every model you import is stored here, so it opens again in seconds.")
        return
    s = context.scene.fresing
    if len(items) > import_cache.SEARCH_FROM:
        body.prop(s, "import_cache_search", text="", icon="VIEWZOOM")
        items = [e for e in items if import_cache.matches(e, s.import_cache_search)]
        if not items:
            hint(body, context, "No stored model matches the search.")
    for e in items:
        box = body.box()
        col = box.column(align=True)
        col.active = e.state != import_cache.MOVED
        col.label(text=e.name, icon="MESH_DATA" if e.kind == "mesh" else "FILE_3D")
        detail = "mesh model" if e.kind == "mesh" else e.quality.capitalize()
        col.label(text=f"{plural(e.parts, 'part')} · {detail} · {import_cache.size_text(e.size)}")
        col.label(text=import_cache.date_text(e.stored) + (f" · {e.file_name}" if e.file_name != e.name else ""))
        note = import_cache.state_text(e)
        if note:
            col.label(text=note.capitalize(), icon="ERROR" if e.state == import_cache.MOVED else "INFO")
        row = box.row(align=True)                # the Client view may bring a model in (it never replaces one)
        op = row.operator("fresing.import_mesh" if e.kind == "mesh" else "fresing.import_step", text="Import again",
                          icon="IMPORT")
        op.again = e.id
        row.operator("fresing.cache_show", text="", icon="FILE_FOLDER").entry = e.id
        if not _client_locked(context):
            row.operator("fresing.cache_remove", text="", icon="TRASH").entry = e.id
    hint(body, context, f"Together {import_cache.size_text(import_cache.total_size(items))} on disk. "
                        "Clear import cache under More removes them all.")


# =============================================================================
# 2 Structure
# =============================================================================


def _parent_locked(data, item) -> bool:
    """Is a subassembly above this tree row locked in place (task 0292: its lock is drawn greyed)?"""
    i = item.parent_index
    seen = 0
    while 0 <= i < len(data.tree) and seen < 64:
        p = data.tree[i]
        if p.obj is not None and p.obj.get(build.PROP_LOCKED, True) and all(p.obj.lock_location):
            return True
        i = p.parent_index
        seen += 1
    return False


# template_list calls filter_items synchronously. Share its count mask only for that call.
_TREE_MASK = {}


class FRESING_UL_tree(bpy.types.UIList):
    """Explorer-like tree: open/close per assembly, identical parts as one row, colour dot per part."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        ob = item.obj
        if ob is None:
            layout.label(text="(deleted)")
            return
        row = layout.row(align=True)
        for _ in range(item.depth):
            row.separator(factor=0.5)
        if item.has_kids:
            op = row.operator("fresing.tree_toggle", text="", emboss=False,
                              icon="DISCLOSURE_TRI_DOWN" if item.expanded else "DISCLOSURE_TRI_RIGHT")
            op.index = index
        else:
            row.label(text="", icon="BLANK1")
        # the name may be cut off at the end; what tells copies apart stays visible on the right
        name = ob.get(build.PROP_NAME, ob.name)
        if item.label.startswith(name):
            tag = item.label[len(name):].strip()            # ":2" of identical subassemblies
        else:
            name, tag = item.label, ""
        if item.is_part:
            mat = ob.active_material
            if mat is not None:
                row.label(text=name, icon_value=layout.icon(mat))
            else:
                row.label(text=name, icon="MESH_CUBE")
            if item.same > 1:
                tag = f"×{item.same}"
        else:
            if item.depth == 0 and ob.get("fr_model_name"):
                from . import project_name         # task 0560 (0550 row 27): the model's name as Import named it
                name = project_name.label(ob, context.scene)
            row.label(text=name, icon="OUTLINER_COLLECTION" if item.depth == 0 else "FILE_FOLDER")
        # few buttons per row, so long names fit; zoom and lock are under the list
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        if tag:
            sub.label(text=tag)
        sub = sub.row(align=True)
        sub.scale_x = 0.8                     # task 0292: three icons (lock, eye, arrow) in the room of two and a half
        # task 0292: a lock in every row – closed = locked in place, open = free to move; greyed when a subassembly
        # above is locked (it still moves with that one)
        locked = all(ob.lock_location) and all(ob.lock_rotation)
        lk = sub.row(align=True)
        lk.active = not _parent_locked(data, item)
        op = lk.operator("fresing.tree_row", text="", icon="LOCKED" if locked else "UNLOCKED", emboss=False)
        op.index, op.action = index, "LOCK"
        hidden = ob.get("fr_hidden", False)
        op = sub.operator("fresing.tree_row", text="", icon="HIDE_ON" if hidden else "HIDE_OFF", emboss=False)
        op.index, op.action = index, "HIDE"
        op = sub.operator("fresing.tree_row", text="", icon="RESTRICT_SELECT_OFF", emboss=False)
        op.index, op.action = index, "ADD"

    def filter_items(self, context, data, propname):
        from . import tree as tree_mod
        vis = _TREE_MASK.get(data.as_pointer())
        if vis is None:
            vis = tree_mod.visible_rows(data, data.tree_search.strip())
        return [self.bitflag_filter_item if v else 0 for v in vis], []


class FRESING_PT_structure(_Panel, bpy.types.Panel):
    bl_label = "2  Structure"
    bl_order = 1

    @classmethod
    def poll(cls, context):
        from . import surroundings_first as SF        # task 0746
        return SF.has(context.scene, SF.MACHINE)

    def draw_header(self, context):
        self.layout.label(icon="OUTLINER")

    def draw_header_preset(self, context):
        s = context.scene.fresing
        if s.isolated:
            header_status(self.layout, "showing a part", alert=True)
            return
        n = panel_cache.part_count(context.scene)                 # task 0482: kept per file state
        header_status(self.layout, plural(n, "part"))

    def draw(self, context):
        from . import tree as tree_mod
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, "What a click picks: the row in the 3D view's header (Page Up / Page Down).")
        gap(layout)
        row = layout.row(align=True)
        row.prop(s, "tree_search", text="", icon="VIEWZOOM", placeholder="Find in the tree")
        row.operator("fresing.tree_open_all", text="", icon="DISCLOSURE_TRI_DOWN").open = True
        row.operator("fresing.tree_open_all", text="", icon="DISCLOSURE_TRI_RIGHT").open = False
        row.operator("fresing.tree_refresh", text="", icon="FILE_REFRESH")
        key = s.as_pointer()
        mask = _TREE_MASK[key] = tree_mod.visible_rows(s, s.tree_search.strip())
        try:
            layout.template_list("FRESING_UL_tree", "", s, "tree", s, "tree_index", rows=list_rows(sum(mask), 5, 14))
        finally:
            _TREE_MASK.pop(key, None)
        wrap(layout, context, "Click a row to select it in the view. The arrow at the end adds it to the "
                              "selection.", icon="INFO")
        if 0 <= s.tree_index < len(s.tree) and s.tree[s.tree_index].obj is not None:
            it = s.tree[s.tree_index]
            box = layout.box()
            text = (it.label + (f"  ×{it.same}" if it.same > 1 else "")
                    + ("" if it.is_part else f"  ({plural(it.parts, 'part')})"))
            box.label(text=text, icon="MESH_CUBE" if it.is_part else "FILE_FOLDER")
            row = box.row(align=True)
            op = row.operator("fresing.tree_row", text="Zoom to it", icon="ZOOM_SELECTED")
            op.index, op.action = s.tree_index, "FRAME"
            if not it.is_part:
                locked = it.obj.get(build.PROP_LOCKED, True)
                row.operator("fresing.toggle_lock", text="Locked in place" if locked else "Unlocked: can be moved",
                             icon="LOCKED" if locked else "UNLOCKED", depress=not locked).name = it.obj.name
            row = box.row(align=True)                   # task 0292: Remove… (a window lists what goes first)
            row.operator_context = "INVOKE_DEFAULT"
            row.operator("fresing.remove", text="Remove…", icon="TRASH").names = "" if it.is_part else it.obj.name
            from . import bodies                         # task 0760: on the same row – the box never grows
            if it.is_part and bodies.body_count(it.obj):
                row.operator("fresing.split_bodies", text="Split into its bodies…", icon="MOD_EXPLODE").part = \
                    it.obj.name
            elif bodies.is_split(it.obj) or bodies.split_parent(it.obj) is not None:
                row.operator("fresing.one_part_again", text="One part again…", icon="MESH_CUBE").part = it.obj.name

        if s.isolated:
            box = layout.box()
            box.alert = True
            box.label(text=f"Showing only: {s.isolated}", icon="HIDE_ON")
            box.operator("fresing.show_only_end", text="Show everything again", icon="HIDE_OFF")
        gap(layout)
        row = layout.row(align=True)
        row.scale_y = MEDIUM
        row.operator("fresing.hide_selected", text="Hide", icon="HIDE_ON")
        row.operator("fresing.show_only_selected", text="Show only", icon="SELECT_SET")
        row.operator("fresing.show_all", text="Show all", icon="HIDE_OFF")


_REMOVED = {"key": None, "n": 0}


def _removed_count(scene) -> int:
    """How many parts Clean-up took out (counted once per change of the scene's object list, a Remove / Restore all
    – task 0786: the header kept its old count after Restore all until the project was opened again – or an undo /
    load, not per redraw)."""
    key = (scene.name, len(scene.objects), logic.EXCLUDE_GEN[0], logic._TREE["gen"])
    if _REMOVED["key"] != key:
        _REMOVED.update(key=key, n=sum(1 for ob in scene.objects if ob.get(build.PROP_EXCLUDED)))
    return _REMOVED["n"]


class FRESING_PT_cleanup(_Panel, bpy.types.Panel):
    bl_label = "Clean-up"
    bl_parent_id = "FRESING_PT_structure"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="BRUSH_DATA")

    def draw_header_preset(self, context):
        n = _removed_count(context.scene)
        if n:
            header_status(self.layout, f"{n} removed")

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, "Remove parts that never show, for faster renders.")
        steps(layout, context, ["Select the parts (or small ones below)", "Remove selected"],
              key="fr_how_cleanup", used=_removed_count(context.scene) > 0)
        gap(layout)
        col = split_props(layout)
        UF.prop(col, s, "small_part_mm", text="Max size")
        layout.operator("fresing.select_small", text="Select the small parts", icon="RESTRICT_SELECT_OFF")
        gap(layout)
        row = layout.row(align=True)
        row.scale_y = MEDIUM
        row.operator("fresing.exclude_selected", text="Remove selected", icon="TRASH")
        row.operator("fresing.restore_excluded", text="Restore all", icon="LOOP_BACK")


class FRESING_UL_visibility(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon="HIDE_OFF")
        use_button(row, "fresing.vis_apply", item.name)


class FRESING_PT_visibility(_Panel, bpy.types.Panel):
    bl_label = "Visibility sets"
    bl_parent_id = "FRESING_PT_structure"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="HIDE_OFF")

    def draw_header_preset(self, context):
        n = len(context.scene.fresing.visibility_sets)
        if n:
            header_status(self.layout, plural(n, "set"))

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, "Which parts are hidden, saved under a name. + saves what is hidden now.")
        row = layout.row()
        row.template_list("FRESING_UL_visibility", "", s, "visibility_sets", s, "visibility_index",
                          rows=list_rows(len(s.visibility_sets), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.vis_save", text="", icon="ADD")
        col.operator("fresing.vis_remove", text="", icon="REMOVE")
        col.operator("fresing.vis_update", text="", icon="FILE_REFRESH")
        if 0 <= s.visibility_index < len(s.visibility_sets):
            v = s.visibility_sets[s.visibility_index]
            layout.label(text=f"{v.name}: {plural(len(v.hidden), 'part')} hidden", icon="HIDE_ON")


# =============================================================================
# 3 Looks
# =============================================================================


class FRESING_UL_groups(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        mat = bpy.data.materials.get(materials.material_name(item.name))
        if mat is not None:
            row.label(text="", icon_value=layout.icon(mat))
        row.prop(item, "name", text="", emboss=False)
        sub = row.row()
        sub.alignment = "RIGHT"
        if item.faces and not item.count:
            sub.label(text=str(item.faces), icon="BRUSH_DATA")        # used by painted faces only
        else:
            sub.label(text=str(item.count))


class FRESING_UL_rules(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "enabled", text="")
        row.label(text=item.target or "(no group)")
        sub = row.row()
        sub.alignment = "RIGHT"
        sub.label(text=str(item.count))


class FRESING_UL_schemes(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon="COLOR")
        use_button(row, "fresing.scheme_apply", item.name)


_RULE_SET_ICON = {"builtin": "LOCKED", "library": "FILE", "project": "FILE_BLEND"}


def draw_rule_set(layout, context) -> None:
    """Top of 3 Looks: the rule set this project uses, its state, and a fold to manage rule sets."""
    from ..core import rule_sets as RS
    from . import rule_sets
    s = context.scene.fresing
    name = s.rule_set or RS.STANDARD
    kind = rule_sets.kind(s)
    split = layout.split(factor=0.3, align=True)
    split.label(text="Rule set")
    split.operator_menu_enum("fresing.rule_set_switch", "name", text=name, icon=_RULE_SET_ICON[kind])
    _path, _shared, problem = rule_sets.folder()
    if problem:
        wrap(layout, context, f"{problem}: the project uses its own copy of '{name}'.", icon="ERROR", alert=True)
    # task 0448 (0441 row 17): the state is ONE row that is always there – a material choice that changes the rule
    # set used to add a box of 3-4 lines above the groups, and the panel jumped under the mouse. The longer text is
    # in Manage rule sets.
    diff = rule_sets.differences(s)
    changed = any(diff.values())
    row = layout.row(align=True)
    if changed:
        left = row.row(align=True)
        left.alert = True
        left.label(text="Changed in this project", icon="MODIFIER")
        if kind == "builtin":
            row.operator("fresing.rule_set_save_as", text="Save as new…", icon="DUPLICATE")
        elif kind == "project":
            row.operator("fresing.rule_set_save_as", text="Save to library…", icon="FILE_TICK")
        else:
            row.operator("fresing.rule_set_save", text="Save changes", icon="FILE_TICK")
    elif kind == "project" and not problem:
        row.label(text="Only in this project", icon="INFO")
        row.operator("fresing.rule_set_save_as", text="Save to library…", icon="FILE_TICK")
    else:
        quiet = row.row(align=True)
        quiet.active = False
        quiet.label(text="No changes in this project", icon="CHECKMARK")
    if rule_sets.library_differs(s):
        box = layout.box()
        wrap(box, context, f"The library has a newer version of '{name}'.", icon="FILE_REFRESH", inset=12)
        op = box.operator("fresing.rule_set_switch", text="Load it…", icon="IMPORT")
        op.name, op.again = name, True
    body = fold(layout, "fresing_rule_sets_manage", "Manage rule sets", "FILTER")
    if body is not None:
        if changed:
            wrap(body, context, f"Changed in this project: {RS.describe_differences(diff)}", icon="MODIFIER")
            if kind == "builtin":
                hint(body, context, "Standard itself cannot be changed: Save as new… keeps the changes as a rule set "
                                    "of your own.")
            elif kind == "library":
                body.operator("fresing.rule_set_save_as", text="Save as new…", icon="DUPLICATE")
        grid = body.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        grid.operator("fresing.rule_set_save_as", text="Copy…", icon="DUPLICATE")
        grid.operator("fresing.rule_set_new_empty", text="New, empty…", icon="FILE_NEW")
        grid.operator_menu_enum("fresing.rule_set_rename", "name", text="Rename…", icon="GREASEPENCIL")
        grid.operator_menu_enum("fresing.rule_set_delete", "name", text="Delete…", icon="TRASH")
        split = body.split(factor=0.4, align=True)
        split.label(text="New projects")
        split.operator_menu_enum("fresing.rule_set_default", "name", text=rule_sets.default_name(), icon="FILTER")
        path, _shared, problem = rule_sets.folder()
        info = wrap(body, context, problem or f"New ones go to: {path} (more folders: Fresing Settings > Locations)",
                    icon="FILE_FOLDER")
        info.active = False
        body.operator("fresing.rule_set_folder", text="Show in folder", icon="FILE_FOLDER")
    gap(layout)


def draw_finish(col, g) -> None:
    """Task 0274: a finish's own settings (Metal, Kind, Pitch / Feed / Hole size …, Angle, Strength) under the
    group's material – only the ones it uses."""
    from ..core import finishes as fin_core
    f = fin_core.get(g.material)
    if f is None:
        return
    for name in fin_core.settings_of(g.material):
        if name == "base":
            col.prop(g, "fin_base", text="Metal")
        elif name == "kind":
            col.prop(g, "fin_kind", text="Kind")
        elif name == "size":
            col.prop(g, "fin_size", text=f["size"][0])
        elif name == "angle":
            col.prop(g, "fin_angle", text=f["angle"][0])
        elif name == "amount":
            col.prop(g, "fin_amount", text=f["amount"][0], slider=True)


def draw_rust(col, g, context=None) -> None:
    """Task 0318: the group's Rust slider where it is logical; otherwise, in its place, why not (grey)."""
    from . import materials
    if materials.group_rust_kind(g):
        col.prop(g, "rust", text="Rust", slider=True)
    elif context is not None:
        wrap(col, context, f"No Rust: {materials.group_no_rust_why(g).lower()}", icon="INFO")
    else:
        row = col.row()
        row.active = False
        row.label(text=f"No Rust: {materials.group_no_rust_why(g).lower()}", icon="INFO")


class FRESING_PT_looks(_Panel, bpy.types.Panel):
    bl_label = "3  Looks"
    bl_order = 2

    @classmethod
    def poll(cls, context):
        from . import surroundings_first as SF        # task 0746
        return SF.has(context.scene, SF.MACHINE)

    def draw_header(self, context):
        self.layout.label(icon="MATERIAL")

    def draw_header_preset(self, context):
        s = context.scene.fresing
        if s.unmatched:
            header_status(self.layout, f"{s.unmatched} unsorted", alert=True)
        else:
            header_status(self.layout, plural(len(s.groups), "group"))

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        draw_rule_set(layout, context)
        primary(layout, "fresing.apply_rules", "Sort parts into groups", "SORTALPHA", MEDIUM)
        if context.scene.get("fr_sort_note"):            # task 0334
            hint(layout, context, context.scene["fr_sort_note"])
        if s.unmatched:
            wrap(layout, context, f"{plural(s.unmatched, 'part')} {verb(s.unmatched, 'matches', 'match')} no rule: "
                                  f"{verb(s.unmatched, 'it is', 'they are')} in 'Unsorted'. "
                                  "Find & sort parts (below) helps.", icon="ERROR", alert=True)
            layout.operator("fresing.show_only_group", text="Show only the unsorted parts",
                            icon="HIDE_OFF").group = ""
        gap(layout)
        from . import ops_looks_words                         # task 0785
        ops_looks_words.draw(layout, context)
        gap(layout)
        wrap(layout, context, "Material groups: pick one, then set its material", icon="MATERIAL")
        row = layout.row()
        row.template_list("FRESING_UL_groups", "", s, "groups", s, "groups_index",
                          rows=list_rows(len(s.groups), 3, 10))
        col = row.column(align=True)
        col.operator("fresing.group_add", text="", icon="ADD")
        col.operator("fresing.group_remove", text="", icon="REMOVE")
        if 0 <= s.groups_index < len(s.groups):
            g = s.groups[s.groups_index]
            box = layout.box()
            parts_txt = plural(g.count, "part")
            faces_txt = f" and {plural(g.faces, 'painted face set')}" if g.faces else ""
            wrap(box, context, f"{g.name}  ·  {parts_txt}{faces_txt}", icon="MATERIAL", inset=12)
            from . import ui_material_picker              # task 0273: this project's materials, More materials…
            ui_material_picker.draw_short_list(box, context, g)
            col = split_props(box)
            col.prop(g, "material", text="Material")
            if g.material == "blender_material":          # task 0273: a material made in Blender's shader editor
                from . import material_picker
                e = material_picker.find(context.scene, g.mat_key)
                hint(col, context, f"{e.name if e else 'Its Blender material'}: its own look, made in Blender "
                                   "(no colour, wear or rust here)")
            else:
                if g.mat_key.startswith("own:"):
                    from . import material_picker
                    e = material_picker.find(context.scene, g.mat_key)
                    if e is not None:
                        hint(col, context, f"From: {e.name} ({e.badge})")
                if materials_lib.needs_color(g.material):
                    row = col.row(align=True)
                    row.prop(g, "color", text="Colour")
                    row.operator("fresing.pick_ral", text="", icon="VIEWZOOM")
                draw_finish(col, g)
                col.prop(g, "wear", text="Wear", slider=True)
                draw_rust(col, g, context)
            row = box.row(align=True)
            row.operator("fresing.group_select", text="Select its parts", icon="RESTRICT_SELECT_OFF")
            row.operator("fresing.show_only_group", text="Show only these", icon="HIDE_OFF").group = g.name
            row = box.row(align=True)
            row.operator("fresing.group_assign", text="Put selected in", icon="IMPORT")
            row.operator("fresing.group_unassign", text="Back to the rules", icon="LOOP_BACK")
            if 0 <= s.tree_index < len(s.tree) and not s.tree[s.tree_index].is_part:
                sub = s.tree[s.tree_index]
                hint(box, context, f"Everything in {sub.label} to this group:", inset=12)
                box.operator("fresing.rule_from_subassembly", text="Make it a rule", icon="FILTER")
        ob = context.active_object
        if ob is not None and ob.get(build.PROP_KIND) == "part":
            gap(layout)
            box = layout.box()
            box.label(text=ob.get(build.PROP_NAME, ob.name), icon="OBJECT_DATA")
            col = box.column(align=True)
            info = fasteners.parse(ob.get(build.PROP_NAME, ""))
            if info:
                wrap(col, context, fasteners.describe(info), icon="TOOL_SETTINGS", inset=12)
            g = ob.get(build.PROP_GROUP, "")
            manual = " (put in by hand)" if ob.get("fr_group_manual") else ""
            wrap(col, context, f"Group: {g}{manual}", inset=12)
            own = materials.own_material_of(ob)          # task 0526: a material the user made himself in Blender
            if own is not None:
                wrap(col, context, f"Own material: {own.name} (made in Blender)", icon="MATERIAL", inset=12)
                col.operator("fresing.let_group_set", text="Let Sort parts set it", icon="LOOP_BACK")
            if ob.get(build.PROP_COLOR):
                col.label(text=f"CAD colour: {ob[build.PROP_COLOR]}")
            if ob.get(build.PROP_CAD_MATERIAL):
                wrap(col, context, f"CAD material: {ob[build.PROP_CAD_MATERIAL]}", inset=12)
            box.operator_menu_enum("fresing.part_move_group", "group", text="Move selected to group…",
                                   icon="FORWARD")
        from . import lock, ops_assets          # task 0359: one line, last in the panel (nothing moves under it)
        line = "" if lock.scene_locked(context) else ops_assets.offered(context.scene)
        if line:
            gap(layout)
            layout.operator("fresing.assets_use_new", text=line + " …", icon="MATERIAL", emboss=False)


class FRESING_PT_faces(_Panel, bpy.types.Panel):
    bl_label = "Paint faces"
    bl_parent_id = "FRESING_PT_looks"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="BRUSH_DATA")

    def draw_header_preset(self, context):
        s = context.scene.fresing
        from .ops_panels import painting
        if painting(context.scene):
            header_status(self.layout, "painting…", alert=True)
        else:
            n = sum(g.faces for g in s.groups)
            if n:
                header_status(self.layout, plural(n, "face set"))

    def draw(self, context):
        from . import faces
        from .ops_panels import paint_group, painting
        layout = self.layout
        s = context.scene.fresing
        if painting(context.scene):
            box = layout.box()
            wrap(box, context, f"Click faces in the view: they get the look of '{paint_group(s)}'. "
                               "Shift+click: back to the look of the part. Enter or right-click: done.",
                 icon="BRUSH_DATA", alert=True)
            big(layout, "fresing.paint_faces_done", "Done", "CHECKMARK")
        else:
            steps(layout, context, ["Pick the group whose look the faces get (or make one above)",
                                    "Press 'Paint faces' and click faces on the model",
                                    "Faces painted in CAD come in painted: they are listed below"],
                  key="fr_how_faces", used=any(g.faces for g in s.groups))
            gap(layout)
            col = split_props(layout)
            col.prop_search(s, "face_group", s, "groups", text="Paint with",
                            results_are_suggestions=False)
            if not s.face_group and paint_group(s):
                hint(layout, context, f"Empty: paints with the group selected above, {paint_group(s)}")
            layout.prop(s, "face_only_copy")
            gap(layout)
            big(layout, "fresing.paint_faces", "Paint faces…", "BRUSH_DATA")
        ob = context.active_object
        if ob is None or ob.get(build.PROP_KIND) != "part" or ob.type != "MESH" or ob.data is None:
            return
        gap(layout)
        sets = faces.get_sets(ob.data)
        name = ob.get(build.PROP_NAME, ob.name)
        if not sets:
            layout.label(text=f"{name}: painted as a whole", icon="OBJECT_DATA")
            return
        layout.label(text=f"Painted faces of {name}:", icon="OBJECT_DATA")
        groups = faces.groups_on(ob)
        copy = faces.get_copy(ob)
        for k, st in enumerate(sets):
            box = layout.box()
            n = len(st.get("faces", []))
            icon = "COLOR" if st.get("kind") == "cad" else "BRUSH_DATA"
            wrap(box, context, f"{faces.label(st)}  ·  {plural(n, 'face')}", icon=icon, inset=12)
            g = groups[k] if k < len(groups) else ""
            chosen = copy.get(st["key"]) or st.get("group") or ""
            text = "like the rest of the part" if chosen == faces.SAME_AS_PART else (g or "?")
            if st["key"] in copy:
                text += " (this copy only)"
            wrap(box, context, f"Look: {text}", icon="MATERIAL", inset=12)
            row = box.row(align=True)
            props = row.operator_menu_enum("fresing.face_set_group", "group", text="Other group…", icon="FORWARD")
            props.key = st["key"]
            row.operator("fresing.face_set_remove", text="Whole part", icon="X").key = st["key"]


class FRESING_UL_found(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "use", text="")
        row.label(text=item.part_name)
        sub = row.row()
        sub.alignment = "RIGHT"
        sub.label(text=f"×{item.count}" if item.count > 1 else "")
        sub.label(text=item.groups)


class FRESING_PT_find(_Panel, bpy.types.Panel):
    bl_label = "Find & sort parts"
    bl_parent_id = "FRESING_PT_looks"

    def draw_header(self, context):
        self.layout.label(icon="VIEWZOOM")

    def draw_header_preset(self, context):
        s = context.scene.fresing
        if s.find_text.strip():
            header_status(self.layout, f"{len(s.found)} found")
        elif s.unmatched:
            header_status(self.layout, f"{s.unmatched} unsorted", alert=True)

    def draw(self, context):
        from . import finder
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        if s.unmatched:
            words = finder.suggestions(scene)
            if words:
                layout.label(text="Common words in unsorted parts:", icon="LIGHT")
                grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
                for w, n in words:
                    grid.operator("fresing.find_word", text=f"{w}  {n}").word = w
                gap(layout)
        steps(layout, context, ["Type a word of the part name (all words must fit; * = any text)",
                                "Tick the parts you want",
                                "Put them in a group. 'Make it a rule' sorts them in new revisions too"],
              key="fr_how_find", used=not s.unmatched)
        layout.prop(s, "find_text", text="", icon="VIEWZOOM", placeholder="e.g. seal, profile 40x40, M6*20")
        sub_row = finder.scope_row(s)
        if sub_row is not None and sub_row.depth > 0:
            layout.prop(s, "find_in_selected", text=f"Only inside {sub_row.label}")
        else:
            row = layout.row()
            row.active = False
            row.prop(s, "find_in_selected", text="Only inside a subassembly")
        if not s.find_text.strip():
            return
        if not s.found:
            hint(layout, context, "Nothing found")
            return
        total = sum(it.count for it in s.found)
        ticked = sum(it.count for it in s.found if it.use)
        layout.label(text=f"{plural(len(s.found), 'name')}, {plural(total, 'part')} · {ticked} ticked",
                     icon="CHECKBOX_HLT")
        row = layout.row()
        row.template_list("FRESING_UL_found", "", s, "found", s, "found_index", rows=list_rows(len(s.found), 3, 10))
        col = row.column(align=True)
        col.operator("fresing.find_tick", text="", icon="CHECKBOX_HLT").tick = True
        col.operator("fresing.find_tick", text="", icon="CHECKBOX_DEHLT").tick = False
        layout.operator("fresing.find_select", text="Select the ticked parts in the view",
                        icon="RESTRICT_SELECT_OFF")
        gap(layout)
        name = finder.group_name_for(s.find_text)
        if len(name) > 14:                         # the button stays readable at the default width
            big(layout, "fresing.find_new_group", "Put ticked in a new group", "ADD")
            hint(layout, context, f"It is called '{name}'.")
        else:
            big(layout, "fresing.find_new_group", f"Put ticked in new group '{name}'", "ADD")
        layout.operator_menu_enum("fresing.find_assign", "group", text="Put ticked in a group…", icon="IMPORT")
        if 0 <= s.groups_index < len(s.groups):
            layout.operator("fresing.find_rule", text=f"Make it a rule → {s.groups[s.groups_index].name}",
                            icon="FILTER")


class FRESING_PT_rules(_Panel, bpy.types.Panel):
    bl_label = "Sorting rules"
    bl_parent_id = "FRESING_PT_looks"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="FILTER")

    def draw_header_preset(self, context):
        from . import rule_sets
        if rule_sets.is_changed(context.scene.fresing):
            header_status(self.layout, "changed", alert=True)
        else:
            header_status(self.layout, plural(len(context.scene.fresing.rules), "rule"))

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, f"The rules of rule set '{s.rule_set or 'Standard'}' in this project. Checked from "
                              "the top; the first rule that fits a part decides its group.")
        row = layout.row()
        row.template_list("FRESING_UL_rules", "", s, "rules", s, "rules_index", rows=list_rows(len(s.rules), 4, 8))
        col = row.column(align=True)
        col.operator("fresing.rule_add", text="", icon="ADD")
        col.operator("fresing.rule_remove", text="", icon="REMOVE")
        col.separator()
        col.operator("fresing.rule_move", text="", icon="TRIA_UP").direction = "UP"
        col.operator("fresing.rule_move", text="", icon="TRIA_DOWN").direction = "DOWN"
        if 0 <= s.rules_index < len(s.rules):
            r = s.rules[s.rules_index]
            box = layout.box()
            box.label(text="If")
            row = box.row(align=True)
            row.prop(r, "field", text="")
            row.prop(r, "op", text="")
            if r.op not in ("any", "none"):
                box.prop(r, "value", text="")
            col = split_props(box)
            col.prop(r, "target", text="Group")
            col.prop(r, "note", text="Note")
        gap(layout)
        col = layout.column(align=True)
        col.operator("fresing.rule_add", text="Add from the clicked part", icon="EYEDROPPER").from_selection = True
        col.operator("fresing.rules_reset", text="Back to the defaults", icon="LOOP_BACK")


class FRESING_PT_schemes(_Panel, bpy.types.Panel):
    bl_label = "Paint schemes & templates"
    bl_parent_id = "FRESING_PT_looks"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="COLOR")

    def draw_header_preset(self, context):
        n = len(context.scene.fresing.schemes)
        if n:
            header_status(self.layout, plural(n, "scheme"))

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        wrap(layout, context, "Paint schemes: all group colours at once", icon="COLOR")
        row = layout.row()
        row.template_list("FRESING_UL_schemes", "", s, "schemes", s, "schemes_index",
                          rows=list_rows(len(s.schemes), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.scheme_save", text="", icon="ADD")
        col.operator("fresing.scheme_remove", text="", icon="REMOVE")
        layout.operator("fresing.scheme_from_ral", text="New scheme from RAL numbers…", icon="ADD")   # task 0517 (S5)
        gap(layout, line=True)
        layout.label(text="Templates", icon="FILE_BLANK")
        hint(layout, context, "A template keeps the rule set, paint schemes and background for the next project.")
        row = layout.row(align=True)
        row.operator("fresing.template_import", text="Load", icon="FILE_FOLDER")
        row.operator("fresing.template_export", text="Save", icon="FILE_TICK")
        row.operator("fresing.template_from_library", text="Library", icon="ASSET_MANAGER")


# =============================================================================
# 5 Scene & Render
# =============================================================================


class FRESING_PT_scene(_Panel, bpy.types.Panel):
    bl_label = "5  Scene & Render"
    bl_order = 4

    @classmethod
    def poll(cls, context):
        from . import surroundings_first as SF        # task 0746
        return SF.has(context.scene, SF.ANYTHING)

    def draw_header(self, context):
        self.layout.label(icon="RENDER_STILL")

    def draw_header_preset(self, context):
        kind = env.KIND.get(context.scene.fresing.background)
        if kind is not None:
            header_status(self.layout, env.SHORT.get(kind.id, kind.label), limit=12)

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        bg = s.background
        offshore = bg in env.SEA_KINDS
        hall = bg in env.HALL_KINDS
        stand = bg == "SHOWROOM"                            # task 0643

        # -- a ready-made look first: it sets the background, the light and the floor below
        layout.label(text="Light look", icon="LIGHT")
        grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for look, (label, icon, _tip) in studio.LOOKS.items():
            grid.operator("fresing.light_look", text=label, icon=icon,
                          depress=studio.look_matches(look, s)).look = look
        from ..core import sales as _sales                   # task 0517 (S4): weather + light + a fitted camera
        from . import sales as _sales_b
        layout.label(text="Brochure picture", icon="IMAGE_DATA")
        grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for bid in _sales.BROCHURE_ORDER:
            grid.operator("fresing.brochure", text=_sales.BROCHURES[bid].label,
                          depress=_sales_b.brochure_matches(context.scene, bid)).preset = bid
        from . import lock as _lock
        if _lock.ON[0] and _lock.scene_locked(context):    # task 0518: the whole Client view says it, the panel stays still
            hint(layout, context, _lock.LOOKS_NOTE)
        from .ops_scene import draw_start_scene             # Build puts the start scene's light back (task 0452)
        from .states import LOOK_KEYS
        draw_start_scene(layout, context, list(LOOK_KEYS))
        gap(layout)

        # -- where the machine stands (choice first, then its settings)
        layout.label(text="Background & surroundings", icon="WORLD")
        from . import ui_asset_picker                       # task 0508: Factory, Sea, Quay + the last used; More…
        ui_asset_picker.draw_strip(layout, context, "environment")
        col = split_props(layout)
        col.prop(s, "background", text="Background")
        from .ops_scene import draw_start_scene             # ... and its background (task 0452)
        draw_start_scene(col, context, ["background"])
        if bg == "COLOR":
            col.prop(s, "background_color", text="Colour")
        elif bg == "HDRI":
            row = col.row(align=True)
            row.prop(s, "hdri_path", text="Photo")
            row.operator("fresing.pick_hdri", text="", icon="ASSET_MANAGER").target = "BACKGROUND"
            row.operator("fresing.library_add_own", text="", icon="ADD")     # task 0507: + Add my own…
            col.prop(s, "photo_ground", text="Stand on its ground")
            if s.photo_ground:
                col.prop(s, "photo_height", text="Photo taken at")
            if not s.hdri_path:
                wrap(layout, context, "Pick a 360° photo with the library button next to 'Photo'.", icon="INFO")
                layout.operator("wm.url_open", text="How to get free 360° photos", icon="URL").url = PHOTOS_URL
        if offshore:                                      # task 0402: Ocean type, Simple, More, presets
            from . import ui_sea
            ui_sea.draw(layout, col, context, s, bg)
        if bg == env.CRANE_HALL:                          # task 0639d
            row = col.split(factor=0.22, align=True)      # (more room than Detail's row: "Small workshop" whole)
            row.use_property_split = False
            row.alignment = "RIGHT"
            row.label(text="Size")
            row = row.row(align=True)
            row.prop(s, "env_workshop_size", expand=True)
        if bg in env.BUILT:
            row = col.row(align=True)
            row.prop(s, "env_detail", text="Detail", expand=True)
        if bg in ("SKY", "HDRI", "DECK", "QUAY") and not (bg == "HDRI" and s.hdri_path):
            row = col.row(align=True)                     # task 0638: a real place outdoors, or the plain shapes
            row.prop(s, "env_look", text="Look", expand=True)
        from . import ship as _ship
        if _ship.shown(s):                                # task 0837b: her paint and set-up
            _ship.draw(layout, col, context, s)
            col = split_props(layout)
        crane_hall = bg == env.CRANE_HALL
        if hall or crane_hall:                            # task 0637: a floor that is worked on, or as new
            row = col.row(align=True)
            row.prop(s, "env_floor", text="Floor", expand=True)
        if crane_hall:                                    # task 0639c: what the hall is, and where to change it
            from . import bg_workshop
            hint(layout, context, bg_workshop.line(context.scene) or "The hall is made with the surroundings.")
            layout.operator("fresing.maker", text="Change in the Surroundings maker…", icon="MOD_BUILD").tab = "WORKSHOP"
            col = split_props(layout)
        if stand:                                         # task 0643: how it looks, whose colours, what stands on it
            from . import showroom_looks
            col.prop(s, "env_stand_style", text="Style")
            row = col.split(factor=0.4, align=True)
            left = row.row()
            left.alignment = "RIGHT"
            left.label(text="Brand kit")
            row.operator_menu_enum("fresing.stand_kit", "pick", text=showroom_looks.label(context.scene), icon="COLOR")
            col.prop(s, "env_stand_things", text="Things around")
            words = showroom_looks.note(context.scene)
            if words:
                hint(layout, context, words)

        from . import ui_place_sun                          # task 0863e: the real sun for a place and a date
        ui_place_sun.draw(layout, context)

        # -- light
        gap(layout)
        layout.label(text="Light", icon="LIGHT_SUN")
        col = split_props(layout)
        if bg in ("COLOR", "TRANSPARENT") or hall or stand:
            col.prop(s, "lighting", text="Light")
            if s.lighting == "HDRI":
                row = col.row(align=True)
                row.prop(s, "light_hdri_path", text="Light photo")
                row.operator("fresing.pick_hdri", text="", icon="ASSET_MANAGER").target = "LIGHT"
        light = effective_lighting(s)
        sky = light == "SKY"
        overcast = sky and s.sky_weather == "OVERCAST"
        from . import weather as weather_mod
        timed = sky and weather_mod.sky_on(context.scene)      # task 0109: the clock sets the sun and the clouds
        if sky and not timed:
            row = col.row(align=True)
            row.prop(s, "sky_weather", text="Weather", expand=True)
            if not overcast:
                UF.prop(col, s, "sun_elevation", text="Sun height")
        if timed:
            pass
        elif not overcast:                     # an overcast sky looks the same from every side
            UF.prop(col, s, "light_rotation",
                    text="Turn sun" if sky else ("Turn photo" if bg == "HDRI" else "Turn light"))
        col.prop(s, "light_strength", text="Brightness")
        col.prop(s, "exposure", text="Exposure")
        col.prop(s, "true_colours")                         # task 0855a
        if timed:
            wrap(layout, context, f"The sun, the sky and the clouds follow {where('weather')}: "
                 + weather_mod.header(context.scene) + ".", icon="INFO")
        else:
            wrap(layout, context, studio.light_words(light, s.sky_weather, s.light_rotation, s.light_strength,
                                                     s.sun_elevation), icon="INFO")

        # -- floor (the surroundings and the photo's ground bring their own)
        from . import surroundings as _sur
        ground = _sur.wanted(s) == "GROUND"                 # task 0638: the open ground is the floor
        own_floor = bg in env.BUILT or (bg == "HDRI" and s.photo_ground) or ground
        gap(layout)
        if not own_floor:
            col = split_props(layout)
            col.prop(s, "floor", text="Floor")
            if s.floor == "VISIBLE":
                col.prop(s, "floor_use_own_color", text="Own colour")
                if s.floor_use_own_color:
                    col.prop(s, "floor_color", text="Floor colour")
            if s.floor != "NONE":
                col.prop(s, "floor_offset", text="Gap")
        else:
            body = fold(layout, "fr_scene_more", "More", "PREFERENCES")
            if body:
                col = split_props(body)
                col.prop(s, "floor_offset", text="Floor lower by")
                if bg == "QUAY" and s.env_look == "REAL":  # task 0815
                    col.prop(s, "env_things", text="Things around")
                if bg in env.BUILT or ground:
                    col.prop(s, "env_show_in_view", text="Show in the view")
                body.operator("fresing.env_place", icon="IMPORT")
            if (bg in env.BUILT or ground) and surroundings_misfit(context.scene):
                wrap(layout, context, "The model you added sticks out of the surroundings. "
                     "Fit them to everything with the button below.", icon="ERROR")
                layout.operator("fresing.env_place", icon="IMPORT")


def _client_locked(context) -> bool:
    from . import lock
    return bool(lock.ON[0])


def _shows(context, fid: str) -> bool:
    """Does the project's workspace show this function (core/functions.py id)? For a setting that belongs to
    another kind of work than the rest of its panel."""
    from . import workspaces
    return workspaces.shows(context.scene, fid)


def surroundings_misfit(scene) -> bool:
    from . import surroundings
    return surroundings.misfit(scene)


def effective_lighting(s) -> str:
    """What really lights the machine: the photo, the sky (also on the sea) or the Light choice."""
    if s.background == "HDRI":
        return "HDRI"
    if s.background == "SKY" or s.background in env.SKY_LIT:
        return "SKY"
    return s.lighting


VIEW_ICONS = {"ISOMETRIC": "VIEW_ORTHO", "FRONT": "AXIS_FRONT", "SIDE": "AXIS_SIDE", "TOP": "AXIS_TOP",
              "LOW": "CON_CAMERASOLVER", "HIGH": "VIEW_CAMERA"}


CAMERA_ROWS = 5          # task 0851a: the camera list's height; more cameras scroll


class FRESING_UL_cameras(bpy.types.UIList):
    """Task 0767: the cameras of 5 Scene & Render > Camera – click one to look through it, double-click its name to
    rename it, X removes it."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        used = context.scene.camera == item
        row.prop(item, "fresing_camera_name", text="", emboss=False,
                 icon="RADIOBUT_ON" if used else "RADIOBUT_OFF")
        row.operator("fresing.camera_remove", text="", icon="X", emboss=False).name = item.name

    def filter_items(self, context, data, propname):
        objs = getattr(data, propname)
        flags = [self.bitflag_filter_item if (ob.type == "CAMERA" and ob.get("fr_camera")) else 0 for ob in objs]
        return flags, []


class FRESING_PT_camera(_Panel, bpy.types.Panel):
    bl_label = "Camera"
    bl_parent_id = "FRESING_PT_scene"

    def draw_header(self, context):
        self.layout.label(icon="CAMERA_DATA")

    def draw_header_preset(self, context):
        cam = context.scene.camera
        header_status(self.layout, cam.name if cam is not None else "none", alert=cam is None, limit=22)

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        cams = cameras.fr_cameras(scene)
        coll = bpy.data.collections.get(cameras.COLLECTION)
        if cams and coll is not None:                # task 0767: a list – click uses it, double-click renames it
            # task 0851a: one height, so a new camera never moves the buttons away from the mouse
            layout.template_list("FRESING_UL_cameras", "", coll, "objects", s, "cameras_index",
                                 rows=CAMERA_ROWS, maxrows=CAMERA_ROWS)
        else:
            box = layout.box().column(align=True)
            hint(box, context, "No camera yet: add one below")
            for _row in range(CAMERA_ROWS - 1):
                box.label(text="")
        from . import shot_proposals                 # task 0784: three cameras by the app's shot rules
        shot_proposals.draw(layout, context)

        # -- a new camera: what it frames first, then the view buttons
        gap(layout)
        layout.label(text="Add a camera", icon="ADD")
        row = layout.row(align=True)                 # full width: the choices are never cut off
        row.prop(s, "view_frame", expand=True)
        split_props(layout).prop(s, "view_space", text="Space around")
        grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for view in cameras.STANDARD_VIEWS:
            grid.operator("fresing.camera_add", text=cameras.VIEWS[view][0], icon=VIEW_ICONS.get(view, "VIEW_CAMERA")
                          ).view = view
        row = layout.row(align=True)
        split = row.split(factor=0.66, align=True)
        split.operator("fresing.camera_add", text="Where I look now", icon="HIDE_OFF").view = "VIEW"
        split.operator_menu_enum("fresing.camera_add", "view", text="More")

        cam = scene.camera
        if cam is None or cam.type != "CAMERA":
            return
        # -- the active camera
        gap(layout, line=True)
        wrap(layout, context, f"Active: {cam.name}", icon="VIEW_CAMERA")
        layout.operator("fresing.camera_fit", text="Fit to the picture", icon="FULLSCREEN_ENTER")
        col = split_props(layout)
        if cam.data.type == "PERSP":
            col.prop(s, "camera_lens", text="Lens (mm)")
        if not cameras.can_blur(cam):
            wrap(layout, context, "No background blur in a view without perspective (Isometric).", icon="INFO")
            return
        gap(layout)
        layout.label(text="Background blur")
        row = layout.row(align=True)
        row.prop(s, "camera_blur", expand=True)
        if cameras.blur_level(cam) != "NONE":
            row = layout.row(align=True)
            split = row.split(factor=0.34, align=True)
            split.label(text="Sharp at")
            sub = split.row(align=True)
            sub.label(text=cameras.focus_label(cam), icon="PIVOT_CURSOR")
            sub.operator("fresing.focus_pick", text="", icon="EYEDROPPER")
            if cameras.focus_marker(cam) is not None:
                sub.operator("fresing.focus_clear", text="", icon="X")


_DETAIL_LABEL = {"AUTO": "auto", "DETAILED": "always detailed", "LIGHT": "always light"}


class FRESING_PT_props(_Panel, bpy.types.Panel):
    bl_label = "Props for scale"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="COMMUNITY")

    def draw_header_preset(self, context):
        from . import surroundings
        n = len(surroundings.props(context.scene))
        if n:
            header_status(self.layout, f"{n} shown" if context.scene.fresing.props_visible else f"{n} hidden")

    def draw(self, context):
        from . import surroundings
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, "Things everyone knows the size of, next to the machine. Click to add one:")
        from . import ui_asset_picker                       # task 0508: the last used props + More… (the Assets window)
        ui_asset_picker.draw_strip(layout, context, "prop")
        grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        icons = {"PERSON": "USER", "CONTAINER": "PACKAGE", "PALLET": "MESH_GRID", "BARRIER": "CON_TRACKTO",
                 "IBC": "MESH_CUBE", "GAS_RACK": "MOD_ARRAY", "TOOL_TROLLEY": "TOOL_SETTINGS",
                 "SPEED_BUMP": "SPHERECURVE", "KERB": "SNAP_EDGE", "LAMP_MAST": "LIGHT_SPOT"}
        for kind, (label, _desc) in env.PROPS.items():
            grid.operator("fresing.prop_add", text=label, icon=icons.get(kind, "ADD")).kind = kind
        from . import keep_open                             # task 0927: one after another, each where you click
        keep_open.tick(layout)
        if surroundings.props(context.scene):
            gap(layout)
            hint(layout, context, "Move a prop: click it in the view and drag the arrows (or press G).")
            row = layout.row(align=True)
            row.prop(s, "props_visible", text="Show props", toggle=True,
                     icon="HIDE_OFF" if s.props_visible else "HIDE_ON")
            row.operator("fresing.props_remove", text="Remove all", icon="TRASH")
            ob = context.active_object
            if ob is not None and ob.get(surroundings.PROP_TAG) == "PERSON" and hasattr(ob, "fresing_person"):
                person = ob.fresing_person         # task 0155: the selected person's pose and clothes
                box = layout.box()
                box.label(text=f"Selected person: {ob.name}", icon="USER")
                col = box.column(align=True)
                col.prop(person, "pose")
                col.prop(person, "height_choice")
                col.prop(person, "outfit")
                row = box.row(align=True)
                row.prop(person, "helmet", toggle=True)
                row.prop(person, "gloves", toggle=True)
                row.prop(person, "look")
            else:
                hint(layout, context, "Click a person in the view to choose its pose, height and clothes.")
            gap(layout)
            body = fold(layout, "fresing_props_detail", f"Detail: {_DETAIL_LABEL.get(s.props_detail, '')}",
                        "MOD_DECIM")
            if body is not None:
                body.prop(s, "props_detail", text="")
                if s.props_detail == "AUTO":
                    UF.prop(body, s, "props_far")
                from . import ui_close_up                  # task 0918: this one thing's own level
                ui_close_up.draw_thing(body, context)


class FRESING_PT_output(_Panel, bpy.types.Panel):
    bl_label = "Image size & render"
    bl_parent_id = "FRESING_PT_scene"

    def draw_header(self, context):
        self.layout.label(icon="IMAGE_DATA")

    def draw_header_preset(self, context):
        s = context.scene.fresing
        size = presets.compute(s.out_format, s.out_resolution, s.out_orientation, int(s.out_dpi),
                               s.out_bleed_mm if s.out_use_bleed else 0.0, s.out_custom_w, s.out_custom_h)
        header_status(self.layout, f"{size.width} × {size.height}")

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        col = split_props(layout)
        col.prop(s, "out_format", text="Format")
        kind = presets.FORMATS.get(s.out_format, {}).get("kind")
        if kind == "screen":
            col.prop(s, "out_resolution", text="Size")
            col.prop(s, "out_orientation", text="Orientation")
        elif kind == "paper":
            col.prop(s, "out_dpi", text="Resolution")
            col.prop(s, "out_orientation", text="Orientation")
            col.prop(s, "out_use_bleed", text="Bleed")
            if s.out_use_bleed:
                UF.prop(col, s, "out_bleed_mm", text="Bleed")
        else:
            col.prop(s, "out_custom_w", text="Width")
            col.prop(s, "out_custom_h", text="Height")
        size = presets.compute(s.out_format, s.out_resolution, s.out_orientation, int(s.out_dpi),
                               s.out_bleed_mm if s.out_use_bleed else 0.0, s.out_custom_w, s.out_custom_h)
        col.prop(s, "quality", text="Quality")
        col.prop(s, "round_edges")                     # task 0855b: always there, so nothing below moves
        from . import render                           # task 0444: the line names the size that is saved
        layout.label(text=render.size_line(s, size), icon="IMAGE_DATA")

        gap(layout)                         # task 0278: Live preview is on the left panel only (top left)
        primary(layout, "fresing.render", "Render image", "RENDER_STILL")
        from . import last_picture
        note = last_picture.note(context.scene)          # task 0334: the render's message beside its button
        if note:
            if note.startswith("Not saved"):             # task 0822: a problem, and what helps
                wrap(layout, context, note, icon="ERROR", alert=True)
            else:
                hint(layout, context, note)
        if last_picture.can_save(context.scene):
            layout.operator("fresing.save_picture", text="Save picture…", icon="FILE_TICK")
        from . import render_pace                         # task 0567: waiting for the graphics card to cool
        if render_pace.waiting_for_cool():
            layout.operator("fresing.render_wait_cancel", icon="CANCEL")
        last = last_picture.path(context.scene)
        if last:
            box = layout.box()
            box.label(text=os.path.basename(last), icon="CHECKMARK")
            row = box.row(align=True)
            row.operator("fresing.open_file", text="Open", icon="IMAGE").path = last
            row.operator("fresing.show_in_folder", text="Show in folder", icon="FILE_FOLDER").path = last

        gap(layout)
        from . import ui_close_up                         # task 0918
        ui_close_up.draw(layout, context)
        body = fold(layout, "fr_output_more", "Files & graphics card")
        if body:
            col = split_props(body)
            col.prop(s, "out_file_type", text="File")
            from . import ui_locations
            ui_locations.draw_save_to(body, context, context.scene)
            col = split_props(body)
            col.prop(s, "out_folder", text="Own folder")
            col.prop(s, "use_gpu", text="Graphics card")
            hint(body, context, "Save to: the export places of Fresing Settings > Exports. An own folder wins over it. "
                                + last_picture.folders_line(context.scene))
            body.operator("fresing.open_folder", text="Show in folder", icon="FILE_FOLDER")


class FRESING_PT_turntable(_Panel, bpy.types.Panel):
    bl_label = "Turntable video"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="FILE_MOVIE")

    def draw_header_preset(self, context):
        from . import turntable
        a = turntable.find_animation(context.scene)
        job = None if a is None else next((j for j in reversed(context.scene.fresing.queue)
                                           if j.animation == a.name), None)
        if job is not None and job.status in ("WAITING", "RUNNING"):
            header_status(self.layout, "in the queue")
        else:
            header_status(self.layout, f"{context.scene.fresing.turntable_seconds:g} s")

    def draw(self, context):
        from . import turntable
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        hint(layout, context, "A video of the camera going once round the machine, as it looks now. "
                              "The video loops: its end joins its start.")
        col = split_props(layout)
        col.prop(s, "turntable_seconds", text="Length (s)")
        row = col.row(align=True)
        row.prop(s, "turntable_height", text="Camera height", expand=True)
        col.prop(s, "turntable_quality", text="Quality")
        row = col.row(align=True)                       # task 0480f: an exploded view all the way round (one row)
        row.prop_search(s, "turntable_xview", s, "exploded_views", text="Exploded view", icon="FULLSCREEN_ENTER")
        sub = row.row(align=True)
        sub.active = bool(s.turntable_xview)
        sub.ui_units_x = 3.2
        sub.prop(s, "turntable_xview_shown", text="")
        a = turntable.find_animation(scene)
        fps = int(a.fps) if a is not None else 25
        frames = studio.turntable_timing(s.turntable_seconds, fps)[0]
        layout.label(text=f"{frames} frames ({fps} per second)", icon="RENDER_ANIMATION")
        note = turntable.slow_note(s)
        if note:
            box = layout.box()
            wrap(box, context, note + ".", icon="INFO", inset=12)
            if s.env_detail == "DETAILED":
                box.operator("fresing.env_simple", icon="MOD_DECIM")
        gap(layout)
        big(layout, "fresing.turntable", "Make turntable video", "FILE_MOVIE", BIG)
        from . import estimate as _est, ui_video            # task 0566: the Time test, as 6 Animation's
        fmt = a.out_format if a is not None else "presentation"
        res = a.out_resolution if a is not None else "hd"
        w, h = _est._video_size(fmt, res)
        ui_video.draw_output_time_test(layout, context, a, "TURNTABLE", (s.turntable_quality, w, h, frames))
        if a is not None:
            job = next((j for j in reversed(s.queue) if j.animation == a.name), None)
            if job is not None:
                state = {"WAITING": "waiting in the queue", "RUNNING": f"rendering, {job.progress:.0f}%",
                         "DONE": "done", "FAILED": "failed", "STOPPED": "stopped"}.get(job.status, job.status)
                wrap(layout, context, f"Last turntable: {state} (7 Render queue).",
                     icon="CHECKMARK" if job.status == "DONE" else "TIME", alert=job.status == "FAILED")
            wrap(layout, context, f"Size, shape and file: 6 Animation, '{a.name}'; then Make turntable "
                                  "video again.")


CLASSES = (
    FRESING_UL_tree, FRESING_UL_groups, FRESING_UL_rules, FRESING_UL_schemes, FRESING_UL_visibility,
    FRESING_UL_found, FRESING_UL_cameras,
    FRESING_PT_import, FRESING_PT_structure, FRESING_PT_cleanup, FRESING_PT_visibility, FRESING_PT_looks,
    FRESING_PT_faces, FRESING_PT_find, FRESING_PT_rules, FRESING_PT_schemes, FRESING_PT_scene, FRESING_PT_camera,
    FRESING_PT_props, FRESING_PT_output, FRESING_PT_turntable,
)
