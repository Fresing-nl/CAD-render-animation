"""The asset picker's tabs Environments, 360° photos and Props, and the picture strips in the panels (task 0508).

The window is 0273's Materials window, grown (``ui_material_picker.draw_window`` draws the tab row and hands the three
new tabs here). Three columns as on the Materials tab: **Source** (All, Fresing, the online sources once their task is
in, each library by address, Company, each Department, Mine), **Show** All / On this PC and **+ Add my own…** on the
left; the search and the pictures – each with its source, its licence badge (FAL, CC0, RF, own, ?) and a download mark
when it is not on this PC – in the middle; the picked item large on the right with its facts, **Use** and **Keep…**.

Nothing here walks the scene's objects (owner 1 Dec: big models): the items come from the sources' own reads.
"""

from __future__ import annotations

import os
import time

import bpy

from ..core import asset_picker as AP
from ..core import libraries as core
from . import libraries, material_picker as MP, ui

_ITEMS: dict = {}                     # Blender keeps only references to enum item strings: the lists live here
PAGE = 60                             # task 0704 (owner 0668 choice 4): about this many pictures a page – a source is
                                      # asked only for the pictures of the page drawn (ambientCG: one person's server)
_PAGES: dict = {}                     # tab -> {"sig": its filters, "first": the first item shown, "n", "per"}
_USED: dict = {"time": -1e9, "data": None}
USED_TTL = 2.0
STRIP_SIZE = 2.6


# ---------------------------------------------------------------------------------------------- items and pictures


def _online() -> bool:
    from . import asset_sources
    return asset_sources.online()


def kind_of(st) -> str:
    return AP.KIND_OF_TAB.get(getattr(st, "tab", "MATERIALS"), "material")


def all_items(kind: str) -> list:
    from . import ops_asset_picker
    got = libraries.items(kind)
    for it in got:
        ops_asset_picker.SEEN[it.key] = it
    return got


def visible(context, st) -> list:
    return AP.filter_items(all_items(kind_of(st)), st.asset_search, st.asset_source or AP.ALL,
                           st.asset_show == "ON_PC")


_ICON_VALUES: dict = {}


def builtin_icon(name: str) -> int:
    """The number of one of Blender's own icons (``template_icon`` draws it large)."""
    if name not in _ICON_VALUES:
        try:
            items = bpy.types.UILayout.bl_rna.functions["prop"].parameters["icon"].enum_items
            _ICON_VALUES[name] = items[name].value if name in items else items["QUESTION"].value
        except Exception:  # noqa: BLE001
            _ICON_VALUES[name] = 0
    return _ICON_VALUES[name]


def picture_icon(item) -> int:
    """The item's picture as an icon (loaded once per file, by Blender's own preview loader); Fresing's own
    environments and props without a pack picture: their drawing (``asset_pictures``, Blender's icon while it is
    made); else the item's icon."""
    pic = libraries.picture_of(item)
    if pic and os.path.isfile(pic):
        pc = MP.previews()
        key = "asset:" + pic
        try:
            if key not in pc:
                pc.load(key, pic, "IMAGE")
            return pc[key].icon_id
        except Exception:  # noqa: BLE001 - a picture Blender cannot read: the icon instead
            pass
    if item.kind == "vehicle" and item.code:     # task 0883m: as on the vehicle page
        from . import ops_truck_page, vehicle_pictures
        sp = ops_truck_page.of_code(item.code)
        icon = vehicle_pictures.icon_id(sp) if sp is not None else 0
        return icon or builtin_icon(item.icon)
    if item.code and (item.builtin and item.kind in ("environment", "prop", "part") or item.code.startswith("own:")):
        from . import asset_pictures             # Fresing's own: a small drawing of the app's model, cached per PC
        icon = asset_pictures.icon_id(item.kind, item.code)
        if icon:
            return icon
    return builtin_icon(item.icon)


def source_items(context) -> list:
    st = getattr(getattr(context, "window_manager", None), "fresing_matpick", None) if context is not None else None
    kind = kind_of(st) if st is not None else "environment"
    try:
        items = all_items(kind)
        libs = [x["name"] for x in libraries.libraries_now() if x["on"]]
        depts = []
        for it in items:
            if it.source == "department" and it.source_label not in depts:
                depts.append(it.source_label)
        shown = libraries.picker_sources()
        if kind in ("part", "vehicle"):                # task 0859i: the library and what was kept from it; no online source has parts
            words = {"mine": "My own"}
            shown, libs = [(k, words.get(k, w)) for k, w in shown if k == "pack" or k in AP.LEVEL_SOURCES], []
        rows = AP.source_rows(items, shown, libs, depts)
    except Exception as exc:  # noqa: BLE001 - never break the window
        print("Fresing Render: the asset sources were not listed:", exc)
        rows = [(AP.ALL, "All", 0)]
    icons = {"pack": "SHADING_TEXTURE", "company": "COMMUNITY", "department": "USER", "mine": "HOME"}
    lst = []
    for i, (value, label, n) in enumerate(rows):
        icon = icons.get(value.split(":")[0], "URL" if value.startswith("address:") else
                         "WORLD" if value == AP.ALL else "URL")
        lst.append((value, f"{label}  {n}" if value != AP.ALL else f"All  {n}", f"Only items from: {label}"
                    if value != AP.ALL else "Items from every source", icon, i))
    key = tuple(x[1] for x in lst)
    _ITEMS["source"] = _ITEMS.get(key) or lst
    _ITEMS[key] = _ITEMS["source"]
    return _ITEMS["source"]


def last_used(kind: str) -> list:
    now = time.monotonic()
    if _USED["data"] is None or now - _USED["time"] > USED_TTL:
        _USED["data"] = libraries.state() if libraries.usable() else core.empty()
        _USED["time"] = now
    return core.last_used(_USED["data"], kind)


def forget_used() -> None:
    _USED["data"] = None


def use_op(item) -> str:
    return {"hdri": "fresing.asset_use_photo", "part": "fresing.part_use", "vehicle": "fresing.veh_asset_use"}.get(item.kind, "fresing.asset_use")


# ---------------------------------------------------------------------------------------------- the window's tabs


def _sources(col, context, st, kind: str) -> None:
    col.label(text="Find", icon="VIEWZOOM")
    col.prop(st, "asset_search", text="", icon="VIEWZOOM")
    ui.gap(col)
    col.label(text="Source")
    col.prop(st, "asset_source", expand=True)
    libraries.draw_extras(col, context)           # a source's own line (task 0511: Blendkit Get… / Open)
    ui.gap(col)
    col.label(text="Show")
    col.row(align=True).prop(st, "asset_show", expand=True)
    ui.gap(col)
    if kind in ("hdri", "environment", "prop"):
        col.operator("fresing.library_add_own", text="Add my own…", icon="ADD")
    col.operator("fresing.mat_refresh", text="Look in the folders again", icon="FILE_REFRESH")
    from . import asset_sources
    if asset_sources.local_busy():
        r = col.row()
        r.active = False
        r.label(text="Reading your folders…", icon="TIME")
    if not _online():
        ui.hint(col, context, "Offline: this PC only")


def _badge_row(cell, it) -> None:
    r = cell.row(align=True)
    r.active = False
    r.label(text=f"{it.source_label} · {it.badge}", icon="NONE" if it.on_pc else "IMPORT")


# ---------------------------------------------------------------------------------------------- a page at a time


def forget_pages() -> None:
    _PAGES.clear()


def page_span(n: int, first: int, per: int) -> tuple:
    """(start, end, page, pages) of the page that holds item ``first`` of ``n`` items, ``per`` a page (0-based)."""
    per = max(1, int(per))
    pages = max(1, -(-int(n) // per))
    page = min(max(0, int(first)) // per, pages - 1)
    start = page * per
    return start, min(int(n), start + per), page, pages


def per_page(columns: int) -> int:
    """About ``PAGE`` pictures, whole rows of ``columns``."""
    c = max(1, int(columns))
    return max(c, round(PAGE / c) * c)


def page_of(tab: str) -> tuple:
    """(the first item shown, how many items) of a tab's grid as last drawn."""
    rec = _PAGES.get(tab) or {}
    return rec.get("first", 0), rec.get("n", 0)


def paged(tab: str, sig, items: list, columns: int) -> tuple:
    """The page of ``items`` to draw: (items, start, end, page, pages). Other filters (``sig``) start at page 1;
    a list that grew or shrank keeps its page as far as it can."""
    rec = _PAGES.get(tab)
    if rec is None or rec.get("sig") != sig:
        rec = _PAGES[tab] = {"sig": sig, "first": 0}
    per = per_page(columns)
    start, end, page, pages = page_span(len(items), rec["first"], per)
    rec.update(first=start, n=len(items), per=per)
    return items[start:end], start, end, page, pages


def page_head(head, tab: str, start: int, end: int, n: int, page: int, pages: int, word: str, icon: str) -> None:
    """The grid's head row: how many (which of them on a page) and the page arrows – always drawn, so the row stays
    still (greyed with one page)."""
    text = ui.plural(n, word) if pages <= 1 else f"{start + 1}–{end} of {ui.plural(n, word)}"
    head.label(text=text, icon=icon)
    _arrows(head, tab, page, pages)


def _arrows(row, tab: str, page: int, pages: int) -> None:
    for step, icon in ((-1, "TRIA_LEFT"), (1, "TRIA_RIGHT")):
        b = row.row(align=True)
        b.enabled = 0 <= page + step < pages
        op = b.operator("fresing.asset_page", text="", icon=icon)
        op.tab, op.step = tab, step


def page_foot(col, tab: str, page: int, pages: int) -> None:
    """Under the pictures (only with more than one page: the end of the column): ◀ Page 2 of 14 ▶."""
    if pages <= 1:
        return
    row = col.row(align=True)
    row.alignment = "CENTER"
    for step, icon, text in ((-1, "TRIA_LEFT", ""), (0, "", f"Page {page + 1} of {pages}"), (1, "TRIA_RIGHT", "")):
        if step == 0:
            row.label(text=text)
            continue
        b = row.row(align=True)
        b.enabled = 0 <= page + step < pages
        op = b.operator("fresing.asset_page", text="", icon=icon)
        op.tab, op.step = tab, step


class FRESING_OT_asset_page(bpy.types.Operator):
    """Shows the next (or the previous) page of pictures. The window shows about 60 at a time and fetches only
    their pictures, so it opens quickly and asks the online sources for little"""

    bl_idname = "fresing.asset_page"
    bl_label = "Page"
    bl_options = {"INTERNAL"}
    fr_client_view = "pages through the Assets window's pictures; changes nothing in the project (task 0704)"

    tab: bpy.props.StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    step: bpy.props.IntProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return ("Shows the previous page of pictures" if properties.step < 0 else
                "Shows the next page of pictures") + ". The window shows about 60 at a time and fetches only their " \
            "pictures"

    def execute(self, context):
        rec = _PAGES.get(self.tab)
        if rec is None:
            return {"CANCELLED"}
        per = rec.get("per", PAGE)
        _s, _e, page, pages = page_span(rec.get("n", 0), rec.get("first", 0), per)
        new = min(max(page + self.step, 0), pages - 1)
        if new == page:
            return {"CANCELLED"}
        rec["first"] = new * per
        MP.redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_asset_page,)


def _vehicles_first(items, region, columns, size, scale):
    """Blender lays out even the cells outside the scrolled region. Estimate the rows in view,
    allowing for the tabs and page header, the name and badge. Other rows still get drawn."""
    from . import ops_truck_page, vehicle_pictures
    unit = 20 * scale
    row = (size + 3) * unit
    top = -region.view2d.region_to_view(0, region.height - 1)[1] - 3 * unit
    start = max(0, int(top // row)) * columns
    end = max(start + columns, (int((top + region.height) // row) + 1) * columns)
    vehicle_pictures.first(ops_truck_page.of_code(it.code) for it in items[start:end] if it.code)


def _grid(col, context, st, width: float, kind: str) -> None:
    items = visible(context, st)
    from . import ui_material_picker as UI
    from ..core import material_labels as ML2
    scale = context.preferences.system.ui_scale or 1.0
    n = ML2.columns_for(width, UI.columns_for(width, st.size, scale), scale)
    tab = getattr(st, "tab", kind)
    page_items, start, end, page, pages = paged(tab, (kind, st.asset_search, st.asset_source, st.asset_show),
                                                items, n)
    head = col.row(align=True)
    page_head(head, tab, start, end, len(items), page, pages, AP.KIND_WORDS[kind], "ASSET_MANAGER")
    head.prop(st, "size", text="Size", slider=True)
    if not items:
        from . import asset_sources
        if asset_sources.local_busy():
            ui.hint(col, context, "Reading your folders…")
        else:
            ui.hint(col, context, "Nothing fits: pick All on the left, or clear the search")
        return
    chars = ML2.chars_for(width, n, scale)
    labels = ML2.unique([it.name for it in page_items], chars)
    if kind == "vehicle":
        _vehicles_first(page_items, context.region, n, st.size, scale)
    grid = col.grid_flow(row_major=True, columns=n, even_columns=True, even_rows=False, align=False)
    for it, lines in zip(page_items, labels):              # task 0704: only this page's pictures are asked for
        cell = grid.column(align=True)
        cell.template_icon(icon_value=picture_icon(it), scale=st.size)
        UI.name_buttons(cell, "fresing.asset_pick", it.key, lines, it.key == st.asset_picked)
        _badge_row(cell, it)
    page_foot(col, tab, page, pages)


def _facts(col, context, it) -> None:
    from .ui_material_picker import _dwrap
    rows = [("Source", it.source_label), ("Licence", f"{it.licence} ({it.badge})" if it.badge != "?" else
                                          it.licence if it.licence != core.UNKNOWN else "not given"),
            ("Real size", AP.size_text(it.size_m) or "–"), ("May travel", it.may_travel),
            ("On this PC", AP.on_pc_text(it))]
    if it.author:
        rows.insert(2, ("Made by", it.author))
    for label, value in rows:
        _dwrap(col, context, f"{label}: {value}").active = label != "May travel" or it.may_travel != "no"
    if it.may_travel == "ask":
        _dwrap(col, context, "May travel: ask – its licence does not say whether it may go along in a project, a 3D "
                             "page or a Viewer file").active = False


def _details(col, context, st, kind: str) -> None:
    from . import ops_asset_picker
    from .ui_material_picker import _dwrap
    if kind in ("part", "prop"):                         # task 0927: what is placed one after another – first, so it never moves
        from . import keep_open
        keep_open.tick(col)
    it = ops_asset_picker.SEEN.get(st.asset_picked) if st.asset_picked else None
    if it is None or it.kind != kind:
        _dwrap(col, context, "Click a name to see it here; click it twice to use it").active = False
        _scale_line(col, context)
        return
    col.template_icon(icon_value=picture_icon(it), scale=9.0)
    _dwrap(col, context, it.name, icon="ASSET_MANAGER")
    if it.description:
        _dwrap(col, context, it.description).active = False
    _facts(col, context, it)
    if it.note:
        _dwrap(col, context, it.note, icon="INFO")
    libraries.draw_details(col, context, it)            # task 0509: a source's own rows (Poly Haven's resolution)
    dl = libraries.downloading(it.key)
    if dl is not None and dl.get("state") == "running":
        total = dl.get("total") or 0
        pct = f" {100 * dl['done'] // total} %" if total else ""
        _dwrap(col, context, f"Downloading…{pct}", icon="IMPORT")
    elif dl is not None and dl.get("error"):
        _dwrap(col, context, dl["error"], icon="ERROR", alert=True)
    elif dl is not None and dl.get("note"):              # task 0704: it came in after another project was opened
        _dwrap(col, context, dl["note"], icon="INFO")
    ui.gap(col)
    b = col.row()
    b.scale_y = 1.4
    offline_new = not it.on_pc and not _online()
    b.enabled = not offline_new and not (dl is not None and dl.get("state") == "running")
    if kind == "material":
        text = "Use for the group"
    elif kind in ("part", "vehicle"):
        text = "Put it in the view"
    else:
        text = "Use" if it.on_pc else "Download and use"
    b.operator(use_op(it), text=text, icon="CHECKMARK").key = it.key
    if offline_new:
        _dwrap(col, context, "Needs the internet: this PC is offline", icon="INFO")
    if it.source == "address" or (libraries.can_download(it.source) and not it.builtin):
        row = col.row(align=True)
        if it.on_pc:
            op = row.operator("fresing.library_keep", text="Keep…", icon="FILE_TICK")
            if it.source == "address":
                op.library, op.asset = it.library, it.name
            else:
                op.key = it.key                            # task 0509: an online source's item (Poly Haven)
        else:
            row.enabled = _online()
            row.operator("fresing.asset_download", text="Download", icon="IMPORT").key = it.key
    if it.file and os.path.exists(it.file):
        op = col.operator("fresing.show_in_folder", text="Show in folder", icon="FILE_FOLDER")
        op.path = it.file
    _scale_line(col, context)


def _scale_line(col, context) -> None:
    """The scale check of the prop just added (owner 0258: never scaled silently)."""
    from . import asset_use
    sc = asset_use.LAST.get("scale")
    if not sc:
        return
    from .ui_material_picker import _dwrap
    box = col.box()
    _dwrap(box, context, f"{sc['object']}: {sc['text']}", icon="ERROR")
    row = box.row(align=True)
    row.operator("fresing.asset_true_size", text="Make it 1:1", icon="CHECKMARK")
    row.operator("fresing.asset_scale_ok", text="Keep this size")


def draw_tab(layout, context, st, width: float) -> None:
    kind = kind_of(st)
    split = layout.split(factor=0.2)
    _sources(split.column(), context, st, kind)
    rest = split.split(factor=0.7)
    _grid(rest.column(), context, st, width * 0.8 * 0.7 - 20, kind)
    _details(rest.column(), context, st, kind)


# ---------------------------------------------------------------------------------------------- the panels' strips


def strip_items(kind: str, n: int = 5) -> list:
    """Layout 3: built-ins first, then the last used (``AP.strip``), ``n`` pictures. Environments: Factory hall · Open
    sea · Quayside (two of them when there are only 3 places and something was used); their strip also holds the last
    used 360° photos."""
    from . import asset_sources
    if kind == "environment":
        items = all_items("environment") + all_items("hdri")
        by_key = {it.key: it for it in items}
        from ..core import surroundings as env
        order = list(asset_sources.STRIP_ENVIRONMENTS) + [k for k in env.BUILT
                                                         if k not in asset_sources.STRIP_ENVIRONMENTS]
        builtins = [by_key[f"fresing:environment:{k}"] for k in order if f"fresing:environment:{k}" in by_key]
        used = [k for pair in zip(last_used("environment") + [""] * 10, last_used("hdri") + [""] * 10)
                for k in pair if k]
        return AP.strip(builtins, used, by_key, n=n, n_builtin=min(3, max(1, n - 1)))
    items = all_items(kind)
    by_key = {it.key: it for it in items}
    if kind == "part":                            # task 0859b: the last used, filled up with the ones everybody needs
        from ..core.part_hand import STARTERS
        keys = dict.fromkeys([*last_used(kind), *(f"fresing:part:{k}" for k in STARTERS)])
        return [by_key[k] for k in keys if k in by_key][:n]
    return AP.strip([], last_used(kind), by_key, n=n, n_builtin=0)


CELL_PX = 64                  # a strip cell is at least this wide (at UI scale 1): two lines of ~8 characters
CHAR_PX = 6.8                 # one character of a button's text, about (UI scale 1)


def strip_shape(width: float, scale: float) -> tuple:
    """(cells in the strip's row – the pictures and More… –, characters a name's line holds) for a panel ``width``
    px wide at UI ``scale``."""
    scale = scale or 1.0
    n = max(2, min(6, int(width / (scale * CELL_PX))))
    chars = int((width / n / scale - 12) / CHAR_PX)
    return n, max(3, chars)


def draw_strip(layout, context, kind: str, more_text: str = "More…") -> None:
    """Pictures as many as the panel's width takes (click = use), then More… (the window on its tab): ONE row, each
    name on two lines that fit (a built-in's short name; the button's tooltip has the whole name)."""
    region = getattr(context, "region", None)
    scale = context.preferences.system.ui_scale or 1.0
    width = (getattr(region, "width", 300) or 300) / 1.0
    n, chars = strip_shape(width, scale)
    try:
        items = strip_items(kind, n - 1)
    except Exception as exc:  # noqa: BLE001 - never break the panel
        print("Fresing Render: the picture strip was not drawn:", exc)
        items = []
    labels = [AP.strip_label(it, chars) for it in items]
    grid = layout.grid_flow(row_major=True, columns=n, even_columns=True, even_rows=False, align=True)
    for it, lines in zip(items, labels):
        cell = grid.column(align=True)
        cell.template_icon(icon_value=picture_icon(it), scale=STRIP_SIZE)
        names = cell.column(align=True)               # two lines that fit; the tooltip names the whole item
        for text in lines:
            if text:
                names.operator(use_op(it), text=text).key = it.key
            else:
                names.label(text="")                  # an empty line: the panel keeps its height
    cell = grid.column(align=True)
    tab = AP.TAB_OF["environment" if kind == "environment" else kind]
    big = cell.column(align=True)
    big.scale_y = STRIP_SIZE
    big.operator("fresing.materials", text="", icon="ASSET_MANAGER").tab = tab
    cell.operator("fresing.materials", text=more_text).tab = tab
