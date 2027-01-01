"""The Materials window's page and 3 Looks' short list (task 0273).

The window (``ops_material_picker.py``) is made like Fresing Settings: its page is ``FRESING_PT_materials_window`` in
the toolbar region of a copied 3D view (screen mark ``fr_materials``). Three columns: the filters, the pictures, the
picked material. The window's choices live on the window manager (``WindowManager.fresing_matpick``), never in a
project. Pictures are drawn with ``template_icon`` (an icon in a button stays 16 px in Blender 5.2.3, CLAUDE.md):
a picture with its name as the button under it.
"""

from __future__ import annotations

import time

import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty

from ..core import asset_picker as AP
from ..core import material_files as F
from ..core import look_adjust as LA
from ..core import material_labels as ML2
from ..core import materials_lib as ML
from . import material_picker as MP
from . import ui
from .ops_setup import MATERIALS_MARK

ALL = "ALL"
_ITEMS: dict = {}                 # Blender keeps only references to enum item strings: the lists live here


def _source_items(self, context):
    lst = [(ALL, "Everywhere", "Built-in materials, this project's, and every Materials folder", "WORLD", 0)]
    scene = getattr(context, "scene", None) if context is not None else None
    found = F.sources(MP.all_entries(scene)) if scene is not None and hasattr(scene, "fresing") else \
        [("Built-in", "builtin")]
    icons = {"builtin": "PACKAGE", "project": "FILE_BLEND", "company": "COMMUNITY", "department": "USER",
             "mine": "HOME"}
    for i, (badge, src) in enumerate(found, start=1):
        lst.append((badge, badge, f"Only materials from: {badge}", icons.get(src, "FILE_FOLDER"), i))
    key = tuple(x[0] for x in lst)
    _ITEMS["source"] = _ITEMS.get(key) or lst
    _ITEMS[key] = _ITEMS["source"]
    return _ITEMS["source"]


def _kind_items(self, context):
    if "kind" not in _ITEMS:
        _ITEMS["kind"] = [(ALL, "Any material", "Every kind of material", 0)] + \
            [(k, k, f"Only {k.lower()}", i) for i, k in enumerate(ML.KINDS, start=1)]
    return _ITEMS["kind"]


def _colour_items(self, context):
    if "colour" not in _ITEMS:
        _ITEMS["colour"] = [(ALL, "Any colour", "Every colour", 0)] + \
            [(k, ML.COLOUR_LABELS[k], "Materials that take the group's own colour (paints, coloured plastics)"
              if k == "any" else f"Only {ML.COLOUR_LABELS[k].lower()} materials", i)
             for i, k in enumerate(ML.COLOURS, start=1)]
    return _ITEMS["colour"]


def _look_items(self, context):
    if "look" not in _ITEMS:
        _ITEMS["look"] = [(ALL, "Any look", "Every look", 0)] + \
            [(k, ML.LOOK_LABELS[k], f"Only materials that look {ML.LOOK_LABELS[k].lower()}", i)
             for i, k in enumerate(ML.LOOKS, start=1)]
    return _ITEMS["look"]


def _redraw(self, context):
    MP.redraw()


def _asset_source_items(self, context):
    from . import ui_asset_picker
    return ui_asset_picker.source_items(context)


class FRMatPickState(bpy.types.PropertyGroup):
    """The Materials window's choices (task 0273): kept while the app runs, never saved with a project."""
    search: StringProperty(name="Search", options={"TEXTEDIT_UPDATE"}, update=_redraw,
                           description="Words in the material's name, description or tags, for example \"blue "
                                       "gloss\" or \"knurl\". Every word must be found")
    source: EnumProperty(name="Source", items=_source_items, update=_redraw,
                         description="Where the materials come from: built-in, this project, your company's or "
                                     "department's folders, your own (Fresing Settings > Locations > Materials)")
    kind: EnumProperty(name="Material", items=_kind_items, update=_redraw,
                       description="The kind of material: paint, steel, stainless, aluminium, plastic, rubber …")
    colour: EnumProperty(name="Colour", items=_colour_items, update=_redraw,
                         description="Its colour. 'Any colour (the group's)': paints and coloured plastics that take "
                                     "the colour you give the group")
    look: EnumProperty(name="Look", items=_look_items, update=_redraw,
                       description="How it looks: gloss, satin, matte, brushed, machined, textured, see-through …")
    size: FloatProperty(name="Picture size", default=4.0, min=2.5, max=8.0, step=50, precision=1, update=_redraw,
                        description="How large the pictures are drawn")
    picked: StringProperty(name="Picked", update=_redraw,
                           description="The material picked in the window (shown large on the right)")
    # task 0508: the window's tabs and the asset tabs' own choices (ui_asset_picker.py)
    tab: EnumProperty(name="Tab", items=[(t[0], t[2], d, t[3], i) for i, (t, d) in enumerate(zip(AP.TABS, (
        "Materials for the group picked in 3 Looks: built-in, the Fresing assets pack's, yours and your company's",
        "Places the machine stands in: built-in halls, sea and quay, and environments of your libraries",
        "360° photos as background and light: the Fresing assets pack's, your libraries' and your own",
        "Things everyone knows the size of, put beside the machine at their real size",
        "Beams, bolts, pipes, wheels, gears, drives: parts you put on the machine and resize by typing or pulling an "
        "arrow",
        "Vehicles you put together and saved, first, then ready ones that come with the app: pick one, click where it goes")))],
        default="MATERIALS", update=_redraw, description="What the window lists")
    asset_search: StringProperty(name="Search", options={"TEXTEDIT_UPDATE"}, update=_redraw,
                                 description="Words in the name, description, tags or source, for example \"hall\" "
                                             "or \"pallet\". Searched on this PC: no word is sent anywhere")
    asset_source: EnumProperty(name="Source", items=_asset_source_items,
                               update=_redraw, description="Where the items come from: Fresing, a library by address, "
                                                           "your company's, a department's or your own folders")
    asset_show: EnumProperty(name="Show", items=[("ALL", "All", "Everything, also what is downloaded on Use (the download mark)"),
                                                 ("ON_PC", "On this PC", "Only what is on this PC: what can be used "
                                                                         "offline")],
                             default="ALL", update=_redraw)
    asset_picked: StringProperty(name="Picked item", update=_redraw,
                                 description="The item picked in the window (shown large on the right)")
    # task 0632: what Use gives the material to – "" = the group picked in 3 Looks, "terrain:<n>" = ground swatch n
    # of the Surroundings maker (set by its Pick…, cleared when the window closes or another button opens it)
    target: StringProperty(name="For", update=_redraw,
                           description="What Use gives the material to: the group picked in 3 Looks, or a ground "
                                       "swatch of the Surroundings maker")


def state(context=None):
    wm = (context or bpy.context).window_manager
    return getattr(wm, "fresing_matpick", None)


def ground_target(context=None):
    """Task 0632: the ground swatch (slot number) the window picks for, or None (the group picked in 3 Looks)."""
    from ..core import ground_photo as GP
    st = state(context)
    return GP.target_slot(st.target) if st is not None else None


def ground_name(context, slot: int) -> str:
    """The swatch's name as the Outdoor page shows it."""
    from . import maker_terrain
    from ..core import terrain as T
    scene = (context or bpy.context).scene
    t = maker_terrain.current(scene) if scene is not None else None
    try:
        return str((t.slots if t is not None else T.default_slots())[int(slot)].name)
    except (IndexError, TypeError, ValueError):
        return "the ground"


def _ground_box(col, context, e, slot: int) -> None:
    """Task 0632: the Use box for a ground swatch – texture materials only (owner, Q3), refused in words."""
    from ..core import ground_photo as GP
    name = ground_name(context, slot)
    box = col.box()
    _dwrap(box, context, f"Ground: {name}", icon="WORLD")
    no = GP.takes(e.key, e.is_blend)
    b = box.row()
    b.scale_y = 1.4
    b.enabled = e.ok and not no
    op = b.operator("fresing.mat_use", text=f"Use for {_short(name, max(8, int(_detail_width(context) / 7.0) - 21))}"
                    " (ground)", icon="CHECKMARK")
    op.key = e.key
    r = box.row()                                    # (always drawn: the box stays still)
    r.active = False
    r.label(text=no or "Drawn at its real size; the swatch keeps its kind", icon="INFO" if no else "NONE")


def visible(context) -> list:
    """The entries the filters let through, in their order."""
    st = state(context)
    entries = MP.all_entries(context.scene)
    if st is None:
        return entries
    return F.filter_entries(entries, st.search, "" if st.source == ALL else st.source,
                            "" if st.kind == ALL else st.kind, "" if st.colour == ALL else st.colour,
                            "" if st.look == ALL else st.look)


def picked_entry(context):
    st = state(context)
    if st is None or not st.picked:
        g = MP.current_group(context)
        return MP.find(context.scene, MP.group_key(g)) if g is not None else None
    return MP.find(context.scene, st.picked) or next((e for e in MP.all_entries(context.scene)
                                                      if e.key == st.picked), None)


PACK_ICON = "SHADING_TEXTURE"          # task 0360: the small "Fresing" badge of a look from the Fresing assets pack
PACK_BADGE = "Fresing"


_DRAW: dict = {}                       # task 0360: ``pack_look`` per library material during one draw (cleared at its start)


def pack_look(e, scene=None, memo: dict | None = None) -> tuple:
    """Task 0360: (the project's look of this built-in is the Fresing assets pack's, the pack's picture of it or "").
    Own materials and Blender materials keep their own picture; with no pack nothing changes. ``memo``: answers kept
    for one draw (one question per library material, not per entry and per use)."""
    if e is None or e.is_blend or e.source != "builtin":
        return False, ""
    if memo is not None and e.base in memo:
        return memo[e.base]
    from . import assets_looks
    got = assets_looks.picker_look(scene if scene is not None else bpy.context.scene, e.base)
    if memo is not None:
        memo[e.base] = got
    return got


def entry_icon(e, g, memo: dict | None = None) -> int:
    is_pack, pic = pack_look(e, g.id_data if g is not None else None, memo)
    if is_pack and pic:
        import dataclasses
        e = dataclasses.replace(e, picture=pic)
    return MP.chip_icon(e, g.color if g is not None else "") if e.takes_colour else MP.icon(e)


def _short(text: str, n: int) -> str:
    return text if len(text) <= n else text[:max(1, n - 1)].rstrip(" ,") + "…"


def name_buttons(col, idname: str, key: str, lines, depress: bool, active: bool = True):
    """A material's name as one or two stacked buttons of the same operator (a button cannot wrap its text): both
    take the click and both show the pressed state. Returns the right-hand column for the icons beside the name."""
    row = col.row(align=True)
    names = row.column(align=True)
    names.active = active
    for text in (lines[0], lines[1]):
        if not text:
            continue
        op = names.operator(idname, text=text, depress=depress)
        op.key = key
    return row


def tag_line(e) -> str:
    if e.is_blend:
        return "Made in Blender's shader editor: its own colour and look"
    looks = ", ".join(ML.LOOK_LABELS.get(x, x).lower() for x in e.looks)
    return f"{e.kind} · {ML.COLOUR_LABELS.get(e.colour, e.colour)} · {looks}"


# ---------------------------------------------------------------------------------------------------------------------
# the window

def _filters(col, context, st) -> None:
    col.label(text="Find", icon="VIEWZOOM")
    col.prop(st, "search", text="", icon="VIEWZOOM")
    ui.gap(col)
    col.label(text="Source")
    col.prop(st, "source", text="")
    col.label(text="Material")
    col.prop(st, "kind", text="")
    col.label(text="Colour")
    col.prop(st, "colour", text="")
    col.label(text="Look")
    col.prop(st, "look", text="")
    ui.gap(col)
    col.operator("fresing.mat_filters_clear", text="Show all", icon="X")
    col.operator("fresing.mat_refresh", text="Look in the folders again", icon="FILE_REFRESH")
    col.operator("fresing.library_add_texture", text="Add my own: a texture folder…", icon="ADD")   # task 0509
    busy = MP.busy_pictures()
    if busy:
        r = col.row()
        r.active = False
        r.label(text=f"Making the picture of {busy[0]}…", icon="RENDER_STILL")


def columns_for(width_px: float, size: float, scale: float) -> int:
    """How many pictures fit side by side in a column ``width_px`` wide (a picture of ``size`` is ~20 px per unit)."""
    each = (size * 20.0 + 14.0) * (scale or 1.0)
    return max(1, int(max(width_px, 1) // each))


def _grid(col, context, st, g, width: float) -> None:
    entries = visible(context)
    scale = context.preferences.system.ui_scale or 1.0
    n = ML2.columns_for(width, columns_for(width, st.size, scale), scale)
    from . import ui_asset_picker as UA                       # task 0704: a page at a time (about 60 pictures)
    all_n = len(entries)
    entries, start, end, page, pages = UA.paged("MATERIALS", (st.search, st.source, st.kind, st.colour, st.look),
                                                entries, n)
    head = col.row(align=True)
    UA.page_head(head, "MATERIALS", start, end, all_n, page, pages, "material", "MATERIAL")
    head.prop(st, "size", text="Size", slider=True)
    if not entries:
        ui.hint(col, context, "Nothing fits these filters: press Show all on the left")
        return
    chars = ML2.chars_for(width, n, scale)                    # a line beside the star; names go on two lines (0410)
    labels = ML2.unique([e.name for e in entries], chars)
    grid = col.grid_flow(row_major=True, columns=n, even_columns=True, even_rows=False, align=False)
    listed = {pm.name for pm in context.scene.fresing.project_materials if pm.listed}
    for e, lines in zip(entries, labels):
        cell = grid.column(align=True)
        cell.template_icon(icon_value=entry_icon(e, g, _DRAW), scale=st.size)
        row = name_buttons(cell, "fresing.mat_pick", e.key, lines, e.key == st.picked, e.ok)
        side = row.column(align=True)
        if pack_look(e, context.scene, _DRAW)[0]:
            side.label(text="", icon=PACK_ICON)         # task 0360: a look of the Fresing assets pack
        if LA.slower(e.base) and not e.is_blend:
            side.label(text="", icon="TIME")            # task 0314: clearly slower to render than plain paint
        lib = MP.library_item(e.key)
        if lib is not None and not lib.on_pc:
            side.label(text="", icon="IMPORT")          # task 0508: "⤓" – a library's material, downloaded on Use
        star = side.operator("fresing.mat_star", text="", icon="SOLO_ON" if e.key in listed else "SOLO_OFF",
                             emboss=False)
        star.key = e.key
    UA.page_foot(col, "MATERIALS", page, pages)


def _detail_width(context) -> float:
    """The width (px at UI scale 1) of the details column: the window gives it 0.8 x 0.3 of the region."""
    region = getattr(context, "region", None)
    try:
        scale = context.preferences.system.ui_scale or 1.0
    except AttributeError:
        scale = 1.0
    return (getattr(region, "width", 0) or 300) / scale * 0.24


def _dwrap(col, context, text: str, icon: str = "NONE", alert: bool = False):
    """``ui.wrap`` for the details column: wraps at that column's own width, so Blender never cuts a line in the middle."""
    region = getattr(context, "region", None)
    try:
        scale = context.preferences.system.ui_scale or 1.0
    except AttributeError:
        scale = 1.0
    full = (getattr(region, "width", 0) or 300) / scale
    return ui.wrap(col, context, text, icon=icon, inset=int(full - _detail_width(context)), alert=alert)


def _details(col, context, st, g) -> None:
    e = picked_entry(context)
    if e is None:
        _dwrap(col, context, "Click a material's name to see it here; click it twice to use it").active = False
        return
    mine = g is not None and MP.group_key(g) == e.key
    adj_icon, adj_busy = MP.adjusted_icon(g) if mine else (0, False)
    col.template_icon(icon_value=adj_icon or entry_icon(e, g, _DRAW), scale=9.0)
    r = col.row()
    r.active = False
    r.label(text=("Making the picture of your changes…" if adj_busy else
                  "Your changes, on the group" if adj_icon else ""), icon="RENDER_STILL" if adj_busy else "NONE")
    _dwrap(col, context, e.name, icon="MATERIAL")
    r = col.row()
    r.active = False
    r.label(text=e.badge, icon="PACKAGE" if e.source == "builtin" else "URL" if e.source == "library" else
            "FILE_FOLDER")
    lib = MP.library_item(e.key)
    if lib is not None:                                # task 0508: a library's material – its licence, where it is
        rr = col.row()
        rr.active = False
        rr.label(text=f"Licence: {lib.badge} · May travel: {lib.may_travel} · "
                      f"{'on this PC' if lib.on_pc else 'not on this PC yet'}")
    if pack_look(e, context.scene, _DRAW)[0]:
        r.label(text=PACK_BADGE, icon=PACK_ICON)       # task 0360: its look comes from the Fresing assets pack
    r = col.row()
    r.active = False
    r.label(text=tag_line(e))
    slow = "" if e.is_blend else LA.cost_text(e.base)
    if slow:
        _dwrap(col, context, slow, icon="TIME")
    if e.description:
        _dwrap(col, context, e.description)
    if e.author:
        _dwrap(col, context, f"Made by {e.author}").active = False
    for p in e.problems:
        _dwrap(col, context, p, icon="ERROR", alert=True)
    for n in e.notes:
        _dwrap(col, context, n).active = False
    if e.images_outside:
        _dwrap(col, context, f"Uses {ui.plural(len(e.images_outside), 'picture file')} outside its folder: on "
                              "another PC they are missing", icon="ERROR")
    ui.gap(col)
    slot = ground_target(context)
    if slot is not None:
        _ground_box(col, context, e, slot)
    elif g is None:
        ui.hint(col, context, "Pick a group in 3 Looks to give it a material")
    else:
        box = col.box()
        _dwrap(box, context, f"Group: {g.name}", icon="MATERIAL")
        if not mine:
            if e.takes_colour:
                row = box.row(align=True)
                row.prop(g, "color", text="Colour")
                row.operator("fresing.pick_ral", text="", icon="VIEWZOOM")
            if not e.is_blend:
                box.prop(g, "wear", text="Wear", slider=True)
        b = box.row()
        b.scale_y = 1.4
        b.enabled = e.ok
        op = b.operator("fresing.mat_use", text=f"Use for {_short(g.name, max(8, int(_detail_width(context) / 7.0) - 12))}", icon="CHECKMARK")
        op.key = e.key
        if mine:
            r = box.row()
            r.active = False
            r.label(text="The group has this material", icon="CHECKMARK")
            draw_adjust(box, context, g, e)
    listed = MP.is_listed(context.scene, e.key)
    op = col.operator("fresing.mat_star", text="Take off this project's list" if listed else "Add to this project",
                      icon="SOLO_ON" if listed else "SOLO_OFF")
    op.key = e.key
    ui.gap(col)
    col.operator("fresing.mat_save", text="Save as my material…", icon="FILE_TICK")
    col.operator("fresing.mat_from_blender", text="From a Blender material…", icon="NODE_MATERIAL")
    if e.folder:
        row = col.row(align=True)
        op = row.operator("fresing.mat_picture", text="Make the picture again", icon="RENDER_STILL")
        op.key = e.key
        from . import locations
        row.enabled = e.ok and not MP.picture_busy(e.key) and locations._can_write(e.folder)   # (a read-only share: no)
        op = col.operator("fresing.mat_show", text="Show in folder", icon="FILE_FOLDER")
        op.key = e.key


def draw_adjust(box, context, g, e) -> None:
    """Task 0314: the sliders that mean something for the group's look, live on its parts; Reset; for experts the
    shader editor. The rows are always the same for a look (the panel stays still)."""
    ui.gap(box)
    head = box.row(align=True)
    head.label(text="Adjust", icon="MODIFIER")
    head.operator("fresing.look_reset", text="Reset", icon="LOOP_BACK").group = g.name
    if e.is_blend or g.material == "blender_material":
        ui.hint(box, context, "Made in Blender's shader editor: change it there (Full access)")
        return
    col = box.column(align=False)
    if ML.needs_color(g.material):
        row = col.row(align=True)
        row.prop(g, "color", text="Colour")
        row.operator("fresing.pick_ral", text="", icon="VIEWZOOM")
    use = LA.applies(g.material)
    from . import look_adjust
    for k in ("shine", "metal"):
        if k in use:
            col.prop(g, look_adjust.GROUP_PROPS[k], text=LA.SLIDERS[k][0], slider=True)
    col.prop(g, "wear", text="Wear and edges", slider=True)
    ui.draw_rust(col, g)
    if "dirt" in use:
        col.prop(g, "adj_dirt", text="Dirt", slider=True)
    from ..core import finishes as fin_core
    if fin_core.get(g.material) is not None:
        ui.draw_finish(col, g)
    for k in ("relief", "coat"):
        if k in use:
            col.prop(g, look_adjust.GROUP_PROPS[k], text=LA.SLIDERS[k][0], slider=True)
    r = box.row()
    r.operator("fresing.look_nodes", text="Open in the shader editor", icon="NODETREE").group = g.name


def draw_window(layout, context) -> None:
    _DRAW.clear()
    st = state(context)
    if st is None or context.scene is None or not hasattr(context.scene, "fresing"):
        layout.label(text="Open a project first", icon="INFO")
        return
    g = MP.current_group(context)
    head = layout.row(align=True)
    head.scale_y = 1.2
    tabs = head.row(align=True)                # task 0508: Materials · Environments · 360° photos · Props
    from . import lock
    if lock.scene_locked(context):              # task 0859b: a part changes the model: no Parts tab in the Client view
        for t in AP.TABS:
            if t[1] not in ("part", "vehicle"):
                tabs.prop_enum(st, "tab", t[0])
    else:
        tabs.prop(st, "tab", expand=True)
    right = head.row(align=True)
    right.alignment = "RIGHT"
    right.operator("fresing.materials_close", text="", icon="X", emboss=False)
    region = getattr(context, "region", None)
    width = getattr(region, "width", 900) or 900
    if st.tab in ("PARTS", "VEHICLES") and lock.scene_locked(context):
        layout.label(text=f"Client view: {st.tab.lower()} cannot be added here", icon="LOCKED")
        return
    if st.tab != "MATERIALS":
        from . import ui_asset_picker
        ui_asset_picker.draw_tab(layout, context, st, width)
        return
    from ..core import colour_words           # task 0287: a colour group's colour in words too
    slot = ground_target(context)
    if slot is not None:                      # task 0632: picking for a ground swatch of the Surroundings maker
        r = layout.row()
        r.active = False
        r.label(text=f"For {ground_name(context, slot)} (ground) – a photo ground: Poly Haven, ambientCG or a texture "
                     "of your own", icon="WORLD")
    elif g is not None:
        r = layout.row()
        r.active = False
        r.label(text=f"For {colour_words.group_label(g.name)}", icon="MATERIAL")
    split = layout.split(factor=0.2)
    _filters(split.column(), context, st)
    rest = split.split(factor=0.7)
    _grid(rest.column(), context, st, g, width * 0.8 * 0.7 - 20)
    _details(rest.column(), context, st, g)


class FRESING_PT_materials_window(bpy.types.Panel):
    """The Materials window: filters, pictures, the picked material (task 0273)."""
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "Assets"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        win = getattr(context, "window", None)
        try:
            return bool(win is not None and win.screen.get(MATERIALS_MARK))
        except (AttributeError, ReferenceError):
            return False

    def draw(self, context):
        t0 = time.perf_counter()
        draw_window(self.layout, context)
        DRAW_TIMES.append(time.perf_counter() - t0)
        del DRAW_TIMES[:-50]
        if not FIRST_DRAW:
            FIRST_DRAW.append(time.time())


DRAW_TIMES: list = []          # the last draws' times (s): the real-app test reads them
FIRST_DRAW: list = []          # when the window's page was first drawn (the test measures the open)


# ---------------------------------------------------------------------------------------------------------------------
# 3 Looks: this project's materials

def draw_short_list(box, context, g) -> None:
    """Above the group's Material row: the project's short list as small pictures (click = use for the group,
    × = off the list), the picked group's own material when it is not on the list (marked with a link), how many
    other materials the groups use, and More materials… (the window)."""
    _DRAW.clear()
    scene = context.scene
    mine = MP.group_key(g)
    items = MP.short_list(scene)
    shown = [(e, listed) for e, listed, _used in items if listed or e.key == mine]
    others = sum(1 for e, listed, _used in items if not listed and e.key != mine)
    box.label(text="This project's materials", icon="SOLO_ON")
    if not any(listed for _e, listed in shown):
        ui.hint(box, context, "None yet: press the star of a material in More materials…", inset=12)
    region = getattr(context, "region", None)
    scale = context.preferences.system.ui_scale or 1.0
    width = (getattr(region, "width", 300) or 300) / 1.0
    n = ML2.columns_for(width, max(1, min(6, int(width / (scale * 130)) or 1)), scale, spare=4)
    if shown:
        labels = ML2.unique([e.name for e, _l in shown], ML2.chars_for(width, n, scale, spare=4))
        grid = box.grid_flow(row_major=True, columns=n, even_columns=True, even_rows=False, align=True)
        for (e, listed), lines in zip(shown, labels):
            cell = grid.column(align=True)
            cell.template_icon(icon_value=entry_icon(e, g, _DRAW), scale=2.6)
            side = name_buttons(cell, "fresing.mat_use", e.key, lines, e.key == mine).column(align=True)
            if listed:
                x = side.operator("fresing.mat_unlist", text="", icon="X", emboss=False)
                x.key = e.key
            else:
                side.label(text="", icon="LINKED")         # the group's own, not on the list
    if others:
        ui.hint(box, context, f"The other groups use {ui.plural(others, 'more material')}: a star in More materials… "
                              "puts one on this list", inset=12)
    box.operator("fresing.materials", text="More materials…", icon="MATERIAL")


CLASSES = (FRMatPickState, FRESING_PT_materials_window)


def register() -> None:
    bpy.types.WindowManager.fresing_matpick = bpy.props.PointerProperty(type=FRMatPickState)


def unregister() -> None:
    try:
        del bpy.types.WindowManager.fresing_matpick
    except AttributeError:
        pass
    MP.unregister()
