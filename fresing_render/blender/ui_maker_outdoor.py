"""The Surroundings maker's **Outdoor** tab (task 0627b, DESIGN §3.6): drawn by ``ui_maker.draw_window`` in the
maker window's page.

Steps top to bottom: **1 Ground area** (Size, Make terrain; More: typed size, Detail, the points it will have, Grow…,
Remove), **2 Shape** (Hills…, the brushes as a row of icons, Size, Strength; More: Hardness, Spacing, Pen pressure,
Flatten's typed height, the pad's margin and slope; always Fit the pad to the machine with its state), **3 Ground**
(the 8 ground kinds as swatches – a click picks one and starts Paint –, Paint / Erase; More: the picked kind and the
ragged edge; task 0632: the swatch's Look – Pick… a photo ground in the Assets window, App look), **4 View** (3D · Map · Camera), then the built steps in ``STEPS`` (task 0628c: **5 Plants and rocks** – the layers as a list, Add ▾ the kinds or a prop from the picker, Remove; the picked layer's Density, Size, Shuffle, Show in the view, More: Grows like and the view's two ticks; the Plants brush Paint / Erase with Size and Strength –; task 0629c: **6 Roads**, ``ui_maker_roads``; task 0631c: **7 Water**, ``ui_maker_water``; task 0630b: **8 Buildings**, ``ui_maker_site``; task 0895c: **9 Car parks**, ``ui_maker_car_park``, and task 0904c: **10 Railway tracks**, ``ui_maker_rails``, both also without a terrain; task 0847d: **11 Bumps and ruts**, ``terrain_marks``; task 0860h: **12 Surfaces, quays, fences**, ``ui_maker_area``, which also
draws **Generate a yard, quay or field…** above step 1) and greyed lines for what comes later. Steps 2–4 only
with a terrain. Lengths through ``core/units.py``. The panel stays still: a state that comes and goes sits on a row
that is always drawn (CLAUDE.md 6).
"""

from __future__ import annotations

from . import units_fields as UF
from ..core import terrain as T
from ..core import units
from . import ops_maker_terrain as OPS

LATER = (("Plants and rocks", "OUTLINER_OB_FORCE_FIELD"), ("Roads", "IPO_LINEAR"), ("Water", "MOD_OCEAN"),
         ("Buildings", "HOME"), ("Car parks", "AUTO"), ("Railway tracks", "TRACKING"),
         ("Bumps and ruts", "RNDCURVE"), ("Surfaces, quays, fences", "MESH_PLANE"))
# the steps that are built (title in LATER -> its page's module and function): drawn as a box of their own, in
# LATER's order and numbering, with a terrain; the rest stay greyed "a later update" lines (task 0631c: Water)
STEPS = {"Plants and rocks": ("ui_maker_outdoor", "draw_plants_step"),
         "Roads": ("ui_maker_roads", "draw"), "Water": ("ui_maker_water", "draw"),
         "Buildings": ("ui_maker_site", "draw"), "Car parks": ("ui_maker_car_park", "draw"),
         "Railway tracks": ("ui_maker_rails", "draw"), "Bumps and ruts": ("terrain_marks", "draw"),
         "Surfaces, quays, fences": ("ui_maker_area", "draw")}
NO_TERRAIN = ("Car parks", "Railway tracks")         # tasks 0895c, 0904c: work on the floor and on the user's own model too
_ICONS = {"pc": None}


def _box_title(col, number, title, state=""):
    from .ui_maker import _box_title as bt
    bt(col, number, title, state)


def _hint(layout, context, text):
    from .ui import hint
    hint(layout, context, text)


def _mt():
    from . import maker_terrain
    return maker_terrain


def swatch(rgb) -> dict:
    """The keyword for a button's icon in a ground kind's colour (``rgb`` 0 … 1 or 0 … 255); Blender's own colour icon
    where pictures cannot be made (a background run)."""
    import bpy
    try:
        c = tuple(float(v) for v in rgb)[:3]
        if max(c) > 1.0:
            c = tuple(v / 255.0 for v in c)
        if bpy.app.background:
            raise RuntimeError("no icons in a background run")
        key = "%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)
        if _ICONS["pc"] is None:
            from bpy.utils import previews
            _ICONS["pc"] = previews.new()
        pc = _ICONS["pc"]
        if key not in pc:
            import numpy as np
            n = 32
            img = np.zeros((n, n, 4), np.float32)
            img[3:-3, 3:-3, :3] = c                       # a square with a thin clear border, alpha 1 (premultiplied)
            img[3:-3, 3:-3, 3] = 1.0
            p = pc.new(key)
            for size, pixels in (("icon_size", "icon_pixels_float"), ("image_size", "image_pixels_float")):
                setattr(p, size, (n, n))
                getattr(p, pixels).foreach_set(img.ravel())
        return {"icon_value": pc[key].icon_id}
    except Exception:  # noqa: BLE001 - a panel never breaks over an icon
        return {"icon": "COLOR"}


def free_icons() -> None:
    from . import ops_maker_scatter
    ops_maker_scatter.free_pictures()
    if _ICONS["pc"] is not None:
        from bpy.utils import previews
        try:
            previews.remove(_ICONS["pc"])
        except Exception:  # noqa: BLE001
            pass
        _ICONS["pc"] = None


def draw_area(col, context, t, more: bool) -> None:
    scene = context.scene
    o = scene.fresing.maker.outdoor
    _box_title(col, "1", "Ground area", (_mt().summary(scene) or "made") if t is not None else "none yet")
    bad = _mt().problem(scene) if t is None else ""
    if bad:                                       # a terrain in the project that cannot be read: say so, in red
        row = col.row()
        row.alert = True
        row.label(text=bad[:90] + ("…" if len(bad) > 90 else ""), icon="ERROR")
    elif t is None:
        _hint(col, context, "A ground round the machine: shape it with hills and brushes, paint it with 8 kinds of "
                            "ground. The machine stands level on its own pad.")
    if more:
        col.row(align=True).prop(o, "size", expand=True)
        if o.size == "TYPED":
            row = col.row(align=True)
            UF.prop(row, o, "width")
            UF.prop(row, o, "depth")
        col.row(align=True).prop(o, "step", expand=True)
    else:
        row = col.row(align=True)
        for key in ("SMALL", "MEDIUM", "LARGE"):
            row.prop_enum(o, "size", key)
    w, d = OPS.planned_size(*OPS.size_of(o), float(o.step))
    n = OPS.planned_points(w, d, float(o.step))
    warn = OPS.planned_warning(n)
    line = col.row(align=True)                    # always drawn: the panel stays still when the warning comes
    line.active = False
    line.label(text=f"{units.show(w, 'distance')} × {units.show(d, 'distance')} · {n / 1e6:.2f} million points"
                    + (" – slow" if warn else ""), icon="ERROR" if warn else "NONE")
    row = col.row()
    row.scale_y = 1.4
    if t is None:
        row.operator("fresing.terrain_make", text="Make terrain", icon="WORLD", depress=True)
    else:
        row.operator("fresing.terrain_make", text="Make it again (replaces it)", icon="FILE_REFRESH")
    from . import ops_maker_coast
    ops_maker_coast.draw_buttons(col, context)    # task 0873a: a beach instead of a flat ground
    from . import ui_real_place                   # task 0863c: a real place instead, on a page of its own
    ui_real_place.draw_line(col, context)
    if more and t is not None:
        row = col.row(align=True)
        row.operator("fresing.terrain_grow", icon="FULLSCREEN_ENTER")
        row.operator("fresing.terrain_remove", icon="TRASH")
    if more and warn:
        _hint(col, context, warn)                 # at the bottom of the box: nothing under it moves


def _brush_button(row, o, key, running):
    item = o.bl_rna.properties["brush"].enum_items[key]
    op = row.operator("fresing.terrain_brush", text="", icon=item.icon, depress=running and o.brush == key)
    op.brush = key


def draw_shape(col, context, t, more: bool) -> None:
    scene = context.scene
    o = scene.fresing.maker.outdoor
    running = OPS.running()
    name = o.bl_rna.properties["brush"].enum_items[o.brush].name
    _box_title(col, "2", "Shape", f"brush: {name}" if running else "")
    col.operator("fresing.terrain_hills", icon="RNDCURVE")
    row = col.row(align=True)
    row.scale_y = 1.3
    for key in OPS.SIMPLE_BRUSHES + (OPS.MORE_BRUSHES if more else ()):
        _brush_button(row, o, key, running)
    c = col.column(align=True)
    UF.prop(c, o, "radius")
    c.prop(o, "strength", slider=True)
    if more:
        c = col.column(align=True)
        c.prop(o, "hardness", slider=True)
        c.prop(o, "spacing", slider=True)
        c.prop(o, "pressure")
        row = col.row(align=True)
        row.prop(o, "flatten_typed")
        sub = row.row(align=True)
        sub.active = o.flatten_typed
        UF.prop(sub, o, "flatten_height", text="")
        _hint(col, context, "While you drag: Ctrl does the opposite (Lower while Raise), Shift smooths, [ and ] change "
                            "the size, the wheel zooms, Esc or a right click ends the brush.")
    col.separator()
    from . import surroundings_first
    text, off = surroundings_first.pad_line(scene)          # task 0746: what is true – no pad yet / on it / off it
    row = col.row(align=True)                     # always drawn: the pad's state
    row.alert = off
    row.label(text=text, icon="ERROR" if off else ("CHECKMARK" if text.startswith("The machine stands") else "INFO"))
    if more:
        c = col.column(align=True)
        c.prop(o, "pad_margin")
        c.prop(o, "pad_slope")
    col.operator("fresing.terrain_fit_pad", icon="PIVOT_BOUNDBOX", depress=off)


def draw_ground(col, context, t, more: bool) -> None:
    scene = context.scene
    o = scene.fresing.maker.outdoor
    running = OPS.running()
    names = [_slot_name(t, i) for i in range(T.SLOTS)]
    _box_title(col, "3", "Ground", names[o.slot])
    grid = col.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
    for i in range(T.SLOTS):
        op = grid.operator("fresing.terrain_slot", text=names[i], depress=o.slot == i,
                           **swatch(_mt().slot_colour(scene, i)))
        op.index = i
    row = col.row(align=True)
    for key, text, icon in (("PAINT", "Paint", "BRUSH_DATA"), ("ERASE", "Erase", "TRASH")):
        op = row.operator("fresing.terrain_brush", text=text, icon=icon, depress=running and o.brush == key)
        op.brush = key
    if more:
        c = col.column(align=True)
        c.prop(o, "slot_kind", text=f"{names[o.slot]} is")
        draw_look(c, context, o.slot)
        c.prop(o, "edge_noise", slider=True)


def draw_look(col, context, slot: int) -> None:
    """Task 0632: the swatch's look – "Look: <name> · Pick… · App look" (App look only for a photo); under it, for a
    photo, its size line, a missing copy, or the kind its name suggests. The row is always drawn (the panel stays
    still)."""
    scene = context.scene
    info = _mt().look_info(scene, slot)
    row = col.row(align=True)
    row.label(text=f"Look: {info['name']}", icon="IMAGE_DATA" if info["photo"] else "MATERIAL")
    op = row.operator("fresing.materials", text="Pick…", icon="VIEWZOOM")
    op.tab = "MATERIALS"
    op.target = f"terrain:{slot}"
    if info["photo"]:
        row.operator("fresing.terrain_app_look", text="App look", icon="LOOP_BACK").index = slot
    if not info["photo"]:
        return
    if info["problem"]:
        from .ui import wrap
        wrap(col, context, info["problem"], icon="ERROR", alert=True)
    if info["note"]:
        r = col.row()
        r.active = False
        r.label(text=info["note"], icon="INFO")
    if info["offer"]:
        word = T.KINDS[info["offer"]].words
        op = col.operator("fresing.terrain_make_kind", text=f"Looks like {word.lower()} – make it {word}",
                          icon="CHECKMARK")
        op.index, op.kind = slot, info["offer"]


def _slot_name(t, i: int) -> str:
    try:
        return str(t.slots[i].name)
    except (AttributeError, IndexError, TypeError):
        return T.default_slots()[i].name


def draw_view(col, context) -> None:
    o = context.scene.fresing.maker.outdoor
    _box_title(col, "4", "View")
    col.row(align=True).prop(o, "view", expand=True)


def draw_plants_step(col, context, number, more: bool) -> None:
    """``STEPS``'s call for step 5 (task 0628c)."""
    draw_plants(col, context, OPS.terrain(context.scene), more)


def draw_plants(col, context, t, more: bool) -> None:
    """Task 0628c: step 5 Plants and rocks. Every row but the list's own is always drawn (greyed with no layer), so the
    panel stays still when a layer comes or goes (CLAUDE.md 6)."""
    from . import maker_scatter as MS
    from . import ops_maker_scatter as P
    scene = context.scene
    o = scene.fresing.maker.outdoor
    rows = P.tab_rows(scene)
    lid = P.picked(scene)
    _box_title(col, "5", "Plants and rocks", f"{len(rows)} layer{'s' if len(rows) != 1 else ''}" if rows
               else "none yet")
    bad = MS.problem(scene)
    if bad:
        r = col.row()
        r.alert = True
        r.label(text=bad[:90] + ("…" if len(bad) > 90 else ""), icon="ERROR")
    if not rows:
        _hint(col, context, "Add a layer of trees, bushes, rocks or grass, then paint where it grows with the Plants "
                            "brush. Nothing stands until you paint.")
    sc = MS.live(scene)
    r = col.row(align=True)                       # task 0818d: the region of the world – always drawn
    r.operator("fresing.plants_region_list", text=f"Region: {P.region_words(MS.region(scene))}", icon="WORLD_DATA")
    r.operator("fresing.plants_region_place", text="From a place…")
    lst = col.column(align=True)
    for row in rows:
        r = lst.row(align=True)
        ly = sc.layer(row[0]) if sc is not None else None
        op = r.operator("fresing.plants_pick", text=P.row_text(row), depress=row[0] == lid, **swatch(P.colour(ly)))
        op.layer = row[0]
        r.operator("fresing.plants_view", text="", icon="HIDE_OFF" if row[4] else "HIDE_ON",
                   emboss=False).layer = row[0]
    r = col.row(align=True)
    r.menu("FRESING_MT_plants_add", text="Add", icon="ADD")
    r.operator("fresing.plants_remove", text="Remove", icon="TRASH").layer = lid or ""
    # the picked layer's settings: always drawn, greyed when there is none
    ly = P.picked_layer(scene)
    c = col.column(align=True)
    c.active = ly is not None
    c.prop(o, "plants_density", slider=True)
    r = c.row(align=True)
    r.prop(o, "plants_size")
    r.operator("fresing.plants_shuffle", text="Shuffle", icon="FILE_REFRESH")
    c.prop(o, "plants_show")
    if more:
        r = c.row(align=True)
        r.active = ly is not None and str(ly.source).startswith("lib:")
        r.prop(o, "plants_grows")
        c = col.column(align=True)
        c.active = bool(rows)
        c.prop(o, "plants_full_view")
        c.prop(o, "plants_cull_view")
        lines = P.mix_lines(scene)
        if lines:
            c = col.column(align=True)
            c.label(text=f"Grows in this region ({P.picked_layer(scene).name}):")
            for name, share in lines:
                c.label(text=f"    {name} · {share} %")
    # the Plants brush
    running = P.running()
    r = col.row(align=True)
    r.scale_y = 1.3
    r.enabled = lid is not None
    for erase, text, icon in ((False, "Paint", "BRUSH_DATA"), (True, "Erase", "TRASH")):
        op = r.operator("fresing.plants_brush", text=text, icon=icon,
                        depress=running and P.running_erase() == erase)
        op.erase = erase
    c = col.column(align=True)
    UF.prop(c, o, "radius")
    c.prop(o, "strength", slider=True)


def draw_later(col, context) -> None:
    c = col.column(align=True)
    c.active = False
    for n, (title, icon) in enumerate(LATER, start=5):
        if title in NO_TERRAIN:
            continue
        c.label(text=f"{n}  {title} – a later update", icon=icon)


def draw_steps(layout, context, more: bool) -> None:
    """Steps 5 … after View in ``LATER``'s order: a built one (``STEPS``) in its own box, the others greyed "a later
    update" lines grouped in a box between them."""
    import importlib
    waiting = []

    def flush():
        if waiting:
            c = layout.box().column(align=True)
            c.active = False
            for n, title, icon in waiting:
                c.label(text=f"{n}  {title} – a later update", icon=icon)
            waiting.clear()

    for n, (title, icon) in enumerate(LATER, start=5):
        if title not in STEPS:
            waiting.append((n, title, icon))
            continue
        flush()
        module, fn = STEPS[title]
        getattr(importlib.import_module(f"{__package__}.{module}"), fn)(layout.box().column(), context, n, more)
    flush()


def draw(layout, context) -> None:
    """The Outdoor tab's page."""
    scene = context.scene
    if scene is None:
        return
    from . import ui_real_place
    if ui_real_place.is_open(scene):              # task 0863c
        ui_real_place.draw(layout, context)
        return
    more = scene.fresing.maker.mode == "MORE"
    t = OPS.terrain(scene)
    from . import ui_maker_area
    ui_maker_area.generate(layout, context)       # task 0860h: Generate a yard, quay or field…
    from . import ops_maker_blocks
    ops_maker_blocks.draw(layout.box().column(), context, more)
    draw_area(layout.box().column(), context, t, more)
    if t is None:
        box = layout.box().column()
        box.active = False
        _box_title(box, "2", "Shape, ground and view")
        _hint(box, context, "Make the terrain first: then shape it, paint it and see it as a map.")
    else:
        draw_shape(layout.box().column(), context, t, more)
        draw_ground(layout.box().column(), context, t, more)
        draw_view(layout.box().column(), context)
        draw_steps(layout, context, more)
        return
    draw_later(layout.box().column(), context)
    import importlib
    for title in NO_TERRAIN:
        module, fn = STEPS[title]
        getattr(importlib.import_module(f"{__package__}.{module}"), fn)(layout.box().column(), context, 5 + [q[0] for q in LATER].index(title), more)
